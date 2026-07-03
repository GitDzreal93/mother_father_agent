from __future__ import annotations

from uuid import UUID

from .decision_engine import build_decision
from .schemas import CreateDecisionRequest, Decision, FeedbackRequest, PersonaPreferences


class InMemoryStore:
    def __init__(self) -> None:
        self.decisions: dict[UUID, Decision] = {}
        self.feedback: dict[UUID, list[FeedbackRequest]] = {}
        self.persona_preferences = PersonaPreferences()
        self.seed()

    def seed(self) -> None:
        if self.decisions:
            return
        goals = [
            "帮我判断是否应该买 Mac mini M4，主要用于前端开发，预算有限。",
            "帮我规划东京旅行预算方案，希望舒服但不要超支。",
            "帮我判断某只股票是否值得纳入观察，当前我有买入冲动。",
            "帮我检查这个申请表，避免填错或漏材料。",
        ]
        for goal in goals:
            decision = build_decision(CreateDecisionRequest(goal=goal, mode="report"))
            self.decisions[decision.id] = decision

    def list_decisions(self) -> list[Decision]:
        return sorted(self.decisions.values(), key=lambda item: item.created_at, reverse=True)

    def get_decision(self, decision_id: UUID) -> Decision | None:
        return self.decisions.get(decision_id)

    def create_decision(self, request: CreateDecisionRequest) -> Decision:
        decision = build_decision(request)
        self.decisions[decision.id] = decision
        return decision

    def add_feedback(self, decision_id: UUID, feedback: FeedbackRequest) -> None:
        self.feedback.setdefault(decision_id, []).append(feedback)


store = InMemoryStore()
