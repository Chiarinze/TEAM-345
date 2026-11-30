"""Module C: grid-aware circular modality matrix (spec v2, section 6.3).

Compares three ways to supply learning materials to a cohort of learners over a
horizon (default 5 years):

* ``status_quo_print``   - annual single-use print
* ``naive_1to1_tablets`` - one tablet per learner, short life in low-grid settings
* ``grid_matched``       - the option that fits the country's grid tier

and reports total cost of ownership (nominal USD), paper (t), e-waste (kg) and
CO2e (t). Every constant comes from ``config/assumptions.csv``.

This is a scenario model, not proof: results are only as strong as the
constants, which is why the sensitivity sweep reports when the ranking flips.
Rural electricity access is used as a PROXY for school power and grid reliability.
"""
from __future__ import annotations

import csv
import math
from collections.abc import Mapping
from pathlib import Path

SCENARIOS = ("status_quo_print", "naive_1to1_tablets", "grid_matched")
METRICS = ("tco_usd", "paper_t", "ewaste_kg", "co2e_t")

MODALITY_BY_TIER = {
    1: "Multi-cohort durable print banks (4-5 year rotation) + one shared solar offline hub per 40 learners",
    2: "Shared ruggedized classroom device sets (~3 learners per device) + reusable print and slate kits",
    3: "Open-licence circular digital textbooks with refurbishment and take-back",
}

# Policy thresholds and fixed definitions are never scaled in sensitivity runs.
FIXED = {"tier1_max_rural_elec_pct", "tier2_max_rural_elec_pct", "print_rotation_status_quo_years"}

DEFAULT_ASSUMPTIONS_PATH = Path(__file__).resolve().parents[1] / "config" / "assumptions.csv"


# ---------------------------------------------------------------------------
# Assumptions
# ---------------------------------------------------------------------------
def load_assumptions(path: str | Path = DEFAULT_ASSUMPTIONS_PATH) -> dict:
    """Load config/assumptions.csv into {name: {base, low, high, unit, source}}."""
    out = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out[r["name"]] = {"base": float(r["base"]), "low": float(r["low"]),
                              "high": float(r["high"]), "unit": r["unit"], "source": r["source"]}
    return out


def _values(assumptions: Mapping, scale: float = 0.0, only: str | None = None) -> dict:
    """Base values, optionally scaled by (1 + scale): all non-fixed constants, or just `only`."""
    vals = {}
    for name, spec in assumptions.items():
        base = float(spec["base"]) if isinstance(spec, Mapping) else float(spec)
        if name not in FIXED and scale and (only is None or only == name):
            base *= (1 + scale)
        vals[name] = base
    # A share can't exceed 1 after scaling
    for share in ("takeback_recovery_rate", "refurb_cost_share", "device_repair_rate_per_year"):
        if share in vals:
            vals[share] = min(max(vals[share], 0.0), 1.0)
    return vals


# ---------------------------------------------------------------------------
# Grid tier
# ---------------------------------------------------------------------------
def grid_tier(elec_rural: float | None, assumptions: Mapping | None = None) -> int:
    """1: rural electricity < 40%, 2: 40 to < 75%, 3: >= 75%. Unknown -> 1 (caller flags it)."""
    t1 = float(assumptions["tier1_max_rural_elec_pct"]["base"]) if assumptions else 40.0
    t2 = float(assumptions["tier2_max_rural_elec_pct"]["base"]) if assumptions else 75.0
    try:
        v = float(elec_rural)
    except (TypeError, ValueError):
        return 1
    if not math.isfinite(v):
        return 1
    return 1 if v < t1 else (2 if v < t2 else 3)


# ---------------------------------------------------------------------------
# Scenario maths (spec section 6.3 equations)
# ---------------------------------------------------------------------------
def _print_block(v: dict, learners: float, horizon: float, rotation: float,
                 mass_mult: float = 1.0, cost_mult: float = 1.0) -> dict:
    """print_runs = horizon / rotation; paper_kg = learners*books*mass*runs."""
    runs = max(horizon / rotation, 1.0)
    books = learners * v["books_per_learner"] * runs
    paper_kg = books * v["book_mass_kg"] * mass_mult
    return {"materials": books * v["textbook_unit_cost_usd"] * cost_mult, "paper_kg": paper_kg,
            "co2e_kg": paper_kg * v["paper_factor_kgco2e_per_kg"]}


def _device_block(v: dict, fleet: float, horizon: float, unit_cost: float, mass: float,
                  embodied: float, lifespan: float, grid_powered: bool = True,
                  recovery: float = 0.0, refurb_share: float = 0.0) -> dict:
    """Devices bought = fleet * max(1, horizon / lifespan). Every unit bought is
    attributed to the horizon; e-waste = units * mass * (1 - recovery)."""
    units = fleet * max(1.0, horizon / lifespan)
    kwh = fleet * v["device_energy_kwh_per_year"] * horizon if grid_powered else 0.0
    return {
        "devices": units * unit_cost,
        "repair": fleet * unit_cost * v["device_repair_rate_per_year"] * horizon
                  + units * unit_cost * refurb_share,
        "energy": kwh * v["electricity_price_usd_per_kwh"],
        "end_of_life": units * v["device_eol_cost_usd"],
        "ewaste_kg": units * mass * (1 - recovery),
        "co2e_kg": units * embodied + kwh * v["grid_factor_kgco2e_per_kwh"],
        "units": units,
        "kwh": kwh,
    }


def _summarise(blocks: list[dict]) -> dict:
    tot = lambda k: sum(b.get(k, 0.0) for b in blocks)
    tco = tot("materials") + tot("devices") + tot("repair") + tot("energy") + tot("end_of_life")
    return {"tco_usd": round(tco, 2), "paper_t": round(tot("paper_kg") / 1000, 3),
            "ewaste_kg": round(tot("ewaste_kg"), 1), "co2e_t": round(tot("co2e_kg") / 1000, 3)}


def scenario_lifecycle(modality: str, num_learners: int, grid_tier: int, assumptions: Mapping,
                       horizon_years: int = 5, scale: float = 0.0, only: str | None = None) -> dict:
    """One scenario's 5-year footprint: {'tco_usd', 'paper_t', 'ewaste_kg', 'co2e_t'}.

    `modality` is one of SCENARIOS. Matches the per-modality call used by the app.
    """
    v = _values(assumptions, scale, only)
    L, H = float(num_learners), float(horizon_years)
    if modality == "status_quo_print":
        return _summarise([_print_block(v, L, H, v["print_rotation_status_quo_years"])])
    if modality == "naive_1to1_tablets":
        return _summarise([_device_block(v, L, H, v["tablet_cost_usd"], v["tablet_mass_kg"],
                                         v["tablet_embodied_kgco2e"], v["tablet_lifespan_low_grid_years"])])
    if modality != "grid_matched":
        raise ValueError(f"unknown modality {modality!r}; expected one of {SCENARIOS}")
    if grid_tier == 1:
        hubs = math.ceil(L / v["learners_per_solar_hub"])
        hub = _device_block(v, hubs, H, v["solar_hub_cost_usd"], v["solar_hub_mass_kg"],
                            v["solar_hub_embodied_kgco2e"], v["solar_hub_lifespan_years"], grid_powered=False)
        books = _print_block(v, L, H, v["print_rotation_durable_years"],
                             v["durable_book_mass_multiplier"], v["durable_book_cost_multiplier"])
        return _summarise([books, hub])
    if grid_tier == 2:
        fleet = math.ceil(L / v["learners_per_shared_device"])
        dev = _device_block(v, fleet, H, v["rugged_device_cost_usd"], v["rugged_device_mass_kg"],
                            v["rugged_embodied_kgco2e"], v["rugged_device_lifespan_years"])
        books = _print_block(v, L, H, v["print_rotation_reusable_years"],
                             v["durable_book_mass_multiplier"], v["durable_book_cost_multiplier"])
        runs = max(H / v["print_rotation_reusable_years"], 1.0)
        slates = {"materials": L * v["slate_kit_cost_usd_per_learner"] * runs}
        return _summarise([dev, books, slates])
    if grid_tier == 3:
        dev = _device_block(v, L, H, v["tablet_cost_usd"], v["tablet_mass_kg"], v["tablet_embodied_kgco2e"],
                            v["refurbished_lifespan_years"], recovery=v["takeback_recovery_rate"],
                            refurb_share=v["refurb_cost_share"])
        return _summarise([dev])
    raise ValueError(f"grid_tier must be 1, 2 or 3, got {grid_tier!r}")


def _all(tier: int, learners: int, assumptions: Mapping, horizon: int,
         scale: float = 0.0, only: str | None = None) -> dict:
    return {s: scenario_lifecycle(s, learners, tier, assumptions, horizon, scale, only) for s in SCENARIOS}


def _rank(scen: dict, by: str) -> list[str]:
    return sorted(scen, key=lambda s: (scen[s][by], SCENARIOS.index(s)))


# ---------------------------------------------------------------------------
# Public entry point (spec section 12 signature)
# ---------------------------------------------------------------------------
def lifecycle_comparison(row: Mapping, assumptions: Mapping, learners: int = 100_000,
                         horizon_years: int = 5, sensitivity: float = 0.0,
                         rank_by: str = "co2e_t", sweep: tuple[float, ...] = (0.05, 0.10, 0.15, 0.20, 0.25)) -> dict:
    """Compare the three scenarios for one country row.

    sensitivity: multiplier applied to ALL non-fixed constants together (e.g. 0.25 = +25%).
    Returns the spec shape plus 'sensitivity_table' (one-at-a-time +/- sweep) and
    'ranking_flip_detail'. Ranking is lowest-first on `rank_by`.
    """
    if rank_by not in METRICS:
        raise ValueError(f"rank_by must be one of {METRICS}")
    elec = row.get("elec_rural") if hasattr(row, "get") else None
    tier_known = elec is not None and not (isinstance(elec, float) and math.isnan(elec))
    tier = grid_tier(elec, assumptions)
    tier_assumed = not tier_known

    scen = _all(tier, learners, assumptions, horizon_years, sensitivity)
    base_rank = _rank(scen, rank_by)
    sq = scen["status_quo_print"]
    delta = {s: {m: round(scen[s][m] - sq[m], 3) for m in METRICS} for s in SCENARIOS}

    # One-at-a-time and all-together sweep around the chosen sensitivity point
    table, flips = [], []
    names = [n for n in assumptions if n not in FIXED]
    for step in sweep:
        for sign in (-1, 1):
            s = sensitivity + sign * step
            together = _rank(_all(tier, learners, assumptions, horizon_years, s), rank_by)
            if together != base_rank:
                flips.append((step, "ALL constants together", sign))
            for n in names:
                shifted = _shift(assumptions, n, s, sensitivity)
                r = _rank(_all(tier, learners, shifted, horizon_years, sensitivity), rank_by)
                if step == sweep[-1]:
                    table.append({"constant": n, "change": f"{sign * step:+.0%}", "ranking": r,
                                  "ranking_changed": r != base_rank})
                if r != base_rank:
                    flips.append((step, n, sign))
    # Low/high range from assumptions.csv, one constant at a time (sensitivity point held)
    range_table = []
    for n in names:
        for label in ("low", "high"):
            val = float(assumptions[n][label])
            if val == float(assumptions[n]["base"]):
                continue
            moved = {k: dict(spec) for k, spec in assumptions.items()}
            moved[n]["base"] = val
            r = _rank(_all(tier, learners, moved, horizon_years, sensitivity), rank_by)
            if r != base_rank:
                range_table.append({"constant": n, "at": label, "value": val, "ranking": r})
    flip_at, detail = None, None
    if flips:
        step, name, sign = min(flips, key=lambda f: f[0])
        flip_at = round(sign * step, 4)
        detail = {"multiplier": flip_at, "constant": name,
                  "note": f"Ranking by {rank_by} changes when {name} moves {flip_at:+.0%}."}

    return {
        "iso3": row.get("iso3") if hasattr(row, "get") else None,
        "tier": tier,
        "tier_assumed": tier_assumed,
        "tier_basis": "rural electricity access (proxy for school power)"
                      + ("; missing, so tier 1 assumed" if tier_assumed else ""),
        "modality": MODALITY_BY_TIER[tier],
        "learners": learners,
        "horizon_years": horizon_years,
        "sensitivity": sensitivity,
        "currency": "nominal USD",
        "scenarios": scen,
        "delta_vs_status_quo": delta,
        "ranking": base_rank,
        "rank_by": rank_by,
        "ranking_flips_at": flip_at,
        "ranking_flip_detail": detail,
        "sensitivity_table": table,
        "range_flips": range_table,
        "framing": "Scenario model, not proof. Every constant is listed with its source.",
    }


def _shift(assumptions: Mapping, name: str, s: float, base_s: float) -> dict:
    """Copy of assumptions where `name` is moved by s and every other constant by base_s,
    expressed so that scenario_lifecycle(..., scale=base_s) gives that result."""
    out = {}
    for k, spec in assumptions.items():
        spec = dict(spec)
        if k == name and k not in FIXED:
            spec["base"] = float(spec["base"]) * (1 + s) / (1 + base_s) if (1 + base_s) else float(spec["base"])
        out[k] = spec
    return out


def footprint_baseline(row: Mapping, assumptions: Mapping, learners: int = 100_000,
                       horizon_years: int = 5) -> dict:
    """Status-quo print footprint for Module A's receipt, per year and per cohort size."""
    s = scenario_lifecycle("status_quo_print", learners, grid_tier(row.get("elec_rural"), assumptions),
                           assumptions, horizon_years)
    return {"paper_t": round(s["paper_t"] / horizon_years, 3), "ewaste_kg": 0.0,
            "co2e_t": round(s["co2e_t"] / horizon_years, 3), "per": f"year, {learners:,} learners"}
