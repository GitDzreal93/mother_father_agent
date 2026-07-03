from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


DecisionMode = Literal["report", "auto", "safe"]
DecisionCategory = Literal["shopping", "investment", "medical", "form", "travel", "career", "general"]
RiskLevel = Literal["low", "medium", "high"]
PersonaName = Literal["father", "mother"]


class PersonaReview(BaseModel):
    persona: PersonaName
    stance: str
    title: str
    bullets: list[str]
    confidence: float = Field(ge=0, le=1)


class FirstPrinciplesFrame(BaseModel):
    surface_goal: str
    root_need: str
    core_constraints: list[str]
    irreducible_facts: list[str]
    lowest_cost_path: str
    do_nothing_cost: str
    wrong_decision_cost: str


class EvidenceItem(BaseModel):
    grade: Literal["A", "B", "C", "D"]
    title: str
    summary: str


class ScoreCriterion(BaseModel):
    name: str
    weight: float = Field(ge=0, le=1)


class DecisionOption(BaseModel):
    name: str
    scores: dict[str, int]
    total_score: int = Field(ge=0, le=100)
    selected: bool = False


class SafetyGate(BaseModel):
    risk_level: RiskLevel
    allowed_action: Literal["auto_recommend", "require_confirmation", "report_only"]
    requires_user_confirmation: bool
    requires_professional_confirmation: bool
    blocked_actions: list[str]
    reason: str


class MemoryPatch(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    patch_type: str
    proposed_update: str
    confidence: float = Field(ge=0, le=1)
    status: Literal["pending", "approved", "rejected"] = "pending"
    source_decision_id: UUID | None = None
    source_report_id: UUID | None = None
    applied_at: datetime | None = None


class MemoryItem(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    memory_type: str
    category: DecisionCategory | None = None
    content: str
    confidence: float = Field(ge=0, le=1)
    status: Literal["active", "archived"] = "active"
    evidence_decision_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class WorkflowTraceStep(BaseModel):
    node_name: str
    status: Literal["completed", "skipped", "failed"]
    summary: str
    outputs: dict[str, str | int | float | bool | list[str]]


class DecisionReport(BaseModel):
    id: UUID
    decision_id: UUID
    version: int
    final_conclusion: str
    default_action: str
    confidence: float = Field(ge=0, le=1)
    first_principles: FirstPrinciplesFrame
    father_review: PersonaReview
    mother_review: PersonaReview
    evidence: list[EvidenceItem]
    criteria: list[ScoreCriterion]
    options: list[DecisionOption]
    safety_gate: SafetyGate
    action_plan: list[str]
    overthrow_conditions: list[str]
    memory_patch: MemoryPatch
    workflow_trace: list[WorkflowTraceStep] = Field(default_factory=list)
    created_at: datetime


class Decision(BaseModel):
    id: UUID
    goal: str
    category: DecisionCategory
    risk_level: RiskLevel
    status: Literal["draft", "running", "completed", "archived"]
    mode: DecisionMode
    final_recommendation: str
    confidence: float = Field(ge=0, le=1)
    user_final_choice: str | None = None
    final_choice_notes: str | None = None
    satisfaction_score: int | None = Field(default=None, ge=1, le=5)
    regret_score: int | None = Field(default=None, ge=1, le=5)
    created_at: datetime
    updated_at: datetime
    latest_report: DecisionReport


class CreateDecisionRequest(BaseModel):
    goal: str = Field(min_length=2)
    mode: DecisionMode = "report"


class FeedbackRequest(BaseModel):
    feedback_type: Literal["important", "not_important", "correction", "outcome", "style"]
    content: str = Field(min_length=1)


class FinalChoiceRequest(BaseModel):
    choice: str = Field(min_length=1)
    notes: str | None = None


class OutcomeReviewRequest(BaseModel):
    outcome_summary: str = Field(min_length=1)
    satisfaction_score: int = Field(ge=1, le=5)
    regret_score: int = Field(ge=1, le=5)
    lessons: list[str] = Field(default_factory=list)


class OutcomeReview(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    decision_id: UUID
    review_date: datetime
    outcome_summary: str
    satisfaction_score: int = Field(ge=1, le=5)
    regret_score: int = Field(ge=1, le=5)
    lessons: list[str] = Field(default_factory=list)
    created_at: datetime


class RecalculateReportRequest(BaseModel):
    father_strictness: int = Field(default=82, ge=0, le=100)
    mother_warmth: int = Field(default=76, ge=0, le=100)
    criteria_weights: dict[str, float] = Field(default_factory=dict)


class PersonaPreferences(BaseModel):
    father_strictness: int = Field(default=82, ge=0, le=100)
    mother_warmth: int = Field(default=76, ge=0, le=100)
    synthesis_style: Literal["conclusion_first", "analysis_first", "action_first"] = "conclusion_first"


class ReportVersionDiff(BaseModel):
    decision_id: UUID
    from_version: int
    to_version: int
    changes: dict[str, dict[str, str | int | float | bool | list[str] | None]]
