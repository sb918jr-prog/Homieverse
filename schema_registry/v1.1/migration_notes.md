# Homieverse OS Schema Migration — v1.0 → v1.1

## Summary
This document describes all backward‑compatible changes introduced in schema version v1.1.

v1.1 is a MINOR version update:
- No breaking changes.
- All v1.0 tasks remain valid.
- New fields are optional.
- Structure remains compatible with Orchestrator v1.x.

---

## Added Fields
(List any new optional fields added in v1.1)

Example placeholders:
- Added `meta.persona` object.
- Added `evaluation.meta_evaluator_scores.structure`.
- Added `world_model.prediction.predicted_success`.

---

## Modified Fields
(List any fields whose meaning or allowed values expanded)

Example placeholders:
- Expanded `simulation.scenarios[].impact` to allow `"low" | "medium" | "high"`.

---

## Deprecated Fields
(List any fields that still exist but are discouraged)

Example placeholders:
- Deprecated `evaluation.evaluator_feedback` in favor of structured feedback arrays.

---

## Notes for Bot Developers
- All bots should accept both v1.0 and v1.1 tasks.
- Bots MAY write new v1.1 fields but MUST NOT require them.
- Orchestrator should validate against v1.1 for new tasks.

---

## Migration Strategy
- No migration required for existing tasks.
- New tasks automatically adopt v1.1 structure.
