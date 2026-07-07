const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

const LLM_STORAGE_KEY = "mf_llm_config";

export const DEFAULT_LLM_CONFIG = {
  provider: "deepseek",
  api_key: "",
  base_url: "https://api.deepseek.com",
  model: "deepseek-chat",
  temperature: 0.5
};

export function loadLLMConfig() {
  try {
    const raw = localStorage.getItem(LLM_STORAGE_KEY);
    if (!raw) return { ...DEFAULT_LLM_CONFIG };
    // Migrate older saves that may carry a stale `enabled` flag.
    const parsed = JSON.parse(raw);
    delete parsed.enabled;
    return { ...DEFAULT_LLM_CONFIG, ...parsed };
  } catch {
    return { ...DEFAULT_LLM_CONFIG };
  }
}

export function saveLLMConfig(config) {
  try {
    const { enabled: _omit, ...rest } = config;
    localStorage.setItem(LLM_STORAGE_KEY, JSON.stringify(rest));
  } catch {
    /* ignore quota / privacy-mode errors */
  }
}

export function llmConfigForRequest(config) {
  if (config?.api_key && config.base_url && config.model) {
    return {
      enabled: true,
      provider: config.provider || "deepseek",
      api_key: config.api_key,
      base_url: config.base_url,
      model: config.model,
      temperature: Number(config.temperature) || 0.5
    };
  }
  return null;
}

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

export async function deleteDecision(decisionId) {
  const response = await fetch(`${API_BASE}/api/decisions/${decisionId}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(`Failed to delete decision: ${response.status}`);
  }
  return response.json();
}

export async function createDecision(goal, mode, llmConfig) {
  const body: any = { goal, mode };
  const cfg = llmConfigForRequest(llmConfig);
  if (cfg) body.llm_config = cfg;
  const response = await fetch(`${API_BASE}/api/decisions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!response.ok) {
    throw new Error(`Failed to create decision: ${response.status}`);
  }
  return fromApiDecision(await response.json());
}

export async function recalculateReport(decisionId, fatherStrictness, motherWarmth, llmConfig) {
  const body: any = { father_strictness: fatherStrictness, mother_warmth: motherWarmth };
  const cfg = llmConfigForRequest(llmConfig);
  if (cfg) body.llm_config = cfg;
  const response = await fetch(`${API_BASE}/api/reports/${decisionId}/recalculate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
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

export async function submitClarifications(decisionId, answers, llmConfig) {
  const body: any = {
    answers: answers.map((a) => ({ id: a.id, selected_key: a.selectedKey, user_text: a.userText || null }))
  };
  const cfg = llmConfigForRequest(llmConfig);
  if (cfg) body.llm_config = cfg;
  const response = await fetch(`${API_BASE}/api/decisions/${decisionId}/clarifications`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body)
  });
  if (!response.ok) {
    throw new Error(`Failed to submit clarifications: ${response.status}`);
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

export async function fetchSkills() {
  const response = await fetch(`${API_BASE}/api/skills`);
  if (!response.ok) {
    throw new Error(`Failed to fetch skills: ${response.status}`);
  }
  return response.json();
}

export async function runEvalReport() {
  const response = await fetch(`${API_BASE}/api/evals/run`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`Failed to run evals: ${response.status}`);
  }
  return response.json();
}

export async function fetchEvalCases() {
  const response = await fetch(`${API_BASE}/api/evals/cases`);
  if (!response.ok) {
    throw new Error(`Failed to fetch eval cases: ${response.status}`);
  }
  return response.json();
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
    adversarial: report.adversarial_review
      ? {
          assumption: report.adversarial_review.assumption_to_challenge ?? "",
          evidenceRisks: report.adversarial_review.evidence_risks ?? [],
          overlooked: report.adversarial_review.overlooked_preferences ?? [],
          worstCase: report.adversarial_review.worst_case ?? "",
          mitigations: report.adversarial_review.mitigations ?? []
        }
      : null,
    skills: (report.skills ?? []).map((skill) => ({ id: skill.id, name: skill.name })),
    llmStatus: report.llm_status
      ? {
          requested: report.llm_status.requested,
          enabled: report.llm_status.enabled,
          model: report.llm_status.model,
          attempts: report.llm_status.attempts,
          successes: report.llm_status.successes,
          connected: report.llm_status.connected,
          fellBack: report.llm_status.fell_back,
          lastError: report.llm_status.last_error
        }
      : null,
    clarifications: (report.clarifications ?? []).map((c) => {
      const options = (c.options ?? []).map((o) => ({ key: o.key, label: o.label, isUserInput: o.is_user_input }));
      const selected = c.selected_key;
      let answerLabel = "";
      if (c.answered) {
        answerLabel = selected === "D" ? (c.user_text || "") : (options.find((o) => o.key === selected)?.label || "");
      }
      return {
        id: c.id,
        nodeName: c.node_name,
        question: c.question,
        options,
        selectedKey: selected,
        userText: c.user_text,
        answered: c.answered,
        answerLabel
      };
    }),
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
    changes: Object.entries(diff.changes ?? {}).map(([field, value]: [string, any]) => ({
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
