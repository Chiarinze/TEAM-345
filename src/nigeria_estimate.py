"""Nigeria estimate from national sources.

World Bank data has Nigeria's learning yield (HCI 2020) but no primary/secondary spending split
and no secondary enrolment by gender, so the standard Ghost Spend receipt cannot be priced.
This module fills exactly those inputs from sourced national figures in
config/nigeria_national.csv, then the app runs the *same* ghost_spend_receipt() as every other
country. Nothing else in the panel row is changed.

Spending is given as a range because the national sources leave two choices open:

lower bound  = state actual education spending (2022) x share of state budgets tagged to
               primary + secondary (COFOG 7091 + 7092, 2022 budgets)
upper bound  = state actual spending x primary + secondary share of level-identifiable spending
               (spreads unallocated ministry overhead pro rata) + federal UBEC transfers (2022)

Both bounds still leave out Local Government primary teacher pay, federal unity colleges and the
FCT, so true public primary + secondary spending is higher than either. The estimate is a floor.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "nigeria_national.csv"
BOUNDS = ("low", "high")


def load_national(path: Path = CONFIG) -> dict[str, dict]:
    """Return {key: {value, unit, year, source_name, page, url, ...}} from the sourced CSV."""
    df = pd.read_csv(path)
    required = {"key", "value", "unit", "year", "source_name", "page", "url"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"nigeria_national.csv is missing columns: {sorted(missing)}")
    if df["value"].isna().any() or df["url"].isna().any():
        raise ValueError("Every Nigeria national figure needs a value and a source link.")
    return {r["key"]: r.to_dict() for _, r in df.iterrows()}


def _v(facts: dict, key: str) -> float:
    return float(facts[key]["value"])


def spending_estimate(facts: dict | None = None) -> dict:
    """Primary + secondary public spending estimate for Nigeria, in NGN and nominal USD."""
    f = facts or load_national()
    state_actual = _v(f, "state_edu_actual_ngn") * 1e9
    prim, sec = _v(f, "state_budget_primary_ngn"), _v(f, "state_budget_secondary_ngn")
    total_709 = _v(f, "state_budget_709_ngn")
    level_identifiable = prim + sec + _v(f, "state_budget_postsec_ngn") + _v(f, "state_budget_tertiary_ngn")
    share_direct = (prim + sec) / total_709
    share_prorata = (prim + sec) / level_identifiable
    secondary_part = sec / (prim + sec)
    ubec = _v(f, "ubec_federal_ngn") * 1e9
    fx = _v(f, "fx_ngn_per_usd")

    low_ngn = state_actual * share_direct
    high_state_ngn = state_actual * share_prorata
    high_ngn = high_state_ngn + ubec
    out = {
        "year": int(f["state_edu_actual_ngn"]["year"]),
        "fx_ngn_per_usd": fx,
        "share_direct": share_direct,
        "share_prorata": share_prorata,
        "secondary_part": secondary_part,
        "state_actual_ngn": state_actual,
        "ubec_ngn": ubec,
        "low": {"ngn": low_ngn, "usd": low_ngn / fx,
                "secondary_usd": low_ngn * secondary_part / fx},
        "high": {"ngn": high_ngn, "usd": high_ngn / fx,
                 # UBEC is basic education (primary + junior secondary); only the state part is
                 # split by level, so secondary spend uses the state part.
                 "secondary_usd": high_state_ngn * secondary_part / fx},
    }
    return out


def attendance(facts: dict | None = None) -> dict:
    """MICS 2021 attendance: primary and secondary (mean of JSS and SSS) by sex, plus derived cliff/GPI."""
    f = facts or load_national()
    prim = {"f": _v(f, "att_primary_f"), "m": _v(f, "att_primary_m")}
    sec = {g: (_v(f, f"att_jss_{g}") + _v(f, f"att_sss_{g}")) / 2 for g in ("f", "m")}
    gpi = sec["f"] / sec["m"]
    flag = "female_disadvantaged" if gpi < 0.95 else ("male_disadvantaged" if gpi > 1.05 else "balanced")
    return {"year": int(f["att_primary_f"]["year"]), "prim": prim, "sec": sec,
            "cliff": {g: prim[g] - sec[g] for g in ("f", "m")}, "gpi_sec": gpi, "parity_flag": flag}


def nigeria_row(row: pd.Series, bound: str = "low", facts: dict | None = None) -> pd.Series:
    """Return a copy of Nigeria's panel row with the missing inputs filled from national sources."""
    if bound not in BOUNDS:
        raise ValueError(f"bound must be one of {BOUNDS}")
    if row.get("iso3") != "NGA":
        raise ValueError("nigeria_row() only applies to Nigeria (iso3 NGA).")
    f = facts or load_national()
    est, att = spending_estimate(f), attendance(f)
    b = est[bound]
    out = row.copy()
    label = ("national-source estimate, lower bound (NGF 2024 state actuals x COFOG primary + "
             "secondary share)" if bound == "low" else
             "national-source estimate, upper bound (NGF 2024 state actuals x pro-rata share + UBEC)")
    out["edu_spend_prim_sec_nominal_usd"] = b["usd"]
    out["edu_spend_secondary_nominal_usd"] = b["secondary_usd"]
    out["edu_spend_primary_nominal_usd"] = b["usd"] - b["secondary_usd"]
    out["edu_spend_prim_sec_year"] = est["year"]
    out["edu_spend_year"] = est["year"]
    # 2022 sits outside the "Observed" window (2018-2021) and level shares are budgets applied to
    # actuals, so the receipt shows Medium confidence for spending.
    out["edu_spend_tier"] = "Recent"
    out["edu_spend_prim_sec_tier"] = "Recent"
    out["edu_spend_prim_sec_method"] = label
    out["spend_basis"] = label
    for g in ("f", "m"):
        out[f"prim_ner_{g}"] = att["prim"][g]
        out[f"sec_ner_{g}"] = att["sec"][g]
        out[f"cliff_{g}"] = att["cliff"][g]
    out["gpi_sec"] = att["gpi_sec"]
    out["parity_flag"] = att["parity_flag"]
    out["gender_year"] = att["year"]
    out["gender_tier"] = "Observed"
    out["nigeria_estimate_bound"] = bound
    return out
