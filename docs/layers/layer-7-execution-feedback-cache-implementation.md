# Layer 7 执行反馈缓存实现

## 目标

记录真实执行反馈，使后续检索、治理、验证和模板选择能够从稳定模式与不稳定模式中学习。

规范设计：[`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md)，章节 `8. Layer 7: Execution Feedback Cache`。

## 草案范围

- 等核心 scanner、graph、governance、retrieval、template 和 validation 层稳定后再推进。
- 后续来源可以包括 Jenkins log、Robot output、Allure report、CI result、failure classification 和 testline metadata。
- 使用反馈进行排序、告警、规避 flaky keyword，以及提出自愈建议。

## 验证交接

Layer 7 设计定稿后再补充验证命令和预期结果。

## 学习记录

- 已解决的问题：
- 变更文件：
- 核心调用流：
- 关键字段：
- 验证命令：
- 预期结果：
- 常见失败模式：
- 评审问题：
