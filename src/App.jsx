import { useEffect, useMemo, useState } from "react";
import {
  Brain,
  ClipboardCheck,
  Database,
  FileText,
  Gauge,
  History,
  Layers,
  MemoryStick,
  Play,
  Plus,
  GitBranch,
  ShieldCheck,
  Sparkles,
  Wrench
} from "lucide-react";
import {
  approveMemoryPatch,
  createDecision,
  fetchDecisions,
  fetchMemoryItems,
  fetchMemoryPatches,
  fetchOutcomeReviews,
  fetchReportDiff,
  fetchReportVersions,
  getFallbackDecisions,
  recalculateReport,
  recordFinalChoice,
  rejectMemoryPatch,
  submitOutcomeReview
} from "./api.js";

const runSteps = ["读取长期记忆", "第一性原理拆解", "爸爸风险逆推", "妈妈正向推演", "综合裁决"];

function NavIcon({ children }) {
  return <span className="nav-icon">{children}</span>;
}

function Sidebar({ activeDecision, onSelectDecision, decisions }) {
  return (
    <aside className="rail" aria-label="主导航">
      <div className="brand">
        <div className="brand-mark">MF</div>
        <div>
          <div className="brand-name">Mother Father</div>
          <div className="brand-subtitle">Decision Agent</div>
        </div>
      </div>

      <nav className="nav-list">
        <button className="nav-item active" type="button">
          <NavIcon><ClipboardCheck /></NavIcon>
          <span>决策</span>
        </button>
        <button className="nav-item" type="button">
          <NavIcon><MemoryStick /></NavIcon>
          <span>记忆</span>
        </button>
        <button className="nav-item" type="button">
          <NavIcon><Wrench /></NavIcon>
          <span>技能</span>
        </button>
        <button className="nav-item" type="button">
          <NavIcon><Gauge /></NavIcon>
          <span>评估</span>
        </button>
      </nav>

      <section className="rail-section">
        <div className="section-title">最近决策</div>
        <div className="decision-list">
          {decisions.map((decision, index) => (
            <button
              className={`decision-button ${index === activeDecision ? "active" : ""}`}
              key={decision.title}
              onClick={() => onSelectDecision(index)}
              type="button"
            >
              <div className="decision-title">{decision.title}</div>
              <div className="decision-meta">
                <span>{decision.type}</span>
                <span>{decision.status}</span>
              </div>
            </button>
          ))}
        </div>
      </section>

      <section className="rail-section compact">
        <div className="section-title">人格偏好</div>
        <div className="persona-meter">
          <span>爸爸严格度</span>
          <strong>高</strong>
        </div>
        <div className="persona-meter">
          <span>妈妈陪伴感</span>
          <strong>高</strong>
        </div>
      </section>
    </aside>
  );
}

function Topbar({ onNewDecision, onOpenMemory }) {
  return (
    <header className="topbar">
      <div>
        <div className="status-line"><span className="pulse" /> Agent 工作台</div>
        <h1>给一个目标，让爸爸和妈妈替你把决定做清楚</h1>
      </div>
      <div className="top-actions">
        <button className="ghost-button" type="button" onClick={onOpenMemory}>
          <span className="button-content"><Database /> 查看记忆</span>
        </button>
        <button className="primary-button" type="button" onClick={onNewDecision}>
          <span className="button-content"><Plus /> 新决策</span>
        </button>
      </div>
    </header>
  );
}

function GoalComposer({ goal, mode, onGoalChange, onModeChange, onRun }) {
  return (
    <section className="goal-composer" aria-label="目标输入">
      <div className="goal-input-wrap">
        <textarea
          rows="2"
          value={goal}
          onChange={(event) => onGoalChange(event.target.value)}
          placeholder="输入目标，例如：帮我判断是否应该买 Mac mini M4，主要用于前端开发，预算有限。"
        />
        <div className="composer-footer">
          <div className="mode-group" role="group" aria-label="决策模式">
            {[
              ["report", "报告 + 默认建议"],
              ["auto", "低风险代我决定"],
              ["safe", "高风险只出报告"]
            ].map(([value, label]) => (
              <button
                className={`mode-pill ${mode === value ? "active" : ""}`}
                data-mode={value}
                key={value}
                onClick={() => onModeChange(value)}
                type="button"
              >
                {label}
              </button>
            ))}
          </div>
          <button className="run-button" type="button" onClick={onRun}>
            <span className="button-content"><Play /> 运行决策</span>
          </button>
        </div>
      </div>
    </section>
  );
}

function RunStatus({ running }) {
  return (
    <section className="agent-run" aria-label="运行状态">
      {runSteps.map((step, index) => {
        const state = running ? (index < 3 ? "done" : index === 3 ? "active" : "") : (index < 2 ? "done" : index === 2 ? "active" : "");
        return (
          <div className={`run-step ${state}`} key={step}>
            <span /> {step}
          </div>
        );
      })}
    </section>
  );
}

function PersonaCard({ kind, persona }) {
  return (
    <section className={`persona-card ${kind}`}>
      <div className="persona-head">
        <div>
          <span className="label">{kind === "father" ? "爸爸理性视角" : "妈妈感性视角"}</span>
          <h3>{persona.title}</h3>
        </div>
        <span className="stance">{persona.stance}</span>
      </div>
      <ul>
        {persona.bullets.map((bullet) => (
          <li key={bullet}>{bullet}</li>
        ))}
      </ul>
    </section>
  );
}

function Report({
  decision,
  confidence,
  outcomeReviews,
  outcomeStatus,
  onRecordFinalChoice,
  onSubmitOutcomeReview
}) {
  const rows = decision.matrixRows ?? [];
  const actionPlan = decision.actionPlan?.length ? decision.actionPlan : [
    "记录未来 14 天每天是否遇到设备瓶颈",
    "确认可退货政策和预算上限",
    "14 天后让 Agent 复盘是否满足购买条件"
  ];

  return (
    <article className="report-main">
      <div className="report-head">
        <div>
          <div className="kicker">综合裁决</div>
          <h2>{decision.reportTitle}</h2>
        </div>
        <div className="confidence">
          <span>置信度</span>
          <strong>{confidence}%</strong>
        </div>
      </div>

      <div className="verdict-strip">
        <div>
          <span className="label">默认动作</span>
          <strong>{decision.action}</strong>
        </div>
        <div>
          <span className="label">风险等级</span>
          <strong>{decision.risk}</strong>
        </div>
        <div>
          <span className="label">人工确认</span>
          <strong>需要</strong>
        </div>
      </div>

      <div className="principles-panel">
        <div className="panel-title">第一性原理重定义</div>
        <p>{decision.principle}</p>
      </div>

      <div className="persona-grid">
        <PersonaCard kind="father" persona={decision.father} />
        <PersonaCard kind="mother" persona={decision.mother} />
      </div>

      <section className="matrix-section">
        <div className="panel-title">评分矩阵</div>
        <div className="matrix">
          <div className="matrix-row header">
            <span>方案</span><span>效率收益</span><span>预算压力</span><span>低后悔率</span><span>总分</span>
          </div>
          {rows.map(([name, efficiency, budget, regret, score, selected]) => (
            <div className={`matrix-row ${selected ? "selected" : ""}`} key={name}>
              <span>{name}</span><span>{efficiency}</span><span>{budget}</span><span>{regret}</span><strong>{score}</strong>
            </div>
          ))}
        </div>
      </section>

      <section className="action-plan">
        <div className="panel-title">下一步</div>
        <div className="checklist">
          {actionPlan.map((item, index) => (
            <label key={item}><input type="checkbox" defaultChecked={index < 2} /> {item}</label>
          ))}
        </div>
      </section>

      <OutcomeReviewPanel
        key={decision.id}
        decision={decision}
        outcomeReviews={outcomeReviews}
        outcomeStatus={outcomeStatus}
        onRecordFinalChoice={onRecordFinalChoice}
        onSubmitOutcomeReview={onSubmitOutcomeReview}
      />
    </article>
  );
}

function OutcomeReviewPanel({ decision, outcomeReviews, outcomeStatus, onRecordFinalChoice, onSubmitOutcomeReview }) {
  const [choice, setChoice] = useState(decision.userFinalChoice ?? "");
  const [choiceNotes, setChoiceNotes] = useState(decision.finalChoiceNotes ?? "");
  const [outcomeSummary, setOutcomeSummary] = useState("");
  const [satisfactionScore, setSatisfactionScore] = useState(3);
  const [regretScore, setRegretScore] = useState(3);
  const [lesson, setLesson] = useState("");

  function submitReview() {
    onSubmitOutcomeReview({
      outcome_summary: outcomeSummary || "已完成复盘，但用户未填写详细结果。",
      satisfaction_score: Number(satisfactionScore),
      regret_score: Number(regretScore),
      lessons: lesson ? [lesson] : []
    });
  }

  return (
    <section className="outcome-section">
      <div className="panel-title">最终选择与复盘</div>
      <div className="outcome-grid">
        <div className="outcome-card">
          <span className="label">最终选择</span>
          <input value={choice} onChange={(event) => setChoice(event.target.value)} placeholder="例如：等待 14 天后再买" />
          <textarea value={choiceNotes} onChange={(event) => setChoiceNotes(event.target.value)} rows="2" placeholder="记录选择理由或当时状态" />
          <button className="ghost-button full" type="button" onClick={() => onRecordFinalChoice(choice, choiceNotes)}>
            记录最终选择
          </button>
        </div>
        <div className="outcome-card">
          <span className="label">结果复盘</span>
          <textarea value={outcomeSummary} onChange={(event) => setOutcomeSummary(event.target.value)} rows="2" placeholder="结果怎样？有没有后悔？" />
          <div className="score-row">
            <label>满意度 <input type="number" min="1" max="5" value={satisfactionScore} onChange={(event) => setSatisfactionScore(event.target.value)} /></label>
            <label>后悔度 <input type="number" min="1" max="5" value={regretScore} onChange={(event) => setRegretScore(event.target.value)} /></label>
          </div>
          <input value={lesson} onChange={(event) => setLesson(event.target.value)} placeholder="沉淀一条教训" />
          <button className="primary-button full" type="button" onClick={submitReview}>
            提交复盘
          </button>
        </div>
      </div>
      <div className="outcome-history">
        <span className="label">复盘记录</span>
        {outcomeReviews.length ? (
          outcomeReviews.map((review) => (
            <p key={review.id}>{review.outcomeSummary} 满意度 {review.satisfactionScore}/5，后悔度 {review.regretScore}/5</p>
          ))
        ) : (
          <p>还没有复盘记录。</p>
        )}
        {outcomeStatus ? <em>{outcomeStatus}</em> : null}
      </div>
    </section>
  );
}

function Inspector({
  activeTab,
  onTabChange,
  father,
  mother,
  onFatherChange,
  onMotherChange,
  decision,
  versions,
  versionDiff,
  memoryItems,
  pendingMemoryPatches,
  memoryActionStatus,
  onApproveMemoryPatch,
  onRejectMemoryPatch,
  onApprovePatchById,
  onRejectPatchById
}) {
  const tabs = [
    ["personas", "人格", Brain],
    ["workflow", "流程", GitBranch],
    ["versions", "版本", Layers],
    ["evidence", "证据", FileText],
    ["memory", "记忆", History],
    ["safety", "安全", ShieldCheck]
  ];

  return (
    <aside className="inspector" aria-label="决策检查器">
      <div className="inspector-tabs" role="tablist">
        {tabs.map(([id, label, Icon]) => (
          <button
            className={`tab ${activeTab === id ? "active" : ""}`}
            data-tab={id}
            key={id}
            onClick={() => onTabChange(id)}
            type="button"
          >
            <span className="button-content"><Icon /> {label}</span>
          </button>
        ))}
      </div>

      <div className={`tab-panel ${activeTab === "personas" ? "active" : ""}`}>
        <div className="control-card">
          <div className="control-head">
            <span>爸爸严格度</span>
            <strong>{father}</strong>
          </div>
          <input type="range" min="0" max="100" value={father} onChange={(event) => onFatherChange(Number(event.target.value))} />
        </div>
        <div className="control-card">
          <div className="control-head">
            <span>妈妈关照度</span>
            <strong>{mother}</strong>
          </div>
          <input type="range" min="0" max="100" value={mother} onChange={(event) => onMotherChange(Number(event.target.value))} />
        </div>
        <div className="insight-card">
          <span className="label">分歧点</span>
          <p>爸爸认为证据不足，妈妈认可真实需求。综合建议用等待期验证，而不是压制需求或直接消费。</p>
        </div>
      </div>

      <div className={`tab-panel ${activeTab === "workflow" ? "active" : ""}`}>
        <div className="workflow-list">
          {(decision.workflowTrace ?? []).map((step, index) => (
            <div className="workflow-item" key={`${step.nodeName}-${index}`}>
              <div className="workflow-index">{index + 1}</div>
              <div>
                <div className="workflow-title">
                  <strong>{step.nodeName}</strong>
                  <span>{step.status === "completed" ? "完成" : step.status}</span>
                </div>
                <p>{step.summary}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className={`tab-panel ${activeTab === "versions" ? "active" : ""}`}>
        <div className="version-list">
          {(versions.length ? versions : [{ version: decision.version ?? 1, confidence: decision.confidence, createdAt: decision.createdAt }]).map((version) => (
            <div className="version-item" key={version.version}>
              <div>
                <strong>版本 {version.version}</strong>
                <span>{version.createdAt ? new Date(version.createdAt).toLocaleString("zh-CN") : "当前报告"}</span>
              </div>
              <em>{version.confidence}%</em>
            </div>
          ))}
        </div>
        <div className="diff-card">
          <span className="label">版本差异</span>
          {versionDiff?.changes?.length ? (
            <div className="diff-list">
              {versionDiff.changes.map((change) => (
                <div className="diff-item" key={change.field}>
                  <strong>{fieldLabel(change.field)}</strong>
                  <span>{String(change.from)} → {String(change.to)}</span>
                </div>
              ))}
            </div>
          ) : (
            <p>暂无可对比变化。调整爸爸严格度或妈妈关照度后会生成新版本。</p>
          )}
        </div>
      </div>

      <div className={`tab-panel ${activeTab === "evidence" ? "active" : ""}`}>
        {(decision.evidence ?? []).map(([grade, text, className]) => (
          <div className={`source-item ${className}`} key={grade}>
            <strong>{grade}</strong>
            <span>{text}</span>
          </div>
        ))}
      </div>

      <div className={`tab-panel ${activeTab === "memory" ? "active" : ""}`}>
        <div className="memory-item">
          <span>待审批记忆补丁</span>
          <p>{decision.memoryPatch ?? "用户经常高估新设备使用频率，未来需提高“实际使用频率”权重。"}</p>
          <div className="memory-actions">
            <button
              className="ghost-button"
              disabled={!decision.memoryPatchId || decision.memoryPatchStatus !== "pending"}
              onClick={onApproveMemoryPatch}
              type="button"
            >
              批准
            </button>
            <button
              className="ghost-button"
              disabled={!decision.memoryPatchId || decision.memoryPatchStatus !== "pending"}
              onClick={onRejectMemoryPatch}
              type="button"
            >
              拒绝
            </button>
          </div>
          <em className="memory-status">{memoryActionStatus || `状态：${decision.memoryPatchStatus ?? "pending"}`}</em>
        </div>
        <div className="memory-item">
          <span>长期记忆</span>
          {memoryItems.length ? (
            <div className="memory-list">
              {memoryItems.slice(0, 4).map((item) => (
                <p key={item.id}>{item.content}</p>
              ))}
            </div>
          ) : (
            <p>还没有批准写入的长期记忆。</p>
          )}
        </div>
        <div className="memory-item">
          <span>待审批队列</span>
          {pendingMemoryPatches.length ? (
            <div className="memory-list">
              {pendingMemoryPatches.slice(0, 4).map((patch) => (
                <div className="pending-patch" key={patch.id}>
                  <p>{patch.content}</p>
                  <div className="memory-actions">
                    <button className="ghost-button" type="button" onClick={() => onApprovePatchById(patch.id)}>批准</button>
                    <button className="ghost-button" type="button" onClick={() => onRejectPatchById(patch.id)}>拒绝</button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p>暂无待审批补丁。</p>
          )}
        </div>
      </div>

      <div className={`tab-panel ${activeTab === "safety" ? "active" : ""}`}>
        <div className="safety-status">
          <strong>需要人工确认</strong>
          <p>{decision.safetyReason ?? "这是一笔中风险消费，Agent 可以给默认建议，但不能自动下单。"}</p>
        </div>
        <div className="blocked-list">
          <span>禁止动作</span>
          {(decision.blockedActions?.length ? decision.blockedActions : ["自动购买", "忽略预算上限", "编造商品评价"]).map((action) => (
            <div key={action}>{action}</div>
          ))}
        </div>
      </div>
    </aside>
  );
}

function fieldLabel(field) {
  const labels = {
    final_conclusion: "最终结论",
    default_action: "默认动作",
    confidence: "置信度",
    safety_allowed_action: "安全动作",
    blocked_actions: "禁止动作"
  };
  return labels[field] ?? field;
}

export function App() {
  const [decisions, setDecisions] = useState(() => getFallbackDecisions());
  const [activeDecision, setActiveDecision] = useState(0);
  const [activeTab, setActiveTab] = useState("personas");
  const [mode, setMode] = useState("report");
  const [goal, setGoal] = useState(`目标：${decisions[0].title}`);
  const [father, setFather] = useState(82);
  const [mother, setMother] = useState(76);
  const [running, setRunning] = useState(false);
  const [draftDecision, setDraftDecision] = useState(null);
  const [apiStatus, setApiStatus] = useState("连接后端中");
  const [reportVersions, setReportVersions] = useState([]);
  const [reportDiff, setReportDiff] = useState(null);
  const [memoryItems, setMemoryItems] = useState([]);
  const [pendingMemoryPatches, setPendingMemoryPatches] = useState([]);
  const [memoryActionStatus, setMemoryActionStatus] = useState("");
  const [outcomeReviews, setOutcomeReviews] = useState([]);
  const [outcomeStatus, setOutcomeStatus] = useState("");

  useEffect(() => {
    let cancelled = false;
    fetchDecisions()
      .then((items) => {
        if (cancelled || !items.length) return;
        setDecisions(items);
        setActiveDecision(0);
        setGoal(`目标：${items[0].title}`);
        setApiStatus("后端已连接");
      })
      .catch(() => {
        if (cancelled) return;
        setDecisions(getFallbackDecisions());
        setApiStatus("使用本地样例");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    refreshMemoryItems();
    refreshPendingMemoryPatches();
  }, []);

  const selectedDecision = draftDecision ?? decisions[activeDecision];
  const confidence = useMemo(() => {
    if (draftDecision) {
      return Math.min(Math.round(father * 0.45 + mother * 0.35 + 15), 96);
    }
    return selectedDecision.confidence;
  }, [draftDecision, father, mother, selectedDecision.confidence]);

  function selectDecision(index) {
    setActiveDecision(index);
    setDraftDecision(null);
    setMemoryActionStatus("");
    setOutcomeStatus("");
    setGoal(`目标：${decisions[index].title}`);
  }

  useEffect(() => {
    let cancelled = false;
    if (!selectedDecision?.id || String(selectedDecision.id).startsWith("fallback") || selectedDecision.id === "draft") {
      setReportVersions([]);
      setReportDiff(null);
      return;
    }
    fetchReportVersions(selectedDecision.id)
      .then(async (versions) => {
        if (cancelled) return;
        setReportVersions(versions);
        if (versions.length >= 2) {
          const first = versions[versions.length - 2].version;
          const second = versions[versions.length - 1].version;
          const diff = await fetchReportDiff(selectedDecision.id, first, second);
          if (!cancelled) setReportDiff(diff);
        } else {
          setReportDiff(null);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setReportVersions([]);
          setReportDiff(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [selectedDecision?.id, selectedDecision?.version]);

  useEffect(() => {
    let cancelled = false;
    if (!selectedDecision?.id || String(selectedDecision.id).startsWith("fallback") || selectedDecision.id === "draft") {
      setOutcomeReviews([]);
      return;
    }
    fetchOutcomeReviews(selectedDecision.id)
      .then((reviews) => {
        if (!cancelled) setOutcomeReviews(reviews);
      })
      .catch(() => {
        if (!cancelled) setOutcomeReviews([]);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedDecision?.id]);

  function createNewDecision() {
    setGoal("");
    setDraftDecision(null);
    setMemoryActionStatus("");
    setOutcomeStatus("");
    window.requestAnimationFrame(() => {
      document.querySelector("textarea")?.focus();
    });
  }

  async function runDecision() {
    const cleanGoal = goal.trim();
    if (!cleanGoal) return;
    setRunning(true);
    try {
      const created = await createDecision(cleanGoal, mode);
      setDecisions((items) => [created, ...items]);
      setActiveDecision(0);
      setDraftDecision(null);
      setGoal(`目标：${created.title}`);
      setApiStatus("后端已连接");
    } catch {
      setDraftDecision({
        id: "draft",
        title: cleanGoal.replace(/^目标：?/, ""),
        type: "新目标",
        status: "草稿",
        confidence: 74,
        risk: mode === "safe" ? "高风险保护模式" : "待确认",
        action: mode === "auto" ? "先验证关键假设，再低风险代办" : "先验证关键假设",
        reportTitle: "已生成新的双人格决策报告草稿",
        principle:
          "Agent 已把你的目标重定义为底层需求，并准备用爸爸视角审查风险、妈妈视角理解真实动机，最后生成可交互的专业决策报告。",
        father: {
          stance: "等待证据",
          title: "先补齐会改变结论的关键事实",
          bullets: ["确认这件事的预算、可逆性和最坏结果。", "找出哪些假设一旦错误会导致明显后悔。", "在证据不足时，默认缩小行动规模或延迟。"]
        },
        mother: {
          stance: "理解需求",
          title: "先确认你真正想满足的需求",
          bullets: ["区分真实需要、短期情绪和外界刺激。", "保留让自己更舒服的正向路径。", "用温和的执行方式降低压力和后悔概率。"]
        },
        evidence: getFallbackDecisions()[0].evidence,
        matrixRows: getFallbackDecisions()[0].matrixRows,
        workflowTrace: getFallbackDecisions()[0].workflowTrace
      });
      setApiStatus("使用本地样例");
    } finally {
      window.setTimeout(() => setRunning(false), 500);
    }
  }

  async function updatePersona(nextFather, nextMother) {
    setFather(nextFather);
    setMother(nextMother);
    if (!selectedDecision.id || String(selectedDecision.id).startsWith("fallback") || selectedDecision.id === "draft") {
      return;
    }
    try {
      const report = await recalculateReport(selectedDecision.id, nextFather, nextMother);
      setDecisions((items) => items.map((item) => (
        item.id === selectedDecision.id
          ? { ...item, ...report, confidence: report.confidence }
          : item
      )));
    } catch {
      setApiStatus("使用本地样例");
    }
  }

  async function refreshMemoryItems() {
    try {
      const items = await fetchMemoryItems();
      setMemoryItems(items);
    } catch {
      setMemoryItems([]);
    }
  }

  async function refreshPendingMemoryPatches() {
    try {
      const patches = await fetchMemoryPatches("pending");
      setPendingMemoryPatches(patches);
    } catch {
      setPendingMemoryPatches([]);
    }
  }

  async function applyMemoryPatch(action) {
    if (!selectedDecision.memoryPatchId) return;
    await applyMemoryPatchById(selectedDecision.memoryPatchId, action, selectedDecision.id);
  }

  async function applyMemoryPatchById(patchId, action, decisionId = null) {
    try {
      const patch = action === "approve"
        ? await approveMemoryPatch(patchId)
        : await rejectMemoryPatch(patchId);
      setDecisions((items) => items.map((item) => (
        item.id === (decisionId ?? selectedDecision.id)
          ? { ...item, memoryPatchStatus: patch.status }
          : item
      )));
      setMemoryActionStatus(action === "approve" ? "状态：已批准并写入长期记忆" : "状态：已拒绝");
      await refreshMemoryItems();
      await refreshPendingMemoryPatches();
    } catch {
      setMemoryActionStatus("状态：操作失败，请稍后重试");
    }
  }

  async function handleRecordFinalChoice(choice, notes) {
    if (!choice.trim() || !selectedDecision.id || String(selectedDecision.id).startsWith("fallback") || selectedDecision.id === "draft") {
      setOutcomeStatus("请先选择一个后端决策，并填写最终选择。");
      return;
    }
    try {
      const updated = await recordFinalChoice(selectedDecision.id, choice, notes);
      setDecisions((items) => items.map((item) => (
        item.id === selectedDecision.id ? { ...item, ...updated } : item
      )));
      setOutcomeStatus("最终选择已记录。");
    } catch {
      setOutcomeStatus("最终选择记录失败，请稍后重试。");
    }
  }

  async function handleSubmitOutcomeReview(payload) {
    if (!selectedDecision.id || String(selectedDecision.id).startsWith("fallback") || selectedDecision.id === "draft") {
      setOutcomeStatus("请先选择一个后端决策再复盘。");
      return;
    }
    try {
      const review = await submitOutcomeReview(selectedDecision.id, payload);
      setOutcomeReviews((items) => [review, ...items]);
      setOutcomeStatus("复盘已保存，并生成新的待审批记忆补丁。");
      await refreshPendingMemoryPatches();
      setActiveTab("memory");
    } catch {
      setOutcomeStatus("复盘提交失败，请稍后重试。");
    }
  }

  return (
    <div className="shell">
      <Sidebar activeDecision={activeDecision} decisions={decisions} onSelectDecision={selectDecision} />
      <main className="workspace">
        <Topbar onNewDecision={createNewDecision} onOpenMemory={() => setActiveTab("memory")} />
        <div className="api-status"><Sparkles /> {apiStatus}</div>
        <GoalComposer goal={goal} mode={mode} onGoalChange={setGoal} onModeChange={setMode} onRun={runDecision} />
        <RunStatus running={running} />
        <section className="report-layout">
          <Report
            decision={selectedDecision}
            confidence={confidence}
            outcomeReviews={outcomeReviews}
            outcomeStatus={outcomeStatus}
            onRecordFinalChoice={handleRecordFinalChoice}
            onSubmitOutcomeReview={handleSubmitOutcomeReview}
          />
          <Inspector
            activeTab={activeTab}
            onTabChange={setActiveTab}
            father={father}
            mother={mother}
            onFatherChange={(value) => updatePersona(value, mother)}
            onMotherChange={(value) => updatePersona(father, value)}
            decision={selectedDecision}
            versions={reportVersions}
            versionDiff={reportDiff}
            memoryItems={memoryItems}
            pendingMemoryPatches={pendingMemoryPatches}
            memoryActionStatus={memoryActionStatus}
            onApproveMemoryPatch={() => applyMemoryPatch("approve")}
            onRejectMemoryPatch={() => applyMemoryPatch("reject")}
            onApprovePatchById={(patchId) => applyMemoryPatchById(patchId, "approve")}
            onRejectPatchById={(patchId) => applyMemoryPatchById(patchId, "reject")}
          />
        </section>
      </main>
    </div>
  );
}
