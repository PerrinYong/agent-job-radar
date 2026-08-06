# Agent Job Radar

一个以 Codex 会话为运行时、本地优先、面向中国大陆的个人求职市场情报项目。

你直接告诉 Agent：你是谁、想找什么、不能接受什么。Agent 自主选择工具，持续发现、
核验、分析和整理机会；系统不自动投递，也不自动联系招聘者。

## 一分钟开始

1. 克隆仓库；
2. 在 ChatGPT/Codex 桌面应用中把仓库根目录设为本地项目主目录；
3. 在项目中新建会话；
4. 发送：

```text
初始化我的 Agent Job Radar。个人数据只保存到仓库外；
先说明隐私边界，再通过对话了解我的画像、目标、约束、来源和权限。
```

`AGENTS.md` 是 Agent 自动读取的入口。无需先运行脚本，也不存在负责启动 Agent 的
`start` 命令。

## 工程如何工作

```text
你发送目标
    ↓
Codex 项目会话                         真正的 Agent Runtime
    ↓ 自动读取
AGENTS.md + 工程文档 + 私有状态         上下文与边界
    ↓ 自主选择
Codex 原生工具 + 可选 Python CLI         执行能力
    ↓
证据、私有状态、报告与可选通知
```

它类似一个作用于整个项目的 Skill：仓库提供知识、约束和工具，Agent 负责理解情境和
规划执行。程序不会再套一层脚本去调用 Agent，也不会硬编码固定 Agent Loop。

## 个人数据

仓库只提交个人配置的结构，不提交真实值。首次初始化后，简历、能力经历、个性、追求、
求职目标、约束、证据、反馈和报告都保存在仓库外的私有工作区。程序拒绝把私有工作区
放在 Git 仓库内。

Windows 默认位置为 `%LOCALAPPDATA%\Agent Job Radar`，Linux/macOS 默认为
`~/.local/share/agent-job-radar`。

## 当前已经提供

- `AGENTS.md` 驱动的 Codex 项目会话协议；
- 仓库外私有工作区与个人资料 Schema；
- 脱敏状态、初始化确认和最小 Goal 状态；
- Agent 报告目录与本地打开能力；
- Gmail、163 邮箱、Outlook、飞书、企业微信和 Telegram 通知；
- 隐私扫描、配置检查和合成测试。

真实岗位来源适配器、固定评分程序、内置模型运行时和 Web 看板尚未实现。现阶段由
Codex 会话中的 Agent 使用自身浏览、搜索和文件工具完成研究与分析。

## 可选工具

这些命令主要给 Agent 使用，不是人类必须学习的工作流：

```bash
uv sync --extra dev
uv run agent-job-radar init
uv run agent-job-radar workspace status --json
uv run agent-job-radar doctor
uv run agent-job-radar goal status
uv run agent-job-radar notification status
uv run agent-job-radar open
```

周期任务应在 ChatGPT/Codex 中创建 Scheduled Task，直接执行项目目标；不要用 Windows
Task Scheduler 运行 Python 脚本来“启动 Agent”。

## 文档

- [Codex 会话工作流](docs/chat-workflow.zh-CN.md)
- [人类控制面](docs/control-plane.zh-CN.md)
- [报告与通知](docs/notifications.zh-CN.md)
- [已实现架构](docs/development/architecture.md)
- [数据边界](docs/privacy/data-boundary.md)
- [Agent 入口](AGENTS.md)
