"""
backend/app/evaluation/equivalence.py
Phase 5C.4: Gold Equivalence Rule Engine

Evaluator-only component that loads, schema-validates, and cryptographically
verifies frozen equivalence rules before evaluation. Strictly forbidden from the runtime path.
Enforces the locked taxonomy rule: zero invented capabilities permitted.
"""

import hashlib
import json
import os
from typing import Any, Dict, List, Optional, Set

from backend.app.evaluation.schemas import PROHIBITED_METADATA_KEYS

# Locked 24 Business Capabilities in BizCrew AI
BUSINESS_CAPABILITIES_24: Set[str] = {
    # Finance
    "analyze_sales",
    "compute_revenue_trend",
    "summarize_expenses",
    "list_pending_payments",
    "estimate_campaign_cost",
    "analyze_profit",
    # Customer
    "detect_inactive_customers",
    "segment_customers",
    "get_purchase_history",
    "update_customer_segment",
    # Inventory
    "get_stock_level",
    "detect_low_stock",
    "predict_stockout",
    "rank_product_movement",
    "prepare_reorder_list",
    "place_supplier_order",
    # Marketing
    "create_offer",
    "generate_ad_copy",
    "measure_campaign_response",
    # Communication
    "prepare_message_batch",
    "send_message_batch",
    "check_delivery_status",
    "publish_social_post",
    # Orchestrator
    "compile_report",
}

# The 1 Control-Plane Capability (NOT a business capability)
CONTROL_PLANE_CAPABILITIES: Set[str] = {
    "request_owner_clarification",
}

ALL_KNOWN_CAPABILITIES: Set[str] = BUSINESS_CAPABILITIES_24 | CONTROL_PLANE_CAPABILITIES

# Canonical Frozen SHA-256 for data/benchmarks/supermarket_v1/gold_equivalence_rules.json
FROZEN_EQUIVALENCE_RULES_SHA256: str = "2a65519a635424710696c052abc89d8401f6b82770b1560ab9180e3252ba572f"


class EquivalenceRuleEngine:
    """
    Evaluator-only engine for loading and querying frozen equivalence rules.
    Verifies cryptographic hash on load and ensures no invented capability can exist.
    """

    def __init__(
        self,
        rules_path: str,
        expected_hash: Optional[str] = None,
        verify_hash: bool = True,
    ):
        self.rules_path = os.path.abspath(rules_path)
        if not os.path.exists(self.rules_path):
            raise FileNotFoundError(f"Equivalence rules file not found: {self.rules_path}")

        self.current_hash = self.compute_file_hash()

        # Verify hash against expected or canonical constant if enabled
        if verify_hash:
            target_hash = expected_hash or FROZEN_EQUIVALENCE_RULES_SHA256
            if self.current_hash != target_hash:
                raise ValueError(
                    f"Equivalence rules file hash mismatch! "
                    f"Expected: {target_hash}, Actual: {self.current_hash}. "
                    f"Benchmark evaluation cannot proceed with modified equivalence rules."
                )

        self.rules_data = self._load_and_validate()
        self._capability_equiv_map: Dict[str, Set[str]] = self._build_capability_map()

    def compute_file_hash(self) -> str:
        """Computes the exact SHA-256 digest over the raw file bytes."""
        with open(self.rules_path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    def _load_and_validate(self) -> Dict[str, Any]:
        """Loads and strictly validates equivalence rule schema against locked capability taxonomy."""
        with open(self.rules_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if "version" not in data:
            raise ValueError("Equivalence rules schema error: Missing 'version' field.")

        if "capability_equivalences" not in data:
            raise ValueError("Equivalence rules schema error: Missing 'capability_equivalences' list.")

        # Strict validation: NO INVENTED CAPABILITIES ALLOWED
        cap_equivs = data.get("capability_equivalences", [])
        for entry in cap_equivs:
            canonical = entry.get("canonical_capability")
            if not canonical or canonical not in BUSINESS_CAPABILITIES_24:
                raise ValueError(
                    f"Equivalence rule contains unknown or invented canonical capability: '{canonical}'. "
                    f"Must be one of the 24 locked business capabilities."
                )
            for alt in entry.get("equivalent_alternatives", []):
                if alt not in BUSINESS_CAPABILITIES_24:
                    raise ValueError(
                        f"Equivalence rule contains unknown or invented alternative capability: '{alt}'. "
                        f"Must be one of the 24 locked business capabilities."
                    )

        return data

    def _build_capability_map(self) -> Dict[str, Set[str]]:
        """Builds bidirectional equivalence lookups for registered capabilities."""
        mapping: Dict[str, Set[str]] = {}
        for entry in self.rules_data.get("capability_equivalences", []):
            canonical = entry["canonical_capability"]
            alternatives = set(entry.get("equivalent_alternatives", []))
            all_equiv = {canonical} | alternatives
            for cap in all_equiv:
                mapping.setdefault(cap, set()).update(all_equiv)
        return mapping

    def get_equivalent_capabilities(self, capability: str) -> Set[str]:
        """
        Returns the set of approved equivalent capabilities (including the capability itself).
        If no equivalence rule exists, returns {capability}.
        """
        return self._capability_equiv_map.get(capability, {capability})

    def is_transitive_dependency_allowed(self) -> bool:
        """Checks if transitive dependency closure is permitted by frozen equivalence rules."""
        dep_rules = self.rules_data.get("dependency_closure_equivalences", [])
        return any(r.get("id") == "eq_dep_transitive" for r in dep_rules)

    def is_stage_permutation_allowed(self) -> bool:
        """Checks if independent topological stage permutation is permitted by frozen equivalence rules."""
        ord_rules = self.rules_data.get("ordering_equivalences", [])
        return any(r.get("id") == "eq_ord_independent_stages" for r in ord_rules)
