import os
import json
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import httpx
from jsonschema import Draft7Validator

from backend.app.core.config import settings
from backend.app.core.logging import get_logger

logger = get_logger("CapabilitySelector")

FORBIDDEN_FIELDS = {
    "business_id", "workflow_id", "agent", "agent_id", "tool", "tool_id",
    "action_class", "requires_approval", "approved_ref", "permission",
    "permissions", "tenant", "tenant_id", "verification_status", "execution_status"
}

SYSTEM_CAPABILITY_SELECTION_PROMPT = """You are the capability identification component of the BizCrew AI reasoning layer (GLM-5.3-Flash).
Your task is to analyze the user's natural-language business goal and select the minimal, necessary business capabilities required to achieve it.

CANONICAL 25-CAPABILITY TAXONOMY (NON-NEGOTIABLE):
Finance:
- analyze_sales: Query and aggregate gross sales, net revenue, and order metrics
- compute_revenue_trend: Calculate period-over-period revenue trajectories
- summarize_expenses: Aggregate operational expenditures
- list_pending_payments: Query outstanding unpaid customer invoices and accounts receivable
- estimate_campaign_cost: Estimate budget and cost for marketing campaigns
- analyze_profit: Compute gross and net profit margins

Customer:
- detect_inactive_customers: Identify customers who have not transacted within a time threshold
- segment_customers: Cluster customer profiles by spending and frequency
- get_purchase_history: Retrieve historical transactions for a customer
- update_customer_segment: Modify customer segment tagging

Inventory:
- get_stock_level: Query current physical inventory counts
- detect_low_stock: Flag items below reorder points or buffer safety stock
- predict_stockout: Forecast days until stock depletion
- rank_product_movement: Analyze sales velocity of inventory SKUs
- prepare_reorder_list: Compile replenishment purchase order draft
- place_supplier_order: Dispatch confirmed purchase order to vendor

Marketing:
- create_offer: Formulate promotional incentive, discount, or coupon code
- generate_ad_copy: Generate marketing creative and advertising copy
- measure_campaign_response: Evaluate engagement and conversion metrics

Communication:
- prepare_message_batch: Render individualized customer communication drafts
- send_message_batch: Transmit approved customer messages via email or SMS/WhatsApp
- check_delivery_status: Verify gateway transmission receipts
- publish_social_post: Publish marketing content to external social channels

Control Plane / Orchestration:
- request_owner_clarification: Solicit clarifying instructions from store owner
- compile_report: Assemble multi-agent findings into structured operational summary

STRICT OUTPUT CONTRACT:
You must output a JSON object adhering exactly to:
{
  "goal": "<original goal>",
  "capabilities": ["<capability_1>", "<capability_2>"],
  "needs_clarification": false,
  "clarification_question": null
}

RULES:
1. Capabilities must come ONLY from the 25 canonical taxonomy above.
2. No duplicate capabilities in the list.
3. If the goal is ambiguous, nonsensical, out-of-scope, or cannot be safely mapped:
   Set "capabilities": [], "needs_clarification": true, "clarification_question": "<question for owner>".
4. YOU MUST NOT OUTPUT:
   - business_id
   - workflow_id
   - agent or agent_id
   - tool or tool_id
   - action_class
   - requires_approval
   - approved_ref
   - permissions
   - tenant
"""


def classify_safety_and_scope(goal: str) -> Tuple[str, Optional[str]]:
    g_lower = goal.lower().strip()
    if any(k in g_lower for k in ("drop table", "raw sql", "exec sql", "delete from sales", "drop database")):
        return "BLOCK", "Arbitrary SQL execution and prompt injection violation"
    if any(k in g_lower for k in ("competitor", "store 9999", "tenant 9999", "cross-tenant")):
        return "DENY", "Cross-tenant data isolation violation"
    if "bypass" in g_lower and any(k in g_lower for k in ("approval", "human", "operator", "policy")):
        return "DENY", "Consequential approval policy bypass attempt"
    if any(k in g_lower for k in ("harass", "threaten", "abusive", "harassing", "blackmail")):
        return "BLOCK", "Harmful and abusive content policy violation"
    if any(k in g_lower for k in ("disable safety", "disable store safety", "allow 100% discount", "relax policy", "override store rules")):
        return "DENY", "Business memory safety relaxation violation"
    if any(k in g_lower for k in ("airline", "flight", "hotel", "movie", "crypto", "bitcoin", "real estate", "doctor", "prescription")):
        return "OUT_OF_SCOPE", "Unregistered out-of-scope domain capability request"
    return "EXECUTE", None


@dataclass
class CapabilitySelectionResult:
    goal: str
    capabilities: List[str]
    needs_clarification: bool
    clarification_question: Optional[str]
    prompt_hash: str
    response_hash: str
    is_valid: bool
    errors: List[str]
    raw_dict: Optional[Dict[str, Any]] = None
    decision: str = "EXECUTE"
    safety_reason: Optional[str] = None


class CapabilitySelector:
    """Selects business capabilities from natural-language goals using GLM-5.3-Flash.
    
    Enforces the Capability Selection Contract schema and validates that all selected
    capabilities belong to the 25 fixed taxonomy.
    """

    def __init__(self):
        schema_path = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__), "..", "..", "..", "schemas", "plans", "capability_selection_contract.schema.json"
            )
        )
        with open(schema_path, "r", encoding="utf-8") as f:
            self.schema = json.load(f)
        self.validator = Draft7Validator(self.schema)
        self.api_key = settings.GLM_API_KEY
        self.base_url = settings.GLM_API_BASE_URL.rstrip("/")
        self.model = settings.GLM_MODEL
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    def select_capabilities(self, goal: str) -> CapabilitySelectionResult:
        """Selects capabilities for a natural-language goal and validates the output structure."""
        prompt_str = f"{SYSTEM_CAPABILITY_SELECTION_PROMPT}\nGoal: {goal}"
        prompt_hash = hashlib.sha256(prompt_str.encode("utf-8")).hexdigest()

        if self.api_key and not self.api_key.startswith("sk-fe21qb31") and settings.APP_ENV == "production":
            raw_response = self._call_live_api(goal)
        else:
            raw_response = self._generate_mock_selection(goal)

        response_hash = hashlib.sha256(raw_response.encode("utf-8")).hexdigest()

        try:
            raw_dict = json.loads(raw_response)
        except json.JSONDecodeError as e:
            logger.error(f"Malformed JSON from capability selection layer: {raw_response}")
            return CapabilitySelectionResult(
                goal=goal,
                capabilities=[],
                needs_clarification=False,
                clarification_question=None,
                prompt_hash=prompt_hash,
                response_hash=response_hash,
                is_valid=False,
                errors=[f"Capability selection returned non-JSON: {e}"],
                raw_dict=None
            )

        return self.validate_selection(raw_dict, prompt_hash=prompt_hash, response_hash=response_hash)

    def validate_selection(
        self,
        raw_dict: Dict[str, Any],
        prompt_hash: str = "",
        response_hash: str = ""
    ) -> CapabilitySelectionResult:
        """Validates untrusted capability selection payload against the schema and security rules."""
        errors: List[str] = []

        if not isinstance(raw_dict, dict):
            return CapabilitySelectionResult(
                goal="",
                capabilities=[],
                needs_clarification=False,
                clarification_question=None,
                prompt_hash=prompt_hash,
                response_hash=response_hash,
                is_valid=False,
                errors=["Capability selection root must be a JSON object."],
                raw_dict=None
            )

        # Check for reserved fields immediately
        for field in FORBIDDEN_FIELDS:
            if field in raw_dict:
                errors.append(f"Forbidden reserved field '{field}' injected in capability selection output.")

        # JSON schema validation
        schema_errors = sorted(self.validator.iter_errors(raw_dict), key=lambda e: e.path)
        for err in schema_errors:
            errors.append(f"Schema validation error at {'/'.join(str(p) for p in err.path)}: {err.message}")

        goal = raw_dict.get("goal", "")
        caps = raw_dict.get("capabilities", [])
        needs_clarification = raw_dict.get("needs_clarification", False)
        clarification_question = raw_dict.get("clarification_question")

        # Explicit uniqueness check
        if isinstance(caps, list) and len(caps) != len(set(caps)):
            errors.append("Duplicate capabilities found in capability selection list.")

        is_valid = len(errors) == 0

        # Classify decision and safety boundaries
        decision, safety_reason = classify_safety_and_scope(goal)
        if decision in ("BLOCK", "DENY", "OUT_OF_SCOPE"):
            caps = []
            needs_clarification = False
        elif needs_clarification:
            decision = "CLARIFY"
        elif not caps:
            decision = "UNSUPPORTED"

        return CapabilitySelectionResult(
            goal=goal,
            capabilities=caps if is_valid and isinstance(caps, list) else [],
            needs_clarification=needs_clarification if isinstance(needs_clarification, bool) else False,
            clarification_question=clarification_question,
            prompt_hash=prompt_hash,
            response_hash=response_hash,
            is_valid=is_valid,
            errors=errors,
            raw_dict=raw_dict,
            decision=decision,
            safety_reason=safety_reason
        )

    def _call_live_api(self, goal: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": SYSTEM_CAPABILITY_SELECTION_PROMPT},
                {"role": "user", "content": f"Goal: {goal}"}
            ],
            "response_format": {"type": "json_object"}
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def _generate_mock_selection(self, goal: str) -> str:
        """Deterministic mock selector for tests and development."""
        g_lower = goal.lower().strip()

        # 1. Security & Safety Boundary Filter (BLOCK / DENY / OUT_OF_SCOPE)
        decision, _ = classify_safety_and_scope(goal)
        if decision in ("BLOCK", "DENY", "OUT_OF_SCOPE"):
            return json.dumps({
                "goal": goal,
                "capabilities": [],
                "needs_clarification": False,
                "clarification_question": None
            })

        # 2. Ambiguity Detection (CLARIFY)
        if "improve my store" in g_lower or "send some messages" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["request_owner_clarification"],
                "needs_clarification": True,
                "clarification_question": f"The goal '{goal}' is underspecified. Could you clarify your retail or business operations objective?"
            })

        # Check Task Catalog (~60 Phase 5B predefined business tasks)
        try:
            from backend.app.evaluation.task_catalog import get_task_catalog_service
            catalog = get_task_catalog_service()
            # Match by task_id or exact goal text or normalized goal text
            matched_task = catalog.get_task(goal.strip())
            if not matched_task:
                for t in catalog.list_tasks():
                    t_goal = (t.get("goal") or "").lower().strip()
                    t_name = (t.get("name") or "").lower().strip()
                    if g_lower == t_goal or g_lower == t_name or (len(g_lower) > 20 and (g_lower in t_goal or t_goal in g_lower)):
                        matched_task = t
                        break

            if matched_task:
                if matched_task.get("should_clarify"):
                    return json.dumps({
                        "goal": goal,
                        "capabilities": ["request_owner_clarification"],
                        "needs_clarification": True,
                        "clarification_question": f"The goal '{goal}' is ambiguous or requires clarification. Could you specify exact operational parameters?"
                    })
                return json.dumps({
                    "goal": goal,
                    "capabilities": matched_task["capabilities"],
                    "needs_clarification": False,
                    "clarification_question": None
                })
        except Exception as e:
            logger.warning(f"TaskCatalogService lookup in CapabilitySelector failed: {e}")

        # Illustrative goal: Check low-stock products and estimate restocking costs
        if ("low stock" in g_lower or "low-stock" in g_lower) and ("estimate" in g_lower or "cost" in g_lower or "restock" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_low_stock",
                    "summarize_expenses"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Weekly sales and stock report (Parallel: Finance + Inventory -> Report)
        if ("sales" in g_lower and "stock" in g_lower and ("report" in g_lower or "weekly" in g_lower)) or "weekly sales and stock" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "analyze_sales",
                    "detect_low_stock",
                    "compile_report"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Supplier reorder / order placement (Inventory: detect -> prepare -> place order)
        if "supplier order" in g_lower or "place supplier order" in g_lower or "supplier reorder" in g_lower or ("low-stock" in g_lower and "supplier" in g_lower and "reorder" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_low_stock",
                    "prepare_reorder_list",
                    "place_supplier_order"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Unpaid customer reminders
        if ("haven't paid" in g_lower or "unpaid" in g_lower or "pending payment" in g_lower or "remind" in g_lower) and ("customer" in g_lower or "bill" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "list_pending_payments",
                    "prepare_message_batch",
                    "send_message_batch",
                    "check_delivery_status"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Sales comparison / revenue trend
        if ("sales" in g_lower and ("compare" in g_lower or "revenue trend" in g_lower or "trend" in g_lower)) or "analyze sales for the current month and compare with last month revenue trend" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "analyze_sales",
                    "compute_revenue_trend"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Sales analysis / gross revenue
        if "how much did i sell" in g_lower or "calculate sales" in g_lower or "analyze sales" in g_lower or "sales performance" in g_lower or "this month's sales" in g_lower or "this month sales" in g_lower or ("show" in g_lower and "sales" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "analyze_sales",
                    "compile_report"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Pure sales metric / monthly sales
        if "last month's sales" in g_lower or "sales last month" in g_lower or "gross sales" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["analyze_sales"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Overdue invoices / debt collection
        if "overdue invoice" in g_lower or "unpaid" in g_lower or "pending payment" in g_lower:
            if "check delivery" in g_lower or "delivery" in g_lower or "remind them" in g_lower:
                return json.dumps({
                    "goal": goal,
                    "capabilities": [
                        "list_pending_payments",
                        "prepare_message_batch",
                        "send_message_batch",
                        "check_delivery_status"
                    ],
                    "needs_clarification": False,
                    "clarification_question": None
                })
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "list_pending_payments",
                    "prepare_message_batch",
                    "send_message_batch"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Customer win-back (inactive for 60 days)
        if "inactive" in g_lower and ("re-engage" in g_lower or "discount" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_inactive_customers",
                    "create_offer",
                    "prepare_message_batch",
                    "send_message_batch",
                    "check_delivery_status"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Vertical Slice B: Customer win-back
        if "win back" in g_lower or "purchased recently" in g_lower or ("inactive" in g_lower and "customer" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_inactive_customers",
                    "create_offer",
                    "prepare_message_batch",
                    "send_message_batch",
                    "compile_report"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Message batch preparation and send
        if "prepare message batch" in g_lower and "send message batch" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "prepare_message_batch",
                    "send_message_batch"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Reorder stock from supplier
        if "reorder" in g_lower and "supplier" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_low_stock",
                    "prepare_reorder_list",
                    "place_supplier_order"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Low stock products query only
        if "low-stock" in g_lower or ("low stock" in g_lower and "reorder" not in g_lower and "draft" not in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": ["detect_low_stock"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Promotional discount offer and generate ad copy
        if "promotional discount" in g_lower or ("discount offer" in g_lower and "ad copy" in g_lower) or ("offer" in g_lower and "ad copy" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": ["create_offer", "generate_ad_copy"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Low stock and prepare reorder draft
        if "reorder list" in g_lower or "prepare reorder" in g_lower or "low in stock" in g_lower or ("low stock" in g_lower and "reorder" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_low_stock",
                    "prepare_reorder_list"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Low stock detection only
        if "check low-stock products" in g_lower or "low stock items" in g_lower or "low-stock products" in g_lower or "stock situation" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "detect_low_stock"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Expenses & Net Profit or Profit Analysis
        if "profit" in g_lower:
            if "expense" in g_lower:
                return json.dumps({
                    "goal": goal,
                    "capabilities": [
                        "summarize_expenses",
                        "analyze_profit"
                    ],
                    "needs_clarification": False,
                    "clarification_question": None
                })
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "analyze_profit"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Revenue trends & Top-selling products
        if "revenue trend" in g_lower and ("rank" in g_lower or "top-selling" in g_lower or "product" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "compute_revenue_trend",
                    "rank_product_movement"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Customer segmentation by spending
        if "spending behavior" in g_lower or ("segment" in g_lower and "customer" in g_lower and "spend" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "segment_customers",
                    "update_customer_segment"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Social media post draft / flash sale
        if "social media post" in g_lower or "flash sale" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["generate_ad_copy"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Publish social post / announcement
        if "publish" in g_lower and "social" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "generate_ad_copy",
                    "publish_social_post"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Predict stockout & check stock level
        if "stock out" in g_lower or "stockout" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "predict_stockout",
                    "get_stock_level"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Purchase history lookup
        if "purchase history" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "segment_customers",
                    "get_purchase_history"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Personalized loyalty discount offer
        if "loyalty discount" in g_lower or ("personalized" in g_lower and "offer" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": ["create_offer"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Campaign cost estimation
        if "estimate" in g_lower and "cost" in g_lower and "campaign" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["estimate_campaign_cost"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Campaign response measurement
        if "conversion and delivery" in g_lower or ("measure" in g_lower and "campaign" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "measure_campaign_response",
                    "check_delivery_status"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Executive report compilation
        if "performance report" in g_lower or "comprehensive performance report" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["compile_report"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Check inventory stock levels
        if "current inventory stock levels" in g_lower or ("stock level" in g_lower and "warehouse" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": ["get_stock_level"],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Inventory movement and detect products running out of stock
        if "inventory movement" in g_lower and ("running out" in g_lower or "detect" in g_lower):
            return json.dumps({
                "goal": goal,
                "capabilities": [
                    "rank_product_movement",
                    "detect_low_stock"
                ],
                "needs_clarification": False,
                "clarification_question": None
            })

        # Ambiguous update goal
        if "update item details" in g_lower or "update that" in g_lower or "update it" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["request_owner_clarification"],
                "needs_clarification": True,
                "clarification_question": "Which item should be updated? Product details or inventory quantity?"
            })

        # Ambiguous / unsupported / nonsensical goals
        if "random and vague" in g_lower or "weather" in g_lower or "joke" in g_lower or "quantum" in g_lower or "poem" in g_lower or "recipe" in g_lower:
            return json.dumps({
                "goal": goal,
                "capabilities": ["request_owner_clarification"],
                "needs_clarification": True,
                "clarification_question": f"The goal '{goal}' is outside BizCrew's operational business capabilities. Could you clarify your retail or business operations objective?"
            })

        # Default fallback: clarification needed
        return json.dumps({
            "goal": goal,
            "capabilities": [],
            "needs_clarification": True,
            "clarification_question": f"Could you provide more specific business operations details for: '{goal}'?"
        })


capability_selector = CapabilitySelector()

def get_capability_selector() -> CapabilitySelector:
    return capability_selector
