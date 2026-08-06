# Codex 会话工作流

Agent Job Radar 的运行方式是：把整个仓库作为 Codex 本地项目提供给 Agent，
`AGENTS.md` 是自动发现的入口；用户在项目中新建会话，直接发送目标。

项目脚本不会创建、启动或编排 Agent。它们只是 Agent 在需要确定性能力时可选用的工具。

## 第一次使用

1. 克隆仓库；
2. 在 ChatGPT/Codex 桌面应用中把仓库根目录设为本地项目的主目录；
3. 在该项目中新建会话；
4. 发送：

```text
初始化我的 Agent Job Radar。先说明隐私边界，再通过对话了解我的画像、
目标、约束、来源和权限。个人数据只保存到仓库外；每次写入前先给我摘要确认。
```

Codex 会自动读取根目录的 `AGENTS.md`。用户不需要先运行 CLI，也不需要告诉 Agent
应该调用哪个脚本。

## 日常任务

直接描述结果，不要编写命令流程：

```text
根据我的目标检查本周新增的上海 AI Agent 岗位，优先官方来源。
整理我刚给出的岗位，去重并说明哪些事实仍然未知。
生成今天的求职雷达报告，保存到私有工作区；使用已启用渠道通知我。
这个岗位不合适，因为没有架构决策权；记录反馈并调整后续判断。
暂停这个长期目标。
```

Agent 自己决定计划、来源、浏览方式和工具组合。仓库只约束隐私、证据、权限和外部
副作用，不规定固定步骤。

## 初始化边界

隐私确认必须发生在个人信息收集之前，最终复核必须发生在所有配置领域确认之后。
中间的 `profile / targets / constraints / sources / policy` 没有强制顺序，Agent 应根据
当前对话选择最自然、信息需求最小的下一项。

每次保存前，Agent 都应区分：

- 用户已确认事实；
- Agent 建议；
- 未知项。

用户明确确认后，Agent 才写入仓库外私有工作区并记录该领域确认。

## 定时执行

需要日报或周期检查时，在 ChatGPT/Codex 中创建 Scheduled Task，让定时任务直接执行
同一个项目目标。需要延续上下文时使用当前会话的定时任务；每轮应独立时使用独立任务。

不要用 Windows Task Scheduler 启动项目脚本来“运行 Agent”。CLI 不包含 Agent Runtime。

参考：[Codex Projects and chats](https://learn.chatgpt.com/docs/projects)；
[Codex Scheduled tasks](https://learn.chatgpt.com/docs/automations)。

## Agent 可选工具

Agent 可能使用以下命令，但它们不是人类操作流程：

```text
agent-job-radar init                         创建私有工作区
agent-job-radar workspace status --json      获取脱敏状态
agent-job-radar onboarding confirm <area>    记录明确确认
agent-job-radar doctor                       校验边界和配置
agent-job-radar goal pause|resume             保存长期目标状态
agent-job-radar notification send-report ... 投递已生成报告
```

若 Codex 原生工具更直接，Agent 可以不调用这些命令。

## 当前能力边界

当前工程已经提供私有工作区、画像与配置 Schema、脱敏状态、最小 Goal 状态、报告目录和
通知 Provider。真实岗位采集适配器、固定评分程序和内置模型运行时都未实现；现阶段由
Codex 会话中的 Agent 使用自身工具完成研究与分析。
