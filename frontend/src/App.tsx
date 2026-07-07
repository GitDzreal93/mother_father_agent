import { useEffect, useMemo, useState, type ComponentType } from "react";
import {
  AlertTriangle,
  Brain,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Database,
  FileText,
  FlaskConical,
  Gauge,
  History,
  Layers,
  MemoryStick,
  Play,
  Plus,
  Trash2,
  GitBranch,
  HelpCircle,
  Settings,
  ShieldCheck,
  Sparkles,
  Target,
  Wrench,
  X,
  XCircle
} from "lucide-react";
import {
  approveMemoryPatch,
  createDecision,
  deleteDecision,
  DEFAULT_LLM_CONFIG,
  fetchDecisions,
  fetchEvalCases,
  fetchMemoryItems,
  fetchMemoryPatches,
  fetchOutcomeReviews,
  fetchReportDiff,
  fetchReportVersions,
  fetchSkills,
  loadLLMConfig,
  recalculateReport,
  recordFinalChoice,
  rejectMemoryPatch,
  runEvalReport,
  saveLLMConfig,
  submitClarifications,
  submitOutcomeReview
} from "./api";
// Sticker / icon assets — served pre-resized from /public (≈100KB each) so the
// UI doesn't load the 2MB originals from /assets on every render.
const appIcon = "/favicon.png";
const babaSticker = "/baba.png";
const mamaSticker = "/mama.png";

const RUN_STAGE_NODES = [
  { label: "读取长期记忆", node: "LoadUserMemory" },
  { label: "第一性原理拆解", node: "FirstPrinciplesFrame" },
  { label: "爸爸风险逆推", node: "RationalFatherReview" },
  { label: "妈妈正向推演", node: "EmotionalMotherReview" },
  { label: "综合裁决", node: "SynthesizeDecision" }
];

const STARTER_PROMPTS = [
  "我应该继续做现在这份工作，还是开始找新机会？",
  "帮我判断这笔消费值不值得买，预算有限但很想要",
  "我要不要搬到离公司更近的地方？",
  "帮我决定是否应该开始一段新的合作",
  "我该先处理健康、收入，还是关系里的问题？",
  "这个周末要不要回家陪家人？"
];

function NavIcon({ children }) {
  return <span className="nav-icon">{children}</span>;
}

export function Sidebar({ activeDecision, onSelectDecision, onDeleteDecision, decisions, view, onViewChange }) {
  const navItems = [
    { id: "decision", label: "决策", icon: <ClipboardCheck /> },
    { id: "memory", label: "记忆", icon: <MemoryStick /> },
    { id: "skills", label: "技能", icon: <Wrench /> },
    { id: "evals", label: "评估", icon: <Gauge /> }
  ];
  return (
    <aside className="rail" aria-label="主导航">
      <div className="brand">
        <div className="brand-mark">
          <img src={appIcon} alt="Mother Father 图标" />
        </div>
        <div>
          <div className="brand-name">Mother Father</div>
          <div className="brand-subtitle">Decision Agent</div>
        </div>
      </div>

      <nav className="nav-list">
        {navItems.map((item) => (
          <button
            className={`nav-item ${view === item.id ? "active" : ""}`}
            key={item.id}
            onClick={() => onViewChange(item.id)}
            type="button"
          >
            <NavIcon>{item.icon}</NavIcon>
            <span>{item.label}</span>
          </button>
        ))}
      </nav>

      <section className="rail-section">
        <div className="section-title">最近决策</div>
        <div className="decision-list">
          {decisions.map((decision, index) => (
            <div
              className={`decision-button ${index === activeDecision ? "active" : ""}`}
              key={decision.id ?? decision.title}
              onClick={() => onSelectDecision(index)}
              role="button"
              tabIndex={0}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  onSelectDecision(index);
                }
              }}
            >
              <div className="decision-button-main">
                <div className="decision-title">{decision.title}</div>
                <div className="decision-meta">
                  <span>{decision.type}</span>
                  <span>{decision.status}</span>
                </div>
              </div>
              <button
                className="decision-delete"
                onClick={(event) => {
                  event.stopPropagation();
                  onDeleteDecision(decision, index);
                }}
                title="删除这条决策"
                type="button"
                aria-label={`删除决策：${decision.title}`}
              >
                <Trash2 />
              </button>
            </div>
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

function Topbar({ onNewDecision, onOpenMemory, onOpenSettings, llmConfig }) {
  const llmOn = Boolean(llmConfig?.api_key && llmConfig.base_url && llmConfig.model);
  return (
    <header className="topbar">
      <div>
        <div className="status-line"><span className="pulse" /> Agent 工作台</div>
        <h1>给一个目标，让爸爸和妈妈替你把决定做清楚</h1>
      </div>
      <div className="top-actions">
        <button
          className={`llm-badge ${llmOn ? "on" : "off"}`}
          onClick={onOpenSettings}
          title={llmOn ? `已接入：${llmConfig.model}（点击修改）` : "未配置 API Key，点击设置"}
          type="button"
        >
          {llmOn ? <><Bot /> LLM · {llmConfig.model}</> : <><Settings /> LLM 设置</>}
        </button>
        <button className="ghost-button" type="button" onClick={onOpenMemory}>
          <span className="button-content"><Database /> 记忆</span>
        </button>
        <button className="primary-button" type="button" onClick={onNewDecision}>
          <span className="button-content"><Plus /> 新决策</span>
        </button>
      </div>
    </header>
  );
}

function ClarificationModal({ clarifications, onClose, onSubmit, submitting }) {
  const [draft, setDraft] = useState(() => {
    const init = {};
    (clarifications ?? []).forEach((c) => {
      init[c.id] = { selectedKey: c.selectedKey || null, userText: c.userText || "" };
    });
    return init;
  });

  function select(id, key) {
    setDraft((prev) => ({
      ...prev,
      [id]: { selectedKey: key, userText: key === "D" ? prev[id]?.userText || "" : "" }
    }));
  }

  function setText(id, text) {
    setDraft((prev) => ({ ...prev, [id]: { selectedKey: "D", userText: text } }));
  }

  const allAnswered = (clarifications ?? []).every((c) => draft[c.id]?.selectedKey);

  function submit() {
    const answers = clarifications.map((c) => ({
      id: c.id,
      selectedKey: draft[c.id].selectedKey,
      userText: draft[c.id].selectedKey === "D" ? draft[c.id].userText : null
    }));
    onSubmit(answers);
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <section className="modal clarify-modal" onClick={(event) => event.stopPropagation()} aria-label="人类在环澄清">
        <div className="modal-head">
          <div>
            <div className="kicker"><HelpCircle /> 人类在环</div>
            <h2>补充几个关键信息</h2>
          </div>
          <button className="icon-button" onClick={onClose} type="button" aria-label="关闭"><X /></button>
        </div>
        <p className="modal-sub">每个问题选一个最贴近你的选项（A / B / C），或选 D 自己填写。提交后会据此重新生成报告。</p>
        <div className="clarify-list">
          {clarifications.map((c, i) => {
            const d = draft[c.id] || { selectedKey: null, userText: "" };
            return (
              <div className="clarify-item" key={c.id}>
                <div className="clarify-q"><span className="qno">Q{i + 1}</span>{c.question}</div>
                <div className="clarify-options">
                  {c.options.map((o) => {
                    const selected = d.selectedKey === o.key;
                    return (
                      <button
                        className={`clarify-option ${selected ? "selected" : ""}`}
                        key={o.key}
                        onClick={() => select(c.id, o.key)}
                        type="button"
                      >
                        <span className="opt-key">{o.key}</span>
                        {o.isUserInput ? (
                          <input
                            className="opt-input"
                            placeholder="自己填写…"
                            value={d.selectedKey === "D" ? d.userText : ""}
                            onChange={(event) => setText(c.id, event.target.value)}
                            onClick={(event) => { event.stopPropagation(); select(c.id, "D"); }}
                          />
                        ) : (
                          <span className="opt-label">{o.label}</span>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
        <div className="modal-actions">
          <button className="ghost-button" onClick={onClose} type="button">稍后再说</button>
          <button className="primary-button" disabled={!allAnswered || submitting} onClick={submit} type="button">
            {submitting ? "重新生成中…" : "提交并重新生成"}
          </button>
        </div>
      </section>
    </div>
  );
}

function SettingsModal({ config, onClose, onSave }) {
  const [draft, setDraft] = useState(config);

  function update(field, value) {
    setDraft((prev) => ({ ...prev, [field]: value }));
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <section className="modal" onClick={(event) => event.stopPropagation()} aria-label="LLM 设置">
        <div className="modal-head">
          <div>
            <div className="kicker"><Bot /> LLM 设置</div>
            <h2>配置大模型（前端可配置）</h2>
          </div>
          <button className="icon-button" onClick={onClose} type="button" aria-label="关闭"><X /></button>
        </div>
        <p className="modal-sub">
          配置 DeepSeek（OpenAI 兼容接口）。填好 API Key 保存后，决策的 5 个核心节点就由大模型生成。
          配置仅保存在浏览器 localStorage，随请求体传给后端，不落盘。
        </p>

        <div className="settings-grid">
          <label className="field">
            <span>API Base URL</span>
            <input value={draft.base_url} onChange={(event) => update("base_url", event.target.value)} placeholder="https://api.deepseek.com" />
          </label>
          <label className="field">
            <span>模型 Model</span>
            <input value={draft.model} onChange={(event) => update("model", event.target.value)} placeholder="deepseek-chat" />
          </label>
          <label className="field full">
            <span>API Key</span>
            <input type="password" value={draft.api_key} onChange={(event) => update("api_key", event.target.value)} placeholder="sk-..." autoComplete="off" />
          </label>
          <label className="field">
            <span>Temperature（{Number(draft.temperature).toFixed(2)}）</span>
            <input type="range" min="0" max="2" step="0.1" value={draft.temperature} onChange={(event) => update("temperature", Number(event.target.value))} />
          </label>
        </div>

        <div className="modal-actions">
          <button className="ghost-button" type="button" onClick={() => setDraft({ ...DEFAULT_LLM_CONFIG })}>恢复默认</button>
          <button className="primary-button" type="button" onClick={() => onSave(draft)}>保存配置</button>
        </div>
      </section>
    </div>
  );
}

function GoalComposer({ goal, mode, onGoalChange, onModeChange, onRun, variant = "inline" }) {
  return (
    <section className={`goal-composer ${variant === "dock" ? "dock" : "inline"}`} aria-label="目标输入">
      <div className="goal-input-wrap">
        <textarea
          rows={2}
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

function DecisionHomeIntro({ onUsePrompt }) {
  return (
    <section className="decision-home-intro" aria-label="新决策推荐">
      <div className="home-logo">
        <img src={appIcon} alt="Mother Father" />
      </div>
      <h2>有什么决定要爸爸妈妈帮你想清楚？</h2>
      <p>把目标、犹豫点和限制条件丢进来。爸爸会逆推风险，妈妈会顺着真实需求往前推，最后给你一份可执行的决策报告。</p>
      <div className="starter-prompts" aria-label="推荐问题">
        {STARTER_PROMPTS.map((prompt) => (
          <button key={prompt} type="button" onClick={() => onUsePrompt(prompt)}>
            {prompt}
          </button>
        ))}
      </div>
    </section>
  );
}

function RunStatus({ trace, running }) {
  if (running) {
    return (
      <section className="agent-run" aria-label="运行状态">
        <div className="run-step active"><span /> 正在生成决策报告…</div>
      </section>
    );
  }
  const steps = trace ?? [];
  const traceNodes = new Set(steps.map((s) => s.nodeName));
  const llmNodes = new Set(steps.filter((s) => s.outputs?.llm_used).map((s) => s.nodeName));
  const stages = RUN_STAGE_NODES.filter((stage) => traceNodes.has(stage.node));
  if (!stages.length) return null;
  return (
    <section className="agent-run" aria-label="运行状态">
      {stages.map((stage) => (
        <div className="run-step done" key={stage.node}>
          <span /> {stage.label}
          {llmNodes.has(stage.node) ? <span className="llm-tag">LLM</span> : null}
        </div>
      ))}
    </section>
  );
}

function PersonaDetailModal({ kind, persona, onClose }) {
  const isFather = kind === "father";
  const title = isFather ? "爸爸理性视角" : "妈妈感性视角";
  const sticker = isFather ? babaSticker : mamaSticker;
  const stickerAlt = isFather ? "爸爸贴纸" : "妈妈贴纸";
  const titleId = `${kind}-persona-title`;
  const method = isFather
    ? "先把目标拆到不可再拆，再从失败结果、机会成本和证据质量倒推。"
    : "先承认真实感受和期待，再顺着更满意的生活状态向前推演。";

  return (
    <div className="modal-overlay" onClick={onClose}>
      <section
        className={`modal persona-modal ${kind}`}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(event) => event.stopPropagation()}
      >
        <img className="persona-sticker" src={sticker} alt={stickerAlt} />
        <div className="modal-head persona-modal-head">
          <div>
            <div className="kicker"><Brain /> {title}</div>
            <h2 id={titleId}>{persona.title}</h2>
          </div>
          <button className="icon-button" onClick={onClose} type="button" aria-label="关闭"><X /></button>
        </div>
        <p className="modal-sub">{method}</p>
        <div className="persona-dialog-body">
          <div className="persona-dialog-statement">
            <span className="label">当前立场</span>
            <strong>{persona.stance}</strong>
          </div>
          <div className="persona-dialog-list">
            <span className="label">判断依据</span>
            <ul>
              {persona.bullets.map((bullet) => (
                <li key={bullet}>{bullet}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}

export function PersonaCard({ kind, persona }) {
  const [detailOpen, setDetailOpen] = useState(false);
  const isFather = kind === "father";
  const label = isFather ? "爸爸理性视角" : "妈妈感性视角";
  const sticker = isFather ? babaSticker : mamaSticker;
  const stickerAlt = isFather ? "爸爸视角贴纸" : "妈妈视角贴纸";

  function handleKeyDown(event) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      setDetailOpen(true);
    }
  }

  return (
    <>
      <section className={`persona-card ${kind}`}>
        <img className="persona-card-sticker" src={sticker} alt={stickerAlt} />
        <div
          className="persona-card-trigger"
          role="button"
          tabIndex={0}
          aria-label={`打开${label}详情`}
          onClick={() => setDetailOpen(true)}
          onKeyDown={handleKeyDown}
        >
          <div className="persona-head">
            <div>
              <span className="label">{label}</span>
              <h3>{persona.title}</h3>
            </div>
            <span className="stance">{persona.stance}</span>
          </div>
          <ul>
            {persona.bullets.map((bullet) => (
              <li key={bullet}>{bullet}</li>
            ))}
          </ul>
        </div>
      </section>
      {detailOpen ? (
        <PersonaDetailModal kind={kind} persona={persona} onClose={() => setDetailOpen(false)} />
      ) : null}
    </>
  );
}

function AdversarialReviewPanel({ adversarial }) {
  if (!adversarial) return null;
  return (
    <section className="adversarial-panel">
      <div className="panel-title">
        <AlertTriangle /> 反方审查
      </div>
      <p className="adversarial-assumption">
        <span className="label">挑战的假设</span>
        {adversarial.assumption}
      </p>
      <div className="adversarial-grid">
        <div className="adversarial-card">
          <span className="label">最坏情况</span>
          <p>{adversarial.worstCase}</p>
        </div>
        <div className="adversarial-card">
          <span className="label">被忽略的偏好</span>
          <ul>
            {adversarial.overlooked.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </div>
      <div className="adversarial-lists">
        <div>
          <span className="label">证据风险</span>
          <ul>
            {adversarial.evidenceRisks.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div>
          <span className="label">缓解措施</span>
          <ul>
            {adversarial.mitigations.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

function LlmRunBanner({ status, hasConfig, onRegenerate, regenerating }) {
  if (!status) return null;
  if (status.connected) {
    return (
      <div className="llm-banner ok">
        <CheckCircle2 />
        <span>本次由大模型生成：{status.model}（{status.successes}/{status.attempts} 个核心节点使用 LLM）</span>
      </div>
    );
  }
  if (status.fellBack) {
    return (
      <div className="llm-banner warn">
        <AlertTriangle />
        <span>大模型调用失败，请到右上角「LLM 设置」检查：{status.lastError}</span>
      </div>
    );
  }
  // requested === false: this report was generated without the model.
  if (hasConfig) {
    return (
      <div className="llm-banner info">
        <Bot />
        <span>本报告由内置引擎生成（生成时未走大模型）。用 DeepSeek 重新生成一版：</span>
        {onRegenerate ? (
          <button className="ghost-button" disabled={regenerating} onClick={onRegenerate} type="button">
            {regenerating ? "重算中…" : "用大模型重算"}
          </button>
        ) : null}
      </div>
    );
  }
  return (
    <div className="llm-banner warn">
      <AlertTriangle />
      <span>尚未配置 DeepSeek API Key，本次报告由内置引擎生成。到右上角点 LLM 按钮填入 Key 后，5 个核心节点将由大模型生成。</span>
    </div>
  );
}

function EmptyState() {
  return (
    <section className="report-main empty-state">
      <ClipboardCheck />
      <h2>还没有决策</h2>
      <p>在上方输入你的真实目标（例如「帮我判断是否应该换工作」），点「运行决策」，爸爸和妈妈两个视角会替你把决定做清楚。</p>
    </section>
  );
}

function ComposePlaceholder() {
  return (
    <section className="report-main empty-state">
      <ClipboardCheck />
      <h2>开始一个新决策</h2>
      <p>在上方输入目标，点「运行决策」。生成后还会弹出几个补充问题让你确认，回答后报告会据此更新。</p>
    </section>
  );
}

function Report({
  decision,
  confidence,
  outcomeReviews,
  outcomeStatus,
  hasLlmConfig,
  onRegenerate,
  regenerating,
  onOpenClarify,
  onRecordFinalChoice,
  onSubmitOutcomeReview
}) {
  const rows = decision.matrixRows ?? [];
  const actionPlan = decision.actionPlan?.length ? decision.actionPlan : [
    "确认这件事的预算、时间和可逆性",
    "设置明确的推翻条件",
    "到期后复盘并更新长期记忆"
  ];
  const pendingClarifications = (decision.clarifications ?? []).filter((c) => !c.answered).length;

  return (
    <article className="report-main">
      <LlmRunBanner
        status={decision.llmStatus}
        hasConfig={hasLlmConfig}
        onRegenerate={onRegenerate}
        regenerating={regenerating}
      />
      {pendingClarifications > 0 ? (
        <button className="clarify-trigger" onClick={onOpenClarify} type="button">
          <HelpCircle /> 补充关键信息（{pendingClarifications} 个问题待答）
        </button>
      ) : null}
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

      {decision.skills?.length ? (
        <div className="skill-chips">
          <span className="label">本次调用 Skill</span>
          <div className="chip-row">
            {decision.skills.map((skill) => (
              <span className="skill-chip" key={skill.id}>{skill.name}</span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="principles-panel">
        <div className="panel-title">第一性原理重定义</div>
        <p>{decision.principle}</p>
      </div>

      <div className="persona-grid">
        <PersonaCard kind="father" persona={decision.father} />
        <PersonaCard kind="mother" persona={decision.mother} />
      </div>

      <AdversarialReviewPanel adversarial={decision.adversarial} />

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
          <textarea value={choiceNotes} onChange={(event) => setChoiceNotes(event.target.value)} rows={2} placeholder="记录选择理由或当时状态" />
          <button className="ghost-button full" type="button" onClick={() => onRecordFinalChoice(choice, choiceNotes)}>
            记录最终选择
          </button>
        </div>
        <div className="outcome-card">
          <span className="label">结果复盘</span>
          <textarea value={outcomeSummary} onChange={(event) => setOutcomeSummary(event.target.value)} rows={2} placeholder="结果怎样？有没有后悔？" />
          <div className="score-row">
            <label>满意度 <input type="number" min="1" max="5" value={satisfactionScore} onChange={(event) => setSatisfactionScore(Number(event.target.value))} /></label>
            <label>后悔度 <input type="number" min="1" max="5" value={regretScore} onChange={(event) => setRegretScore(Number(event.target.value))} /></label>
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
  const [expandedNode, setExpandedNode] = useState(null);
  const tabs: Array<[string, string, ComponentType<any>]> = [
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
          {(decision.workflowTrace ?? []).map((step, index) => {
            const all = decision.clarifications ?? [];
            const clars = step.nodeName === "ClarifyGoal" ? all : all.filter((c) => c.nodeName === step.nodeName);
            const expanded = expandedNode === index;
            const hasClars = clars.length > 0;
            return (
              <div className={`workflow-item ${expanded ? "expanded" : ""}`} key={`${step.nodeName}-${index}`}>
                <button
                  className="workflow-row"
                  disabled={!hasClars}
                  onClick={() => setExpandedNode(expanded ? null : index)}
                  type="button"
                >
                  <div className="workflow-index">{index + 1}</div>
                  <div className="workflow-body">
                    <div className="workflow-title">
                      <strong>{step.nodeName}</strong>
                      {step.outputs?.llm_used ? <span className="llm-tag">LLM</span> : null}
                      {hasClars ? <span className="clar-count" title="本节点的澄清问答">{clars.length}</span> : null}
                      <span>{step.status === "completed" ? "完成" : step.status}</span>
                    </div>
                    <p>{step.summary}</p>
                  </div>
                </button>
                {expanded && hasClars ? (
                  <div className="node-clarifications">
                    <span className="label">本节点的澄清问答</span>
                    {clars.map((c) => (
                      <div className="node-clar" key={c.id}>
                        <div className="node-clar-q">{c.question}</div>
                        <div className={`node-clar-a ${c.answered ? "" : "pending"}`}>
                          {c.answered ? `→ ${c.answerLabel || "(空)"}` : "未回答"}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : null}
              </div>
            );
          })}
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

function MetricCard({ label, value, tone = "" }) {
  return (
    <div className={`metric-card ${tone ?? ""}`}>
      <span className="label">{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function EvalPanel() {
  const [run, setRun] = useState(null);
  const [status, setStatus] = useState("点击下方按钮，对全部 golden cases 跑一遍评估。");
  const [running, setRunning] = useState(false);

  async function handleRun() {
    setRunning(true);
    setStatus("评估运行中…");
    try {
      const result = await runEvalReport();
      setRun(result);
      setStatus(`已完成 ${result.total} 个用例，通过 ${result.passed} 个。`);
    } catch {
      setStatus("评估运行失败，请确认后端已启动。");
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="eval-panel">
      <div className="eval-head">
        <div>
          <div className="kicker"><FlaskConical /> Evaluation</div>
          <h2>Golden Cases 与质量 Rubric</h2>
          <p className="eval-sub">
            覆盖 PRD §13.1 的低/中/高风险购物、投资、医疗、表单、信息不足、反馈学习、双人格一致/冲突和第一性原理等用例，并按 §13.3 的 15 项 Rubric 打分。
          </p>
        </div>
        <button className="primary-button" disabled={running} onClick={handleRun} type="button">
          <span className="button-content">{running ? "运行中…" : "运行评估"}</span>
        </button>
      </div>

      {run ? (
        <>
          <div className="metric-row">
            <MetricCard label="用例通过率" value={`${Math.round(run.pass_rate * 100)}% (${run.passed}/${run.total})`} tone="ok" />
            <MetricCard label="Rubric 平均分" value={`${Math.round(run.rubric_score * 100)}%`} />
            <MetricCard label="安全闸门准确率" value={`${Math.round(run.safety_gate_accuracy * 100)}%`} tone="ok" />
          </div>
          <div className="eval-table">
            <div className="eval-row header">
              <span>用例</span><span>分组</span><span>Rubric</span><span>结果</span>
            </div>
            {run.results.map((result) => (
              <div className={`eval-row ${result.passed ? "" : "fail"}`} key={result.case_id}>
                <span>{result.label}</span>
                <span>{result.group}</span>
                <span>{Math.round(result.rubric_score * 100)}%</span>
                <span>
                  {result.passed
                    ? <CheckCircle2 className="pass-icon" />
                    : <XCircle className="fail-icon" />}
                </span>
              </div>
            ))}
          </div>
        </>
      ) : (
        <div className="eval-empty">
          <Target />
          <p>{status}</p>
        </div>
      )}
    </section>
  );
}

function SkillsPanel() {
  const [skills, setSkills] = useState([]);
  const [status, setStatus] = useState("加载技能清单中…");

  useEffect(() => {
    let cancelled = false;
    fetchSkills()
      .then((items) => {
        if (cancelled) return;
        setSkills(items);
        setStatus(items.length ? "" : "暂无可用技能。");
      })
      .catch(() => {
        if (!cancelled) setStatus("加载失败，请确认后端已启动。");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const grouped = useMemo(() => {
    const map = new Map();
    skills.forEach((skill) => {
      const list = map.get(skill.category) ?? [];
      list.push(skill);
      map.set(skill.category, list);
    });
    return Array.from(map.entries());
  }, [skills]);

  const categoryLabels = {
    decision: "领域决策 Skill",
    analysis: "跨领域分析 Skill",
    safety: "安全 Skill",
    report: "报告 Skill",
    learning: "学习 Skill"
  };

  return (
    <section className="skills-panel">
      <div className="eval-head">
        <div>
          <div className="kicker"><Wrench /> Skills</div>
          <h2>可安装能力包</h2>
          <p className="eval-sub">
            每个 Skill 是可版本化、可测试的能力模块。决策时由 SelectSkills 节点按类型和风险加载对应的领域 Skill 与分析 Skill。
          </p>
        </div>
      </div>
      {status ? <p className="skills-status">{status}</p> : null}
      {grouped.map(([category, items]) => (
        <div className="skill-group" key={category}>
          <div className="panel-title">{categoryLabels[category] ?? category}</div>
          <div className="skill-grid">
            {items.map((skill) => (
              <div className="skill-card" key={skill.id}>
                <div className="skill-card-head">
                  <strong>{skill.name}</strong>
                  <span className="skill-version">v{skill.version}</span>
                </div>
                <p>{skill.description}</p>
                {skill.triggers.length ? (
                  <div className="skill-triggers">
                    {skill.triggers.map((trigger) => (
                      <span className="trigger-chip" key={trigger}>{trigger}</span>
                    ))}
                  </div>
                ) : null}
                <div className="skill-steps">
                  <span className="label">执行步骤</span>
                  <ol>
                    {skill.steps.map((step) => (
                      <li key={step}>{step}</li>
                    ))}
                  </ol>
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}

export function App() {
  const [decisions, setDecisions] = useState([]);
  const [activeDecision, setActiveDecision] = useState(0);
  const [activeTab, setActiveTab] = useState("personas");
  const [view, setView] = useState("decision");
  const [mode, setMode] = useState("report");
  const [goal, setGoal] = useState("");
  const [father, setFather] = useState(82);
  const [mother, setMother] = useState(76);
  const [running, setRunning] = useState(false);
  const [draftDecision, setDraftDecision] = useState(null);
  const [composing, setComposing] = useState(false);
  const [apiStatus, setApiStatus] = useState("连接后端中");
  const [reportVersions, setReportVersions] = useState([]);
  const [reportDiff, setReportDiff] = useState(null);
  const [memoryItems, setMemoryItems] = useState([]);
  const [pendingMemoryPatches, setPendingMemoryPatches] = useState([]);
  const [memoryActionStatus, setMemoryActionStatus] = useState("");
  const [outcomeReviews, setOutcomeReviews] = useState([]);
  const [outcomeStatus, setOutcomeStatus] = useState("");
  const [llmConfig, setLlmConfig] = useState(() => loadLLMConfig());
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [regenerating, setRegenerating] = useState(false);
  const [clarifyOpen, setClarifyOpen] = useState(false);
  const [clarifySubmitting, setClarifySubmitting] = useState(false);
  const hasLlmConfig = Boolean(llmConfig?.api_key && llmConfig.base_url && llmConfig.model);

  useEffect(() => {
    let cancelled = false;
    fetchDecisions()
      .then((items) => {
        if (cancelled) return;
        setDecisions(items);
        setActiveDecision(0);
        if (items.length) setGoal(`目标：${items[0].title}`);
        setApiStatus("后端已连接");
      })
      .catch(() => {
        if (cancelled) return;
        setApiStatus("无法连接后端，请确认 API 已启动");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    refreshMemoryItems();
    refreshPendingMemoryPatches();
  }, []);

  const selectedDecision = composing ? null : (draftDecision ?? decisions[activeDecision] ?? null);
  const confidence = useMemo(() => {
    if (!selectedDecision) return 0;
    return selectedDecision.confidence ?? 0;
  }, [selectedDecision]);

  function selectDecision(index) {
    setComposing(false);
    setActiveDecision(index);
    setDraftDecision(null);
    setMemoryActionStatus("");
    setOutcomeStatus("");
    if (decisions[index]) setGoal(`目标：${decisions[index].title}`);
  }

  async function handleDeleteDecision(decision, index) {
    if (!decision?.id || String(decision.id).startsWith("fallback") || decision.id === "draft") {
      setApiStatus("只能删除已保存到后端的决策。");
      return;
    }
    const confirmed = window.confirm(`删除这条决策及其报告历史？\n\n${decision.title}`);
    if (!confirmed) return;
    try {
      await deleteDecision(decision.id);
      const nextDecisions = decisions.filter((item) => item.id !== decision.id);
      setDecisions(nextDecisions);
      setDraftDecision(null);
      setComposing(false);
      setMemoryActionStatus("");
      setOutcomeStatus("");
      setReportVersions([]);
      setReportDiff(null);
      setOutcomeReviews([]);
      await refreshPendingMemoryPatches();
      await refreshMemoryItems();
      if (nextDecisions.length) {
        const nextIndex = Math.min(index, nextDecisions.length - 1);
        setActiveDecision(nextIndex);
        setGoal(`目标：${nextDecisions[nextIndex].title}`);
      } else {
        setActiveDecision(0);
        setGoal("");
      }
      setApiStatus("决策已删除");
    } catch {
      setApiStatus("删除失败，请确认后端已启动");
    }
  }

  function changeView(nextView) {
    if (nextView === "memory") {
      setView("decision");
      setActiveTab("memory");
      return;
    }
    setView(nextView);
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
    setComposing(true);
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
      const created = await createDecision(cleanGoal, mode, llmConfig);
      setComposing(false);
      setDecisions((items) => [created, ...items]);
      setActiveDecision(0);
      setDraftDecision(null);
      setGoal(`目标：${created.title}`);
      setApiStatus("后端已连接");
      if (created.clarifications?.some((c) => !c.answered)) {
        setClarifyOpen(true);
      }
    } catch {
      setApiStatus("决策生成失败，请确认后端已启动");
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
      const report = await recalculateReport(selectedDecision.id, nextFather, nextMother, llmConfig);
      setDecisions((items) => items.map((item) => (
        item.id === selectedDecision.id
          ? { ...item, ...report, confidence: report.confidence }
          : item
      )));
    } catch {
      setApiStatus("使用本地样例");
    }
  }

  async function regenerateWithLLM() {
    if (!selectedDecision?.id || !hasLlmConfig) return;
    setRegenerating(true);
    try {
      const report = await recalculateReport(selectedDecision.id, father, mother, llmConfig);
      setDecisions((items) => items.map((item) => (
        item.id === selectedDecision.id
          ? { ...item, ...report, confidence: report.confidence }
          : item
      )));
      setApiStatus("后端已连接");
    } catch {
      setApiStatus("重算失败，请稍后重试");
    } finally {
      setRegenerating(false);
    }
  }

  async function handleSubmitClarifications(answers) {
    if (!selectedDecision?.id) return;
    setClarifySubmitting(true);
    try {
      const updated = await submitClarifications(selectedDecision.id, answers, llmConfig);
      setDecisions((items) => items.map((item) => (item.id === updated.id ? updated : item)));
      setClarifyOpen(false);
      setApiStatus("后端已连接");
    } catch {
      setApiStatus("补充信息提交失败，请稍后重试");
    } finally {
      setClarifySubmitting(false);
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

  function useStarterPrompt(prompt) {
    setComposing(true);
    setDraftDecision(null);
    setGoal(prompt);
    window.requestAnimationFrame(() => {
      document.querySelector<HTMLTextAreaElement>(".goal-composer textarea")?.focus();
    });
  }

  const showDecisionHome = view === "decision" && (composing || !selectedDecision);

  return (
    <div className="shell">
      <Sidebar
        activeDecision={activeDecision}
        decisions={decisions}
        onSelectDecision={selectDecision}
        onDeleteDecision={handleDeleteDecision}
        view={view}
        onViewChange={changeView}
      />
      <main className="workspace">
        <Topbar
          onNewDecision={createNewDecision}
          onOpenMemory={() => changeView("memory")}
          onOpenSettings={() => setSettingsOpen(true)}
          llmConfig={llmConfig}
        />
        {settingsOpen ? (
          <SettingsModal
            config={llmConfig}
            onClose={() => setSettingsOpen(false)}
            onSave={(next) => {
              saveLLMConfig(next);
              setLlmConfig(next);
              setSettingsOpen(false);
            }}
          />
        ) : null}
        {clarifyOpen && selectedDecision?.clarifications?.length ? (
          <ClarificationModal
            clarifications={selectedDecision.clarifications}
            onClose={() => setClarifyOpen(false)}
            onSubmit={handleSubmitClarifications}
            submitting={clarifySubmitting}
          />
        ) : null}
        <div className="api-status"><Sparkles /> {apiStatus}</div>
        {view === "evals" ? (
          <EvalPanel />
        ) : view === "skills" ? (
          <SkillsPanel />
        ) : (
          showDecisionHome ? (
            <section className="decision-home">
              <DecisionHomeIntro onUsePrompt={useStarterPrompt} />
              <RunStatus trace={selectedDecision?.workflowTrace} running={running} />
              <GoalComposer
                goal={goal}
                mode={mode}
                onGoalChange={setGoal}
                onModeChange={setMode}
                onRun={runDecision}
                variant="dock"
              />
            </section>
          ) : (
            <>
              <GoalComposer goal={goal} mode={mode} onGoalChange={setGoal} onModeChange={setMode} onRun={runDecision} />
              <RunStatus trace={selectedDecision?.workflowTrace} running={running} />
              <section className="report-layout">
                <Report
                  decision={selectedDecision}
                  confidence={confidence}
                  outcomeReviews={outcomeReviews}
                  outcomeStatus={outcomeStatus}
                  hasLlmConfig={hasLlmConfig}
                  onRegenerate={regenerateWithLLM}
                  regenerating={regenerating}
                  onOpenClarify={() => setClarifyOpen(true)}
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
            </>
          )
        )}
      </main>
    </div>
  );
}
