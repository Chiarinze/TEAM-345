"""Ghost Spend receipt calculations (nominal USD, primary + secondary)."""
from __future__ import annotations

from collections.abc import Mapping
import math

import pandas as pd


def _number(row: Mapping, key: str) -> float | None:
    value = row.get(key)
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _rounded(value: float | None, digits: int = 2) -> float | None:
    return round(value, digits) if value is not None and math.isfinite(value) else None


def ghost_spend_receipt(row: pd.Series, assumptions: dict) -> dict:
    """Return the receipt payload; missing spending inputs remain unavailable.

    Dropout spend is an estimate of secondary-budget exposure to the observed
    NER transition gap, not observed expenditure lost or a causal quantity.
    """
    ery = _number(row, "ery")
    leakage = _number(row, "leakage")
    if leakage is None and ery is not None:
        leakage = 1 - ery
    eligible_spend = _number(row, "edu_spend_prim_sec_nominal_usd")
    if eligible_spend is None:
        total_ghost = None
    elif leakage is None:
        total_ghost = None
    else:
        total_ghost = eligible_spend * leakage

    peer_ery = _number(row, "ery_peer_median")
    avoidable = None
    if eligible_spend is not None and ery is not None and peer_ery is not None:
        avoidable = eligible_spend * max(0.0, peer_ery - ery)

    gaps = []
    for gender in ("f", "m"):
        primary = _number(row, f"prim_ner_{gender}")
        cliff = _number(row, f"cliff_{gender}")
        # Mean positive gender-specific gap: only consider genders where cliff > 0
        if primary is not None and primary > 0 and cliff is not None and cliff > 0:
            gaps.append(cliff / primary)
    secondary_spend = _number(row, "edu_spend_secondary_nominal_usd")
    gap_share = sum(gaps) / len(gaps) if gaps else None
    dropout_exposure = (secondary_spend * gap_share
                        if secondary_spend is not None and gap_share is not None else None)

    provenance = {}
    for metric in ("lays", "eys_hci", "ery", "gender", "oos_count", "gdp_usd",
                   "gdp_pc_usd", "edu_spend", "edu_spend_total", "edu_spend_prim_sec",
                   "elec_nat", "elec_rural", "ptr_primary"):
        year = row.get(f"{metric}_year")
        tier = row.get(f"{metric}_tier", "Missing")
        provenance[metric] = {
            "year": int(year) if pd.notna(year) else None,
            "tier": str(tier) if pd.notna(tier) else "Missing",
        }
    ery_tier = row.get("ery_tier", "Missing")
    spend_tier = row.get("edu_spend_tier", "Missing")
    ery_tier = "Missing" if pd.isna(ery_tier) else str(ery_tier)
    spend_tier = "Missing" if pd.isna(spend_tier) else str(spend_tier)
    confidence = {
        "ery": "High" if ery_tier == "Observed" else ("Medium" if ery_tier == "Recent" else ("Low" if ery_tier == "Historical" else "Missing")),
        "spending": "High" if spend_tier == "Observed" else ("Medium" if spend_tier == "Recent" else ("Low" if spend_tier == "Historical" else "Missing")),
        "peers": "Available" if peer_ery is not None else "Missing",
    }
    ery_year = row.get("ery_year")
    spend_year = row.get("edu_spend_prim_sec_year")
    year_gap = (abs(int(ery_year) - int(spend_year))
                if pd.notna(ery_year) and pd.notna(spend_year) else None)
    spend_method = row.get("edu_spend_prim_sec_method", "Missing")
    spend_method = "Missing" if pd.isna(spend_method) else str(spend_method)
    spend_basis = row.get("spend_basis", "primary + secondary source unavailable")
    spend_basis = ("primary + secondary source unavailable"
                   if pd.isna(spend_basis) else str(spend_basis))
    return {
        "iso3": row.get("iso3"),
        "country": row.get("country"),
        "region": row.get("region"),
        "income_group": row.get("income_group"),
        "lays": _rounded(_number(row, "lays"), 2),
        "eys_hci": _rounded(_number(row, "eys_hci"), 2),
        "ery": _rounded(ery, 4),
        "leakage": _rounded(leakage, 4),
        "spend_usd": _rounded(eligible_spend),
        "spend_currency": "nominal USD",
        "spend_scope": "primary + secondary",
        "spend_method": spend_method,
        "spend_basis": spend_basis,
        "spend_year": int(spend_year) if pd.notna(spend_year) else None,
        "ery_year": int(ery_year) if pd.notna(ery_year) else None,
        "spend_learning_year_gap": year_gap,
        "temporal_alignment_warning": (
            f"Spending year and ERY year differ by {year_gap} years; interpret the monetary result as historical/contextual."
            if year_gap is not None and year_gap > 1 else None
        ),
        "ghost_spend_total_usd": _rounded(total_ghost),
        "ghost_spend_avoidable_usd": _rounded(avoidable),
        "spend_lost_to_dropouts_est_usd": _rounded(dropout_exposure),
        "dropout_estimate_method": (
            "Secondary spend multiplied by mean positive gender-specific "
            "(primary NER - secondary NER) / primary NER for genders with positive cliff; "
            "transition-gap exposure estimate, not observed lost spend."
        ),
        "cliff": {
            "female": _rounded(_number(row, "cliff_f")),
            "male": _rounded(_number(row, "cliff_m")),
        },
        "gpi_sec": _rounded(_number(row, "gpi_sec"), 4),
        "parity_flag": row.get("parity_flag", "Missing"),
        "oos_count": _rounded(_number(row, "oos_count"), 0),
        "oos_burden": _rounded(_number(row, "oos_burden"), 4),
        "grid_tier": int(row["grid_tier"]) if pd.notna(row.get("grid_tier")) else None,
        "ptr_primary": _rounded(_number(row, "ptr_primary"), 1),
        "confidence": confidence,
        "provenance": provenance,
        "call_to_action": "Optimize this budget",
    }
