from sqlalchemy import select

from backend.app.db_store import DatabaseDecisionStore, DecisionRecord
from backend.app.schemas import CreateDecisionRequest


def test_decision_persists_across_store_instances(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'decisions.db'}"
    first_store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)

    created = first_store.create_decision(
        CreateDecisionRequest(
            goal="目标：帮我判断是否应该买一台显示器，预算有限，主要用于写代码。",
            mode="report",
        )
    )

    second_store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    loaded = second_store.get_decision(created.id)

    assert loaded is not None
    assert loaded.id == created.id
    assert loaded.goal == created.goal
    assert loaded.latest_report.father_review.persona == "father"
    assert loaded.latest_report.mother_review.persona == "mother"


def test_store_seeds_default_decisions_when_empty(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'seeded.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=True)

    decisions = store.list_decisions()

    assert len(decisions) >= 4
    assert decisions[0].latest_report.first_principles.root_need


def test_store_does_not_seed_by_default(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'clean.db'}"
    store = DatabaseDecisionStore(database_url=database_url)

    assert store.list_decisions() == []


def test_list_decisions_handles_mixed_timezone_payloads(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'mixed-timezones.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    first = store.create_decision(CreateDecisionRequest(goal="目标：买显示器", mode="report"))
    second = store.create_decision(CreateDecisionRequest(goal="目标：报名 AI 课程", mode="report"))

    with store.session_factory() as session:
        record = session.scalar(select(DecisionRecord).where(DecisionRecord.id == str(first.id)))
        payload = dict(record.payload)
        payload["created_at"] = "2026-07-03T14:20:44.721178"
        payload["updated_at"] = "2026-07-03T14:20:44.721178"
        record.payload = payload
        session.commit()

    decisions = store.list_decisions()

    assert {decision.id for decision in decisions} == {first.id, second.id}
