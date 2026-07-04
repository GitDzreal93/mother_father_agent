from backend.app.decision_engine import build_decision, grade_evidence, build_evidence
from backend.app.schemas import CreateDecisionRequest
from backend.app.skills import registry as skill_registry


def test_skill_registry_selects_domain_and_cross_cutting_skills():
    skills = skill_registry.select("shopping", "medium")
    ids = [skill.id for skill in skills]

    # Domain skill loads first, then cross-cutting analysis skills.
    assert ids[0] == "shopping_decision_skill"
    for required in (
        "first_principles_skill",
        "rational_father_skill",
        "emotional_mother_skill",
        "evidence_grading_skill",
        "adversarial_review_skill",
        "report_writing_skill",
    ):
        assert required in ids


def test_high_risk_decisions_load_safety_gate_skill():
    skills = skill_registry.select("investment", "high")
    ids = [skill.id for skill in skills]

    assert ids[0] == "investment_review_skill"
    assert "safety_gate_skill" in ids


def test_decision_report_surfaces_skills_and_adversarial_review():
    decision = build_decision(
        CreateDecisionRequest(goal="目标：帮我判断是否应该买 Mac mini M4，预算有限", mode="report")
    )
    report = decision.latest_report

    assert [skill.id for skill in report.skills] == [skill.id for skill in skill_registry.select("shopping", "medium")]
    assert report.adversarial_review.worst_case
    assert report.adversarial_review.mitigations


def test_grade_evidence_downgrades_social_opinion_for_high_risk():
    decision = build_decision(
        CreateDecisionRequest(goal="目标：帮我判断这只股票是否值得买入", mode="report")
    )
    grades = [item.grade for item in decision.latest_report.evidence]

    # High-stakes investment decisions must not let social opinion drive the conclusion.
    assert "D" in grades
    assert "A" in grades


def test_grade_evidence_keeps_social_opinion_for_low_risk():
    items = grade_evidence("shopping", build_evidence("shopping"))
    grades = [item.grade for item in items]

    assert grades == ["A", "B", "C"]
