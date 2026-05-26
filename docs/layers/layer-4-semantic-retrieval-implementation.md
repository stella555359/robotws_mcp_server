# Layer 4 语义检索实现

## 目标

结合 metadata filter、图事实以及后续的语义向量，检索相关 testcase、keyword、setup/teardown 和 workflow 上下文。

规范设计：[`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md)，章节 `5. Layer 4: Semantic Retrieval`。

## 草案范围

- 从 metadata 和 governance filter 开始。
- 将 Layer 2 图遍历结果作为检索信号。
- 仅在结构化事实稳定后加入语义检索。
- 将 vector search 作为补充手段，而不是唯一检索方法。

## 验证交接

Layer 4 设计定稿后再补充验证命令和预期结果。

## 学习记录

- 已解决的问题：
- 变更文件：
- 核心调用流：
- 关键字段：
- 验证命令：
- 预期结果：
- 常见失败模式：
- 评审问题：
