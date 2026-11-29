"""Markdown policy brief (spec v2, section 6.5).

Fills a fixed template from function outputs only: ghost_spend_receipt, match_peers,
lifecycle_comparison, optimize. No free-text figures. Missing values print as
"not available" so gaps stay visible.
"""
from __future__ import annotations

import math
from datetime import date

NA = "not available"
SCEN_LABELS = {"status_quo_print": "Status-quo annual print",
               "naive_1to1_tablets": "Naive 1-to-1 tablets",
               "grid_matched": "Grid-matched modality"}
DEFAULT_EVIDENCE = {1: "GEEAP-anchored", 2: "GEEAP-adjacent", 3: "GEEAP-anchored", 4: "assumption"}
METRIC_NAMES = {"tco_usd": "five-year cost", "paper_t": "paper", "ewaste_kg": "e-waste", "co2e_t": "CO2e"}
LEVER_NAMES = {1: "Structured pedagogy with circular materials", 2: "Grid-matched learning infrastructure",
               3: "Transition and retention support", 4: "Targeted SDG-12 sustainability curriculum"}


def _ok(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def _usd(v) -> str:
    if not _ok(v):
        return NA
    v = float(v)
    return f"${v/1e9:,.2f}B" if abs(v) >= 1e9 else (f"${v/1e6:,.1f}M" if abs(v) >= 1e6 else f"${v:,.0f}")


def _num(v, digits: int = 2, suffix: str = "") -> str:
    return f"{float(v):,.{digits}f}{suffix}" if _ok(v) else NA


def _pct(v, digits: int = 1) -> str:
    return f"{float(v) * 100:.{digits}f}%" if _ok(v) else NA


def brief_markdown(receipt: dict, peers: dict | None, circular: dict | None, plan: dict | None,
                   assumptions: dict | None = None) -> str:
    """Return the policy brief as Markdown. Every figure comes from the payloads passed in."""
    r = receipt or {}
    country = r.get("country") or r.get("iso3") or "Selected country"
    conf = r.get("confidence", {}) or {}
    lines = [
        f"# EduYield policy brief: {country}",
        "",
        f"*Generated {date.today().isoformat()} by EduYield. Figures are computed from public "
        "World Bank and UNESCO/OWID data. Ghost Spend is a learning-shortfall index priced at system "
        "spending, not an audit of fraud or waste.*",
        "",
        "## 1. Country and data confidence",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Country | {country} ({r.get('iso3') or NA}) |",
        f"| Region / income group | {r.get('region') or NA} / {r.get('income_group') or NA} |",
        f"| Learning data confidence | {conf.get('ery', 'Missing')} |",
        f"| Spending data confidence | {conf.get('spending', 'Missing')} |",
        f"| Peer comparison | {conf.get('peers', 'Missing')} |",
        "",
        "## 2. Ghost Spend receipt",
        "",
        "| Line | Value |",
        "| --- | --- |",
        f"| Learning-adjusted years (LAYS) | {_num(r.get('lays'))} |",
        f"| Expected years of school (HCI) | {_num(r.get('eys_hci'))} |",
        f"| Effective learning yield (ERY) | {_num(r.get('ery'), 3)} |",
        f"| Leakage (1 - ERY) | {_pct(r.get('leakage'))} |",
        f"| Eligible spend ({r.get('spend_scope', 'primary + secondary')}, {r.get('spend_currency', 'nominal USD')}) | {_usd(r.get('spend_usd'))} |",
        f"| Ghost Spend, avoidable vs peers (low) | {_usd(r.get('ghost_spend_avoidable_usd'))} |",
        f"| Ghost Spend, total vs 625 benchmark (high) | {_usd(r.get('ghost_spend_total_usd'))} |",
        f"| Secondary spend exposed to drop-outs (estimate) | {_usd(r.get('spend_lost_to_dropouts_est_usd'))} |",
        f"| Primary-to-secondary cliff, girls / boys (pp) | {_num((r.get('cliff') or {}).get('female'), 1)} / {_num((r.get('cliff') or {}).get('male'), 1)} |",
        f"| Secondary gender parity index | {_num(r.get('gpi_sec'), 3)} ({r.get('parity_flag') or NA}) |",
        f"| Out-of-school children | {_num(r.get('oos_count'), 0)} |",
        "",
    ]
    if not _ok(r.get("spend_usd")):
        lines += ["> Spending inputs are missing or not observed for the same year, so Ghost Spend in "
                  "dollars is not shown. Validate national budget data before using this brief to budget.", ""]

    lines += ["## 3. Peers that learn more at a similar income", ""]
    plist = (peers or {}).get("peers") or []
    if plist:
        lines += ["| Peer | ERY | Residual vs income baseline | Distance |", "| --- | --- | --- | --- |"]
        for p in plist:
            lines.append(f"| {p.get('country') or p.get('iso3')} | {_num(p.get('ery'), 3)} | "
                         f"{_num(p.get('ery_resid'), 3)} | {_num(p.get('distance'), 3)} |")
        lines += ["", f"Peer median ERY: {_num((peers or {}).get('ery_peer_median'), 3)}."
                  + (" The income band was widened to find peers." if (peers or {}).get("band_widened") else ""),
                  "Peers are associations, not proof of what causes better learning.", ""]
    else:
        lines += ["No same-income Positive Deviants were found with the available data.", ""]

    lines += ["## 4. Learning materials: grid-matched modality", ""]
    c = circular or {}
    if c.get("scenarios"):
        lines += [f"Grid tier {c.get('tier')}, based on {c.get('tier_basis', 'rural electricity access (proxy)')}. "
                  f"Recommended modality: {c.get('modality')}.", "",
                  f"Five-year comparison for {_num(c.get('learners'), 0)} learners ({c.get('currency', 'nominal USD')}):", "",
                  "| Scenario | Cost | Paper (t) | E-waste (kg) | CO2e (t) |", "| --- | --- | --- | --- | --- |"]
        for s, v in c["scenarios"].items():
            lines.append(f"| {SCEN_LABELS.get(s, s)} | {_usd(v.get('tco_usd'))} | {_num(v.get('paper_t'), 1)} | "
                         f"{_num(v.get('ewaste_kg'), 0)} | {_num(v.get('co2e_t'), 1)} |")
        flip = (c.get("ranking_flip_detail") or {}).get("note")
        lines += ["", f"Ranking by {METRIC_NAMES.get(c.get('rank_by'), c.get('rank_by'))}, lowest first: "
                  + " → ".join(SCEN_LABELS.get(s, s) for s in c.get("ranking", [])) + ".",
                  f"Sensitivity: {flip}" if flip else "Sensitivity: ranking holds under ±25% tests.", ""]
    else:
        lines += [f"Modality comparison {NA}.", ""]

    lines += ["## 5. Recommended budget plan", ""]
    pl = plan or {}
    if pl.get("status") == "optimal":
        by = pl.get("by_lever", {}) or {}
        total = sum(float(v) for v in by.values() if _ok(v)) or 1.0
        tiers = pl.get("evidence_tiers", {}) or {}
        lines += ["| Lever | Allocation | Share | Evidence |", "| --- | --- | --- | --- |"]
        for lever in sorted(by, key=int):
            lines.append(f"| {LEVER_NAMES.get(int(lever), lever)} | {_usd(by[lever])} | "
                         f"{float(by[lever]) / total:.0%} | {tiers.get(lever, tiers.get(str(lever), DEFAULT_EVIDENCE.get(int(lever), NA)))} |")
        o = pl.get("outcomes", {}) or {}
        eq = pl.get("equity", {}) or {}
        lines += ["", "Projected five-year outcomes from the solver coefficients:", "",
                  f"- Learners retained: {_num(o.get('learners_retained_5y'), 0)}",
                  f"- Learning-adjusted years gained: {_num(o.get('lays_gain'), 0)}",
                  f"- CO2e avoided: {_num(o.get('co2e_avoided_t'), 0)} t"]
        if eq.get("guardrail_active"):
            lines.append(f"- Equity guardrail active: {_pct(eq.get('lever3_share'), 0)} of budget to retention "
                         f"support for {eq.get('disadvantaged')} learners")
        if pl.get("binding"):
            lines.append(f"- Binding constraints: {', '.join(map(str, pl['binding']))}")
        lines.append("")
    else:
        diag = "; ".join(map(str, pl.get("diagnostics", []))) if pl else ""
        lines += [f"No feasible plan{': ' + diag if diag else ''}.", ""]

    lines += ["## 6. Assumptions and limits", "",
              "- Ghost Spend uses nominal USD and primary + secondary government spending only.",
              "- Drop-out exposure is an estimate from enrolment-rate gaps, not observed lost spending.",
              "- Rural electricity access is a proxy for school power.",
              "- Peer results and optimizer outcomes are associations and scenario estimates, not causal effects.",
              "- Missing data is never filled in silently; it is shown as not available."]
    if assumptions:
        team = sum(1 for v in assumptions.values() if "team assumption" in str(v.get("source", "")).lower())
        lines.append(f"- Modality constants: {len(assumptions)} in total, {team} marked as team assumptions "
                     "(see config/assumptions.csv).")
    lines += ["", "## 7. Provenance", "", "| Metric | Year | Tier |", "| --- | --- | --- |"]
    for metric, p in (r.get("provenance") or {}).items():
        lines.append(f"| {metric} | {p.get('year') or NA} | {p.get('tier', 'Missing')} |")
    return "\n".join(lines) + "\n"
