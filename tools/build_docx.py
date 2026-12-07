"""Documentation Export Helper (§6 P0, §2.3): Builds `docs/CDSS_Project_Documentation.docx`.

Purpose:
    Renders unified project documentation from `docs/source/*.md` into a `.docx` deliverable.
Why:
    Uses Pandoc when available on PATH and cleanly falls back to `python-docx` so `make docs`
    always produces a valid `docs/CDSS_Project_Documentation.docx` offline on Windows.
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


def build_docx_with_python_docx(md_files: list[Path], out_path: Path, version: str) -> Path:
    """Assemble markdown chapters cleanly into a formatted DOCX using `python-docx`.

    Purpose:
        Provides zero-external-binary offline DOCX generation when system `pandoc` is missing.
    Why:
        Ensures `GATE G0` (`docs/CDSS_Project_Documentation.docx`) builds cleanly on commodity Windows.

    Args:
        md_files: Ordered markdown chapter file paths under `docs/source/`.
        out_path: Target output `.docx` path.
        version: Current documentation version from `docs/VERSION`.

    Returns:
        Path to written `.docx` file.

    Raises:
        OSError: If writing `out_path` fails.

    Example:
        >>> # build_docx_with_python_docx([Path("docs/source/01_data_cards.md")], OUT_DOCX, "2.5.1")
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


def build_docx_all() -> int:
    """Build `docs/CDSS_Project_Documentation.docx` via Pandoc or `python-docx` fallback."""
    md_files = sorted(SOURCE_DIR.glob("*.md"))
    version = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else "2.5.1"
    pandoc_bin = shutil.which("pandoc")

    if pandoc_bin:
        cmd = [pandoc_bin, *[str(p) for p in md_files], "-o", str(OUT_DOCX)]
        subprocess.check_call(cmd, cwd=str(BASE_DIR))
        print(f"Built {OUT_DOCX} via pandoc ({pandoc_bin})")
        return 0

    print("Notice: 'pandoc' CLI not on PATH; building unified DOCX cleanly via python-docx...")
    os.makedirs(OUT_DOCX.parent, exist_ok=True)
    build_docx_with_python_docx(md_files, OUT_DOCX, version)
    print(f"Built {OUT_DOCX} cleanly ({OUT_DOCX.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(build_docx_all())
