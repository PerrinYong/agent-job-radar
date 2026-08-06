# Agent Job Radar

一个由长期目标驱动、本地优先、面向中国大陆的个人求职市场情报 Agent。

它持续回答一个问题：**现在有哪些真实岗位值得你花时间看，为什么？**

你负责定义事实、目标、边界和权限；Agent 负责持续发现、去重、核验、分析、追踪
变化并生成报告。系统不自动投递，也不自动联系招聘者。

**常规入口是 ChatGPT/Codex 项目中的会话，不是终端。** 将当前仓库根目录设为
Codex 项目根目录，然后通过对话完成个人信息填写、配置确认、任务启动和结果反馈。
CLI 是 Agent 背后的确定性执行接口，也是开发和故障排查入口。

## 常规使用

1. 克隆仓库，用当前仓库根目录创建 Codex 项目；
2. 在 ChatGPT 项目中开启一个会话；
3. 对 Agent 说：

```text
初始化我的 Agent Job Radar。请按项目约定分阶段询问，
个人数据只写入仓库外的私有工作区，每一阶段经我确认后再保存。
```

Agent 应依次完成隐私确认、画像、目标、约束、来源、权限和最终复核。以后可以直接说：

```text
启动我的长期求职雷达。
立即执行一轮，并解释本轮计划。
查看最近值得关注的岗位和证据。
这个岗位不合适，原因是工作制度；请用于后续排序。
暂停所有自动任务。
```

详细会话协议见 [ChatGPT/Codex 会话工作流](docs/chat-workflow.zh-CN.md)。

## 个人配置放在哪里

仓库提交个人配置的**结构**，不提交个人配置的**值**。公开目录
[`workspace-template/`](workspace-template/) 说明文件布局；`init` 在仓库外创建真实私有
工作区，用于保存简历、能力经历、个性与工作方式、价值追求、求职目标、约束、证据、
作品集、反馈和报告。重复运行 `init` 只补充缺失文件，不覆盖已有个人信息。

## 一分钟理解

| 你控制 | Agent 自动完成 | Agent 不会做 |
|---|---|---|
| 个人事实与能力 | 发现和整理岗位 | 伪造或补齐未知事实 |
| 想找什么 | 去重、核验和变化追踪 | 绕过登录、验证码或访问限制 |
| 不能接受什么 | 匹配分析和证据归档 | 自动发信、联系招聘者或投递 |
| 可以执行到哪一级 | checkpoint、失败恢复和报告 | 自行提高权限 |
| 哪些结果有用 | 根据反馈调整后续排序 | 把搜索摘要当作岗位事实 |

最小工作模型：

```text
画像 + 目标 + 约束 + 权限
            ↓
         长期 Goal
            ↓
发现 → 去重 → 核验 → 分析 → 追踪 → 报告
            ↑                         ↓
            └────── 你的反馈 ─────────┘
```

完整的人类操作说明只需读一份：
[人类控制面：如何驱动 Agent](docs/control-plane.zh-CN.md)。

## 当前能运行什么

当前版本是 **v0.1 / Milestone 0：控制面骨架**。

已经实现：仓库外私有工作区、结构化配置、Goal/Run/Step、SQLite、策略与审批边界、
checkpoint、运行报告、CLI、隐私检查和审计记录。

已经实现报告后的 Gmail、163 邮箱、Outlook SMTP，以及飞书、企业微信群机器人和
Telegram 通知 Provider；同时提供适合 Windows Task Scheduler 的 one-shot Run 入口。

尚未实现：真实网络来源采集、内置长期后台进程、LLM 匹配分析和动态 Web 看板。因此
当前的 `start --dry-run` 验证的是控制面，不会抓取岗位。路线图能力不会被描述成现成功能。

## 开发和诊断

要求：Python 3.12+、`uv`。

```bash
uv sync --extra dev
uv run agent-job-radar init
uv run agent-job-radar workspace status --json
uv run agent-job-radar onboarding status --json
uv run agent-job-radar start --dry-run
uv run agent-job-radar agent status
uv run agent-job-radar doctor
```

`init` 在仓库外创建私有工作区。Windows 默认为
`%LOCALAPPDATA%\Agent Job Radar`，Linux/macOS 默认为
`~/.local/share/agent-job-radar`。程序拒绝在 Git 仓库中存放个人资料。

## 文档入口

- 使用者：[人类控制面](docs/control-plane.zh-CN.md)
- 会话入口：[ChatGPT/Codex 会话工作流](docs/chat-workflow.zh-CN.md)
- 报告通知：[邮件、飞书、企业微信、Telegram 与 Windows 调度](docs/notifications.zh-CN.md)
- Agent：[Agent 操作契约](AGENTS.md)
- 开发者：[已实现架构](docs/development/architecture.md)
- 隐私：[数据边界](docs/privacy/data-boundary.md)
- 安全：[SECURITY.md](SECURITY.md)
