import { decisions as fallbackDecisions, evidenceItems as fallbackEvidence, matrixRows as fallbackMatrixRows } from "./data.js";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

const riskLabels = {
  low: "低风险",
  medium: "中风险",
  high: "高风险"
};

const categoryLabels = {
  shopping: "购物",
  investment: "投资",
  medical: "医疗",
  form: "表单",
  travel: "旅行",
  career: "职业",
  general: "通用"
};

export async function fetchDecisions() {
  const response = await fetch(`${API_BASE}/api/decisions`);
  if (!response.ok) {
    throw new Error(`Failed to fetch decisions: ${response.status}`);
  }
  const payload = await response.json();
  return payload.map(fromApiDecision);
}

export async function createDecision(goal, mode) {
  const response = await fetch(`${API_BASE}/api/decisions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ goal, mode })
  });
  if (!response.ok) {
    throw new Error(`Failed to create decision: ${response.status}`);
  }
  return fromApiDecision(await response.json());
}

export async function recalculateReport(decisionId, fatherStrictness, motherWarmth) {
  const response = await fetch(`${API_BASE}/api/reports/${decisionId}/recalculate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ father_strictness: fatherStrictness, mother_warmth: motherWarmth })
  });
  if (!response.ok) {
    throw new Error(`Failed to recalculate report: ${response.status}`);
  }
  return fromApiReport(await response.json());
}

export async function fetchReportVersions(decisionId) {
  const response = await fetch(`${API_BASE}/api/reports/${decisionId}/versions`);
  if (!response.ok) {
    throw new Error(`Failed to fetch report versions: ${response.status}`);
  }
  const payload = await response.json();
  return payload.map(fromApiReport);
}

export async function fetchReportDiff(decisionId, fromVersion, toVersion) {
  const response = await fetch(`${API_BASE}/api/reports/${decisionId}/diff?from_version=${fromVersion}&to_version=${toVersion}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch report diff: ${response.status}`);
  }
  return fromApiDiff(await response.json());
}

export async function fetchMemoryItems() {
  const response = await fetch(`${API_BASE}/api/memory`);
  if (!response.ok) {
    throw new Error(`Failed to fetch memory items: ${response.status}`);
  }
  const payload = await response.json();
  return payload.map(fromApiMemoryItem);
}

export async function fetchMemoryPatches(status = "pending") {
  const response = await fetch(`${API_BASE}/api/memory/patches?status=${status}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch memory patches: ${response.status}`);
  }
  const payload = await response.json();
  return payload.map(fromApiMemoryPatch);
}

export async function approveMemoryPatch(patchId) {
  const response = await fetch(`${API_BASE}/api/memory/patches/${patchId}/approve`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`Failed to approve memory patch: ${response.status}`);
  }
  return fromApiMemoryPatch(await response.json());
}

export async function rejectMemoryPatch(patchId) {
  const response = await fetch(`${API_BASE}/api/memory/patches/${patchId}/reject`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`Failed to reject memory patch: ${response.status}`);
  }
  return fromApiMemoryPatch(await response.json());
}

export async function recordFinalChoice(decisionId, choice, notes) {
  const response = await fetch(`${API_BASE}/api/decisions/${decisionId}/final-choice`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ choice, notes })
  });
  if (!response.ok) {
    throw new Error(`Failed to record final choice: ${response.status}`);
  }
  return fromApiDecision(await response.json());
}

export async function submitOutcomeReview(decisionId, payload) {
  const response = await fetch(`${API_BASE}/api/decisions/${decisionId}/outcome-review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    throw new Error(`Failed to submit outcome review: ${response.status}`);
  }
  return fromApiOutcomeReview(await response.json());
}

export async function fetchOutcomeReviews(decisionId) {
  const response = await fetch(`${API_BASE}/api/decisions/${decisionId}/outcome-reviews`);
  if (!response.ok) {
    throw new Error(`Failed to fetch outcome reviews: ${response.status}`);
  }
  const payload = await response.json();
  return payload.map(fromApiOutcomeReview);
}

export function getFallbackDecisions() {
  return fallbackDecisions.map((decision, index) => ({
    ...decision,
    id: `fallback-${index}`,
    evidence: fallbackEvidence,
    matrixRows: fallbackMatrixRows,
    workflowTrace: fallbackWorkflowTrace()
  }));
}

function fromApiDecision(decision) {
  return {
    id: decision.id,
    title: stripGoalPrefix(decision.goal),
    type: categoryLabels[decision.category] ?? decision.category,
    status: statusLabel(decision.status, decision.latest_report?.safety_gate?.allowed_action),
    confidence: Math.round((decision.confidence ?? 0.74) * 100),
    risk: `${riskLabels[decision.risk_level] ?? decision.risk_level} ${categoryLabels[decision.category] ?? ""}`.trim(),
    action: decision.final_recommendation,
    userFinalChoice: decision.user_final_choice,
    finalChoiceNotes: decision.final_choice_notes,
    satisfactionScore: decision.satisfaction_score,
    regretScore: decision.regret_score,
    ...fromApiReport(decision.latest_report)
  };
}

function fromApiReport(report) {
  if (!report) {
    return {};
  }
  return {
    reportTitle: report.final_conclusion,
    version: report.version,
    createdAt: report.created_at,
    confidence: Math.round((report.confidence ?? 0.74) * 100),
    action: report.default_action,
    principle: report.first_principles?.root_need ?? "",
    father: fromPersona(report.father_review, "father"),
    mother: fromPersona(report.mother_review, "mother"),
    evidence: (report.evidence ?? []).map((item) => [
      `${item.grade} 级`,
      item.title,
      gradeClass(item.grade)
    ]),
    matrixRows: (report.options ?? []).map((option) => [
      option.name,
      String(option.scores?.真实需求 ?? option.scores?.安全性 ?? option.scores?.效率 ?? 0),
      String(option.scores?.预算压力 ?? option.scores?.风险纪律 ?? option.scores?.效率 ?? 0),
      String(option.scores?.可逆性 ?? option.scores?.后悔率 ?? option.scores?.证伪条件 ?? 0),
      String(option.total_score),
      option.selected
    ]),
    actionPlan: report.action_plan ?? [],
    memoryPatch: report.memory_patch?.proposed_update,
    memoryPatchId: report.memory_patch?.id,
    memoryPatchStatus: report.memory_patch?.status,
    safetyReason: report.safety_gate?.reason,
    blockedActions: report.safety_gate?.blocked_actions ?? [],
    workflowTrace: (report.workflow_trace ?? []).map((step) => ({
      nodeName: step.node_name,
      status: step.status,
      summary: step.summary,
      outputs: step.outputs ?? {}
    }))
  };
}

function fromApiMemoryPatch(patch) {
  return {
    id: patch.id,
    content: patch.proposed_update,
    status: patch.status,
    confidence: Math.round((patch.confidence ?? 0) * 100)
  };
}

function fromApiMemoryItem(item) {
  return {
    id: item.id,
    content: item.content,
    confidence: Math.round((item.confidence ?? 0) * 100),
    createdAt: item.created_at,
    evidenceDecisionIds: item.evidence_decision_ids ?? []
  };
}

function fromApiOutcomeReview(review) {
  return {
    id: review.id,
    decisionId: review.decision_id,
    outcomeSummary: review.outcome_summary,
    satisfactionScore: review.satisfaction_score,
    regretScore: review.regret_score,
    lessons: review.lessons ?? [],
    createdAt: review.created_at
  };
}

function fromApiDiff(diff) {
  return {
    fromVersion: diff.from_version,
    toVersion: diff.to_version,
    changes: Object.entries(diff.changes ?? {}).map(([field, value]) => ({
      field,
      from: value.from,
      to: value.to
    }))
  };
}

function fromPersona(persona, fallbackKind) {
  return {
    stance: persona?.stance ?? "待分析",
    title: persona?.title ?? "等待 Agent 生成视角",
    bullets: persona?.bullets ?? [],
    kind: persona?.persona ?? fallbackKind
  };
}

function stripGoalPrefix(goal) {
  return goal.replace(/^目标[:：]\s*/, "");
}

function statusLabel(status, allowedAction) {
  if (allowedAction === "report_only") return "只出报告";
  if (allowedAction === "require_confirmation") return "需确认";
  if (allowedAction === "auto_recommend") return "可建议";
  return status === "completed" ? "已完成" : status;
}

function gradeClass(grade) {
  if (grade === "A") return "grade-a";
  if (grade === "B") return "grade-b";
  return "grade-c";
}

function fallbackWorkflowTrace() {
  return [
    ["LoadUserMemory", "读取长期记忆"],
    ["ClassifyDecision", "识别决策类型和风险"],
    ["FirstPrinciplesFrame", "第一性原理拆解"],
    ["RationalFatherReview", "爸爸风险逆推"],
    ["EmotionalMotherReview", "妈妈正向推演"],
    ["CollectEvidence", "证据分级"],
    ["BuildScoringMatrix", "评分矩阵"],
    ["SafetyGate", "安全闸门"],
    ["SynthesizeDecision", "综合裁决"],
    ["ProposeMemoryPatch", "生成记忆补丁"]
  ].map(([nodeName, summary]) => ({
    nodeName,
    status: "completed",
    summary,
    outputs: {}
  }));
}
