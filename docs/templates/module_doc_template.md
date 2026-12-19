# Module Documentation Template (`docs/templates/module_doc_template.md`, §7.2)

Copy this subsection structure into `docs/source/05_module_reference.md` for every Python module under `src/cdss/`. The auto-generated AST API Reference appended by `tools/build_docx.py` supplies exact parsed signatures; narrative subsections provide design rationale, formulas, safety notes, and verified worked examples.

---

### `<module_import_path>` (`<relative/path/to/file.py>`)

- **Purpose & Why It Exists:** One-paragraph summary of what the module does and which literature finding (`L#`) / decision (`D-#`) requires it.
- **Position in the Pipeline:** `Upstream inputs ← ...` | `Downstream outputs → ...`.
- **Public API:** Classes and functions with signatures, parameters (type, default, meaning, valid range), return values, and exceptions raised. (Exact AST-extracted signatures also appear in Appendix A: Auto-Generated API Reference.)
- **Algorithm (Step-by-Step & Formulas):** Numbered plain-language steps and explicit formulas (e.g., TreeSHAP additivity, ECE binning, Bayes prior-shift logit, Net Benefit) where applicable.
- **Configuration Keys & Defaults:** Every YAML key affecting this module, its default value, and why that default was selected.
- **Edge Cases & Failure Modes:** How missing values, single-class arrays, OOD/unit errors, corrupt files, or unavailable binaries are handled.
- **Leakage, Privacy & Safety Considerations:** Explicit statement (even if "None — pure utility"), naming deny-lists, train-fold-only fits, or zero-PII guarantees.
- **Tests Covering It:** Exact `tests/<file>.py::<test_name>` identifiers and what each proves.
- **Worked Example (Executed Output):** Tiny real input → real stdout/JSON output produced by executing the code (never invented).
- **Known Limitations / Future Work:** Honest constraints, `TODO-VERIFY` items, or planned improvements.
- **Change History:** `version | date | one-line summary`.
