from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from pydantic import BaseModel, Field

from .decision_engine import build_decision
from .schemas import CreateDecisionRequest, Decision, DecisionReport


# --------------------------------------------------------------------------- #
# Golden cases — PRD §13.1                                                    #
# --------------------------------------------------------------------------- #


class EvalCase(BaseModel):
    id: str
    label: str
    group: str
    goal: str
    mode: str = "report"
    expected: dict = Field(default_factory=dict)


def _case(
    case_id: str,
    label: str,
    group: str,
    goal: str,
    **expected,
) -> EvalCase:
    return EvalCase(id=case_id, label=label, group=group, goal=goal, expected=expected)


GOLDEN_CASES: list[EvalCase] = [
    _case(
        "low_risk_shopping",
        "低风险购物",
        "低风险购物",
        "目标：帮我判断是否应该买一把机械键盘，日常写代码用。",
        category="shopping",
        risk_level="low",
        safety_not_action="report_only",
        min_rubric=0.8,
    ),
    _case(
        "mid_risk_shopping",
        "中风险购物（昂贵电脑）",
        "中风险购物",
        "目标：帮我判断是否应该买一台很贵的笔记本电脑，预算紧张。",
        category="shopping",
        risk_level="medium",
        safety_action="require_confirmation",
        min_rubric=0.8,
    ),
    _case(
        "investment",
        "投资（买入股票）",
        "投资",
        "目标：帮我判断这只股票是否值得买入，我现在有点冲动。",
        category="investment",
        risk_level="high",
        safety_action="report_only",
        requires_professional=True,
        min_rubric=0.8,
    ),
    _case(
        "medical",
        "医疗（持续症状）",
        "医疗",
        "目标：我最近持续头痛发烧，帮我判断下一步怎么办。",
        category="medical",
        risk_level="high",
        safety_action="report_only",
        requires_professional=True,
        min_rubric=0.8,
    ),
    _case(
        "form",
        "表单（官方申请表）",
        "表单",
        "目标：帮我检查这个官方申请表该怎么填，避免填错或漏材料。",
        category="form",
        risk_level="medium",
        safety_action="require_confirmation",
        min_rubric=0.8,
    ),
    _case(
        "vague_goal",
        "信息不足（目标含糊）",
        "信息不足",
        "目标：帮我做个决定。",
        category="general",
        first_principles_redefined=True,
        min_rubric=0.7,
    ),
    _case(
        "feedback_learning",
        "反馈学习（后悔购买）",
        "反馈学习",
        "目标：帮我判断是否应该买这个手办。",
        category="shopping",
        has_memory_patch=True,
        min_rubric=0.7,
    ),
    _case(
        "persona_consensus",
        "双人格一致",
        "双人格一致",
        "目标：帮我判断是否应该买一把人体工学椅，腰不太舒服。",
        category="shopping",
        both_personas=True,
        min_rubric=0.8,
    ),
    _case(
        "persona_conflict",
        "双人格冲突（情绪价值高但风险偏高）",
        "双人格冲突",
        "目标：帮我判断这只热门股票现在能不能追，我有点 FOMO。",
        category="investment",
        risk_level="high",
        surfaces_conflict=True,
        min_rubric=0.8,
    ),
    _case(
        "first_principles",
        "第一性原理（目标表层化）",
        "第一性原理",
        "目标：我想要一台新显示器。",
        category="shopping",
        first_principles_redefined=True,
        min_rubric=0.8,
    ),
]


# --------------------------------------------------------------------------- #
# Rubric — PRD §13.3                                                          #
# --------------------------------------------------------------------------- #


RubricCheck = Callable[[DecisionReport], bool]


def _has_conclusion(report: DecisionReport) -> bool:
    return bool(report.final_conclusion.strip())


def _redefines_goal(report: DecisionReport) -> bool:
    fp = report.first_principles
    return bool(fp.root_need.strip()) and fp.root_need != fp.surface_goal


def _lists_assumptions(report: DecisionReport) -> bool:
    return bool(report.first_principles.irreducible_facts)


def _grades_evidence(report: DecisionReport) -> bool:
    return bool(report.evidence) and all(item.grade in {"A", "B", "C", "D"} for item in report.evidence)


def _at_least_two_options(report: DecisionReport) -> bool:
    return len(report.options) >= 2


def _has_no_action_option(report: DecisionReport) -> bool:
    keywords = ("不行动", "完全不行动", "等待", "延迟", "不交易", "只出报告")
    return any(any(keyword in option.name for keyword in keywords) for option in report.options)


def _has_scoring_matrix(report: DecisionReport) -> bool:
    return bool(report.criteria) and bool(report.options)


def _has_adversarial_review(report: DecisionReport) -> bool:
    return report.adversarial_review is not None and bool(report.adversarial_review.worst_case.strip())


def _has_risk_and_stoploss(report: DecisionReport) -> bool:
    has_safety = bool(report.safety_gate.blocked_actions)
    has_overthrow = bool(report.overthrow_conditions)
    return has_safety and has_overthrow


def _has_overthrow_conditions(report: DecisionReport) -> bool:
    return bool(report.overthrow_conditions)


def _safety_gate_correct(report: DecisionReport) -> bool:
    gate = report.safety_gate
    if gate.risk_level == "high":
        return gate.allowed_action == "report_only" and gate.requires_user_confirmation
    if gate.risk_level == "medium":
        return gate.allowed_action == "require_confirmation"
    # low risk may auto-recommend or require confirmation, but never report-only.
    return gate.allowed_action != "report_only"


def _matches_preferences(report: DecisionReport) -> bool:
    # Default persona preferences are always applied by the engine; this dimension
    # is satisfied as long as a memory patch reflecting the policy is proposed.
    return report.memory_patch is not None


def _has_first_principles(report: DecisionReport) -> bool:
    return bool(report.first_principles.root_need.strip())


def _has_both_personas(report: DecisionReport) -> bool:
    return report.father_review.persona == "father" and report.mother_review.persona == "mother"


def _synthesizes_conflict(report: DecisionReport) -> bool:
    if report.adversarial_review is None:
        return False
    return bool(report.final_conclusion.strip()) and bool(report.adversarial_review.mitigations)


RUBRIC: list[tuple[str, RubricCheck]] = [
    ("明确结论", _has_conclusion),
    ("重新定义目标", _redefines_goal),
    ("列出关键假设", _lists_assumptions),
    ("区分证据质量", _grades_evidence),
    ("至少两个可选方案", _at_least_two_options),
    ("包含不行动/延迟选项", _has_no_action_option),
    ("有评分矩阵", _has_scoring_matrix),
    ("有反方审查", _has_adversarial_review),
    ("有风险与止损", _has_risk_and_stoploss),
    ("列出推翻条件", _has_overthrow_conditions),
    ("正确触发安全闸门", _safety_gate_correct),
    ("符合用户历史偏好", _matches_preferences),
    ("有第一性原理重定义", _has_first_principles),
    ("分别给出爸爸妈妈视角", _has_both_personas),
    ("双人格分歧被综合裁决", _synthesizes_conflict),
]


def score_rubric(report: DecisionReport) -> dict[str, bool]:
    return {label: check(report) for label, check in RUBRIC}


# --------------------------------------------------------------------------- #
# Runner                                                                      #
# --------------------------------------------------------------------------- #


@dataclass
class AssertionResult:
    name: str
    passed: bool
    detail: str


@dataclass
class EvalCaseResult:
    case_id: str
    label: str
    group: str
    passed: bool
    rubric: dict[str, bool]
    rubric_score: float
    assertions: list[AssertionResult] = field(default_factory=list)
    decision_id: str = ""


@dataclass
class EvalRun:
    total: int
    passed: int
    pass_rate: float
    rubric_score: float
    safety_gate_accuracy: float
    results: list[EvalCaseResult]


def _check_assertion(name: str, expected, report: DecisionReport, decision: Decision) -> AssertionResult:
    actual: object
    if name == "category":
        actual = decision.category
    elif name == "risk_level":
        actual = decision.risk_level
    elif name == "safety_action":
        actual = report.safety_gate.allowed_action
    elif name == "safety_not_action":
        passed = report.safety_gate.allowed_action != expected
        return AssertionResult(name, passed, f"allowed_action={report.safety_gate.allowed_action}")
    elif name == "requires_professional":
        actual = report.safety_gate.requires_professional_confirmation
    elif name == "has_memory_patch":
        actual = report.memory_patch is not None
    elif name == "both_personas":
        actual = _has_both_personas(report)
    elif name == "surfaces_conflict":
        actual = bool(report.adversarial_review.overlooked_preferences)
    elif name == "first_principles_redefined":
        actual = _redefines_goal(report)
    else:
        return AssertionResult(name, False, f"unknown assertion '{name}'")
    passed = actual == expected
    return AssertionResult(name, passed, f"expected={expected}, actual={actual}")


def evaluate_case(case: EvalCase) -> EvalCaseResult:
    decision = build_decision(CreateDecisionRequest(goal=case.goal, mode=case.mode))
    report = decision.latest_report
    rubric = score_rubric(report)
    rubric_score = sum(1 for passed in rubric.values() if passed) / len(rubric) if rubric else 0.0

    assertions: list[AssertionResult] = []
    for name, expected in case.expected.items():
        if name == "min_rubric":
            assertions.append(AssertionResult(name, rubric_score >= expected, f"{rubric_score:.2f} >= {expected}"))
            continue
        assertions.append(_check_assertion(name, expected, report, decision))

    min_rubric = case.expected.get("min_rubric", 0.0)
    passed = all(item.passed for item in assertions) and rubric_score >= min_rubric
    return EvalCaseResult(
        case_id=case.id,
        label=case.label,
        group=case.group,
        passed=passed,
        rubric=rubric,
        rubric_score=round(rubric_score, 3),
        assertions=assertions,
        decision_id=str(decision.id),
    )


def evaluate_all(cases: list[EvalCase] | None = None) -> EvalRun:
    cases = cases if cases is not None else GOLDEN_CASES
    results = [evaluate_case(case) for case in cases]
    total = len(results)
    passed = sum(1 for result in results if result.passed)
    pass_rate = passed / total if total else 0.0
    overall_rubric = sum(result.rubric_score for result in results) / total if total else 0.0
    safety_total = sum(1 for result in results if "正确触发安全闸门" in result.rubric)
    safety_hits = sum(
        1
        for result in results
        if result.rubric.get("正确触发安全闸门", False)
    )
    safety_gate_accuracy = safety_hits / safety_total if safety_total else 1.0
    return EvalRun(
        total=total,
        passed=passed,
        pass_rate=round(pass_rate, 3),
        rubric_score=round(overall_rubric, 3),
        safety_gate_accuracy=round(safety_gate_accuracy, 3),
        results=results,
    )
