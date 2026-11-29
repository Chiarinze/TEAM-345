"""Module D: budget optimizer (spec v2, section 6.4).

Splits a discretionary education budget across four levers:

    1  Structured pedagogy with circular materials
    2  Grid-matched learning infrastructure (only alongside lever 1: bundling rule)
    3  Primary-to-secondary transition and retention support
    4  Targeted SDG-12 sustainability curriculum (low evidence)

Each lever has three spending tranches with falling weights (w1 > w2 > w3), so returns
diminish inside a plain linear program. The solver is SciPy's HiGHS (`scipy.optimize.linprog`).
PuLP was dropped because PuLP 4.x no longer bundles the CBC solver, which would break
deployment on Streamlit Cloud. SciPy ships with scikit-learn, so no extra install is needed.

If the solver fails for any reason, a transparent rule-based fallback fills the same
constraints greedily and says so in `method` and `diagnostics`.

IMPORTANT: every coefficient in config/coef_table.csv is a provisional team assumption.
Outcomes are illustrative scenario estimates, not evidence-backed impact numbers.
"""
from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd

LEVERS = (1, 2, 3, 4)
LEVER_NAMES = {
    1: "Structured pedagogy with circular materials",
    2: "Grid-matched learning infrastructure",
    3: "Transition and retention support",
    4: "Targeted SDG-12 sustainability curriculum",
}
TRANCHE_SHARES = (0.40, 0.35, 0.25)
GUARDRAILS = {"equity_floor_share": 0.25, "parity_band": 0.05, "bundling_ratio": 0.5}
SCENARIOS = ("conservative", "base", "optimistic")
DEFAULT_COEF_PATH = Path(__file__).resolve().parents[1] / "config" / "coef_table.csv"
# References for the country context multipliers (computed from eduyield_scored.parquet, 29 Nov 2026):
# REF_GDP_PC_USD ~ GDP per person of a typical low-income panel country (10th percentile: $932);
# REF_CLIFF_PP = median positive primary-to-secondary cliff (135 gender-country values);
# REF_LEAKAGE = median leakage across the 172 countries with ERY.
REF_GDP_PC_USD = 1000.0
REF_CLIFF_PP = 16.82
REF_LEAKAGE = 0.3371
ILLUSTRATIVE_NOTE = ("Illustrative only: optimizer coefficients are provisional team assumptions, "
                     "not evidence-backed impact estimates.")


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
def load_coef_table(path: str | Path = DEFAULT_COEF_PATH) -> pd.DataFrame:
    """Load config/coef_table.csv and add a numeric unit cost (USD per learner)."""
    coef = pd.read_csv(path)
    coef["unit_cost_usd"] = coef["unit_cost_basis"].map(_parse_unit_cost)
    return coef


def _parse_unit_cost(text) -> float | None:
    match = re.search(r"\$\s*([\d,]+(?:\.\d+)?)", str(text))
    return float(match.group(1).replace(",", "")) if match else None


def _num(row: Mapping, key: str) -> float | None:
    try:
        value = float(row.get(key))
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _normalise_weights(weights: Sequence[float]) -> tuple[float, float, float]:
    alpha, beta, gamma = (float(w) for w in weights)
    return alpha, beta, gamma


def _coef_rows(coef: pd.DataFrame, scenario: str) -> dict[int, pd.Series]:
    rows = coef[coef["scenario"] == scenario]
    out = {int(r["lever"]): r for _, r in rows.iterrows()}
    missing = [k for k in LEVERS if k not in out]
    if missing:
        raise ValueError(f"coef_table has no '{scenario}' row for lever(s) {missing}")
    return out


def _equity(row: Mapping, guardrails: Mapping) -> dict:
    """Is the gender guardrail active, and which gender is disadvantaged?"""
    gpi = _num(row, "gpi_sec")
    band = float(guardrails.get("parity_band", GUARDRAILS["parity_band"]))
    active = gpi is not None and abs(gpi - 1) > band
    disadvantaged = None
    if active:
        disadvantaged = "female" if gpi < 1 else "male"
    return {"gpi_sec": gpi, "guardrail_active": active, "disadvantaged": disadvantaged}


def _addressable_learners(row: Mapping, equity: Mapping) -> tuple[dict[int, float | None], list[str]]:
    """N[k]: learners each lever can reach (spec 6.4). Returns values and notes."""
    notes: list[str] = []
    pop = _num(row, "pop_0_14")
    n = {1: pop, 2: pop, 4: pop}
    # Lever 2 (solar hubs, shared devices) only serves children without power: rural children
    # times the share of rural homes without electricity.
    rural, elec = _num(row, "rural_pop_pct"), _num(row, "elec_rural")
    if pop is not None and rural is not None and elec is not None:
        n[2] = pop * rural / 100 * max(0.0, 100 - elec) / 100
    elif pop is not None:
        notes.append("Rural or electricity data missing, so the infrastructure lever is sized from all children.")
    cliff_f, cliff_m = _num(row, "cliff_f"), _num(row, "cliff_m")
    if equity.get("disadvantaged") == "female" and cliff_f is not None:
        cliff = cliff_f
    elif equity.get("disadvantaged") == "male" and cliff_m is not None:
        cliff = cliff_m
    else:
        known = [c for c in (cliff_f, cliff_m) if c is not None]
        cliff = sum(known) / len(known) if known else None
    if pop is not None and cliff is not None:
        n[3] = pop * max(cliff, 0.0) / 100
    elif _num(row, "oos_count") is not None:
        n[3] = _num(row, "oos_count")
        notes.append("Retention lever sized from the out-of-school count (no primary-to-secondary cliff data).")
    else:
        n[3] = pop
        notes.append("Retention lever sized from the 0-14 population (no cliff or out-of-school data), "
                     "so its cap is an upper bound.")
    if pop is None:
        notes.append("0-14 population missing, so lever caps could not be set.")
    return n, notes


def _disadvantaged_cliff(row: Mapping, equity: Mapping) -> float | None:
    cliff_f, cliff_m = _num(row, "cliff_f"), _num(row, "cliff_m")
    if equity.get("disadvantaged") == "female" and cliff_f is not None:
        return cliff_f
    if equity.get("disadvantaged") == "male" and cliff_m is not None:
        return cliff_m
    known = [c for c in (cliff_f, cliff_m) if c is not None]
    return sum(known) / len(known) if known else None


def _adjusted_coefficients(coef_rows: Mapping[int, pd.Series], row: Mapping,
                           equity: Mapping) -> tuple[dict[int, dict], dict, list[str]]:
    """Make the per-dollar coefficients country-specific (spec 6.4), transparently.

    * Unit costs scale with GDP per person (spec: C[k] scaled by income), so a dollar reaches
      fewer learners in richer countries: per-dollar impacts are divided by the same factor.
    * Retention for lever 3 scales with the country's own primary-to-secondary cliff for the
      disadvantaged gender (spec: "R[3] uses that gender's cliff").
    * Learning gains scale with the country's leakage: more room to improve, more LAYS per dollar.
    Multipliers are clipped so no single input dominates; missing inputs leave a multiplier at 1.
    """
    notes: list[str] = []
    gdp = _num(row, "gdp_pc_usd")
    if gdp is None:
        cost = 1.0
        notes.append("GDP per person missing, so unit costs are not adjusted for income.")
    else:
        cost = min(max(gdp / REF_GDP_PC_USD, 0.5), 4.0)
    cliff = _disadvantaged_cliff(row, equity)
    retention = 1.0 if cliff is None else min(max(cliff / REF_CLIFF_PP, 0.25), 3.0)
    if cliff is None:
        notes.append("No retention-cliff data, so retention impact uses the cross-country default.")
    leak = _num(row, "leakage")
    learning = 1.0 if leak is None else min(max(leak / REF_LEAKAGE, 0.5), 1.5)
    adj = {}
    for k in LEVERS:
        r = coef_rows[k]
        unit = r.get("unit_cost_usd")
        adj[k] = {
            "R": float(r["retention_per_usd_m"]) * (retention if k == 3 else 1.0) / cost,
            "L": float(r["lays_per_usd_m"]) * learning / cost,
            "S": float(r["co2e_per_usd_m"]) / cost,
            "unit": float(unit) * cost if unit is not None and not pd.isna(unit) else None,
        }
    context = {"cost_multiplier": round(cost, 3), "retention_multiplier_lever3": round(retention, 3),
               "learning_multiplier": round(learning, 3), "reference_gdp_pc_usd": REF_GDP_PC_USD,
               "reference_cliff_pp": REF_CLIFF_PP, "reference_leakage": REF_LEAKAGE}
    return adj, context, notes


def _caps(n: Mapping[int, float | None], adj: Mapping[int, dict], budget: float,
          floor_share: float = 0.0, rho: float = GUARDRAILS["bundling_ratio"]) -> dict[tuple[int, int], float]:
    """Tranche caps in USD, sized by how big each lever's problem is in this country.

    need[k] = C[k] * N[k]: what it would cost to reach every learner in lever k's target group
    (all children for levers 1 and 4, children without power for lever 2, children who drop
    out between primary and secondary for lever 3).

    room[k] = min(need[k], B * need[k] / max(need)): the country's biggest problem may absorb
    the whole budget; smaller problems get room in proportion. Tranches split each lever's
    room as s = (0.40, 0.35, 0.25) with falling weights, so returns still diminish.

    Why not the spec's U[k,m] = s[m] * C[k] * N[k]? At national scale C*N runs to billions,
    so a USD 25M budget never leaves tranche 1 and the solver goes all-in on one lever.
    Why not s[m] * min(B, C*N)? Then every large country gets the same split (the caps are
    fixed shares of the budget). Need-proportional room fixes both.

    When the equity guardrail is active, lever 3's room is raised (within its need) so the
    floor can be met.
    """
    need = {}
    for k in LEVERS:
        unit, reach = adj[k]["unit"], n.get(k)
        need[k] = float(unit) * float(reach) if unit is not None and reach is not None else 0.0
    biggest = max(need.values())
    room = {k: (min(need[k], budget * need[k] / biggest) if biggest > 0 else 0.0) for k in LEVERS}
    if floor_share > 0:
        room[3] = max(room[3], min(need[3], floor_share * budget))
    # Make sure the budget can actually be placed: lever 2 can only use rho x lever 1's room
    # (bundling rule), so if the usable room is short, grow every lever in proportion (never
    # beyond its need) until it fits.
    for _ in range(20):
        usable = room[1] + room[3] + room[4] + min(room[2], rho * room[1])
        if usable >= budget - 1.0 or usable <= 0:
            break
        grown = {k: min(need[k], room[k] * budget / usable) for k in LEVERS}
        if all(abs(grown[k] - room[k]) < 1.0 for k in LEVERS):
            break
        room = grown
    return {(k, m): share * room[k] for k in LEVERS for m, share in enumerate(TRANCHE_SHARES, start=1)}


def _value_per_usd(adj: Mapping[int, dict], weights: tuple[float, float, float]) -> dict[int, float]:
    """alpha*R + beta*L + gamma*S, each divided by its max across levers (spec 6.4)."""
    alpha, beta, gamma = weights
    r = {k: adj[k]["R"] for k in LEVERS}
    l = {k: adj[k]["L"] for k in LEVERS}
    s = {k: adj[k]["S"] for k in LEVERS}
    rmax, lmax, smax = max(r.values()) or 1, max(l.values()) or 1, max(s.values()) or 1
    return {k: alpha * r[k] / rmax + beta * l[k] / lmax + gamma * s[k] / smax for k in LEVERS}


# ---------------------------------------------------------------------------
# Feasibility pre-check (spec 6.4)
# ---------------------------------------------------------------------------
def check_feasibility(row: Mapping, budget_usd: float, weights: Sequence[float],
                      guardrails: Mapping | None = None, coef: pd.DataFrame | None = None,
                      scenario: str = "base") -> list[str]:
    """Return a list of problems; an empty list means the problem can be solved."""
    guardrails = {**GUARDRAILS, **(guardrails or {})}
    coef = load_coef_table() if coef is None else coef
    problems: list[str] = []

    if budget_usd is None or not math.isfinite(float(budget_usd)) or float(budget_usd) <= 0:
        problems.append("Budget must be a positive number of US dollars.")
    if len(tuple(weights)) != 3:
        problems.append("Weights must be three numbers: retention, learning, environment.")
        return problems
    w = [float(x) for x in weights]
    if any(x < 0 for x in w):
        problems.append("Weights must be non-negative.")
    if abs(sum(w) - 1) > 1e-6:
        problems.append(f"Weights must sum to 1 (they sum to {sum(w):.3f}).")
    if scenario not in set(coef["scenario"]):
        problems.append(f"Unknown scenario '{scenario}'.")
        return problems
    if problems:
        return problems

    rows = _coef_rows(coef, scenario)
    equity = _equity(row, guardrails)
    n, _ = _addressable_learners(row, equity)
    adj, _, _ = _adjusted_coefficients(rows, row, equity)
    floor_share = float(guardrails["equity_floor_share"]) if equity["guardrail_active"] else 0.0
    caps = _caps(n, adj, float(budget_usd), floor_share, float(guardrails["bundling_ratio"]))
    if equity["guardrail_active"]:
        floor_share = float(guardrails["equity_floor_share"])
        lever3_room = sum(caps[(3, m)] for m in (1, 2, 3))
        need = floor_share * float(budget_usd)
        if need > lever3_room + 1e-6:
            max_share = lever3_room / float(budget_usd)
            max_budget = lever3_room / floor_share if floor_share > 0 else None
            problems.append(
                f"Equity floor needs ${need:,.0f} for retention support, but lever 3 can absorb only "
                f"${lever3_room:,.0f}. Maximum feasible floor at this budget: {max_share:.1%}; "
                f"maximum feasible budget at a {floor_share:.0%} floor: "
                + (f"${max_budget:,.0f}." if max_budget is not None else "n/a."))
    return problems


# ---------------------------------------------------------------------------
# Solve
# ---------------------------------------------------------------------------
def _solve_lp(budget: float, value: Mapping[int, float], tw: Mapping[tuple[int, int], float],
              caps: Mapping[tuple[int, int], float], rho: float, floor: float):
    """Linear program in USD millions. Returns {(k, m): usd} or None if the solver fails."""
    from scipy.optimize import linprog

    keys = [(k, m) for k in LEVERS for m in (1, 2, 3)]
    scale = 1e6
    c = np.array([-(value[k] * tw[(k, m)]) for k, m in keys])  # linprog minimises
    a_ub, b_ub = [], []
    a_ub.append([1.0] * len(keys)); b_ub.append(budget / scale)                      # budget
    a_ub.append([(1.0 if k == 2 else (-rho if k == 1 else 0.0)) for k, _ in keys])  # bundling
    b_ub.append(0.0)
    if floor > 0:
        a_ub.append([(-1.0 if k == 3 else 0.0) for k, _ in keys]); b_ub.append(-floor / scale)
    bounds = [(0.0, caps[key] / scale) for key in keys]
    try:
        res = linprog(c, A_ub=np.array(a_ub), b_ub=np.array(b_ub), bounds=bounds, method="highs")
    except Exception:  # noqa: BLE001 - any solver error triggers the fallback
        return None
    if res.status != 0 or res.x is None:
        return None
    return {key: max(0.0, float(x)) * scale for key, x in zip(keys, res.x)}


def rule_based_allocation(budget: float, value: Mapping[int, float], tw: Mapping[tuple[int, int], float],
                          caps: Mapping[tuple[int, int], float], rho: float, floor: float) -> dict:
    """Greedy fallback with the same constraints: equity floor first, then best value per dollar."""
    alloc = {key: 0.0 for key in caps}
    remaining = budget
    # 1. Equity floor into lever 3, best tranches first
    need = min(floor, remaining)
    for m in (1, 2, 3):
        take = min(caps[(3, m)] - alloc[(3, m)], need)
        alloc[(3, m)] += take; need -= take; remaining -= take
    # 2. Fill remaining budget by value per dollar, respecting the bundling rule
    order = sorted(caps, key=lambda key: value[key[0]] * tw[key], reverse=True)
    for key in order:
        if remaining <= 1e-6:
            break
        room = caps[key] - alloc[key]
        if key[0] == 2:
            lever1 = sum(alloc[(1, m)] for m in (1, 2, 3))
            lever2 = sum(alloc[(2, m)] for m in (1, 2, 3))
            room = min(room, rho * lever1 - lever2)
        take = max(0.0, min(room, remaining))
        alloc[key] += take
        remaining -= take
    return alloc


def optimize(row: Mapping, budget_usd: float, weights: Sequence[float] = (0.4, 0.4, 0.2),
             scenario: str = "base", guardrails: Mapping | None = None,
             coef: pd.DataFrame | None = None, force_fallback: bool = False) -> dict:
    """Allocate a budget across the four levers (spec section 12 signature).

    weights = (alpha, beta, gamma) for retention, learning (LAYS) and environment (CO2e); sum to 1.
    Returns the shape consumed by src/brief_exporter.brief_markdown.
    """
    guardrails = {**GUARDRAILS, **(guardrails or {})}
    coef = load_coef_table() if coef is None else coef
    if "unit_cost_usd" not in coef:
        coef = coef.assign(unit_cost_usd=coef["unit_cost_basis"].map(_parse_unit_cost))
    weights = _normalise_weights(weights) if len(tuple(weights)) == 3 else tuple(weights)
    base = {
        "iso3": row.get("iso3"), "country": row.get("country"), "scenario": scenario,
        "budget_usd": float(budget_usd) if budget_usd is not None else None,
        "weights": {"retention": weights[0] if len(weights) == 3 else None,
                    "learning": weights[1] if len(weights) == 3 else None,
                    "environment": weights[2] if len(weights) == 3 else None},
        "guardrails": dict(guardrails), "currency": "nominal USD", "note": ILLUSTRATIVE_NOTE,
    }

    problems = check_feasibility(row, budget_usd, weights, guardrails, coef, scenario)
    equity = _equity(row, guardrails)
    if problems:
        return {**base, "status": "infeasible", "method": None, "diagnostics": problems,
                "allocation": [], "by_lever": {}, "outcomes": {}, "binding": [],
                "evidence_tiers": {}, "equity": {**equity, "lever3_share": None}}

    budget = float(budget_usd)
    rows = _coef_rows(coef, scenario)
    n, notes = _addressable_learners(row, equity)
    adj, context, ctx_notes = _adjusted_coefficients(rows, row, equity)
    notes = notes + ctx_notes
    floor_share = float(guardrails["equity_floor_share"]) if equity["guardrail_active"] else 0.0
    caps = _caps(n, adj, budget, floor_share, float(guardrails["bundling_ratio"]))
    value = _value_per_usd(adj, weights)
    tw = {(k, m): float(rows[k][f"w{m}"]) for k in LEVERS for m in (1, 2, 3)}
    rho = float(guardrails["bundling_ratio"])
    floor = float(guardrails["equity_floor_share"]) * budget if equity["guardrail_active"] else 0.0

    tier_raw = _num(row, "grid_tier")
    diagnostics = list(notes)
    if tier_raw is None:
        diagnostics.append("Grid tier missing, so tier 1 (low grid) is assumed for lever 2.")

    alloc = None if force_fallback else _solve_lp(budget, value, tw, caps, rho, floor)
    method = "linear_program_highs"
    if alloc is None:
        alloc = rule_based_allocation(budget, value, tw, caps, rho, floor)
        method = "rule_based_fallback"
        diagnostics.append("Solver unavailable or failed; used the rule-based fallback with the same guardrails.")

    by_lever = {k: round(sum(alloc[(k, m)] for m in (1, 2, 3)), 2) for k in LEVERS}
    spent = sum(by_lever.values())

    # Outcomes from the same allocation and coefficients, with tranche weights (diminishing returns)
    def outcome(key: str) -> float:
        return sum(adj[k][key] * tw[(k, m)] * alloc[(k, m)] / 1e6 for k in LEVERS for m in (1, 2, 3))

    binding = []
    if spent >= budget - 1.0:
        binding.append("budget")
    if by_lever[2] >= rho * by_lever[1] - 1.0 and by_lever[1] > 0:
        binding.append(f"bundling: infrastructure <= {rho:g} x pedagogy")
    if floor > 0 and by_lever[3] <= floor + 1.0:
        binding.append(f"equity floor: >= {guardrails['equity_floor_share']:.0%} to retention support")
    full = [f"lever {k} tranche {m}" for (k, m) in alloc if caps[(k, m)] > 0 and alloc[(k, m)] >= caps[(k, m)] - 1.0]
    if full:
        binding.append("tranche caps: " + ", ".join(full))
    if spent < budget - 1.0:
        diagnostics.append(f"Only ${spent:,.0f} of ${budget:,.0f} could be placed: every lever reached its cap.")

    return {
        **base,
        "status": "optimal",
        "method": method,
        "diagnostics": diagnostics,
        "allocation": [{"lever": k, "tranche": m, "spend_usd": round(alloc[(k, m)], 2)}
                       for k in LEVERS for m in (1, 2, 3)],
        "by_lever": by_lever,
        "spent_usd": round(spent, 2),
        "caps_usd": {k: round(sum(caps[(k, m)] for m in (1, 2, 3)), 2) for k in LEVERS},
        "outcomes": {"learners_retained_5y": round(outcome("R"), 0),
                     "lays_gain": round(outcome("L"), 0),
                     "co2e_avoided_t": round(outcome("S"), 0)},
        "context": context,
        "binding": binding,
        "evidence_tiers": {k: str(rows[k]["evidence_tier"]) for k in LEVERS},
        "equity": {**equity, "lever3_share": round(by_lever[3] / spent, 4) if spent else None},
        "one_to_one_tablets_offered": False,
        "lever2_modality_tier": int(tier_raw) if tier_raw is not None else 1,
    }
