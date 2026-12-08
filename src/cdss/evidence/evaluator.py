"""Phase P8 evidence retrieval concordance & supervisor spot-check exporter (`cdss.evidence.evaluator`).

Purpose:
    Benchmarks offline KB retrieval over P7 worked patient cases and top cohort SHAP drivers,
    verifying determinism, citation completeness, `"pending clinician review"` badges, keyword
    concordance %, and generating the clinical-supervisor spot-check CSV with blank review column.
Why:
    Satisfies P8 empirical evaluation and documentation acceptance cleanly (`08_evidence` -> Gate G6).
"""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from cdss.config import PROJECT_ROOT
from cdss.evidence.cards import load_kb_evidence_cards
from cdss.evidence.retriever import FEATURE_CLINICAL_SYNONYMS, KBEvidenceRetriever

CONDITION_HINT_MAP: Dict[str, str] = {
    "heart_failure": "heart failure",
    "diabetes_early": "diabetes",
    "ckd": "chronic kidney disease",
    "ed_triage": "emergency",
}


def evaluate_p8_evidence_retrieval(
    worked_examples_path: Optional[Path] = None,
    out_metrics_path: Optional[Path] = None,
    out_spot_check_csv: Optional[Path] = None,
    top_k: int = 2,
) -> Dict[str, Any]:
    """Run deterministic P8 evidence evaluation and export supervisor spot-check CSV table."""
    worked_path = (
        (PROJECT_ROOT / "reports" / "metrics" / "p7_worked_examples.json")
        if worked_examples_path is None
        else worked_examples_path
    )
    metrics_out = (
        (PROJECT_ROOT / "reports" / "metrics" / "p8_evidence_eval.json")
        if out_metrics_path is None
        else out_metrics_path
    )
    csv_out = (
        (PROJECT_ROOT / "reports" / "tables" / "p8_spot_check_table.csv")
        if out_spot_check_csv is None
        else out_spot_check_csv
    )
    metrics_out.parent.mkdir(parents=True, exist_ok=True)
    csv_out.parent.mkdir(parents=True, exist_ok=True)

    worked = json.loads(worked_path.read_text(encoding="utf-8"))
    retriever = KBEvidenceRetriever(include_stubs=False)
    all_cards = load_kb_evidence_cards(include_stubs=True)
    active_cards = [c for c in all_cards if not c.is_stub]
    stub_cards = [c for c in all_cards if c.is_stub]

    spot_rows: List[Dict[str, Any]] = []
    cohort_summaries: Dict[str, Any] = {}
    all_driver_hits = 0
    all_driver_total = 0
    all_citations_ok = True
    all_pending_labeled = True
    deterministic_ok = True

    for ds_key, cohort_payload in worked.items():
        hint = CONDITION_HINT_MAP.get(ds_key, ds_key.replace("_", " "))
        cohort_hits = 0
        cohort_total = 0

        for idx, ex in enumerate(cohort_payload.get("worked_examples", [])):
            drivers = ex["role_views"]["clinician"]["top_k_shap_drivers"][:8]
            driver_names = [str(d["feature"]).lower() for d in drivers]
            cards_run1 = retriever.retrieve_for_top_drivers(
                top_drivers=drivers, condition_hint=hint, top_k=top_k, max_drivers=8
            )
            cards_run2 = retriever.retrieve_for_top_drivers(
                top_drivers=drivers, condition_hint=hint, top_k=top_k, max_drivers=8
            )
            if cards_run1 != cards_run2:
                deterministic_ok = False

            covered_tokens: Set[str] = set()
            for c in cards_run1:
                if not c.get("citation") or not c.get("id"):
                    all_citations_ok = False
                if c.get("verified_by") == "pending" and c.get("review_status") != "pending clinician review":
                    all_pending_labeled = False
                covered_tokens.update(f.lower() for f in c.get("linked_features", []))
                covered_tokens.update(s.lower() for s in c.get("clinical_synonyms", []))

            matched = 0
            for d_name in driver_names:
                syn_words = set(FEATURE_CLINICAL_SYNONYMS.get(d_name, "").split())
                if (
                    d_name in covered_tokens
                    or any(
                        d_name.replace("_", " ") in tok or tok in d_name.replace("_", " ")
                        for tok in covered_tokens
                    )
                    or bool(syn_words.intersection(covered_tokens))
                ):
                    matched += 1

            cohort_hits += matched
            cohort_total += len(driver_names)
            all_driver_hits += matched
            all_driver_total += len(driver_names)

            top_card = cards_run1[0] if cards_run1 else {}
            spot_rows.append(
                {
                    "case_id": f"{ds_key}#{idx + 1}",
                    "cohort": f"{ds_key} [SYNTHETIC]" if ds_key == "ed_triage" else ds_key,
                    "example_stratum": ex.get("example_stratum", ""),
                    "top_shap_drivers": "; ".join(driver_names),
                    "retrieved_card_ids": "; ".join(c["id"] for c in cards_run1),
                    "primary_claim_paraphrase": top_card.get("claim_paraphrase", ""),
                    "primary_citation": top_card.get("citation", ""),
                    "verified_by": top_card.get("verified_by", "pending"),
                    "display_review_notice": top_card.get("review_status", "pending clinician review"),
                    "driver_keyword_concordance_pct": round(100.0 * matched / max(len(driver_names), 1), 2),
                    # Deliberately blank for supervisor manual spot-check sign-off (P8)
                    "clinician_review_supervisor": "",
                }
            )

        cohort_summaries[ds_key] = {
            "synthetic_cohort": bool(ds_key == "ed_triage"),
            "cases_evaluated": len(cohort_payload.get("worked_examples", [])),
            "drivers_covered": cohort_hits,
            "drivers_evaluated": cohort_total,
            "keyword_concordance_pct": round(100.0 * cohort_hits / max(cohort_total, 1), 2),
        }

    if spot_rows:
        with csv_out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(spot_rows[0].keys()))
            writer.writeheader()
            writer.writerows(spot_rows)

    summary = {
        "total_kb_cards": len(all_cards),
        "active_verified_source_cards": len(active_cards),
        "unopened_todo_verify_stubs": [c.id for c in stub_cards],
        "deterministic_retrieval_verified": deterministic_ok,
        "all_displayed_claims_have_citations": all_citations_ok,
        "all_pending_claims_marked_pending_clinician_review": all_pending_labeled,
        "overall_driver_keyword_concordance_pct": round(
            100.0 * all_driver_hits / max(all_driver_total, 1), 2
        ),
        "cohort_summaries": cohort_summaries,
        "spot_check_table_path": (
            str(csv_out.relative_to(PROJECT_ROOT)).replace("\\", "/")
            if csv_out.is_relative_to(PROJECT_ROOT)
            else str(csv_out).replace("\\", "/")
        ),
    }
    metrics_out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


__all__ = ["CONDITION_HINT_MAP", "evaluate_p8_evidence_retrieval"]
