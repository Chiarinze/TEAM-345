"""Tests for Module C. Run: python -m pytest tests/test_circular_matrix.py -q"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

from src.circular_matrix import (METRICS, SCENARIOS, grid_tier, lifecycle_comparison,
                                 load_assumptions, scenario_lifecycle)

A = load_assumptions(ROOT / "config" / "assumptions.csv")


def test_assumptions_complete_and_sourced():
    for name, spec in A.items():
        assert spec["source"].strip(), f"{name} has no source"
        assert spec["low"] <= spec["base"] <= spec["high"], f"{name} base outside low/high"


@pytest.mark.parametrize("elec,tier", [(0, 1), (39.9, 1), (40, 2), (74.9, 2), (75, 3), (100, 3)])
def test_grid_tier_thresholds(elec, tier):
    assert grid_tier(elec, A) == tier


@pytest.mark.parametrize("elec", [None, float("nan"), "n/a"])
def test_missing_electricity_defaults_to_tier1_and_is_flagged(elec):
    assert grid_tier(elec, A) == 1
    out = lifecycle_comparison({"iso3": "X", "elec_rural": None}, A)
    assert out["tier"] == 1 and out["tier_assumed"] is True


def test_output_shape_matches_spec():
    out = lifecycle_comparison({"iso3": "TCD", "elec_rural": 3.0}, A)
    for key in ("tier", "tier_assumed", "modality", "scenarios", "delta_vs_status_quo",
                "ranking", "ranking_flips_at"):
        assert key in out
    assert set(out["scenarios"]) == set(SCENARIOS)
    for s in SCENARIOS:
        assert set(out["scenarios"][s]) == set(METRICS)
        assert all(v >= 0 and math.isfinite(v) for v in out["scenarios"][s].values())
    assert sorted(out["ranking"]) == sorted(SCENARIOS)
    assert out["delta_vs_status_quo"]["status_quo_print"] == {m: 0 for m in METRICS}


def test_status_quo_paper_matches_hand_calculation():
    # 100,000 learners x 4 books x 0.30 kg x 5 annual runs = 600 t
    s = scenario_lifecycle("status_quo_print", 100_000, 1, A, 5)
    assert s["paper_t"] == pytest.approx(600.0)
    assert s["ewaste_kg"] == 0


def test_naive_tablets_never_beat_grid_matched_in_low_grid():
    for elec in (3.0, 24.6, 55.0):
        sc = lifecycle_comparison({"iso3": "X", "elec_rural": elec}, A)["scenarios"]
        for m in ("tco_usd", "co2e_t", "ewaste_kg"):
            assert sc["grid_matched"][m] < sc["naive_1to1_tablets"][m]


def test_durable_print_cuts_paper_in_tier1():
    sc = lifecycle_comparison({"iso3": "X", "elec_rural": 3.0}, A)["scenarios"]
    assert sc["grid_matched"]["paper_t"] < 0.3 * sc["status_quo_print"]["paper_t"]


def test_sensitivity_scales_outputs():
    base = lifecycle_comparison({"iso3": "X", "elec_rural": 3.0}, A)["scenarios"]["status_quo_print"]
    up = lifecycle_comparison({"iso3": "X", "elec_rural": 3.0}, A, sensitivity=0.25)["scenarios"]["status_quo_print"]
    assert up["co2e_t"] > base["co2e_t"]


def test_bad_inputs_raise():
    with pytest.raises(ValueError):
        scenario_lifecycle("hologram", 10, 1, A)
    with pytest.raises(ValueError):
        lifecycle_comparison({"elec_rural": 3}, A, rank_by="happiness")
