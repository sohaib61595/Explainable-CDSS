"""Phase P8 & P9 Orchestrator (`cdss.governance.p9_runner`, `GATE G6`).

Purpose:
    Executes the full P8 offline evidence grounding evaluation AND P9 governance deliverables:
      - P8 YAML evidence card evaluation (`p8_evidence_eval.json`, `p8_spot_check_table.csv`)
      - Per-module data-driven Model Cards & 1-page AI Care Labels (`reports/governance/*`)
      - Adapted Schwarz (2025) 3-family self-audit + Alghamdi (2025) FIXAIH checklist
      - Fault-Tree PNG diagram (`reports/figures/p9_fault_tree.png`)
      - Live Nazar (2026)-inspired project ER/SR proxy computation (`reports/metrics/p9_governance_audit.json`).
Why:
    Provides single-command reproducibility for Gate G6 governance and P8 evidence outputs.
"""

import json
from pathlib import Path
import tempfile
from typing import Any, Dict, Optional

from cdss.config import PROJECT_ROOT
from cdss.evidence.evaluator import evaluate_p8_evidence_retrieval
from cdss.governance.audit_checklist import build_schwarz_inspired_self_audit, evaluate_fixaih_checklist
from cdss.governance.care_label import generate_per_module_ai_care_labels
from cdss.governance.fault_tree import FAULT_TREE_LEAVES, render_fault_tree_png
from cdss.governance.model_card import generate_per_module_model_cards
from cdss.governance.requirements import (
    GORE_GOAL_MODEL,
    REQUIREMENTS_CATALOG,
    compute_p9_er_sr_proxies,
)
from cdss.governance.roles import list_role_use_cases


def run_p8_p9_governance_suite(
    out_metrics_dir: Optional[Path] = None,
    out_gov_dir: Optional[Path] = None,
    out_figures_dir: Optional[Path] = None,
    out_tables_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute P8 evidence grounding and P9 governance audit suites and persist artifacts."""
    m_dir = (PROJECT_ROOT / "reports" / "metrics") if out_metrics_dir is None else out_metrics_dir
    g_dir = (PROJECT_ROOT / "reports" / "governance") if out_gov_dir is None else out_gov_dir
    f_dir = (PROJECT_ROOT / "reports" / "figures") if out_figures_dir is None else out_figures_dir
    t_dir = (PROJECT_ROOT / "reports" / "tables") if out_tables_dir is None else out_tables_dir
    m_dir.mkdir(parents=True, exist_ok=True)
    g_dir.mkdir(parents=True, exist_ok=True)
    f_dir.mkdir(parents=True, exist_ok=True)
    t_dir.mkdir(parents=True, exist_ok=True)

    p8_eval = evaluate_p8_evidence_retrieval(
        out_metrics_path=m_dir / "p8_evidence_eval.json",
        out_spot_check_csv=t_dir / "p8_spot_check_table.csv",
    )
    model_cards = generate_per_module_model_cards(out_dir=g_dir)
    care_labels = generate_per_module_ai_care_labels(out_dir=g_dir)
    fixaih = evaluate_fixaih_checklist()
    schwarz = build_schwarz_inspired_self_audit()
    ft_path = render_fault_tree_png(out_path=f_dir / "p9_fault_tree.png")

    p7_sum = json.loads(
        (PROJECT_ROOT / "reports" / "metrics" / "p7_explainability_summary.json").read_text(encoding="utf-8")
    )
    p7_wrk = json.loads(
        (PROJECT_ROOT / "reports" / "metrics" / "p7_worked_examples.json").read_text(encoding="utf-8")
    )
    with tempfile.TemporaryDirectory() as tmp:
        proxies = compute_p9_er_sr_proxies(
            p7_summary=p7_sum,
            p7_worked=p7_wrk,
            p8_eval=p8_eval,
            tmp_dir=Path(tmp),
        )

    audit_bundle: Dict[str, Any] = {
        "p8_evidence_evaluation": p8_eval,
        "gore_goal_model": GORE_GOAL_MODEL,
        "requirements_traceability_matrix": REQUIREMENTS_CATALOG,
        "role_use_cases": list_role_use_cases(),
        "er_sr_project_proxies": proxies,
        "fixaih_six_guidelines": fixaih,
        "schwarz_inspired_self_audit": schwarz,
        "fault_tree_leaves": FAULT_TREE_LEAVES,
        "fault_tree_png": (
            str(ft_path.relative_to(PROJECT_ROOT)).replace("\\", "/")
            if ft_path.is_relative_to(PROJECT_ROOT)
            else str(ft_path)
        ),
        "generated_model_cards_count": len(model_cards),
        "generated_care_labels_count": len(care_labels),
    }
    (m_dir / "p9_governance_audit.json").write_text(json.dumps(audit_bundle, indent=2), encoding="utf-8")
    return audit_bundle


__all__ = ["run_p8_p9_governance_suite"]
