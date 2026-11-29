"""Tests for Module D (src/optimizer.py). Run: python -m pytest tests -q"""
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.brief_exporter import brief_markdown  # noqa: E402
from src.optimizer import (GUARDRAILS, LEVERS, check_feasibility, load_coef_table,  # noqa: E402
                           optimize)

COEF = load_coef_table()
BUDGET = 25_000_000


def country(**overrides) -> pd.Series:
    base = {"iso3": "TST", "country": "Testland", "pop_0_14": 8_000_000, "cliff_f": 40.0,
            "cliff_m": 30.0, "gpi_sec": 1.0, "oos_count": 1_000_000, "grid_tier": 1}
    base.update(overrides)
    return pd.Series(base)


def test_budget_never_exceeded_and_spent():
    plan = optimize(country(), BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    assert plan["status"] == "optimal"
    assert plan["spent_usd"] <= BUDGET + 1
    assert plan["spent_usd"] == pytest.approx(BUDGET, rel=1e-6)


def test_diminishing_returns_prevent_all_in():
    plan = optimize(country(), BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    funded = [k for k in LEVERS if plan["by_lever"][k] > 0]
    assert len(funded) >= 2, "diminishing returns should spread the budget"


def test_bundling_rule_holds_even_when_environment_dominates():
    plan = optimize(country(), BUDGET, (0.0, 0.0, 1.0), "base", coef=COEF)
    assert plan["by_lever"][2] <= GUARDRAILS["bundling_ratio"] * plan["by_lever"][1] + 1


def test_equity_floor_routes_to_disadvantaged_girls():
    plan = optimize(country(gpi_sec=0.6), BUDGET, (0.0, 1.0, 0.0), "base", coef=COEF)
    assert plan["equity"]["guardrail_active"] is True
    assert plan["equity"]["disadvantaged"] == "female"
    assert plan["by_lever"][3] >= 0.25 * BUDGET - 1


def test_equity_floor_routes_to_disadvantaged_boys():
    plan = optimize(country(gpi_sec=1.3), BUDGET, (0.0, 1.0, 0.0), "base", coef=COEF)
    assert plan["equity"]["disadvantaged"] == "male"
    assert plan["by_lever"][3] >= 0.25 * BUDGET - 1


def test_no_equity_floor_inside_parity_band():
    plan = optimize(country(gpi_sec=1.03), BUDGET, (0.0, 1.0, 0.0), "base", coef=COEF)
    assert plan["equity"]["guardrail_active"] is False


def test_infeasible_equity_floor_reports_maximum():
    tiny = country(pop_0_14=2_000, cliff_f=5.0, cliff_m=5.0, gpi_sec=0.5)
    problems = check_feasibility(tiny, BUDGET, (0.4, 0.4, 0.2), GUARDRAILS, COEF)
    assert problems and "Maximum feasible floor" in problems[0]
    plan = optimize(tiny, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    assert plan["status"] == "infeasible"
    assert plan["diagnostics"]


@pytest.mark.parametrize("weights", [(0.5, 0.5, 0.5), (-0.2, 0.6, 0.6), (1.0, 0.0)])
def test_bad_weights_rejected(weights):
    plan = optimize(country(), BUDGET, weights, "base", coef=COEF)
    assert plan["status"] == "infeasible"


@pytest.mark.parametrize("budget", [0, -5, None])
def test_bad_budget_rejected(budget):
    assert optimize(country(), budget, (0.4, 0.4, 0.2), "base", coef=COEF)["status"] == "infeasible"


def test_extreme_budget_hits_caps_without_error():
    small = country(pop_0_14=50_000)
    plan = optimize(small, 5_000_000_000, (0.4, 0.4, 0.2), "base", coef=COEF)
    assert plan["status"] == "optimal"
    assert plan["spent_usd"] < 5_000_000_000
    assert any("could be placed" in d for d in plan["diagnostics"])


def test_never_offers_one_to_one_tablets():
    for tier in (1, 2, 3, None):
        plan = optimize(country(grid_tier=tier), BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
        assert plan["one_to_one_tablets_offered"] is False


def test_missing_data_country_still_solves_with_notes():
    nigeria_like = country(cliff_f=None, cliff_m=None, gpi_sec=None, oos_count=None, grid_tier=None)
    plan = optimize(nigeria_like, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    assert plan["status"] == "optimal"
    assert any("0-14 population" in d for d in plan["diagnostics"])
    assert any("tier 1" in d for d in plan["diagnostics"])


def test_fallback_is_valid_and_close_to_solver():
    row = country(gpi_sec=0.7)
    lp = optimize(row, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    fb = optimize(row, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF, force_fallback=True)
    assert fb["method"] == "rule_based_fallback"
    assert fb["spent_usd"] <= BUDGET + 1
    assert fb["by_lever"][2] <= 0.5 * fb["by_lever"][1] + 1
    assert fb["by_lever"][3] >= 0.25 * BUDGET - 1
    assert fb["outcomes"]["lays_gain"] <= lp["outcomes"]["lays_gain"] + 1


@pytest.mark.parametrize("scenario", ["conservative", "base", "optimistic"])
def test_every_scenario_solves(scenario):
    assert optimize(country(), BUDGET, (0.4, 0.4, 0.2), scenario, coef=COEF)["status"] == "optimal"


def test_brief_renders_the_plan():
    plan = optimize(country(gpi_sec=0.6), BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    md = brief_markdown({"country": "Testland"}, None, None, plan, None)
    assert "Recommended budget plan" in md
    assert "Structured pedagogy" in md or "Transition and retention" in md
    assert "Equity guardrail active" in md


def test_results_depend_on_country_context():
    poor_high_dropout = country(gdp_pc_usd=900, cliff_f=50.0, cliff_m=50.0, leakage=0.5)
    richer_low_dropout = country(gdp_pc_usd=8000, cliff_f=5.0, cliff_m=5.0, leakage=0.2)
    a = optimize(poor_high_dropout, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    b = optimize(richer_low_dropout, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
    assert a["outcomes"]["learners_retained_5y"] > b["outcomes"]["learners_retained_5y"]
    assert a["by_lever"][3] >= b["by_lever"][3]
    assert a["context"]["cost_multiplier"] < b["context"]["cost_multiplier"]


def test_real_panel_runs_for_every_country():
    scored = pd.read_parquet(ROOT / "data" / "processed" / "eduyield_scored.parquet")
    statuses = {"optimal": 0, "infeasible": 0}
    for _, row in scored.iterrows():
        plan = optimize(row, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
        statuses[plan["status"]] += 1
        if plan["status"] == "optimal":
            assert plan["spent_usd"] <= BUDGET + 1
    assert statuses["optimal"] > 150


def test_split_differs_between_real_countries():
    """The split must follow each country's needs, not fixed shares of the budget."""
    scored = pd.read_parquet(ROOT / "data" / "processed" / "eduyield_scored.parquet")
    splits = set()
    for iso in ["CIV", "TCD", "RWA", "SEN", "BRA", "AGO"]:
        row = scored[scored.iso3 == iso].iloc[0]
        plan = optimize(row, BUDGET, (0.4, 0.4, 0.2), "base", coef=COEF)
        assert plan["status"] == "optimal"
        splits.add(tuple(round(plan["by_lever"][k] / 1e6, 1) for k in LEVERS))
    assert len(splits) >= 4


def test_infrastructure_needs_children_without_power():
    """A country where every rural home has electricity should get little or no solar/device money."""
    no_power = country(rural_pop_pct=60.0, elec_rural=5.0)
    full_power = country(rural_pop_pct=60.0, elec_rural=100.0)
    a = optimize(no_power, BUDGET, (0.0, 0.0, 1.0), "base", coef=COEF)
    b = optimize(full_power, BUDGET, (0.0, 0.0, 1.0), "base", coef=COEF)
    assert b["by_lever"][2] == pytest.approx(0, abs=1)
    assert a["by_lever"][2] > b["by_lever"][2]
