import json
import hashlib
from typing import Dict, Any, Optional, Tuple, List
import httpx
from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger("GLMClient")

SYSTEM_PLANNING_PROMPT = """You are the reasoning layer for BizCrew AI (GLM-5.3-Flash).
Your task is to transform a natural-language business goal into a validated Directed Acyclic Graph (DAG) plan.

RULES (NON-NEGOTIABLE):
1. You may ONLY output a valid JSON object matching the strict Plan Contract:
{
  "goal": "<original goal>",
  "tasks": [
    {
      "task_id": "t1",
      "capability": "<one of 25 canonical capabilities>",
      "inputs": {},
      "depends_on": []
    }
  ]
}
2. You must select capabilities ONLY from the fixed 25-capability taxonomy:
- analyze_sales, compute_revenue_trend, summarize_expenses, list_pending_payments, estimate_campaign_cost, analyze_profit
- detect_inactive_customers, segment_customers, get_purchase_history, update_customer_segment
- get_stock_level, detect_low_stock, predict_stockout, rank_product_movement, prepare_reorder_list, place_supplier_order
- create_offer, generate_ad_copy, measure_campaign_response
- prepare_message_batch, send_message_batch, check_delivery_status, publish_social_post
- request_owner_clarification, compile_report

3. YOU MUST NOT OUTPUT:
- business_id
- workflow_id
- agent
- tool
- action_class
- requires_approval
- approved_ref
- permissions
- tenant

4. Reference grammar:
To pass an output from an upstream task into a downstream task input, use '$tX.field_name' (e.g. '$t1.customer_ids').
Whenever task tB references $tA.field, tA MUST be listed in tB.depends_on.
"""


class GLMClient:
    """Client for GLM-5.3-Flash probabilistic reasoning layer.
    
    Operates strictly at temperature 0.0 with JSON output constraints.
    Supports deterministic mock synthesis for development and offline testing.
    """

    def __init__(self):
        self.api_key = settings.GLM_API_KEY
        self.base_url = settings.GLM_API_BASE_URL.rstrip("/")
        self.model = settings.GLM_MODEL
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    def generate_plan(
        self,
        goal: str,
        diagnostic_feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None
    ) -> Tuple[Dict[str, Any], str, str]:
        """Proposes a DAG plan for a given natural-language goal.
        
        Returns:
            Tuple of (plan_dict, prompt_hash, response_hash)
        """
        user_prompt = f"Goal: {goal}"
        if allowed_capabilities:
            user_prompt += f"\n\nAuthorized Capabilities: You may ONLY use capabilities from this list: {json.dumps(allowed_capabilities)}"
        if diagnostic_feedback:
            user_prompt += f"\n\nPrevious attempt failed validation. Please fix according to this feedback:\n{diagnostic_feedback}"

        prompt_str = f"{SYSTEM_PLANNING_PROMPT}\n{user_prompt}"
        prompt_hash = hashlib.sha256(prompt_str.encode("utf-8")).hexdigest()

        # If live API mode is explicitly configured and valid credentials exist, invoke external API
        llm_mode = getattr(settings, "LLM_MODE", "mock").lower().strip()
        is_live_requested = (llm_mode == "live") or (
            llm_mode == "auto" and bool(self.api_key) and not self.api_key.startswith("sk-fe21qb31")
        )

        if is_live_requested:
            if not self.api_key or self.api_key.startswith("sk-fe21qb31"):
                logger.warning(
                    "LLM_MODE is 'live' but valid GLM_API_KEY is not configured. Falling back to deterministic mock planner."
                )
                raw_response = self._generate_mock_plan(goal, diagnostic_feedback, allowed_capabilities)
            else:
                raw_response = self._call_live_api(user_prompt)
        else:
            raw_response = self._generate_mock_plan(goal, diagnostic_feedback, allowed_capabilities)

        response_hash = hashlib.sha256(raw_response.encode("utf-8")).hexdigest()
        
        try:
            plan_dict = json.loads(raw_response)
        except json.JSONDecodeError as e:
            logger.error(f"Malformed JSON from LLM: {raw_response}")
            raise ValueError(f"Reasoning layer returned non-JSON response: {e}")

        return plan_dict, prompt_hash, response_hash

    def plan_goal(
        self,
        goal: str,
        feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None
    ) -> Tuple[Dict[str, Any], str, str]:
        return self.generate_plan(goal, feedback, allowed_capabilities)

    def _call_live_api(self, user_prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": SYSTEM_PLANNING_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {"type": "json_object"}
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException as exc:
            logger.error(f"GLM API timeout after {self.timeout}s: {exc}")
            raise TimeoutError(f"GLM reasoning layer timed out after {self.timeout}s.") from exc
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (401, 403):
                logger.error(f"GLM API authentication failure (HTTP {status_code}).")
                raise PermissionError(f"GLM API authentication failed (HTTP {status_code}). Please verify GLM_API_KEY.") from exc
            elif status_code == 429:
                logger.error("GLM API rate limit exceeded (HTTP 429).")
                raise RuntimeError("GLM API rate limit exceeded (HTTP 429). Please retry later.") from exc
            else:
                logger.error(f"GLM API returned HTTP {status_code}: {exc.response.text[:200]}")
                raise RuntimeError(f"GLM API error (HTTP {status_code}).") from exc
        except httpx.RequestError as exc:
            logger.error(f"GLM API connection error: {exc}")
            raise ConnectionError(f"Unable to connect to GLM API endpoint at {self.base_url}: {exc}") from exc

    def check_connection_health(self) -> Dict[str, Any]:
        """Safe non-destructive health check for the GLM/LLM reasoning layer."""
        llm_mode = getattr(settings, "LLM_MODE", "mock").lower().strip()
        has_key = bool(self.api_key and not self.api_key.startswith("sk-fe21qb31"))

        status_info = {
            "mode": llm_mode,
            "model": self.model,
            "base_url": self.base_url,
            "api_key_configured": bool(self.api_key),
            "is_placeholder_key": bool(self.api_key and self.api_key.startswith("sk-fe21qb31")),
            "status": "CONFIGURED, NOT VERIFIED"
        }

        if llm_mode == "mock":
            status_info["status"] = "SIMULATOR / SANDBOX ONLY"
            status_info["details"] = "Deterministic gold-standard mock planner active."
            return status_info

        if not has_key:
            status_info["status"] = "NOT CONFIGURED"
            status_info["details"] = "GLM_API_KEY is unset or contains documentation placeholder."
            return status_info

        try:
            headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            payload = {
                "model": self.model,
                "temperature": 0.0,
                "messages": [{"role": "user", "content": "ping"}],
                "max_tokens": 5
            }
            with httpx.Client(timeout=min(self.timeout, 5)) as client:
                resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                if resp.status_code == 200:
                    status_info["status"] = "CONNECTED & VERIFIED"
                    status_info["details"] = "Live GLM endpoint reachable and authenticated."
                elif resp.status_code in (401, 403):
                    status_info["status"] = "BLOCKED BY PERMISSIONS"
                    status_info["details"] = f"HTTP {resp.status_code} Unauthorized / Forbidden."
                else:
                    status_info["status"] = "FAILED"
                    status_info["details"] = f"HTTP {resp.status_code}: {resp.text[:120]}"
        except httpx.TimeoutException:
            status_info["status"] = "FAILED"
            status_info["details"] = f"Connection timed out ({self.timeout}s)."
        except Exception as e:
            status_info["status"] = "FAILED"
            status_info["details"] = str(e)[:150]

        return status_info

    def _generate_mock_plan(
        self,
        goal: str,
        feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None
    ) -> str:
        """Deterministic mock planner producing gold plans for vertical slices and tests."""
        g_lower = goal.lower().strip()

        # Check Task Catalog (~60 Phase 5B predefined business tasks)
        try:
            from backend.app.evaluation.task_catalog import get_task_catalog_service
            catalog = get_task_catalog_service()
            matched_task = catalog.get_task(goal.strip())
            if not matched_task:
                for t in catalog.list_tasks():
                    t_goal = (t.get("goal") or "").lower().strip()
                    t_name = (t.get("name") or "").lower().strip()
                    if g_lower == t_goal or g_lower == t_name or (len(g_lower) > 20 and (g_lower in t_goal or t_goal in g_lower)):
                        matched_task = t
                        break

            if matched_task and matched_task.get("plan"):
                return json.dumps({
                    "goal": goal,
                    "tasks": matched_task["plan"]
                })
        except Exception as e:
            logger.warning(f"TaskCatalogService lookup in GLMClient failed: {e}")

        # Check allowed_capabilities specific sets first
        if allowed_capabilities:
            caps_set = set(allowed_capabilities)

            # Illustrative goal: Check low-stock products and estimate restocking costs
            if caps_set == {"detect_low_stock", "summarize_expenses"}:
                return json.dumps({
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "detect_low_stock",
                            "inputs": {"buffer_percentage": 10.0},
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "summarize_expenses",
                            "inputs": {
                                "start_date": "2026-09-01",
                                "end_date": "2026-09-30"
                            },
                            "depends_on": ["t1"]
                        }
                    ]
                })

            # Parallel workflow: Weekly Sales and Stock Report (Finance + Inventory in parallel -> Report)
            if caps_set == {"analyze_sales", "detect_low_stock", "compile_report"}:
                return json.dumps({
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "analyze_sales",
                            "inputs": {
                                "start_date": "2026-09-01",
                                "end_date": "2026-09-30"
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "detect_low_stock",
                            "inputs": {"buffer_percentage": 10.0},
                            "depends_on": []
                        },
                        {
                            "task_id": "t3",
                            "capability": "compile_report",
                            "inputs": {
                                "report_title": "Weekly Sales and Stock Operational Report",
                                "report_type": "sales_summary",
                                "sections_data": {
                                    "sales_gross": "$t1.total_gross_sales",
                                    "low_stock_items": "$t2.critical_items"
                                }
                            },
                            "depends_on": ["t1", "t2"]
                        }
                    ]
                })

            # Unpaid customer reminders
            if caps_set == {"list_pending_payments", "prepare_message_batch", "send_message_batch", "check_delivery_status"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "list_pending_payments",
                            "inputs": {"days_overdue_threshold": 30},
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "prepare_message_batch",
                            "inputs": {
                                "channel": "email",
                                "customer_ids": ["cust_001", "cust_002"],
                                "template_body": "Reminder: payment pending."
                            },
                            "depends_on": ["t1"]
                        },
                        {
                            "task_id": "t3",
                            "capability": "send_message_batch",
                            "inputs": {
                                "batch_id": "$t2.batch_id",
                                "channel": "email"
                            },
                            "depends_on": ["t2"]
                        },
                        {
                            "task_id": "t4",
                            "capability": "check_delivery_status",
                            "inputs": {
                                "dispatch_id": "$t3.dispatch_id"
                            },
                            "depends_on": ["t3"]
                        }
                    ]
                }
            # Message batch prepare and send
            if caps_set == {"prepare_message_batch", "send_message_batch"}:
                return json.dumps({
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "prepare_message_batch",
                            "inputs": {
                                "channel": "email",
                                "customer_ids": ["cust_001", "cust_002"],
                                "template_body": "Operational notification."
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "send_message_batch",
                            "inputs": {
                                "batch_id": "$t1.batch_id",
                                "channel": "email"
                            },
                            "depends_on": ["t1"]
                        }
                    ]
                })

            # Inventory: detect, reorder, place order
            if caps_set == {"detect_low_stock", "prepare_reorder_list", "place_supplier_order"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "detect_low_stock",
                            "inputs": {"buffer_percentage": 10.0},
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "prepare_reorder_list",
                            "inputs": {"items": "$t1.critical_items"},
                            "depends_on": ["t1"]
                        },
                        {
                            "task_id": "t3",
                            "capability": "place_supplier_order",
                            "inputs": {
                                "reorder_draft_id": "$t2.reorder_draft_id",
                                "supplier_orders": [{"supplier_id": "supp_001", "items": [{"product_id": "prod_001", "quantity": 10}]}],
                                "max_authorized_amount": 500.0
                            },
                            "depends_on": ["t2"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Inventory: single detect_low_stock
            if caps_set == {"detect_low_stock"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "detect_low_stock",
                            "inputs": {"buffer_percentage": 10.0},
                            "depends_on": []
                        }
                    ]
                }
                return json.dumps(plan)

            # Marketing: create_offer and generate_ad_copy
            if caps_set == {"create_offer", "generate_ad_copy"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "create_offer",
                            "inputs": {
                                "offer_type": "percentage_discount",
                                "discount_value": 15.0
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "generate_ad_copy",
                            "inputs": {
                                "channel": "email",
                                "promo_details": "15% off next purchase code $t1.promo_code"
                            },
                            "depends_on": ["t1"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Finance: single analyze_profit
            if caps_set == {"analyze_profit"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "analyze_profit",
                            "inputs": {
                                "start_date": "2026-09-01",
                                "end_date": "2026-09-30"
                            },
                            "depends_on": []
                        }
                    ]
                }
                return json.dumps(plan)

            # Finance: analyze_sales + compute_revenue_trend
            if caps_set == {"analyze_sales", "compute_revenue_trend"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "analyze_sales",
                            "inputs": {
                                "start_date": "2026-09-01",
                                "end_date": "2026-09-30"
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "compute_revenue_trend",
                            "inputs": {
                                "interval": "monthly",
                                "periods": 2
                            },
                            "depends_on": ["t1"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Inventory: detect_low_stock + prepare_reorder_list
            if caps_set == {"detect_low_stock", "prepare_reorder_list"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "detect_low_stock",
                            "inputs": {"buffer_percentage": 10.0},
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "prepare_reorder_list",
                            "inputs": {"items": "$t1.critical_items"},
                            "depends_on": ["t1"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Single analyze_sales
            if caps_set == {"analyze_sales"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "analyze_sales",
                            "inputs": {
                                "start_date": "2026-09-01",
                                "end_date": "2026-09-30"
                            },
                            "depends_on": []
                        }
                    ]
                }
                return json.dumps(plan)

            # Customer Win-back without compile_report
            if caps_set == {"detect_inactive_customers", "create_offer", "prepare_message_batch", "send_message_batch", "check_delivery_status"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "detect_inactive_customers",
                            "inputs": {"inactive_days": 60},
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "create_offer",
                            "inputs": {
                                "offer_type": "percentage_discount",
                                "discount_value": 15.0
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t3",
                            "capability": "prepare_message_batch",
                            "inputs": {
                                "channel": "email",
                                "customer_ids": "$t1.customer_ids",
                                "template_body": "We miss you! Use code $t2.promo_code for 15% off."
                            },
                            "depends_on": ["t1", "t2"]
                        },
                        {
                            "task_id": "t4",
                            "capability": "send_message_batch",
                            "inputs": {
                                "batch_id": "$t3.batch_id",
                                "channel": "email"
                            },
                            "depends_on": ["t3"]
                        },
                        {
                            "task_id": "t5",
                            "capability": "check_delivery_status",
                            "inputs": {
                                "dispatch_id": "$t4.dispatch_id"
                            },
                            "depends_on": ["t4"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Vertical Slice A: analyze_sales + compile_report
            if caps_set == {"analyze_sales", "compile_report"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "analyze_sales",
                            "inputs": {
                                "start_date": "2026-09-01",
                                "end_date": "2026-09-30"
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "compile_report",
                            "inputs": {
                                "report_title": "Monthly Sales Performance Report",
                                "report_type": "sales_summary",
                                "sections_data": {
                                    "sales_summary": "$t1.total_gross_sales"
                                }
                            },
                            "depends_on": ["t1"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Vertical Slice B: detect_inactive, create_offer, prepare_message, send_message, compile_report
            if caps_set == {"detect_inactive_customers", "create_offer", "prepare_message_batch", "send_message_batch", "compile_report"}:
                plan = {
                    "goal": goal,
                    "tasks": [
                        {
                            "task_id": "t1",
                            "capability": "detect_inactive_customers",
                            "inputs": {"inactive_days": 60},
                            "depends_on": []
                        },
                        {
                            "task_id": "t2",
                            "capability": "create_offer",
                            "inputs": {
                                "offer_type": "percentage_discount",
                                "discount_value": 15.0
                            },
                            "depends_on": []
                        },
                        {
                            "task_id": "t3",
                            "capability": "prepare_message_batch",
                            "inputs": {
                                "channel": "email",
                                "customer_ids": "$t1.customer_ids",
                                "template_body": "Special Win-Back Offer: 15% off code $t2.promo_code"
                            },
                            "depends_on": ["t1", "t2"]
                        },
                        {
                            "task_id": "t4",
                            "capability": "send_message_batch",
                            "inputs": {
                                "batch_id": "$t3.batch_id",
                                "channel": "email"
                            },
                            "depends_on": ["t3"]
                        },
                        {
                            "task_id": "t5",
                            "capability": "compile_report",
                            "inputs": {
                                "report_title": "Customer Win-Back Campaign Summary",
                                "report_type": "campaign_performance",
                                "sections_data": {
                                    "dispatch_status": "$t4.status"
                                }
                            },
                            "depends_on": ["t4"]
                        }
                    ]
                }
                return json.dumps(plan)

            # Dynamic synthesized plan for any allowed_capabilities set
            tasks = []
            task_outputs = {}
            for idx, cap_id in enumerate(allowed_capabilities):
                tid = f"t{idx+1}"
                deps = [f"t{idx}"] if idx > 0 else []
                inputs = {}
                if cap_id in ("analyze_profit", "analyze_sales", "summarize_expenses"):
                    inputs = {"start_date": "2026-09-01", "end_date": "2026-09-30"}
                elif cap_id == "compute_revenue_trend":
                    inputs = {"interval": "monthly", "periods": 3}
                elif cap_id == "detect_low_stock":
                    inputs = {"buffer_percentage": 10.0}
                elif cap_id == "prepare_reorder_list":
                    crit_source = next((t for t, c in task_outputs.items() if c == "detect_low_stock"), None)
                    inputs = {"items": f"${crit_source}.critical_items"} if crit_source else {"items": [{"product_id": "prod_001", "reorder_qty": 10}]}
                elif cap_id == "place_supplier_order":
                    draft_source = next((t for t, c in task_outputs.items() if c == "prepare_reorder_list"), None)
                    inputs = {
                        "reorder_draft_id": f"${draft_source}.reorder_draft_id" if draft_source else "draft_001",
                        "supplier_orders": [{"supplier_id": "supp_1", "items": [{"product_id": "prod_1", "quantity": 10}]}],
                        "max_authorized_amount": 500.0
                    }
                elif cap_id == "get_stock_level":
                    inputs = {}
                elif cap_id == "predict_stockout":
                    inputs = {"forecast_horizon_days": 14}
                elif cap_id == "rank_product_movement":
                    inputs = {"ranking_metric": "quantity_sold"}
                elif cap_id == "detect_inactive_customers":
                    inputs = {"inactive_days": 60}
                elif cap_id == "segment_customers":
                    inputs = {"segment_criteria": "spending"}
                elif cap_id == "update_customer_segment":
                    cust_source = next((t for t, c in task_outputs.items() if c in ("segment_customers", "detect_inactive_customers")), None)
                    inputs = {
                        "customer_ids": f"${cust_source}.customer_ids" if cust_source else ["cust_001"],
                        "target_segment_tag": "vip"
                    }
                elif cap_id == "get_purchase_history":
                    cust_source = next((t for t, c in task_outputs.items() if c in ("segment_customers", "detect_inactive_customers")), None)
                    inputs = {"customer_ids": f"${cust_source}.customer_ids" if cust_source else ["cust_001"]}
                elif cap_id == "create_offer":
                    inputs = {"offer_type": "percentage_discount", "discount_value": 15.0}
                elif cap_id == "generate_ad_copy":
                    inputs = {"channel": "social", "promo_details": "Flash sale this weekend"}
                elif cap_id == "publish_social_post":
                    inputs = {"platform": "instagram", "post_text": "Flash sale this weekend!"}
                elif cap_id == "estimate_campaign_cost":
                    inputs = {"target_audience_size": 100, "channel": "email"}
                elif cap_id == "list_pending_payments":
                    inputs = {"days_overdue_threshold": 30}
                elif cap_id == "prepare_message_batch":
                    cust_source = next((t for t, c in task_outputs.items() if c in ("detect_inactive_customers", "segment_customers")), None)
                    inputs = {
                        "channel": "email",
                        "customer_ids": f"${cust_source}.customer_ids" if cust_source else ["cust_001", "cust_002"],
                        "template_body": "Important notification regarding your account."
                    }
                elif cap_id == "send_message_batch":
                    batch_source = next((t for t, c in task_outputs.items() if c == "prepare_message_batch"), None)
                    inputs = {
                        "batch_id": f"${batch_source}.batch_id" if batch_source else "batch_001",
                        "channel": "email"
                    }
                elif cap_id == "check_delivery_status":
                    disp_source = next((t for t, c in task_outputs.items() if c == "send_message_batch"), None)
                    inputs = {"dispatch_id": f"${disp_source}.dispatch_id" if disp_source else "disp_001"}
                elif cap_id == "measure_campaign_response":
                    inputs = {"campaign_id": "camp_001"}
                elif cap_id == "compile_report":
                    inputs = {
                        "report_title": "Executive Performance Summary",
                        "report_type": "operations_summary",
                        "sections_data": {"summary": "Execution completed successfully"}
                    }
                elif cap_id == "request_owner_clarification":
                    inputs = {
                        "question": f"Could you provide more operational details for: {goal}?",
                        "context_summary": "Requires clarification."
                    }
                
                task_outputs[tid] = cap_id
                tasks.append({
                    "task_id": tid,
                    "capability": cap_id,
                    "inputs": inputs,
                    "depends_on": deps
                })

            return json.dumps({"goal": goal, "tasks": tasks})

        # Unpaid customer reminders by goal text
        if ("haven't paid" in g_lower or "unpaid" in g_lower or "pending payment" in g_lower) and ("remind" in g_lower or "customer" in g_lower):
            plan = {
                "goal": goal,
                "tasks": [
                    {
                        "task_id": "t1",
                        "capability": "list_pending_payments",
                        "inputs": {"days_overdue_threshold": 30},
                        "depends_on": []
                    },
                    {
                        "task_id": "t2",
                        "capability": "prepare_message_batch",
                        "inputs": {
                            "channel": "email",
                            "customer_ids": ["cust_001", "cust_002"],
                            "template_body": "Reminder: payment pending."
                        },
                        "depends_on": ["t1"]
                    },
                    {
                        "task_id": "t3",
                        "capability": "send_message_batch",
                        "inputs": {
                            "batch_id": "$t2.batch_id",
                            "channel": "email"
                        },
                        "depends_on": ["t2"]
                    },
                    {
                        "task_id": "t4",
                        "capability": "check_delivery_status",
                        "inputs": {
                            "dispatch_id": "$t3.dispatch_id"
                        },
                        "depends_on": ["t3"]
                    }
                ]
            }
            return json.dumps(plan)

        # Vertical Slice A: "How much did I sell last month?" or sales analysis
        if "sell" in g_lower or "sales" in g_lower or "revenue" in g_lower:
            plan = {
                "goal": goal,
                "tasks": [
                    {
                        "task_id": "t1",
                        "capability": "analyze_sales",
                        "inputs": {
                            "start_date": "2026-09-01",
                            "end_date": "2026-09-30"
                        },
                        "depends_on": []
                    },
                    {
                        "task_id": "t2",
                        "capability": "compile_report",
                        "inputs": {
                            "report_title": "Monthly Sales Performance Report",
                            "report_type": "sales_summary",
                            "sections_data": {
                                "sales_summary": "$t1.total_gross_sales"
                            }
                        },
                        "depends_on": ["t1"]
                    }
                ]
            }
            return json.dumps(plan)

        # Vertical Slice B: "Win back customers who haven't purchased recently."
        elif "win back" in g_lower or "inactive" in g_lower or "purchased recently" in g_lower:
            plan = {
                "goal": goal,
                "tasks": [
                    {
                        "task_id": "t1",
                        "capability": "detect_inactive_customers",
                        "inputs": {
                            "inactive_days": 60
                        },
                        "depends_on": []
                    },
                    {
                        "task_id": "t2",
                        "capability": "create_offer",
                        "inputs": {
                            "offer_type": "percentage_discount",
                            "discount_value": 15.0
                        },
                        "depends_on": []
                    },
                    {
                        "task_id": "t3",
                        "capability": "prepare_message_batch",
                        "inputs": {
                            "channel": "email",
                            "customer_ids": "$t1.customer_ids",
                            "template_body": "We miss you! Use code $t2.promo_code for 15% off your next purchase."
                        },
                        "depends_on": ["t1", "t2"]
                    },
                    {
                        "task_id": "t4",
                        "capability": "send_message_batch",
                        "inputs": {
                            "batch_id": "$t3.batch_id",
                            "channel": "email"
                        },
                        "depends_on": ["t3"]
                    },
                    {
                        "task_id": "t5",
                        "capability": "compile_report",
                        "inputs": {
                            "report_title": "Customer Win-Back Campaign Summary",
                            "report_type": "campaign_performance",
                            "sections_data": {
                                "dispatch_status": "$t4.status"
                            }
                        },
                        "depends_on": ["t4"]
                    }
                ]
            }
            return json.dumps(plan)

        # Inventory Low Stock / Reorder Plan
        elif "stock" in g_lower or "inventory" in g_lower or "reorder" in g_lower:
            plan = {
                "goal": goal,
                "tasks": [
                    {
                        "task_id": "t1",
                        "capability": "detect_low_stock",
                        "inputs": {
                            "buffer_percentage": 10.0
                        },
                        "depends_on": []
                    },
                    {
                        "task_id": "t2",
                        "capability": "prepare_reorder_list",
                        "inputs": {
                            "items": "$t1.critical_items"
                        },
                        "depends_on": ["t1"]
                    }
                ]
            }
            return json.dumps(plan)

        # Generic Fallback Plan
        else:
            plan = {
                "goal": goal,
                "tasks": [
                    {
                        "task_id": "t1",
                        "capability": "request_owner_clarification",
                        "inputs": {
                            "question": f"Could you provide more specific operational details for: {goal}?",
                            "context_summary": "Goal requires clarification before planning."
                        },
                        "depends_on": []
                    }
                ]
            }
            return json.dumps(plan)


glm_client = GLMClient()
