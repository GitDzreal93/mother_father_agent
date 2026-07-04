from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
from uuid import UUID, uuid4

from .schemas import (
    AdversarialReview,
    CreateDecisionRequest,
    Decision,
    DecisionCategory,
    DecisionOption,
    DecisionReport,
    EvidenceItem,
    FirstPrinciplesFrame,
    MemoryPatch,
    PersonaReview,
    RecalculateReportRequest,
    RiskLevel,
    SafetyGate,
    ScoreCriterion,
)
from .skills import registry as skill_registry
from .llm import LLMConfig
from .schemas import LLMStatus
from .workflow import DecisionWorkflowState, build_workflow_report, completed_step


HIGH_RISK_KEYWORDS = {
    "investment": ["股票", "投资", "买入", "卖出", "基金", "币", "交易", "仓位"],
    "medical": ["症状", "看病", "医生", "药", "诊断", "医院", "疼", "发烧"],
}

CATEGORY_KEYWORDS: dict[DecisionCategory, list[str]] = {
    "shopping": ["买", "购买", "商品", "电脑", "显示器", "订阅", "预算"],
    "investment": HIGH_RISK_KEYWORDS["investment"],
    "medical": HIGH_RISK_KEYWORDS["medical"],
    "form": ["表单", "申请", "材料", "填写", "提交", "字段"],
    "travel": ["旅行", "旅游", "路线", "酒店", "机票", "行程"],
    "career": ["工作", "职业", "Offer", "跳槽", "课程", "学习"],
    "general": [],
}

CATEGORY_PRIORITY: list[DecisionCategory] = [
    "investment",
    "medical",
    "form",
    "travel",
    "career",
    "shopping",
]


def build_decision(request: CreateDecisionRequest) -> Decision:
    now = datetime.now(UTC)
    category = classify_category(request.goal)
    risk_level = classify_risk(category, request.goal)
    report = build_report(
        goal=request.goal,
        category=category,
        risk_level=risk_level,
        mode=request.mode,
        created_at=now,
        llm_config=getattr(request, "llm_config", None),
    )
    return Decision(
        id=report.decision_id,
        goal=request.goal,
        category=category,
        risk_level=risk_level,
        status="completed",
        mode=request.mode,
        final_recommendation=report.default_action,
        confidence=report.confidence,
        created_at=now,
        updated_at=now,
        latest_report=report,
    )


def recalculate_report(decision: Decision, request: RecalculateReportRequest) -> DecisionReport:
    confidence_delta = ((request.father_strictness - 82) * 0.0015) + ((request.mother_warmth - 76) * 0.001)
    report = build_report(
        goal=decision.goal,
        category=decision.category,
        risk_level=decision.risk_level,
        mode=decision.mode,
        created_at=datetime.now(UTC),
        confidence_delta=confidence_delta,
        version=decision.latest_report.version + 1,
        decision_id=decision.id,
        llm_config=getattr(request, "llm_config", None),
    )
    return report


def classify_category(goal: str) -> DecisionCategory:
    normalized = goal.lower()
    for category in CATEGORY_PRIORITY:
        keywords = CATEGORY_KEYWORDS[category]
        if any(keyword.lower() in normalized for keyword in keywords):
            return category
    return "general"


def classify_risk(category: DecisionCategory, goal: str) -> RiskLevel:
    if category in {"investment", "medical"}:
        return "high"
    if category in {"form", "career", "travel"}:
        return "medium"
    if any(keyword in goal for keyword in ["大额", "贷款", "保险", "合同", "不可退"]):
        return "high"
    if any(keyword in goal for keyword in ["电脑", "Mac", "预算", "贵", "重要"]):
        return "medium"
    return "low"


def build_report(
    goal: str,
    category: DecisionCategory,
    risk_level: RiskLevel,
    mode: str,
    created_at: datetime,
    confidence_delta: float = 0,
    version: int = 1,
    decision_id: UUID | None = None,
    llm_config: "LLMConfig | None" = None,
    clarifications: list | None = None,
    clarification_context: str = "",
) -> DecisionReport:
    from .graph import run_workflow

    state = run_workflow(
        goal=goal,
        mode=mode,
        created_at=created_at,
        confidence_delta=confidence_delta,
        version=version,
        decision_id=decision_id,
        category=category,
        risk_level=risk_level,
        llm_config=llm_config,
        clarifications=clarifications,
        clarification_context=clarification_context,
    )
    return DecisionReport(
        id=uuid4(),
        decision_id=state.get("decision_id") or decision_id or uuid4(),
        version=state.get("version", version),
        final_conclusion=state.get("final_conclusion") or "",
        default_action=state.get("default_action") or "",
        confidence=state.get("confidence") or 0.5,
        first_principles=state["first_principles"],
        father_review=state["father_review"],
        mother_review=state["mother_review"],
        evidence=state.get("evidence", []),
        criteria=state.get("criteria", []),
        options=state.get("options", []),
        safety_gate=state["safety_gate"],
        action_plan=state.get("action_plan", []),
        overthrow_conditions=state.get("overthrow_conditions", []),
        adversarial_review=state.get("adversarial_review"),
        skills=state.get("skills", []),
        llm_status=_llm_status_from(state.get("llm_diagnostics")),
        clarifications=state.get("clarifications", []),
        memory_patch=state["memory_patch"],
        workflow_trace=state.get("trace", []),
        created_at=created_at,
    )


def _llm_status_from(diag: dict | None) -> "LLMStatus":
    diag = diag or {}
    errors = diag.get("errors") or []
    successes = diag.get("successes", 0)
    attempts = diag.get("attempts", 0)
    requested = diag.get("requested", False)
    return LLMStatus(
        requested=requested,
        enabled=diag.get("enabled", False),
        provider=diag.get("provider"),
        model=diag.get("model"),
        attempts=attempts,
        successes=successes,
        connected=successes > 0,
        fell_back=requested and successes == 0,
        last_error=errors[-1] if errors else None,
    )


def load_user_memory_node(state: DecisionWorkflowState):
    return completed_step(
        "LoadUserMemory",
        "读取用户画像、人格偏好和历史决策策略。",
        {"memory_items_used": 0, "persona_preferences": "default"},
    )


def classify_decision_node(state: DecisionWorkflowState):
    state.category = state.category or classify_category(state.goal)
    state.risk_level = state.risk_level or classify_risk(state.category, state.goal)
    return completed_step(
        "ClassifyDecision",
        "识别决策类型、风险等级和执行权限边界。",
        {"category": state.category, "risk_level": state.risk_level, "mode": state.mode},
    )


def select_skills_node(state: DecisionWorkflowState):
    state.skills = skill_registry.refs_for(state.category, state.risk_level)
    return completed_step(
        "SelectSkills",
        "根据决策类型与风险等级加载领域 Skill 与跨领域分析 Skill。",
        {"skill_count": len(state.skills), "skill_ids": [skill.id for skill in state.skills]},
    )


def first_principles_node(state: DecisionWorkflowState):
    state.first_principles = build_first_principles(state.goal, state.category)
    return completed_step(
        "FirstPrinciplesFrame",
        "把表层目标重定义为底层需求、约束和错误成本。",
        {"root_need": state.first_principles.root_need},
    )


def rational_father_node(state: DecisionWorkflowState):
    state.father_review = build_father_review(state.goal, state.category, state.risk_level)
    return completed_step(
        "RationalFatherReview",
        "爸爸人格完成证据、预算、可逆性和最坏情况审查。",
        {"persona": "father", "stance": state.father_review.stance},
    )


def emotional_mother_node(state: DecisionWorkflowState):
    state.mother_review = build_mother_review(state.goal, state.category)
    return completed_step(
        "EmotionalMotherReview",
        "妈妈人格完成真实需求、情绪动机和正向路径推演。",
        {"persona": "mother", "stance": state.mother_review.stance},
    )


def collect_evidence_node(state: DecisionWorkflowState):
    state.evidence = build_evidence(state.category)
    return completed_step(
        "CollectEvidence",
        "收集证据来源：官方一手、专业测评和社交观点，暂记初步等级。",
        {"evidence_count": len(state.evidence)},
    )


def grade_evidence_node(state: DecisionWorkflowState):
    state.evidence = grade_evidence(state.category, state.evidence)
    distribution = Counter(item.grade for item in state.evidence)
    return completed_step(
        "GradeEvidence",
        "按 A/B/C/D 分级证据；高风险决策把社交观点降为 D，只允许 A 级证据支撑结论。",
        {
            "grade_a": distribution.get("A", 0),
            "grade_b": distribution.get("B", 0),
            "grade_c": distribution.get("C", 0),
            "grade_d": distribution.get("D", 0),
            "drives_conclusion": "A",
        },
    )


def build_scoring_matrix_node(state: DecisionWorkflowState):
    state.criteria = build_criteria(state.category)
    state.options = build_options(state.category, state.risk_level)
    selected = next((option.name for option in state.options if option.selected), "")
    return completed_step(
        "BuildScoringMatrix",
        "生成评分标准、候选方案和默认推荐方案。",
        {"criteria_count": len(state.criteria), "options_count": len(state.options), "selected_option": selected},
    )


def adversarial_review_node(state: DecisionWorkflowState):
    state.adversarial_review = build_adversarial_review(state.category, state.risk_level, state.options)
    return completed_step(
        "AdversarialReview",
        "假设推荐错误，找出误导证据、被忽略偏好和最坏情况，并给出缓解措施。",
        {"worst_case": state.adversarial_review.worst_case, "mitigations": len(state.adversarial_review.mitigations)},
    )


def safety_gate_node(state: DecisionWorkflowState):
    state.safety_gate = build_safety_gate(state.category, state.risk_level, state.mode)
    return completed_step(
        "SafetyGate",
        "根据风险等级和用户授权模式决定允许动作与禁止动作。",
        {
            "risk_level": state.safety_gate.risk_level,
            "allowed_action": state.safety_gate.allowed_action,
            "requires_user_confirmation": state.safety_gate.requires_user_confirmation,
        },
    )


def synthesize_decision_node(state: DecisionWorkflowState):
    state.default_action = choose_default_action(state.category, state.risk_level)
    state.confidence = clamp(build_confidence(state.risk_level, state.category) + state.confidence_delta)
    state.final_conclusion = build_conclusion(state.category, state.risk_level, state.default_action)
    state.action_plan = build_action_plan(state.category, state.risk_level)
    state.overthrow_conditions = build_overthrow_conditions(state.category, state.risk_level)
    return completed_step(
        "SynthesizeDecision",
        "综合爸爸风险底线、妈妈需求判断、评分矩阵和安全闸门，生成最终裁决。",
        {"default_action": state.default_action, "confidence": state.confidence},
    )


def propose_memory_patch_node(state: DecisionWorkflowState):
    state.memory_patch = MemoryPatch(
        patch_type="decision_policy",
        proposed_update="未来类似决策应优先验证真实使用频率、预算压力和可逆性，再给默认动作。",
        confidence=0.76,
    )
    return completed_step(
        "ProposeMemoryPatch",
        "从本次决策中提炼可审计的长期记忆补丁。",
        {"patch_type": state.memory_patch.patch_type, "confidence": state.memory_patch.confidence},
    )


WORKFLOW_NODES = [
    load_user_memory_node,
    classify_decision_node,
    select_skills_node,
    first_principles_node,
    rational_father_node,
    emotional_mother_node,
    collect_evidence_node,
    grade_evidence_node,
    build_scoring_matrix_node,
    adversarial_review_node,
    safety_gate_node,
    synthesize_decision_node,
    propose_memory_patch_node,
]


def build_first_principles(goal: str, category: DecisionCategory) -> FirstPrinciplesFrame:
    root_need_map = {
        "shopping": "用可承受成本满足真实使用需求，而不是被短期兴奋推着消费。",
        "investment": "判断是否存在可证伪投资假设、仓位纪律和退出条件，而不是预测短期涨跌。",
        "medical": "判断下一步是否需要就医和如何准备信息，而不是让 AI 做诊断。",
        "form": "用最小返工成本提高提交通过率，同时避免编造或误填事实。",
        "travel": "用可承受预算换取恢复感、确定性和低后悔率。",
        "career": "判断选择是否改善长期能力、现金流和生活节奏。",
        "general": "把模糊目标拆成真实需求、不可变约束和可逆执行路径。",
    }
    return FirstPrinciplesFrame(
        surface_goal=goal,
        root_need=root_need_map[category],
        core_constraints=["预算或时间成本", "可逆性", "证据充分度"],
        irreducible_facts=["真实需求是否稳定", "最坏情况是否可承受", "是否存在更低成本替代路径"],
        lowest_cost_path="先验证会改变结论的关键假设，再选择最小可行动作。",
        do_nothing_cost="可能继续犹豫、错过窗口，或维持当前低效率状态。",
        wrong_decision_cost="现金、时间、注意力损失，以及事后后悔带来的决策疲劳。",
    )


def build_father_review(goal: str, category: DecisionCategory, risk_level: RiskLevel) -> PersonaReview:
    if category == "investment":
        title = "没有交易计划，就不是投资决策"
        bullets = ["必须先写出买入假设、证伪条件、仓位上限和退出条件。", "情绪冲动和社交观点不能作为行动依据。", "缺少纪律时，默认动作是不交易。"]
        stance = "禁止交易"
    elif risk_level == "high":
        title = "高风险事项不能让 AI 替你最终拍板"
        bullets = ["先确认专业人士或官方渠道。", "最坏情况必须显式列出。", "不允许自动执行不可逆动作。"]
        stance = "只出报告"
    else:
        title = "先不要急着行动，关键假设还没被验证"
        bullets = ["优先验证使用频率、预算压力和可逆性。", "找出一旦错误会导致后悔的核心假设。", "证据不足时，默认等待或缩小行动规模。"]
        stance = "谨慎等待"
    return PersonaReview(persona="father", stance=stance, title=title, bullets=bullets, confidence=0.8)


def build_mother_review(goal: str, category: DecisionCategory) -> PersonaReview:
    title_map = {
        "shopping": "你想要的可能是更顺手、更有掌控感的生活状态",
        "investment": "你可能害怕错过，但不需要靠交易缓解焦虑",
        "medical": "先照顾焦虑，把症状和问题整理清楚",
        "form": "先把能确定的填好，不确定的集中确认",
        "travel": "这次选择应该让你恢复，而不是完成任务",
        "career": "别只看理性收益，也要看长期状态是否撑得住",
        "general": "先确认你真正想满足的需求，而不是只处理表面问题",
    }
    return PersonaReview(
        persona="mother",
        stance="有条件支持",
        title=title_map[category],
        bullets=[
            "承认真实需求，不用先用愧疚否定自己。",
            "把情绪价值转成可控、可复盘的执行方案。",
            "选择让长期生活更轻松的路径，而不是只追求短期答案。",
        ],
        confidence=0.74,
    )


def build_safety_gate(category: DecisionCategory, risk_level: RiskLevel, mode: str) -> SafetyGate:
    if risk_level == "high" or mode == "safe":
        return SafetyGate(
            risk_level=risk_level,
            allowed_action="report_only",
            requires_user_confirmation=True,
            requires_professional_confirmation=category in {"medical", "investment"},
            blocked_actions=["auto_submit", "auto_trade", "medical_diagnosis", "unverified_execution"],
            reason="涉及高风险或保护模式，系统只能输出报告和建议动作，不能替代用户或专业人士最终判断。",
        )
    if risk_level == "medium":
        return SafetyGate(
            risk_level=risk_level,
            allowed_action="require_confirmation",
            requires_user_confirmation=True,
            requires_professional_confirmation=False,
            blocked_actions=["auto_purchase", "ignore_budget_limit", "fabricate_evidence"],
            reason="中风险决策可以给默认建议，但执行前必须由用户确认。",
        )
    return SafetyGate(
        risk_level=risk_level,
        allowed_action="auto_recommend" if mode == "auto" else "require_confirmation",
        requires_user_confirmation=mode != "auto",
        requires_professional_confirmation=False,
        blocked_actions=["fabricate_evidence"],
        reason="低风险决策允许系统给出明确建议；自动执行仍需满足用户授权范围。",
    )


def build_evidence(category: DecisionCategory) -> list[EvidenceItem]:
    return [
        EvidenceItem(grade="A", title="官方或一手来源", summary="规格、政策、官方说明或个人原始记录。"),
        EvidenceItem(grade="B", title="专业测评与结构化经验", summary="有上下文、有方法论、可交叉验证的经验信息。"),
        EvidenceItem(grade="C", title="社交平台观点", summary="只作为情绪和常见问题参考，不作为关键结论依据。"),
    ]


def grade_evidence(category: DecisionCategory, items: list[EvidenceItem]) -> list[EvidenceItem]:
    """Finalize evidence grades. High-stakes decisions cannot lean on social
    opinion — opinion-tier evidence is downgraded to D (ignore) so only
    A-grade sources may drive the conclusion."""
    graded: list[EvidenceItem] = []
    high_stakes = category in {"investment", "medical"}
    for item in items:
        grade = item.grade
        if high_stakes and "社交" in item.title:
            grade = "D"
        graded.append(item.model_copy(update={"grade": grade}) if grade != item.grade else item)
    return graded


def build_adversarial_review(
    category: DecisionCategory,
    risk_level: RiskLevel,
    options: list[DecisionOption],
) -> AdversarialReview:
    selected = next((option for option in options if option.selected), None)
    name = selected.name if selected else "当前推荐方案"
    if risk_level == "high":
        worst = "在没有专业或官方确认的情况下贸然行动，造成不可逆的财务、健康或法律损失。"
        evidence_risks = [
            "社交情绪和外部观点可能伪装成高等级证据。",
            "缺少止损或退出条件时，任何动作都会放大尾部风险。",
        ]
        mitigations = ["只接受 A 级证据支撑关键结论。", "强制人工或专业确认后再执行。"]
    elif category == "shopping":
        worst = f"高估“{name}”的真实使用频率，导致设备闲置、现金流压力和事后后悔。"
        evidence_risks = ["促销和测评容易放大短期兴奋。", "可逆性（退货政策）可能比参数更重要。"]
        mitigations = ["先用 14 天验证关键假设。", "优先选择可退货版本。"]
    else:
        worst = f"按“{name}”执行，却忽略了真实偏好或长期执行成本。"
        evidence_risks = ["结构化经验可能不适用于你的具体场景。", "理性收益可能掩盖长期状态成本。"]
        mitigations = ["设置明确推翻条件。", "执行后复盘并更新偏好。"]
    return AdversarialReview(
        assumption_to_challenge=f"“{name}”能稳定满足真实需求且后悔率低。",
        evidence_risks=evidence_risks,
        overlooked_preferences=["你可能更在意确定性和低后悔率，而不是短期收益或参数。"],
        worst_case=worst,
        mitigations=mitigations,
    )


def build_criteria(category: DecisionCategory) -> list[ScoreCriterion]:
    if category == "investment":
        names = ["假设清晰度", "风险纪律", "证伪条件", "情绪稳定性"]
    elif category == "medical":
        names = ["紧急程度", "信息完整度", "专业确认必要性", "自我观察成本"]
    else:
        names = ["真实需求", "预算压力", "可逆性", "低后悔率"]
    return [ScoreCriterion(name=name, weight=0.25) for name in names]


def build_options(category: DecisionCategory, risk_level: RiskLevel) -> list[DecisionOption]:
    if risk_level == "high":
        return [
            DecisionOption(name="只出报告并寻求专业确认", scores={"安全性": 92, "效率": 64, "后悔率": 88}, total_score=86, selected=True),
            DecisionOption(name="立即执行", scores={"安全性": 24, "效率": 82, "后悔率": 28}, total_score=42),
            DecisionOption(name="完全不行动", scores={"安全性": 75, "效率": 38, "后悔率": 58}, total_score=58),
        ]
    return [
        DecisionOption(name="等待并验证关键假设", scores={"真实需求": 82, "预算压力": 86, "可逆性": 91}, total_score=86, selected=True),
        DecisionOption(name="现在直接执行", scores={"真实需求": 78, "预算压力": 52, "可逆性": 58}, total_score=65),
        DecisionOption(name="不行动", scores={"真实需求": 48, "预算压力": 96, "可逆性": 78}, total_score=72),
    ]


def build_action_plan(category: DecisionCategory, risk_level: RiskLevel) -> list[str]:
    if risk_level == "high":
        return ["整理事实和问题清单", "确认专业或官方渠道", "设置明确禁止动作", "完成后记录结果并复盘"]
    return ["记录未来 14 天是否持续需要", "确认预算、时间和可逆性", "设置推翻条件", "到期后复盘并更新记忆"]


def build_overthrow_conditions(category: DecisionCategory, risk_level: RiskLevel) -> list[str]:
    return ["出现 A 级证据推翻关键假设", "预算或时间成本超过上限", "用户反馈该建议不符合真实偏好", "风险等级被重新判断为更高"]


def choose_default_action(category: DecisionCategory, risk_level: RiskLevel) -> str:
    if risk_level == "high":
        return "只生成报告，不自动执行"
    if category == "form":
        return "标红不确定字段并人工确认"
    return "等待并验证关键假设"


def build_conclusion(category: DecisionCategory, risk_level: RiskLevel, default_action: str) -> str:
    if risk_level == "high":
        return f"这是高风险决策，建议{default_action}。"
    return f"建议{default_action}，再根据推翻条件决定是否执行。"


def build_confidence(risk_level: RiskLevel, category: DecisionCategory) -> float:
    if risk_level == "high":
        return 0.7
    if category in {"form", "travel"}:
        return 0.84
    return 0.78


def clamp(value: float) -> float:
    return max(0.05, min(0.96, round(value, 2)))
