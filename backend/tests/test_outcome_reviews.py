from backend.app.db_store import DatabaseDecisionStore
from backend.app.schemas import CreateDecisionRequest, FinalChoiceRequest, OutcomeReviewRequest


def test_record_final_choice_updates_decision(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'final-choice.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买显示器", mode="report"))

    updated = store.record_final_choice(
        decision.id,
        FinalChoiceRequest(choice="等待 14 天再买", notes="先验证实际使用频率"),
    )

    loaded = store.get_decision(decision.id)
    assert updated.user_final_choice == "等待 14 天再买"
    assert loaded.user_final_choice == "等待 14 天再买"


def test_outcome_review_is_saved_and_creates_pending_memory_patch(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'outcome-review.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买显示器", mode="report"))

    review = store.add_outcome_review(
        decision.id,
        OutcomeReviewRequest(
            outcome_summary="我最后买了，但使用频率很低。",
            satisfaction_score=2,
            regret_score=5,
            lessons=["以后买硬件前必须先记录两周真实需求"],
        ),
    )
    reviews = store.list_outcome_reviews(decision.id)
    patches = [
        patch
        for patch in store.list_memory_patches(status="pending")
        if patch.patch_type == "outcome_lesson"
    ]

    assert review.decision_id == decision.id
    assert reviews[0].lessons == ["以后买硬件前必须先记录两周真实需求"]
    assert len(patches) == 1
    assert patches[0].source_decision_id == decision.id
    assert "使用频率很低" in patches[0].proposed_update
