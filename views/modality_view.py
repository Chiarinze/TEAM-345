"""View 3: Modality simulator (spec v2, section 7). Backed by lifecycle_comparison.

Usage inside app.py (after the user has picked a country):

    from src.circular_matrix import load_assumptions
    from views.modality_view import render_modality_view
    render_modality_view(row, load_assumptions())

The view only displays function outputs; it does not recompute any metric.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.circular_matrix import METRICS, lifecycle_comparison

LABELS = {"status_quo_print": "Status-quo annual print",
          "naive_1to1_tablets": "Naive 1-to-1 tablets",
          "grid_matched": "Grid-matched modality"}
METRIC_LABELS = {"tco_usd": "5-year cost (nominal USD)", "paper_t": "Paper (t)",
                 "ewaste_kg": "E-waste (kg)", "co2e_t": "CO2e (t)"}
COLORS = {"status_quo_print": "#9ca3af", "naive_1to1_tablets": "#c0392b", "grid_matched": "#2f855a"}


def _fmt(metric: str, v: float) -> str:
    if metric == "tco_usd":
        return f"${v/1e6:,.2f}M"
    return f"{v:,.0f}" if v >= 100 else f"{v:,.1f}"


@st.cache_data(show_spinner=False)
def _run(row_items: tuple, assumptions_items: tuple, learners: int, horizon: int,
         sensitivity: float, rank_by: str) -> dict:
    row = dict(row_items)
    assumptions = {k: dict(v) for k, v in assumptions_items}
    return lifecycle_comparison(row, assumptions, learners, horizon, sensitivity, rank_by)


def render_modality_view(row, assumptions: dict) -> dict:
    """Draw View 3 for one country row; returns the lifecycle_comparison output (for the brief)."""
    country = row.get("country", row.get("iso3", "this country"))
    st.header("Modality simulator")
    st.caption("Is swapping textbooks for tablets automatically greener? Five-year comparison for one "
               "cohort. A scenario model, not proof: every constant and its source is listed below.")

    c1, c2, c3, c4 = st.columns(4)
    learners = c1.number_input("Learners in the cohort", 1_000, 10_000_000, 100_000, step=10_000)
    horizon = c2.slider("Horizon (years)", 3, 10, 5)
    sens = c3.slider("Sensitivity: all constants together", -25, 25, 0, step=5, format="%d%%") / 100
    rank_by = c4.selectbox("Rank scenarios by", METRICS, index=3, format_func=METRIC_LABELS.get)

    out = _run(tuple(sorted((k, v) for k, v in dict(row).items() if k in ("iso3", "country", "elec_rural"))),
               tuple(sorted((k, tuple(sorted(v.items()))) for k, v in assumptions.items())),
               int(learners), int(horizon), float(sens), rank_by)

    elec = row.get("elec_rural")
    elec_txt = "missing" if out["tier_assumed"] else f"{float(elec):.0f}%"
    st.info(f"**{country}: grid tier {out['tier']}** (rural electricity access {elec_txt}, "
            f"used as a proxy for school power{'; tier 1 assumed' if out['tier_assumed'] else ''}).  \n"
            f"**Grid-matched modality:** {out['modality']}")

    cols = st.columns(4)
    for col, m in zip(cols, METRICS):
        fig = go.Figure(go.Bar(
            x=[LABELS[s] for s in out["scenarios"]], y=[out["scenarios"][s][m] for s in out["scenarios"]],
            marker_color=[COLORS[s] for s in out["scenarios"]],
            text=[_fmt(m, out["scenarios"][s][m]) for s in out["scenarios"]], textposition="outside"))
        fig.update_layout(title=METRIC_LABELS[m], height=330, margin=dict(l=10, r=10, t=40, b=10),
                          showlegend=False, xaxis_tickangle=-30, yaxis_visible=False)
        col.plotly_chart(fig, use_container_width=True)

    table = pd.DataFrame(out["scenarios"]).T.rename(index=LABELS, columns=METRIC_LABELS)
    st.dataframe(table.style.format({METRIC_LABELS["tco_usd"]: "${:,.0f}", METRIC_LABELS["paper_t"]: "{:,.1f}",
                                     METRIC_LABELS["ewaste_kg"]: "{:,.0f}", METRIC_LABELS["co2e_t"]: "{:,.1f}"}),
                 use_container_width=True)

    best = LABELS[out["ranking"][0]]
    st.markdown(f"**Ranking by {METRIC_LABELS[out['rank_by']].lower()}:** "
                + " → ".join(LABELS[s] for s in out["ranking"]) + f" (lowest first; best: {best}).")
    if out["ranking_flip_detail"]:
        st.warning(f"Sensitivity: {out['ranking_flip_detail']['note']}")
    else:
        st.success("Sensitivity: the ranking holds under every ±25% one-at-a-time and all-together test.")
    if out["range_flips"]:
        names = ", ".join(sorted({f"{r['constant']} ({r['at']})" for r in out["range_flips"]}))
        st.caption(f"Ranking also changes at the low/high end of: {names}.")

    with st.expander("Sensitivity detail (each constant moved ±25% on its own)"):
        sens_df = pd.DataFrame(out["sensitivity_table"])
        if not sens_df.empty:
            sens_df["ranking"] = sens_df["ranking"].apply(lambda r: " → ".join(LABELS[s] for s in r))
        st.dataframe(sens_df, use_container_width=True, hide_index=True)

    with st.expander("Assumptions and sources"):
        a = pd.DataFrame([{"constant": k, **{f: v[f] for f in ("base", "low", "high", "unit", "source")}}
                          for k, v in assumptions.items()])
        st.dataframe(a, use_container_width=True, hide_index=True)
        st.caption("'team assumption' marks constants without a published source. "
                   "Costs are nominal USD to match the Ghost Spend receipt.")
    return out
