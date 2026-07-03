# Mother Father Decision Agent

一个双人格个人决策 Agent 工作台：爸爸人格负责证据、风险和逆向推演；妈妈人格负责真实需求、情绪理解和正向路径；综合层输出可交互的专业决策报告。

## 当前形态

- 前端：React + Vite，Codex 桌面端风格的三栏 Agent 工作台。
- 后端：FastAPI MVP，提供决策、报告、反馈、人格偏好接口。
- 决策引擎：LangGraph 风格 workflow 节点层，当前节点内部是启发式实现；后续可把节点替换为 LLM、工具调用和真实 LangGraph runtime。
- 数据层：SQLAlchemy 持久化 Store，默认使用本地 SQLite；设置 `DATABASE_URL` 后可切换到 PostgreSQL。

## 本地启动

首次启动后端前安装 Python 依赖：

```bash
npm run setup:api
```

启动 API：

```bash
npm run api
```

默认数据库文件在 `data/mother_father.db`，已加入 `.gitignore`。如需使用 PostgreSQL：

```bash
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/mother_father npm run api
```

启动前端：

```bash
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
POST /api/decisions/{decision_id}/final-choice
POST /api/decisions/{decision_id}/outcome-review
GET  /api/decisions/{decision_id}/outcome-reviews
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

1. 把启发式决策引擎替换成 LangGraph workflow。
2. 接入 LLM、搜索/RAG、证据分级和工具调用。
3. 增加复盘提醒调度。
4. 增加 eval golden cases、observability dashboard 和成本统计。

## 当前工作流节点

```text
LoadUserMemory
ClassifyDecision
FirstPrinciplesFrame
RationalFatherReview
EmotionalMotherReview
CollectEvidence
BuildScoringMatrix
SafetyGate
SynthesizeDecision
ProposeMemoryPatch
```
