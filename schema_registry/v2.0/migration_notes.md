# Homieverse OS Schema Migration — v1.1 → v2.0

## Summary
This document describes all BREAKING changes introduced in schema version v2.0.

v2.0 is a MAJOR version update:
- Breaking structural changes.
- Some fields removed or renamed.
- New required fields introduced.
- Orchestrator v2.x required for full compatibility.

---

## Breaking Changes
(List all structural changes that break compatibility)

Example placeholders:
- Removed `execution.debugger_fixes` (moved to `debugging.fixes`).
- Renamed `evaluation.evaluator_score` → `evaluation.score.primary`.
- Moved `risk_security` under new `safety` section.
- Replaced `generated_subtasks[]` with `children[]`.

---

## New Required Fields
(List any fields that MUST exist in v2.0 tasks)

Example placeholders:
- Added `lifecycle.version` (string).
- Added `routing.next_bot` (string).
- Added `safety.risk_level` (enum).

---

## Removed Fields
(List any fields that no longer exist)

Example placeholders:
- Removed `meta.origin`.
- Removed `constraint_solver.optimal_path.recommended_strategy`.

---

## Structural Reorganizations
(Describe any major reshuffling)

Example placeholders:
- Consolidated world model + knowledge graph into `contextual_state`.
- Moved persona metadata to top‑level `persona` field.

---

## Notes for Bot Developers
- Bots MUST explicitly support v2.0 schema.
- Bots MAY support v1.x for backward compatibility, but Orchestrator v2.x will default to v2.0.
- Evaluator, Meta‑Evaluator, and Reflection bots should update their output formats.

---

## Migration Strategy
- Existing v1.x tasks should be archived or auto‑converted using a migration script.
- New tasks should be created using v2.0 schema only.
- Orchestrator should load schema_registry/latest.json to determine active version.
