from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class StructuredGoal(BaseModel):
    """Validated, LLM-derived representation of the owner's business intent.

    This model intentionally contains no tenant, agent, tool, approval, or
    execution metadata. Those remain deterministic control-plane concerns.
    """

    model_config = ConfigDict(extra="forbid")

    goal: str = Field(min_length=5, max_length=1000)
    objective: str = Field(min_length=1, max_length=500)
    intent: str = Field(min_length=1, max_length=50)
    entities: List[str] = Field(default_factory=list, max_length=20)
    constraints: List[str] = Field(default_factory=list, max_length=20)
    clarification_needed: bool = False
    clarification_question: Optional[str] = Field(default=None, max_length=500)


class CapabilitySelection(BaseModel):
    """Untrusted capability proposal from the reasoning layer."""

    model_config = ConfigDict(extra="forbid")

    capabilities: List[str] = Field(default_factory=list, max_length=25)
    clarification_needed: bool = False
    clarification_question: Optional[str] = Field(default=None, max_length=500)
