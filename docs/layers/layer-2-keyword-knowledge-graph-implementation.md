# Layer 2 Keyword Knowledge Graph Implementation

## Goal

Build a graph view from Layer 1 records so testcase, keyword, resource, variable, and TAF-dependent relationships can be traversed and explained.

Canonical design: [`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md), section `3. Layer 2: Keyword Knowledge Graph`.

## Draft Scope

- Consume Layer 1 records as the source of truth.
- Build keyword direct call graph from `StepRecord`.
- Resolve testcase -> setup/teardown/body -> keyword relationships.
- Propagate `taf_dependent` through keyword graph where appropriate.
- Keep graph traversal separate from Layer 1 scanning.

## Validation Handoff

Validation commands and expected results will be added after Layer 2 design is finalized.

## Learning Record

- Problem solved:
- Files changed:
- Core call flow:
- Key fields:
- Validation commands:
- Expected results:
- Common failure modes:
- Review questions:
