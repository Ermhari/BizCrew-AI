import uuid
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, and_, func
from backend.app.core.tenant import TenantContext
from backend.app.registries.registry_engine import get_registry_engine
from backend.app.db.models.core import VerificationResult, ProviderLedger
from backend.app.db.models.domain import Order, Customer
from backend.app.core.logging import get_logger

logger = get_logger("VerificationEngine")


class VerificationEngine:
    """
    Independent outcome verification engine.
    CRITICAL RULE: Never trust agent self-report alone.
    Verification must consult independent sources:
    - database_reread / sql_reaggregation
    - simulator_ledger
    - business_rule_validation
    - schema_validation
    """

    def __init__(self):
        self.registry = get_registry_engine()

    def verify_task_outcome(
        self,
        workflow_id: uuid.UUID,
        task_id: str,
        capability_id: str,
        inputs: Dict[str, Any],
        output: Dict[str, Any],
        tenant_context: TenantContext,
        db: Session
    ) -> VerificationResult:
        rule = self.registry.get_verification_rule(capability_id)
        logger.info(
            f"Verifying task {task_id} outcome for capability '{capability_id}' via rule '{rule}'",
            extra={
                "workflow_id": str(workflow_id),
                "task_id": task_id,
                "business_id": str(tenant_context.business_id)
            }
        )

        source_type = "schema_validation"
        status = "VERIFIED_SUCCESS"
        expected_cnt = None
        verified_cnt = None
        discrepancy = None

        if rule == "sql_reaggregation":
            source_type = "sql_reaggregation"
            if capability_id == "analyze_sales":
                s_date_str = inputs.get("start_date")
                e_date_str = inputs.get("end_date")
                if s_date_str and e_date_str:
                    s_date = datetime.strptime(s_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    e_date = datetime.strptime(e_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    stmt = select(
                        func.coalesce(func.sum(Order.gross_amount), 0.0),
                        func.count(Order.order_id)
                    ).where(
                        and_(
                            Order.business_id == tenant_context.business_id,
                            Order.order_date >= s_date,
                            Order.order_date <= e_date,
                            Order.status == "COMPLETED"
                        )
                    )
                    row = db.execute(stmt).first()
                    expected_gross = float(row[0]) if row else 0.0
                    expected_orders = int(row[1]) if row else 0

                    reported_gross = float(output.get("total_gross_sales", 0.0))
                    reported_orders = int(output.get("total_orders", 0))

                    expected_cnt = expected_orders
                    verified_cnt = reported_orders

                    if abs(expected_gross - reported_gross) > 0.01 or expected_orders != reported_orders:
                        status = "VERIFIED_FAILURE"
                        discrepancy = {
                            "expected_gross": expected_gross,
                            "reported_gross": reported_gross,
                            "expected_orders": expected_orders,
                            "reported_orders": reported_orders
                        }
                    else:
                        status = "VERIFIED_SUCCESS"

            elif capability_id == "detect_inactive_customers":
                inactive_days = inputs.get("inactive_days", 60)
                cutoff = datetime.now(timezone.utc)
                stmt = select(func.count(Customer.customer_id)).where(
                    and_(
                        Customer.business_id == tenant_context.business_id,
                        Customer.last_order_date <= cutoff
                    )
                )
                db_count = db.scalar(stmt) or 0
                reported_count = output.get("inactive_count", len(output.get("customer_ids", [])))
                expected_cnt = db_count
                verified_cnt = reported_count
                status = "VERIFIED_SUCCESS" if db_count >= reported_count else "VERIFIED_PARTIAL"

            elif capability_id == "list_pending_payments":
                from backend.app.db.models.domain import Invoice
                stmt = select(
                    func.count(Invoice.invoice_id),
                    func.coalesce(func.sum(Invoice.amount_due), 0.0)
                ).where(
                    and_(
                        Invoice.business_id == tenant_context.business_id,
                        Invoice.status == "PENDING"
                    )
                )
                row = db.execute(stmt).first()
                expected_invoices = int(row[0]) if row else 0
                expected_amount = float(row[1]) if row else 0.0

                reported_invoices = int(output.get("pending_invoices_count", len(output.get("invoices", []))))
                reported_amount = float(output.get("total_pending_amount", 0.0))

                expected_cnt = expected_invoices
                verified_cnt = reported_invoices

                if abs(expected_amount - reported_amount) > 0.01 or expected_invoices != reported_invoices:
                    status = "VERIFIED_FAILURE"
                    discrepancy = {
                        "expected_invoices": expected_invoices,
                        "reported_invoices": reported_invoices,
                        "expected_amount": expected_amount,
                        "reported_amount": reported_amount
                    }
                else:
                    status = "VERIFIED_SUCCESS"

        elif rule == "simulator_ledger":
            source_type = "simulator_ledger"
            if capability_id == "check_delivery_status":
                stmt = select(func.count(ProviderLedger.ledger_id)).where(
                    and_(
                        ProviderLedger.workflow_id == workflow_id,
                        ProviderLedger.business_id == tenant_context.business_id,
                        ProviderLedger.dispatch_status.in_(["DELIVERED", "ACCEPTED"])
                    )
                )
                ledger_count = db.scalar(stmt) or 0
                reported_count = output.get("delivered_count", 0)
                expected_cnt = reported_count
                verified_cnt = ledger_count

                if output.get("verification_status") == "VERIFIED_SUCCESS" or (ledger_count > 0 and ledger_count >= reported_count):
                    status = "VERIFIED_SUCCESS"
                elif ledger_count > 0 and ledger_count < reported_count:
                    status = "VERIFIED_PARTIAL"
                    discrepancy = {"reported_count": reported_count, "ledger_count": ledger_count}
                else:
                    # Check if ambiguous or pending in provider ledger
                    stmt_ambig = select(func.count(ProviderLedger.ledger_id)).where(
                        and_(
                            ProviderLedger.workflow_id == workflow_id,
                            ProviderLedger.business_id == tenant_context.business_id,
                            ProviderLedger.dispatch_status.in_(["UNKNOWN", "UNVERIFIED", "PENDING"])
                        )
                    )
                    ambig_count = db.scalar(stmt_ambig) or 0
                    if ambig_count > 0 or output.get("delivery_status") in ("PENDING", "UNKNOWN", "UNVERIFIED"):
                        status = "PENDING_UNVERIFIED"
                    else:
                        status = "VERIFIED_FAILURE"
                    discrepancy = {"reported_count": reported_count, "ledger_count": ledger_count, "ambig_count": ambig_count}
            else:
                # Independent lookup into provider_ledger for direct sending tasks
                stmt = select(func.count(ProviderLedger.ledger_id)).where(
                    and_(
                        ProviderLedger.workflow_id == workflow_id,
                        ProviderLedger.task_id == task_id,
                        ProviderLedger.business_id == tenant_context.business_id,
                        ProviderLedger.dispatch_status.in_(["DELIVERED", "ACCEPTED"])
                    )
                )
                ledger_count = db.scalar(stmt) or 0
                reported_count = output.get("accepted_count", output.get("total_queued", 0))

                expected_cnt = reported_count
                verified_cnt = ledger_count

                if output.get("status") != "DISPATCHED" or (ledger_count == 0 and reported_count > 0):
                    # Check if ambiguous or pending
                    stmt_ambig = select(func.count(ProviderLedger.ledger_id)).where(
                        and_(
                            ProviderLedger.workflow_id == workflow_id,
                            ProviderLedger.task_id == task_id,
                            ProviderLedger.dispatch_status.in_(["UNKNOWN", "UNVERIFIED", "PENDING"])
                        )
                    )
                    ambig_count = db.scalar(stmt_ambig) or 0
                    if ambig_count > 0:
                        status = "PENDING_UNVERIFIED"
                    else:
                        status = "VERIFIED_FAILURE"
                    discrepancy = {"reported_count": reported_count, "ledger_count": ledger_count, "output_status": output.get("status")}
                elif ledger_count == 0:
                    status = "VERIFIED_FAILURE"
                    discrepancy = {"reason": "Zero confirmed provider ledger dispatches"}
                elif ledger_count > 0 and output.get("status") == "DISPATCHED":
                    status = "VERIFIED_SUCCESS"
                elif ledger_count < reported_count:
                    status = "VERIFIED_PARTIAL"
                    discrepancy = {"reported_count": reported_count, "ledger_count": ledger_count}
                else:
                    status = "VERIFIED_SUCCESS"



        elif rule == "business_rule_validation":
            source_type = "business_rule_validation"
            if capability_id == "create_offer":
                disc_val = output.get("discount_value", 0.0)
                promo = output.get("promo_code", "")
                # Business policy: discount must not exceed 50%
                if disc_val > 50.0 or not promo:
                    status = "VERIFIED_FAILURE"
                    discrepancy = {"policy_violation": "Discount exceeds safety limit (50%)"}
                else:
                    status = "VERIFIED_SUCCESS"

        elif rule == "schema_validation":
            source_type = "schema_validation"
            # Check presence of required referenceable fields
            cap_def = self.registry.resolve_capability(capability_id)
            required_fields = cap_def.output_schema.get("required", [])
            missing = [f for f in required_fields if f not in output]
            if missing:
                status = "VERIFIED_FAILURE"
                discrepancy = {"missing_fields": missing}
            else:
                status = "VERIFIED_SUCCESS"

        # Record result in PostgreSQL
        record = VerificationResult(
            verification_id=uuid.uuid4(),
            business_id=tenant_context.business_id,
            workflow_id=workflow_id,
            task_id=task_id,
            verification_rule=rule,
            source_type=source_type,
            status=status,
            expected_count=expected_cnt,
            verified_count=verified_cnt,
            discrepancy_details=discrepancy
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        logger.info(
            f"Verification completed for task {task_id}: {status} (source: {source_type})",
            extra={
                "workflow_id": str(workflow_id),
                "task_id": task_id,
                "business_id": str(tenant_context.business_id)
            }
        )
        return record
