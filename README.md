# Mother Father Decision Agent

一个双人格个人决策 Agent 工作台：爸爸人格负责证据、风险和逆向推演；妈妈人格负责真实需求、情绪理解和正向路径；综合层输出可交互的专业决策报告。

## 当前形态

- 前端：`frontend/` 下的 React + TypeScript + TailwindCSS + Vite，Codex 桌面端风格的三栏 Agent 工作台，含 **LLM 设置面板（前端可配置）**。
- 后端：FastAPI，提供决策、报告、反馈、人格偏好、技能、评估接口。
- 决策引擎：**真正的 LangGraph `StateGraph`**（`backend/app/graph.py`），13 个节点顺序串联；其中第一性原理、爸爸视角、妈妈视角、反方审查、综合裁决 5 个节点优先调用 LLM，无 LLM 时自动回退到启发式。
- LLM：默认接入 **DeepSeek**（OpenAI 兼容接口），也可填任意兼容端点；API key / base_url / model / temperature 全部在前端配置，存浏览器 localStorage，随请求体传给后端，不落盘。
- 数据层：SQLAlchemy 持久化 Store，本地默认通过 `.env` 连接 Docker PostgreSQL；未设置 `DATABASE_URL` 时会回退到 SQLite。

### LLM 配置（前端可配置）

打开工作台右上角「LLM 设置」：填入 DeepSeek API Key（默认 `base_url=https://api.deepseek.com`、`model=deepseek-chat`），勾选启用并保存。之后新建决策或重算报告时，5 个核心节点会由大模型生成内容；流程追踪里这些节点会带 `LLM` 标记。**不启用或不填 Key 时，系统自动用内置启发式引擎，功能完全正常**——所以这个项目既能离线跑，也能接真大模型。

```text
无 LLM：LoadUserMemory → ClassifyDecision → SelectSkills → FirstPrinciples(启发式) → …
有 LLM：相同流程，但 FirstPrinciples / RationalFather / EmotionalMother / AdversarialReview / Synthesize 由 DeepSeek 生成
```

## 本地启动

首次启动后端前安装 Python 依赖：

```bash
npm run setup:api
```

启动 API：

```bash
npm run api
```

当前本地数据库使用 Docker PostgreSQL，连接配置写在不提交的 `.env`：

```bash
DATABASE_URL=postgresql+psycopg://admin:<url-encoded-password>@localhost:5432/mfa?sslmode=disable
```

密码中的特殊字符需要做 URL 编码，例如 `@` 要写成 `%40`。未设置 `DATABASE_URL` 时，后端会回退到 `data/mother_father.db` SQLite 文件。

启动前端：

```bash
npm run setup:frontend
```

```bash
npm run dev -- --port 5173
```

也可以直接进入前端目录运行：

```bash
cd frontend
npm run dev -- --port 5173
```

访问：

```text
前端：http://127.0.0.1:5173/
API：http://127.0.0.1:8000/api/health
```

## 已实现接口

```text
GET  /api/health
GET  /api/decisions
POST /api/decisions
GET  /api/decisions/{decision_id}
DELETE /api/decisions/{decision_id}
POST /api/decisions/{decision_id}/final-choice
POST /api/decisions/{decision_id}/outcome-review
GET  /api/decisions/{decision_id}/outcome-reviews
POST /api/decisions/{decision_id}/clarifications
GET  /api/reports/{decision_id}/latest
GET  /api/reports/{decision_id}/versions
GET  /api/reports/{decision_id}/diff?from_version=1&to_version=2
POST /api/reports/{decision_id}/recalculate
POST /api/decisions/{decision_id}/feedback
GET  /api/memory
GET  /api/memory/patches
POST /api/memory/patches/{id}/approve
POST /api/memory/patches/{id}/reject
GET  /api/memory/persona-preferences
PATCH /api/memory/persona-preferences
GET  /api/skills
GET  /api/skills/{skill_id}
GET  /api/evals/cases
POST /api/evals/run
```

## 验证

```bash
npm run build
.venv/bin/python -m compileall backend/app
curl -s http://127.0.0.1:8000/api/health
```

报告重算会保留版本历史，可通过 `/api/reports/{decision_id}/versions` 查看所有版本，通过 `/api/reports/{decision_id}/diff` 查看两个版本之间的变化。

报告生成的 `memory_patch` 会进入待审批队列。批准后会写入长期记忆；拒绝后只保留审计状态，不写入记忆。

用户可以记录最终选择，并在事后提交 outcome review。复盘会保存满意度、后悔度和教训，并生成新的待审批 `outcome_lesson` 记忆补丁。

## 下一步

1. ✅ LangGraph `StateGraph` workflow（`backend/app/graph.py`）。
2. ✅ 接入 LLM（DeepSeek / OpenAI 兼容），第一性原理、爸爸、妈妈、反方、综合 5 节点 LLM 驱动 + 启发式 fallback，前端可配置。
3. 工具调用（web search / read url / RAG）接入 CollectEvidence 节点，让证据真正来自检索而非模板。
4. observability dashboard（节点 latency、token 用量、成本）和复盘提醒调度。
5. MCP Gateway、Obsidian/RAG 知识库与外部连接器（飞书/钉钉/微信）。
6. 多 Agent 扩展（Research / Skeptic / Safety 等子 Agent）。

## 当前工作流节点

```text
LoadUserMemory
ClassifyDecision
SelectSkills
ClarifyGoal
FirstPrinciplesFrame
RationalFatherReview
EmotionalMotherReview
CollectEvidence
GradeEvidence
BuildScoringMatrix
AdversarialReview
SafetyGate
SynthesizeDecision
ProposeMemoryPatch
```

- `ClarifyGoal`：人类在环（HITL）。运行决策后生成若干澄清问题，每个问题给 A/B/C（AI 生成）+ D（自己填写）。前端弹窗作答后，答案作为补充信息注入对应节点重新生成报告（新版本）。每个工作流节点可点击展开，查看该节点当时的问答。

- `SelectSkills`：按决策类型与风险等级加载领域 Skill（如 `shopping_decision_skill`、`investment_review_skill`）和跨领域分析 Skill（第一性原理、爸爸/妈妈审查、证据分级、反方审查、报告写作、复盘提炼）；高风险决策追加 `safety_gate_skill`。
- `GradeEvidence`：把证据分为 A/B/C/D，高风险决策（投资、医疗）把社交观点降为 D，只允许 A 级证据支撑结论。
- `AdversarialReview`：假设推荐错误，列出最坏情况、证据风险、被忽略偏好和缓解措施。

## Skills 系统

每份报告会带 `skills` 字段（本次调用的 Skill 清单），前端在报告顶部以 chip 形式展示。完整 manifest 通过 `GET /api/skills` 获取，前端「技能」页按类别分组展示所有可安装能力包（领域决策 / 跨领域分析 / 安全 / 报告 / 学习）。

## Evaluation 系统

`backend/app/evals.py` 实现了 PRD §13 的评估闭环：

- **Golden Cases**（§13.1）：覆盖低/中/高风险购物、投资、医疗、表单、信息不足、反馈学习、双人格一致/冲突和第一性原理共 10 个用例。
- **Rubric**（§13.3）：15 项打分维度（明确结论、重新定义目标、证据分级、不行动选项、反方审查、安全闸门命中、双人格视角等）。
- **Runner**：`evaluate_all()` 对每个用例跑断言 + Rubric，输出通过率、Rubric 平均分和安全闸门准确率。

通过 `POST /api/evals/run` 触发，前端「评估」页展示用例结果表与三项核心指标。
