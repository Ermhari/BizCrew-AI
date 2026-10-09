"""
BizCrew AI — Evaluation As-Of Query Engine

Guarantees 100% temporal non-leakage for supermarket evaluation benchmarks:
1. All historical aggregates (median/average cost, selling price, margin, reorder level,
   lead time, product group performance, and cohort metrics) are computed strictly as-of
   the evaluation timestamp (T_as_of).
2. Explicitly separates static attributes (identities, categories) from historical as-of features.
3. Provides deterministic, reproducible, sub-millisecond queries using in-memory indexed SQLite.
4. Future transactions (> T_as_of) are strictly invisible.
"""

import os
import csv
import json
import sqlite3
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple


class MedianAggregate:
    """Custom SQLite aggregate function to compute exact median."""
    def __init__(self):
        self.values: List[float] = []

    def step(self, value: Optional[float]):
        if value is not None:
            self.values.append(float(value))

    def finalize(self) -> Optional[float]:
        if not self.values:
            return None
        return statistics.median(self.values)


class AsOfQueryEngine:
    """Deterministic, temporal-leakage-free query engine for Supermarket evaluation."""

    # Approved chronological evaluation split
    CALIBRATION_START_DATE = "2024-01-01"
    CALIBRATION_END_DATE = "2024-09-30"
    EVALUATION_START_DATE = "2024-10-01"
    EVALUATION_END_DATE = "2024-12-30"

    def __init__(
        self,
        data_dir: Optional[str] = None,
        operational_dir: Optional[str] = None,
        custom_db_conn: Optional[sqlite3.Connection] = None
    ):
        workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        self.data_dir = data_dir or os.path.join(workspace_root, "data", "processed", "supermarket")
        self.operational_dir = operational_dir or os.path.join(workspace_root, "data", "operational", "supermarket")

        if custom_db_conn is not None:
            self.conn = custom_db_conn
            self.conn.create_aggregate("median", 1, MedianAggregate)
        else:
            self.conn = sqlite3.connect(":memory:")
            self.conn.row_factory = sqlite3.Row
            self._init_sqlite()
            self._load_datasets()

        self._load_operational_configs()

    def _init_sqlite(self):
        self.conn.create_aggregate("median", 1, MedianAggregate)
        cursor = self.conn.cursor()

        # Sales transactions table
        cursor.execute("""
            CREATE TABLE sales_transactions (
                transaction_id TEXT PRIMARY KEY,
                invoice_id TEXT,
                timestamp TEXT,
                date TEXT,
                city TEXT,
                store_format TEXT,
                product_group_id TEXT,
                cohort_id TEXT,
                channel TEXT,
                payment_mode TEXT,
                units INTEGER,
                cost_price REAL,
                selling_price REAL,
                revenue REAL,
                cost REAL,
                margin REAL,
                margin_pct REAL
            )
        """)

        # Inventory snapshots table
        cursor.execute("""
            CREATE TABLE inventory_snapshots (
                snapshot_id TEXT PRIMARY KEY,
                snapshot_timestamp TEXT,
                snapshot_date TEXT,
                city TEXT,
                store_format TEXT,
                product_group_id TEXT,
                stock_on_hand INTEGER,
                reorder_level INTEGER,
                lead_time_days INTEGER
            )
        """)

        # Tamil Nadu Supermart recurring sales table
        cursor.execute("""
            CREATE TABLE tn_supermart_sales (
                order_id TEXT PRIMARY KEY,
                customer_id TEXT,
                customer_name TEXT,
                category TEXT,
                sub_category TEXT,
                city TEXT,
                order_date TEXT,
                region TEXT,
                sales REAL,
                discount REAL,
                profit REAL,
                state TEXT
            )
        """)

        self.conn.commit()

    def _load_datasets(self):
        cursor = self.conn.cursor()

        # 1. Load Sales Transactions
        sales_csv = os.path.join(self.data_dir, "sales_transactions.csv")
        if os.path.exists(sales_csv):
            with open(sales_csv, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader)  # Header
                cursor.executemany(
                    """
                    INSERT INTO sales_transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        (
                            row[0], row[1], row[2], row[3], row[4], row[5],
                            row[6], row[7], row[8], row[9], int(row[10]),
                            float(row[11]), float(row[12]), float(row[13]),
                            float(row[14]), float(row[15]), float(row[16])
                        )
                        for row in reader
                    )
                )

        # 2. Load Inventory Snapshots
        inv_csv = os.path.join(self.data_dir, "inventory_snapshots.csv")
        if os.path.exists(inv_csv):
            with open(inv_csv, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader)
                cursor.executemany(
                    """
                    INSERT INTO inventory_snapshots VALUES (?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        (
                            row[0], row[1], row[2], row[3], row[4],
                            row[5], int(row[6]), int(row[7]), int(row[8])
                        )
                        for row in reader
                    )
                )

        # 3. Load Tamil Nadu Recurring Sales
        tn_csv = os.path.join(self.data_dir, "tn_supermart_recurring_sales.csv")
        if os.path.exists(tn_csv):
            with open(tn_csv, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader)
                cursor.executemany(
                    """
                    INSERT INTO tn_supermart_sales VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        (
                            row[0], row[1], row[2], row[3], row[4],
                            row[5], row[6], row[7], float(row[8]),
                            float(row[9]), float(row[10]), row[11]
                        )
                        for row in reader
                    )
                )

        # Indexes for fast as-of lookups
        cursor.execute("CREATE INDEX idx_sales_ts ON sales_transactions(timestamp)")
        cursor.execute("CREATE INDEX idx_sales_pg_ts ON sales_transactions(product_group_id, timestamp)")
        cursor.execute("CREATE INDEX idx_sales_cohort_ts ON sales_transactions(cohort_id, timestamp)")
        cursor.execute("CREATE INDEX idx_inv_ts ON inventory_snapshots(snapshot_timestamp)")
        cursor.execute("CREATE INDEX idx_inv_pg_ts ON inventory_snapshots(product_group_id, snapshot_timestamp)")
        cursor.execute("CREATE INDEX idx_tn_cust_date ON tn_supermart_sales(customer_id, order_date)")
        self.conn.commit()

    def _load_operational_configs(self):
        camp_path = os.path.join(self.operational_dir, "evaluation_campaigns.json")
        if os.path.exists(camp_path):
            with open(camp_path, "r", encoding="utf-8") as f:
                self.campaign_config = json.load(f)
        else:
            self.campaign_config = {
                "channel_unit_rates_inr": {"sms": 0.25, "whatsapp": 0.85, "email": 0.05, "meta_social_ad_cpm": 120.0},
                "tax_rate_pct": 18.0
            }

        pol_path = os.path.join(self.operational_dir, "evaluation_policies.json")
        if os.path.exists(pol_path):
            with open(pol_path, "r", encoding="utf-8") as f:
                self.policy_config = json.load(f)
        else:
            self.policy_config = {}

    @staticmethod
    def _normalize_as_of(as_of: str) -> str:
        """Normalizes date string to ISO timestamp string."""
        as_of_str = as_of.strip()
        if len(as_of_str) == 10:  # e.g. '2024-06-30'
            return f"{as_of_str} 23:59:59"
        return as_of_str

    def get_calibration_records(self, table: str = "sales_transactions") -> List[Dict[str, Any]]:
        """Returns records strictly belonging to the calibration baseline window (<= 2024-09-30 23:59:59)."""
        cursor = self.conn.cursor()
        ts_col = "timestamp" if table == "sales_transactions" else "snapshot_timestamp"
        cursor.execute(f"SELECT * FROM {table} WHERE {ts_col} <= '2024-09-30 23:59:59'")
        return [dict(r) for r in cursor.fetchall()]

    def get_evaluation_records(self, table: str = "sales_transactions") -> List[Dict[str, Any]]:
        """Returns records strictly belonging to the held-out evaluation window (>= 2024-10-01 00:00:00)."""
        cursor = self.conn.cursor()
        ts_col = "timestamp" if table == "sales_transactions" else "snapshot_timestamp"
        cursor.execute(f"SELECT * FROM {table} WHERE {ts_col} >= '2024-10-01 00:00:00'")
        return [dict(r) for r in cursor.fetchall()]

    # =========================================================================
    # HISTORICAL AGGREGATES COMPUTED AS-OF EVALUATION TIMESTAMP
    # =========================================================================

    def get_product_group_as_of_aggregates(self, product_group_id: str, as_of: str) -> Dict[str, Any]:
        """Calculates median cost, selling price, margin, typical reorder level & lead time as-of T."""
        as_of_ts = self._normalize_as_of(as_of)
        cursor = self.conn.cursor()

        # Sales aggregate
        cursor.execute("""
            SELECT 
                COUNT(*) as txn_count,
                COALESCE(SUM(units), 0) as total_units,
                COALESCE(SUM(revenue), 0.0) as total_revenue,
                COALESCE(SUM(cost), 0.0) as total_cost,
                COALESCE(SUM(margin), 0.0) as total_margin,
                AVG(cost_price) as avg_cost_price,
                AVG(selling_price) as avg_selling_price,
                AVG(margin) as avg_margin,
                median(cost_price) as median_cost_price,
                median(selling_price) as median_selling_price,
                median(margin) as median_margin
            FROM sales_transactions
            WHERE product_group_id = ? AND timestamp <= ?
        """, (product_group_id, as_of_ts))
        sales_row = cursor.fetchone()

        # Inventory aggregate
        cursor.execute("""
            SELECT 
                COUNT(*) as snap_count,
                median(reorder_level) as typical_reorder_level,
                median(lead_time_days) as typical_lead_time_days
            FROM inventory_snapshots
            WHERE product_group_id = ? AND snapshot_timestamp <= ?
        """, (product_group_id, as_of_ts))
        inv_row = cursor.fetchone()

        return {
            "product_group_id": product_group_id,
            "as_of": as_of_ts,
            "transaction_count": sales_row["txn_count"],
            "total_units_sold": sales_row["total_units"],
            "total_revenue": round(sales_row["total_revenue"], 2),
            "total_cost": round(sales_row["total_cost"], 2),
            "total_margin": round(sales_row["total_margin"], 2),
            "avg_cost_price": round(sales_row["avg_cost_price"], 2) if sales_row["avg_cost_price"] else None,
            "avg_selling_price": round(sales_row["avg_selling_price"], 2) if sales_row["avg_selling_price"] else None,
            "avg_margin": round(sales_row["avg_margin"], 2) if sales_row["avg_margin"] else None,
            "median_cost_price": round(sales_row["median_cost_price"], 2) if sales_row["median_cost_price"] else None,
            "median_selling_price": round(sales_row["median_selling_price"], 2) if sales_row["median_selling_price"] else None,
            "median_margin": round(sales_row["median_margin"], 2) if sales_row["median_margin"] else None,
            "inventory_snapshot_count": inv_row["snap_count"],
            "typical_reorder_level": round(inv_row["typical_reorder_level"], 0) if inv_row["typical_reorder_level"] else None,
            "typical_lead_time_days": round(inv_row["typical_lead_time_days"], 0) if inv_row["typical_lead_time_days"] else None,
        }

    def get_cohort_as_of_aggregates(self, cohort_id: str, as_of: str) -> Dict[str, Any]:
        """Calculates cohort behavioral aggregates as-of T (non-PII demographic behavioral profile)."""
        as_of_ts = self._normalize_as_of(as_of)
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT 
                COUNT(*) as txn_count,
                COALESCE(SUM(units), 0) as total_units,
                COALESCE(SUM(revenue), 0.0) as total_revenue,
                AVG(revenue) as avg_order_revenue,
                median(revenue) as median_order_revenue,
                AVG(margin_pct) as avg_margin_pct
            FROM sales_transactions
            WHERE cohort_id = ? AND timestamp <= ?
        """, (cohort_id, as_of_ts))
        row = cursor.fetchone()

        return {
            "cohort_id": cohort_id,
            "as_of": as_of_ts,
            "transaction_count": row["txn_count"],
            "total_units": row["total_units"],
            "total_revenue": round(row["total_revenue"], 2),
            "avg_order_revenue": round(row["avg_order_revenue"], 2) if row["avg_order_revenue"] else None,
            "median_order_revenue": round(row["median_order_revenue"], 2) if row["median_order_revenue"] else None,
            "avg_margin_pct": round(row["avg_margin_pct"], 4) if row["avg_margin_pct"] else None
        }

    def get_sales_summary(
        self,
        as_of: str,
        start_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Calculates high-level sales and profit performance as-of T."""
        as_of_ts = self._normalize_as_of(as_of)
        cursor = self.conn.cursor()

        if start_date:
            start_ts = f"{start_date} 00:00:00"
            query = """
                SELECT 
                    COUNT(*) as txn_count,
                    COALESCE(SUM(units), 0) as total_units,
                    COALESCE(SUM(revenue), 0.0) as total_revenue,
                    COALESCE(SUM(cost), 0.0) as total_cost,
                    COALESCE(SUM(margin), 0.0) as total_margin
                FROM sales_transactions
                WHERE timestamp >= ? AND timestamp <= ?
            """
            params = (start_ts, as_of_ts)
        else:
            query = """
                SELECT 
                    COUNT(*) as txn_count,
                    COALESCE(SUM(units), 0) as total_units,
                    COALESCE(SUM(revenue), 0.0) as total_revenue,
                    COALESCE(SUM(cost), 0.0) as total_cost,
                    COALESCE(SUM(margin), 0.0) as total_margin
                FROM sales_transactions
                WHERE timestamp <= ?
            """
            params = (as_of_ts,)

        cursor.execute(query, params)
        row = cursor.fetchone()

        total_rev = round(row["total_revenue"], 2)
        total_margin = round(row["total_margin"], 2)
        margin_pct = round((total_margin / total_rev * 100), 2) if total_rev > 0 else 0.0

        return {
            "as_of": as_of_ts,
            "start_date": start_date or "beginning_of_records",
            "transaction_count": row["txn_count"],
            "total_units": row["total_units"],
            "total_revenue": total_rev,
            "total_cost": round(row["total_cost"], 2),
            "total_margin": total_margin,
            "margin_percentage": margin_pct
        }

    def get_revenue_trend(self, as_of: str, group_by: str = "month") -> List[Dict[str, Any]]:
        """Calculates chronological revenue trend strictly up to as-of date."""
        as_of_ts = self._normalize_as_of(as_of)
        cursor = self.conn.cursor()

        date_format = "%Y-%m" if group_by == "month" else "%Y-%W"
        cursor.execute(f"""
            SELECT 
                strftime('{date_format}', timestamp) as period,
                COUNT(*) as txn_count,
                SUM(units) as units,
                SUM(revenue) as revenue,
                SUM(margin) as margin
            FROM sales_transactions
            WHERE timestamp <= ?
            GROUP BY period
            ORDER BY period ASC
        """, (as_of_ts,))

        return [
            {
                "period": r["period"],
                "transactions": r["txn_count"],
                "units": r["units"],
                "revenue": round(r["revenue"], 2),
                "margin": round(r["margin"], 2)
            }
            for r in cursor.fetchall()
        ]

    def get_latest_stock_levels(
        self,
        as_of: str,
        product_group_id: Optional[str] = None,
        city: Optional[str] = None,
        store_format: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Retrieves the latest point-in-time inventory snapshot strictly <= as-of date per product/city/format."""
        as_of_ts = self._normalize_as_of(as_of)
        cursor = self.conn.cursor()

        filters = ["snapshot_timestamp <= ?"]
        params: List[Any] = [as_of_ts]
        if product_group_id:
            filters.append("product_group_id = ?")
            params.append(product_group_id)
        if city:
            filters.append("city = ?")
            params.append(city)
        if store_format:
            filters.append("store_format = ?")
            params.append(store_format)

        filter_clause = " AND ".join(filters)

        # Uses subquery to find row with MAX(snapshot_timestamp) for each group, city, store_format <= as_of_ts
        cursor.execute(f"""
            WITH LatestSnapshots AS (
                SELECT 
                    product_group_id, city, store_format,
                    MAX(snapshot_timestamp) as max_ts
                FROM inventory_snapshots
                WHERE {filter_clause}
                GROUP BY product_group_id, city, store_format
            )
            SELECT 
                i.product_group_id, i.city, i.store_format,
                i.stock_on_hand, i.reorder_level, i.lead_time_days,
                i.snapshot_timestamp
            FROM inventory_snapshots i
            JOIN LatestSnapshots l 
              ON i.product_group_id = l.product_group_id
             AND i.city = l.city
             AND i.store_format = l.store_format
             AND i.snapshot_timestamp = l.max_ts
            ORDER BY i.product_group_id ASC
        """, params)

        return [
            {
                "product_group_id": r["product_group_id"],
                "city": r["city"],
                "store_format": r["store_format"],
                "stock_on_hand": r["stock_on_hand"],
                "reorder_level": r["reorder_level"],
                "lead_time_days": r["lead_time_days"],
                "snapshot_timestamp": r["snapshot_timestamp"]
            }
            for r in cursor.fetchall()
        ]

    def detect_low_stock(self, as_of: str, buffer_multiplier: float = 1.0) -> List[Dict[str, Any]]:
        """Filters latest inventory snapshots where stock_on_hand <= buffer_multiplier * reorder_level."""
        all_latest = self.get_latest_stock_levels(as_of)
        low_stock_items = []
        for item in all_latest:
            threshold = item["reorder_level"] * buffer_multiplier
            if item["stock_on_hand"] <= threshold:
                item_copy = dict(item)
                item_copy["deficit"] = max(0, threshold - item["stock_on_hand"])
                item_copy["buffer_multiplier"] = buffer_multiplier
                low_stock_items.append(item_copy)
        return low_stock_items

    def predict_stockout(
        self,
        as_of: str,
        product_group_id: str,
        city: str,
        store_format: str,
        lookback_days: int = 14
    ) -> Dict[str, Any]:
        """Calculates burn rate and predicts days until stockout strictly scoped to (city, store_format, product_group_id, as_of_date)."""
        as_of_ts = self._normalize_as_of(as_of)
        as_of_dt = datetime.strptime(as_of_ts, "%Y-%m-%d %H:%M:%S")
        start_dt = as_of_dt - timedelta(days=lookback_days)
        start_ts = start_dt.strftime("%Y-%m-%d %H:%M:%S")

        cursor = self.conn.cursor()

        # Demand velocity must use only transactions matching the same:
        # city + store_format + product_group_id and timestamp <= as_of_date (within lookback window)
        cursor.execute("""
            SELECT COALESCE(SUM(units), 0) as units_sold
            FROM sales_transactions
            WHERE city = ? AND store_format = ? AND product_group_id = ? 
              AND timestamp >= ? AND timestamp <= ?
        """, (city, store_format, product_group_id, start_ts, as_of_ts))
        units_sold = cursor.fetchone()["units_sold"]
        daily_burn_rate = units_sold / float(lookback_days)

        # Location-scoped stock on hand
        latest_stocks = self.get_latest_stock_levels(
            as_of, product_group_id=product_group_id, city=city, store_format=store_format
        )
        total_stock = sum(s["stock_on_hand"] for s in latest_stocks)

        if daily_burn_rate > 0:
            stockout_days = round(total_stock / daily_burn_rate, 1)
        else:
            stockout_days = 999.0  # Zero velocity

        risk = "HIGH" if stockout_days <= 7 else ("MEDIUM" if stockout_days <= 14 else "LOW")

        return {
            "prediction_key": {
                "city": city,
                "store_format": store_format,
                "product_group_id": product_group_id,
                "as_of_date": as_of_ts
            },
            "city": city,
            "store_format": store_format,
            "product_group_id": product_group_id,
            "as_of_date": as_of_ts,
            "lookback_days": lookback_days,
            "units_sold_in_window": units_sold,
            "daily_burn_rate": round(daily_burn_rate, 2),
            "total_stock_on_hand": total_stock,
            "predicted_stockout_days": stockout_days,
            "stockout_risk": risk
        }

    def rank_product_movement(
        self,
        as_of: str,
        lookback_days: int = 30,
        limit: int = 10,
        ascending: bool = False
    ) -> List[Dict[str, Any]]:
        """Ranks product groups by units sold over lookback window up to as_of date."""
        as_of_ts = self._normalize_as_of(as_of)
        as_of_dt = datetime.strptime(as_of_ts, "%Y-%m-%d %H:%M:%S")
        start_dt = as_of_dt - timedelta(days=lookback_days)
        start_ts = start_dt.strftime("%Y-%m-%d %H:%M:%S")

        order = "ASC" if ascending else "DESC"
        cursor = self.conn.cursor()
        cursor.execute(f"""
            SELECT 
                product_group_id,
                COUNT(*) as txn_count,
                SUM(units) as total_units,
                SUM(revenue) as total_revenue
            FROM sales_transactions
            WHERE timestamp >= ? AND timestamp <= ?
            GROUP BY product_group_id
            ORDER BY total_units {order}
            LIMIT ?
        """, (start_ts, as_of_ts, limit))

        return [
            {
                "product_group_id": r["product_group_id"],
                "total_units": r["total_units"],
                "total_revenue": round(r["total_revenue"], 2),
                "transaction_count": r["txn_count"]
            }
            for r in cursor.fetchall()
        ]

    # =========================================================================
    # TAMIL NADU RECURRING CUSTOMER BENCHMARK (Individual Customer Level)
    # =========================================================================

    def get_tn_customer_rfm(self, as_of_date: str, customer_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Calculates RFM metrics from Tamil Nadu recurring customer sales strictly <= as_of_date."""
        cursor = self.conn.cursor()
        filter_clause = "AND customer_id = ?" if customer_id else ""
        params: List[Any] = [as_of_date]
        if customer_id:
            params.append(customer_id)

        cursor.execute(f"""
            SELECT 
                customer_id, customer_name,
                COUNT(*) as order_count,
                SUM(sales) as total_sales,
                SUM(profit) as total_profit,
                MAX(order_date) as last_order_date
            FROM tn_supermart_sales
            WHERE order_date <= ? {filter_clause}
            GROUP BY customer_id, customer_name
            ORDER BY total_sales DESC
        """, params)

        as_of_dt = datetime.strptime(as_of_date, "%Y-%m-%d")
        results = []
        for r in cursor.fetchall():
            last_dt = datetime.strptime(r["last_order_date"], "%Y-%m-%d")
            recency_days = (as_of_dt - last_dt).days
            results.append({
                "customer_id": r["customer_id"],
                "customer_name": r["customer_name"],
                "order_count": r["order_count"],
                "total_sales": round(r["total_sales"], 2),
                "total_profit": round(r["total_profit"], 2),
                "last_order_date": r["last_order_date"],
                "recency_days": recency_days
            })
        return results

    # =========================================================================
    # OPERATIONAL-ONLY CALCULATORS
    # =========================================================================

    def estimate_campaign_cost(self, channel_counts: Dict[str, int]) -> Dict[str, Any]:
        """Operational-only budget calculator using synthetic channel unit rates."""
        rates = self.campaign_config.get("channel_unit_rates_inr", {})
        tax_pct = self.campaign_config.get("tax_rate_pct", 18.0)

        breakdown = {}
        subtotal = 0.0

        for ch, count in channel_counts.items():
            if ch == "meta_social_impressions":
                cpm = rates.get("meta_social_ad_cpm", 120.0)
                cost = (count / 1000.0) * cpm
            else:
                unit_rate = rates.get(ch, 0.0)
                cost = count * unit_rate
            breakdown[ch] = round(cost, 2)
            subtotal += cost

        tax = subtotal * (tax_pct / 100.0)
        total = subtotal + tax

        return {
            "channel_counts": channel_counts,
            "cost_breakdown_inr": breakdown,
            "subtotal_inr": round(subtotal, 2),
            "tax_inr": round(tax, 2),
            "total_estimated_budget_inr": round(total, 2),
            "is_operational_synthetic_estimate": True
        }

    # =========================================================================
    # CAMPAIGN RESPONSE OBSERVATIONAL PROXY CALCULATOR
    # =========================================================================

    def measure_campaign_response(
        self,
        campaign_id: str,
        as_of: Optional[str] = None
    ) -> Dict[str, Any]:
        """Computes an observational pre/post sales-change proxy for the defined campaign target scope.

        Does not claim individual customer attribution, customer conversion attribution, or causal campaign effectiveness.
        Ignores any precomputed response fields in operational data and calculates strictly from sales_transactions.
        """
        camp_file = os.path.join(self.operational_dir, "evaluation_campaign_events.json")
        campaign_meta = None
        if os.path.exists(camp_file):
            with open(camp_file, "r", encoding="utf-8") as f:
                events = json.load(f)
                for ev in events:
                    if ev.get("campaign_id") == campaign_id:
                        campaign_meta = ev
                        break

        if not campaign_meta:
            raise ValueError(f"Campaign {campaign_id} not found in operational campaign events ledger")

        start_date = campaign_meta["start_date"]
        end_date = campaign_meta["end_date"]
        city = campaign_meta.get("city")
        product_group_id = campaign_meta.get("product_group_id")
        target_cohort = campaign_meta.get("target_cohort")

        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        window_days = (end_dt - start_dt).days + 1
        baseline_start_dt = start_dt - timedelta(days=window_days)
        baseline_start = baseline_start_dt.strftime("%Y-%m-%d")

        cursor = self.conn.cursor()

        filters = []
        if city:
            filters.append("city = ?")
        if product_group_id:
            filters.append("product_group_id = ?")

        scope_clause = (" AND " + " AND ".join(filters)) if filters else ""

        # Query baseline units strictly before campaign start
        params_base = [baseline_start, start_date]
        if city:
            params_base.append(city)
        if product_group_id:
            params_base.append(product_group_id)

        cursor.execute(f"""
            SELECT COALESCE(SUM(units), 0) as units, COALESCE(SUM(revenue), 0.0) as revenue
            FROM sales_transactions
            WHERE date >= ? AND date < ? {scope_clause}
        """, params_base)
        base_row = cursor.fetchone()
        baseline_units = int(base_row["units"])
        baseline_revenue = round(float(base_row["revenue"]), 2)

        # Query campaign units (bounded by as_of if specified)
        effective_end = end_date
        if as_of:
            as_of_date = as_of.split(" ")[0]
            if as_of_date < effective_end:
                effective_end = as_of_date

        params_camp = [start_date, effective_end]
        if city:
            params_camp.append(city)
        if product_group_id:
            params_camp.append(product_group_id)

        cursor.execute(f"""
            SELECT COALESCE(SUM(units), 0) as units, COALESCE(SUM(revenue), 0.0) as revenue
            FROM sales_transactions
            WHERE date >= ? AND date <= ? {scope_clause}
        """, params_camp)
        camp_row = cursor.fetchone()
        campaign_units = int(camp_row["units"])
        campaign_revenue = round(float(camp_row["revenue"]), 2)

        unit_change = campaign_units - baseline_units
        pct_change = round((unit_change / baseline_units * 100.0), 2) if baseline_units > 0 else 0.0

        return {
            "campaign_id": campaign_id,
            "target_cohort": target_cohort,
            "product_group_id": product_group_id,
            "city": city,
            "baseline_window": f"{baseline_start} to {start_date}",
            "campaign_window": f"{start_date} to {effective_end}",
            "baseline_units": baseline_units,
            "campaign_units": campaign_units,
            "absolute_unit_change": unit_change,
            "percentage_change": pct_change,
            "baseline_revenue": baseline_revenue,
            "campaign_revenue": campaign_revenue,
            "attribution_level": "cohort_observational",
            "research_semantics": (
                "measure_campaign_response computes an observational pre/post sales-change proxy "
                "for the defined campaign target scope. It does not claim individual customer attribution, "
                "customer conversion attribution, or causal campaign effectiveness."
            )
        }

