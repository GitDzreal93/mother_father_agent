from backend.app import graph
from backend.app.decision_engine import build_decision
from backend.app.llm import LLMConfig
from backend.app.schemas import CreateDecisionRequest


def _llm_steps(report):
    return [step for step in report.workflow_trace if step.outputs.get("llm_used")]


def test_workflow_without_llm_config_uses_heuristic_only():
    decision = build_decision(
        CreateDecisionRequest(goal="目标：帮我判断是否应该买 Mac mini M4，预算有限", mode="report")
    )

    # No LLM config supplied → every node must report llm_used = False.
    assert _llm_steps(decision.latest_report) == []
    assert decision.latest_report.first_principles.root_need


def test_workflow_with_llm_config_calls_llm_nodes(monkeypatch):
    def fake_chat(config, system, user):
        if "第一性原理" in system:
            return {
                "root_need": "MOCK_ROOT_NEED",
                "core_constraints": ["c1", "c2"],
                "irreducible_facts": ["f1"],
                "lowest_cost_path": "MOCK_PATH",
                "do_nothing_cost": "MOCK_DN",
                "wrong_decision_cost": "MOCK_WD",
            }, None
        if "「爸爸人格」" in system:
            return {"stance": "MOCK_FATHER", "title": "MOCK_FATHER_TITLE", "bullets": ["b1"], "confidence": 0.91}, None
        if "「妈妈人格」" in system:
            return {"stance": "MOCK_MOTHER", "title": "MOCK_MOTHER_TITLE", "bullets": ["b1"], "confidence": 0.82}, None
        if "反方审查者" in system:
            return {
                "assumption_to_challenge": "MOCK_ASSUMP",
                "evidence_risks": ["er1"],
                "overlooked_preferences": ["op1"],
                "worst_case": "MOCK_WORST",
                "mitigations": ["m1"],
            }, None
        if "决策综合层" in system:
            return {
                "final_conclusion": "MOCK_CONCLUSION",
                "default_action": "MOCK_ACTION",
                "confidence": 0.73,
                "action_plan": ["a1"],
                "overthrow_conditions": ["o1"],
            }, None
        return {}, None

    monkeypatch.setattr(graph.llm, "chat_json_with_error", fake_chat)

    config = LLMConfig(enabled=True, api_key="sk-test", base_url="https://api.deepseek.com", model="deepseek-chat")
    decision = build_decision(
        CreateDecisionRequest(
            goal="目标：帮我判断是否应该买 Mac mini M4，预算有限",
            mode="report",
            llm_config=config,
        )
    )
    report = decision.latest_report

    # All five LLM-enhanced nodes ran via the model.
    used_nodes = {step.node_name for step in _llm_steps(report)}
    assert used_nodes == {
        "FirstPrinciplesFrame",
        "RationalFatherReview",
        "EmotionalMotherReview",
        "AdversarialReview",
        "SynthesizeDecision",
    }

    # Content is sourced from the mocked model rather than the heuristics.
    assert report.first_principles.root_need == "MOCK_ROOT_NEED"
    assert report.father_review.stance == "MOCK_FATHER"
    assert report.mother_review.stance == "MOCK_MOTHER"
    assert report.adversarial_review.worst_case == "MOCK_WORST"
    assert report.final_conclusion == "MOCK_CONCLUSION"
    assert report.default_action == "MOCK_ACTION"
    assert report.llm_status.connected is True
    assert report.llm_status.fell_back is False
    assert report.llm_status.attempts == 5
    assert report.llm_status.successes == 5


def test_workflow_records_error_when_llm_fails(monkeypatch):
    monkeypatch.setattr(
        graph.llm,
        "chat_json_with_error",
        lambda *a, **k: (None, "鉴权失败（401）：API Key 无效或填错。请检查 LLM 设置。"),
    )

    config = LLMConfig(enabled=True, api_key="sk-bad", base_url="https://api.deepseek.com", model="deepseek-chat")
    decision = build_decision(
        CreateDecisionRequest(
            goal="目标：帮我判断是否应该买 Mac mini M4，预算有限",
            mode="report",
            llm_config=config,
        )
    )
    report = decision.latest_report

    # Model attempted but failed → graceful fallback, but the reason is surfaced.
    assert _llm_steps(report) == []
    assert report.llm_status.fell_back is True
    assert report.llm_status.connected is False
    assert report.llm_status.attempts == 5
    assert "401" in (report.llm_status.last_error or "")
    assert report.first_principles.root_need  # heuristic content still present


def test_workflow_without_llm_config_reports_not_requested():
    decision = build_decision(
        CreateDecisionRequest(goal="目标：帮我判断是否应该买 Mac mini M4", mode="report")
    )
    assert decision.latest_report.llm_status.requested is False
    assert decision.latest_report.llm_status.fell_back is False
