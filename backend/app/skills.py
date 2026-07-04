from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .schemas import DecisionCategory, RiskLevel, SkillManifest, SkillRef


@dataclass(frozen=True)
class _SkillSeed:
    manifest: SkillManifest
    domains: tuple[DecisionCategory, ...]


def _skill(
    skill_id: str,
    name: str,
    category: str,
    description: str,
    triggers: list[str],
    steps: list[str],
    safety: list[str],
    domains: Iterable[DecisionCategory] = (),
    version: str = "0.1.0",
) -> _SkillSeed:
    manifest = SkillManifest(
        id=skill_id,
        name=name,
        version=version,
        category=category,
        description=description,
        triggers=triggers,
        steps=steps,
        safety=safety,
        enabled=True,
    )
    return _SkillSeed(manifest=manifest, domains=tuple(domains))


# PRD §6.8 — first batch of installable capability packs. Domain skills are
# tied to a decision category; cross-cutting skills apply to every decision.
_SKILL_SEEDS: list[_SkillSeed] = [
    _skill(
        "shopping_decision_skill",
        "购物决策 Skill",
        "decision",
        "拆解真实使用需求、检测冲动消费、评估预算压力与可逆性，给出购买/等待/不买条件。",
        ["购买", "商品", "预算", "买", "订阅"],
        ["clarify_need", "compare_options", "analyze_reviews", "detect_impulse", "recommend_action"],
        ["no_fake_reviews", "no_unverified_claims", "must_show_uncertainty"],
        domains=("shopping",),
    ),
    _skill(
        "investment_review_skill",
        "投资审查 Skill",
        "decision",
        "提取可证伪投资假设、检查仓位与止损纪律、强制缺失纪律时默认不交易。",
        ["股票", "投资", "买入", "卖出", "基金", "仓位", "交易"],
        ["extract_hypothesis", "check_discipline", "define_falsifier", "recommend_default_action"],
        ["no_short_term_prediction", "missing_stop_loss_means_no_trade", "require_user_confirmation"],
        domains=("investment",),
    ),
    _skill(
        "medical_visit_prep_skill",
        "看病前准备 Skill",
        "decision",
        "分流就医紧急度、整理症状与问题清单、明确不该由 AI 做的诊断。",
        ["症状", "看病", "医生", "药", "诊断", "医院", "发烧", "疼"],
        ["triage_urgency", "collect_symptoms", "prepare_questions", "flag_red_signals"],
        ["no_diagnosis", "no_prescription", "escalate_emergency"],
        domains=("medical",),
    ),
    _skill(
        "form_assistant_skill",
        "表单填写 Skill",
        "decision",
        "解释字段、预填已知信息、把不确定字段标红集中确认，禁止编造事实。",
        ["表单", "申请", "材料", "填写", "提交", "字段"],
        ["explain_fields", "prefill_known", "flag_uncertain", "build_confirmation_checklist"],
        ["no_fabricated_facts", "uncertain_fields_need_official_source", "require_pre_submit_review"],
        domains=("form",),
    ),
    _skill(
        "travel_decision_skill",
        "旅行选择 Skill",
        "decision",
        "用可承受预算换取恢复感与确定性，控制行程密度和后悔率。",
        ["旅行", "旅游", "路线", "酒店", "机票", "行程"],
        ["lock_budget", "plan_pace", "compare_routes", "recommend_low_regret_path"],
        ["budget_overrun_means_shrink", "preserve_rest_time"],
        domains=("travel",),
    ),
    _skill(
        "career_decision_skill",
        "职业选择 Skill",
        "decision",
        "评估长期现金流、能力增长与生活节奏，不只看短期理性收益。",
        ["工作", "职业", "Offer", "跳槽", "课程", "学习"],
        ["assess_growth", "check_cashflow", "evaluate_sustainability", "recommend_action"],
        ["require_confirmation", "consider_long_term_state"],
        domains=("career",),
    ),
    # Cross-cutting skills — applied to every decision regardless of category.
    _skill(
        "first_principles_skill",
        "第一性原理拆解 Skill",
        "analysis",
        "把表层目标重定义为底层需求、不可变约束、最低成本路径和错误成本。",
        [],
        ["redefine_root_need", "list_constraints", "find_lowest_cost_path", "estimate_wrong_decision_cost"],
        ["must_redefine_goal", "must_show_do_nothing_cost"],
        domains=(),
    ),
    _skill(
        "rational_father_skill",
        "爸爸理性审查 Skill",
        "analysis",
        "证据、预算、可逆性和最坏情况审查，给出保守默认动作与 veto 条件。",
        [],
        ["audit_evidence", "reverse_failure_path", "set_veto_rules", "propose_conservative_default"],
        ["flag_missing_evidence", "require_reversibility_check"],
        domains=(),
    ),
    _skill(
        "emotional_mother_skill",
        "妈妈感性推演 Skill",
        "analysis",
        "识别真实需求与情绪动机，推演正向路径，给出温和可执行的建议。",
        [],
        ["read_emotion", "validate_need", "plan_positive_path", "balance_with_risk"],
        ["acknowledge_feeling", "avoid_indulgence"],
        domains=(),
    ),
    _skill(
        "evidence_grading_skill",
        "证据分级 Skill",
        "analysis",
        "把证据分为 A/B/C/D 四级，高风险场景下强制只用 A 级证据支撑结论。",
        [],
        ["collect_sources", "assign_grades", "downgrade_for_high_risk", "summarize_distribution"],
        ["no_social_opinion_as_key_evidence", "flag_unverified_claims"],
        domains=(),
    ),
    _skill(
        "adversarial_review_skill",
        "反方审查 Skill",
        "analysis",
        "假设推荐错误，找出误导证据、被忽略偏好和最坏情况，给出缓解措施。",
        [],
        ["challenge_recommendation", "find_misleading_evidence", "surface_overlooked_preferences", "mitigate"],
        ["must_show_worst_case", "must_show_overturn_conditions"],
        domains=(),
    ),
    _skill(
        "safety_gate_skill",
        "安全闸门 Skill",
        "safety",
        "根据风险等级决定允许动作、禁止动作和确认要求，高风险只出报告。",
        [],
        ["classify_risk", "decide_allowed_action", "block_unsafe_actions"],
        ["high_risk_report_only", "require_user_confirmation"],
        domains=(),
    ),
    _skill(
        "report_writing_skill",
        "报告写作 Skill",
        "report",
        "把双人格视角、评分矩阵和安全裁决综合成专业、可交互、先结论的报告。",
        [],
        ["write_conclusion", "assemble_panels", "render_interactive_report"],
        ["conclusion_first", "show_uncertainty", "show_overthrow_conditions"],
        domains=(),
    ),
    _skill(
        "outcome_review_skill",
        "复盘提炼 Skill",
        "learning",
        "记录最终选择、满意度和后悔度，提炼可审计的记忆补丁。",
        [],
        ["record_choice", "capture_satisfaction_regret", "extract_lesson", "propose_memory_patch"],
        ["auditable_memory_update", "needs_user_approval_for_high_impact"],
        domains=(),
    ),
]


# Cross-cutting skills always loaded; domain skills are added per category.
_CROSS_CUTTING_SKILL_IDS = (
    "first_principles_skill",
    "rational_father_skill",
    "emotional_mother_skill",
    "evidence_grading_skill",
    "adversarial_review_skill",
    "report_writing_skill",
    "outcome_review_skill",
)

_DOMAIN_SKILL_BY_CATEGORY: dict[DecisionCategory, str | None] = {
    "shopping": "shopping_decision_skill",
    "investment": "investment_review_skill",
    "medical": "medical_visit_prep_skill",
    "form": "form_assistant_skill",
    "travel": "travel_decision_skill",
    "career": "career_decision_skill",
    "general": None,
}


class SkillRegistry:
    """In-memory registry of installable skill manifests."""

    def __init__(self) -> None:
        self._skills: dict[str, SkillManifest] = {seed.manifest.id: seed.manifest for seed in _SKILL_SEEDS}

    def list_skills(self, enabled_only: bool = True) -> list[SkillManifest]:
        skills = list(self._skills.values())
        if enabled_only:
            skills = [skill for skill in skills if skill.enabled]
        return sorted(skills, key=lambda skill: skill.id)

    def get(self, skill_id: str) -> SkillManifest | None:
        return self._skills.get(skill_id)

    def select(self, category: DecisionCategory, risk_level: RiskLevel) -> list[SkillManifest]:
        """Return the ordered skill set for a decision (PRD §8.2 SelectSkills)."""
        ordered_ids: list[str] = []
        domain_skill = _DOMAIN_SKILL_BY_CATEGORY.get(category)
        if domain_skill:
            ordered_ids.append(domain_skill)
        ordered_ids.extend(_CROSS_CUTTING_SKILL_IDS)
        if risk_level == "high":
            ordered_ids.append("safety_gate_skill")
        return [self._skills[skill_id] for skill_id in ordered_ids if skill_id in self._skills]

    def refs_for(self, category: DecisionCategory, risk_level: RiskLevel) -> list[SkillRef]:
        return [SkillRef(id=skill.id, name=skill.name) for skill in self.select(category, risk_level)]


registry = SkillRegistry()
