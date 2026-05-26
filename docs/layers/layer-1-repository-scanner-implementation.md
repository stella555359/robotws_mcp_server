# Layer 1 Repository Scanner Implementation

## Goal

Implement Layer 1 v2 as a read-only fact collection layer that scans `robotws` and writes structured metadata records into SQLite.

Canonical design: [`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md), section `2. Layer 1: Repository Scanner`.

## Final Decisions

- Use Robot Framework official AST parser as the only production Robot parser.
- Keep old scanner/parser code in place for reference, but do not use it as the new architecture main path.
- Extract direct logical actions only; recursive graph traversal belongs to Layer 2.
- Persist structured records in SQLite; JSON export is only for debug/audit.
- Mark boundary fields: `record_type`, `domain`, `is_allowed`, `allowed_source`, `exclude_reason`.
- Mark helper reuse signals: `python_impl_type` and `robot_impl_type`.

## Implementation Steps

### Step 1: Module Skeleton And Dependency

Create a new Layer 1 v2 path without mixing with the existing lightweight scanner/parser path.

Planned files:

```text
src/robotws_mcp/layer1/__init__.py
src/robotws_mcp/layer1/records.py
src/robotws_mcp/layer1/robot_ast_parser.py
src/robotws_mcp/layer1/python_ast_parser.py
src/robotws_mcp/layer1/boundary.py
src/robotws_mcp/layer1/sqlite_store.py
src/robotws_mcp/layer1/scanner.py
```

Planned dependency:

```text
robotframework
```

Reason: Layer 1 v2 uses `robot.api.parsing.get_model` as the only production Robot parser.

### Step 2: Record Models

Define dataclass records and stable record IDs:

- `RobotFileRecord`
- `TestCaseRecord`
- `KeywordRecord`
- `StepRecord`
- `ResourceImportRecord`
- `LibraryImportRecord`
- `VariableRecord`
- `PythonSymbolRecord`
- `ParseIssueRecord`

Required boundary fields:

```text
record_type
domain
is_allowed
allowed_source
exclude_reason
```

Stable ID rule:

```text
record_type + path + name/owner + line_no
```

### Step 3: Robot AST Adapter

Implement a Robot Framework AST adapter based on:

```python
from robot.api.parsing import get_model
```

Parser responsibilities:

- Parse `.robot` and `.resource` files.
- Extract settings, resource imports, library imports, variables, test cases, keywords, setup, teardown, and direct steps.
- Preserve source location and `raw` source span.
- Record `ParseIssueRecord` instead of falling back to text splitting.

### Step 4: Direct Logical Action Extraction

Convert Robot statements into direct logical `StepRecord` entries.

Rules:

- Extract direct logical actions from setup, teardown, testcase body, and keyword body.
- Treat `Run Keywords`, `AND`, and `Run Keyword If` as control wrappers, not primary learning targets.
- Keep conditions when they are statically visible.
- Record structured `arguments`, `variables_input`, and `variables_output`.
- Do not recursively inline called keyword bodies; recursive expansion belongs to Layer 2.

### Step 5: Python Static Symbol Parser

Enhance Python static parsing for allowed Python helper/library files.

Record:

- class/function/method name
- qualified name
- signature
- docstring
- imports
- decorators
- source location
- `python_impl_type`: `taf_dependent | pure_python | mixed | unknown`
- `taf_dependencies`

Do not runtime import modules or execute Python.

### Step 6: Boundary Classification

Classify records using active profile rules:

- `feature_allowlist`
- `confirmed_case_scopes`
- `allowed_resource_scopes`

Rules:

- Testcases are allowed only under allowlisted feature paths or confirmed case scopes.
- Keywords are allowed under allowed resource scopes, allowlisted feature paths, or confirmed case scopes.
- Allowed resource scope keywords use `domain=Common`.
- Feature / `None_Feature_SG6` keywords inherit path domain, such as `RRM` or `SISO`.
- Unknown or unresolved records should not enter generation context.

### Step 7: SQLite V2 Store And Debug Export

Persist Layer 1 v2 records to a separate SQLite path/table set, so old index code remains untouched.

Suggested default path:

```text
data/indexes/robotws_layer1_v2.sqlite3
```

Store common query fields as columns and complete normalized record as JSON payload.

Optional JSON debug exports:

```text
data/indexes/layer1_v2_scan_summary.json
data/indexes/layer1_v2_parse_issues.json
```

### Step 8: CLI Entry Point

Add a v2 scanner entry without replacing the old indexer.

Suggested script:

```text
robotws-layer1-scan
```

Suggested command shape:

```powershell
python -m robotws_mcp.layer1.scanner --robotws-root C:\TA\robotws --profile Hangzhou_SG6_Common --db-path data\indexes\robotws_layer1_v2.sqlite3 --write-index
```

### Step 9: Focused Unit Tests

Add tests under:

```text
tests/layer1/
```

Minimum tests:

- Robot AST parser extracts setup logical actions from `Run Keywords ... AND ...`.
- Named arguments are stored as structured `arguments`.
- `variables_input` and `variables_output` are extracted for assignments and `Set Test Variable`.
- Keyword `[Arguments]` becomes `arguments_schema`.
- Boundary classifier marks allowlisted feature paths and allowed resource scopes correctly.
- Python parser marks simple pure Python helper as `pure_python`.
- Python parser marks `taf.*` imports as `taf_dependent`.
- SQLite store persists and reads back representative records.

## Validation Handoff

Do not mark this layer verified until the target environment scan is run and reviewed.

Developer-side unit test command for the user to run when code is ready:

```powershell
cd C:\TA\robotws_mcp_server
python -m pytest tests\layer1
```

Expected result:

```text
All Layer 1 unit tests pass.
```

Target repository scan command for the user to run after unit tests pass:

```powershell
cd C:\TA\robotws_mcp_server
python -m robotws_mcp.layer1.scanner --robotws-root C:\TA\robotws --profile Hangzhou_SG6_Common --db-path data\indexes\robotws_layer1_v2.sqlite3 --write-index
```

Expected result:

```text
Scan completes without crashing.
SQLite file exists at data\indexes\robotws_layer1_v2.sqlite3.
Scan summary reports robot files, testcases, keywords, steps, Python symbols, and parse issues.
Parse issues are reported as records, not as unhandled exceptions.
```

Common failure modes:

- `ModuleNotFoundError: robot`: install project dependencies after `robotframework` is added.
- AST node shape mismatch: update adapter tests against the installed Robot Framework version.
- Dynamic resource path cannot resolve: should produce `ParseIssueRecord`, not fail the scan.
- Boundary counts look too broad: inspect `is_allowed=false` and `exclude_reason` records before changing generation filters.

## Learning Record

- Problem solved: replace lightweight parsing as the Layer 1 main path with AST-based structured facts.
- Files changed:
  - `pyproject.toml`: add `robotframework` dependency and `robotws-layer1-scan` entry point.
  - `src/robotws_mcp/layer1/__init__.py`: create isolated Layer 1 v2 package.
  - `src/robotws_mcp/layer1/records.py`: define structured Layer 1 records and stable record IDs.
  - `src/robotws_mcp/layer1/boundary.py`: classify path/domain/allowed boundary from active profile.
  - `src/robotws_mcp/layer1/robot_ast_parser.py`: parse Robot source with official AST and extract direct logical actions.
  - `src/robotws_mcp/layer1/python_ast_parser.py`: parse Python helpers as static symbols and classify `python_impl_type`.
  - `src/robotws_mcp/layer1/sqlite_store.py`: persist Layer 1 records into isolated SQLite v2 schema.
  - `src/robotws_mcp/layer1/scanner.py`: add Layer 1 v2 scanner and CLI.
  - `tests/layer1/`: add focused tests for boundary, Robot AST parsing, Python AST parsing, and SQLite persistence.
- Core call flow: `scanner -> Robot AST / Python AST parser -> boundary classifier -> SQLite v2 store -> JSON debug summary`.
- Key fields: `record_type`, `domain`, `is_allowed`, `allowed_source`, `exclude_reason`, `arguments`, `variables_input`, `variables_output`, `python_impl_type`, `robot_impl_type`.
- Validation commands: see `Validation Handoff`.
- Expected results: see `Validation Handoff`.
- Common failure modes: see `Validation Handoff`.
- Review questions:
  - Do allowlisted feature testcases and allowed common resources have `is_allowed=true`?
  - Are feature-local keywords domain-scoped while allowed resource keywords are `domain=Common`?
  - Are taf-dependent actions identifiable without forcing pure helper reuse?
  - Are parse problems inspectable through `ParseIssueRecord` instead of hidden failures?
