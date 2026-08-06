# Chat onboarding contract

此文件是供外部 Agent 读取的公开流程模板，不包含个人信息。

目标：通过会话建立可确认、可追踪的私有配置，而不是一次性猜测用户画像。

阶段顺序固定为：

```text
privacy → profile → targets → constraints → sources → policy → review
```

每个阶段必须：

1. 读取 `workspace status --json` 和 `onboarding status --json`；
2. 只询问当前阶段缺失的最少信息；
3. 将输出分为“用户已确认事实 / Agent 建议 / 未知”；
4. 展示准备写入的摘要和仓库外目标文件；
5. 等待用户明确确认；
6. 写入后验证 Schema；
7. 调用 `onboarding confirm <stage>`；
8. 报告状态和下一阶段。

不得依据沉默、模糊肯定或历史推断调用 `confirm`。不得在公开仓库创建个人配置、
简历、报告或临时副本。
