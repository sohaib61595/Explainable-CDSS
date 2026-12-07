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
        from src.data.profiling import run_profiling

        run_profiling()
        return 0
    if args.command == "train":
        from cdss.models.train import train_all_models

        train_all_models()
        return 0
    if args.command == "explain":
        from cdss.models.train import run_plug_in_audits

        run_plug_in_audits()
        return 0
    if args.command == "evaluate":
        from src.models.ed_triage_audit import run_ed_triage_audit
        from src.models.section3_ablations import run_all_section3_ablations

        run_all_section3_ablations()
        run_ed_triage_audit()
        return 0
    if args.command == "report":
        from cdss.eval.reporting import export_summary_metrics_csv

        path = export_summary_metrics_csv()
        print(f"Exported {path}")
        return 0
    if args.command == "app":
        print(
            "Launch UI via: uvicorn ml_pipeline.server:app --host 127.0.0.1 --port 8000 (or dist/Interpretable-CDSS/Interpretable-CDSS.exe)"
        )
        return 0
    return 0


def main() -> None:
    """Console script entry wrapper."""
    raise SystemExit(run_cli())
