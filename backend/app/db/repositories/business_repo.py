import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, func
from backend.app.db.repositories.base import BaseTenantRepository
from backend.app.db.models.domain import Customer, Product, Order, OrderItem, Invoice


class BusinessRepository(BaseTenantRepository[Any]):
    """Tenant-scoped domain repository for sales, customers, products, and invoices."""

    def get_sales_aggregation(
        self,
        start_date: datetime,
        end_date: datetime,
        category_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Calculates gross sales, net sales, order volume, and AOV over a date window."""
        stmt = select(
            func.coalesce(func.sum(Order.gross_amount), 0.0).label("total_gross"),
            func.coalesce(func.sum(Order.net_amount), 0.0).label("total_net"),
            func.count(Order.order_id).label("total_orders")
        ).where(
            and_(
                Order.business_id == self.business_id,
                Order.order_date >= start_date,
                Order.order_date <= end_date,
                Order.status == "COMPLETED"
            )
        )
        row = self.db.execute(stmt).first()
        total_gross = float(row[0]) if row else 0.0
        total_net = float(row[1]) if row else 0.0
        total_orders = int(row[2]) if row else 0
        aov = (total_net / total_orders) if total_orders > 0 else 0.0

        # Query top product IDs
        item_stmt = select(
            OrderItem.product_id,
            func.sum(OrderItem.quantity).label("qty")
        ).where(
            OrderItem.business_id == self.business_id
        ).group_by(OrderItem.product_id).order_by(func.sum(OrderItem.quantity).desc()).limit(5)
        top_products = [r[0] for r in self.db.execute(item_stmt).all()]

        return {
            "total_gross_sales": round(total_gross, 2),
            "total_net_sales": round(total_net, 2),
            "total_orders": total_orders,
            "average_order_value": round(aov, 2),
            "top_product_ids": top_products or ["PROD_DEMO_01"]
        }

    def get_profit_aggregation(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> Dict[str, Any]:
        """Calculates tenant-isolated gross revenue, total costs, net profit, and profit margin."""
        stmt = select(
            func.coalesce(func.sum(Order.net_amount), 0.0)
        ).where(
            and_(
                Order.business_id == self.business_id,
                Order.order_date >= start_date,
                Order.order_date <= end_date,
                Order.status == "COMPLETED"
            )
        )
        gross_rev = float(self.db.scalar(stmt) or 0.0)

        cost_stmt = select(
            func.coalesce(func.sum(OrderItem.quantity * Product.unit_cost), 0.0)
        ).select_from(
            OrderItem
        ).join(
            Product,
            and_(Product.product_id == OrderItem.product_id, Product.business_id == self.business_id)
        ).join(
            Order,
            and_(Order.order_id == OrderItem.order_id, Order.business_id == self.business_id)
        ).where(
            and_(
                OrderItem.business_id == self.business_id,
                Order.order_date >= start_date,
                Order.order_date <= end_date,
                Order.status == "COMPLETED"
            )
        )
        total_costs = float(self.db.scalar(cost_stmt) or 0.0)
        net_profit = gross_rev - total_costs
        margin_pct = (net_profit / gross_rev * 100.0) if gross_rev > 0 else 0.0

        return {
            "gross_revenue": round(gross_rev, 2),
            "total_costs": round(total_costs, 2),
            "net_profit": round(net_profit, 2),
            "profit_margin_pct": round(margin_pct, 1)
        }

    def get_inactive_customers(
        self,
        inactive_days: int = 60,
        min_prior_orders: int = 0,
        limit: int = 500
    ) -> Dict[str, Any]:
        """Identifies customers who have not placed an order within inactive_days."""
        threshold_date = datetime.now(timezone.utc) - timedelta(days=inactive_days)

        stmt = select(Customer).where(
            and_(
                Customer.business_id == self.business_id,
                Customer.order_count >= min_prior_orders,
                Customer.last_order_date <= threshold_date
            )
        ).limit(limit)

        customers = list(self.db.scalars(stmt).all())
        customer_ids = [c.customer_id for c in customers]

        # Calculate average days inactive
        now = datetime.now(timezone.utc)
        if customers:
            total_inactive_days = sum(
                (now - c.last_order_date).days for c in customers if c.last_order_date
            )
            avg_inactive = total_inactive_days / len(customers)
        else:
            avg_inactive = 0.0

        return {
            "inactive_count": len(customer_ids),
            "customer_ids": customer_ids,
            "average_days_inactive": round(avg_inactive, 1)
        }

    def update_customer_segment(
        self,
        customer_ids: List[str],
        target_segment_tag: str,
        action: str = "add"
    ) -> Dict[str, Any]:
        """Updates segment tags on target customer records."""
        stmt = select(Customer).where(
            and_(
                Customer.business_id == self.business_id,
                Customer.customer_id.in_(customer_ids)
            )
        )
        customers = self.db.scalars(stmt).all()
        updated_count = 0

        for c in customers:
            tags = list(c.segment_tags or [])
            if action == "add":
                if target_segment_tag not in tags:
                    tags.append(target_segment_tag)
                    c.segment_tags = tags
                    updated_count += 1
            elif action == "remove":
                if target_segment_tag in tags:
                    tags.remove(target_segment_tag)
                    c.segment_tags = tags
                    updated_count += 1
            elif action == "replace":
                c.segment_tags = [target_segment_tag]
                updated_count += 1

        self.db.commit()
        return {
            "updated_customer_count": updated_count,
            "segment_tag_applied": target_segment_tag,
            "status": "SUCCESS"
        }

    def get_stock_levels(
        self,
        product_ids: Optional[List[str]] = None,
        category_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Queries on-hand stock quantities."""
        conditions = [Product.business_id == self.business_id]
        if product_ids:
            conditions.append(Product.product_id.in_(product_ids))
        if category_id:
            conditions.append(Product.category_id == category_id)

        stmt = select(Product).where(and_(*conditions))
        products = list(self.db.scalars(stmt).all())

        items = [
            {
                "product_id": p.product_id,
                "sku": p.sku,
                "name": p.name,
                "current_stock": p.current_stock,
                "reorder_threshold": p.reorder_threshold,
                "unit_cost": float(p.unit_cost)
            }
            for p in products
        ]
        return {
            "total_products_checked": len(items),
            "items": items
        }

    def seed_demo_data(self):
        """Seeds initial mock business data for testing if tenant data is absent."""
        from backend.app.db.models.core import Business
        biz_exists = self.db.scalars(
            select(Business).where(Business.business_id == self.business_id)
        ).first()
        if not biz_exists:
            biz = Business(
                business_id=self.business_id,
                name=f"Business {str(self.business_id)[:8]}",
                slug=f"biz-{str(self.business_id)[:8]}"
            )
            self.db.add(biz)
            self.db.flush()

        # Check if already seeded
        existing = self.db.scalars(
            select(Customer).where(Customer.business_id == self.business_id)
        ).first()
        if existing:
            return

        now = datetime.now(timezone.utc)


        # 1. Customers
        c1 = Customer(
            customer_id="cust_001",
            business_id=self.business_id,
            name="Alice Smith",
            email="alice@example.com",
            phone="555-0101",
            segment_tags=["retail"],
            last_order_date=now - timedelta(days=95),  # Inactive (>60 days)
            total_spend=450.00,
            order_count=3
        )
        c2 = Customer(
            customer_id="cust_002",
            business_id=self.business_id,
            name="Bob Jones",
            email="bob@example.com",
            phone="555-0102",
            segment_tags=["retail"],
            last_order_date=now - timedelta(days=70),  # Inactive (>60 days)
            total_spend=210.00,
            order_count=2
        )
        c3 = Customer(
            customer_id="cust_003",
            business_id=self.business_id,
            name="Carol White",
            email="carol@example.com",
            phone="555-0103",
            segment_tags=["vip"],
            last_order_date=now - timedelta(days=10),  # Active
            total_spend=1200.00,
            order_count=8
        )
        self.db.add_all([c1, c2, c3])

        # 2. Products
        p1 = Product(
            product_id="prod_001",
            business_id=self.business_id,
            sku="SKU-CHAIR-01",
            name="Ergonomic Desk Chair",
            category_id="furniture",
            current_stock=4,
            reorder_threshold=10,
            unit_cost=85.00,
            retail_price=160.00
        )
        p2 = Product(
            product_id="prod_002",
            business_id=self.business_id,
            sku="SKU-DESK-01",
            name="Standing Desk Converter",
            category_id="furniture",
            current_stock=15,
            reorder_threshold=5,
            unit_cost=120.00,
            retail_price=240.00
        )
        self.db.add_all([p1, p2])

        # 3. Orders (last month)
        o1 = Order(
            order_id="ord_001",
            business_id=self.business_id,
            customer_id="cust_003",
            order_date=now - timedelta(days=20),
            gross_amount=320.00,
            discount_amount=20.00,
            net_amount=300.00,
            status="COMPLETED"
        )
        o2 = Order(
            order_id="ord_002",
            business_id=self.business_id,
            customer_id="cust_003",
            order_date=now - timedelta(days=15),
            gross_amount=240.00,
            discount_amount=0.00,
            net_amount=240.00,
            status="COMPLETED"
        )
        self.db.add_all([o1, o2])

        # 4. Order items
        i1 = OrderItem(
            business_id=self.business_id,
            order_id="ord_001",
            product_id="prod_001",
            quantity=2,
            unit_price=160.00,
            total_price=320.00
        )
        i2 = OrderItem(
            business_id=self.business_id,
            order_id="ord_002",
            product_id="prod_002",
            quantity=1,
            unit_price=240.00,
            total_price=240.00
        )
        self.db.add_all([i1, i2])

        self.db.commit()
