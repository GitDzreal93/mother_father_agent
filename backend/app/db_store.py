from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, String, create_engine, delete, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .decision_engine import build_decision, build_report
from .schemas import (
    CreateDecisionRequest,
    Decision,
    DecisionReport,
    FeedbackRequest,
    FinalChoiceRequest,
    MemoryItem,
    MemoryPatch,
    OutcomeReview,
    OutcomeReviewRequest,
    PersonaPreferences,
    ReportVersionDiff,
)


DEFAULT_DATABASE_URL = "sqlite:///./data/mother_father.db"


class Base(DeclarativeBase):
    pass


class DecisionRecord(Base):
    __tablename__ = "decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)


class FeedbackRecord(Base):
    __tablename__ = "decision_feedback"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class ReportRecord(Base):
    __tablename__ = "decision_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    decision_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    version: Mapped[int] = mapped_column(index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)


class PreferenceRecord(Base):
    __tablename__ = "persona_preferences"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class MemoryPatchRecord(Base):
    __tablename__ = "memory_patches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    decision_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    report_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    applied_at: Mapped[str | None] = mapped_column(String, nullable=True)


class MemoryItemRecord(Base):
    __tablename__ = "memory_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)
    updated_at: Mapped[str] = mapped_column(String, nullable=False)


class OutcomeReviewRecord(Base):
    __tablename__ = "outcome_reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    decision_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[str] = mapped_column(String, nullable=False)


class DatabaseDecisionStore:
    def __init__(self, database_url: str | None = None, seed_defaults: bool = False) -> None:
        self.database_url = database_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
        self._ensure_sqlite_parent_dir()
        connect_args = {"check_same_thread": False} if self.database_url.startswith("sqlite") else {}
        self.engine = create_engine(self.database_url, connect_args=connect_args)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        Base.metadata.create_all(self.engine)
        if seed_defaults:
            self.seed()

    def seed(self) -> None:
        with self.session_factory() as session:
            if session.scalar(select(DecisionRecord.id).limit(1)):
                return

        goals = [
            "帮我判断是否应该买 Mac mini M4，主要用于前端开发，预算有限。",
            "帮我规划东京旅行预算方案，希望舒服但不要超支。",
            "帮我判断某只股票是否值得纳入观察，当前我有买入冲动。",
            "帮我检查这个申请表，避免填错或漏材料。",
        ]
        for goal in goals:
            self.create_decision(CreateDecisionRequest(goal=goal, mode="report"))

    def list_decisions(self) -> list[Decision]:
        with self.session_factory() as session:
            records = session.scalars(select(DecisionRecord)).all()
        decisions = [self._from_payload(record.payload) for record in records]
        return sorted(decisions, key=lambda item: self._sort_datetime(item.created_at), reverse=True)

    def get_decision(self, decision_id: UUID) -> Decision | None:
        with self.session_factory() as session:
            record = session.get(DecisionRecord, str(decision_id))
        if record is None:
            return None
        return self._from_payload(record.payload)

    def create_decision(self, request: CreateDecisionRequest) -> Decision:
        decision = build_decision(request)
        self.save_decision(decision)
        return decision

    def save_decision(self, decision: Decision) -> None:
        self._attach_memory_patch_source(decision)
        with self.session_factory() as session:
            self._save_decision_record(session, decision)
            self._upsert_report_record(session, decision.latest_report)
            self._upsert_memory_patch_record(session, decision.latest_report.memory_patch, decision.latest_report.created_at)
            session.commit()

    def add_feedback(self, decision_id: UUID, feedback: FeedbackRequest) -> None:
        with self.session_factory() as session:
            session.add(
                FeedbackRecord(
                    decision_id=str(decision_id),
                    payload=feedback.model_dump(mode="json"),
                )
            )
            session.commit()

    def delete_decision(self, decision_id: UUID) -> bool:
        decision_key = str(decision_id)
        with self.session_factory() as session:
            record = session.get(DecisionRecord, decision_key)
            if record is None:
                return False

            memory_item_records = session.scalars(select(MemoryItemRecord)).all()
            for memory_record in memory_item_records:
                item = MemoryItem.model_validate(memory_record.payload)
                evidence_ids = {str(item_id) for item_id in item.evidence_decision_ids}
                if decision_key in evidence_ids:
                    session.delete(memory_record)

            session.execute(delete(ReportRecord).where(ReportRecord.decision_id == decision_key))
            session.execute(delete(FeedbackRecord).where(FeedbackRecord.decision_id == decision_key))
            session.execute(delete(OutcomeReviewRecord).where(OutcomeReviewRecord.decision_id == decision_key))
            session.execute(delete(MemoryPatchRecord).where(MemoryPatchRecord.decision_id == decision_key))
            session.delete(record)
            session.commit()
            return True

    def record_final_choice(self, decision_id: UUID, request: FinalChoiceRequest) -> Decision:
        decision = self.get_decision(decision_id)
        if decision is None:
            raise KeyError(decision_id)
        decision.user_final_choice = request.choice
        decision.final_choice_notes = request.notes
        decision.updated_at = datetime.now(UTC)
        self.save_decision(decision)
        return decision

    def add_outcome_review(self, decision_id: UUID, request: OutcomeReviewRequest) -> OutcomeReview:
        decision = self.get_decision(decision_id)
        if decision is None:
            raise KeyError(decision_id)
        now = datetime.now(UTC)
        review = OutcomeReview(
            decision_id=decision.id,
            review_date=now,
            outcome_summary=request.outcome_summary,
            satisfaction_score=request.satisfaction_score,
            regret_score=request.regret_score,
            lessons=request.lessons,
            created_at=now,
        )
        decision.satisfaction_score = request.satisfaction_score
        decision.regret_score = request.regret_score
        decision.updated_at = now
        outcome_patch = self._build_outcome_memory_patch(decision, review)

        with self.session_factory() as session:
            session.add(
                OutcomeReviewRecord(
                    id=str(review.id),
                    decision_id=str(decision.id),
                    payload=review.model_dump(mode="json"),
                    created_at=review.created_at.isoformat(),
                )
            )
            self._save_decision_record(session, decision)
            self._upsert_report_record(session, decision.latest_report)
            self._upsert_memory_patch_record(session, outcome_patch, now)
            session.commit()
        return review

    def list_outcome_reviews(self, decision_id: UUID) -> list[OutcomeReview]:
        with self.session_factory() as session:
            records = session.scalars(
                select(OutcomeReviewRecord).where(OutcomeReviewRecord.decision_id == str(decision_id))
            ).all()
        reviews = [OutcomeReview.model_validate(record.payload) for record in records]
        return sorted(reviews, key=lambda review: self._sort_datetime(review.created_at), reverse=True)

    def apply_clarifications(self, decision_id: UUID, request) -> Decision:
        """Record human-in-the-loop answers and re-run the workflow with them
        as supplementary context, producing a new report version."""
        decision = self.get_decision(decision_id)
        if decision is None:
            raise KeyError(decision_id)
        report = decision.latest_report
        by_id = {item.id: item for item in report.clarifications}
        now = datetime.now(UTC)
        for answer in request.answers:
            clarification = by_id.get(answer.id)
            if clarification is None:
                continue
            clarification.selected_key = answer.selected_key
            clarification.user_text = answer.user_text if answer.selected_key == "D" else None
            clarification.answered = True
            clarification.answered_at = now
        context = self._summarize_clarifications(report.clarifications)
        new_report = build_report(
            goal=decision.goal,
            category=decision.category,
            risk_level=decision.risk_level,
            mode=decision.mode,
            created_at=now,
            version=report.version + 1,
            decision_id=decision.id,
            llm_config=getattr(request, "llm_config", None),
            clarifications=report.clarifications,
            clarification_context=context,
        )
        decision.latest_report = new_report
        decision.final_recommendation = new_report.default_action
        decision.confidence = new_report.confidence
        decision.updated_at = now
        self.save_decision(decision)
        return decision

    @staticmethod
    def _summarize_clarifications(clarifications) -> str:
        lines: list[str] = []
        for item in clarifications:
            if not item.answered:
                continue
            label = item.answer_label()
            if not label:
                continue
            lines.append(f"- {item.question} → {label}")
        return "\n".join(lines)

    def list_report_versions(self, decision_id: UUID) -> list[DecisionReport]:
        with self.session_factory() as session:
            records = session.scalars(
                select(ReportRecord).where(ReportRecord.decision_id == str(decision_id))
            ).all()
        reports = [DecisionReport.model_validate(record.payload) for record in records]
        return sorted(reports, key=lambda report: report.version)

    def diff_report_versions(self, decision_id: UUID, from_version: int, to_version: int) -> ReportVersionDiff:
        versions = {report.version: report for report in self.list_report_versions(decision_id)}
        from_report = versions[from_version]
        to_report = versions[to_version]
        changes: dict[str, dict[str, str | int | float | bool | list[str] | None]] = {}
        comparable_fields = {
            "final_conclusion": (from_report.final_conclusion, to_report.final_conclusion),
            "default_action": (from_report.default_action, to_report.default_action),
            "confidence": (from_report.confidence, to_report.confidence),
            "safety_allowed_action": (
                from_report.safety_gate.allowed_action,
                to_report.safety_gate.allowed_action,
            ),
            "blocked_actions": (
                from_report.safety_gate.blocked_actions,
                to_report.safety_gate.blocked_actions,
            ),
        }
        for field_name, (old_value, new_value) in comparable_fields.items():
            if old_value != new_value:
                changes[field_name] = {"from": old_value, "to": new_value}
        return ReportVersionDiff(
            decision_id=decision_id,
            from_version=from_version,
            to_version=to_version,
            changes=changes,
        )

    def list_memory_patches(self, status: str | None = None) -> list[MemoryPatch]:
        with self.session_factory() as session:
            statement = select(MemoryPatchRecord)
            if status is not None:
                statement = statement.where(MemoryPatchRecord.status == status)
            records = session.scalars(statement).all()
        patches = [MemoryPatch.model_validate(record.payload) for record in records]
        return sorted(patches, key=lambda patch: self._sort_datetime(patch.applied_at or datetime.min), reverse=True)

    def approve_memory_patch(self, patch_id: UUID) -> MemoryPatch:
        with self.session_factory() as session:
            record = session.get(MemoryPatchRecord, str(patch_id))
            if record is None:
                raise KeyError(patch_id)
            patch = MemoryPatch.model_validate(record.payload)
            if patch.status != "approved":
                now = datetime.now(UTC)
                patch.status = "approved"
                patch.applied_at = now
                memory_item = MemoryItem(
                    memory_type=patch.patch_type,
                    content=patch.proposed_update,
                    confidence=patch.confidence,
                    evidence_decision_ids=[patch.source_decision_id] if patch.source_decision_id else [],
                    created_at=now,
                    updated_at=now,
                )
                session.add(
                    MemoryItemRecord(
                        id=str(memory_item.id),
                        payload=memory_item.model_dump(mode="json"),
                        created_at=memory_item.created_at.isoformat(),
                        updated_at=memory_item.updated_at.isoformat(),
                    )
                )
                record.status = patch.status
                record.payload = patch.model_dump(mode="json")
                record.applied_at = now.isoformat()
                session.commit()
            return patch

    def reject_memory_patch(self, patch_id: UUID) -> MemoryPatch:
        with self.session_factory() as session:
            record = session.get(MemoryPatchRecord, str(patch_id))
            if record is None:
                raise KeyError(patch_id)
            patch = MemoryPatch.model_validate(record.payload)
            if patch.status != "rejected":
                patch.status = "rejected"
                record.status = patch.status
                record.payload = patch.model_dump(mode="json")
                session.commit()
            return patch

    def list_memory_items(self) -> list[MemoryItem]:
        with self.session_factory() as session:
            records = session.scalars(select(MemoryItemRecord)).all()
        items = [MemoryItem.model_validate(record.payload) for record in records]
        return sorted(items, key=lambda item: self._sort_datetime(item.created_at), reverse=True)

    @property
    def persona_preferences(self) -> PersonaPreferences:
        with self.session_factory() as session:
            record = session.get(PreferenceRecord, "default")
        if record is None:
            return PersonaPreferences()
        return PersonaPreferences.model_validate(record.payload)

    @persona_preferences.setter
    def persona_preferences(self, value: PersonaPreferences) -> None:
        with self.session_factory() as session:
            record = session.get(PreferenceRecord, "default")
            payload = value.model_dump(mode="json")
            if record is None:
                record = PreferenceRecord(id="default", payload=payload)
                session.add(record)
            else:
                record.payload = payload
            session.commit()

    def _ensure_sqlite_parent_dir(self) -> None:
        if not self.database_url.startswith("sqlite:///"):
            return
        path = self.database_url.removeprefix("sqlite:///")
        if path == ":memory:":
            return
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    def _to_payload(self, decision: Decision) -> dict[str, Any]:
        return decision.model_dump(mode="json")

    def _from_payload(self, payload: dict[str, Any]) -> Decision:
        return Decision.model_validate(payload)

    def _sort_datetime(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

    def _upsert_report_record(self, session: Session, report: DecisionReport) -> None:
        record = session.get(ReportRecord, str(report.id))
        payload = report.model_dump(mode="json")
        if record is None:
            record = ReportRecord(
                id=str(report.id),
                decision_id=str(report.decision_id),
                version=report.version,
                payload=payload,
                created_at=report.created_at.isoformat(),
            )
            session.add(record)
        else:
            record.payload = payload

    def _save_decision_record(self, session: Session, decision: Decision) -> None:
        payload = self._to_payload(decision)
        record = session.get(DecisionRecord, str(decision.id))
        if record is None:
            record = DecisionRecord(
                id=str(decision.id),
                payload=payload,
                created_at=decision.created_at.isoformat(),
                updated_at=decision.updated_at.isoformat(),
            )
            session.add(record)
        else:
            record.payload = payload
            record.updated_at = decision.updated_at.isoformat()

    def _attach_memory_patch_source(self, decision: Decision) -> None:
        patch = decision.latest_report.memory_patch
        decision.latest_report.memory_patch = patch.model_copy(
            update={
                "source_decision_id": decision.id,
                "source_report_id": decision.latest_report.id,
            }
        )

    def _upsert_memory_patch_record(self, session: Session, patch: MemoryPatch, created_at: datetime) -> None:
        if patch.source_decision_id is None or patch.source_report_id is None:
            return
        record = session.get(MemoryPatchRecord, str(patch.id))
        payload = patch.model_dump(mode="json")
        if record is None:
            record = MemoryPatchRecord(
                id=str(patch.id),
                decision_id=str(patch.source_decision_id),
                report_id=str(patch.source_report_id),
                status=patch.status,
                payload=payload,
                created_at=created_at.isoformat(),
                applied_at=patch.applied_at.isoformat() if patch.applied_at else None,
            )
            session.add(record)
        else:
            record.status = patch.status
            record.payload = payload
            record.applied_at = patch.applied_at.isoformat() if patch.applied_at else None

    def _build_outcome_memory_patch(self, decision: Decision, review: OutcomeReview) -> MemoryPatch:
        lesson_text = "；".join(review.lessons) if review.lessons else "未来类似决策需要复查真实结果。"
        proposed_update = (
            f"用户复盘“{decision.goal}”时反馈：{review.outcome_summary} "
            f"满意度 {review.satisfaction_score}/5，后悔度 {review.regret_score}/5。"
            f"未来类似决策应记住：{lesson_text}"
        )
        return MemoryPatch(
            patch_type="outcome_lesson",
            proposed_update=proposed_update,
            confidence=0.86 if review.regret_score >= 4 or review.satisfaction_score <= 2 else 0.72,
            source_decision_id=decision.id,
            source_report_id=decision.latest_report.id,
        )


store = DatabaseDecisionStore()
