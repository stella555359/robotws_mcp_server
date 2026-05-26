# Layer 3 Governance Engine Implementation

## Goal

Apply deterministic profile, domain, resource, keyword, and sequence rules before context reaches retrieval/generation and during validation.

Canonical design: [`../architecture/7-layer-architecture-spec.md`](../architecture/7-layer-architecture-spec.md), section `4. Layer 3: Governance Engine`.

## Draft Scope

- Consume Layer 1 boundary fields and Layer 2 graph facts.
- Filter records with `is_allowed=false`.
- Enforce domain and allowed resource boundaries.
- Explain why context was allowed or filtered.
- Keep policy decisions outside the scanner.

## Validation Handoff

Validation commands and expected results will be added after Layer 3 design is finalized.

## Learning Record

- Problem solved:
- Files changed:
- Core call flow:
- Key fields:
- Validation commands:
- Expected results:
- Common failure modes:
- Review questions:
