import json
import hashlib
from typing import Dict, Any, Optional, Tuple, List
import httpx
from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger("GLMClient")

CAPABILITY_TAXONOMY = [
    "analyze_sales", "compute_revenue_trend", "summarize_expenses", "list_pending_payments",
    "estimate_campaign_cost", "analyze_profit",
    "detect_inactive_customers", "segment_customers", "get_purchase_history", "update_customer_segment",
    "get_stock_level", "detect_low_stock", "predict_stockout", "rank_product_movement",
    "prepare_reorder_list", "place_supplier_order",
    "create_offer", "generate_ad_copy", "measure_campaign_response",
    "prepare_message_batch", "send_message_batch", "check_delivery_status", "publish_social_post",
    "request_owner_clarification", "compile_report",
]

BUSINESS_CAPABILITIES = [c for c in CAPABILITY_TAXONOMY if c not in {"request_owner_clarification", "compile_report"}]

SYSTEM_CAPABILITY_SELECTION_PROMPT = """You are the capability-identification stage of BizCrew AI (GLM-5.3-Flash).
Transform the user's high-level small-business goal into the smallest sufficient set of capabilities from the fixed taxonomy.

Return ONLY JSON:
{
  "goal": "<original goal>",
  "capabilities": ["<canonical capability>", "..."],
  "needs_clarification": false,
  "clarification_question": null
}

Rules:
1. Use ONLY canonical capabilities from the supplied fixed taxonomy.
2. Select capabilities needed to satisfy the goal, not every related capability.
3. Do not select agents, tools, permissions, tenant/business IDs, approvals, action classes, workflow IDs, or execution metadata.
4. If the goal is ambiguous or cannot be mapped safely to a supported business operation, return an empty capabilities list, set needs_clarification=true, and ask one concise question.
5. Keep the capability list unique.
"""

SYSTEM_PLANNING_PROMPT = """You are the reasoning layer for BizCrew AI (GLM-5.3-Flash).
Transform a natural-language business goal into a validated Directed Acyclic Graph (DAG) plan.

RULES (NON-NEGOTIABLE):
1. Output ONLY:
{
  "goal": "<original goal>",
  "tasks": [
    {
      "task_id": "t1",
      "capability": "<canonical capability>",
      "inputs": {},
      "depends_on": []
    }
  ]
}
2. Capabilities must come from the fixed 25-capability taxonomy.
3. The caller may provide a capability allow-list. Every executable business capability in the plan MUST belong to that allow-list. The control capability "compile_report" may be appended when useful for reporting.
4. Never output business_id, workflow_id, agent, tool, action_class, requires_approval, approved_ref, permissions, tenant, verification metadata, or execution metadata.
5. Reference upstream outputs using '$tX.field_name' and declare that upstream task in depends_on.
"""

class GLMClient:
    """Client for GLM-5.3-Flash probabilistic reasoning."""

    def __init__(self):
        self.api_key = settings.GLM_API_KEY
        self.base_url = settings.GLM_API_BASE_URL.rstrip("/")
        self.model = settings.GLM_MODEL
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    def generate_capability_proposal(self, goal: str) -> Tuple[Dict[str, Any], str, str]:
        user_prompt = (
            f"Goal: {goal}\n\n"
            f"Fixed business capability taxonomy:\n- " + "\n- ".join(BUSINESS_CAPABILITIES)
        )
        prompt_str = f"{SYSTEM_CAPABILITY_SELECTION_PROMPT}\n{user_prompt}"
        prompt_hash = hashlib.sha256(prompt_str.encode("utf-8")).hexdigest()

        if self.api_key and not self.api_key.startswith("sk-fe21qb31") and settings.APP_ENV == "production":
            raw_response = self._call_live_api(
                user_prompt=user_prompt,
                system_prompt=SYSTEM_CAPABILITY_SELECTION_PROMPT,
            )
        else:
            raw_response = self._generate_mock_capability_proposal(goal)

        response_hash = hashlib.sha256(raw_response.encode("utf-8")).hexdigest()
        try:
            proposal = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            logger.error("Malformed capability proposal from LLM")
            raise ValueError(f"Reasoning layer returned non-JSON capability proposal: {exc}") from exc
        return proposal, prompt_hash, response_hash

    def generate_plan(
        self,
        goal: str,
        diagnostic_feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None,
    ) -> Tuple[Dict[str, Any], str, str]:
        allowed = list(allowed_capabilities or BUSINESS_CAPABILITIES)
        user_prompt = (
            f"Goal: {goal}\n"
            f"Allowed business capabilities for this workflow:\n- " + "\n- ".join(allowed)
        )
        if diagnostic_feedback:
            user_prompt += (
                "\n\nPrevious attempt failed validation. Fix ONLY according to this feedback:\n"
                f"{diagnostic_feedback}"
            )

        prompt_str = f"{SYSTEM_PLANNING_PROMPT}\n{user_prompt}"
        prompt_hash = hashlib.sha256(prompt_str.encode("utf-8")).hexdigest()

        if self.api_key and not self.api_key.startswith("sk-fe21qb31") and settings.APP_ENV == "production":
            raw_response = self._call_live_api(
                user_prompt=user_prompt,
                system_prompt=SYSTEM_PLANNING_PROMPT,
            )
        else:
            raw_response = self._generate_mock_plan(goal, diagnostic_feedback, allowed)

        response_hash = hashlib.sha256(raw_response.encode("utf-8")).hexdigest()
        try:
            plan_dict = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            logger.error(f"Malformed JSON from LLM: {raw_response}")
            raise ValueError(f"Reasoning layer returned non-JSON response: {exc}") from exc
        return plan_dict, prompt_hash, response_hash

    def plan_goal(
        self,
        goal: str,
        feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None,
    ) -> Tuple[Dict[str, Any], str, str]:
        return self.generate_plan(goal, feedback, allowed_capabilities)

    def _call_live_api(self, user_prompt: str, system_prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def _generate_mock_capability_proposal(self, goal: str) -> str:
        g = goal.lower()

        if ("unpaid" in g or "haven't paid" in g or "pending payment" in g) and (
            "remind" in g or "message" in g or "send" in g
        ):
            capabilities = [
                "list_pending_payments",
                "prepare_message_batch",
                "send_message_batch",
                "check_delivery_status",
            ]
            return json.dumps({
                "goal": goal,
                "capabilities": capabilities,
                "needs_clarification": False,
                "clarification_question": None,
            })

        if "sell" in g or "sales" in g or "revenue" in g:
            return json.dumps({
                "goal": goal,
                "capabilities": ["analyze_sales"],
                "needs_clarification": False,
                "clarification_question": None,
            })

        if "win back" in g or "inactive" in g:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_inactive_customers",
                    "create_offer",
                    "prepare_message_batch",
                    "send_message_batch",
                    "check_delivery_status",
                ],
                "needs_clarification": False,
                "clarification_question": None,
            })

        if "stock" in g or "inventory" in g or "reorder" in g:
            capabilities = ["detect_low_stock", "prepare_reorder_list"]
            if "order" in g or "purchase" in g or "buy" in g:
                capabilities.append("place_supplier_order")
            return json.dumps({
                "goal": goal,
                "capabilities": capabilities,
                "needs_clarification": False,
                "clarification_question": None,
            })

        if "profit" in g or "margin" in g or "expense" in g:
            cap = "analyze_profit" if ("profit" in g or "margin" in g) else "summarize_expenses"
            return json.dumps({
                "goal": goal,
                "capabilities": [cap],
                "needs_clarification": False,
                "clarification_question": None,
            })

        return json.dumps({
            "goal": goal,
            "capabilities": [],
            "needs_clarification": True,
            "clarification_question": (
                "What specific business result would you like BizCrew to complete?"
            ),
        })

    def _generate_mock_plan(
        self,
        goal: str,
        feedback: Optional[str] = None,
        allowed_capabilities: Optional[List[str]] = None,
    ) -> str:
        g_lower = goal.lower()
        constrained = allowed_capabilities is not None
        allowed = set(allowed_capabilities or BUSINESS_CAPABILITIES)
        tasks = []

        def add(capability: str, inputs: Dict[str, Any], depends_on: List[str]) -> None:
            if capability in allowed:
                tasks.append({
                    "task_id": f"t{len(tasks) + 1}",
                    "capability": capability,
                    "inputs": inputs,
                    "depends_on": depends_on,
                })

        if "sell" in g_lower or "sales" in g_lower or "revenue" in g_lower:
            add("analyze_sales", {"start_date": "2026-09-01", "end_date": "2026-09-30"}, [])
        elif "win back" in g_lower or "inactive" in g_lower:
            add("detect_inactive_customers", {"inactive_days": 60}, [])
            add("create_offer", {"offer_type": "percentage_discount", "discount_value": 15.0}, [])
            add(
                "prepare_message_batch",
                {
                    "channel": "email",
                    "customer_ids": "$t1.customer_ids",
                    "template_body": "We miss you! Use the approved offer for your next purchase.",
                },
                ["t1", "t2"],
            )
            add("send_message_batch", {"batch_id": "$t3.batch_id", "channel": "email"}, ["t3"])
            if constrained:
                add("check_delivery_status", {"send_receipt": "$t4"}, ["t4"])
        elif "stock" in g_lower or "inventory" in g_lower or "reorder" in g_lower:
            add("detect_low_stock", {"buffer_percentage": 10.0}, [])
            add("prepare_reorder_list", {"items": "$t1.critical_items"}, ["t1"])
            if "place_supplier_order" in allowed:
                add("place_supplier_order", {"reorder_list": "$t2"}, ["t2"])
        elif "unpaid" in g_lower and ("remind" in g_lower or "message" in g_lower or "send" in g_lower):
            add("list_pending_payments", {"as_of": "2026-09-30"}, [])
            add(
                "prepare_message_batch",
                {
                    "channel": "email",
                    "customer_ids": "$t1.customer_ids",
                    "template_body": "Your payment is pending. Please complete your payment.",
                },
                ["t1"],
            )
            add("send_message_batch", {"batch_id": "$t2.batch_id", "channel": "email"}, ["t2"])
            add("check_delivery_status", {"send_receipt": "$t3"}, ["t3"])
        elif "profit" in g_lower or "margin" in g_lower or "expense" in g_lower:
            if "profit" in g_lower or "margin" in g_lower:
                add("analyze_profit", {"period": "last_month"}, [])
            else:
                add("summarize_expenses", {"period": "last_month"}, [])

        if tasks:
            task_ids = [t["task_id"] for t in tasks]
            # compile_report is a control-plane reporting capability and remains outside
            # dynamic business-agent selection.
            tasks.append({
                "task_id": f"t{len(tasks) + 1}",
                "capability": "compile_report",
                "inputs": {
                    "report_title": "BizCrew Workflow Result",
                    "report_type": "workflow_summary",
                    "sections_data": {"status": "completed"},
                },
                "depends_on": [task_ids[-1]],
            })
            return json.dumps({"goal": goal, "tasks": tasks})

        return json.dumps({
            "goal": goal,
            "tasks": [{
                "task_id": "t1",
                "capability": "request_owner_clarification",
                "inputs": {
                    "question": "What specific business result would you like BizCrew to complete?",
                    "context_summary": "Goal requires clarification before planning.",
                },
                "depends_on": [],
            }],
        })


glm_client = GLMClient()
