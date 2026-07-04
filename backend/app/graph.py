from __future__ import annotations

import operator
from datetime import datetime
from typing import Annotated, Any, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph

from . import llm
from .decision_engine import (
    build_action_plan,
    build_adversarial_review,
    build_confidence,
    build_conclusion,
    build_criteria,
    build_evidence,
    build_first_principles,
    build_father_review,
    build_mother_review,
    build_options,
    build_overthrow_conditions,
    build_safety_gate,
    choose_default_action,
    clamp,
    classify_category,
    classify_risk,
    grade_evidence,
)
from .schemas import (
    AdversarialReview,
    Clarification,
    ClarificationOption,
    DecisionCategory,
    DecisionOption,
    EvidenceItem,
    FirstPrinciplesFrame,
    PersonaReview,
    SafetyGate,
    ScoreCriterion,
    SkillRef,
    WorkflowTraceStep,
)
from .skills import registry as skill_registry


# --------------------------------------------------------------------------- #
# State                                                                       #
# --------------------------------------------------------------------------- #


class GraphState(TypedDict, total=False):
    goal: str
    mode: str
    created_at: datetime
    version: int
    decision_id: UUID | None
    confidence_delta: float
    llm_config: Any  # llm.LLMConfig | None

    category: DecisionCategory
    risk_level: str
    skills: list[SkillRef]
    first_principles: FirstPrinciplesFrame
    father_review: PersonaReview
    mother_review: PersonaReview
    evidence: list[EvidenceItem]
    criteria: list[ScoreCriterion]
    options: list[DecisionOption]
    adversarial_review: AdversarialReview
    safety_gate: SafetyGate
    default_action: str
    confidence: float
    final_conclusion: str
    action_plan: list[str]
    overthrow_conditions: list[str]
    memory_patch: Any
    llm_diagnostics: dict
    clarifications: list[Clarification]
    clarification_context: str
    trace: Annotated[list[WorkflowTraceStep], operator.add]


def _step(
    node_name: str,
    summary: str,
    outputs: dict[str, str | int | float | bool | list[str]],
    *,
    llm_used: bool = False,
) -> WorkflowTraceStep:
    outputs = {**outputs, "llm_used": llm_used}
    return WorkflowTraceStep(
        node_name=node_name,
        status="completed",
        summary=summary,
        outputs=outputs,
    )


# --------------------------------------------------------------------------- #
# Heuristic-only nodes                                                        #
# --------------------------------------------------------------------------- #


def load_user_memory_node(state: GraphState) -> dict:
    return {
        "trace": [
            _step(
                "LoadUserMemory",
                "读取用户画像、人格偏好和历史决策策略。",
                {"memory_items_used": 0, "persona_preferences": "default"},
            )
        ]
    }


def classify_decision_node(state: GraphState) -> dict:
    category = classify_category(state["goal"])
    risk_level = classify_risk(category, state["goal"])
    return {
        "category": category,
        "risk_level": risk_level,
        "trace": [
            _step(
                "ClassifyDecision",
                "识别决策类型、风险等级和执行权限边界。",
                {"category": category, "risk_level": risk_level, "mode": state["mode"]},
            )
        ],
    }


def select_skills_node(state: GraphState) -> dict:
    skills = skill_registry.refs_for(state["category"], state["risk_level"])
    return {
        "skills": skills,
        "trace": [
            _step(
                "SelectSkills",
                "根据决策类型与风险等级加载领域 Skill 与跨领域分析 Skill。",
                {"skill_count": len(skills), "skill_ids": [s.id for s in skills]},
            )
        ],
    }


# ---- Human-in-the-loop clarifications (ClarifyGoal) ----

_CLARIFY_TARGET_NODES = ("FirstPrinciplesFrame", "RationalFatherReview", "EmotionalMotherReview")


def _option(key: str, label: str, user_input: bool = False) -> ClarificationOption:
    return ClarificationOption(key=key, label=label, is_user_input=user_input)


def _D_option() -> ClarificationOption:
    return _option("D", "自己填写", user_input=True)


def _heuristic_clarifications(goal: str, category: DecisionCategory) -> list[Clarification]:
    return [
        Clarification(
            node_name="FirstPrinciplesFrame",
            question="这次决策最想解决的核心问题是什么？",
            options=[
                _option("A", "提升效率或能力"),
                _option("B", "缓解当前某个具体痛点"),
                _option("C", "为长期目标做布局"),
                _D_option(),
            ],
        ),
        Clarification(
            node_name="RationalFatherReview",
            question="你能承受的成本 / 预算区间是？",
            options=[
                _option("A", "宽松，优先效果"),
                _option("B", "适中，需要规划"),
                _option("C", "紧张，必须谨慎"),
                _D_option(),
            ],
        ),
        Clarification(
            node_name="EmotionalMotherReview",
            question="驱动你做这个决定的情绪更接近哪一种？",
            options=[
                _option("A", "想奖励 / 犒劳自己"),
                _option("B", "想缓解焦虑或压力"),
                _option("C", "想提升掌控感"),
                _D_option(),
            ],
        ),
    ]


def _parse_llm_clarifications(data: dict) -> list[Clarification] | None:
    items = data.get("questions") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        return None
    result: list[Clarification] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        question = str(item.get("question") or "").strip()
        node = str(item.get("node") or "FirstPrinciplesFrame").strip()
        if node not in _CLARIFY_TARGET_NODES:
            node = _CLARIFY_TARGET_NODES[min(len(result), len(_CLARIFY_TARGET_NODES) - 1)]
        raw = item.get("options")
        opts_map = raw if isinstance(raw, dict) else {}
        options: list[ClarificationOption] = []
        for key in ("A", "B", "C"):
            label = opts_map.get(key) if isinstance(opts_map, dict) else None
            if not label and isinstance(raw, list):
                idx = ["A", "B", "C"].index(key)
                label = raw[idx] if idx < len(raw) else None
            if label:
                options.append(_option(key, str(label)))
        if len(options) < 2:
            continue
        options.append(_D_option())
        result.append(Clarification(node_name=node, question=question or "请补充一个关键信息", options=options))
        if len(result) >= 3:
            break
    return result or None


def _build_clarifications(goal: str, category: DecisionCategory, cfg) -> tuple[list[Clarification], bool]:
    if llm.is_available(cfg):
        data, _error = llm.chat_json_with_error(cfg, *_clarify_prompt(goal, category))
        if data:
            parsed = _parse_llm_clarifications(data)
            if parsed:
                return parsed, True
    return _heuristic_clarifications(goal, category), False


def _clarify_prompt(goal: str, category: DecisionCategory) -> tuple[str, str]:
    system = (
        "你负责在决策分析前向用户提出澄清问题（human-in-the-loop）。"
        "针对目标生成 3 个最关键的澄清问题，每个问题给出 3 个选项（A/B/C），"
        "并把问题归到 FirstPrinciplesFrame / RationalFatherReview / EmotionalMotherReview 之一。"
        "只返回 JSON 对象。"
    )
    user = (
        f"决策目标：{goal}\n决策类别：{category}\n\n"
        "返回如下 JSON（中文）：\n"
        "{\n"
        '  "questions": [\n'
        '    {"node": "FirstPrinciplesFrame", "question": "问题1", "options": {"A": "选项", "B": "选项", "C": "选项"}},\n'
        '    {"node": "RationalFatherReview", "question": "问题2", "options": {"A": "...", "B": "...", "C": "..."}},\n'
        '    {"node": "EmotionalMotherReview", "question": "问题3", "options": {"A": "...", "B": "...", "C": "..."}}\n'
        "  ]\n"
        "}"
    )
    return system, user


def clarify_goal_node(state: GraphState) -> dict:
    # On a re-run that carries existing (answered) clarifications, keep them as-is
    # so we don't regenerate duplicate questions.
    carried = state.get("clarifications")
    if carried:
        pending = sum(1 for c in carried if not c.answered)
        return {
            "clarifications": carried,
            "trace": [
                _step(
                    "ClarifyGoal",
                    "沿用已记录的澄清问答，再次生成时作为补充信息注入各节点。",
                    {"questions": len(carried), "pending": pending},
                )
            ],
        }
    clarifications, used_llm = _build_clarifications(state["goal"], state["category"], state.get("llm_config"))
    summary = "（LLM）生成人类在环澄清问题。" if used_llm else "生成人类在环澄清问题：A/B/C 选项 + D 自填。"
    pending = len(clarifications)
    return {
        "clarifications": clarifications,
        "trace": [
            _step(
                "ClarifyGoal",
                summary,
                {"questions": len(clarifications), "pending": pending},
                llm_used=used_llm,
            )
        ],
    }


def collect_evidence_node(state: GraphState) -> dict:
    evidence = build_evidence(state["category"])
    return {
        "evidence": evidence,
        "trace": [
            _step(
                "CollectEvidence",
                "收集证据来源：官方一手、专业测评和社交观点，暂记初步等级。",
                {"evidence_count": len(evidence)},
            )
        ],
    }


def grade_evidence_node(state: GraphState) -> dict:
    graded = grade_evidence(state["category"], state["evidence"])
    grades = {"A": 0, "B": 0, "C": 0, "D": 0}
    for item in graded:
        grades[item.grade] = grades.get(item.grade, 0) + 1
    return {
        "evidence": graded,
        "trace": [
            _step(
                "GradeEvidence",
                "按 A/B/C/D 分级证据；高风险决策把社交观点降为 D，只允许 A 级证据支撑结论。",
                {
                    "grade_a": grades["A"],
                    "grade_b": grades["B"],
                    "grade_c": grades["C"],
                    "grade_d": grades["D"],
                    "drives_conclusion": "A",
                },
            )
        ],
    }


def build_scoring_matrix_node(state: GraphState) -> dict:
    criteria = build_criteria(state["category"])
    options = build_options(state["category"], state["risk_level"])
    selected = next((o.name for o in options if o.selected), "")
    return {
        "criteria": criteria,
        "options": options,
        "trace": [
            _step(
                "BuildScoringMatrix",
                "生成评分标准、候选方案和默认推荐方案。",
                {
                    "criteria_count": len(criteria),
                    "options_count": len(options),
                    "selected_option": selected,
                },
            )
        ],
    }


def safety_gate_node(state: GraphState) -> dict:
    gate = build_safety_gate(state["category"], state["risk_level"], state["mode"])
    return {
        "safety_gate": gate,
        "trace": [
            _step(
                "SafetyGate",
                "根据风险等级和用户授权模式决定允许动作与禁止动作。",
                {
                    "risk_level": gate.risk_level,
                    "allowed_action": gate.allowed_action,
                    "requires_user_confirmation": gate.requires_user_confirmation,
                },
            )
        ],
    }


def propose_memory_patch_node(state: GraphState) -> dict:
    from uuid import uuid4

    from .schemas import MemoryPatch

    patch = MemoryPatch(
        patch_type="decision_policy",
        proposed_update="未来类似决策应优先验证真实使用频率、预算压力和可逆性，再给默认动作。",
        confidence=0.76,
    )
    return {
        "memory_patch": patch,
        "trace": [
            _step(
                "ProposeMemoryPatch",
                "从本次决策中提炼可审计的长期记忆补丁。",
                {"patch_type": patch.patch_type, "confidence": patch.confidence},
            )
        ],
    }


# --------------------------------------------------------------------------- #
# LLM-enhanced nodes (heuristic fallback)                                     #
# --------------------------------------------------------------------------- #


def _bump_diag(state: GraphState, *, attempted: bool, success: bool, error: str | None) -> dict:
    diag = dict(state.get("llm_diagnostics") or {})
    if attempted:
        diag["attempts"] = diag.get("attempts", 0) + 1
        if success:
            diag["successes"] = diag.get("successes", 0) + 1
        elif error:
            diag.setdefault("errors", []).append(error)
    return diag


def _invoke_llm(state: GraphState, system: str, user: str) -> tuple[Any, dict, str | None]:
    """Call the LLM and fold the result into the running diagnostics.

    Returns ``(data, new_diagnostics, error)`` so each node can decide whether
    to use the model output or fall back, while always propagating the reason.
    """
    cfg = state.get("llm_config")
    attempted = llm.is_available(cfg)
    data, error = llm.chat_json_with_error(cfg, system, user)
    diag = _bump_diag(state, attempted=attempted, success=data is not None, error=error)
    return data, diag, error


def _as_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value if item]
    if isinstance(value, str) and value:
        return [value]
    return []


def _as_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def first_principles_node(state: GraphState) -> dict:
    goal = state["goal"]
    category = state["category"]
    used_llm = False
    error: str | None = None
    summary = "把表层目标重定义为底层需求、约束和错误成本。"

    fp = build_first_principles(goal, category)
    diag = state.get("llm_diagnostics")
    if llm.is_available(state.get("llm_config")):
        data, diag, error = _invoke_llm(state, *_first_principles_prompt(state))
        if data:
            fp = FirstPrinciplesFrame(
                surface_goal=goal,
                root_need=str(data.get("root_need") or fp.root_need),
                core_constraints=_as_list(data.get("core_constraints")) or fp.core_constraints,
                irreducible_facts=_as_list(data.get("irreducible_facts")) or fp.irreducible_facts,
                lowest_cost_path=str(data.get("lowest_cost_path") or fp.lowest_cost_path),
                do_nothing_cost=str(data.get("do_nothing_cost") or fp.do_nothing_cost),
                wrong_decision_cost=str(data.get("wrong_decision_cost") or fp.wrong_decision_cost),
            )
            used_llm = True
            summary = "（LLM）用第一性原理重定义底层需求、约束与错误成本。"
        else:
            summary = f"LLM 不可用已回退启发式。{error or ''}".strip()

    outputs: dict = {"root_need": fp.root_need}
    if error:
        outputs["llm_error"] = error
    return {"first_principles": fp, "llm_diagnostics": diag, "trace": [_step("FirstPrinciplesFrame", summary, outputs, llm_used=used_llm)]}


def rational_father_node(state: GraphState) -> dict:
    result, diag, error = _persona_review(state, persona="father")
    outputs: dict = {"persona": "father", "stance": result["review"].stance}
    if error:
        outputs["llm_error"] = error
    return {
        "father_review": result["review"],
        "llm_diagnostics": diag,
        "trace": [_step("RationalFatherReview", result["summary"], outputs, llm_used=result["used_llm"])],
    }


def emotional_mother_node(state: GraphState) -> dict:
    result, diag, error = _persona_review(state, persona="mother")
    outputs: dict = {"persona": "mother", "stance": result["review"].stance}
    if error:
        outputs["llm_error"] = error
    return {
        "mother_review": result["review"],
        "llm_diagnostics": diag,
        "trace": [_step("EmotionalMotherReview", result["summary"], outputs, llm_used=result["used_llm"])],
    }


def _persona_review(state: GraphState, persona: str) -> tuple[dict, dict, str | None]:
    goal = state["goal"]
    category = state["category"]
    risk_level = state["risk_level"]
    fallback = build_father_review(goal, category, risk_level) if persona == "father" else build_mother_review(goal, category)
    used_llm = False
    error: str | None = None
    summary = (
        "爸爸人格完成证据、预算、可逆性和最坏情况审查。"
        if persona == "father"
        else "妈妈人格完成真实需求、情绪动机和正向路径推演。"
    )

    review: PersonaReview = fallback
    diag = state.get("llm_diagnostics")
    if llm.is_available(state.get("llm_config")):
        data, diag, error = _invoke_llm(state, *_persona_prompt(state, persona))
        if data:
            review = PersonaReview(
                persona=persona,
                stance=str(data.get("stance") or fallback.stance),
                title=str(data.get("title") or fallback.title),
                bullets=_as_list(data.get("bullets")) or fallback.bullets,
                confidence=clamp(_as_float(data.get("confidence"), fallback.confidence)),
            )
            used_llm = True
            summary = f"（LLM）{'爸爸' if persona == 'father' else '妈妈'}人格生成视角。"
        else:
            summary = f"LLM 不可用已回退启发式。{error or ''}".strip()
    return {"review": review, "used_llm": used_llm, "summary": summary}, diag, error


def adversarial_review_node(state: GraphState) -> dict:
    fallback = build_adversarial_review(state["category"], state["risk_level"], state["options"])
    used_llm = False
    error: str | None = None
    summary = "假设推荐错误，找出误导证据、被忽略偏好和最坏情况，并给出缓解措施。"

    review = fallback
    diag = state.get("llm_diagnostics")
    if llm.is_available(state.get("llm_config")):
        data, diag, error = _invoke_llm(state, *_adversarial_prompt(state))
        if data:
            review = AdversarialReview(
                assumption_to_challenge=str(data.get("assumption_to_challenge") or fallback.assumption_to_challenge),
                evidence_risks=_as_list(data.get("evidence_risks")) or fallback.evidence_risks,
                overlooked_preferences=_as_list(data.get("overlooked_preferences")) or fallback.overlooked_preferences,
                worst_case=str(data.get("worst_case") or fallback.worst_case),
                mitigations=_as_list(data.get("mitigations")) or fallback.mitigations,
            )
            used_llm = True
            summary = "（LLM）反方审查生成最坏情况与缓解措施。"
        else:
            summary = f"LLM 不可用已回退启发式。{error or ''}".strip()

    outputs: dict = {"worst_case": review.worst_case, "mitigations": len(review.mitigations)}
    if error:
        outputs["llm_error"] = error
    return {
        "adversarial_review": review,
        "llm_diagnostics": diag,
        "trace": [_step("AdversarialReview", summary, outputs, llm_used=used_llm)],
    }


def synthesize_decision_node(state: GraphState) -> dict:
    category = state["category"]
    risk_level = state["risk_level"]
    default_action = choose_default_action(category, risk_level)
    final_conclusion = build_conclusion(category, risk_level, default_action)
    action_plan = build_action_plan(category, risk_level)
    overthrow_conditions = build_overthrow_conditions(category, risk_level)
    confidence = clamp(build_confidence(risk_level, category) + state.get("confidence_delta", 0.0))
    used_llm = False
    error: str | None = None
    summary = "综合爸爸风险底线、妈妈需求判断、评分矩阵和安全闸门，生成最终裁决。"

    diag = state.get("llm_diagnostics")
    if llm.is_available(state.get("llm_config")):
        data, diag, error = _invoke_llm(state, *_synthesis_prompt(state, default_action))
        if data:
            if data.get("final_conclusion"):
                final_conclusion = str(data["final_conclusion"])
            if data.get("default_action"):
                default_action = str(data["default_action"])
            if data.get("action_plan"):
                action_plan = _as_list(data["action_plan"]) or action_plan
            if data.get("overthrow_conditions"):
                overthrow_conditions = _as_list(data["overthrow_conditions"]) or overthrow_conditions
            confidence = clamp(_as_float(data.get("confidence"), confidence) + state.get("confidence_delta", 0.0))
            used_llm = True
            summary = "（LLM）综合双人格与安全闸门生成最终裁决。"
        else:
            summary = f"LLM 不可用已回退启发式。{error or ''}".strip()

    outputs: dict = {"default_action": default_action, "confidence": confidence}
    if error:
        outputs["llm_error"] = error
    return {
        "default_action": default_action,
        "final_conclusion": final_conclusion,
        "action_plan": action_plan,
        "overthrow_conditions": overthrow_conditions,
        "confidence": confidence,
        "llm_diagnostics": diag,
        "trace": [_step("SynthesizeDecision", summary, outputs, llm_used=used_llm)],
    }


# --------------------------------------------------------------------------- #
# Prompts                                                                      #
# --------------------------------------------------------------------------- #


def _context(state: GraphState) -> str:
    ctx = (
        f"决策目标：{state['goal']}\n"
        f"决策类别：{state['category']}\n"
        f"风险等级：{state['risk_level']}\n"
        f"授权模式：{state['mode']}"
    )
    cctx = state.get("clarification_context")
    if cctx:
        ctx += f"\n\n用户补充信息（人类在环回答，优先采纳）：\n{cctx}"
    return ctx


def _first_principles_prompt(state: GraphState) -> tuple[str, str]:
    system = "你是一位第一性原理分析专家。把用户的表层目标重定义为底层需求、不可变约束和错误成本。只返回 JSON 对象，不要任何解释文字。"
    user = (
        f"{_context(state)}\n\n"
        "请用第一性原理拆解，返回如下 JSON（全部用中文）：\n"
        "{\n"
        '  "root_need": "用户真正要满足的底层需求",\n'
        '  "core_constraints": ["约束1", "约束2", "约束3"],\n'
        '  "irreducible_facts": ["必须验证的关键事实1", "关键事实2"],\n'
        '  "lowest_cost_path": "更低成本或更可逆的替代路径",\n'
        '  "do_nothing_cost": "如果不做的代价",\n'
        '  "wrong_decision_cost": "如果做错的主要损失"\n'
        "}"
    )
    return system, user


def _persona_prompt(state: GraphState, persona: str) -> tuple[str, str]:
    if persona == "father":
        system = (
            "你是「爸爸人格」：理性、证据、风险逆推。你关注数据是否充分、最坏情况、可逆性、预算纪律、认知偏差和冲动。"
            "语气直接、不客气、守底线。只返回 JSON 对象。"
        )
    else:
        system = (
            "你是「妈妈人格」：感性、共情、正向推演。你关注真实需求、情绪动机、长期幸福感和可持续性。"
            "温和、体贴，但不纵容冲动。只返回 JSON 对象。"
        )
    fp = state.get("first_principles")
    fp_hint = f"\n第一性原理重定义：{fp.root_need}" if fp else ""
    user = (
        f"{_context(state)}{fp_hint}\n\n"
        "请给出你的审查视角，返回如下 JSON（中文）：\n"
        "{\n"
        '  "stance": "你的立场，例如 谨慎等待 / 禁止交易 / 只出报告 / 有条件支持",\n'
        '  "title": "一句话标题",\n'
        '  "bullets": ["关键论点1", "关键论点2", "关键论点3"],\n'
        '  "confidence": 0.0到1.0之间的置信度\n'
        "}"
    )
    return system, user


def _adversarial_prompt(state: GraphState) -> tuple[str, str]:
    selected = next((o.name for o in state["options"] if o.selected), "当前推荐方案")
    father = state.get("father_review")
    mother = state.get("mother_review")
    system = "你是反方审查者。假设当前推荐是错的，找出最坏情况、误导证据、被忽略的偏好和缓解措施。只返回 JSON 对象。"
    user = (
        f"{_context(state)}\n"
        f"当前推荐方案：{selected}\n"
        f"爸爸立场：{father.stance if father else '未知'}；妈妈立场：{mother.stance if mother else '未知'}\n\n"
        "返回如下 JSON（中文）：\n"
        "{\n"
        '  "assumption_to_challenge": "最值得质疑的核心假设",\n'
        '  "evidence_risks": ["可能误导的证据风险1", "风险2"],\n'
        '  "overlooked_preferences": ["被忽略的真实偏好1", "偏好2"],\n'
        '  "worst_case": "如果推荐错误，最坏的情况是什么",\n'
        '  "mitigations": ["缓解措施1", "缓解措施2"]\n'
        "}"
    )
    return system, user


def _synthesis_prompt(state: GraphState, default_action: str) -> tuple[str, str]:
    father = state.get("father_review")
    mother = state.get("mother_review")
    adv = state.get("adversarial_review")
    option_names = [o.name for o in state["options"]]
    system = "你是决策综合层。综合爸爸的风险底线、妈妈的需求判断、评分矩阵和安全闸门，给出专业裁决。结论先行，标注不确定性。只返回 JSON 对象。"
    user = (
        f"{_context(state)}\n"
        f"爸爸视角：{father.stance if father else ''} — {father.title if father else ''}\n"
        f"妈妈视角：{mother.stance if mother else ''} — {mother.title if mother else ''}\n"
        f"反方最坏情况：{adv.worst_case if adv else ''}\n"
        f"候选方案：{option_names}\n"
        f"安全闸门允许动作：{state['safety_gate'].allowed_action}\n\n"
        "返回如下 JSON（中文）：\n"
        "{\n"
        '  "final_conclusion": "最终结论，先给出默认决定",\n'
        '  "default_action": "建议的默认动作",\n'
        '  "confidence": 0.0到1.0之间的置信度,\n'
        '  "action_plan": ["下一步1", "下一步2", "下一步3"],\n'
        '  "overthrow_conditions": ["推翻该建议的条件1", "条件2"]\n'
        "}"
    )
    return system, user


# --------------------------------------------------------------------------- #
# Graph build & run                                                           #
# --------------------------------------------------------------------------- #


_GRAPH = None


def _build_graph():
    graph = StateGraph(GraphState)
    graph.add_node("LoadUserMemory", load_user_memory_node)
    graph.add_node("ClassifyDecision", classify_decision_node)
    graph.add_node("SelectSkills", select_skills_node)
    graph.add_node("ClarifyGoal", clarify_goal_node)
    graph.add_node("FirstPrinciplesFrame", first_principles_node)
    graph.add_node("RationalFatherReview", rational_father_node)
    graph.add_node("EmotionalMotherReview", emotional_mother_node)
    graph.add_node("CollectEvidence", collect_evidence_node)
    graph.add_node("GradeEvidence", grade_evidence_node)
    graph.add_node("BuildScoringMatrix", build_scoring_matrix_node)
    graph.add_node("AdversarialReview", adversarial_review_node)
    graph.add_node("SafetyGate", safety_gate_node)
    graph.add_node("SynthesizeDecision", synthesize_decision_node)
    graph.add_node("ProposeMemoryPatch", propose_memory_patch_node)

    graph.add_edge(START, "LoadUserMemory")
    graph.add_edge("LoadUserMemory", "ClassifyDecision")
    graph.add_edge("ClassifyDecision", "SelectSkills")
    graph.add_edge("SelectSkills", "ClarifyGoal")
    graph.add_edge("ClarifyGoal", "FirstPrinciplesFrame")
    graph.add_edge("FirstPrinciplesFrame", "RationalFatherReview")
    graph.add_edge("RationalFatherReview", "EmotionalMotherReview")
    graph.add_edge("EmotionalMotherReview", "CollectEvidence")
    graph.add_edge("CollectEvidence", "GradeEvidence")
    graph.add_edge("GradeEvidence", "BuildScoringMatrix")
    graph.add_edge("BuildScoringMatrix", "AdversarialReview")
    graph.add_edge("AdversarialReview", "SafetyGate")
    graph.add_edge("SafetyGate", "SynthesizeDecision")
    graph.add_edge("SynthesizeDecision", "ProposeMemoryPatch")
    graph.add_edge("ProposeMemoryPatch", END)
    return graph.compile()


def get_graph():
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = _build_graph()
    return _GRAPH


def run_workflow(**initial: Any) -> dict:
    """Run the decision workflow and return the final state dict."""
    cfg = initial.pop("llm_config", None)
    state: GraphState = {
        "trace": [],
        "llm_config": cfg,
        "goal": initial["goal"],
        "mode": initial["mode"],
        "created_at": initial["created_at"],
        "version": initial.get("version", 1),
        "decision_id": initial.get("decision_id"),
        "confidence_delta": initial.get("confidence_delta", 0.0),
        "category": initial["category"],
        "risk_level": initial["risk_level"],
        "clarifications": initial.get("clarifications"),
        "clarification_context": initial.get("clarification_context", ""),
        "llm_diagnostics": {
            "requested": llm.is_available(cfg),
            "enabled": bool(cfg and cfg.enabled),
            "provider": cfg.provider if cfg else None,
            "model": cfg.model if cfg else None,
            "attempts": 0,
            "successes": 0,
            "errors": [],
        },
    }
    return get_graph().invoke(state)
