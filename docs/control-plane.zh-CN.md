# 人类控制面：如何驱动 Agent

这份文档面向使用者。读完后，你应当知道如何让 Agent 工作、如何判断它是否可信，
以及如何随时纠偏或停止。

## 1. 第一性原理

求职雷达不是“一次搜索”，而是一个长期观察任务：岗位会出现、修改、重复、关闭或
重新开放，你的目标也会变化。

因此系统只需要四个稳定部分：

1. **Goal**：持续要达成什么；
2. **Evidence**：结论依据什么；
3. **State**：上次看到了什么、发生了什么变化；
4. **Policy**：Agent 可以做到哪里，哪里必须停下来问你。

LLM 可以帮助理解语义，但不能代替事实、证据、状态机或权限检查。

## 2. 你真正控制什么

你不需要逐条命令 Agent 搜索哪些网站。你只需维护六类控制输入：

| 控制项 | 回答的问题 | 例子 |
|---|---|---|
| 画像 | 我真实会什么？ | 已确认的技能、经历、领域 |
| 个性与追求 | 什么环境让我长期发挥？ | 工作方式、价值、长期方向 |
| 目标 | 我想去哪里？ | 岗位方向、地点、行业 |
| 硬约束 | 什么一定不接受？ | 工作制度、外包、地点 |
| 软偏好 | 什么会影响排序？ | 公司阶段、成长空间 |
| 权限 | Agent 最多能做什么？ | 只读、允许本地写入、需要审批 |
| 反馈 | 哪些结果真的有用？ | 感兴趣、不合适、已联系 |

这些输入是长期事实源。Agent 可以提出修改建议，但不能擅自改写它们。

## 3. Agent 自动做什么

```mermaid
flowchart LR
    H["人：画像、目标、约束、权限"] --> G["长期 Goal"]
    G --> O["观察历史状态"]
    O --> P["制定本轮计划"]
    P --> C["发现与获取"]
    C --> V["去重与核验"]
    V --> A["匹配与风险分析"]
    A --> R["报告与证据"]
    R --> F["人的反馈"]
    F --> G
    H -->|"pause / stop"| S["停止执行，保留状态"]
```

每次唤醒形成一个可审计的 Run。关键步骤写入 checkpoint，单个来源失败不应中止
全局；任何事实都应能回到来源，未知信息保持未知。

## 4. 工程框架

工程只保留一条清晰的权力链：界面表达意图，控制面决定能否执行，确定性程序提交
结果。Agent 和 LLM 都不能跳过中间边界直接写数据库。

```text
人 / CLI / Web / 外部 Agent
             ↓
Goal / Plan / Policy / Approval / Checkpoint     控制面：决定做什么、能不能做
             ↓
Application Service                              提交边界：校验后才能写入
             ↓
Source / Normalize / Verify / Score / Report     数据面：确定性执行
             ↓
SQLite / Snapshot / Evidence                     本地事实与历史
```

代码相应分为五块：

| 目录 | 单一职责 |
|---|---|
| `agents/` | Goal、计划、运行、策略和工具编排 |
| `application/` | 用例与唯一合法写入入口 |
| `domain/` | 不依赖框架的事实、状态和规则 |
| `sources/` | 可独立失败的信息来源适配器 |
| `infrastructure/` | 数据库、网络、调度和通知实现 |

这个结构的目的不是“多分几层”，而是保证 Agent 可以更换，事实、权限和审计仍然成立。

## 5. 常规入口：ChatGPT/Codex 项目内对话

使用者不需要把求职任务翻译成 CLI。常规流程是：

1. 以当前仓库根目录创建 Codex 项目；
2. 在对应的 ChatGPT 项目中开启会话；
3. 用自然语言表达目标、事实、约束、授权和反馈；
4. Agent 读取项目规则，将私人数据写到仓库外，通过 CLI 驱动确定性能力；
5. Agent 在每个阶段汇报结果、证据、未知项和下一步。

第一次只需说：

```text
初始化我的 Agent Job Radar。按阶段问我，每阶段确认后再保存。
```

Agent 应按以下阶段推进并持久化确认状态：

```text
privacy → profile → targets → constraints → sources → policy → review
```

完整交互规则见 [ChatGPT/Codex 会话工作流](chat-workflow.zh-CN.md)。

### 关于“本地优先”的准确含义

画像、配置、数据库和报告默认持久化在本机仓库外；但你在 ChatGPT/Codex 会话中输入的
内容会按所使用模型服务和账户的数据策略处理。**本地文件不等于对话从未离开本机。**
高度敏感字段应避免输入，或改用满足自身隐私要求的模型 Provider／本地模型。

## 6. CLI 是 Agent 工具，不是主要用户界面

Agent 背后的基础控制仍保持三个动作：

```bash
agent-job-radar init
agent-job-radar start
agent-job-radar open
```

- `init`：建立空的私有工作区和控制状态；
- `start`：创建或恢复长期 Goal，让 Agent 按计划持续运行；
- `open`：查看运行状态、证据、岗位、变化和待审批事项。

此外，Agent 使用结构化命令判断对话进度，而不读取或回显全部个人内容：

```bash
agent-job-radar workspace status --json
agent-job-radar onboarding status --json
agent-job-radar onboarding confirm <stage>
```

`confirm` 只能在用户明确确认对应阶段后调用。

## 7. 当前 v0.1 的实际操作

### 第一步：初始化

```bash
uv run agent-job-radar init
```

命令只创建空的私有配置，不会把个人信息写入源码仓库。核心文件位于私有工作区：

```text
profile/candidate.yaml      真实能力和经历
profile/resume.md           私有简历原文
profile/personality.yaml    个性与工作方式
profile/pursuits.yaml       价值追求与长期方向
profile/evidence.yaml       个人事实证据
profile/portfolio.yaml      代表作品
config/targets.yaml         求职目标
config/constraints.yaml     硬约束与软偏好
config/sources.yaml         允许使用的来源
config/policy.yaml          权限和审批规则
state/agent-job-radar.sqlite 运行状态与审计
reports/                    本地报告
```

当前版本由 ChatGPT/Codex 中的外部 Agent 按 `AGENTS.md` 进行对话式初始化。Agent
暂时仍需更新私有工作区中的 YAML，再用 Schema、`doctor` 和 onboarding 状态命令
校验与记录确认；内置模型运行时尚未接管这段对话。

### 第二步：检查环境

```bash
uv run agent-job-radar doctor
```

只有 Python、工作区边界、配置 Schema 和数据库全部通过，才继续运行。

### 第三步：验证 Agent 计划与持久化

```bash
uv run agent-job-radar start --dry-run
```

当前命令会运行并保存：

```text
observe → plan → persist → report
```

它不会访问网络。真实的 `collect → normalize → verify → score` 从 Milestone 1 开始接入。

### 第四步：查看和控制

```bash
uv run agent-job-radar agent status
uv run agent-job-radar agent pause
uv run agent-job-radar agent resume
uv run agent-job-radar open
```

`pause` 停止后续运行但保留状态；`resume` 恢复 Goal；当前 `open` 打开最新本地运行
报告，动态看板尚未实现。

## 8. Agent 如何执行会话任务

外部 Agent 是操作入口，不是权限捷径。它应先读根目录的 `AGENTS.md`，再通过 CLI
或未来的 MCP 调用系统，不能直接修改 SQLite，也不能绕过 Policy。

可以直接这样对 Agent 说：

```text
请先阅读 AGENTS.md 和 docs/control-plane.zh-CN.md。
帮我初始化 Agent Job Radar。每次只询问当前阶段必要的信息，
区分“已确认、建议、未知”，先展示摘要并等待我确认，再写入私有工作区。
不要把个人数据写进仓库，不访问未授权来源，不执行任何外部动作。
完成后运行 doctor 和 start --dry-run，报告 Goal、Run、checkpoint 和下一步。
```

当真实采集能力接入后，可以把任务表达为长期目标，而不是一组网站操作：

```text
持续发现符合我画像和硬约束的机会。
优先核验官方来源，未知信息不要推断为满足。
只有高价值新增、重要变化、来源连续失败或需要审批时通知我。
不要投递、发信或联系任何人。
```

## 9. 如何判断 Agent 是否值得信任

检查五件事即可：

1. 每个事实是否有来源和获取时间；
2. Fit 与 Confidence 是否分开；
3. 未知信息是否明确显示为未知；
4. 失败来源是否显式报告；
5. 外部动作是否停在审批前。

只给结论、不给证据的推荐，不应进入最终报告。

## 10. 如何纠偏或停止

- 结果方向不对：修改目标或软偏好；
- 明显违反底线：补充硬约束，并要求历史岗位重新评分；
- 重复或噪声过多：提交反馈，不要直接改数据库；
- 来源不可信：禁用来源或降低其证据等级；
- 行为超出预期：立即 `agent pause`，检查 Policy 和审计记录；
- 不再求职：停止 Goal；保留还是删除私有数据由你决定。

系统不得因为一次反馈自行永久改写画像、约束或安全策略。
