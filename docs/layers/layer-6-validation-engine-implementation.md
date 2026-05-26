# Layer 6 Validation Engine Implementation

## Goal

Validate generated Robot Framework testcase text before it is handed to users or test execution.

Canonical design: [`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md), section `7. Layer 6: Validation Engine`.

## Draft Scope

- Reuse Robot Framework AST parsing for generated Robot text.
- Check syntax, required sections, keyword existence, resource imports, arguments, variables, domain boundary, and forbidden patterns.
- Produce structured validation reports that Cursor can use for correction.

## Validation Handoff

Validation commands and expected results will be added after Layer 6 design is finalized.

## Learning Record

- Problem solved:
- Files changed:
- Core call flow:
- Key fields:
- Validation commands:
- Expected results:
- Common failure modes:
- Review questions:
