import os
import json
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.app.db.models.core import (
    CapabilityRegistry, AgentRegistry, AgentCapability,
    ToolRegistry, CapabilityTool
)
from backend.app.core.logging import get_logger

logger = get_logger("RegistryEngine")


@dataclass(frozen=True)
class CapabilityDefinition:
    capability_id: str
    action_class: str
    description: str
    requires_approval: bool
    data_scopes: List[str]
    verification_rule: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    registry_version: str = "1.0.0"


@dataclass(frozen=True)
class AgentDefinition:
    agent_id: str
    name: str
    description: str
    layer: str  # 'control_plane' or 'worker_agent'
    capabilities: List[str]
    registry_version: str = "1.0.0"


@dataclass(frozen=True)
class ToolDefinition:
    tool_id: str
    name: str
    connector_type: str
    is_simulated: bool
    supports_failure_injection: bool
    is_active: bool = True


class RegistryEngine:
    """Authoritative platform registry engine managing capabilities, agents, and tools.
    
    Provides sub-millisecond in-memory resolution with zero LLM bypass.
    """

    def __init__(self, db: Optional[Session] = None):
        self._capabilities: Dict[str, CapabilityDefinition] = {}
        self._agents: Dict[str, AgentDefinition] = {}
        self._tools: Dict[str, ToolDefinition] = {}
        self._capability_to_agent: Dict[str, str] = {}
        self._capability_to_tools: Dict[str, List[str]] = {}
        self.load(db)

    def load(self, db: Optional[Session] = None):
        """Loads registries from database if available, or from canonical seed files."""
        if db:
            try:
                self._load_from_db(db)
                logger.info("Successfully loaded registries from database.")
                return
            except Exception as e:
                logger.warning(f"Failed to load registries from database, falling back to static schema files: {e}")

        self._load_from_static()
        logger.info("Successfully loaded registries from static schema files.")

    def _load_from_db(self, db: Session):
        caps = db.scalars(select(CapabilityRegistry)).all()
        agents = db.scalars(select(AgentRegistry)).all()
        tools = db.scalars(select(ToolRegistry)).all()
        agent_caps = db.scalars(select(AgentCapability)).all()
        cap_tools = db.scalars(select(CapabilityTool)).all()

        if len(caps) != 25 or len(agents) != 6:
            raise ValueError(f"Incomplete registry seed in DB (found {len(caps)} caps, {len(agents)} agents)")

        for c in caps:
            self._capabilities[c.capability_id] = CapabilityDefinition(
                capability_id=c.capability_id,
                action_class=c.action_class,
                description=c.description,
                requires_approval=c.requires_approval,
                data_scopes=list(c.data_scopes),
                verification_rule=c.verification_rule,
                input_schema=c.input_schema,
                output_schema=c.output_schema,
                registry_version=c.registry_version
            )

        for t in tools:
            self._tools[t.tool_id] = ToolDefinition(
                tool_id=t.tool_id,
                name=t.name,
                connector_type=t.connector_type,
                is_simulated=t.is_simulated,
                supports_failure_injection=t.supports_failure_injection,
                is_active=t.is_active
            )

        for ac in agent_caps:
            self._capability_to_agent[ac.capability_id] = ac.agent_id

        for ct in cap_tools:
            if ct.capability_id not in self._capability_to_tools:
                self._capability_to_tools[ct.capability_id] = []
            if ct.is_default:
                self._capability_to_tools[ct.capability_id].insert(0, ct.tool_id)
            else:
                self._capability_to_tools[ct.capability_id].append(ct.tool_id)

        for a in agents:
            owned = [cap for cap, ag in self._capability_to_agent.items() if ag == a.agent_id]
            self._agents[a.agent_id] = AgentDefinition(
                agent_id=a.agent_id,
                name=a.name,
                description=a.description,
                layer=a.layer,
                capabilities=owned,
                registry_version=a.registry_version
            )

        self._validate_consistency()

    def _load_from_static(self):
        """Loads canonical definitions from schemas/capabilities/ directory."""
        schemas_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "schemas", "capabilities")
        )
        if not os.path.exists(schemas_dir):
            raise FileNotFoundError(f"Schemas directory not found at {schemas_dir}")

        for fname in os.listdir(schemas_dir):
            if fname.endswith(".json"):
                cap_id = fname.replace(".json", "")
                with open(os.path.join(schemas_dir, fname), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._capabilities[cap_id] = CapabilityDefinition(
                        capability_id=cap_id,
                        action_class=data["action_class"],
                        description=data.get("description", f"Canonical capability {cap_id}"),
                        requires_approval=data["requires_approval"],
                        data_scopes=data.get("required_permissions", []),
                        verification_rule=data.get("verification_rule", "schema_validation"),
                        input_schema=data.get("inputs", {}),
                        output_schema=data.get("outputs", {}),
                        registry_version=data.get("version", "1.0.0")
                    )

        # Static Agent Mappings
        agent_mappings = {
            "orchestrator": ["request_owner_clarification", "compile_report"],
            "customer_agent": ["detect_inactive_customers", "segment_customers", "get_purchase_history", "update_customer_segment"],
            "finance_agent": ["analyze_sales", "compute_revenue_trend", "summarize_expenses", "list_pending_payments", "estimate_campaign_cost", "analyze_profit"],
            "inventory_agent": ["get_stock_level", "detect_low_stock", "predict_stockout", "rank_product_movement", "prepare_reorder_list", "place_supplier_order"],
            "marketing_agent": ["create_offer", "generate_ad_copy", "measure_campaign_response"],
            "communication_agent": ["prepare_message_batch", "send_message_batch", "check_delivery_status", "publish_social_post"]
        }
        for ag_id, caps in agent_mappings.items():
            self._agents[ag_id] = AgentDefinition(
                agent_id=ag_id,
                name=ag_id.replace("_", " ").title(),
                description=f"Stateless agent {ag_id}",
                layer="control_plane" if ag_id == "orchestrator" else "worker_agent",
                capabilities=caps
            )
            for c in caps:
                self._capability_to_agent[c] = ag_id

        # Static Tool Mappings
        tool_mappings = {
            "analyze_sales": ["postgres_repo"],
            "compute_revenue_trend": ["postgres_repo"],
            "summarize_expenses": ["postgres_repo"],
            "list_pending_payments": ["postgres_repo"],
            "estimate_campaign_cost": ["cost_calculator"],
            "analyze_profit": ["postgres_repo"],
            "detect_inactive_customers": ["postgres_repo"],
            "segment_customers": ["postgres_repo"],
            "get_purchase_history": ["postgres_repo"],
            "update_customer_segment": ["postgres_repo"],
            "get_stock_level": ["postgres_repo"],
            "detect_low_stock": ["postgres_repo"],
            "predict_stockout": ["postgres_repo", "moving_average"],
            "rank_product_movement": ["postgres_repo"],
            "prepare_reorder_list": ["postgres_repo"],
            "place_supplier_order": ["supplier_api", "supplier_simulator"],
            "create_offer": ["llm_generate"],
            "generate_ad_copy": ["llm_generate"],
            "measure_campaign_response": ["postgres_repo"],
            "prepare_message_batch": ["template_renderer"],
            "send_message_batch": ["smtp_mailpit", "whatsapp_simulator"],
            "check_delivery_status": ["smtp_mailpit", "whatsapp_simulator"],
            "publish_social_post": ["meta_simulator"],
            "request_owner_clarification": ["ui_prompt"],
            "compile_report": ["report_builder"]
        }
        self._capability_to_tools = tool_mappings

        self._validate_consistency()

    def _validate_consistency(self):
        """Fails fast if any of the 25 capabilities is missing or lacks owner."""
        if len(self._capabilities) != 25:
            raise ValueError(f"Registry corruption: expected 25 capabilities, found {len(self._capabilities)}")

        for cap_id, cap in self._capabilities.items():
            if cap_id not in self._capability_to_agent:
                raise ValueError(f"Orphaned capability {cap_id} has no registered agent")
            if cap_id not in self._capability_to_tools or not self._capability_to_tools[cap_id]:
                raise ValueError(f"Capability {cap_id} has no assigned tools")

    def resolve_capability(self, capability_id: str) -> CapabilityDefinition:
        if capability_id not in self._capabilities:
            raise KeyError(f"Unknown capability: {capability_id}. Must belong to fixed 25 taxonomy.")
        return self._capabilities[capability_id]

    def resolve_agent_for_capability(self, capability_id: str) -> str:
        self.resolve_capability(capability_id)
        return self._capability_to_agent[capability_id]

    def resolve_tools_for_capability(self, capability_id: str) -> List[str]:
        """Return registered tools for a capability, preferring the registry order."""
        self.resolve_capability(capability_id)
        return list(self._capability_to_tools.get(capability_id, []))

    def resolve_active_tools_for_capability(self, capability_id: str) -> List[str]:
        """Return only active registered tools for deterministic Phase 3 selection."""
        tools = self.resolve_tools_for_capability(capability_id)
        active = [tool_id for tool_id in tools if tool_id not in self._tools or self._tools[tool_id].is_active]
        if not active:
            raise RuntimeError(
                f"No active registered tool is available for capability '{capability_id}'."
            )
        return active

    def select_default_tool_for_capability(self, capability_id: str) -> str:
        """Select the first active registered tool; LLM output cannot override this."""
        return self.resolve_active_tools_for_capability(capability_id)[0]

    def get_agent_definition(self, agent_id: str) -> AgentDefinition:
        if agent_id not in self._agents:
            raise KeyError(f"Unknown registered agent: {agent_id}")
        return self._agents[agent_id]

    def get_action_class(self, capability_id: str) -> str:
        return self.resolve_capability(capability_id).action_class

    def get_verification_rule(self, capability_id: str) -> str:
        return self.resolve_capability(capability_id).verification_rule

    def requires_approval(self, capability_id: str) -> bool:
        action_class = self.get_action_class(capability_id)
        return action_class in ("send", "money", "modify")

    def list_capabilities(self) -> List[str]:
        return sorted(list(self._capabilities.keys()))

    def list_agents(self) -> List[str]:
        return sorted(list(self._agents.keys()))


# Global default instance
registry_engine = RegistryEngine()

def get_registry_engine() -> RegistryEngine:
    return registry_engine

