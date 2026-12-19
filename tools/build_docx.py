"""Living Documentation Builder (§7): Generates `docs/CDSS_Project_Documentation.{docx,pdf}`.

Purpose:
    Builds the single unified Word `.docx` (and PDF submission copy) directly from
    `docs/source/*.md`, machine-readable §7.5 JSON experiment records (`reports/metrics/runs/*.json`),
    PNG figures (`reports/figures/*.png`), and Python AST-extracted API docstrings from `src/cdss/`.
Why:
    Satisfies §7.1–§7.6: embeds title-page & footer provenance (`version`, `build date`, `git commit`,
    `built-from source hash`), renders styled tables/figures/code blocks, injects traceable experiment
    tables, appends the full AST API Reference, and writes `docs/generated/docs_hash.json` so
    `make docs-check` / pre-commit catches stale documentation automatically.
"""

from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIR = BASE_DIR / "docs" / "source"
VERSION_FILE = BASE_DIR / "docs" / "VERSION"
RUNS_DIR = BASE_DIR / "reports" / "metrics" / "runs"
SRC_CDSS_DIR = BASE_DIR / "src" / "cdss"
GENERATED_DIR = BASE_DIR / "docs" / "generated"
HASH_MANIFEST = GENERATED_DIR / "docs_hash.json"
OUT_DOCX = BASE_DIR / "docs" / "CDSS_Project_Documentation.docx"
OUT_PDF = BASE_DIR / "docs" / "CDSS_Project_Documentation.pdf"

HASH_INPUT_DIRS = (
    BASE_DIR / "src",
    BASE_DIR / "configs",
    BASE_DIR / "docs" / "source",
    BASE_DIR / "reports" / "metrics",
)

CHAPTER_ORDER = [
    "00_execution_and_runtime_log.md",
    "01_overview.md",
    "02_literature_basis.md",
    "02_model_card.md",
    "03_datasets.md",
    "04_architecture.md",
    "04_requirements_and_governance.md",
    "05_module_reference.md",
    "05_formal_rule_verification.md",
    "06_experiments.md",
    "07_decision_log.md",
    "08_validation_and_limitations.md",
    "08_future_work.md",
    "09_maintenance_protocol.md",
    "09_regulatory_disclaimer.md",
    "10_changelog.md",
    "10_open_questions.md",
    "11_open_questions.md",
    "99_glossary_references.md",
]

IMAGE_RE = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")
INLINE_TOKEN_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def compute_docs_source_hash() -> str:
    """Compute deterministic SHA-256 across `src/`, `configs/`, `docs/source/`, `reports/metrics/`, and `docs/VERSION`."""
    h = hashlib.sha256()
    paths: List[Path] = []
    for root_dir in HASH_INPUT_DIRS:
        if not root_dir.exists():
            continue
        for p in sorted(root_dir.rglob("*")):
            if not p.is_file():
                continue
            if "__pycache__" in p.parts or p.suffix in {".pyc", ".pyo"}:
                continue
            paths.append(p)
    if VERSION_FILE.exists():
        paths.append(VERSION_FILE)

    for p in sorted(paths, key=lambda x: x.relative_to(BASE_DIR).as_posix()):
        rel = p.relative_to(BASE_DIR).as_posix().encode("utf-8")
        h.update(rel + b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _git_short_head() -> str:
    try:
        return (
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"], cwd=str(BASE_DIR), text=True
            ).strip()
            or "unknown"
        )
    except Exception:
        return "unknown"


def _set_cell_shading(cell: Any, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def _set_table_borders(table: Any) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "CBD5E1")
        borders.append(el)
    tbl_pr.append(borders)


def _add_inline_runs(paragraph: Any, text: str) -> None:
    pos = 0
    for m in INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            paragraph.add_run(text[pos : m.start()])
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(8.5)
        pos = m.end()
    if pos < len(text):
        paragraph.add_run(text[pos:])


def _render_word_table(doc: Document, headers: List[str], rows: List[List[str]]) -> None:
    if not headers:
        return
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    _set_table_borders(tbl)
    hdr_cells = tbl.rows[0].cells
    for j, h_text in enumerate(headers):
        hdr_cells[j].text = ""
        p = hdr_cells[j].paragraphs[0]
        r = p.add_run(h_text.replace("**", "").replace("`", ""))
        r.bold = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _set_cell_shading(hdr_cells[j], "1E293B")
    for i, row_vals in enumerate(rows):
        cells = tbl.rows[i + 1].cells
        bg = "F8FAFC" if i % 2 == 1 else "FFFFFF"
        for j in range(len(headers)):
            val = row_vals[j] if j < len(row_vals) else ""
            cells[j].text = ""
            p = cells[j].paragraphs[0]
            _add_inline_runs(p, val)
            for run in p.runs:
                if run.font.size is None:
                    run.font.size = Pt(8.0)
            _set_cell_shading(cells[j], bg)
    doc.add_paragraph("")


def _fmt_metric_cell(m: Dict[str, Any]) -> str:
    mean_v = m.get("mean")
    if mean_v is None:
        return "N/A"
    lo, hi = m.get("ci_low"), m.get("ci_high")
    if lo is not None and hi is not None:
        return f"{mean_v:.4f} [{lo:.4f}, {hi:.4f}]"
    return f"{mean_v:.4f}"


def inject_experiment_tables(doc: Document) -> int:
    """Inject grouped §7.5 experiment tables read directly from `reports/metrics/runs/*.json`."""
    if not RUNS_DIR.exists():
        doc.add_paragraph("No §7.5 run records found under reports/metrics/runs/.")
        return 0
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(RUNS_DIR.glob("*.json"))]
    if not records:
        return 0

    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for rec in records:
        lbl = str(rec["dataset"])
        if rec.get("synthetic"):
            lbl = f"{lbl} [SYNTHETIC]"
        grouped.setdefault(lbl, []).append(rec)

    headers = [
        "Run ID",
        "Model",
        "Ablation",
        "n / p",
        "AUROC [95% CI]",
        "AUPRC",
        "Brier",
        "ECE",
        "Deployable",
    ]
    for grp_name in sorted(grouped.keys()):
        doc.add_heading(f"Auto-Injected §7.5 Runs: {grp_name}", level=3)
        rows: List[List[str]] = []
        for r in grouped[grp_name]:
            met = r.get("metrics", {})
            rows.append(
                [
                    str(r["run_id"]),
                    str(r["model"]),
                    str(r["ablation"]),
                    f"{r['n_rows']} / {r['n_features']}",
                    _fmt_metric_cell(met.get("auroc", {})),
                    _fmt_metric_cell(met.get("auprc", {})),
                    _fmt_metric_cell(met.get("brier", {})),
                    _fmt_metric_cell(met.get("ece", {})),
                    "YES" if r.get("deployable") else "NO",
                ]
            )
        _render_word_table(doc, headers, rows)
    doc.add_paragraph(
        "Note: Unstored bootstrap CIs from P5 run records are explicitly shown without fabricated bounds "
        "(stored as null in JSON). ED Triage records are SYNTHETIC/AUGMENTED pipeline benchmarks only."
    )
    return len(records)


def _format_ast_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    args_str = ast.unparse(node.args)
    ret_str = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    prefix = "async def " if isinstance(node, ast.AsyncFunctionDef) else "def "
    return f"{prefix}{node.name}({args_str}){ret_str}"


def _short_doc(node: Any) -> str:
    raw = ast.get_docstring(node) or ""
    first_line = next((ln.strip() for ln in raw.splitlines() if ln.strip()), "")
    return first_line[:200] if first_line else "(No docstring)"


def append_ast_api_reference(doc: Document) -> int:
    """Append Appendix A: complete AST-parsed API Reference across `src/cdss/` (§7.2)."""
    doc.add_page_break()
    doc.add_heading("Appendix A: Auto-Generated API Reference (AST from src/cdss/)", level=1)
    doc.add_paragraph(
        "Parsed deterministically via Python `ast` from every module under `src/cdss/` "
        "during `tools/build_docx.py` execution. Exact signatures and first-line docstrings "
        "are guaranteed synchronized with the source tree."
    )
    py_files = sorted(
        p for p in SRC_CDSS_DIR.rglob("*.py") if "__pycache__" not in p.parts and p.name != "__init__.py"
    )
    for py_path in py_files:
        rel = py_path.relative_to(BASE_DIR).as_posix()
        mod_name = ".".join(py_path.relative_to(BASE_DIR / "src").with_suffix("").parts)
        tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
        doc.add_heading(f"{mod_name}  ({rel})", level=3)
        p_mod = doc.add_paragraph()
        r_mod = p_mod.add_run(_short_doc(tree))
        r_mod.italic = True
        r_mod.font.size = Pt(8.5)

        rows: List[List[str]] = []
        for item in tree.body:
            if isinstance(item, ast.ClassDef):
                rows.append(["class", item.name, _short_doc(item)])
                for sub in item.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and not sub.name.startswith(
                        "__"
                    ):
                        rows.append(
                            ["method", f"{item.name}.{_format_ast_signature(sub)[4:]}", _short_doc(sub)]
                        )
            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and not item.name.startswith("_"):
                rows.append(["func", _format_ast_signature(item), _short_doc(item)])
        if rows:
            _render_word_table(doc, ["Kind", "Signature", "Summary"], rows)
        else:
            doc.add_paragraph("(Module re-exports or constants only; no public functions/classes.)")
    return len(py_files)


def _split_md_table_row(line: str) -> List[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [c.strip() for c in stripped.split("|")]


def _is_table_sep(line: str) -> bool:
    cells = _split_md_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells)


def _render_markdown_chapter(doc: Document, md_path: Path) -> Tuple[int, int]:
    """Render one Markdown chapter with tables, code blocks, alerts, inline styles & PNG figures."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    n_figs = 0
    n_runs = 0
    i = 0
    in_code = False
    code_buf: List[str] = []

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if stripped.startswith("```"):
            if in_code:
                p = doc.add_paragraph()
                r = p.add_run("\n".join(code_buf))
                r.font.name = "Consolas"
                r.font.size = Pt(7.5)
                code_buf = []
                in_code = False
            else:
                in_code = True
                code_buf = []
            i += 1
            continue

        if in_code:
            code_buf.append(raw)
            i += 1
            continue

        if stripped == "<!-- AUTO_EXPERIMENT_TABLES -->":
            n_runs += inject_experiment_tables(doc)
            i += 1
            continue

        if not stripped or stripped == "---":
            i += 1
            continue

        # Image embed ![Caption](relative_path)
        m_img = IMAGE_RE.match(stripped)
        if m_img:
            caption, rel_img = m_img.group(1), m_img.group(2)
            img_path = (md_path.parent / rel_img).resolve()
            if img_path.exists():
                doc.add_picture(str(img_path), width=Inches(6.1))
                pc = doc.add_paragraph()
                rc = pc.add_run(f"Figure: {caption}")
                rc.italic = True
                rc.font.size = Pt(8.5)
                n_figs += 1
            else:
                p = doc.add_paragraph(f"[Missing Figure: {rel_img} — {caption}]")
                p.runs[0].italic = True
            i += 1
            continue

        # Markdown table block
        if "|" in stripped and i + 1 < len(lines) and _is_table_sep(lines[i + 1]):
            headers = _split_md_table_row(lines[i])
            i += 2
            rows: List[List[str]] = []
            while i < len(lines) and "|" in lines[i].strip() and lines[i].strip():
                rows.append(_split_md_table_row(lines[i]))
                i += 1
            _render_word_table(doc, headers, rows)
            continue

        if stripped.startswith("#### "):
            doc.add_heading(stripped[5:].replace("`", ""), level=4)
        elif stripped.startswith("### "):
            doc.add_heading(stripped[4:].replace("`", ""), level=3)
        elif stripped.startswith("## "):
            doc.add_heading(stripped[3:].replace("`", ""), level=2)
        elif stripped.startswith("# "):
            doc.add_heading(stripped[2:].replace("`", ""), level=1)
        elif stripped.startswith("- ") or stripped.startswith("* "):
            p = doc.add_paragraph(style="List Bullet")
            _add_inline_runs(p, stripped[2:])
        elif re.match(r"^\d+\.\s+", stripped):
            p = doc.add_paragraph(style="List Number")
            _add_inline_runs(p, re.sub(r"^\d+\.\s+", "", stripped))
        elif stripped.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            _add_inline_runs(p, stripped[2:])
            for run in p.runs:
                run.italic = True
        else:
            p = doc.add_paragraph()
            _add_inline_runs(p, stripped)
        i += 1

    return n_figs, n_runs


def _ordered_markdown_files() -> List[Path]:
    found = {p.name: p for p in SOURCE_DIR.glob("*.md")}
    ordered: List[Path] = []
    for name in CHAPTER_ORDER:
        if name in found:
            ordered.append(found.pop(name))
    for name in sorted(found.keys()):
        ordered.append(found[name])
    return ordered


def build_docx_with_python_docx(
    md_files: List[Path],
    out_path: Path,
    version: str,
    build_date: str,
    git_commit: str,
    source_hash: str,
) -> Dict[str, int]:
    """Assemble all Markdown chapters, §7.5 tables, PNG figures & AST API Reference into `.docx`."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(9.5)

    # Configure running footer with version, build date, git commit & source hash (§7.4)
    footer_p = doc.sections[0].footer.paragraphs[0]
    footer_text = (
        f"Interpretable-CDSS v{version} | Built {build_date} | Git {git_commit} | "
        f"Source SHA-256: {source_hash[:16]}... | Research Prototype (§9)"
    )
    fr = footer_p.add_run(footer_text)
    fr.font.size = Pt(7.5)
    fr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    # Dedicated Title Page (§7.4)
    doc.add_heading("Interpretable-CDSS", level=0)
    doc.add_heading("Living Project Documentation & Technical Handover", level=2)
    doc.add_paragraph(
        "Research prototype for educational and decision-support research purposes. Not a medical device. "
        "Not validated for clinical use. It does not diagnose, treat, or replace clinical judgement. "
        "Predictions come from models trained on small, non-Pakistani-primary-care datasets "
        "(see each module's training population) and may be inaccurate for your patient. "
        "Explanations show how the model reached a score, not why the patient is ill."
    )
    doc.add_paragraph(
        "Generated reproducibly by `python tools/build_docx.py`; never edit this `.docx` by hand."
    )
    _render_word_table(
        doc,
        ["Release Field", "Verified Value"],
        [
            ["Documentation Version (SemVer)", f"v{version} (docs/VERSION)"],
            ["Runtime Model Bundles", "v2.5.1 (models/<cohort>/v2.5.1/)"],
            ["Build Date (UTC)", build_date],
            ["Git Commit (HEAD)", git_commit],
            ["Built-From Source SHA-256", source_hash],
            ["Hash Scope", "src/, configs/, docs/source/, reports/metrics/, docs/VERSION"],
            ["Source Chapters Included", str(len(md_files))],
            ["Repository", "https://github.com/sohaib61595/Explainable-CDSS"],
        ],
    )

    total_figs = 0
    total_runs = 0
    for md_path in md_files:
        doc.add_page_break()
        n_figs, n_runs = _render_markdown_chapter(doc, md_path)
        total_figs += n_figs
        total_runs += n_runs

    n_api_modules = append_ast_api_reference(doc)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return {
        "embedded_figures_count": total_figs,
        "experiment_records_count": total_runs,
        "api_modules_count": n_api_modules,
    }


def export_docx_to_pdf(docx_path: Path, pdf_path: Path) -> str:
    """Convert DOCX to PDF via LibreOffice (`soffice`) or Windows MS Word COM fallback."""
    soffice_bin = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice_bin:
        cmd = [
            soffice_bin,
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(pdf_path.parent),
            str(docx_path),
        ]
        subprocess.check_call(cmd, cwd=str(BASE_DIR))
        print(f"Exported {pdf_path} via LibreOffice ({soffice_bin})")
        return f"libreoffice:{soffice_bin}"

    if os.name == "nt":
        ps_script = (
            "$ErrorActionPreference='Stop';"
            "$word=$null; $doc=$null;"
            "try {"
            "$word=New-Object -ComObject Word.Application;"
            "$word.Visible=$false;"
            "$word.DisplayAlerts=0;"
            f"$doc=$word.Documents.Open('{str(docx_path.resolve())}',$false,$true);"
            f"$doc.ExportAsFixedFormat('{str(pdf_path.resolve())}',17);"
            "} finally {"
            "if($doc -ne $null){$doc.Close($false);[System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc)|Out-Null};"
            "if($word -ne $null){$word.Quit();[System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)|Out-Null};"
            "}"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and pdf_path.exists():
            print(
                f"Notice: LibreOffice not on PATH; exported {pdf_path} via MS Word COM ({pdf_path.stat().st_size} bytes)"
            )
            return "ms_word_com"
        print(f"Warning: MS Word COM PDF export failed: {res.stderr.strip()}")
        return "unavailable"

    print("Notice: Neither LibreOffice nor MS Word COM available; PDF export skipped.")
    return "unavailable"


def build_docx_all(with_pdf: bool = True) -> int:
    """Build `.docx`, optional `.pdf`, and update `docs/generated/docs_hash.json`."""
    md_files = _ordered_markdown_files()
    version = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else "1.1.0"
    build_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    git_commit = _git_short_head()
    source_hash = compute_docs_source_hash()

    os.makedirs(OUT_DOCX.parent, exist_ok=True)
    pandoc_bin = shutil.which("pandoc")
    if pandoc_bin:
        print(
            f"Note: pandoc found at {pandoc_bin}; using integrated python-docx builder to preserve "
            "§7.5 JSON experiment injection, AST API Reference, and footer source hash."
        )

    stats = build_docx_with_python_docx(
        md_files=md_files,
        out_path=OUT_DOCX,
        version=version,
        build_date=build_date,
        git_commit=git_commit,
        source_hash=source_hash,
    )
    print(
        f"Built {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes) | chapters={len(md_files)} "
        f"| figs={stats['embedded_figures_count']} | runs={stats['experiment_records_count']} "
        f"| api_modules={stats['api_modules_count']}"
    )

    pdf_engine = "skipped"
    if with_pdf:
        pdf_engine = export_docx_to_pdf(OUT_DOCX, OUT_PDF)
        print(f"PDF export engine: {pdf_engine}")

    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "version": version,
        "built_at_utc": build_date,
        "git_commit": git_commit,
        "source_hash": source_hash,
        "docx_sha256": hashlib.sha256(OUT_DOCX.read_bytes()).hexdigest(),
        "docx_bytes": OUT_DOCX.stat().st_size,
        "pdf_engine": pdf_engine,
        **stats,
    }
    HASH_MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote freshness manifest {HASH_MANIFEST} (source_hash={source_hash[:16]}...)")
    return 0


def check_docs_freshness() -> Optional[str]:
    """Verify `docs/generated/docs_hash.json` matches current live `compute_docs_source_hash()`."""
    if not HASH_MANIFEST.exists():
        return f"Missing freshness manifest: {HASH_MANIFEST}. Run `python tools/build_docx.py`."
    data = json.loads(HASH_MANIFEST.read_text(encoding="utf-8"))
    live = compute_docs_source_hash()
    stored = data.get("source_hash", "")
    if live != stored:
        return (
            f"Documentation is STALE (§7.1 docs-check): live source hash {live[:16]}... != "
            f"built manifest hash {stored[:16]}... . Run `python tools/build_docx.py`."
        )
    return None


if __name__ == "__main__":
    skip_pdf = "--no-pdf" in sys.argv
    if "--check-freshness" in sys.argv:
        err = check_docs_freshness()
        if err:
            print(err, file=sys.stderr)
            sys.exit(1)
        print("docs-check freshness PASSED.")
        sys.exit(0)
    sys.exit(build_docx_all(with_pdf=not skip_pdf))
