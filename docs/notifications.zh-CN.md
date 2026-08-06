# 报告与通知

通知是 Agent 可以选择使用的确定性工具，不是 Agent Runtime。

```text
Codex 会话中的 Agent
        ↓ 研究、分析并先保存
私有工作区 reports/*.md
        ↓ 可选调用 notification send-report
Notification Service
        ├─ Gmail / 163 / Outlook / SMTP
        ├─ 飞书 / 企业微信
        └─ Telegram
```

通知失败不会删除本地报告。渠道相互隔离，审计只保存渠道 ID、安全错误码和成功状态。

## 私有配置

配置位于仓库外私有工作区的 `config/notifications.yaml`：

```yaml
schema_version: "1"
enabled: false
subject_prefix: "[Agent Job Radar]"
report_title: "上海 AI 求职日报"
channels: []
```

邮箱地址可以保存在私有配置中；密码、授权码、Webhook 和 Bot Token 只能通过环境变量
引用。完整凭据不得进入 Git、报告、日志或聊天截图。

Agent 可以在会话中帮助生成配置。只有用户启用配置后，Agent 才能把报告发送到这些
渠道。`notification test` 始终要求用户明确请求真实测试消息。

## Gmail SMTP

```yaml
channels:
  - id: gmail-daily
    type: gmail_smtp
    enabled: true
    security: starttls
    username_env: AGENT_JOB_RADAR_SMTP_USERNAME
    password_env: AGENT_JOB_RADAR_SMTP_PASSWORD
    from_address: user@example.com
    to_addresses: [user@example.com]
```

`gmail_smtp` 使用 `smtp.gmail.com`；STARTTLS 默认为 587，SSL 默认为 465。当前工具支持
SMTP 用户名和 App Password，不实现 Google OAuth。

## 163 邮箱

```yaml
channels:
  - id: netease-163-daily
    type: netease_163_smtp
    enabled: true
    username_env: AGENT_JOB_RADAR_163_SMTP_USERNAME
    password_env: AGENT_JOB_RADAR_163_SMTP_AUTH_CODE
    from_address: your-163-address@example.com
    to_addresses: [user@example.com]
```

`from_address` 是公开文档占位符，使用时替换成真实完整的 163 邮箱地址。
`netease_163_smtp` 使用 `smtp.163.com`，默认 SSL/465；密码环境变量保存客户端授权码，
不是网页邮箱登录密码。

## Outlook / Microsoft 365

```yaml
channels:
  - id: outlook-daily
    type: outlook_smtp
    enabled: true
    security: starttls
    username_env: AGENT_JOB_RADAR_SMTP_USERNAME
    password_env: AGENT_JOB_RADAR_SMTP_PASSWORD
    from_address: user@example.com
    to_addresses: [user@example.com]
```

该预设使用 `smtp.office365.com:587` 和 STARTTLS。Microsoft 365 租户可能禁用 SMTP
AUTH 或 Basic Auth；当前工具不实现 OAuth。账号策略不允许时，应选择其他通知渠道。

## 飞书机器人

```yaml
channels:
  - id: feishu-daily
    type: feishu
    enabled: true
    webhook_url_env: AGENT_JOB_RADAR_FEISHU_WEBHOOK_URL
```

Provider 只接受飞书/Lark 官方 HTTPS 域名。Webhook 相当于凭据。

## 企业微信群机器人

“微信通知”指企业微信的“消息推送（原群机器人）”，不接入个人微信客户端。模拟登录
或非官方协议会扩大账号安全和封禁风险。

```yaml
channels:
  - id: wecom-daily
    type: wecom
    enabled: true
    webhook_url_env: AGENT_JOB_RADAR_WECOM_WEBHOOK_URL
```

Provider 只接受
`https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=...`，并按企业微信 2048 字节上限
截断单条文本；完整报告仍保存在本地。

## Telegram

```yaml
channels:
  - id: telegram-daily
    type: telegram
    enabled: true
    bot_token_env: AGENT_JOB_RADAR_TELEGRAM_BOT_TOKEN
    chat_id_env: AGENT_JOB_RADAR_TELEGRAM_CHAT_ID
```

Provider 调用 Bot API 的 `sendMessage`，并按单条消息上限截断。

## Agent 如何使用工具

状态检查不会发送消息，也不会显示环境变量值：

```bash
agent-job-radar notification status
```

报告由 Agent 写入私有 `reports/` 后，可以发送：

```bash
agent-job-radar notification send-report report-name.md
```

工具只接受私有 `reports/` 内的 Markdown 文件，不能把仓库文件或任意系统文件当成报告
发送。它不创建报告、不执行搜索，也不启动 Agent。

测试命令会产生真实外部消息：

```bash
agent-job-radar notification test
```

## 定时报告

在 ChatGPT/Codex 中创建 Scheduled Task，让任务直接回到当前项目会话或新建独立任务。
任务提示应要求 Agent：检查私有状态、完成研究、先保存报告，再按已启用渠道通知。

不要使用 Windows Task Scheduler 调用 Python CLI 来“运行 Agent”；CLI 只能处理已经由
Agent 决定并准备好的确定性操作。

## 官方参考

- [Google Workspace：应用使用 Gmail SMTP](https://support.google.com/a/answer/176600)
- [网易邮箱：客户端协议与服务器参数](https://help.mail.163.com/faq.do?m=list&categoryID=90)
- [Microsoft：Exchange Online SMTP AUTH](https://learn.microsoft.com/en-us/Exchange/clients-and-mobile-in-exchange-online/authenticated-client-smtp-submission)
- [飞书：自定义机器人使用指南](https://open.feishu.cn/document/ukTMukTMukTM/ucTM5YjL3ETO24yNxkjN)
- [企业微信：消息推送配置说明](https://developer.work.weixin.qq.com/document/path/91770)
- [Telegram Bot API：sendMessage](https://core.telegram.org/bots/api#sendmessage)
- [Codex Scheduled tasks](https://learn.chatgpt.com/docs/automations)
