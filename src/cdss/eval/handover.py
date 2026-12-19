"""P13 FYP Handover Appendix Exporter (`cdss.eval.handover`, GATE G9).

Purpose:
    Curates executed tables (CSV) and figures (PNG) from `reports/tables/` and `reports/figures/`
    into a submission-ready `reports/appendix/` directory with index CSVs and a chapter-drop-in
    Markdown guide covering Methodology, Implementation, Results, Discussion, Limitations, and
    Future Work. Also records the build host hardware profile and measured CPU memory/latency.
Why:
    Satisfies §6 P12 (hardware profile + memory/latency) and §6 P13 (FYP report handover appendix).
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from cdss.config import PROJECT_ROOT
from cdss.eval.metrics import compute_comprehensive_predictive_metrics

CHAPTER_MAPPINGS: List[Dict[str, str]] = [
    {
        "chapter": "Methodology",
        "artifacts": "splits_*.csv; cleaning_*.json; configs/canonical_schema.yaml; docs/source/02_literature_basis.md",
        "notes": "Disjoint-cohort design (D-004), leakage deny-lists, RepeatedStratifiedKFold & StratifiedGroupKFold.",
    },
    {
        "chapter": "Implementation",
        "artifacts": "src/cdss/*; app_*.png; docs/source/04_requirements_and_governance.md; docs/source/05_module_reference.md",
        "notes": "Modular DatasetAdapter + 9-page offline Streamlit app + FastAPI/React .exe + HL7 FHIR R4 serializer.",
    },
    {
        "chapter": "Results",
        "artifacts": "p5_*.csv; p6_*.csv; p7_*.csv; p10_*.png; roc_*.png; calibration_*.png; dca_*.png",
        "notes": "Honest nested-CV AUROC/AUPRC/Brier/ECE, 1-SE model selection, DCA utility, TreeSHAP/LIME/EBM audits.",
    },
    {
        "chapter": "Discussion",
        "artifacts": "robustness_prior_shift.csv; robustness_model_family_spread.csv; governance_proxies.json",
        "notes": "Diabetes prevalence shift correction, CKD circularity audit, HF `time` leakage contrast, ER/SR proxies.",
    },
    {
        "chapter": "Limitations",
        "artifacts": "robustness_limitations.csv; docs/source/09_regulatory_disclaimer.md; docs/source/10_open_questions.md",
        "notes": "Single-centre HF, hospital-sample Diabetes, India/Bangladesh cohorts, synthetic ED [SYNTHETIC], no external validation.",
    },
    {
        "chapter": "Future Work",
        "artifacts": "docs/source/08_future_work.md",
        "notes": "Qazi (2026) FL/DP, Khan (2024) CP-Net, prospective usability study, HAAZIQ/local BHU data, survival analysis, bias & Urdu UX.",
    },
]


def measure_hardware_and_runtime_profile() -> Dict[str, Any]:
    """Capture honest build-host CPU, RAM, Python, and single-patient inference latency metrics."""
    ram_gb: Any = "unavailable"
    rss_mb: Any = "unavailable"
    try:
        import ctypes

        class _MemStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        if os.name == "nt":
            st = _MemStatus()
            st.dwLength = ctypes.sizeof(_MemStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                ram_gb = round(st.ullTotalPhys / (1024**3), 2)
    except Exception:
        pass

    try:
        import psutil  # type: ignore[import-untyped]

        rss_mb = round(psutil.Process(os.getpid()).memory_info().rss / (1024**2), 2)
    except Exception:
        rss_mb = "psutil_not_installed"

    # Quick CPU-only calibration helper + warm pipeline timing
    import numpy as np

    y_dummy = np.array([0, 1, 0, 1, 1, 0, 0, 1])
    p_dummy = np.array([0.1, 0.85, 0.2, 0.7, 0.9, 0.3, 0.15, 0.65])
    t0 = time.perf_counter()
    for _ in range(50):
        _ = compute_comprehensive_predictive_metrics(y_dummy, p_dummy, threshold=0.5, ece_bins=5)
    metric_ms = round(((time.perf_counter() - t0) * 1000.0) / 50.0, 4)

    p7_path = PROJECT_ROOT / "reports" / "metrics" / "p7_explainability_summary.json"
    p7_latencies: Dict[str, Any] = {}
    if p7_path.exists():
        p7_data = json.loads(p7_path.read_text(encoding="utf-8"))
        for k, v in p7_data.items():
            if "cpu_latency_1000_patients" in v:
                p7_latencies[k] = v["cpu_latency_1000_patients"]

    profile = {
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or "unknown",
        "logical_cpu_count": os.cpu_count(),
        "python_version": platform.python_version(),
        "total_system_ram_gb": ram_gb,
        "process_rss_mb": rss_mb,
        "gpu_required": False,
        "metric_eval_microbench_ms": metric_ms,
        "measured_p7_per_patient_latency_ms": p7_latencies,
        "docker_cli_available_on_host": shutil.which("docker") is not None,
        "libreoffice_available_on_host": (
            shutil.which("soffice") is not None or shutil.which("libreoffice") is not None
        ),
        "pandoc_available_on_host": shutil.which("pandoc") is not None,
    }
    return profile


def export_p13_handover_appendix(out_dir: Path | None = None) -> Dict[str, Any]:
    """Export curated CSV tables, PNG figures, hardware profile, and FYP drop-in index."""
    target = (PROJECT_ROOT / "reports" / "appendix") if out_dir is None else Path(out_dir)
    tables_out = target / "tables"
    figs_out = target / "figures"
    tables_out.mkdir(parents=True, exist_ok=True)
    figs_out.mkdir(parents=True, exist_ok=True)

    src_tables = PROJECT_ROOT / "reports" / "tables"
    src_figs = PROJECT_ROOT / "reports" / "figures"

    copied_tables: List[Dict[str, Any]] = []
    if src_tables.exists():
        for csv_path in sorted(src_tables.glob("*.csv")):
            dst = tables_out / csv_path.name
            shutil.copy2(csv_path, dst)
            copied_tables.append(
                {
                    "filename": csv_path.name,
                    "bytes": dst.stat().st_size,
                    "synthetic_note": ("SYNTHETIC" if "ed" in csv_path.stem.lower() else "mixed/clinical"),
                }
            )

    copied_figs: List[Dict[str, Any]] = []
    if src_figs.exists():
        for png_path in sorted(src_figs.glob("*.png")):
            dst = figs_out / png_path.name
            shutil.copy2(png_path, dst)
            copied_figs.append(
                {
                    "filename": png_path.name,
                    "bytes": dst.stat().st_size,
                    "category": "ui_screenshot" if png_path.name.startswith("app_") else "analysis_plot",
                }
            )

    pd.DataFrame(copied_tables).to_csv(target / "appendix_tables_index.csv", index=False)
    pd.DataFrame(copied_figs).to_csv(target / "appendix_figures_index.csv", index=False)
    pd.DataFrame(CHAPTER_MAPPINGS).to_csv(target / "appendix_chapter_map.csv", index=False)

    hw_profile = measure_hardware_and_runtime_profile()
    hw_out = PROJECT_ROOT / "reports" / "metrics" / "p12_hardware_profile.json"
    hw_out.parent.mkdir(parents=True, exist_ok=True)
    hw_out.write_text(json.dumps(hw_profile, indent=2), encoding="utf-8")
    (target / "hardware_profile.json").write_text(json.dumps(hw_profile, indent=2), encoding="utf-8")

    md_lines = [
        "# FYP Handover Results Appendix Index (`reports/appendix/`, P13 / GATE G9)",
        "",
        "> **RESEARCH PROTOTYPE ONLY — NOT A CERTIFIED MEDICAL DEVICE (§9).**",
        "> Any table or figure referencing the 4,000-row ED triage cohort is **SYNTHETIC/AUGMENTED**",
        "> and MUST NOT be quoted as clinical efficacy evidence.",
        "",
        f"- Curated CSV tables copied: **{len(copied_tables)}** (`appendix_tables_index.csv`)",
        f"- Curated PNG figures copied: **{len(copied_figs)}** (`appendix_figures_index.csv`)",
        f"- Host profile: `{hw_profile['os']}`, `{hw_profile['logical_cpu_count']}` logical CPUs, RAM `{hw_profile['total_system_ram_gb']}` GB, GPU required: `False`",
        "",
        "## FYP Chapter Drop-In Guide",
        "",
        "| FYP Chapter | Primary Repository / Appendix Artifacts | Key Points |",
        "| :--- | :--- | :--- |",
    ]
    for row in CHAPTER_MAPPINGS:
        md_lines.append(f"| **{row['chapter']}** | `{row['artifacts']}` | {row['notes']} |")
    (target / "APPENDIX_INDEX.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return {
        "appendix_dir": str(target),
        "tables_count": len(copied_tables),
        "figures_count": len(copied_figs),
        "hardware_profile": hw_profile,
    }


__all__ = ["export_p13_handover_appendix", "measure_hardware_and_runtime_profile"]
