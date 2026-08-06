# Agent Job Radar

一个由长期目标驱动、本地优先、面向中国大陆的个人求职市场情报 Agent。

它持续回答一个问题：**现在有哪些真实岗位值得你花时间看，为什么？**

你负责定义事实、目标、边界和权限；Agent 负责持续发现、去重、核验、分析、追踪
变化并生成报告。系统不自动投递，也不自动联系招聘者。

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

尚未实现：真实网络来源采集、长期后台进程、LLM 匹配分析、通知投递和动态 Web
看板。因此当前的 `start --dry-run` 验证的是控制面，不会抓取岗位。路线图能力不会被
描述成现成功能。

## 开始使用

要求：Python 3.12+、`uv`。

```bash
uv sync --extra dev
uv run agent-job-radar init
uv run agent-job-radar start --dry-run
uv run agent-job-radar agent status
uv run agent-job-radar doctor
```

`init` 在仓库外创建私有工作区。Windows 默认为
`%LOCALAPPDATA%\Agent Job Radar`，Linux/macOS 默认为
`~/.local/share/agent-job-radar`。程序拒绝在 Git 仓库中存放个人资料。

## 文档入口

- 使用者：[人类控制面](docs/control-plane.zh-CN.md)
- Agent：[Agent 操作契约](AGENTS.md)
- 开发者：[已实现架构](docs/development/architecture.md)
- 隐私：[数据边界](docs/privacy/data-boundary.md)
- 安全：[SECURITY.md](SECURITY.md)

