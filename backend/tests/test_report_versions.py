from backend.app.decision_engine import recalculate_report
from backend.app.db_store import DatabaseDecisionStore
from backend.app.schemas import CreateDecisionRequest, RecalculateReportRequest


def test_store_keeps_report_versions_after_recalculation(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'versions.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：买一台显示器", mode="report"))

    next_report = recalculate_report(
        decision,
        RecalculateReportRequest(father_strictness=100, mother_warmth=20),
    )
    decision.latest_report = next_report
    decision.final_recommendation = next_report.default_action
    decision.confidence = next_report.confidence
    store.save_decision(decision)

    versions = store.list_report_versions(decision.id)

    assert [report.version for report in versions] == [1, 2]
    assert versions[-1].id == next_report.id


def test_store_builds_report_version_diff(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'diff.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：买一台显示器", mode="report"))
    original_confidence = decision.latest_report.confidence

    next_report = recalculate_report(
        decision,
        RecalculateReportRequest(father_strictness=100, mother_warmth=100),
    )
    decision.latest_report = next_report
    decision.final_recommendation = next_report.default_action
    decision.confidence = next_report.confidence
    store.save_decision(decision)

    diff = store.diff_report_versions(decision.id, 1, 2)

    assert diff.decision_id == decision.id
    assert diff.from_version == 1
    assert diff.to_version == 2
    assert diff.changes["confidence"]["from"] == original_confidence
    assert diff.changes["confidence"]["to"] == next_report.confidence
