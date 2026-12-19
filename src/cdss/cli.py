"""Command-line entry point for the `cdss` package (§6 P0: `python -m cdss.cli <cmd>`).

Purpose:
    Dispatches subcommands (`data`, `train`, `explain`, `evaluate`, `report`, `app`, `version`, `datasets`, `check-config`).
Why:
    Implements unified P0 CLI interface over profiling, training, XAI audits, reporting, and API UI.
"""

import argparse
from typing import List, Optional

from cdss import __version__
from cdss.config import CONFIGS_DIR, load_validated_global_config


def run_cli(argv: Optional[List[str]] = None) -> int:
    """Execute the `cdss` CLI dispatcher across P0–P3 commands cleanly.

    Purpose:
        Provides uniform single-command entrypoints for pipeline stages without hard-coding paths.
    Why:
        Required by §6 P0 CLI specification.

    Args:
        argv: Optional list of CLI argument strings; parses `sys.argv` when `None`.

    Returns:
        POSIX integer exit code (`0` on success).

    Raises:
        SystemExit: Triggered by `argparse` on invalid command arguments.

    Example:
        >>> rc = run_cli(["check-config"])
    """
    parser = argparse.ArgumentParser(prog="cdss", description="Interpretable-CDSS CLI (§4, §6 P0)")
    parser.add_argument(
        "command",
        choices=[
            "data",
            "train",
            "explain",
            "evaluate",
            "report",
            "app",
            "version",
            "datasets",
            "check-config",
        ],
        nargs="?",
        default="version",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Print resolved action without running long jobs."
    )
    args = parser.parse_args(argv)

    if args.command == "version":
        print(f"interpretable-cdss v{__version__}")
        return 0
    if args.command == "datasets":
        names = sorted(p.stem for p in (CONFIGS_DIR / "datasets").glob("*.yaml"))
        print("Registered datasets:", ", ".join(names))
        return 0
    if args.command == "check-config":
        g = load_validated_global_config()
        print(
            f"Global seed={g.reproducibility.seed} | CPU latency budget={g.performance.max_inference_latency_ms_per_patient}ms"
        )
        return 0

    if args.dry_run:
        print(f"[DRY-RUN] cdss {args.command}")
        return 0

    if args.command == "data":
        from cdss.data.leakage_audit import run_all_leakage_audits
        from src.data.profiling import run_profiling

        run_profiling()
        run_all_leakage_audits()
        return 0
    if args.command == "train":
        from cdss.models.train import run_p5_training, train_all_models

        train_all_models()
        run_p5_training()
        return 0
    if args.command == "explain":
        from cdss.explain.p7_runner import run_p7_explainability_suite
        from cdss.models.train import run_plug_in_audits

        run_plug_in_audits()
        run_p7_explainability_suite()
        return 0
    if args.command == "evaluate":
        from cdss.eval.ablations import run_all_p6_ablations
        from cdss.eval.reporting import export_all_p5_p6_tables_and_figures
        from cdss.eval.robustness import run_p10_robustness_suite
        from src.models.ed_triage_audit import run_ed_triage_audit
        from src.models.section3_ablations import run_all_section3_ablations

        run_all_section3_ablations()
        run_ed_triage_audit()
        run_all_p6_ablations()
        export_all_p5_p6_tables_and_figures()
        run_p10_robustness_suite()
        return 0
    if args.command == "report":
        from cdss.eval.handover import export_p13_handover_appendix
        from cdss.eval.reporting import export_all_p5_p6_tables_and_figures

        outs = export_all_p5_p6_tables_and_figures()
        app_res = export_p13_handover_appendix()
        print(
            f"Exported {len(outs)} report tables/figures + {app_res['tables_count']} appendix CSVs / {app_res['figures_count']} PNGs"
        )
        return 0
    if args.command == "app":
        print(
            "Streamlit UI (P11): python -m streamlit run src/cdss/app/streamlit_app.py --server.port 8501\n"
            "FastAPI/React UI: uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000 (or dist/Interpretable-CDSS/Interpretable-CDSS.exe)"
        )
        return 0
    return 0


def main() -> None:
    """Console script entry wrapper."""
    raise SystemExit(run_cli())
