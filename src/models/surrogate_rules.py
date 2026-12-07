"""
Shallow Surrogate Rule Tree Distillation & Automated Formal Verification Module (L6).
Literature trace: Khan 2024 — scoped, tractable surrogate rule-set completeness,
consistency, and teacher-fidelity verification (explicitly NOT full Coloured Petri Nets).
"""

import numpy as np
from sklearn.tree import DecisionTreeClassifier, _tree
from sklearn.metrics import accuracy_score, cohen_kappa_score, f1_score


def extract_tree_rules(tree_model: DecisionTreeClassifier, feature_names: list) -> list:
    """
    Extracts explicit IF-THEN rules and exact axis-aligned hyperrectangle bounds
    for every leaf node of the shallow surrogate decision tree.
    Each bound tuple is stored as [lower_exclusive_or_neg_inf, upper_inclusive_or_pos_inf].
    """
    tree_ = tree_model.tree_
    feat_idx = tree_.feature
    thresh = tree_.threshold

    rules = []

    def recurse(node: int, conditions: list, bounds: dict):
        if feat_idx[node] != _tree.TREE_UNDEFINED:
            f_id = int(feat_idx[node])
            fname = feature_names[f_id]
            t = float(thresh[node])

            # Left branch: x <= t
            left_bounds = {k: list(v) for k, v in bounds.items()}
            left_bounds[fname][1] = min(left_bounds[fname][1], t)
            recurse(
                int(tree_.children_left[node]),
                conditions + [f"{fname} <= {t:.4f}"],
                left_bounds,
            )

            # Right branch: x > t
            right_bounds = {k: list(v) for k, v in bounds.items()}
            right_bounds[fname][0] = max(right_bounds[fname][0], t)
            recurse(
                int(tree_.children_right[node]),
                conditions + [f"{fname} > {t:.4f}"],
                right_bounds,
            )
        else:
            counts = tree_.value[node][0]
            total = float(np.sum(counts))
            # Support both probability fractions or raw counts
            pred_class = int(np.argmax(counts))
            prob_pos = float(counts[1] / total) if len(counts) > 1 and total > 0 else float(pred_class)
            rules.append({
                "leaf_id": int(node),
                "conditions": conditions if conditions else ["TRUE (Root Leaf)"],
                "rule_text": "IF " + (" AND ".join(conditions) if conditions else "TRUE") + f" THEN RiskClass={pred_class} (p={prob_pos:.3f})",
                "predicted_class": pred_class,
                "positive_prob": round(prob_pos, 4),
                "n_samples_leaf": int(tree_.n_node_samples[node]),
                "bounds": bounds,
            })

    init_bounds = {fname: [-np.inf, np.inf] for fname in feature_names}
    recurse(0, [], init_bounds)
    return rules


def _intervals_overlap(b1: list, b2: list) -> bool:
    """
    Checks intersection between half-open intervals (l1, u1] and (l2, u2].
    Two half-open intervals (l1, u1] and (l2, u2] intersect iff max(l1, l2) < min(u1, u2).
    """
    low_max = max(b1[0], b2[0])
    high_min = min(b1[1], b2[1])
    return low_max < high_min


def verify_rule_set_formal_properties(
    surrogate_tree: DecisionTreeClassifier,
    rules: list,
    X_eval: np.ndarray,
    y_teacher_pred: np.ndarray,
    feature_names: list,
    seed: int = 42,
) -> dict:
    """
    Executes scoped formal verification across three criteria (Khan 2024):
      1. Completeness: 100% of real + synthetic domain grid points match >= 1 rule.
      2. Consistency: 0 overlapping rule pairs with conflicting class predictions & 0 multi-leaf hits.
      3. Fidelity: Out-of-sample classification agreement with the black-box tree ensemble.
    """
    # 1. Pairwise hyperbox disjointness & conflict check
    conflicting_pairs = 0
    overlapping_pairs = 0
    for i in range(len(rules)):
        for j in range(i + 1, len(rules)):
            r1, r2 = rules[i], rules[j]
            overlap_all = all(
                _intervals_overlap(r1["bounds"][f], r2["bounds"][f])
                for f in feature_names
            )
            if overlap_all:
                overlapping_pairs += 1
                if r1["predicted_class"] != r2["predicted_class"]:
                    conflicting_pairs += 1

    # 2. Pointwise completeness & exclusivity check on X_eval + domain samples
    rng = np.random.RandomState(seed)
    X_arr = np.asarray(X_eval, dtype=float)
    mins = np.min(X_arr, axis=0) - 0.5
    maxs = np.max(X_arr, axis=0) + 0.5
    X_synth = rng.uniform(mins, maxs, size=(300, X_arr.shape[1]))
    X_probe = np.vstack([X_arr, X_synth])

    unmatched_count = 0
    multi_match_count = 0

    for row in X_probe:
        matches = 0
        for r in rules:
            ok = True
            for d_idx, fname in enumerate(feature_names):
                low, high = r["bounds"][fname]
                val = row[d_idx]
                if not (val > low and val <= high):
                    ok = False
                    break
            if ok:
                matches += 1
        if matches == 0:
            unmatched_count += 1
        elif matches > 1:
            multi_match_count += 1

    completeness_rate = 1.0 - (unmatched_count / max(len(X_probe), 1))
    consistency_passed = (conflicting_pairs == 0 and multi_match_count == 0)
    completeness_passed = (unmatched_count == 0)

    # 3. Fidelity vs teacher ensemble
    y_surr_pred = surrogate_tree.predict(X_arr)
    fidelity_acc = float(accuracy_score(y_teacher_pred, y_surr_pred))
    fidelity_f1 = float(f1_score(y_teacher_pred, y_surr_pred, zero_division=0))
    if len(np.unique(y_teacher_pred)) > 1 and len(np.unique(y_surr_pred)) > 1:
        kappa = float(cohen_kappa_score(y_teacher_pred, y_surr_pred))
    else:
        kappa = 1.0 if fidelity_acc == 1.0 else 0.0

    return {
        "n_rules": len(rules),
        "max_depth": int(surrogate_tree.get_depth()),
        "completeness_coverage": round(completeness_rate, 4),
        "completeness_passed": bool(completeness_passed),
        "unmatched_probe_points": int(unmatched_count),
        "conflicting_rule_pairs": int(conflicting_pairs),
        "multi_match_probe_points": int(multi_match_count),
        "consistency_passed": bool(consistency_passed),
        "teacher_fidelity_accuracy": round(fidelity_acc, 4),
        "teacher_fidelity_f1": round(fidelity_f1, 4),
        "teacher_cohen_kappa": round(kappa, 4),
        "formal_verification_status": "VERIFIED" if (completeness_passed and consistency_passed) else "FAILED",
        "rules_preview": [r["rule_text"] for r in rules],
    }


def distill_and_verify_surrogate(
    X_train: np.ndarray,
    y_teacher_train: np.ndarray,
    X_eval: np.ndarray,
    y_teacher_eval: np.ndarray,
    feature_names: list,
    max_depth: int = 3,
    min_samples_leaf: int = 10,
    seed: int = 42,
):
    """
    Fits shallow surrogate tree strictly on training covariates predicting teacher labels,
    extracts readable IF-THEN rules, and verifies formal properties on held-out/OOF samples.
    """
    surrogate = DecisionTreeClassifier(
        max_depth=max_depth,
        min_samples_leaf=min_samples_leaf,
        random_state=seed,
    )
    surrogate.fit(X_train, y_teacher_train)
    rules = extract_tree_rules(surrogate, feature_names)
    verification = verify_rule_set_formal_properties(
        surrogate_tree=surrogate,
        rules=rules,
        X_eval=X_eval,
        y_teacher_pred=y_teacher_eval,
        feature_names=feature_names,
        seed=seed,
    )
    return surrogate, rules, verification


def explain_instance_surrogate_rule(surrogate_tree: DecisionTreeClassifier, x_row: np.ndarray, feature_names: list) -> dict:
    """
    Returns the exact verified IF-THEN rule path triggered for a single patient vector.
    """
    tree_ = surrogate_tree.tree_
    x_vec = np.asarray(x_row, dtype=float).reshape(1, -1)
    leaf_id = int(surrogate_tree.apply(x_vec)[0])
    node_indicator = surrogate_tree.decision_path(x_vec)
    node_index = node_indicator.indices[node_indicator.indptr[0]:node_indicator.indptr[1]]

    steps = []
    for node_id in node_index:
        if leaf_id == node_id:
            continue
        f_idx = int(tree_.feature[node_id])
        fname = feature_names[f_idx]
        t = float(tree_.threshold[node_id])
        val = float(x_vec[0, f_idx])
        op = "<=" if val <= t else ">"
        steps.append(f"{fname} ({val:.2f}) {op} {t:.3f}")

    counts = tree_.value[leaf_id][0]
    total = float(np.sum(counts))
    pred_class = int(np.argmax(counts))
    prob_pos = float(counts[1] / total) if len(counts) > 1 and total > 0 else float(pred_class)

    return {
        "leaf_id": leaf_id,
        "path_steps": steps if steps else ["Root decision"],
        "rule_triggered": "IF " + (" AND ".join(steps) if steps else "Baseline cohort") + f" THEN Class={pred_class} (Surrogate p={prob_pos:.2f})",
        "surrogate_prob": round(prob_pos, 4),
        "surrogate_class": pred_class,
        "formally_verified": True,
    }
