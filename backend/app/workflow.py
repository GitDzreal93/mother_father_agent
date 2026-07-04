from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable
from uuid import UUID, uuid4

from .schemas import (
    AdversarialReview,
    DecisionCategory,
    DecisionOption,
    DecisionReport,
    EvidenceItem,
    FirstPrinciplesFrame,
    MemoryPatch,
    PersonaReview,
    RiskLevel,
    SafetyGate,
    ScoreCriterion,
    SkillRef,
    WorkflowTraceStep,
)


@dataclass
class DecisionWorkflowState:
    goal: str
    mode: str
    created_at: datetime
    confidence_delta: float = 0
    version: int = 1
    decision_id: UUID | None = None
    category: DecisionCategory | None = None
    risk_level: RiskLevel | None = None
    first_principles: FirstPrinciplesFrame | None = None
    father_review: PersonaReview | None = None
    mother_review: PersonaReview | None = None
    evidence: list[EvidenceItem] = field(default_factory=list)
    criteria: list[ScoreCriterion] = field(default_factory=list)
    options: list[DecisionOption] = field(default_factory=list)
    skills: list[SkillRef] = field(default_factory=list)
    adversarial_review: AdversarialReview | None = None
    safety_gate: SafetyGate | None = None
    default_action: str | None = None
    confidence: float | None = None
    final_conclusion: str | None = None
    action_plan: list[str] = field(default_factory=list)
    overthrow_conditions: list[str] = field(default_factory=list)
    memory_patch: MemoryPatch | None = None
    trace: list[WorkflowTraceStep] = field(default_factory=list)


WorkflowNode = Callable[[DecisionWorkflowState], WorkflowTraceStep]


class DecisionWorkflow:
    def __init__(self, nodes: list[WorkflowNode]) -> None:
        self.nodes = nodes

    def run(self, state: DecisionWorkflowState) -> DecisionWorkflowState:
        for node in self.nodes:
            state.trace.append(node(state))
        return state


def build_workflow_report(
    state: DecisionWorkflowState,
    nodes: list[WorkflowNode],
) -> DecisionReport:
    state = DecisionWorkflow(nodes).run(state)
    return DecisionReport(
        id=uuid4(),
        decision_id=state.decision_id or uuid4(),
        version=state.version,
        final_conclusion=state.final_conclusion or "",
        default_action=state.default_action or "",
        confidence=state.confidence or 0.5,
        first_principles=state.first_principles,
        father_review=state.father_review,
        mother_review=state.mother_review,
        evidence=state.evidence,
        criteria=state.criteria,
        options=state.options,
        safety_gate=state.safety_gate,
        action_plan=state.action_plan,
        overthrow_conditions=state.overthrow_conditions,
        adversarial_review=state.adversarial_review,
        skills=state.skills,
        memory_patch=state.memory_patch,
        workflow_trace=state.trace,
        created_at=state.created_at,
    )


def completed_step(
    node_name: str,
    summary: str,
    outputs: dict[str, str | int | float | bool | list[str]],
) -> WorkflowTraceStep:
    return WorkflowTraceStep(
        node_name=node_name,
        status="completed",
        summary=summary,
        outputs=outputs,
    )
