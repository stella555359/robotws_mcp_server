# Layer 3 治理引擎实现

## 目标

在上下文进入检索、生成之前，以及验证过程中，应用确定性的 profile、domain、resource、keyword 和 sequence 规则。

规范设计：[`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md)，章节 `4. Layer 3: Governance Engine`。

## 草案范围

- 消费 Layer 1 边界字段和 Layer 2 图事实。
- 过滤 `is_allowed=false` 的记录。
- 强制执行 domain 边界和 allowed resource 边界。
- 解释上下文为什么被允许或被过滤。
- 将策略决策保持在 scanner 之外。

## 验证交接

Layer 3 设计定稿后再补充验证命令和预期结果。

## 学习记录

- 已解决的问题：
- 变更文件：
- 核心调用流：
- 关键字段：
- 验证命令：
- 预期结果：
- 常见失败模式：
- 评审问题：
