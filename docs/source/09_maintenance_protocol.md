# Chapter 9: Living Documentation & Maintenance Protocol (`docs/source/09_maintenance_protocol.md`, §7.3)

## 9.1 When Documentation Must Be Updated (§7.1 Triggers)

Update the Markdown sources under `docs/source/` and rebuild `docs/CDSS_Project_Documentation.{docx,pdf}` in the **same commit** whenever any of the following changes:
- Adding, renaming, or deleting a file, function, class, config key, CLI command, Make target, or dependency.
- Changing an algorithm, default parameter, threshold, CV split, or metric definition.
- Running an experiment or updating `reports/metrics/*.json`.
- Recording a design decision, scope deviation, or bug/leakage fix.
- Modifying UI workflows or dataset assumptions.

Never edit `docs/CDSS_Project_Documentation.docx` directly by hand; always edit `docs/source/*.md` and run:

```powershell
python tools/export_run_records.py
python tools/run_doc_worked_examples.py
python tools/build_docx.py
python scripts/make_pipeline.py docs-check
```

## 9.2 Automated Staleness Gate (`make docs-check` & pre-commit)

`tools/build_docx.py` computes a deterministic SHA-256 hash over `src/`, `configs/`, `docs/source/`, `reports/metrics/`, and `docs/VERSION`, stores it in `docs/generated/docs_hash.json`, and prints the version, build date, git commit hash, and source hash on both the title page and page footer. `python scripts/make_pipeline.py docs-check` (invoked by `make check` and `.pre-commit-config.yaml`) fails with exit code `1` whenever any covered file changes without rebuilding the `.docx`.

## 9.3 SemVer Versioning Policy (`docs/VERSION`, §7.4)

- **MAJOR:** Breaking pipeline or architectural redesign.
- **MINOR:** New module, experiment phase, documentation chapter, or builder capability (e.g., `1.0.0 → 1.1.0` for the §7 living-docs upgrade).
- **PATCH:** Bug fixes, typo corrections, or number refreshes.
- Historical changelog entries and superseded decisions (`Superseded by D-xxx`) are **never deleted**.

## 9.4 Adding a New Disease Plug-In (Zero Core Changes, `D-005`)

1. Place immutable raw data under `data/raw/<new_key>/` and compute its SHA-256 hash.
2. Create `data_cards/<new_key>.md` documenting provenance, traps, and ethical notes.
3. Add `configs/datasets/<new_key>.yaml` with `target`, `leakage_deny_list`, `clinical_expectations`, and bilingual EN/UR intake field metadata.
4. Implement one adapter class extending `DatasetAdapter` under `src/cdss/data/adapters/<new_key>.py`.
5. Run `python -m cdss.cli data`, `train`, `explain`, `evaluate`, and `report`, then export §7.5 run records and rebuild docs (`make docs && make check`).
