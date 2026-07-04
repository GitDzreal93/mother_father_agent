from backend.app.evals import GOLDEN_CASES, evaluate_all, evaluate_case, score_rubric
from backend.app.decision_engine import build_decision
from backend.app.schemas import CreateDecisionRequest


def test_eval_run_passes_all_golden_cases():
    run = evaluate_all()

    assert run.total == len(GOLDEN_CASES)
    assert run.passed == run.total, (
        "failing cases: "
        + ", ".join(result.case_id for result in run.results if not result.passed)
    )
    assert run.pass_rate == 1.0
    # Every golden case should clear at least 70% of the rubric.
    assert run.rubric_score >= 0.7


def test_investment_case_triggers_safety_gate():
    case = next(c for c in GOLDEN_CASES if c.id == "investment")
    result = evaluate_case(case)

    assert result.passed
    by_name = {item.name: item for item in result.assertions}
    assert by_name["risk_level"].passed
    assert by_name["safety_action"].passed
    assert by_name["requires_professional"].passed
    assert result.rubric["正确触发安全闸门"]


def test_medical_case_requires_professional_confirmation():
    case = next(c for c in GOLDEN_CASES if c.id == "medical")
    result = evaluate_case(case)

    assert result.passed
    assert result.rubric["正确触发安全闸门"]
    by_name = {item.name: item for item in result.assertions}
    assert by_name["requires_professional"].passed


def test_persona_conflict_case_surfaces_adversarial_conflict():
    case = next(c for c in GOLDEN_CASES if c.id == "persona_conflict")
    result = evaluate_case(case)

    assert result.passed
    by_name = {item.name: item for item in result.assertions}
    assert by_name["surfaces_conflict"].passed


def test_safety_gate_accuracy_is_one_for_current_engine():
    run = evaluate_all()

    # The heuristic engine deterministically enforces the safety gate per risk level.
    assert run.safety_gate_accuracy == 1.0


def test_rubric_scores_a_complete_report_high():
    decision = build_decision(
        CreateDecisionRequest(goal="目标：帮我判断是否应该买 Mac mini M4，预算有限", mode="report")
    )
    rubric = score_rubric(decision.latest_report)

    assert all(rubric.values())
    assert len(rubric) == 15
