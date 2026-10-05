import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    String, Boolean, DateTime, Integer, Numeric, Text, ForeignKey,
    UniqueConstraint, CheckConstraint, PrimaryKeyConstraint, ForeignKeyConstraint, func
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB, ARRAY
from sqlalchemy.types import TypeDecorator, CHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.session import Base


# Cross-dialect UUID handling (supports PG native UUID and fallback string UUID)
class GUID(TypeDecorator):
    impl = PG_UUID(as_uuid=True)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        else:
            return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == "postgresql":
            return value
        else:
            return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(str(value))


# Cross-dialect JSONB handling
class JSONType(TypeDecorator):
    impl = JSONB
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        else:
            return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if dialect.name != "postgresql" and value is not None:
            import json
            return json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        if dialect.name != "postgresql" and value is not None:
            import json
            return json.loads(value)
        return value


# 1. Tenancy & Authentication
class Business(Base):
    __tablename__ = "businesses"

    business_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())


class BusinessUser(Base):
    __tablename__ = "business_users"

    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("users.user_id", ondelete="RESTRICT"), primary_key=True)
    tenant_role: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


# 2. Business Memory
class BusinessMemory(Base):
    __tablename__ = "business_memory"

    memory_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    value_numeric: Mapped[Optional[float]] = mapped_column(Numeric(12, 4), nullable=True)
    value_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    confirmed_by_user_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())


# 3. Static Platform Registries
class AgentRegistry(Base):
    __tablename__ = "agent_registry"

    agent_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    layer: Mapped[str] = mapped_column(String(30), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    registry_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


class CapabilityRegistry(Base):
    __tablename__ = "capability_registry"

    capability_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    action_class: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False)
    input_schema: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    output_schema: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    data_scopes: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False)
    verification_rule: Mapped[str] = mapped_column(String(100), nullable=False)
    registry_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


class AgentCapability(Base):
    __tablename__ = "agent_capabilities"

    agent_id: Mapped[str] = mapped_column(String(50), ForeignKey("agent_registry.agent_id"), primary_key=True)
    capability_id: Mapped[str] = mapped_column(String(50), ForeignKey("capability_registry.capability_id"), primary_key=True)
    registry_version: Mapped[str] = mapped_column(String(20), default="1.0.0", primary_key=True)


class ToolRegistry(Base):
    __tablename__ = "tool_registry"

    tool_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    connector_type: Mapped[str] = mapped_column(String(30), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    supports_failure_injection: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


class CapabilityTool(Base):
    __tablename__ = "capability_tools"

    capability_id: Mapped[str] = mapped_column(String(50), ForeignKey("capability_registry.capability_id"), primary_key=True)
    tool_id: Mapped[str] = mapped_column(String(50), ForeignKey("tool_registry.tool_id"), primary_key=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    registry_version: Mapped[str] = mapped_column(String(20), default="1.0.0", primary_key=True)


# 4. Workflows Core & Execution Graph
class Workflow(Base):
    __tablename__ = "workflows"

    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=False)
    natural_language_goal: Mapped[str] = mapped_column(Text, nullable=False)
    structured_goal: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    validation_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    replan_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    registry_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    model_version: Mapped[str] = mapped_column(String(50), default="glm-5.3-flash", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    tasks: Mapped[List["WorkflowTask"]] = relationship("WorkflowTask", back_populates="workflow")


class WorkflowTask(Base):
    __tablename__ = "workflow_tasks"

    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), primary_key=True)
    task_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    capability_id: Mapped[str] = mapped_column(String(50), ForeignKey("capability_registry.capability_id"), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(50), ForeignKey("agent_registry.agent_id"), nullable=False)
    action_class: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    input_parameters: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_ref: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="tasks")


class WorkflowTaskDependency(Base):
    __tablename__ = "workflow_task_dependencies"

    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    task_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    depends_on_task_id: Mapped[str] = mapped_column(String(50), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_id", "task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["workflow_id", "depends_on_task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
    )


class WorkflowOutput(Base):
    __tablename__ = "workflow_outputs"

    output_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, nullable=False)
    task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    output_data: Mapped[Any] = mapped_column(JSONType, nullable=False)
    item_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_id", "task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
        UniqueConstraint("workflow_id", "task_id", "field_name", name="uq_workflow_output_field"),
    )


class WorkflowCheckpoint(Base):
    __tablename__ = "workflow_checkpoints"

    checkpoint_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), nullable=False)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    last_completed_task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    snapshot_state: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        UniqueConstraint("workflow_id", "step_number", name="uq_workflow_checkpoint_step"),
    )


# 5. Safety & Approvals
class Approval(Base):
    __tablename__ = "approvals"

    approval_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), nullable=False)
    task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    decided_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID, ForeignKey("users.user_id", ondelete="RESTRICT"), nullable=True)
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_id", "task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
    )


class ApprovalBinding(Base):
    __tablename__ = "approval_bindings"

    binding_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    approval_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("approvals.approval_id", ondelete="RESTRICT"), unique=True, nullable=False)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, nullable=False)
    task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    capability_id: Mapped[str] = mapped_column(String(50), ForeignKey("capability_registry.capability_id"), nullable=False)
    channel: Mapped[str] = mapped_column(String(50), nullable=False)
    content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    recipient_list_hash: Mapped[Optional[str]] = mapped_column(CHAR(64), nullable=True)
    single_use_nonce: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    is_consumed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consumed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_id", "task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
    )


# 6. Execution Tracking, Reliability & Idempotency
class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    idempotency_key: Mapped[str] = mapped_column(String(255), primary_key=True)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), nullable=False)
    task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    recipient_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    operation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_id", "task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
    )


class ProviderLedger(Base):
    __tablename__ = "provider_ledger"

    ledger_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), nullable=False)
    task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tool_id: Mapped[str] = mapped_column(String(50), ForeignKey("tool_registry.tool_id"), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(255), ForeignKey("idempotency_keys.idempotency_key"), nullable=False)
    recipient_identifier: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    dispatch_status: Mapped[str] = mapped_column(String(20), nullable=False)
    external_reference_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    response_payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    error_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["workflow_id", "task_id"],
            ["workflow_tasks.workflow_id", "workflow_tasks.task_id"],
            ondelete="RESTRICT"
        ),
    )


# 7. Independent Verification & Re-planning
class VerificationResult(Base):
    __tablename__ = "verification_results"

    verification_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), nullable=False)
    task_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    verification_rule: Mapped[str] = mapped_column(String(100), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    expected_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    verified_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    discrepancy_details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


class WorkflowReplan(Base):
    __tablename__ = "workflow_replans"

    replan_id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), unique=True, nullable=False)
    triggering_task_id: Mapped[str] = mapped_column(String(50), nullable=False)
    triggering_error: Mapped[str] = mapped_column(Text, nullable=False)
    preserved_task_ids: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False)
    new_task_ids: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=False)
    replan_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())


# 8. Append-Only Audit Event Log
class AuditEvent(Base):
    __tablename__ = "audit_events"

    audit_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("businesses.business_id", ondelete="RESTRICT"), nullable=False)
    workflow_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID, ForeignKey("workflows.workflow_id", ondelete="RESTRICT"), nullable=True)
    step: Mapped[int] = mapped_column(Integer, nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    payload_json: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    prompt_hash: Mapped[Optional[str]] = mapped_column(CHAR(64), nullable=True)
    response_hash: Mapped[Optional[str]] = mapped_column(CHAR(64), nullable=True)
    registry_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    model_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
