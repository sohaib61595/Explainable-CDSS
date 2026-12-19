"""Documentation Export Helper (§6 P0, P13, §2.3): Builds DOCX + PDF documentation deliverables.

Purpose:
    Renders unified project documentation from `docs/source/*.md` into
    `docs/CDSS_Project_Documentation.docx` and exports a PDF submission copy
    (`docs/CDSS_Project_Documentation.pdf`).
Why:
    Uses Pandoc when available (falling back cleanly to `python-docx`), and converts DOCX -> PDF
    via LibreOffice (`soffice --headless --convert-to pdf`) when installed, falling back on Windows
    to Microsoft Word COM automation (`ExportAsFixedFormat(..., 17)`). Logs honestly which engine ran.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

from docx import Document

BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIR = BASE_DIR / "docs" / "source"
VERSION_FILE = BASE_DIR / "docs" / "VERSION"
OUT_DOCX = BASE_DIR / "docs" / "CDSS_Project_Documentation.docx"
OUT_PDF = BASE_DIR / "docs" / "CDSS_Project_Documentation.pdf"


def build_docx_with_python_docx(md_files: list[Path], out_path: Path, version: str) -> Path:
    """Assemble markdown chapters cleanly into a formatted DOCX using `python-docx`.

    Purpose:
        Provides zero-external-binary offline DOCX generation when system `pandoc` is missing.
    Why:
        Ensures `GATE G0`–`G9` (`docs/CDSS_Project_Documentation.docx`) build offline on Windows.

    Args:
        md_files: Ordered markdown chapter file paths under `docs/source/`.
        out_path: Target output `.docx` path.
        version: Current documentation version from `docs/VERSION`.

    Returns:
        Path to written `.docx` file.

    Raises:
        OSError: If writing `out_path` fails.

    Example:
        >>> # build_docx_with_python_docx([Path("docs/source/01_data_cards.md")], OUT_DOCX, "1.0.0")
        >>> pass
    """
    doc = Document()
    doc.add_heading(f"Interpretable-CDSS Project Documentation (v{version})", level=0)
    doc.add_paragraph(
        "RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9). "
        "Generated reproducibly from docs/source/*.md."
    )

    for md_path in md_files:
        doc.add_page_break()
        doc.add_heading(md_path.stem.replace("_", " ").title(), level=1)
        for line in md_path.read_text(encoding="utf-8").splitlines():
            stripped = line.rstrip()
            if stripped.startswith("### "):
                doc.add_heading(stripped[4:], level=3)
            elif stripped.startswith("## "):
                doc.add_heading(stripped[3:], level=2)
            elif stripped.startswith("# "):
                doc.add_heading(stripped[2:], level=1)
            elif stripped.startswith("- "):
                doc.add_paragraph(stripped[2:], style="List Bullet")
            elif stripped:
                doc.add_paragraph(stripped)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


def export_docx_to_pdf(docx_path: Path, pdf_path: Path) -> str:
    """Convert DOCX to PDF via LibreOffice (`soffice`) or Windows MS Word COM fallback.

    Returns:
        Human-readable engine tag describing which converter succeeded (or `unavailable`).
    """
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
    """Build `docs/CDSS_Project_Documentation.docx` and optionally `CDSS_Project_Documentation.pdf`."""
    md_files = sorted(SOURCE_DIR.glob("*.md"))
    version = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else "1.0.0"
    pandoc_bin = shutil.which("pandoc")

    if pandoc_bin:
        cmd = [pandoc_bin, *[str(p) for p in md_files], "-o", str(OUT_DOCX)]
        subprocess.check_call(cmd, cwd=str(BASE_DIR))
        print(f"Built {OUT_DOCX} via pandoc ({pandoc_bin})")
    else:
        print("Notice: 'pandoc' CLI not on PATH; building unified DOCX cleanly via python-docx...")
        os.makedirs(OUT_DOCX.parent, exist_ok=True)
        build_docx_with_python_docx(md_files, OUT_DOCX, version)
        print(f"Built {OUT_DOCX} cleanly ({OUT_DOCX.stat().st_size} bytes)")

    if with_pdf:
        engine = export_docx_to_pdf(OUT_DOCX, OUT_PDF)
        print(f"PDF export engine: {engine}")
    return 0


if __name__ == "__main__":
    skip_pdf = "--no-pdf" in sys.argv
    sys.exit(build_docx_all(with_pdf=not skip_pdf))
