"""Non-parametric 95% bootstrap confidence interval wrapper (`cdss.eval.bootstrap`, Rule #4, §4).

Purpose:
    Re-exports `bootstrap_metric_ci` computing percentile CIs across 1,000 stratified resamples.
Why:
    Prevents small-sample optimism (299–520 rows) by quantifying spread around CV scores.
"""

from src.models.evaluate import bootstrap_metric_ci

__all__ = ["bootstrap_metric_ci"]
