"""
Interactive Offline Plotly Figure Generator (§2.3).
Generates standalone HTML figures (with offline plotly.js fallback or compact bundle) alongside
static matplotlib PNGs for Calibration Curves and Decision-Curve Analysis.
"""

import os
from typing import Dict, Any
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def save_interactive_calibration_dca_html(
    task_id: str, model_label: str, metrics: Dict[str, Any], out_dir: str
) -> str:
    os.makedirs(out_dir, exist_ok=True)
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            f"Reliability / Calibration — {task_id}",
            f"Decision-Curve Analysis — {task_id}",
        ),
    )

    bins = metrics.get("calibration_curve_bins", [])
    if bins:
        xs = [b["mean_predicted_prob"] for b in bins]
        ys = [b["fraction_positives"] for b in bins]
        fig.add_trace(
            go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(dash="dash", color="#64748b"), name="Ideal Calibration"),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(
                x=xs, y=ys, mode="lines+markers",
                line=dict(color="#005c55", width=2.5),
                name=f"{model_label} (ECE={metrics['ece']})",
            ),
            row=1, col=1,
        )

    dca = metrics.get("decision_curve_analysis", {}).get("curve", [])
    if dca:
        ts = [c["threshold"] for c in dca]
        fig.add_trace(
            go.Scatter(x=ts, y=[c["net_benefit_model"] for c in dca], mode="lines+markers", line=dict(color="#005c55", width=2.5), name="CDSS Model"),
            row=1, col=2,
        )
        fig.add_trace(
            go.Scatter(x=ts, y=[c["net_benefit_treat_all"] for c in dca], mode="lines", line=dict(dash="dash", color="#ba1a1a"), name="Treat All"),
            row=1, col=2,
        )
        fig.add_trace(
            go.Scatter(x=ts, y=[c["net_benefit_treat_none"] for c in dca], mode="lines", line=dict(dash="dot", color="#6e7977"), name="Treat None"),
            row=1, col=2,
        )

    fig.update_layout(height=430, template="plotly_white", title_text=f"Interactive Evaluation: {task_id} ({model_label})")
    out_path = os.path.join(out_dir, f"{task_id}_calibration_dca.html")
    # Offline bundle: shares local plotly.min.js in out_dir (no external CDN dependency)
    fig.write_html(out_path, include_plotlyjs="directory")
    return out_path
