from backend.app.decision_engine import build_decision
from backend.app.schemas import CreateDecisionRequest


def test_decision_report_contains_ordered_workflow_trace():
    decision = build_decision(
        CreateDecisionRequest(
            goal="目标：帮我判断是否应该买一台显示器，预算有限，主要用于写代码。",
            mode="report",
        )
    )

    node_names = [step.node_name for step in decision.latest_report.workflow_trace]

    assert node_names == [
        "LoadUserMemory",
        "ClassifyDecision",
        "FirstPrinciplesFrame",
        "RationalFatherReview",
        "EmotionalMotherReview",
        "CollectEvidence",
        "BuildScoringMatrix",
        "SafetyGate",
        "SynthesizeDecision",
        "ProposeMemoryPatch",
    ]
    assert all(step.status == "completed" for step in decision.latest_report.workflow_trace)
    assert decision.latest_report.workflow_trace[1].outputs["category"] == "shopping"
    assert decision.latest_report.workflow_trace[3].outputs["persona"] == "father"
    assert decision.latest_report.workflow_trace[4].outputs["persona"] == "mother"


def test_high_risk_workflow_trace_records_safety_gate():
    decision = build_decision(
        CreateDecisionRequest(
            goal="目标：帮我判断这只股票是否值得买入，我现在有点冲动。",
            mode="report",
        )
    )

    safety_step = next(step for step in decision.latest_report.workflow_trace if step.node_name == "SafetyGate")

    assert safety_step.outputs["risk_level"] == "high"
    assert safety_step.outputs["allowed_action"] == "report_only"
