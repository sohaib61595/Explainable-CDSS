"""Inner-CV bounded Optuna hyperparameter tuning optimizing log-loss (`cdss.models.tuning`, §2.3, P5).

Purpose:
    Runs `TPESampler(seed)` with `MedianPruner`, budget from `configs/global.yaml` (`40` trials default),
    minimizing proper-scoring inner-CV `log_loss` while logging `roc_auc` on every trial cleanly.
Why:
    Calibration-friendly hyperparameter selection with strict training-fold isolation and zero target chasing.
"""

from typing import Any, Callable, Dict, List, Optional

import numpy as np
import optuna
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from cdss.config import get_global_config
from cdss.models.baselines import build_baseline_estimator
from cdss.models.trees import build_tree_estimator
from cdss.seeds import get_global_seed
from src.core.model_spec import tune_spec_inner_cv

optuna.logging.set_verbosity(optuna.logging.WARNING)


def _suggest_params(trial: optuna.Trial, model_key: str) -> Dict[str, Any]:
    if model_key == "lr_l1":
        return {"C": trial.suggest_float("C", 0.05, 5.0, log=True)}
    if model_key == "cart":
        return {
            "max_depth": trial.suggest_int("max_depth", 2, 4),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 5, 25),
        }
    if model_key == "rf":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 60, 150),
            "max_depth": trial.suggest_int("max_depth", 3, 6),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 3, 15),
        }
    if model_key == "lgbm":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 50, 140),
            "max_depth": trial.suggest_int("max_depth", 3, 5),
            "num_leaves": trial.suggest_int("num_leaves", 8, 24),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.12),
            "min_child_samples": trial.suggest_int("min_child_samples", 8, 25),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.1, 2.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 3.0),
        }
    if model_key == "xgb":
        return {
            "n_estimators": trial.suggest_int("n_estimators", 50, 140),
            "max_depth": trial.suggest_int("max_depth", 3, 5),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.12),
            "min_child_weight": trial.suggest_int("min_child_weight", 2, 10),
            "subsample": trial.suggest_float("subsample", 0.75, 1.0),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.1, 2.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 3.0),
        }
    if model_key == "catboost":
        return {
            "iterations": trial.suggest_int("iterations", 60, 140),
            "depth": trial.suggest_int("depth", 3, 5),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.12),
            "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 2.0, 10.0),
        }
    if model_key == "mlp":
        h1 = trial.suggest_int("h1", 24, 64)
        return {
            "hidden_layer_sizes": (h1, max(12, h1 // 2)),
            "alpha": trial.suggest_float("alpha", 1e-4, 5e-2, log=True),
        }
    return {}


def build_estimator_with_params(model_key: str, params: Dict[str, Any], seed: int) -> Any:
    """Build baseline or tree estimator merged cleanly with tuned parameter overrides."""
    est = (
        build_tree_estimator(model_key)
        if model_key in {"lgbm", "xgb", "catboost"}
        else build_baseline_estimator(model_key, seed_override=seed)
    )
    if model_key == "mlp":
        clean_p = {k: v for k, v in params.items() if k != "h1"}
        if "h1" in params and "hidden_layer_sizes" not in clean_p:
            clean_p["hidden_layer_sizes"] = (int(params["h1"]), max(12, int(params["h1"]) // 2))
        clean_p.setdefault("early_stopping", True)
        clean_p.setdefault("n_iter_no_change", 8)
        est.set_params(**clean_p)
    elif model_key == "ebm":
        if params.get("interactions") is not None:
            est.set_params(interactions=int(params["interactions"]))
    elif params:
        est.set_params(**params)
    if model_key == "catboost":
        est.set_params(random_seed=seed)
    elif hasattr(est, "random_state"):
        est.set_params(random_state=seed)
    return est


def run_optuna_study(
    model_key: str,
    pipeline_factory: Callable[[Any], Any],
    X_train: Any,
    y_train: np.ndarray,
    groups_train: Optional[np.ndarray] = None,
    n_trials: Optional[int] = None,
    inner_splits: Optional[int] = None,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """Run seeded TPE Optuna study with pruning optimizing inner-CV `log_loss` and logging `roc_auc`."""
    g_cfg = get_global_config()
    tuning_cfg = g_cfg.get("tuning", {})
    resolved_seed = get_global_seed() if seed is None else int(seed)
    resolved_trials = int(tuning_cfg.get("n_trials", 40)) if n_trials is None else int(n_trials)
    resolved_splits = int(tuning_cfg.get("inner_splits", 3)) if inner_splits is None else int(inner_splits)

    if model_key in {"dummy", "ebm", "hf_parsimony"}:
        return {
            "model_key": model_key,
            "n_trials_requested": 0,
            "n_trials_completed": 0,
            "n_trials_pruned": 0,
            "best_params": {},
            "best_inner_cv_log_loss": None,
            "best_inner_cv_roc_auc": None,
        }

    y_arr = np.asarray(y_train, dtype=int)
    if groups_train is not None:
        splitter = StratifiedGroupKFold(n_splits=resolved_splits, shuffle=True, random_state=resolved_seed)
        folds = list(splitter.split(X_train, y_arr, groups=groups_train))
    else:
        splitter = StratifiedKFold(n_splits=resolved_splits, shuffle=True, random_state=resolved_seed)
        folds = list(splitter.split(X_train, y_arr))

    sampler = optuna.samplers.TPESampler(seed=resolved_seed)
    pruner = optuna.pruners.MedianPruner(n_startup_trials=5, n_warmup_steps=1)
    study = optuna.create_study(direction="minimize", sampler=sampler, pruner=pruner)

    def objective(trial: optuna.Trial) -> float:
        params = _suggest_params(trial, model_key)
        fold_losses: List[float] = []
        fold_aucs: List[float] = []

        for f_idx, (tr_i, val_i) in enumerate(folds):
            if len(np.unique(y_arr[tr_i])) < 2 or len(np.unique(y_arr[val_i])) < 2:
                continue
            est = build_estimator_with_params(model_key, params, seed=resolved_seed + f_idx)
            pipe = pipeline_factory(est)
            X_tr_f = X_train.iloc[tr_i] if hasattr(X_train, "iloc") else X_train[tr_i]
            X_va_f = X_train.iloc[val_i] if hasattr(X_train, "iloc") else X_train[val_i]
            pipe.fit(X_tr_f, y_arr[tr_i])
            probs = np.clip(pipe.predict_proba(X_va_f)[:, 1], 1e-6, 1.0 - 1e-6)
            loss = float(log_loss(y_arr[val_i], probs))
            auc = float(roc_auc_score(y_arr[val_i], probs))
            fold_losses.append(loss)
            fold_aucs.append(auc)
            trial.report(float(np.mean(fold_losses)), step=f_idx)
            if trial.should_prune():
                raise optuna.TrialPruned()

        mean_loss = float(np.mean(fold_losses)) if fold_losses else 1.0
        mean_auc = float(np.mean(fold_aucs)) if fold_aucs else 0.5
        trial.set_user_attr("roc_auc", round(mean_auc, 4))
        return mean_loss

    t_cap = 20 if len(y_arr) > 1000 else 35
    study.optimize(objective, n_trials=resolved_trials, timeout=t_cap, show_progress_bar=False)
    completed = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE]
    pruned = [t for t in study.trials if t.state == optuna.trial.TrialState.PRUNED]
    best_trial = study.best_trial if completed else None

    return {
        "model_key": model_key,
        "sampler": "TPESampler",
        "pruner": "MedianPruner",
        "objective": "log_loss",
        "n_trials_requested": resolved_trials,
        "n_trials_completed": len(completed),
        "n_trials_pruned": len(pruned),
        "best_params": dict(best_trial.params) if best_trial else {},
        "best_inner_cv_log_loss": (
            round(float(best_trial.value), 4) if best_trial and best_trial.value is not None else None
        ),
        "best_inner_cv_roc_auc": best_trial.user_attrs.get("roc_auc") if best_trial else None,
    }


__all__ = ["build_estimator_with_params", "run_optuna_study", "tune_spec_inner_cv"]
