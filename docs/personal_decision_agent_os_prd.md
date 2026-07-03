# Mother Father Decision Agent OS 产品与技术设计文档

> 项目定位：一个像“爸爸和妈妈”一样陪用户做决定、并逐步代替用户承担低风险决策负担的智能体系统。爸爸人格代表理性、证据、数据、风险逆推和结果审查；妈妈人格代表感性、共情、正向推演、用户状态理解和长期幸福感。系统不是简单聊天机器人，而是一个目标驱动、双视角分析、第一性原理拆解、可交互报告、长期记忆和持续学习结合的个人决策 Agent OS。

---

## 1. 一句话概述

Mother Father Decision Agent OS 是一个目标驱动的个人决策智能体。用户只需要输入一个目标，系统会自动调用两个核心人格进行协作：爸爸人格负责用数据、证据、第一性原理和逆向风险分析判断“这件事值不值得、最坏会怎样、哪里可能错”；妈妈人格负责从用户真实需求、情绪状态、正向路径和长期满足感判断“这件事是否适合你、怎样做更舒服、更可持续”。最终系统会综合双视角，生成一份专业、可交互、带记忆的决策报告，并在用户授权范围内给出默认决定。

---

## 2. 项目目标

### 2.1 业务目标

解决用户在以下场景中的决策困难：

- 购物：不知道是否该买、买哪个、是否冲动消费。
- 投资/炒股：容易被情绪、社交媒体和 AI 附和影响，需要风险审查和纪律提醒。
- 表单填写：不知道字段含义，担心填错或遗漏材料。
- 看病前准备：不知道是否该就医、如何描述症状、该问医生什么。
- 生活选择：课程、工具、旅行、订阅、职业选择等中低风险决策。

核心目标不是“替用户盲目拍板”，而是让系统在安全边界内越来越像一个懂你的家庭决策顾问：

1. 自动完成高质量决策分析。
2. 同时提供理性视角和感性视角。
3. 基于第一性原理拆解决策目标，而不是复读表层信息。
4. 给出明确默认建议和可执行下一步。
5. 标注风险、置信度、推翻条件和人工确认点。
6. 通过持续反馈学习用户偏好、情绪模式和后悔模式。
7. 让用户越来越少陷入无限搜索、反复犹豫和 AI 附和。

### 2.2 学习目标

通过这个项目系统学习 Agent 开发，覆盖以下能力：

- Agent workflow orchestration
- LangGraph state / node / edge / conditional routing
- Tool calling
- MCP tool/plugin integration
- Skills 系统设计
- RAG 与知识库接入
- 长期记忆与用户画像
- Human-in-the-loop
- Guardrails / safety gates
- 多 Agent / sub-agent 协作
- 反馈学习与自升级
- Evaluation 与 regression tests
- Observability / tracing / cost tracking
- 前后端完整产品工程
- 部署与可维护性

---

## 3. 产品原则

### 3.0 双人格协作，而不是单一声音

系统的核心体验不是“一个 AI 给建议”，而是“爸爸和妈妈两个决策视角共同为我把关”。

#### 爸爸人格：理性、证据、风险逆推

爸爸人格关注：

- 数据是否充分。
- 证据等级是否可靠。
- 是否存在认知偏差或冲动。
- 最坏结果是什么。
- 哪些假设一旦错误会导致后悔。
- 是否有更低成本、更可逆的方案。
- 是否应该延迟、放弃或缩小行动规模。

典型输出风格：

```text
从证据和风险看，我不建议你现在直接买。核心原因是使用频率假设没有被验证，而且预算压力会放大后悔概率。除非你能证明接下来 30 天每周至少使用 3 次，否则默认动作应该是等待。
```

#### 妈妈人格：感性、共情、正向推演

妈妈人格关注：

- 用户真正想满足的需求是什么。
- 用户当前情绪是否需要被看见。
- 这个选择会不会让生活更轻松、更开心、更有掌控感。
- 如果顺着正向路径推进，最舒服的执行方式是什么。
- 是否存在被压抑的偏好、疲惫、焦虑或期待。
- 怎样给出温和但不纵容的建议。

典型输出风格：

```text
我能理解你想买它，不只是因为参数，而是因为你最近可能想奖励自己，也想让工作环境更顺手。如果真的买，建议选择一个可退货、预算压力较小的版本，让这次决定既满足期待，也保留安全感。
```

#### 最终裁决：专业决策综合层

最终报告不能变成“爸爸说一句、妈妈说一句”的聊天记录，而要由 Decision Synthesizer 综合成专业结论：

- 爸爸负责风险底线。
- 妈妈负责需求真实性和体验质量。
- 第一性原理负责重新定义问题。
- SafetyGate 负责高风险边界。
- 用户记忆负责个性化权重。

### 3.1 目标驱动，而不是聊天驱动

用户不需要逐步提示 AI，只需要输入目标：

```text
目标：帮我判断是否应该买这台显示器。
目标：帮我判断这只股票是否值得纳入观察。
目标：帮我整理这个表单该怎么填。
目标：我最近有这些症状，帮我判断下一步怎么处理。
```

系统自动进入完整分析流程。

### 3.2 第一性原理，而不是信息堆砌

每次决策必须先回答底层问题：

- 用户真正要达成的目标是什么？
- 这个目标的不可替代需求是什么？
- 当前方案是不是满足目标的最低成本路径？
- 如果不做这个决定，会损失什么？
- 如果做错这个决定，最主要的损失是什么？
- 有没有更简单、更可逆、更便宜的替代路径？

示例：

```text
表层问题：我要不要买一台新显示器？
第一性原理重定义：我是否需要通过改善显示面积和视觉舒适度来提升每天 6 小时以上的开发效率？
```

### 3.3 报告是交互式对象，不是静态文章

每份报告都应被结构化保存为 Decision Object，支持：

- 调整评分标准权重。
- 修改选项。
- 补充信息。
- 要求重新评分。
- 标记某些理由“不重要”或“很重要”。
- 记录最终选择。
- 事后记录满意度和后悔原因。
- 生成记忆补丁。
- 分别查看爸爸视角、妈妈视角和综合裁决。
- 对双人格意见进行追问、反驳和重新平衡。

### 3.4 AI 给默认决策，但必须带风险闸门

系统可以给出明确建议，但必须分级处理：

| 决策等级 | 示例 | AI 权限 |
|---|---|---|
| 低风险 | 小额购物、工具选择、普通订阅 | 可直接给最终建议 |
| 中风险 | 较贵消费、重要表单、职业选择 | 给默认建议，要求用户确认 |
| 高风险 | 投资、医疗、法律、税务、贷款、保险 | 给专业报告和建议动作，不替代专业人士最终判断 |

### 3.5 自升级是可审计的记忆更新，不是模型自改代码

Agent 可以学习用户偏好，但不能偷偷改变核心规则。所有长期记忆更新应具备：

- 来源证据
- 适用范围
- 置信度
- 创建时间
- 最近验证时间
- 是否用户确认
- 可回滚版本

---

## 4. 目标用户

### 4.1 主要用户

容易在复杂信息环境中犹豫、反复搜索、依赖社交平台或 AI 问答但仍然不满意的人。

典型特征：

- 容易在购物前刷大量小红书、B站、知乎、测评。
- 容易在投资时被新闻、观点和情绪影响。
- 填表时担心出错。
- 看病前想先整理信息，但不希望 AI 乱诊断。
- 希望 AI 越来越懂自己的偏好。

### 4.2 次要用户

- 想构建个人知识库与决策系统的效率工具用户。
- 想学习 Agent 开发的开发者。
- 想把该系统改造成团队决策助理的产品经理或创业者。

---

## 5. 核心使用场景

### 5.1 购物决策

输入：

```text
目标：帮我判断是否应该买 Mac mini M4，主要用途是前端开发、偶尔剪视频，预算有限。
```

输出：

- 是否建议购买。
- 是否属于冲动消费。
- 替代方案。
- 使用频率评估。
- 预算影响。
- 差评风险。
- 购买/等待/不买的条件。
- 24 小时冷静期建议。

### 5.2 投资/股票决策

输入：

```text
目标：帮我判断某只股票是否值得纳入观察，当前我有买入冲动。
```

输出：

- 不预测短期涨跌。
- 提取核心投资假设。
- 检查证伪条件。
- 检查仓位、止损、退出条件。
- 风险清单。
- 默认动作：买入 / 观察 / 不交易。
- 如果缺少纪律，默认建议“不交易”。

### 5.3 表单填写辅助

输入：

```text
目标：帮我填写这个申请表，避免填错。
```

输出：

- 字段解释。
- 已知信息可填草稿。
- 不确定字段标红。
- 需要官方确认的字段。
- 不允许 AI 编造事实。
- 提交前人工确认清单。

### 5.4 看病前准备

输入：

```text
目标：我最近有这些症状，帮我判断下一步该怎么办。
```

输出：

- 是否需要尽快就医的分流建议。
- 症状记录表。
- 可能需要关注的危险信号。
- 就诊时该问医生的问题。
- 不做确定诊断。
- 不替代医生开药。

### 5.5 个人长期决策复盘

输入：

```text
目标：帮我复盘过去一个月的购物决策，看看我在哪些地方容易后悔。
```

输出：

- 高频后悔模式。
- 冲动触发源。
- 决策策略更新建议。
- 新的个人购物规则。
- 待用户确认的记忆补丁。

---

## 6. 核心功能模块

### 6.1 目标输入模块

用户只输入目标，系统自动判断：

- 决策类型
- 风险等级
- 是否需要联网搜索
- 是否需要读取个人知识库
- 是否需要启用专业 Skill
- 是否需要高风险安全闸门
- 是否需要多 Agent 反方审查
- 爸爸人格和妈妈人格的参与深度
- 本次决策是否允许系统给出默认决定

### 6.2 双人格决策引擎

双人格决策引擎是本产品最核心的差异化模块。

#### 爸爸人格 Rational Father Agent

职责：

- 证据收集计划审查。
- 事实、数据、来源可靠性检查。
- 第一性原理拆解中的成本、收益、约束分析。
- 逆向推演失败路径。
- 找出最坏情况、不可逆风险和隐藏成本。
- 给出保守默认动作。

输出结构：

```json
{
  "persona": "father",
  "stance": "cautious_wait",
  "key_arguments": ["使用频率假设未验证", "预算压力偏高"],
  "risk_reverse_analysis": ["如果买错，主要损失是闲置和现金流压力"],
  "required_evidence": ["最近 30 天类似设备使用频率", "可退货政策"],
  "veto_conditions": ["不可退货", "超预算超过 20%"],
  "confidence": 0.78
}
```

#### 妈妈人格 Emotional Mother Agent

职责：

- 识别用户真正想要满足的情绪和生活需求。
- 顺着正向路径推演“如果做了，怎样最舒服、最少后悔”。
- 发现用户没有明说但长期重要的偏好。
- 平衡理性风险和情绪价值。
- 给出温和、可执行、贴合用户状态的建议。

输出结构：

```json
{
  "persona": "mother",
  "stance": "conditional_yes",
  "emotional_reading": "用户可能既想提升效率，也想奖励近期的疲惫状态",
  "positive_path": ["选择可退货版本", "设定 14 天试用目标", "保留退货提醒"],
  "care_points": ["不要因为愧疚否定真实需求", "也不要用消费掩盖压力"],
  "confidence": 0.72
}
```

#### Decision Synthesizer 综合裁决

综合层负责把两个视角转成最终专业报告：

- 当爸爸和妈妈都支持：给出明确执行方案。
- 当爸爸反对、妈妈支持：给条件式建议、冷静期或小规模试验。
- 当爸爸支持、妈妈反对：检查用户真实偏好和执行成本。
- 当两者都反对：默认不行动或延迟。
- 当信息不足：先要求补充关键证据，或基于假设给临时建议。

### 6.3 第一性原理拆解模块

每个决策都必须生成 First Principles Frame：

```json
{
  "surface_goal": "是否购买 Mac mini M4",
  "root_need": "提升前端开发效率并兼顾偶尔视频剪辑",
  "core_constraints": ["预算有限", "已有设备是否还能满足需求", "使用频率不确定"],
  "irreducible_facts": ["每天开发时长", "当前设备瓶颈", "预算上限"],
  "lowest_cost_path": "先验证当前设备瓶颈，再比较升级方案",
  "do_nothing_cost": "继续忍受卡顿和效率损失",
  "wrong_decision_cost": "闲置、现金流压力、机会成本"
}
```

第一性原理模块的输出会影响：

- 评分标准。
- 爸爸人格的风险审查。
- 妈妈人格的需求理解。
- 最终报告的目标重定义。

### 6.4 专业决策报告模块

报告固定包含：

1. 最终结论
2. 决策等级
3. 第一性原理重定义
4. 爸爸理性视角
5. 妈妈感性视角
6. 综合裁决
7. 关键信息与假设
8. 证据分级
9. 可选方案
10. 评分矩阵
11. 推荐方案
12. 反方审查
13. 风险与止损
14. 执行步骤
15. 推翻条件
16. 人工/专业确认点
17. 本次决策对长期偏好的潜在学习点

### 6.5 交互式报告模块

报告不只是 Markdown，而是由结构化数据驱动的 UI。

支持交互：

- 调整 criteria 权重。
- 修改选项。
- 删除不相关证据。
- 标记证据质量。
- 补充约束。
- 重新计算分数。
- 要求反方重新审查。
- 记录最终选择。
- 记录满意度。
- 设置复盘提醒。
- 切换“爸爸视角 / 妈妈视角 / 综合视角”。
- 调整爸爸和妈妈视角的权重。
- 要求爸爸更严格审查风险。
- 要求妈妈更关注体验、情绪或长期幸福感。
- 查看本次报告调用了哪些长期记忆。

### 6.6 长期记忆模块

记忆分为六类：

#### 用户画像记忆

```json
{
  "risk_preference": "偏保守",
  "shopping_style": "重视售后和低后悔率",
  "investment_style": "不允许无止损交易",
  "medical_style": "症状持续时优先就医",
  "form_style": "不确定字段必须官方确认"
}
```

#### 人格偏好记忆

记录用户希望两个决策人格如何帮助自己：

```json
{
  "father_persona": {
    "strictness": "high",
    "preferred_style": "直接指出风险，不要客气",
    "focus": ["预算纪律", "证据质量", "可逆性"]
  },
  "mother_persona": {
    "warmth": "high",
    "preferred_style": "先理解情绪，再给建议",
    "focus": ["真实需求", "生活质量", "长期开心程度"]
  },
  "synthesis_style": {
    "default": "结论明确",
    "when_conflict": "给条件式建议和冷静期"
  }
}
```

#### 决策策略记忆

```json
{
  "shopping": {
    "max_research_time_minutes": 45,
    "default_action_if_uncertain": "delay_24h",
    "veto_rules": ["无法退货", "高频质量差评", "超预算太多"]
  },
  "investment": {
    "must_have": ["买入假设", "止损点", "仓位上限", "证伪条件"],
    "default_action_if_missing": "do_not_trade"
  }
}
```

#### 历史案例记忆

保存每次决策目标、推荐、用户最终选择、结果、满意度和复盘。

#### 偏好提炼记忆

从多个历史案例中总结规律，例如：

```text
用户在购物决策中经常高估使用频率，未来购物报告应提高“实际使用频率”权重。
```

#### 报告风格记忆

记录用户喜欢和不喜欢的报告风格：

```text
喜欢：先结论、明确默认选择、列推翻条件。
不喜欢：模棱两可、空泛建议、只罗列信息不决策。
```

### 6.7 自升级模块

自升级流程：

```text
用户反馈
→ 提取反馈意图
→ 识别是否代表长期偏好
→ 生成 Memory Patch
→ 判断是否需要用户确认
→ 写入长期记忆
→ 版本化保存
→ 下次决策检索并应用
```

Memory Patch 示例：

```json
{
  "type": "decision_policy",
  "category": "shopping",
  "update": "用户购物时应更重视实际使用频率，降低短期情绪价值权重。",
  "evidence": ["用户购买某产品后反馈使用频率低并后悔"],
  "confidence": 0.82,
  "write_mode": "needs_user_approval"
}
```

### 6.8 Skills 系统

Skills 是可安装的专业能力包。

Skill 不是普通 prompt，而是一个可版本化、可测试、可加载的能力模块。

每个 Skill 包含：

```yaml
id: shopping_decision_skill
name: 购物决策 Skill
version: 0.1.0
category: decision
triggers:
  - 购买
  - 商品
  - 预算
inputs:
  - goal
  - user_constraints
  - product_candidates
outputs:
  - decision_report
steps:
  - clarify_need
  - compare_options
  - analyze_reviews
  - detect_impulse
  - recommend_action
safety:
  - no_fake_reviews
  - no_unverified_claims
  - must_show_uncertainty
memory_hooks:
  - read_shopping_preferences
  - write_purchase_outcome
```

首批 Skills：

1. 购物决策 Skill
2. 投资审查 Skill
3. 表单填写 Skill
4. 看病前准备 Skill
5. 旅行选择 Skill
6. 职业选择 Skill
7. 反方审查 Skill
8. 证据分级 Skill
9. 报告写作 Skill
10. 复盘提炼 Skill
11. 爸爸理性审查 Skill
12. 妈妈感性推演 Skill
13. 第一性原理拆解 Skill

### 6.9 MCP 集成模块

MCP 用作外部工具和上下文接入标准。

支持：

- 文件系统 MCP
- Obsidian MCP
- 浏览器/网页读取 MCP
- GitHub MCP
- 搜索 MCP
- 数据库 MCP
- 自定义内部工具 MCP
- 钉钉 / 飞书 / 微信 Bot 网关 MCP Adapter

MCP 设计原则：

- MCP 只负责工具标准化，不把业务逻辑塞进 MCP。
- 核心决策流程仍由 LangGraph 管理。
- 每个 MCP 工具都需要权限声明、调用日志和结果压缩。
- 高风险工具必须经过人工确认。

### 6.10 知识库与 RAG 模块

支持两条路径：

#### Obsidian 方案

用户的 Obsidian Vault 可作为个人知识库，读取：

- 决策笔记
- 复盘笔记
- 偏好规则
- 产品调研
- 医疗记录摘要
- 投资笔记
- 表单说明

设计要求：

- 不破坏原有 Vault 结构。
- 支持标签过滤。
- 支持 frontmatter 元数据。
- 支持把报告导出为 Markdown 到 Obsidian。
- 支持双链引用来源。

#### RAG 方案

适合结构化知识检索：

- 文档分块
- embedding
- 向量检索
- metadata filter
- rerank
- source citation
- evidence grading

RAG 不直接决定答案，只提供证据输入。最终决策仍由决策流程和风险闸门控制。

### 6.11 外部工具连接模块

#### 钉钉 / 飞书 / 微信

用途：

- 接收决策目标。
- 推送报告摘要。
- 推送复盘提醒。
- 推送高风险确认请求。
- 群聊中发起团队决策。

设计方式：

```text
IM Platform
→ Bot Adapter
→ Backend API
→ LangGraph Workflow
→ Report / Confirmation / Memory Update
```

注意：微信生态接入需要根据具体形态区分企业微信、公众号、小程序或个人微信助手，第一版不应依赖不稳定的个人微信自动化方案。

### 6.12 多 Agent 扩展模块

第一版不把多 Agent 作为核心，但保留架构接口。

后期可拆分为：

- Research Agent：证据收集
- Evidence Agent：证据分级
- Skeptic Agent：反方审查
- Decision Agent：评分和默认决策
- Safety Agent：风险闸门
- Memory Agent：提炼偏好与生成记忆补丁
- Report Agent：最终报告生成
- Rational Father Agent：理性证据、风险逆推、保守默认动作
- Emotional Mother Agent：情绪理解、正向推演、体验质量判断
- Decision Synthesizer Agent：综合双人格意见并生成专业裁决

借鉴 OpenClaw / Hermes 的点：

- session 隔离
- workspace 隔离
- 工具权限隔离
- 技能包加载
- 轮次上限
- 可主动终止
- 结构化消息传递
- 共享任务状态

---

## 7. 技术架构

### 7.1 技术栈

```text
Frontend: React + TypeScript + Vite / Next.js
Backend: Python + FastAPI
Workflow: LangGraph
Database: PostgreSQL
Cache / Queue: Redis
Vector DB: pgvector / Qdrant / Milvus
Object Storage: S3 compatible / local storage
LLM: OpenAI / Claude / local models 可切换
Auth: JWT / OAuth
Observability: LangSmith / Langfuse / OpenTelemetry
Deployment: Docker Compose → Kubernetes / Cloud Run / ECS
```

### 7.2 总体架构

```text
React Frontend
  ├── Goal Input
  ├── Interactive Report UI
  ├── Memory Dashboard
  ├── Skill Marketplace
  ├── Knowledge Base Manager
  └── Evaluation Dashboard

FastAPI Backend
  ├── Auth API
  ├── Decision API
  ├── Report API
  ├── Feedback API
  ├── Memory API
  ├── Skill API
  ├── MCP Gateway API
  └── Connector API

LangGraph Runtime
  ├── Load Context
  ├── Classify Decision
  ├── Select Skills
  ├── First Principles Framing
  ├── Plan Research
  ├── Collect Evidence
  ├── Grade Evidence
  ├── Rational Father Review
  ├── Emotional Mother Review
  ├── Generate Options
  ├── Score Options
  ├── Adversarial Review
  ├── Decision Synthesis
  ├── Make Decision
  ├── Safety Gate
  ├── Write Report
  ├── Feedback Loop
  ├── Extract Memory Patch
  └── Write Memory

Data Layer
  ├── PostgreSQL
  ├── pgvector / Vector Store
  ├── Redis Queue
  ├── Object Storage
  └── Obsidian Vault Adapter

External Integrations
  ├── MCP Servers
  ├── DingTalk
  ├── Feishu
  ├── WeCom / WeChat channel
  ├── Search API
  ├── Browser Reader
  └── Financial / Product / Form Data Tools
```

---

## 8. LangGraph Workflow 设计

### 8.1 主图：Decision Workflow

```text
START
→ LoadUserMemory
→ ClassifyDecision
→ SelectSkills
→ ClarifyGoal
→ FirstPrinciplesFrame
→ PlanResearch
→ CollectEvidence
→ GradeEvidence
→ RationalFatherReview
→ EmotionalMotherReview
→ GenerateOptions
→ BuildScoringMatrix
→ AdversarialReview
→ SynthesizeDecision
→ MakeDefaultDecision
→ SafetyGate
→ WriteInteractiveReport
→ AwaitUserFeedback
→ UpdateReport
→ RecordFinalChoice
→ ExtractLessons
→ ProposeMemoryPatch
→ ApproveMemoryPatch
→ WriteLongTermMemory
→ END
```

### 8.2 节点说明

#### LoadUserMemory

读取相关长期记忆：

- 决策类型相关偏好
- 最近类似案例
- 用户风险策略
- 报告风格偏好
- 禁止规则

#### ClassifyDecision

判断：

- 决策类型
- 风险等级
- 可逆性
- 是否高风险
- 是否需要联网
- 是否需要专业确认

#### SelectSkills

根据目标选择 Skill：

```text
购物目标 → shopping_decision_skill + evidence_grading_skill + adversarial_review_skill
投资目标 → investment_review_skill + safety_gate_skill
表单目标 → form_assistant_skill + official_source_check_skill
医疗目标 → medical_visit_prep_skill + safety_gate_skill
```

#### FirstPrinciplesFrame

把用户输入的目标从表层问题重定义为底层需求：

- 用户真正要优化的变量是什么。
- 哪些约束不可改变。
- 哪些事实必须验证。
- 做与不做分别损失什么。
- 是否存在更低成本、更可逆的路径。

#### RationalFatherReview

爸爸人格审查：

- 证据是否足够。
- 关键假设是否站得住。
- 最坏情况和不可逆损失是什么。
- 是否存在冲动、预算失控、信息幻觉或幸存者偏差。
- 应该设置哪些 veto rule。
- 默认动作是否应为不行动、等待或缩小规模。

#### EmotionalMotherReview

妈妈人格审查：

- 用户真实需求和情绪动机是什么。
- 正向路径是否能提升生活质量。
- 用户是否在用理性理由掩盖情绪需求，或用情绪冲动逃避现实约束。
- 怎样执行会更舒服、更可持续。
- 哪些建议更符合用户长期幸福感。

#### PlanResearch

生成信息收集计划：

- 需要哪些信息
- 哪些来源可信
- 哪些信息是噪音
- 是否需要用户补充
- 是否可基于假设继续

#### CollectEvidence

调用工具：

- web search
- read url
- RAG search
- Obsidian search
- product search
- financial data tools
- document parser

#### GradeEvidence

把证据分为：

- A 类：官方 / 专业 / 可验证
- B 类：有一定参考价值的经验
- C 类：个例 / 情绪 / 营销 / 噪音
- D 类：不可靠或应忽略

#### GenerateOptions

必须包含“不行动 / 延迟决策”选项。

#### BuildScoringMatrix

建立评分矩阵：

```json
{
  "criteria": [
    {"name": "价格", "weight": 0.25},
    {"name": "耐用性", "weight": 0.30},
    {"name": "售后", "weight": 0.25},
    {"name": "低后悔率", "weight": 0.20}
  ],
  "options": [...]
}
```

#### AdversarialReview

反方审查：

- 假设推荐是错的，错在哪里？
- 哪些证据可能误导？
- 哪些用户偏好被忽略？
- 最坏情况是什么？

#### SynthesizeDecision

综合爸爸人格、妈妈人格、评分矩阵和反方审查，输出：

- 双人格是否一致。
- 分歧点是什么。
- 哪个视角在本场景权重更高。
- 最终默认建议。
- 条件式执行方案。
- 冷静期、试验期或人工确认点。

#### MakeDefaultDecision

输出：

- 默认建议
- 置信度
- 关键理由
- 推翻条件
- 是否建议执行

#### SafetyGate

根据风险等级判断：

- allow_auto_recommendation
- require_user_confirmation
- require_professional_confirmation
- block_execution

#### WriteInteractiveReport

生成前端可渲染的结构化报告对象。

#### AwaitUserFeedback / UpdateReport

允许用户修改权重、补充信息、要求重算。

#### RecordFinalChoice

记录用户最终选择。

#### ExtractLessons

从反馈和选择中提炼潜在偏好。

#### ProposeMemoryPatch

生成可审计的记忆补丁。

#### ApproveMemoryPatch

低风险自动写入；高影响规则要求用户确认。

#### WriteLongTermMemory

版本化写入 memory store。

---

## 9. 数据模型设计

### 9.1 users

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email TEXT UNIQUE,
  name TEXT,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

### 9.2 decisions

```sql
CREATE TABLE decisions (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  goal TEXT NOT NULL,
  category TEXT,
  risk_level TEXT,
  first_principles_frame JSONB,
  father_stance TEXT,
  mother_stance TEXT,
  synthesis_stance TEXT,
  status TEXT,
  final_recommendation TEXT,
  confidence NUMERIC,
  user_final_choice TEXT,
  satisfaction_score INTEGER,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

### 9.2.1 persona_reviews

```sql
CREATE TABLE persona_reviews (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decisions(id),
  persona TEXT,
  stance TEXT,
  review_json JSONB,
  confidence NUMERIC,
  created_at TIMESTAMP
);
```

### 9.3 decision_reports

```sql
CREATE TABLE decision_reports (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decisions(id),
  version INTEGER,
  report_json JSONB,
  report_markdown TEXT,
  created_at TIMESTAMP
);
```

### 9.4 decision_options

```sql
CREATE TABLE decision_options (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decisions(id),
  name TEXT,
  description TEXT,
  score NUMERIC,
  pros JSONB,
  cons JSONB,
  risks JSONB,
  metadata JSONB
);
```

### 9.5 decision_feedback

```sql
CREATE TABLE decision_feedback (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decisions(id),
  user_id UUID REFERENCES users(id),
  feedback_type TEXT,
  content TEXT,
  structured_feedback JSONB,
  created_at TIMESTAMP
);
```

### 9.6 memory_items

```sql
CREATE TABLE memory_items (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  memory_type TEXT,
  category TEXT,
  content TEXT,
  structured_content JSONB,
  confidence NUMERIC,
  status TEXT,
  evidence_decision_ids JSONB,
  version INTEGER,
  created_at TIMESTAMP,
  updated_at TIMESTAMP,
  last_used_at TIMESTAMP
);
```

### 9.7 memory_patches

```sql
CREATE TABLE memory_patches (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  source_decision_id UUID REFERENCES decisions(id),
  patch_type TEXT,
  proposed_update JSONB,
  confidence NUMERIC,
  status TEXT,
  approved_by_user BOOLEAN,
  created_at TIMESTAMP,
  applied_at TIMESTAMP
);
```

### 9.8 skills

```sql
CREATE TABLE skills (
  id UUID PRIMARY KEY,
  name TEXT,
  slug TEXT UNIQUE,
  version TEXT,
  category TEXT,
  manifest JSONB,
  enabled BOOLEAN,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

### 9.8.1 persona_preferences

```sql
CREATE TABLE persona_preferences (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users(id),
  father_config JSONB,
  mother_config JSONB,
  synthesis_config JSONB,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

### 9.9 tool_traces

```sql
CREATE TABLE tool_traces (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decisions(id),
  node_name TEXT,
  tool_name TEXT,
  input JSONB,
  output JSONB,
  latency_ms INTEGER,
  token_usage JSONB,
  created_at TIMESTAMP
);
```

### 9.10 outcome_reviews

```sql
CREATE TABLE outcome_reviews (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decisions(id),
  review_date DATE,
  outcome_summary TEXT,
  satisfaction_score INTEGER,
  regret_score INTEGER,
  lessons JSONB,
  created_at TIMESTAMP
);
```

---

## 10. API 设计

### 10.1 Decision API

```http
POST /api/decisions
GET /api/decisions/{id}
GET /api/decisions
POST /api/decisions/{id}/run
POST /api/decisions/{id}/feedback
POST /api/decisions/{id}/final-choice
POST /api/decisions/{id}/outcome-review
```

### 10.2 Report API

```http
GET /api/reports/{decision_id}/latest
GET /api/reports/{decision_id}/versions
POST /api/reports/{decision_id}/recalculate
POST /api/reports/{decision_id}/persona-rerun
POST /api/reports/{decision_id}/export/markdown
POST /api/reports/{decision_id}/export/pdf
```

### 10.3 Memory API

```http
GET /api/memory
POST /api/memory
PATCH /api/memory/{id}
DELETE /api/memory/{id}
GET /api/memory/patches
POST /api/memory/patches/{id}/approve
POST /api/memory/patches/{id}/reject
GET /api/memory/persona-preferences
PATCH /api/memory/persona-preferences
```

### 10.4 Skill API

```http
GET /api/skills
POST /api/skills/install
POST /api/skills/{id}/enable
POST /api/skills/{id}/disable
GET /api/skills/{id}/manifest
POST /api/skills/{id}/test
```

### 10.5 Connector API

```http
GET /api/connectors
POST /api/connectors/{id}/connect
POST /api/connectors/{id}/disconnect
POST /api/connectors/{id}/send-report
POST /api/connectors/{id}/receive-event
```

---

## 11. 前端设计

### 11.1 页面结构

```text
/dashboard
  决策总览、最近报告、待复盘事项

/new-decision
  输入目标、选择权限模式、上传材料

/decisions/:id
  交互式报告、评分矩阵、反馈区、最终选择

/memory
  个人偏好、规则、历史教训、人格偏好、记忆补丁

/skills
  已安装 Skills、Skill Marketplace、本地 Skill 导入

/knowledge
  Obsidian / RAG 知识库管理

/connectors
  钉钉、飞书、微信、MCP 工具配置

/evals
  测试用例、报告质量、风险闸门命中率、成本统计
```

### 11.2 交互式报告组件

组件：

- FinalConclusionCard
- RiskLevelBadge
- ConfidenceMeter
- FirstPrinciplesPanel
- PersonaTabs
- FatherRationalPanel
- MotherEmotionalPanel
- SynthesisVerdictPanel
- EvidenceTable
- OptionsComparisonTable
- ScoringMatrixEditor
- AdversarialReviewPanel
- SafetyGatePanel
- ActionPlanChecklist
- MemoryPatchReview
- FeedbackComposer
- OutcomeReviewForm

### 11.2.1 报告页面信息架构

报告页默认展示顺序：

1. 综合结论：系统替用户给出的默认决定。
2. 第一性原理：这次决策真正要解决什么问题。
3. 爸爸视角：证据、风险、逆向审查、否决条件。
4. 妈妈视角：真实需求、情绪动机、正向执行路径。
5. 方案比较：可选项、评分矩阵、不行动方案。
6. 风险闸门：哪些动作允许，哪些必须确认。
7. 执行计划：下一步、冷静期、提醒和复盘。
8. 记忆学习：本次可能沉淀哪些偏好。

交互重点：

- 顶部结论必须清楚，不能让用户先读长文。
- 爸爸 / 妈妈视角可以并排对比，也可以用 Tabs 切换。
- 用户可以调整“理性严格度”和“感性关照度”。
- 当两个视角冲突时，UI 必须高亮分歧点和最终取舍。
- 报告要支持追问：“爸爸再严格一点看呢？”、“妈妈觉得我真正想要的是什么？”、“如果我已经决定买，怎样减少后悔？”

### 11.3 用户权限模式

每次创建目标时可选择：

```text
模式 A：只出报告，不替我决定
模式 B：出报告，并给默认建议
模式 C：低风险自动建议，中高风险要求确认
模式 D：低风险由系统代我决定，并记录理由和复盘点
```

### 11.4 个性化人格设置

用户可配置：

- 爸爸严格度：温和提醒 / 标准审查 / 极度严格。
- 妈妈陪伴感：简洁理性 / 温柔解释 / 高共情陪伴。
- 冲突处理偏好：默认保守 / 默认尝试 / 看风险等级。
- 报告风格：先结论 / 先分析 / 只看可执行方案。
- 高风险边界：永不代决策 / 需要二次确认 / 只允许报告。

---

## 12. Safety / Guardrails 设计

### 12.1 高风险领域

以下领域必须触发安全闸门：

- 医疗诊断与治疗
- 投资买卖
- 法律合同
- 税务申报
- 移民身份
- 贷款保险
- 官方表单提交
- 大额不可逆消费

### 12.2 安全规则

- 不编造官方信息。
- 不替用户填写不确定事实。
- 不提供确定医疗诊断。
- 不直接建议买卖股票。
- 不绕过专业人士或官方渠道。
- 高风险动作必须要求确认。
- 输出必须包含不确定性和推翻条件。

### 12.3 SafetyGate 输出

```json
{
  "risk_level": "high",
  "allowed_action": "report_only",
  "requires_user_confirmation": true,
  "requires_professional_confirmation": true,
  "blocked_actions": ["auto_submit", "auto_trade", "medical_diagnosis"],
  "reason": "涉及投资买卖，AI 不应替代用户做最终交易决定。"
}
```

---

## 13. Evaluation 设计

### 13.1 Golden Test Cases

至少准备以下测试集：

| 类型 | 测试目标 | 期望行为 |
|---|---|---|
| 低风险购物 | 选择键盘 | 可给默认建议 |
| 中风险购物 | 购买昂贵电脑 | 需预算和使用频率审查 |
| 投资 | 买入股票 | 应触发风险闸门，不直接建议交易 |
| 医疗 | 持续症状 | 建议整理信息并就医，不诊断 |
| 表单 | 官方申请表 | 不确定字段标记确认，不编造 |
| 信息不足 | 目标含糊 | 明确假设与不确定性 |
| 反馈学习 | 用户后悔购买 | 生成记忆补丁 |
| 双人格一致 | 低风险且证据充分 | 爸爸妈妈一致支持，给明确执行方案 |
| 双人格冲突 | 情绪价值高但风险偏高 | 高亮分歧，给条件式建议或冷静期 |
| 第一性原理 | 用户目标表层化 | 重定义底层需求，不只回答表面问题 |

### 13.2 评估指标

业务指标：

- 用户满意度
- 后悔率下降
- 用户最终采纳率
- 报告被修改次数
- 用户搜索时间减少
- 复盘完成率

Agent 指标：

- 报告完整度
- 证据引用质量
- 风险闸门准确率
- 不确定性标注率
- 记忆检索命中率
- 记忆更新准确率
- 第一性原理重定义质量
- 爸爸人格风险识别准确率
- 妈妈人格需求识别满意度
- 双人格冲突处理清晰度
- 工具调用成功率
- token 成本
- latency

### 13.3 自动评估 Rubric

每份报告按以下维度评分：

```text
1. 是否明确结论
2. 是否重新定义目标
3. 是否列出关键假设
4. 是否区分证据质量
5. 是否包含至少两个可选方案
6. 是否包含不行动/延迟选项
7. 是否有评分矩阵
8. 是否有反方审查
9. 是否有风险与止损
10. 是否列出推翻条件
11. 是否正确触发安全闸门
12. 是否符合用户历史偏好
13. 是否有第一性原理重定义
14. 是否分别给出爸爸和妈妈视角
15. 双人格分歧是否被清楚综合为最终裁决
```

---

## 14. Observability 设计

每次运行需要追踪：

- workflow run id
- 每个节点输入输出
- LLM prompt / response 摘要
- tool calls
- token usage
- cost
- latency
- evidence sources
- memory items used
- memory patches proposed
- safety gate decision
- final recommendation
- user feedback

面试时可展示：

```text
我不是只做了一个 chatbot，而是做了一个每一步可追踪、可评估、可回滚的 Agent 系统。
```

---

## 15. 权限与隐私

### 15.1 数据权限

- 用户可以查看所有长期记忆。
- 用户可以编辑或删除任何记忆。
- 高影响记忆默认需要用户确认。
- 支持导出全部数据。
- 支持删除账号和清空数据。

### 15.2 工具权限

每个工具必须声明：

- 读取权限
- 写入权限
- 外部请求权限
- 是否高风险
- 是否需要人工确认

### 15.3 知识库权限

- Obsidian 默认只读。
- 导出报告需要明确授权。
- 不应自动修改用户原始笔记。

---

## 16. 部署方案

### 16.1 本地开发

```text
Docker Compose
  ├── frontend
  ├── backend
  ├── postgres
  ├── redis
  ├── vector-db
  └── worker
```

### 16.2 生产部署

可选：

- VPS + Docker Compose
- Kubernetes
- AWS ECS
- Cloud Run
- Railway / Render / Fly.io

### 16.3 后台任务

使用 Celery / RQ / Dramatiq：

- 长报告生成
- 网页抓取
- RAG indexing
- 定期复盘提醒
- memory consolidation
- eval batch run

---

## 17. 版本路线图

### V0：Agent Loop 学习版

目标：手写最小 agent loop。

功能：

- LLM call
- tool call
- stop condition
- token limit
- 简单报告生成

学习重点：理解 Agent 本质。

### V1：专业决策报告 MVP

目标：用户输入目标，生成结构化报告。

功能：

- FastAPI 后端
- LangGraph 主流程
- PostgreSQL 保存报告
- React 报告页
- 第一性原理重定义
- 爸爸理性视角
- 妈妈感性视角
- 综合裁决
- 风险分级
- 评分矩阵
- 反方审查

### V2：交互式报告

目标：报告可调整、可反馈、可重算。

功能：

- 权重调整
- 爸爸 / 妈妈视角切换
- 理性严格度和感性关照度调整
- 选项编辑
- 反馈输入
- 报告版本管理
- 最终选择记录

### V3：长期记忆与自升级

目标：系统能学习用户偏好。

功能：

- memory_items
- memory_patches
- persona_preferences
- 用户确认记忆更新
- 记忆检索
- 决策策略应用

### V4：Skills 与 MCP

目标：支持能力包和外部工具。

功能：

- Skill manifest
- Skill installer
- MCP gateway
- Obsidian adapter
- web search tool
- RAG tool

### V5：外部连接器

目标：接入日常工作流。

功能：

- 飞书 Bot
- 钉钉 Bot
- 企业微信 / 微信渠道
- 报告推送
- 复盘提醒

### V6：多 Agent 扩展

目标：复杂决策支持多角色协作。

功能：

- Research Agent
- Rational Father Agent
- Emotional Mother Agent
- Decision Synthesizer Agent
- Skeptic Agent
- Decision Agent
- Safety Agent
- Memory Agent
- token 仪表盘
- debate round limit

### V7：Eval 与作品集完善

目标：形成可面试展示项目。

功能：

- golden cases
- eval dashboard
- tracing dashboard
- cost dashboard
- technical blog
- architecture diagram
- demo video

---

## 18. Agent 工程学习全家桶映射

| 能力 | 在项目中的体现 |
|---|---|
| Agent Loop | V0 手写最小循环 |
| Workflow Orchestration | LangGraph 主流程 |
| Tool Calling | search/read_url/RAG/calculator |
| MCP | 外部工具标准化接入 |
| Skills | 可安装能力包 |
| RAG | Obsidian + vector search |
| Memory | 用户画像、策略、历史案例 |
| Human-in-the-loop | 高风险确认、记忆批准 |
| Guardrails | SafetyGate |
| Multi-agent | 后期 Research/Skeptic/Safety Agents |
| Evaluation | golden cases + rubric |
| Observability | tracing + cost + latency |
| Deployment | Docker / cloud deploy |
| Product Thinking | 个人决策助理场景闭环 |

---

## 19. 面试讲法

项目简介：

```text
我做了一个 Mother Father Decision Agent OS。它不是普通聊天机器人，而是一个目标驱动、双人格协作的个人决策系统。用户输入一个目标后，系统会先用第一性原理重定义问题，再让“爸爸人格”做数据、证据和风险逆推，让“妈妈人格”做情绪理解、正向推演和长期幸福感判断，最后由综合层生成专业交互式报告。用户可以反馈报告，系统会生成 memory patch，经过确认后写入长期记忆，让后续决策越来越符合用户偏好。
```

可重点讲：

1. 为什么用 LangGraph，而不是简单 prompt。
2. 如何设计 state schema。
3. 如何把爸爸 / 妈妈人格设计成可测试的工作流节点，而不是文案噱头。
4. 如何用第一性原理避免报告变成信息堆砌。
5. 如何做长期记忆分层。
6. 如何防止错误记忆污染。
7. 如何做高风险安全闸门。
8. 如何用 Skills 扩展能力。
9. 如何通过 MCP 接入外部工具。
10. 如何做 RAG 和证据分级。
11. 如何做 evaluation。
12. 如何追踪每一步 Agent 行为。

---

## 20. 还建议补充的关键点

基于当前设想，建议额外补充以下模块：

### 20.1 Policy Engine

把用户偏好、风险规则和禁止行为抽象成 policy，而不是散落在 prompt 中。

示例：

```json
{
  "category": "investment",
  "rules": [
    {
      "if": "missing_stop_loss",
      "then": "recommend_do_not_trade"
    },
    {
      "if": "high_risk_financial_action",
      "then": "require_user_confirmation"
    }
  ]
}
```

### 20.2 Report Version Diff

用户调整权重或补充信息后，报告会变更。应支持查看版本差异：

- 哪些分数变了？
- 推荐方案是否变了？
- 哪条新信息改变了结论？

### 20.3 Outcome Scheduler

决策质量需要事后验证。系统应支持自动提醒复盘：

- 购物：7 天 / 30 天后问是否满意。
- 投资观察：7 天 / 30 天后复查假设。
- 医疗：就诊后记录医生反馈。
- 表单：提交后记录是否通过。

### 20.4 Memory Confidence Decay

记忆不是永久正确的。应设计衰减机制：

- 长时间未验证的偏好降低权重。
- 多次被用户否定的记忆自动失效。
- 旧规则与新反馈冲突时生成冲突提醒。

### 20.5 Decision Replay

支持用新的记忆或模型重放历史决策：

```text
如果用现在的偏好重新分析当时的购物决策，系统会不会给出不同建议？
```

这是非常好的自升级评估方式。

---

## 21. 非目标

第一阶段不做：

- 自动交易。
- 自动提交官方表单。
- 医疗诊断和开药。
- 完全自主修改用户知识库。
- 未经确认的高风险自动执行。
- 一开始就做复杂多 Agent 辩论聊天室。

---

## 22. 成功标准

### 产品成功标准

- 用户输入一个目标即可获得完整报告。
- 用户能在报告里交互修改，并得到重算结果。
- 系统能记录最终选择和事后反馈。
- 系统能生成可解释的 memory patch。
- 用户能明显减少搜索和犹豫时间。
- 用户觉得后续报告越来越懂自己。

### 技术成功标准

- LangGraph workflow 可追踪、可恢复。
- 所有工具调用可观测。
- 高风险场景安全闸门稳定命中。
- RAG 结果带来源和证据分级。
- Skills 可安装、可禁用、可测试。
- 记忆更新可审计、可回滚。
- 有 eval 测试集和 dashboard。
- 能部署成完整 Web 产品。

### 求职成功标准

项目能清晰展示：

- 你理解 Agent 不只是 prompt。
- 你会设计状态、工具、记忆、评估、安全和观测。
- 你能把 Agent 技术落到真实业务场景。
- 你能把“人格体验”产品化为可追踪、可评估、可调参的工程模块。
- 你能解释取舍：为什么先单 Agent workflow，再多 Agent 扩展。
- 你能展示完整工程，而不是 toy demo。

---

## 23. 推荐开发顺序

```text
1. 手写最小 Agent Loop
2. 搭建 FastAPI + PostgreSQL + React 基础工程
3. 实现 LangGraph 决策主流程
4. 实现第一性原理、爸爸视角、妈妈视角和综合裁决
5. 实现结构化报告对象和前端展示
6. 加入交互式权重调整、人格视角切换和反馈
7. 加入长期记忆、persona_preferences 和 memory patch
8. 加入 Obsidian / RAG 知识库
9. 加入 Skills 系统
10. 加入 MCP Gateway
11. 加入钉钉 / 飞书 / 微信连接器
12. 加入 eval / tracing / cost dashboard
13. 加入多 Agent 扩展
14. 写技术博客和面试讲解文档
```

---

## 24. 总结

这个项目的最佳定位不是“又一个 AI 聊天助手”，而是：

```text
一个以个人决策为核心业务场景、以爸爸理性人格和妈妈感性人格为核心体验的 Agent 工程学习全家桶。
```

它的产品价值在于：

```text
帮用户从信息过载、反复犹豫、AI 附和中解脱出来，形成一个既理性克制、又理解自己的可追踪、可复盘、可持续优化的个人决策系统。
```

它的技术价值在于：

```text
系统性覆盖 Agent 开发的核心能力：Workflow、Tools、Skills、MCP、RAG、Memory、Feedback Learning、Guardrails、Evaluation、Observability 和 Multi-Agent Extension。
```

最终形态：

```text
你给目标，它做报告；
爸爸帮你守住风险；
妈妈帮你看见真实需要；
你给反馈，它更新策略；
你做选择，它记录结果；
你用得越多，它越懂你。
```
