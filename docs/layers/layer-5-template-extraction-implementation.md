# Layer 5 模板提取实现

## 目标

从已验证的 testcase 和 keyword 图模式中提取可复用的 workflow 骨架，避免让 LLM 强行复制特定 case 的包装逻辑。

规范设计：[`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md)，章节 `6. Layer 5: Template Extraction`。

## 草案范围

- 使用 Layer 1 记录和 Layer 2 图事实。
- 区分 TAF 依赖的可信复用与纯逻辑 helper 的重新生成。
- 为 domain workflow 构建候选骨架。
- 包含必需步骤、可选步骤、禁止顺序和参考 case。

## 验证交接

Layer 5 设计定稿后再补充验证命令和预期结果。

## 学习记录

- 已解决的问题：
- 变更文件：
- 核心调用流：
- 关键字段：
- 验证命令：
- 预期结果：
- 常见失败模式：
- 评审问题：
