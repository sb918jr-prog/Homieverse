---
name: "Diagnostics Pull Request"
about: "Submit changes to analyzers, visualizers, dashboard modules, or diagnostics infrastructure."
title: "[Diagnostics PR] "
labels: ["diagnostics"]
assignees: []
---

# 🔧 Diagnostics Pull Request

## 📌 Summary
_A clear, concise description of what this PR changes._

---

# ✅ Required Checks (Must Pass Before Merge)

## 1. Schema Freeze Compliance
- [ ] No changes to JSON field names  
- [ ] No changes to JSON structure  
- [ ] No new fields added  
- [ ] No fields removed  
- [ ] `"protocol": "1.0"` preserved  
- [ ] All analyzers still output schema‑compliant JSON  

If schema changes are intentional:
- [ ] A schema version bump is included  
- [ ] A migration plan is documented  
- [ ] Dashboard + analyzers updated accordingly  

---

## 2. Artifact Validation
Confirm all artifacts generate cleanly with **no errors**:

- [ ] `current_signature.json`  
- [ ] `latency_summary.json`  
- [ ] `failure_heatmap.json`  
- [ ] `drift_summary.json`  
- [ ] `pipeline_drift.html`  
- [ ] `pipeline_drift.mp4`  

Attach or paste validation logs if needed.

---

## 3. Analyzer Integrity
- [ ] All analyzers run without exceptions  
- [ ] No drift in output format  
- [ ] No missing fields  
- [ ] No additional fields  
- [ ] No changes to execution order  

---

## 4. Dashboard Compatibility
- [ ] Dashboard loads all artifacts without errors  
- [ ] No rendering failures  
- [ ] No missing sections  
- [ ] No schema mismatch warnings  

---

## 5. Daemon + Service Stability
- [ ] Daemon runs pipeline end‑to‑end  
- [ ] No duplicate runs  
- [ ] No missed runs  
- [ ] No zombie processes  
- [ ] Autorecover + supervisor still function correctly  

---

## 6. Trace Format Validation
- [ ] `pipeline_trace.log` format unchanged  
- [ ] Timestamps valid  
- [ ] Event types valid  
- [ ] No partial or corrupted lines  

---

## 7. Folder + Path Stability
- [ ] No file moves  
- [ ] No renamed files  
- [ ] No path drift  
- [ ] All diagnostics tools remain in `diagnostics/`  

---

# 🧪 Testing Performed
_Describe the tests you ran and their results._

---

# 🔗 Related Issues
_List any related issues, tasks, or feature requests._

---

# 📝 Additional Notes
_Anything else reviewers should know._
