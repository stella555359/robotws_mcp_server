# RobotWS MCP 7-Layer Architecture Spec

本文档记录 `RobotWS MCP Server` 的长期架构方向。

当前项目不应只定位为 RobotWS 文本检索工具，而应演进为：

```text
RobotWS Test Knowledge Graph + Generation Context + Validation Engine
```

目标是让 Cursor/LLM 在生成 Robot Framework testcase 时，不只是看到相似文本，而是理解 SG6 测试工程中的 domain、resource boundary、keyword dependency、workflow state、template pattern 和验证规则。

## 1. 总体分层

```text
Layer 1: Repository Scanner
Layer 2: Keyword Knowledge Graph
Layer 3: Governance Engine
Layer 4: Semantic Retrieval
Layer 5: Template Extraction
Layer 6: Validation Engine
Layer 7: Execution Feedback Cache
```

推荐数据流：

```mermaid
flowchart TD
    Robotws["robotws repository"] --> Scanner["Layer 1 Repository Scanner"]
    Scanner --> Metadata["Structured Metadata"]
    Metadata --> KeywordGraph["Layer 2 Keyword Knowledge Graph"]
    Metadata --> Governance["Layer 3 Governance Engine"]
    KeywordGraph --> Retrieval["Layer 4 Semantic Retrieval"]
    Governance --> Retrieval
    Retrieval --> Templates["Layer 5 Template Extraction"]
    Templates --> Context["Generation Context"]
    Context --> Cursor["Cursor LLM"]
    Cursor --> GeneratedCase["Generated Robot Case"]
    GeneratedCase --> Validation["Layer 6 Validation Engine"]
    Validation --> Feedback["Layer 7 Execution Feedback Cache"]
    Feedback --> Retrieval
    Feedback --> Governance
```

## 2. Layer 1: Repository Scanner

### 2.1 Final Decisions

Layer 1 是 read-only fact collection layer。它负责把 `robotws` repository 中的 Robot Framework / Python source 转成可审计、可查询的 structured metadata records，供后续 graph、retrieval、governance、template extraction、validation 使用。

最终决策：

- Robot Framework source 使用官方 AST parser 作为唯一生产 parser：
  ```python
  from robot.api.parsing import get_model
  ```
- 不保留轻量 Robot parser 作为 fallback。单文件 AST parse 失败时记录 `ParseIssueRecord`，并继续扫描其他文件。
- Python source 使用 Python AST 作为静态 symbol index，不 runtime import module，不执行 Python code。
- Layer 1 只提取 direct logical actions 和 direct facts，不递归展开 call tree。
- SQLite 是当前阶段 structured metadata 主事实库；JSON export 只用于 debug、audit、scan summary 和复盘。

### 2.2 Scope

Layer 1 扫描 active profile 指定的 candidate scopes，并用 allowlist / confirmed case scope / allowed resource scope 标记可用边界。

Layer 1 负责输出：

- testcase、keyword、step、resource import、library import、variable、Python symbol、parse issue 等 facts。
- `site`、`domain`、`case_type`、`feature`、`is_allowed`、`allowed_source`、`exclude_reason` 等边界字段。
- source location，包括 `path`、`line_no`、`end_line_no`、`raw`。

Layer 1 不负责：

- semantic retrieval。
- recursive keyword graph traversal。
- common workflow / setup pattern 识别。
- LLM prompt 组装。
- generated testcase validation。
- Robot / Python runtime execution。
- TAF API 语义解释。

### 2.3 Record Model

Layer 1 输出的是 structured records，不是最终 prompt。

核心 record 类型：

```text
RobotFileRecord
TestCaseRecord
KeywordRecord
StepRecord
ResourceImportRecord
LibraryImportRecord
VariableRecord
PythonSymbolRecord
ParseIssueRecord
```

每类 record 都应保留基础边界字段：

```json
{
  "record_type": "testcase | keyword | step | resource_import | library_import | variable | python_symbol | parse_issue",
  "domain": "RRM | SISO | OAM | Common | Unknown",
  "is_allowed": true,
  "allowed_source": "feature_allowlist | confirmed_case_scope | allowed_resource_scope",
  "exclude_reason": ""
}
```

字段含义：

- `record_type` 表示 metadata 类型，例如 testcase、keyword、step、import、variable、Python symbol、parse issue。
- `domain` 表示业务/技术领域。testcase 从 path 推断；allowed common resource 下的 keyword 标记为 `Common`；无法可靠判断时为 `Unknown`。
- `is_allowed` 表示当前 profile 下该 record 是否允许进入 retrieval / generation context。
- `allowed_source` 只记录明确可用边界：`feature_allowlist`、`confirmed_case_scope`、`allowed_resource_scope`。
- `exclude_reason` 记录不可用原因；允许时为空字符串。

`TestCaseRecord` 示例：

```json
{
  "record_type": "testcase",
  "name": "5G_RRM_HO",
  "path": "testsuite/Hangzhou/RRM/RAN_PZ_HAZ_34/CB010767/CB010767_cases.robot",
  "site": "Hangzhou",
  "domain": "RRM",
  "case_type": "Feature",
  "feature": "CB010767",
  "is_allowed": true,
  "allowed_source": "feature_allowlist",
  "exclude_reason": "",
  "tags": ["CRT"],
  "setup_step_ids": ["step:..."],
  "teardown_step_ids": ["step:..."],
  "body_step_ids": ["step:..."],
  "keyword_sequence": [
    "10767_Case_SetUp",
    "CB009568-A_51_RedCap_UE_handover_from_TDD_cell_to_FDD_cell",
    "10767_Case_Teardown"
  ]
}
```

### 2.4 Parser Rules

Robot AST parser 负责识别 Robot syntax。Scanner 同时读取原始 source lines，并根据 AST node 的 `line_no` / `end_line_no` 回切 `raw`。

`raw` 只用于 traceability、debug parser、source reference；后续层真正学习的是 logical action sequence，而不是 Robot 表层包装写法。

例如：

```robot
[Setup]    Run Keywords
    ...    Run Keyword If    '${stream}'=='SBTS25R1'    Set Test Variable    ${update_params}    ${scf_update_params_9363_6}
    ...    AND    9363_D_Case_SetUp    framestructure=1208
```

Layer 1 应识别为：

```text
source statement:
- normalized_type: setup
- surface_keyword: Run Keywords
- raw: original multi-line setup statement

logical actions:
1. condition: '${stream}'=='SBTS25R1'
   keyword: Set Test Variable
   variables_input: ["${scf_update_params_9363_6}"]
   variables_output: ["${update_params}"]

2. keyword: 9363_D_Case_SetUp
   arguments:
     - kind: named
       name: framestructure
       value: 1208
```

`Run Keywords`、`AND`、`Run Keyword If` 属于 control wrapper / control flow，不是主要学习目标。`Set Test Variable` 和 `9363_D_Case_SetUp` 才是 setup logical actions。

Layer 1 只做 direct logical action extraction：

- testcase setup / teardown / body 记录直接 logical actions。
- keyword definition 记录自身 direct steps。
- 不把 `9363_D_Case_SetUp` 的内部步骤 inline 到 testcase record。
- 递归展开、依赖图、common setup pattern 识别属于 Layer 2 及之后。

`StepRecord` 建议字段：

```json
{
  "record_type": "step",
  "owner_type": "testcase | keyword",
  "owner_name": "string",
  "owner_id": "string",
  "normalized_type": "setup | teardown | step | keyword_step",
  "ordinal": 1,
  "keyword": "string",
  "arguments": [
    {
      "kind": "positional | named",
      "name": "string | null",
      "value": "string"
    }
  ],
  "condition": "string | null",
  "variables_input": ["${var}"],
  "variables_output": ["${var}"],
  "line_no": 1,
  "end_line_no": 1,
  "raw": "original Robot source span"
}
```

调用点参数和 keyword 定义参数分开记录：

- `StepRecord.arguments` 表示某一次调用实际传入的位置参数 / 命名参数。
- `KeywordRecord.arguments_schema` 表示 keyword 定义里的 `[Arguments]`、默认值和必填状态。
- 参数是否等于默认值、是否可省略，交给 Layer 2 / Layer 6 分析。

### 2.5 Boundary Rules

Layer 1 必须区分 scan scope 和 generation boundary。

可用边界：

- testcase 必须位于 feature allowlist 路径或 confirmed case scope，例如 `None_Feature_SG6`。
- keyword 可以来自 allowed resource scope，也可以来自 allowed feature path / confirmed case scope。
- allowed resource scope 下的 keyword 统一视为 `domain=Common`，表示可跨 allowed domain 使用。
- feature / `None_Feature_SG6` 目录下定义的 keyword 继承该目录 domain，例如 RRM 或 SISO。
- scan scope 只表示可以扫描；只有 `is_allowed=true` 的 record 才能进入后续 generation boundary。
- `domain=Unknown` 的 record 不应进入 generation context，除非后续 governance 明确放行。

Resource / Library 路径解析：

- 能通过当前 source path、Robot import path 和 profile scope 静态 resolve 的，记录 `resolved_path`。
- 动态路径、变量路径、无法确认的 import 不做猜测，记录 `ParseIssueRecord` 并保留原始 `raw`。

### 2.6 Python And Helper Reuse

Python AST parser 在 Layer 1 中只作为静态 symbol index，用于记录 Python library/helper 的 class、function、method、signature、docstring、imports、decorators、source location 和 boundary fields。

Python parser 不 runtime import module、不执行 Python code、不连接设备、不解析真实 TAF runtime object。

`PythonSymbolRecord` 应尽量标记 `python_impl_type`：

- `taf_dependent`：依赖 TAF library / namespace / 真实测试环境。
- `pure_python`：脱离 TAF 和设备连接，只使用 Python 语法、stdlib 或普通 helper 逻辑。
- `mixed`：同时包含 TAF dependency 和普通 Python helper 逻辑。
- `unknown`：静态 AST 无法可靠判断。

`KeywordRecord` 应尽量标记 `robot_impl_type`：

- `taf_dependent`：依赖真实测试环境 / 设备 / testline / TAF 底层能力的 keyword。这类 keyword 后续生成时需要可信复用。
- `pure_logic`：只做 Robot Framework / Python 语法层面的逻辑处理，例如字符串、列表、字典、CSV 检查、文件内容判断、简单变量转换。这类 keyword 不强制复用，LLM 可以按需求重新实现。
- `mixed`：同时包含 `taf_dependent` 步骤和 `pure_logic` 步骤。
- `unknown`：静态分析无法可靠判断。

可信复用不等于原封不动复制旧的 case-specific wrapper。它表示 taf-dependent 底层动作必须基于已有 Robot keyword、已有 Python wrapper、或 TAF MCP server 返回的权威 API 事实；允许重新封装新的 case setup/helper，但不允许凭空发明设备/TAF 操作。

Layer 1 只记录 direct/static signal。如果 keyword 间接调用了 `taf_dependent` keyword，是否向上传播 `taf_dependent` 属性交给 Layer 2 keyword graph 处理。

### 2.7 Storage

当前阶段使用 SQLite 作为 Layer 1 structured metadata 的主事实库。

SQLite 存储原则：

- 常用查询字段作为独立列，例如 `record_type`、`path`、`name`、`domain`、`is_allowed`、`allowed_source`、`line_no`。
- 完整 normalized record 可同时保存为 JSON payload，便于 schema 演进。
- 第一版采用全量 rebuild，优先保证 AST parsing、record schema、allowed boundary 准确；后续再基于 file hash / mtime / size 增加增量 scan。

JSON export 只用于 debug、audit、scan summary、复盘，不作为主查询数据库。

PostgreSQL、Neo4j、Qdrant / Milvus 不作为 Layer 1 MVP 依赖：

- 未来进入多用户服务器部署、复杂规则管理、长期执行反馈历史时，可评估 PostgreSQL 替换 SQLite 作为 metadata / rules store。
- 未来 Layer 2 图查询复杂到 SQLite / in-memory graph 难以支撑时，再评估 Neo4j；direct call facts 仍由 Layer 1 records 产生。
- 未来 Layer 4 做 semantic retrieval 时，可优先评估 Qdrant 存 embeddings；完整 metadata 仍回主事实库查询。

### 2.8 Implementation Strategy

Layer 1 v2 在现有 `robotws_mcp_server` repository 内实现，但走新的清晰模块路径。旧代码先保留，不作为新架构主路径，后续 v2 稳定后再决定清理。

建议实现策略：

- 同 repo 新建 Layer 1 v2 模块，避免在旧 lightweight parser 上补丁式修改。
- 复用现有 `config/profiles/`、allowlist、CLI / SQLite / docs 基础。
- 新 scanner 使用 AST parser + structured records + SQLite v2。
- 老 scanner / parser 暂时保留，用于参考和对照输出。
- 稳定 record id 使用 `record_type + path + name/owner + line_no` 生成，方便 `TestCaseRecord`、`KeywordRecord`、`StepRecord`、import record 之间互相关联；如果后续需要跨版本 diff，可再引入 source hash / content hash。

关键原则：

- 不只存原始文本。
- 不只做全文索引。
- 必须保留 AST 级结构、source path、line number、raw source span 和 boundary metadata。
- 必须提取 direct logical actions，避免把 `Run Keywords` / `AND` 这类表层 control wrapper 当作主要学习对象。
- 必须用 `is_allowed` / `allowed_source` / `exclude_reason` 表达当前 profile 的可用边界。

## 3. Layer 2: Keyword Knowledge Graph

功能：

- 把 keyword 从孤立函数名升级为测试动作节点。
- 建立 keyword、resource、testcase、state、domain 之间的关系。
- 让系统理解测试流程不是 keyword 随机拼接，而是状态机推进。

实现方式：

- 基于 Layer 1 metadata 建立 graph。
- 节点类型包括：
  - testcase
  - keyword
  - resource file
  - Python symbol
  - domain
  - feature
  - test state
- 边类型包括：
  - `CALLS`
  - `DEFINED_IN`
  - `IMPORTS_RESOURCE`
  - `REQUIRES`
  - `PRODUCES_STATE`
  - `CONSUMES_STATE`
  - `NEXT_POSSIBLE`
  - `FORBIDDEN_BEFORE`
  - `FORBIDDEN_AFTER`
  - `USES_EVIDENCE`
  - `USES_CLEANUP`

示例概念：

```json
{
  "keyword": "Attach UE",
  "domain": "RRM",
  "requires": ["Prepare UE", "Cell Is On Air", "UE Config Loaded"],
  "next_possible": ["Check UE Attached", "Start Traffic", "Start Wireshark Capture"],
  "forbidden_after": ["UE Release"],
  "produces_state": ["UE_ATTACHED"],
  "consumes_state": ["UE_PREPARED", "CELL_READY"],
  "evidence_keywords": ["Check Wireshark", "Collect UE Log"]
}
```

关键原则：

- 不能只做向量库。
- Keyword graph 是生成稳定 testcase 的核心。
- 测试工程本质上是状态机，LLM 需要知道动作顺序、前置条件和禁止组合。

## 4. Layer 3: Governance Engine

功能：

- 在上下文返回给 Cursor/LLM 前做系统级规则过滤。
- 在生成后验证阶段做规则检查。
- 不依赖 LLM 自觉遵守边界。

实现方式：

- 用规则引擎管理：
  - team boundary
  - site boundary
  - domain boundary
  - feature allowlist
  - resource allowlist
  - forbidden resource
  - forbidden keyword
  - forbidden sequence
  - style rules
  - negative patterns
- Retrieval 前先过滤脏上下文。
- Validation 时对生成结果重新检查。

当前例子：

- SG6 testcase pool 只来自 `feature_allowlist`。
- SG6 common resource 默认只允许：
  - `testsuite/Hangzhou/resources/RAN_PZ_HAZ_34/lines/SG6`
  - `testsuite/Hangzhou/resources/RAN_PZ_HAZ_34/python`
  - `testsuite/Hangzhou/resources/RAN_PZ_HAZ_34/robot`
- 不允许推荐其他 SG/site 的 resource keyword。

后续需要扩展：

- 从 path-only boundary 升级为 domain/team/feature/resource/keyword/sequence 多维规则。
- 增加 rule explainability，让返回结果说明为什么某些 context 被过滤。

## 5. Layer 4: Semantic Retrieval

功能：

- 提升召回质量。
- 避免 Robot Framework 长 testcase 全文 embedding 导致语义被稀释。

实现方式：

- 不只 embedding 整个 testcase。
- 对不同语义维度分别 embedding：
  - testcase objective
  - feature summary
  - keyword sequence
  - setup flow
  - teardown flow
  - failure handling
  - evidence collection
  - tags
  - domain
  - KPI / traffic / UE / PA 操作摘要
- Retrieval 采用混合策略：
  - metadata filter
  - graph traversal
  - similar case search
  - keyword usage examples
  - vector retrieval
  - governance filter

关键原则：

- Vector search 是补充，不是唯一检索方式。
- Retrieval 的输入必须先经过 domain/profile/allowlist 过滤。
- Retrieval 结果要能解释来源和匹配原因。

## 6. Layer 5: Template Extraction

功能：

- 从已有 case 中抽取可复用 operation / workflow pattern。
- 返回推荐骨架，而不是只返回相似 testcase 或 keyword 名字。

实现方式：

- 从 testcase AST、keyword graph、resource graph 中识别常见 operation pattern。
- 对每类 domain / operation 建立 workflow skeleton。
- 返回：
  - recommended skeleton
  - required steps
  - optional steps
  - forbidden order
  - reference cases
  - recommended keywords per step

示例 L3 call pattern：

```text
setup
-> prepare UE
-> attach
-> DL traffic
-> UL traffic
-> check throughput
-> stop traffic
-> detach
-> teardown
```

示例 RRM handover pattern：

```text
prepare source cell
-> prepare target cell
-> prepare UE
-> start Wireshark
-> trigger handover
-> verify UE on target cell
-> check KPI / counter
-> stop capture
-> restore parameters
-> teardown
```

关键原则：

- LLM 应在正确骨架上填细节，而不是从零拼 keyword。
- Template 不应硬编码为唯一答案，应提供候选骨架和可替换节点。

## 7. Layer 6: Validation Engine

功能：

- LLM 生成 Robot testcase 后，先由 MCP 做静态验证。
- 不要直接把未经检查的 case 交给用户。

实现方式：

- 对 generated Robot text 再次执行 Robot Framework AST parse。
- 检查：
  - Robot syntax 是否可解析。
  - required sections 是否存在。
  - `[Documentation]`、`[Tags]`、`[Setup]`、`[Teardown]` 是否完整。
  - keyword 是否存在。
  - resource import 是否缺失。
  - resource 是否允许。
  - keyword 参数是否接近真实调用样例。
  - setup/teardown 是否合理。
  - domain 是否一致。
  - 是否违反 forbidden sequence。
  - 是否缺少 evidence / cleanup / failure handling。
  - 是否调用其他 SG resource。
  - 是否命中 known bad pattern。

输出：

```json
{
  "passed": false,
  "errors": [
    "Unknown keyword: Attach UE Without Prepare"
  ],
  "warnings": [
    "No evidence collection keyword found for handover testcase."
  ],
  "suggestions": [
    "Use reference keyword sequence from CB010767 handover cases."
  ]
}
```

关键原则：

- Validation report 应结构化，便于 Cursor 根据报告自动修正。
- 静态验证不替代真实测试线执行，但能提前挡住大量明显错误。

## 8. Layer 7: Execution Feedback Cache

功能：

- 把真实执行结果和失败经验反哺到生成系统。
- 支持未来 self-healing 和稳定性优化。

实现方式：

- 后续接入：
  - Jenkins logs
  - Robot Framework output
  - Allure report
  - CI result
  - failure classification
  - testline metadata
- 缓存和统计：
  - 哪类 case 经常 fail。
  - 哪些 keyword 不稳定。
  - 哪些 setup/teardown pattern 成功率高。
  - 哪些生成模式容易缺 dependency。
  - 哪些 TL/UE/PA/KPI 组合容易失败。
  - 哪些失败是环境问题，哪些是 case 逻辑问题。

用于：

- retrieval ranking
- template selection
- validation warning
- flaky keyword avoidance
- self-healing suggestion
- future RCA integration

关键原则：

- Layer 7 不是 MVP 必须立即完成。
- 但架构上要预留，因为它决定系统能否长期变强。

## 9. Domain Model

Domain 应作为一等维度，而不是只用 path 字符串推断。

推荐 metadata：

```text
team: SG6
site: Hangzhou
domain: RRM | SISO | TMO | OAM | ...
case_type: Feature | TMO | Common | Resource
feature: CB009363 | None_Feature_SG6 | ...
ownership_status: confirmed | excluded
```

用途：

- Retrieval filter。
- Governance rule。
- Template selection。
- Validation boundary。
- Future feedback analysis。

注意：

- 当前实现已有 `area=RRM/SISO` 和 `case_type=Feature/TMO` 的雏形。
- 后续应升级为更通用的 `domain` 模型，支持 OAM 等新增 domain。

## 10. 与当前实现的关系

当前已实现或部分实现：

- SQLite structured index。
- 轻量 Robot parser。
- Python symbol parser。
- SG6 allowlist-only ownership。
- profile-based retrieval boundary。
- MCP tools。
- local query CLI。
- local HTTP Knowledge API。
- basic style validation。

当前不足：

- 尚未使用 Robot Framework 官方 AST parser。
- Keyword graph / resource graph 还不完整。
- Governance 目前主要是 allowlist/path boundary，还不是规则引擎。
- Semantic retrieval 还没有多维 embedding。
- Template extraction 只有初步 skeleton，还没有 operation pattern mining。
- Validation 仍偏浅层，还没有 dependency analysis。
- Execution feedback cache 尚未实现。

## 11. 推荐后续优先级

正式服务器部署前，建议优先补强核心理解能力：

1. 引入 Robot Framework AST Parser。
2. 建立更完整的 testcase / keyword / resource metadata schema。
3. 建立 keyword index、resource graph、call graph。
4. 把 `area + case_type` 升级为 `team + site + domain + case_type + feature`。
5. 抽象 Governance Engine，替代散落在检索逻辑里的 path-only filter。
6. 升级 generation context，返回 keyword sequence、reference cases、resource graph hints 和 template skeleton。
7. 增加 generated case AST validation 和 dependency analysis。
8. 本地 API 验证通过后，再进入 Docker Compose + Jenkins + Nginx 部署。

Layer 4/5/6 可以逐步增强；Layer 7 可在服务器部署和日志接入后再展开。

## 12. 知识闭环

生成质量提升不来自 MCP 自动训练 LLM，而来自知识闭环：

```text
Cursor 生成 Robot case
-> 用户 review / 修改
-> 目标环境验证
-> 高质量 case 合入 robotws
-> server git pull robotws
-> rebuild index / graph / embeddings
-> Knowledge API 返回更好的 context
-> 下一次生成更接近需求
```

闭环沉淀对象：

- 高质量 testcase。
- 稳定 keyword sequence。
- domain template。
- validation rules。
- failure feedback。
- flaky keyword blacklist / warning。

这一闭环是 `RobotWS MCP Server` 长期变强的基础。
