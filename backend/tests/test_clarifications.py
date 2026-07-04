from backend.app.db_store import DatabaseDecisionStore
from backend.app.schemas import (
    ClarificationAnswer,
    ClarificationAnswerRequest,
    CreateDecisionRequest,
    LLMConfig,
)


def _store(tmp_path):
    return DatabaseDecisionStore(database_url=f"sqlite:///{tmp_path / 'clar.db'}", seed_defaults=False)


def test_decision_generates_pending_clarifications(tmp_path):
    store = _store(tmp_path)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买 Mac mini M4", mode="report"))

    clarifications = decision.latest_report.clarifications
    assert len(clarifications) >= 3
    assert all(not c.answered for c in clarifications)
    # every question has A/B/C plus a D self-input option
    for c in clarifications:
        keys = {opt.key for opt in c.options}
        assert {"A", "B", "C", "D"} <= keys
        assert any(opt.is_user_input for opt in c.options if opt.key == "D")


def test_applying_clarifications_records_answers_and_new_version(tmp_path):
    store = _store(tmp_path)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买 Mac mini M4", mode="report"))
    original_version = decision.latest_report.version
    clarifications = decision.latest_report.clarifications

    answers = [
        ClarificationAnswer(id=clarifications[0].id, selected_key="A"),
        ClarificationAnswer(id=clarifications[1].id, selected_key="D", user_text="预算 8000 元以内"),
    ]
    updated = store.apply_clarifications(
        decision.id, ClarificationAnswerRequest(answers=answers)
    )

    new_report = updated.latest_report
    by_id = {c.id: c for c in new_report.clarifications}
    assert by_id[clarifications[0].id].answered is True
    assert by_id[clarifications[0].id].selected_key == "A"
    assert by_id[clarifications[1].id].user_text == "预算 8000 元以内"
    # re-run produced a new version, clarifications carried over
    assert new_report.version == original_version + 1
    assert len(new_report.clarifications) == len(clarifications)


def test_apply_clarifications_carries_context_into_llm_nodes(monkeypatch, tmp_path):
    from backend.app import graph

    captured = {}

    def fake_chat(config, system, user):
        captured["user"] = user
        if "第一性原理" in system:
            return {"root_need": "MOCK_NEED"}, None
        if "「爸爸人格」" in system:
            return {"stance": "MOCK_DAD"}, None
        if "「妈妈人格」" in system:
            return {"stance": "MOCK_MOM"}, None
        if "反方审查者" in system:
            return {"worst_case": "MOCK_WORST"}, None
        if "决策综合层" in system:
            return {"final_conclusion": "MOCK_CONCLUSION"}, None
        return {}, None

    monkeypatch.setattr(graph.llm, "chat_json_with_error", fake_chat)

    store = _store(tmp_path)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：换工作", mode="report"))
    c = decision.latest_report.clarifications[0]
    config = LLMConfig(enabled=True, api_key="sk-test", base_url="https://api.deepseek.com", model="deepseek-chat")

    store.apply_clarifications(
        decision.id,
        ClarificationAnswerRequest(
            answers=[ClarificationAnswer(id=c.id, selected_key="D", user_text="我希望薪资涨 30%")],
            llm_config=config,
        ),
    )

    # The user's free-text answer is injected into the LLM node prompts.
    assert "我希望薪资涨 30%" in captured["user"]
