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

## 5. 三个日常命令

产品的目标使用方式只有三个入口：

```bash
agent-job-radar init
agent-job-radar start
agent-job-radar open
```

- `init`：建立私有画像、目标、约束、来源和权限；
- `start`：创建或恢复长期 Goal，让 Agent 按计划持续运行；
- `open`：查看运行状态、证据、岗位、变化和待审批事项。

这是目标体验。当前 v0.1 只完整实现控制面骨架，实际可执行流程见下一节。

## 6. 当前 v0.1 的实际操作

### 第一步：初始化

```bash
uv run agent-job-radar init
```

命令只创建空的私有配置，不会把个人信息写入源码仓库。核心文件位于私有工作区：

```text
profile/candidate.yaml      真实能力和经历
config/targets.yaml         求职目标
config/constraints.yaml     硬约束与软偏好
config/sources.yaml         允许使用的来源
config/policy.yaml          权限和审批规则
state/agent-job-radar.sqlite 运行状态与审计
reports/                    本地报告
```

当前版本尚无对话式初始化向导，需要直接编辑这些 YAML；后续 `init` 会让 Agent 通过
简历或对话生成候选草稿，并要求你确认后再保存。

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

## 7. 如何让 Codex 等外部 Agent 帮你操作

外部 Agent 是操作入口，不是权限捷径。它应先读根目录的 `AGENTS.md`，再通过 CLI
或未来的 MCP 调用系统，不能直接修改 SQLite，也不能绕过 Policy。

可以直接这样对 Agent 说：

```text
请先阅读 AGENTS.md 和 docs/control-plane.zh-CN.md。
帮我初始化并检查 Agent Job Radar。
个人数据只能写入仓库外的私有工作区；先说明将读取和写入什么。
先运行 doctor 和 start --dry-run，不访问未授权来源，不执行任何外部动作。
最后报告 Goal、Run、checkpoint、未知项和下一步。
```

当真实采集能力接入后，可以把任务表达为长期目标，而不是一组网站操作：

```text
持续发现符合我画像和硬约束的机会。
优先核验官方来源，未知信息不要推断为满足。
只有高价值新增、重要变化、来源连续失败或需要审批时通知我。
不要投递、发信或联系任何人。
```

## 8. 如何判断 Agent 是否值得信任

检查五件事即可：

1. 每个事实是否有来源和获取时间；
2. Fit 与 Confidence 是否分开；
3. 未知信息是否明确显示为未知；
4. 失败来源是否显式报告；
5. 外部动作是否停在审批前。

只给结论、不给证据的推荐，不应进入最终报告。

## 9. 如何纠偏或停止

- 结果方向不对：修改目标或软偏好；
- 明显违反底线：补充硬约束，并要求历史岗位重新评分；
- 重复或噪声过多：提交反馈，不要直接改数据库；
- 来源不可信：禁用来源或降低其证据等级；
- 行为超出预期：立即 `agent pause`，检查 Policy 和审计记录；
- 不再求职：停止 Goal；保留还是删除私有数据由你决定。

系统不得因为一次反馈自行永久改写画像、约束或安全策略。
