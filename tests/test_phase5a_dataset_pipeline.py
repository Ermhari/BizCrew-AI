"""
BizCrew AI — Phase 5A Supermarket Dataset Foundation & Verification Test Suite

Comprehensive automated test suite covering all 10 core pillars of Phase 5A:
1. Ingestion artifact presence and directory integrity
2. Schema normalization and mathematical invariant validation
3. Customer identity privacy and synthetic contact isolation
4. Product group classification (derived analytical ID, 64 combinations)
5. Multi-milestone temporal non-leakage test across 5 chronological dates:
   - 2024-03-31
   - 2024-06-30
   - 2024-09-30
   - 2024-10-31
   - 2024-11-30
6. 25-Capability classification matrix verification
7. Longitudinal inventory snapshot preservation
8. Operational synthetic configuration validation
9. Snapshot manifest and SHA-256 integrity check
10. Tamil Nadu Supermart recurring customer benchmark validation
"""

import os
import csv
import json
import hashlib
import sqlite3
import pytest
from datetime import datetime

from backend.app.evaluation.as_of_engine import AsOfQueryEngine

WORKSPACE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(WORKSPACE_ROOT, "datasets", "raw")
PROCESSED_DIR = os.path.join(WORKSPACE_ROOT, "data", "processed", "supermarket")
OPERATIONAL_DIR = os.path.join(WORKSPACE_ROOT, "data", "operational", "supermarket")
METADATA_DIR = os.path.join(WORKSPACE_ROOT, "data", "metadata")
SNAPSHOT_DIR = os.path.join(WORKSPACE_ROOT, "data", "snapshots", "supermarket_v1")

PRIMARY_RAW_FILE = os.path.join(RAW_DIR, "Indian FMCG Retail Sales  Customer  Inventory (2024).csv")
SECONDARY_RAW_FILE = os.path.join(RAW_DIR, "Supermart Grocery Sales - Retail Analytics Dataset.csv")

EXPECTED_PRIMARY_SHA256 = "ccf9be2c251b75060b62c8f4c924c6185b2e7383b0315a8acba5ced7748fe20f"
EXPECTED_SECONDARY_SHA256 = "3963521ae14ff1cd3844ca44c974ef644e51ae696a5442d9eb55edda3255c31f"


def calculate_file_hash(filepath: str) -> str:
    sha = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            sha.update(chunk)
    return sha.hexdigest()


# =============================================================================
# TEST 1: Ingestion Artifact Existence & Raw Dataset Immutability
# =============================================================================
def test_01_ingestion_artifacts_and_raw_immutability():
    """Validates raw files remain unmodified and all processed/operational artifacts exist."""
    # Check raw datasets immutability
    assert os.path.exists(PRIMARY_RAW_FILE), "Raw primary FMCG dataset missing"
    assert os.path.exists(SECONDARY_RAW_FILE), "Raw secondary Supermart dataset missing"
    assert calculate_file_hash(PRIMARY_RAW_FILE) == EXPECTED_PRIMARY_SHA256, "Raw primary FMCG dataset was modified!"
    assert calculate_file_hash(SECONDARY_RAW_FILE) == EXPECTED_SECONDARY_SHA256, "Raw secondary Supermart dataset was modified!"

    # Check processed files
    expected_processed = [
        "product_groups.csv", "product_groups.json",
        "customer_cohorts.csv", "customer_cohorts.json",
        "sales_transactions.csv", "inventory_snapshots.csv",
        "tn_supermart_recurring_sales.csv"
    ]
    for fname in expected_processed:
        path = os.path.join(PROCESSED_DIR, fname)
        assert os.path.exists(path), f"Processed file missing: {fname}"
        assert os.path.getsize(path) > 0, f"Processed file empty: {fname}"

    # Check operational files
    expected_operational = [
        "hypothetical_suppliers.json", "evaluation_policies.json",
        "evaluation_contacts.json", "draft_supplier_orders.json",
        "evaluation_campaigns.json"
    ]
    for fname in expected_operational:
        path = os.path.join(OPERATIONAL_DIR, fname)
        assert os.path.exists(path), f"Operational file missing: {fname}"
        assert os.path.getsize(path) > 0, f"Operational file empty: {fname}"

    # Check metadata & snapshot
    assert os.path.exists(os.path.join(METADATA_DIR, "capability_coverage_matrix.json"))
    assert os.path.exists(os.path.join(METADATA_DIR, "indian_fmcg_retail_2024.json"))
    assert os.path.exists(os.path.join(METADATA_DIR, "supermart_grocery_sales.json"))
    assert os.path.exists(os.path.join(SNAPSHOT_DIR, "manifest.json"))
    assert os.path.exists(os.path.join(SNAPSHOT_DIR, "checksums.sha256"))
    assert os.path.exists(os.path.join(SNAPSHOT_DIR, "validation_summary.json"))


# =============================================================================
# TEST 2: Schema Validation & Mathematical Invariants
# =============================================================================
def test_02_schema_normalization_and_math_invariants():
    """Validates record counts, compound key uniqueness, and Revenue/Cost/Margin invariants."""
    sales_path = os.path.join(PROCESSED_DIR, "sales_transactions.csv")
    transaction_ids = set()
    row_count = 0

    with open(sales_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            txn_id = row["transaction_id"]
            assert txn_id not in transaction_ids, f"Duplicate transaction_id: {txn_id}"
            transaction_ids.add(txn_id)

            units = int(row["units"])
            selling_price = float(row["selling_price"])
            cost_price = float(row["cost_price"])
            revenue = float(row["revenue"])
            cost = float(row["cost"])
            margin = float(row["margin"])

            # Math Invariant checks with floating tolerance 0.05
            assert abs(revenue - (units * selling_price)) < 0.05, f"Revenue mismatch in {txn_id}"
            assert abs(cost - (units * cost_price)) < 0.05, f"Cost mismatch in {txn_id}"
            assert abs(margin - (revenue - cost)) < 0.05, f"Margin mismatch in {txn_id}"

    assert row_count == 100000, f"Expected 100,000 transactions, found {row_count}"
    assert len(transaction_ids) == 100000, "Transaction IDs must be 100% unique"


# =============================================================================
# TEST 3: Customer Identity, Privacy & Communication Limitations
# =============================================================================
def test_03_customer_identity_and_communication_isolation():
    """Asserts zero customer PII in primary dataset and synthetic isolation for communication experiments."""
    sales_path = os.path.join(PROCESSED_DIR, "sales_transactions.csv")
    with open(sales_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        first_row = next(reader)
        # Ensure raw primary dataset has no customer name, email, or phone
        assert "customer_name" not in first_row
        assert "email" not in first_row
        assert "phone" not in first_row
        assert "customer_id" not in first_row
        assert "cohort_id" in first_row, "Cohort ID must be derived for demographic analysis"

    # Verify synthetic contacts isolation
    contacts_path = os.path.join(OPERATIONAL_DIR, "evaluation_contacts.json")
    with open(contacts_path, "r", encoding="utf-8") as f:
        contacts = json.load(f)
    assert len(contacts) == 50, f"Expected 50 controlled synthetic contacts, found {len(contacts)}"
    for c in contacts:
        assert c["is_synthetic_contact"] is True, "Synthetic contact flag missing"
        assert "CONTROLLED SYNTHETIC RECIPIENT" in c["disclaimer"]
        assert c["email"].endswith(".local"), "Test emails must use .local sandbox domain"

    # Verify communication limitations in metadata
    with open(os.path.join(METADATA_DIR, "indian_fmcg_retail_2024.json"), "r", encoding="utf-8") as f:
        meta = json.load(f)
    notes = meta["data_limitations_and_integrity_notes"]
    assert "zero_customer_pii" in notes


# =============================================================================
# TEST 4: Product Group Classification
# =============================================================================
def test_04_product_group_classification():
    """Asserts product groups are classified as derived analytical product group IDs (64 permutations)."""
    pg_path = os.path.join(PROCESSED_DIR, "product_groups.json")
    with open(pg_path, "r", encoding="utf-8") as f:
        product_groups = json.load(f)

    assert len(product_groups) == 64, f"Expected 64 product groups (8x8), found {len(product_groups)}"
    for pg in product_groups:
        assert pg["product_group_id"].startswith("PG-")
        assert pg["is_synthetic_permutation"] is True
        # Static table must NOT contain full-year global aggregates (prevent leakage)
        assert "median_cost" not in pg
        assert "median_selling_price" not in pg
        assert "median_margin" not in pg


@pytest.fixture(scope="module")
def shared_engine():
    """Module-scoped shared AsOfQueryEngine to avoid reloading 100k rows repeatedly."""
    return AsOfQueryEngine()


# =============================================================================
# TEST 5: Multi-Milestone Temporal Non-Leakage Test (5 Chronological Dates)
# =============================================================================
@pytest.mark.parametrize("as_of_date", [
    "2024-03-31",
    "2024-06-30",
    "2024-09-30",
    "2024-10-31",
    "2024-11-30"
])
def test_05_multi_milestone_temporal_non_leakage(as_of_date, shared_engine):
    """
    CRITICAL EVALUATION INVARIANT TEST:
    For multiple dates across 2024, executes evaluation queries on baseline engine.
    Then corrupts and purges all records after as_of_date in a test engine, and
    asserts 100% BIT-FOR-BIT IDENTICAL RESULTS.
    Proves zero temporal leakage from future transactions.
    """
    baseline_engine = shared_engine

    test_product = "PG-BEVERAGES-AMUL"
    test_cohort = "COHORT-18-25-M-LOYAL"

    # 1. Query baseline
    base_pg_aggr = baseline_engine.get_product_group_as_of_aggregates(test_product, as_of_date)
    base_cohort_aggr = baseline_engine.get_cohort_as_of_aggregates(test_cohort, as_of_date)
    base_sales_summary = baseline_engine.get_sales_summary(as_of_date)
    base_stock_levels = baseline_engine.get_latest_stock_levels(as_of_date, product_group_id=test_product)
    base_stockout = baseline_engine.predict_stockout(as_of_date, test_product, city="Kolkata", store_format="Super", lookback_days=14)

    # 2. Build a mutated database where ALL future records (> as_of_date 23:59:59) are deleted or corrupted
    mutated_conn = sqlite3.connect(":memory:")
    mutated_conn.row_factory = sqlite3.Row
    baseline_engine.conn.backup(mutated_conn)  # Exact memory clone

    as_of_ts = f"{as_of_date} 23:59:59"
    cur = mutated_conn.cursor()

    # Verify future records exist in clone before deletion
    future_sales_count = cur.execute(
        "SELECT COUNT(*) FROM sales_transactions WHERE timestamp > ?", (as_of_ts,)
    ).fetchone()[0]
    assert future_sales_count > 0, f"Dataset must have future records beyond {as_of_date} for a meaningful test"

    # Purge/corrupt all future data
    cur.execute("DELETE FROM sales_transactions WHERE timestamp > ?", (as_of_ts,))
    cur.execute("DELETE FROM inventory_snapshots WHERE snapshot_timestamp > ?", (as_of_ts,))
    mutated_conn.commit()

    # 3. Create engine with mutated connection
    mutated_engine = AsOfQueryEngine(custom_db_conn=mutated_conn)

    # 4. Rerun all queries
    mut_pg_aggr = mutated_engine.get_product_group_as_of_aggregates(test_product, as_of_date)
    mut_cohort_aggr = mutated_engine.get_cohort_as_of_aggregates(test_cohort, as_of_date)
    mut_sales_summary = mutated_engine.get_sales_summary(as_of_date)
    mut_stock_levels = mutated_engine.get_latest_stock_levels(as_of_date, product_group_id=test_product)
    mut_stockout = mutated_engine.predict_stockout(as_of_date, test_product, city="Kolkata", store_format="Super", lookback_days=14)

    # 5. Assert 100% exact equality!
    assert base_pg_aggr == mut_pg_aggr, f"Temporal leakage detected in product aggregates as of {as_of_date}!"
    assert base_cohort_aggr == mut_cohort_aggr, f"Temporal leakage detected in cohort aggregates as of {as_of_date}!"
    assert base_sales_summary == mut_sales_summary, f"Temporal leakage detected in sales summary as of {as_of_date}!"
    assert base_stock_levels == mut_stock_levels, f"Temporal leakage detected in stock levels as of {as_of_date}!"
    assert base_stockout == mut_stockout, f"Temporal leakage detected in stockout prediction as of {as_of_date}!"


# =============================================================================
# TEST 6: Capability Coverage Matrix Verification (All 25 Capabilities)
# =============================================================================
def test_06_capability_coverage_matrix():
    """Validates all 25 locked capabilities are correctly categorized under the 4 classes."""
    matrix_path = os.path.join(METADATA_DIR, "capability_coverage_matrix.json")
    with open(matrix_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    caps = data["capabilities"]
    assert len(caps) == 25, f"Expected 25 capabilities, found {len(caps)}"

    summary = data["summary"]
    assert summary["total_capabilities"] == 25
    assert summary["fully_supported_count"] == 11
    assert summary["cohort_level_partial_count"] == 4
    assert summary["operational_only_count"] == 7
    assert summary["connector_dependent_count"] == 3

    by_id = {c["capability_id"]: c for c in caps}

    # Verify specific classifications required by user
    # 1. estimate_campaign_cost -> operational-only because channel unit rates are synthetic/configuration
    assert by_id["estimate_campaign_cost"]["classification"] == "operational-only"
    assert by_id["estimate_campaign_cost"]["action_class"] == "read"

    # 2. update_customer_segment -> operational-only + approval-gated modify action
    assert by_id["update_customer_segment"]["classification"] == "operational-only"
    assert by_id["update_customer_segment"]["action_class"] == "modify"
    assert by_id["update_customer_segment"]["requires_approval"] is True

    # 3. Connector-dependent capabilities (must be exactly 3)
    connector_deps = [c["capability_id"] for c in caps if c["classification"] == "connector-dependent"]
    assert set(connector_deps) == {"place_supplier_order", "publish_social_post", "send_message_batch"}

    # 4. Cohort-level/partial capabilities (must be exactly 4)
    cohort_partials = [c["capability_id"] for c in caps if c["classification"] == "cohort-level/partial"]
    assert set(cohort_partials) == {"segment_customers", "detect_inactive_customers", "get_purchase_history", "measure_campaign_response"}


# =============================================================================
# TEST 7: Longitudinal Preservation of Transaction-Linked Inventory Observations
# =============================================================================
def test_07_transaction_linked_inventory_observations_preservation():
    """Asserts transaction-linked inventory observations are preserved point-in-time into derived evaluation snapshots over the entire year."""
    inv_path = os.path.join(PROCESSED_DIR, "inventory_snapshots.csv")
    row_count = 0
    unique_dates = set()

    with open(inv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            unique_dates.add(row["snapshot_date"])
            assert int(row["stock_on_hand"]) >= 0
            assert int(row["reorder_level"]) > 0
            assert int(row["lead_time_days"]) > 0

    assert row_count == 100000, f"Expected 100,000 snapshots, found {row_count}"
    assert len(unique_dates) >= 360, f"Expected snapshot coverage across full year (>360 dates), found {len(unique_dates)}"


# =============================================================================
# TEST 8: Operational Synthetic Configurations
# =============================================================================
def test_08_operational_synthetic_configurations():
    """Asserts hypothetical supplier catalog, business memory policies, and campaign rates."""
    # Suppliers
    with open(os.path.join(OPERATIONAL_DIR, "hypothetical_suppliers.json"), "r", encoding="utf-8") as f:
        suppliers = json.load(f)
    assert len(suppliers) == 8, f"Expected 8 hypothetical suppliers, found {len(suppliers)}"
    for s in suppliers:
        assert s["supplier_id"].startswith("SUPP-EVAL-")
        assert "HYPOTHETICAL SYNTHETIC EVALUATION ENTITY" in s["disclaimer"]

    # Policies
    with open(os.path.join(OPERATIONAL_DIR, "evaluation_policies.json"), "r", encoding="utf-8") as f:
        policies = json.load(f)
    assert policies["pricing_and_margin"]["min_margin_threshold_pct"] == 15.0
    assert policies["inventory_rules"]["low_stock_buffer_multiplier"] == 1.2
    assert policies["approval_thresholds"]["reorder_amount_requires_approval_inr"] == 25000.0

    # Campaign Rates
    with open(os.path.join(OPERATIONAL_DIR, "evaluation_campaigns.json"), "r", encoding="utf-8") as f:
        rates = json.load(f)
    assert rates["channel_unit_rates_inr"]["sms"] == 0.25
    assert rates["channel_unit_rates_inr"]["whatsapp"] == 0.85


# =============================================================================
# TEST 9: Snapshot Manifest & SHA-256 Checksums Integrity
# =============================================================================
def test_09_snapshot_manifest_and_checksums():
    """Asserts snapshot manifest and checksums.sha256 accurately reflect all produced files."""
    manifest_path = os.path.join(SNAPSHOT_DIR, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert manifest["snapshot_id"] == "supermarket_v1"
    assert manifest["total_files"] == len(manifest["files"])
    assert len(manifest["files"]) == 15

    # Verify each file against its declared sha256
    for entry in manifest["files"]:
        abs_path = os.path.join(WORKSPACE_ROOT, entry["relative_path"])
        assert os.path.exists(abs_path), f"File in manifest does not exist: {entry['relative_path']}"
        actual_hash = calculate_file_hash(abs_path)
        assert actual_hash == entry["sha256"], f"Checksum mismatch for {entry['relative_path']}"

    # Verify validation summary
    with open(os.path.join(SNAPSHOT_DIR, "validation_summary.json"), "r", encoding="utf-8") as f:
        val = json.load(f)
    assert val["status"] == "PASSED"
    assert val["checks"]["math_invariant_violations"] == 0
    assert val["checks"]["transaction_linked_inventory_observations_preserved"] is True


# =============================================================================
# TEST 10: Tamil Nadu Supermart Recurring Customer Benchmark
# =============================================================================
def test_10_tamil_nadu_recurring_customer_benchmark(shared_engine):
    """Asserts secondary dataset has 9,994 rows, 50 recurring customers, and zero inventory columns."""
    tn_path = os.path.join(PROCESSED_DIR, "tn_supermart_recurring_sales.csv")
    row_count = 0
    customers = set()

    with open(tn_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
            customers.add(row["customer_name"])
            # Assert zero inventory columns
            assert "stock_on_hand" not in row
            assert "reorder_level" not in row
            assert "lead_time_days" not in row
            # Assert ISO date format YYYY-MM-DD
            datetime.strptime(row["order_date"], "%Y-%m-%d")

    assert row_count == 9994
    assert len(customers) == 50, f"Expected 50 recurring customers, found {len(customers)}"

    # Test RFM query in as-of engine
    rfm = shared_engine.get_tn_customer_rfm("2018-12-31")
    assert len(rfm) == 50
    assert rfm[0]["order_count"] > 0
    assert rfm[0]["recency_days"] >= 0


# =============================================================================
# TEST 11: Location-Scoped Stockout Prediction Isolation (Regression Test)
# =============================================================================
def test_11_location_scoped_stockout_prediction_isolation(shared_engine):
    """
    REGRESSION TEST:
    Proves that demand velocity and stockout predictions are strictly location-aware:
    Changing/deleting transactions or inventory in a different city or store format
    cannot alter the prediction for the target location (city + store_format + product_group_id).
    """
    as_of = "2024-06-30"
    target_product = "PG-BEVERAGES-AMUL"
    target_city = "Kolkata"
    target_store_format = "Super"

    # 1. Baseline prediction on target location
    base_pred = shared_engine.predict_stockout(
        as_of=as_of,
        product_group_id=target_product,
        city=target_city,
        store_format=target_store_format,
        lookback_days=14
    )

    # Verify prediction key structure
    assert base_pred["prediction_key"]["city"] == target_city
    assert base_pred["prediction_key"]["store_format"] == target_store_format
    assert base_pred["prediction_key"]["product_group_id"] == target_product
    assert base_pred["prediction_key"]["as_of_date"] == f"{as_of} 23:59:59"

    # 2. Build a mutated database clone
    mutated_conn = sqlite3.connect(":memory:")
    mutated_conn.row_factory = sqlite3.Row
    shared_engine.conn.backup(mutated_conn)

    cur = mutated_conn.cursor()

    # Heavily alter/corrupt demand and inventory in other locations!
    # A: Delete all transactions in cities other than Kolkata
    cur.execute("DELETE FROM sales_transactions WHERE city != ?", (target_city,))
    # B: Massive surge in demand in another store format in Kolkata (Kirana/Hyper)
    cur.execute(
        "UPDATE sales_transactions SET units = 50000 WHERE city = ? AND store_format != ?",
        (target_city, target_store_format)
    )
    # C: Wipe out inventory in other store formats in Kolkata
    cur.execute(
        "UPDATE inventory_snapshots SET stock_on_hand = 0 WHERE city = ? AND store_format != ?",
        (target_city, target_store_format)
    )
    mutated_conn.commit()

    # 3. Create engine on mutated database
    mutated_engine = AsOfQueryEngine(custom_db_conn=mutated_conn)

    # 4. Rerun prediction for target location
    mut_pred = mutated_engine.predict_stockout(
        as_of=as_of,
        product_group_id=target_product,
        city=target_city,
        store_format=target_store_format,
        lookback_days=14
    )

    # 5. Assert 100% BIT-FOR-BIT IDENTICAL: changing demand in other locations has ZERO impact!
    assert base_pred == mut_pred, "Cross-location leakage detected in predict_stockout!"
    assert base_pred["units_sold_in_window"] == mut_pred["units_sold_in_window"]
    assert base_pred["daily_burn_rate"] == mut_pred["daily_burn_rate"]
    assert base_pred["total_stock_on_hand"] == mut_pred["total_stock_on_hand"]
    assert base_pred["predicted_stockout_days"] == mut_pred["predicted_stockout_days"]
    assert base_pred["stockout_risk"] == mut_pred["stockout_risk"]


# =============================================================================
# TEST 12: Chronological Evaluation Split Enforcement
# =============================================================================
def test_12_chronological_evaluation_split_enforcement(shared_engine):
    """
    RESEARCH INTEGRITY & EVALUATION SPLIT TEST:
    Verifies the approved chronological evaluation split:
      - Calibration/Baseline: 2024-01-01 through 2024-09-30 (75,119 records)
      - Held-out Evaluation:  2024-10-01 through 2024-12-30 (24,881 records)
    Proves:
      1. Calibration data CANNOT include Oct-Dec records.
      2. Held-out evaluation data CANNOT include Jan-Sep records.
      3. No random shuffling crosses the temporal boundary (mutually exclusive sets, 0 intersection, 100k union).
      4. As-of queries during the evaluation window remain bounded by the evaluation timestamp (cannot peek further into future).
    """
    cur = shared_engine.conn.cursor()

    # 1. Retrieve calibration partition (<= 2024-09-30 23:59:59)
    cur.execute("SELECT transaction_id, date, timestamp FROM sales_transactions WHERE timestamp <= '2024-09-30 23:59:59'")
    cal_rows = cur.fetchall()
    cal_count = len(cal_rows)
    assert cal_count == 75119, f"Expected 75,119 calibration records, found {cal_count}"

    # Assert calibration data CANNOT include Oct-Dec records
    oct_dec_in_cal = [r for r in cal_rows if r["date"] >= "2024-10-01"]
    assert len(oct_dec_in_cal) == 0, f"Leakage: calibration partition contains {len(oct_dec_in_cal)} Oct-Dec records!"

    # 2. Retrieve held-out evaluation partition (>= 2024-10-01 00:00:00)
    cur.execute("SELECT transaction_id, date, timestamp FROM sales_transactions WHERE timestamp >= '2024-10-01 00:00:00'")
    eval_rows = cur.fetchall()
    eval_count = len(eval_rows)
    assert eval_count == 24881, f"Expected 24,881 held-out evaluation records, found {eval_count}"

    # Assert evaluation data CANNOT include Jan-Sep records
    jan_sep_in_eval = [r for r in eval_rows if r["date"] <= "2024-09-30"]
    assert len(jan_sep_in_eval) == 0, f"Leakage: evaluation partition contains {len(jan_sep_in_eval)} Jan-Sep records!"

    # 3. Assert NO random shuffling crosses the temporal boundary
    cal_ids = {r["transaction_id"] for r in cal_rows}
    eval_ids = {r["transaction_id"] for r in eval_rows}

    # Disjoint partition check
    intersection = cal_ids.intersection(eval_ids)
    assert len(intersection) == 0, f"Temporal boundary violation: {len(intersection)} records exist in both sets!"
    assert len(cal_ids) + len(eval_ids) == 100000, "Split must cover 100% of dataset records without leakage"

    # Same check for inventory observations
    cur.execute("SELECT snapshot_id, snapshot_date FROM inventory_snapshots WHERE snapshot_timestamp <= '2024-09-30 23:59:59'")
    cal_inv = cur.fetchall()
    cur.execute("SELECT snapshot_id, snapshot_date FROM inventory_snapshots WHERE snapshot_timestamp >= '2024-10-01 00:00:00'")
    eval_inv = cur.fetchall()
    assert len(cal_inv) == 75119
    assert len(eval_inv) == 24881
    assert len([r for r in cal_inv if r["snapshot_date"] >= "2024-10-01"]) == 0
    assert len([r for r in eval_inv if r["snapshot_date"] <= "2024-09-30"]) == 0

    # 4. Assert as-of queries during held-out evaluation remain strictly bounded by evaluation timestamp
    # Test query at 2024-10-31: must NOT see records from November or December
    test_as_of = "2024-10-31"
    summary_oct31 = shared_engine.get_sales_summary(as_of=test_as_of)
    
    # Query database directly for records with timestamp <= 2024-10-31 23:59:59
    cur.execute("SELECT COUNT(*), SUM(units), SUM(revenue) FROM sales_transactions WHERE timestamp <= '2024-10-31 23:59:59'")
    direct_row = cur.fetchone()
    assert summary_oct31["transaction_count"] == direct_row[0]
    assert summary_oct31["total_units"] == direct_row[1]
    assert summary_oct31["total_revenue"] == round(direct_row[2], 2)

    # Prove that records between 2024-11-01 and 2024-12-30 are completely inaccessible
    cur.execute("SELECT COUNT(*) FROM sales_transactions WHERE timestamp > '2024-10-31 23:59:59'")
    future_records_count = cur.fetchone()[0]
    assert future_records_count > 0, "Future records must exist in held-out window"
    # The summary count + future count must equal total dataset
    assert summary_oct31["transaction_count"] + future_records_count == 100000
