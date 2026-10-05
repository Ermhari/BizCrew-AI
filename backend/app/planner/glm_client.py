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

        # If live API key is configured and not testing, invoke external API
        if self.api_key and not self.api_key.startswith("sk-fe21qb31") and settings.APP_ENV == "production":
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
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def _generate_mock_plan(
        self,
        goal: str,
        feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None
    ) -> str:
        """Deterministic mock planner producing gold plans for vertical slices and tests."""
        g_lower = goal.lower()

        # Check allowed_capabilities specific sets first
        if allowed_capabilities:
            caps_set = set(allowed_capabilities)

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
                return json.dumps(plan)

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
