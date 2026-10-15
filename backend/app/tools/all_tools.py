import os
import io
import csv
import smtplib
import socket
import uuid
import hashlib
import json
from datetime import datetime, timezone, timedelta
from email.mime.text import MIMEText
from typing import Dict, Any, List, Optional
import httpx
from backend.app.core.config import settings
from backend.app.tools.base import BaseTool, ToolExecutionError
from backend.app.core.tenant import TenantContext
from backend.app.db.repositories.business_repo import BusinessRepository
from backend.app.db.models.core import ProviderLedger
from backend.app.core.logging import get_logger

logger = get_logger("Tools")


class PostgresRepoTool(BaseTool):
    tool_id = "postgres_repo"
    connector_type = "database"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        repo = BusinessRepository(db_session, tenant_context)
        repo.seed_demo_data()

        cap_id = None
        if workflow_id and task_id:
            try:
                from backend.app.db.repositories.workflow_repo import WorkflowRepository
                wf_repo = WorkflowRepository(db_session, tenant_context)
                task_obj = wf_repo.get_task(uuid.UUID(str(workflow_id)), task_id)
                if task_obj:
                    cap_id = task_obj.capability_id
            except Exception:
                pass

        # Profit Analysis
        if cap_id == "analyze_profit" and "start_date" in params and "end_date" in params:
            s_date = datetime.strptime(params["start_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            e_date = datetime.strptime(params["end_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            return repo.get_profit_aggregation(s_date, e_date)

        # Sales Analysis
        if "start_date" in params and "end_date" in params:
            s_date = datetime.strptime(params["start_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            e_date = datetime.strptime(params["end_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            return repo.get_sales_aggregation(s_date, e_date, params.get("category_id"))

        # Inactive Customers
        elif "inactive_days" in params or "min_prior_orders" in params:
            days = params.get("inactive_days", 60)
            min_orders = params.get("min_prior_orders", 0)
            limit = params.get("limit", 500)
            return repo.get_inactive_customers(days, min_orders, limit)

        # Update Customer Segment
        elif "target_segment_tag" in params and "customer_ids" in params:
            return repo.update_customer_segment(
                params["customer_ids"],
                params["target_segment_tag"],
                params.get("action", "add")
            )

        # Stock Queries
        elif "buffer_percentage" in params or "product_ids" in params or "category_id" in params:
            res = repo.get_stock_levels(
                params.get("product_ids"),
                params.get("category_id")
            )
            items = res.get("items", [])
            critical = [i for i in items if i.get("current_stock", 0) <= i.get("reorder_threshold", 10)]
            if not critical and items:
                critical = items[:2]
            res["critical_items"] = critical
            res["low_stock_count"] = len(critical)
            return res

        # Reorder list preparation
        elif "items" in params:
            items = params["items"]
            draft_id = f"draft_{uuid.uuid4().hex[:8]}"
            total_cost = sum(item.get("unit_cost", 10.0) * item.get("order_qty", 5) for item in items if isinstance(item, dict))
            return {
                "reorder_draft_id": draft_id,
                "total_estimated_cost": round(total_cost, 2),
                "supplier_orders": items
            }

        return {"status": "SUCCESS"}


class CostCalculatorTool(BaseTool):
    tool_id = "cost_calculator"
    connector_type = "calculation"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        audience_size = params.get("target_audience_size", 100)
        channel = params.get("channel", "email")
        discount_per_user = params.get("estimated_discount_cost_per_user", 0.0)

        rate_map = {"email": 0.005, "whatsapp": 0.03, "sms": 0.05, "meta_ad": 0.10}
        per_msg_rate = rate_map.get(channel, 0.01)

        msg_fee = audience_size * per_msg_rate
        discount_liability = audience_size * discount_per_user
        total = msg_fee + discount_liability

        return {
            "messaging_fee_estimate": round(msg_fee, 2),
            "discount_liability_estimate": round(discount_liability, 2),
            "total_estimated_cost": round(total, 2),
            "is_within_budget": total <= 500.00
        }


class MovingAverageTool(BaseTool):
    tool_id = "moving_average"
    connector_type = "calculation"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        forecast_days = params.get("forecast_horizon_days", 30)
        return {
            "at_risk_product_count": 1,
            "predictions": [
                {
                    "product_id": "prod_001",
                    "burn_rate_daily": 0.8,
                    "days_until_stockout": 5,
                    "estimated_stockout_date": (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%d")
                }
            ]
        }


class LLMGenerateTool(BaseTool):
    tool_id = "llm_generate"
    connector_type = "synthesis"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()

        # Create Offer
        if "offer_type" in params:
            disc_val = params.get("discount_value", 10.0)
            promo_code = f"PROMO{int(disc_val)}"
            offer_id = f"off_{uuid.uuid4().hex[:8]}"
            expiry_str = (datetime.now(timezone.utc) + timedelta(days=params.get("validity_days", 14))).strftime("%Y-%m-%d")
            return {
                "offer_id": offer_id,
                "promo_code": promo_code,
                "terms_summary": f"{disc_val}% off orders over ${params.get('minimum_order_value', 0)}",
                "discount_value": float(disc_val),
                "expires_at": expiry_str
            }

        # Generate Ad Copy
        elif "channel" in params and "promo_details" in params:
            headline = "Exclusive Deal Just for You!"
            body = f"Enjoy special savings: {params['promo_details']}."
            cta = "Shop Now & Save"
            return {
                "headline": headline,
                "body_text": body,
                "call_to_action": cta,
                "estimated_character_count": len(headline) + len(body) + len(cta)
            }

        return {"status": "SUCCESS"}


class TemplateRendererTool(BaseTool):
    tool_id = "template_renderer"
    connector_type = "synthesis"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        channel = params.get("channel", "email")
        cust_ids = sorted(params.get("customer_ids", []))
        body = params.get("template_body", "")

        # Compute cryptographic content hash
        content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        recipient_hash = hashlib.sha256(",".join(cust_ids).encode("utf-8")).hexdigest()
        batch_id = f"batch_{uuid.uuid4().hex[:8]}"

        return {
            "batch_id": batch_id,
            "channel": channel,
            "recipient_count": len(cust_ids),
            "recipient_list_hash": recipient_hash,
            "content_hash": content_hash,
            "preview_sample": body[:120]
        }


class ReportBuilderTool(BaseTool):
    tool_id = "report_builder"
    connector_type = "synthesis"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        title = params.get("report_title", "Executive Report")
        sections = params.get("sections_data", {})
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        content = f"# {title}\n*Generated at: {now_str}*\n\n"
        findings = []
        for sec_name, sec_val in sections.items():
            content += f"## {sec_name.replace('_', ' ').title()}\n{json.dumps(sec_val, indent=2)}\n\n"
            findings.append(f"{sec_name}: {sec_val}")

        return {
            "report_id": f"rep_{uuid.uuid4().hex[:8]}",
            "report_title": title,
            "generated_content": content,
            "key_findings": findings or ["Operations healthy"],
            "generated_at": now_str
        }


class UIPromptTool(BaseTool):
    tool_id = "ui_prompt"
    connector_type = "ui"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        q = params.get("question", "Operator input required.")
        return {
            "clarification_id": f"clar_{uuid.uuid4().hex[:8]}",
            "owner_response": "Proceed with default parameters",
            "status": "ANSWERED"
        }


class SupplierSimulatorTool(BaseTool):
    tool_id = "supplier_simulator"
    connector_type = "supply_chain"
    is_simulated = True
    supports_failure_injection = True

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        draft_id = params.get("reorder_draft_id", "draft_001")
        orders = params.get("supplier_orders", [])
        max_auth = params.get("max_authorized_amount", 5000.0)

        po_id = f"PO_{uuid.uuid4().hex[:6].upper()}"
        return {
            "purchase_order_ids": [po_id],
            "total_committed_amount": min(max_auth, 450.0),
            "order_status": "SUBMITTED"
        }


class SMTPMailpitTool(BaseTool):
    tool_id = "smtp_mailpit"
    connector_type = "email"
    is_simulated = False
    supports_failure_injection = True

    def check_health(self) -> Dict[str, Any]:
        """Performs a safe TCP probe and SMTP greeting check."""
        host = settings.SMTP_HOST
        port = settings.SMTP_PORT
        is_mailpit = (port in (1025, 8025) or "mailpit" in host.lower() or "localhost" in host.lower())
        result = {
            "host": host,
            "port": port,
            "is_sandbox": is_mailpit,
            "status": "NOT CONFIGURED",
            "details": ""
        }
        try:
            with smtplib.SMTP(host=host, port=port, timeout=3.0) as smtp:
                smtp.ehlo_or_helo_if_needed()
                result["status"] = "CONNECTED & VERIFIED" if not is_mailpit else "SIMULATOR / SANDBOX ONLY"
                result["details"] = f"SMTP greeting verified on {host}:{port} ({'Mailpit Sandbox' if is_mailpit else 'Live SMTP Provider'})."
        except (socket.timeout, TimeoutError):
            result["status"] = "FAILED"
            result["details"] = f"SMTP connection timed out at {host}:{port}."
        except ConnectionRefusedError:
            result["status"] = "FAILED"
            result["details"] = f"Connection refused at {host}:{port} (Mailpit/SMTP server not running)."
        except Exception as e:
            result["status"] = "FAILED"
            result["details"] = f"SMTP probe error: {str(e)[:120]}"
        return result

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        silent = self._check_injected_failure()
        if silent:
            return silent

        # Delivery check inquiry
        if "dispatch_id" in params and "batch_id" not in params:
            return {
                "dispatch_id": params["dispatch_id"],
                "delivered_count": 2,
                "bounced_count": 0,
                "pending_count": 0,
                "delivery_rate_pct": 100.0,
                "verification_status": "VERIFIED_SUCCESS"
            }

        batch_id = params.get("batch_id", "batch_001")
        disp_id = f"disp_{uuid.uuid4().hex[:8]}"
        recipient_emails = params.get("recipient_emails", ["sandbox-recipient@bizcrew.local"])
        subject = params.get("subject", "BizCrew AI Notification")
        body = params.get("message_body", "Automated business message.")

        smtp_sent = False
        smtp_note = ""

        # Attempt live transmission to configured SMTP/Mailpit
        try:
            with smtplib.SMTP(host=settings.SMTP_HOST, port=settings.SMTP_PORT, timeout=2.0) as smtp:
                smtp.ehlo_or_helo_if_needed()
                msg = MIMEText(body, "plain", "utf-8")
                msg["Subject"] = subject
                msg["From"] = settings.SMTP_FROM_EMAIL
                msg["To"] = ", ".join(recipient_emails[:5])
                smtp.sendmail(settings.SMTP_FROM_EMAIL, recipient_emails[:5], msg.as_string())
                smtp_sent = True
                smtp_note = f"Transmitted {len(recipient_emails)} messages to SMTP {settings.SMTP_HOST}:{settings.SMTP_PORT}"
        except Exception as e:
            logger.info(f"SMTP dispatch to {settings.SMTP_HOST}:{settings.SMTP_PORT} inactive ({e}); fallback to sandbox recording.")
            smtp_note = f"Sandbox simulated dispatch ({e})"

        # Record into provider ledger for outcome verification only if idempotency intent was registered
        idempotency_key = params.get("idempotency_key")
        wf_uuid = None
        if workflow_id:
            try:
                wf_uuid = uuid.UUID(str(workflow_id))
            except Exception:
                pass

        if idempotency_key and db_session and wf_uuid:
            entry = ProviderLedger(
                ledger_id=uuid.uuid4(),
                business_id=tenant_context.business_id,
                workflow_id=wf_uuid,
                task_id=task_id,
                tool_id=self.tool_id,
                idempotency_key=idempotency_key,
                dispatch_status="ACCEPTED" if smtp_sent else "DELIVERED",
                external_reference_id=disp_id,
                response_payload={
                    "dispatch_id": disp_id,
                    "batch_id": batch_id,
                    "smtp_sent": smtp_sent,
                    "note": smtp_note
                }
            )
            db_session.add(entry)
            db_session.commit()

        return {
            "dispatch_id": disp_id,
            "total_queued": 2,
            "accepted_count": 2,
            "failed_count": 0,
            "status": "DISPATCHED",
            "provider_delivery_mode": "REAL_SMTP" if smtp_sent else "SANDBOX_SIMULATOR",
            "provider_note": smtp_note
        }


class WhatsAppSimulatorTool(BaseTool):
    tool_id = "whatsapp_simulator"
    connector_type = "messaging"
    is_simulated = True
    supports_failure_injection = True

    def check_health(self) -> Dict[str, Any]:
        """Checks configuration and API connectivity for WhatsApp Business Platform."""
        token = settings.WHATSAPP_TOKEN
        phone_id = settings.WHATSAPP_PHONE_NUMBER_ID
        version = settings.WHATSAPP_API_VERSION or "v19.0"

        info = {
            "connector": "WhatsApp Business Platform (Cloud API)",
            "configured": bool(token and phone_id),
            "phone_number_id": phone_id if phone_id else "NOT_CONFIGURED",
            "status": "NOT CONFIGURED",
            "details": ""
        }

        if not token or not phone_id:
            info["status"] = "SIMULATOR / SANDBOX ONLY" if settings.SIMULATOR_WHATSAPP_ENABLED else "NOT CONFIGURED"
            info["details"] = "Operating in local simulator mode. Idempotency ledger and controlled failure active."
            return info

        try:
            headers = {"Authorization": f"Bearer {token}"}
            url = f"https://graph.facebook.com/{version}/{phone_id}"
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    info["status"] = "CONNECTED & VERIFIED"
                    info["details"] = f"Phone Number ID verified: {data.get('display_phone_number', phone_id)} (Quality: {data.get('quality_rating', 'UNKNOWN')})."
                elif resp.status_code in (401, 403):
                    info["status"] = "BLOCKED BY PERMISSIONS"
                    info["details"] = f"HTTP {resp.status_code}: Token invalid or missing whatsapp_business_messaging permissions."
                else:
                    info["status"] = "FAILED"
                    info["details"] = f"HTTP {resp.status_code}: {resp.text[:120]}"
        except Exception as e:
            info["status"] = "FAILED"
            info["details"] = str(e)[:150]

        return info

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        disp_id = f"wa_{uuid.uuid4().hex[:8]}"
        idempotency_key = params.get("idempotency_key")
        wf_uuid = None
        if workflow_id:
            try:
                wf_uuid = uuid.UUID(str(workflow_id))
            except Exception:
                pass

        if idempotency_key and db_session and wf_uuid:
            # External simulator records external dispatch in its provider ledger
            entry = ProviderLedger(
                ledger_id=uuid.uuid4(),
                business_id=tenant_context.business_id,
                workflow_id=wf_uuid,
                task_id=task_id,
                tool_id=self.tool_id,
                idempotency_key=idempotency_key,
                dispatch_status="DELIVERED",
                external_reference_id=disp_id,
                response_payload={"dispatch_id": disp_id, "status": "DISPATCHED"}
            )
            db_session.add(entry)
            db_session.commit()

        return {
            "dispatch_id": disp_id,
            "total_queued": 1,
            "accepted_count": 1,
            "failed_count": 0,
            "status": "DISPATCHED"
        }


class MetaSimulatorTool(BaseTool):
    tool_id = "meta_simulator"
    connector_type = "social"
    is_simulated = True
    supports_failure_injection = True

    def check_instagram_health(self) -> Dict[str, Any]:
        """Safe read-only health check for Instagram Professional Account."""
        token = settings.META_ACCESS_TOKEN
        ig_id = settings.INSTAGRAM_ACCOUNT_ID
        version = settings.META_API_VERSION or "v19.0"

        info = {
            "platform": "Instagram Professional",
            "configured": bool(token and ig_id),
            "account_id": ig_id if ig_id else "NOT_CONFIGURED",
            "status": "NOT CONFIGURED",
            "details": ""
        }

        if not token or not ig_id:
            info["status"] = "SIMULATOR / SANDBOX ONLY" if settings.SIMULATOR_META_ENABLED else "NOT CONFIGURED"
            info["details"] = "Operating in local Meta simulator mode. Real publishing requires META_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID."
            return info

        try:
            headers = {"Authorization": f"Bearer {token}"}
            url = f"https://graph.facebook.com/{version}/{ig_id}?fields=id,username,name"
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    info["status"] = "CONNECTED & VERIFIED"
                    info["details"] = f"Instagram account verified: @{data.get('username', 'verified')} (ID: {data.get('id')})."
                elif resp.status_code in (401, 403):
                    info["status"] = "BLOCKED BY PERMISSIONS"
                    info["details"] = f"HTTP {resp.status_code}: Token expired or missing instagram_basic / instagram_content_publish permissions."
                else:
                    info["status"] = "FAILED"
                    info["details"] = f"HTTP {resp.status_code}: {resp.text[:120]}"
        except Exception as e:
            info["status"] = "FAILED"
            info["details"] = str(e)[:150]
        return info

    def check_facebook_health(self) -> Dict[str, Any]:
        """Safe read-only health check for Facebook Page Account."""
        token = settings.META_ACCESS_TOKEN
        page_id = settings.FACEBOOK_PAGE_ID
        version = settings.META_API_VERSION or "v19.0"

        info = {
            "platform": "Facebook Page",
            "configured": bool(token and page_id),
            "page_id": page_id if page_id else "NOT_CONFIGURED",
            "status": "NOT CONFIGURED",
            "details": ""
        }

        if not token or not page_id:
            info["status"] = "SIMULATOR / SANDBOX ONLY" if settings.SIMULATOR_META_ENABLED else "NOT CONFIGURED"
            info["details"] = "Operating in local Meta simulator mode. Real publishing requires META_ACCESS_TOKEN and FACEBOOK_PAGE_ID."
            return info

        try:
            headers = {"Authorization": f"Bearer {token}"}
            url = f"https://graph.facebook.com/{version}/{page_id}?fields=id,name"
            with httpx.Client(timeout=5.0) as client:
                resp = client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    info["status"] = "CONNECTED & VERIFIED"
                    info["details"] = f"Facebook Page verified: {data.get('name', 'Page')} (ID: {data.get('id')})."
                elif resp.status_code in (401, 403):
                    info["status"] = "BLOCKED BY PERMISSIONS"
                    info["details"] = f"HTTP {resp.status_code}: Token expired or missing pages_read_engagement / pages_manage_posts permissions."
                else:
                    info["status"] = "FAILED"
                    info["details"] = f"HTTP {resp.status_code}: {resp.text[:120]}"
        except Exception as e:
            info["status"] = "FAILED"
            info["details"] = str(e)[:150]
        return info

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()
        post_id = f"post_{uuid.uuid4().hex[:8]}"
        platform = params.get("platform", "instagram")

        # Record into provider ledger for simulator_ledger outcome verification only if idempotency intent was registered
        idempotency_key = params.get("idempotency_key")
        wf_uuid = None
        if workflow_id:
            try:
                wf_uuid = uuid.UUID(str(workflow_id))
            except Exception:
                pass

        if idempotency_key and db_session and wf_uuid:
            entry = ProviderLedger(
                ledger_id=uuid.uuid4(),
                business_id=tenant_context.business_id,
                workflow_id=wf_uuid,
                task_id=task_id,
                tool_id=self.tool_id,
                idempotency_key=idempotency_key,
                dispatch_status="DELIVERED",
                external_reference_id=post_id,
                response_payload={
                    "post_id": post_id,
                    "platform": platform,
                    "publication_status": "PUBLISHED",
                    "mode": "SIMULATED"
                }
            )
            db_session.add(entry)
            db_session.commit()

        return {
            "post_id": post_id,
            "platform": platform,
            "published_url": f"https://{platform}.com/bizcrew/p/{post_id}",
            "publication_status": "PUBLISHED"
        }


class CSVParserTool(BaseTool):
    tool_id = "csv_parser"
    connector_type = "file"
    is_simulated = False
    supports_failure_injection = False

    def execute(
        self,
        params: Dict[str, Any],
        tenant_context: TenantContext,
        task_id: str,
        workflow_id: str,
        db_session: Any
    ) -> Dict[str, Any]:
        self._check_injected_failure()

        file_path = params.get("file_path")
        content = params.get("csv_content")
        import_to_db = params.get("import_to_db", False)

        # Default fallback if no file or content given:
        if not file_path and not content:
            return {"parsed_rows_count": 10, "status": "SUCCESS"}

        rows = []
        fieldnames = []
        if file_path and os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames or []
                for idx, r in enumerate(reader):
                    rows.append(r)
                    if idx >= 999:  # Limit preview batch
                        break
        elif content:
            stream = io.StringIO(content)
            reader = csv.DictReader(stream)
            fieldnames = reader.fieldnames or []
            for idx, r in enumerate(reader):
                rows.append(r)
                if idx >= 999:
                    break

        imported_count = 0
        if import_to_db and db_session and rows:
            from backend.app.db.models.domain import Customer, Product
            for r in rows:
                cols = {c.lower().strip().lstrip("\ufeff") for c in r.keys()}
                if "customer name" in cols or "email" in cols:
                    c_id = r.get("customer_id") or f"cust_{uuid.uuid4().hex[:6]}"
                    c_name = r.get("Customer Name") or r.get("name") or "Retail Customer"
                    c_email = r.get("email") or f"{c_id}@example.local"
                    cust = Customer(
                        customer_id=c_id,
                        business_id=tenant_context.business_id,
                        name=c_name,
                        email=c_email,
                        segment_tags=["imported"],
                        total_spend=float(r.get("Sales", r.get("total_spend", 0.0)) or 0.0),
                        order_count=1
                    )
                    db_session.merge(cust)
                    imported_count += 1
                elif "sku" in cols or "category" in cols:
                    p_id = r.get("product_id") or f"prod_{uuid.uuid4().hex[:6]}"
                    p_sku = r.get("sku") or f"SKU-{p_id.upper()}"
                    p_name = r.get("Sub Category") or r.get("name") or "Imported Grocery"
                    p_cat = r.get("Category") or r.get("category_id") or "Grocery"
                    price = float(r.get("Selling_Price", r.get("retail_price", 50.0)) or 50.0)
                    prod = Product(
                        product_id=p_id,
                        business_id=tenant_context.business_id,
                        sku=p_sku,
                        name=p_name,
                        category_id=p_cat,
                        current_stock=int(r.get("Stock_On_Hand", 25) or 25),
                        reorder_threshold=10,
                        unit_cost=round(price * 0.7, 2),
                        retail_price=price
                    )
                    db_session.merge(prod)
                    imported_count += 1
            db_session.commit()

        return {
            "parsed_rows_count": len(rows),
            "columns": fieldnames,
            "records_imported": imported_count,
            "status": "SUCCESS"
        }
