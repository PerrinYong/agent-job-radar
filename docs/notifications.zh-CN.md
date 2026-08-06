# 报告与通知

每次 Run 先生成本地报告，再由 Notification Service 投递。通知失败不会删除报告，也
不会把成功的 Run 改写成失败；每个渠道的成功、失败和安全错误码都会进入审计。

```text
Windows Task Scheduler
        ↓
agent-job-radar run once --trigger schedule
        ↓
Agent Runtime → Report Generator → Notification Service
                                      ├─ Gmail / SMTP
                                      ├─ Outlook / SMTP AUTH
                                      ├─ 飞书自定义机器人
                                      └─ Telegram Bot
```

## 1. 私有配置

配置文件位于仓库外私有工作区的 `config/notifications.yaml`。邮箱地址可以保存在该
私有文件中；密码、App Password、Webhook 和 Bot Token 只能通过环境变量引用。

默认关闭：

```yaml
schema_version: "1"
enabled: false
send_on_dry_run: false
subject_prefix: "[Agent Job Radar]"
report_title: "上海 AI 求职日报"
channels: []
```

Agent 可以在会话中帮助生成配置草稿，但启用渠道和发送测试都必须得到用户明确确认。

## 2. Gmail SMTP

```yaml
enabled: true
send_on_dry_run: false
subject_prefix: "[Agent Job Radar]"
report_title: "上海 AI 求职日报"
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

`gmail_smtp` 固定使用 `smtp.gmail.com`；STARTTLS 默认为 587，SSL 默认为 465。当前
实现支持 SMTP 用户名和 App Password，不实现 Google OAuth。应按账号安全策略判断
是否适合使用 App Password。

## 3. Outlook / Microsoft 365

将类型改为 `outlook_smtp`：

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
AUTH 或 Basic Auth；当前 Provider 不实现 OAuth，若账号策略不允许，应改用其他渠道，
而不是降低租户安全策略。

## 4. 飞书机器人

```yaml
channels:
  - id: feishu-daily
    type: feishu
    enabled: true
    webhook_url_env: AGENT_JOB_RADAR_FEISHU_WEBHOOK_URL
```

环境变量保存完整的自定义机器人 Webhook。Webhook 相当于凭据，不得进入 Git、日志或
聊天截图。Provider 只接受飞书/Lark 官方 HTTPS 域名。当前发送纯文本报告，适合单向
群通知。

## 5. Telegram

```yaml
channels:
  - id: telegram-daily
    type: telegram
    enabled: true
    bot_token_env: AGENT_JOB_RADAR_TELEGRAM_BOT_TOKEN
    chat_id_env: AGENT_JOB_RADAR_TELEGRAM_CHAT_ID
```

Provider 调用 Bot API 的 `sendMessage`。文本按 Telegram 单条消息上限截断，完整报告
仍保存在本地。

## 6. 检查与测试

```bash
agent-job-radar doctor
agent-job-radar notification status
agent-job-radar notification test
```

`status` 只显示环境变量是否存在，不显示值。`test` 会产生真实外部消息，Agent 只有在
用户明确要求后才能执行。

## 7. Windows Task Scheduler

任务计划程序只负责定时唤醒，不保存 Agent 状态，也不生成报告内容。

使用已安装的 CLI 时，将任务操作设置为：

```text
程序：agent-job-radar.exe 的绝对路径
参数：run once --trigger schedule
```

开发环境可以使用 `uv.exe`，参数为：

```text
run agent-job-radar run once --trigger schedule
```

并把“起始于”设为仓库根目录。任务应使用拥有私有工作区和环境变量的同一 Windows
用户运行。不要把 SMTP 密码、Webhook 或 Token 写进任务参数。

首次启用前，先在同一用户环境中运行 `doctor`、`notification status` 和一次经确认的
`notification test`。

## 8. 隐私与官方参考

通知是外部副作用：发送后，报告内容会离开本机并受邮件或聊天平台的数据策略管理。
只应向用户明确配置的地址或群组投递，敏感报告可只保留本地。

- [Google Workspace：应用使用 Gmail SMTP](https://support.google.com/a/answer/176600)
- [Microsoft：Exchange Online SMTP AUTH](https://learn.microsoft.com/en-us/Exchange/clients-and-mobile-in-exchange-online/authenticated-client-smtp-submission)
- [飞书：自定义机器人使用指南](https://open.feishu.cn/document/ukTMukTMukTM/ucTM5YjL3ETO24yNxkjN)
- [Telegram Bot API：sendMessage](https://core.telegram.org/bots/api#sendmessage)
