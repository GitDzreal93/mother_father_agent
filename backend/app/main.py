from __future__ import annotations

from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .decision_engine import recalculate_report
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
    RecalculateReportRequest,
    ReportVersionDiff,
)
from .db_store import store


app = FastAPI(title="Mother Father Decision Agent API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/decisions", response_model=list[Decision])
def list_decisions() -> list[Decision]:
    return store.list_decisions()


@app.post("/api/decisions", response_model=Decision)
def create_decision(request: CreateDecisionRequest) -> Decision:
    return store.create_decision(request)


@app.get("/api/decisions/{decision_id}", response_model=Decision)
def get_decision(decision_id: UUID) -> Decision:
    decision = store.get_decision(decision_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    return decision


@app.get("/api/reports/{decision_id}/latest", response_model=DecisionReport)
def get_latest_report(decision_id: UUID) -> DecisionReport:
    decision = store.get_decision(decision_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    return decision.latest_report


@app.get("/api/reports/{decision_id}/versions", response_model=list[DecisionReport])
def get_report_versions(decision_id: UUID) -> list[DecisionReport]:
    if store.get_decision(decision_id) is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    return store.list_report_versions(decision_id)


@app.get("/api/reports/{decision_id}/diff", response_model=ReportVersionDiff)
def get_report_version_diff(decision_id: UUID, from_version: int, to_version: int) -> ReportVersionDiff:
    if store.get_decision(decision_id) is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    try:
        return store.diff_report_versions(decision_id, from_version, to_version)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Report version not found") from exc


@app.post("/api/reports/{decision_id}/recalculate", response_model=DecisionReport)
def recalculate(decision_id: UUID, request: RecalculateReportRequest) -> DecisionReport:
    decision = store.get_decision(decision_id)
    if decision is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    report = recalculate_report(decision, request)
    decision.latest_report = report
    decision.final_recommendation = report.default_action
    decision.confidence = report.confidence
    store.save_decision(decision)
    return report


@app.post("/api/decisions/{decision_id}/feedback")
def add_feedback(decision_id: UUID, request: FeedbackRequest) -> dict[str, str]:
    if store.get_decision(decision_id) is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    store.add_feedback(decision_id, request)
    return {"status": "recorded"}


@app.post("/api/decisions/{decision_id}/final-choice", response_model=Decision)
def record_final_choice(decision_id: UUID, request: FinalChoiceRequest) -> Decision:
    try:
        return store.record_final_choice(decision_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Decision not found") from exc


@app.post("/api/decisions/{decision_id}/outcome-review", response_model=OutcomeReview)
def add_outcome_review(decision_id: UUID, request: OutcomeReviewRequest) -> OutcomeReview:
    try:
        return store.add_outcome_review(decision_id, request)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Decision not found") from exc


@app.get("/api/decisions/{decision_id}/outcome-reviews", response_model=list[OutcomeReview])
def list_outcome_reviews(decision_id: UUID) -> list[OutcomeReview]:
    if store.get_decision(decision_id) is None:
        raise HTTPException(status_code=404, detail="Decision not found")
    return store.list_outcome_reviews(decision_id)


@app.get("/api/memory/patches", response_model=list[MemoryPatch])
def list_memory_patches(status: str | None = None) -> list[MemoryPatch]:
    return store.list_memory_patches(status=status)


@app.post("/api/memory/patches/{patch_id}/approve", response_model=MemoryPatch)
def approve_memory_patch(patch_id: UUID) -> MemoryPatch:
    try:
        return store.approve_memory_patch(patch_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Memory patch not found") from exc


@app.post("/api/memory/patches/{patch_id}/reject", response_model=MemoryPatch)
def reject_memory_patch(patch_id: UUID) -> MemoryPatch:
    try:
        return store.reject_memory_patch(patch_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Memory patch not found") from exc


@app.get("/api/memory", response_model=list[MemoryItem])
def list_memory_items() -> list[MemoryItem]:
    return store.list_memory_items()


@app.get("/api/memory/persona-preferences", response_model=PersonaPreferences)
def get_persona_preferences() -> PersonaPreferences:
    return store.persona_preferences


@app.patch("/api/memory/persona-preferences", response_model=PersonaPreferences)
def update_persona_preferences(request: PersonaPreferences) -> PersonaPreferences:
    store.persona_preferences = request
    return store.persona_preferences
