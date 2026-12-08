"""Scoped formal surrogate rule tree extraction & verification (`cdss.explain.surrogate_rules`, L6, §4, P7).

Purpose:
    Distils black-box ensembles into depth <= 4 CART surrogates trained on teacher predictions,
    computes accuracy and AUROC agreement fidelity, checks rule completeness (every input hits
    1 leaf), consistency (0 overlapping conflicting leaves), per-leaf coverage %, and exports
    human-readable IF-THEN rules alongside an explicit scope disclaimer (NOT Petri-net / CP-Net).
"""

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.tree import DecisionTreeClassifier

from src.models.surrogate_rules import (
    distill_and_verify_surrogate,
    explain_instance_surrogate_rule,
    extract_tree_rules,
    verify_rule_set_formal_properties,
)


def verify_surrogate_rules_p7(
    X_train: np.ndarray,
    y_teacher_prob_train: np.ndarray,
    X_eval: np.ndarray,
    y_teacher_prob_eval: np.ndarray,
    feature_names: Sequence[str],
    max_depth: int = 4,
    min_samples_leaf: int = 10,
    seed: int = 42,
) -> Tuple[DecisionTreeClassifier, List[Dict[str, Any]], Dict[str, Any]]:
    """Distil depth <= 4 CART surrogate and return accuracy + AUROC fidelity, coverage, and IF-THEN rules."""
    if max_depth > 4:
        raise ValueError(
            f"P7 surrogate CART requires max_depth <= 4 for clinician readability; got {max_depth}."
        )
    names = [str(f) for f in feature_names]
    y_tr_bin = (np.asarray(y_teacher_prob_train, dtype=float) >= 0.5).astype(int)
    y_ev_prob = np.asarray(y_teacher_prob_eval, dtype=float)
    y_ev_bin = (y_ev_prob >= 0.5).astype(int)

    surr = DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=seed)
    surr.fit(np.asarray(X_train, dtype=float), y_tr_bin)
    rules = extract_tree_rules(surr, names)

    # Compute exact empirical coverage % on X_eval per leaf
    leaf_hits = surr.apply(np.asarray(X_eval, dtype=float))
    n_eval = max(len(X_eval), 1)
    for r in rules:
        cnt = int(np.sum(leaf_hits == r["leaf_id"]))
        r["eval_count"] = cnt
        r["eval_coverage_pct"] = round(100.0 * cnt / n_eval, 2)

    verif = verify_rule_set_formal_properties(
        surrogate_tree=surr,
        rules=rules,
        X_eval=np.asarray(X_eval, dtype=float),
        y_teacher_pred=y_ev_bin,
        feature_names=names,
        seed=seed,
    )
    # Add continuous AUROC fidelity vs teacher binarized predictions
    surr_probs = surr.predict_proba(np.asarray(X_eval, dtype=float))[:, 1]
    teacher_auroc = (
        round(float(roc_auc_score(y_ev_bin, surr_probs)), 4) if len(np.unique(y_ev_bin)) == 2 else None
    )
    verif["teacher_fidelity_auroc"] = teacher_auroc
    verif["leaf_coverages"] = [
        {"leaf_id": r["leaf_id"], "eval_coverage_pct": r["eval_coverage_pct"], "rule_text": r["rule_text"]}
        for r in rules
    ]
    verif["verification_scope_note"] = (
        "Scoped Khan (2024) rule-set completeness & consistency verification; "
        "NOT Petri-net state-space analysis — full Coloured Petri Net (CP-Net) verification is future work."
    )
    return surr, rules, verif


__all__ = [
    "distill_and_verify_surrogate",
    "explain_instance_surrogate_rule",
    "verify_surrogate_rules_p7",
]
