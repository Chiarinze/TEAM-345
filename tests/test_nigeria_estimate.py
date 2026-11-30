"""Nigeria estimate from national sources (config/nigeria_national.csv)."""
from pathlib import Path

import pandas as pd
import pytest

from src.circular_matrix import load_assumptions
from src.ghost_spend import ghost_spend_receipt
from src.nigeria_estimate import attendance, load_national, nigeria_row, spending_estimate

ROOT = Path(__file__).resolve().parents[1]
SCORED = pd.read_parquet(ROOT / "data" / "processed" / "eduyield_scored.parquet")
NGA = SCORED[SCORED.iso3 == "NGA"].iloc[0]


def test_every_input_has_value_year_and_link():
    facts = load_national()
    assert len(facts) >= 14
    for key, f in facts.items():
        assert pd.notna(f["value"]) and pd.notna(f["year"]), key
        assert str(f["url"]).startswith("http"), key


def test_spending_matches_hand_calculation():
    est = spending_estimate()
    # 1,009.99B x (209.32 + 282.49) / 1,525.47 = 325.6B naira
    assert est["low"]["ngn"] / 1e9 == pytest.approx(325.6, abs=0.5)
    # 1,009.99B x 491.80 / (491.80 + 13.48 + 517.97) + 89.13 = 574.6B naira
    assert est["high"]["ngn"] / 1e9 == pytest.approx(574.6, abs=0.5)
    assert est["low"]["usd"] == pytest.approx(est["low"]["ngn"] / 425.98)
    assert est["low"]["usd"] < est["high"]["usd"]


def test_attendance_cliff_and_parity():
    att = attendance()
    assert att["sec"]["f"] == pytest.approx(49.0)
    assert att["cliff"]["m"] == pytest.approx(68.7 - 45.4)
    assert att["parity_flag"] == "male_disadvantaged"


def test_receipt_is_priced_with_the_standard_formula():
    assumptions = load_assumptions()
    before = ghost_spend_receipt(NGA, assumptions)
    assert before["spend_usd"] is None
    low = ghost_spend_receipt(nigeria_row(NGA, "low"), assumptions)
    high = ghost_spend_receipt(nigeria_row(NGA, "high"), assumptions)
    assert low["ghost_spend_total_usd"] == pytest.approx(low["spend_usd"] * (1 - NGA["ery"]), rel=1e-6)
    assert 0 < low["ghost_spend_avoidable_usd"] < high["ghost_spend_avoidable_usd"]
    assert low["confidence"]["spending"] == "Medium"


def test_only_nigeria_and_valid_bounds():
    civ = SCORED[SCORED.iso3 == "CIV"].iloc[0]
    with pytest.raises(ValueError):
        nigeria_row(civ)
    with pytest.raises(ValueError):
        nigeria_row(NGA, "middle")
