# Layer 6 验证引擎实现

## 目标

在生成的 Robot Framework testcase 文本交给用户或测试执行之前，对其进行验证。

规范设计：[`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md)，章节 `7. Layer 6: Validation Engine`。

## 草案范围

- 复用 Robot Framework AST 解析来处理生成的 Robot 文本。
- 检查语法、必需 section、keyword 是否存在、resource import、arguments、variables、domain boundary 和 forbidden pattern。
- 生成结构化验证报告，供 Cursor 用于修正。

## 验证交接

Layer 6 设计定稿后再补充验证命令和预期结果。

## 学习记录

- 已解决的问题：
- 变更文件：
- 核心调用流：
- 关键字段：
- 验证命令：
- 预期结果：
- 常见失败模式：
- 评审问题：
