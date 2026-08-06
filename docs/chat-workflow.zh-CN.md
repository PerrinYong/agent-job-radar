# ChatGPT/Codex 会话工作流

这是 Agent Job Radar 的默认使用方式：仓库是公共引擎，ChatGPT/Codex 会话是人类
界面，仓库外的私有工作区保存个人事实和运行状态。

## 1. 创建项目

1. 克隆 `agent-job-radar`；
2. 将仓库根目录设为 Codex 项目根目录；
3. 在 ChatGPT 项目中使用该 Codex 项目开启会话；
4. 不要把简历、配置或报告复制进仓库目录。

根目录的 `AGENTS.md` 是 Agent 必须遵守的操作契约。

## 2. 第一次会话

发送：

```text
初始化我的 Agent Job Radar。
请先说明隐私边界，再按 privacy、profile、targets、constraints、
sources、policy、review 的顺序询问。每个阶段先给我摘要，
只有我明确确认后才能写入仓库外的私有工作区并记录确认。
```

Agent 应先运行初始化与结构化状态检查：

```bash
agent-job-radar init
agent-job-radar workspace status --json
agent-job-radar onboarding status --json
```

## 3. 分阶段填写

### privacy

Agent 说明三件事：私人文件保存位置、会话数据由模型服务策略管理、系统不会自动
投递或联系他人。用户明确接受后才记录确认。

### profile

个人配置按职责拆开保存：

```text
profile/candidate.yaml    能力、经历、项目与成果
profile/resume.md         原始或整理后的私有简历
profile/personality.yaml  个性、工作方式、优势、能量来源与消耗项
profile/pursuits.yaml     价值追求、长期方向、希望产生的影响与生活目标
profile/evidence.yaml     对个人事实的证据引用
profile/portfolio.yaml    代表作品
```

只收集岗位判断真正需要的信息。身份信息默认最小化，不要求身份证号、精确住址等无关
字段。个性和追求是用户自述，不应被包装成客观测评结论。

### targets

明确目标岗位族、地点和行业。至少确认一个岗位方向。

### constraints

分别确认硬约束、软偏好和仍未知的边界。未知不等于接受，也不等于拒绝。

### sources

确认允许访问的公开来源、人工导入来源和域名范围。需要登录的来源不得默认启用。

### policy

确认自主性等级和审批规则。自动投递保持禁止，发信和使用认证浏览器必须停下来询问。

### review

Agent 展示不含多余敏感信息的总览，用户最终确认后运行：

```bash
agent-job-radar doctor
agent-job-radar start --dry-run
agent-job-radar agent status
```

## 4. Agent 每轮对话的固定协议

```text
理解意图
→ 检查 workspace/onboarding/goal 状态
→ 说明本轮计划、读取范围、写入范围和停止条件
→ 只询问当前步骤缺失的信息
→ 区分已确认事实、Agent 建议和未知项
→ 等待用户确认
→ 写入私有工作区并通过 Schema/Policy 校验
→ 执行阶段任务
→ 汇报证据、变化、失败、checkpoint 和下一步
```

Agent 每次最多提出少量相关问题，优先复用已经确认的信息，不要求用户反复粘贴简历。

## 5. 后续常见会话

### 执行

```text
启动长期求职雷达。
立即执行一轮，优先检查官方来源。
只处理我刚导入的岗位，不访问外部来源。
配置 Gmail 日报通知；先给配置草稿，不要发送测试邮件。
配置 163 邮箱或企业微信群日报；凭据只引用环境变量，先不要发送测试消息。
检查通知渠道状态，经我确认后发送一封测试邮件。
```

### 查看与解释

```text
最近有哪些岗位值得我看？按证据强度排序。
解释为什么推荐这个岗位，哪些是事实，哪些仍然未知？
这次运行用了哪些来源，哪里失败了？
```

### 反馈与纠偏

```text
这个岗位不合适，原因是纯实施；将它记为硬约束反馈。
我现在更关注平台工程，请先给出配置变更草稿，不要直接覆盖。
暂停 Agent，解释最近一次决策。
```

## 6. 当前版本边界

v0.1 已实现私有工作区、对话阶段状态、结构化状态输出、Goal/Run/Step、Policy、
checkpoint、SQLite、dry-run，以及报告后的 Gmail/163/Outlook SMTP、飞书、企业微信
群机器人和 Telegram 通知。真实来源采集、内置长期后台运行、LLM 匹配和动态看板仍在
后续里程碑。

因此当前会话可以完成配置、确认和控制面验证，但不能声称已经自动发现了真实岗位。
