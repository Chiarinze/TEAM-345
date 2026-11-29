"""Income-adjusted peer scoring and Positive Deviant matching."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

SCORECARD_METRICS = [
    "ery", "cliff_f", "cliff_m", "gpi_sec", "ptr_primary",
    "edu_exp_pct_gdp", "oos_burden",
]
DISTANCE_FEATURES = ["log_gdp_pc", "youth_share", "rural_pop_pct"]


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def _baseline_index(frame: pd.DataFrame, use_spend: bool) -> pd.Series:
    """Build an index monotone in income and, optionally, per-student spend."""
    income = _numeric(frame["log_gdp_pc"])
    income_rank = income.rank(method="average", pct=True)
    if not use_spend:
        return income_rank
    spend = _numeric(frame["spend_pc_prim_pct_gdp_pc"])
    spend_rank = spend.rank(method="average", pct=True)
    return (income_rank + spend_rank) / 2


def _fit_predict(train_x: np.ndarray, train_y: np.ndarray,
                 predict_x: np.ndarray) -> np.ndarray:
    valid = np.isfinite(train_x) & np.isfinite(train_y)
    train_x, train_y = train_x[valid], train_y[valid]
    if len(train_y) == 0:
        return np.full(len(predict_x), np.nan)
    if len(train_y) < 3 or np.unique(train_x).size < 2:
        return np.full(len(predict_x), float(np.nanmedian(train_y)))
    model = IsotonicRegression(increasing=True, out_of_bounds="clip")
    model.fit(train_x, train_y)
    return model.predict(predict_x)


def _distance(target: pd.Series, candidates: pd.DataFrame,
              scored: pd.DataFrame) -> pd.Series:
    dimensions = [c for c in DISTANCE_FEATURES if c in scored.columns]
    squared = pd.Series(0.0, index=candidates.index)
    used = pd.Series(0, index=candidates.index, dtype=int)
    for col in dimensions:
        values = _numeric(scored[col])
        scale = float(values.std(ddof=0))
        if not np.isfinite(scale) or scale <= 0:
            scale = 1.0
        target_value = pd.to_numeric(pd.Series([target.get(col)]), errors="coerce").iloc[0]
        candidate_values = _numeric(candidates[col])
        valid = candidate_values.notna() & pd.notna(target_value)
        if not valid.any():
            continue
        delta = (candidate_values[valid] - target_value) / scale
        squared.loc[valid] += delta.pow(2)
        used.loc[valid] += 1
    result = np.sqrt(squared / used.replace(0, np.nan))
    return result


def match_peers(scored: pd.DataFrame, iso3: str, k: int = 3,
                min_population: float | None = None) -> dict:
    """Return up to k nearest same-income Positive Deviants.

    Parameters
    ----------
    min_population : float or None
        When set, exclude peer candidates whose ``pop_total`` is below this
        threshold.  Useful for filtering out micro-states that are not
        meaningful comparators for large countries.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    if "iso3" not in scored or "deviant_status" not in scored:
        raise ValueError("scored must contain iso3 and deviant_status")
    matches = scored[scored["iso3"].astype(str).str.upper() == str(iso3).upper()]
    if matches.empty:
        raise KeyError(f"Country ISO-3 not found in scored data: {iso3}")
    target = matches.iloc[0]
    income_group = target.get("income_group")
    base = scored[
        scored["iso3"].ne(target["iso3"])
        & scored["deviant_status"].eq("positive")
        & scored["ery"].notna()
        & scored["log_gdp_pc"].notna()
    ].copy()
    if pd.notna(income_group):
        base = base[base["income_group"].eq(income_group)]
    else:
        base = base.iloc[0:0]
    if min_population is not None and "pop_total" in base.columns:
        base = base[base["pop_total"].fillna(0) >= min_population]

    peers = base.iloc[0:0].copy()
    selected_band = 0.5
    widened = False
    target_income = pd.to_numeric(pd.Series([target.get("log_gdp_pc")]), errors="coerce").iloc[0]
    if pd.notna(target_income):
        for band in (0.5, 0.75, 1.0):
            candidates = base[(base["log_gdp_pc"] - target_income).abs() <= band].copy()
            candidates["distance"] = _distance(target, candidates, scored)
            candidates = candidates.dropna(subset=["distance"]).sort_values(
                ["distance", "iso3"], kind="stable")
            peers = candidates
            selected_band = band
            if len(peers) >= k:
                break
        widened = selected_band > 0.5
    peer_records = []
    for _, peer in peers.head(k).iterrows():
        peer_records.append({
            "iso3": peer["iso3"], "country": peer.get("country", peer["iso3"]),
            "distance": float(peer["distance"]), "ery": float(peer["ery"]),
            "ery_resid": float(peer["ery_resid"]),
        })
    peer_ery = [p["ery"] for p in peer_records]
    return {
        "iso3": target["iso3"], "peers": peer_records,
        "ery_peer_median": float(np.median(peer_ery)) if peer_ery else None,
        "band_widened": widened, "band_used": selected_band,
    }


def score_countries(master: pd.DataFrame, use_spend: bool = False,
                    min_resid_sd: float = 0.5,
                    min_population: float | None = None) -> pd.DataFrame:
    """Fit a monotone wealth baseline with leave-one-out residuals and peers.

    Parameters
    ----------
    min_population : float or None
        Forwarded to ``match_peers``.  When set, peer candidates with
        ``pop_total`` below this value are excluded so micro-states do not
        appear as comparators for populous countries.
    """
    required = {"iso3", "ery", "income_group"}
    missing = required - set(master.columns)
    if missing:
        raise ValueError(f"master is missing required columns: {sorted(missing)}")
    if min_resid_sd < 0:
        raise ValueError("min_resid_sd must be non-negative")
    scored = master.copy().reset_index(drop=True)
    if "log_gdp_pc" not in scored:
        gdp = _numeric(scored.get("gdp_pc_usd", pd.Series(np.nan, index=scored.index)))
        scored["log_gdp_pc"] = np.log(gdp.where(gdp > 0))
    scored["ery"] = _numeric(scored["ery"])
    # Enforce contract invariant: 0 < ery <= 1
    invalid_ery = scored["ery"].notna() & ~scored["ery"].between(0, 1, inclusive="right")
    if invalid_ery.any():
        raise ValueError("All non-null ERY values must satisfy 0 < ery <= 1")
    scored["log_gdp_pc"] = _numeric(scored["log_gdp_pc"])

    spend_col = "spend_pc_prim_pct_gdp_pc"
    training_rows = scored["ery"].notna() & scored["log_gdp_pc"].notna()
    if use_spend:
        if spend_col not in scored:
            raise ValueError(f"use_spend=True requires {spend_col}")
        coverage = _numeric(scored.loc[training_rows, spend_col]).notna().mean()
        if coverage < 0.80:
            raise ValueError(
                f"Per-student spend coverage is {coverage:.1%} of eligible training rows; at least 80% is required")
    valid = training_rows
    if use_spend:
        valid &= _numeric(scored[spend_col]).notna()
    if valid.sum() < 3:
        raise ValueError("At least three countries need ERY and baseline features")

    scored["ery_expected"] = np.nan
    scored["ery_resid"] = np.nan
    scored["deviant_status"] = "insufficient_data"
    scored["baseline_uses_spend"] = bool(use_spend)
    eligible = scored.loc[valid].copy()
    outcome = eligible["ery"].to_numpy(dtype=float)
    positions = eligible.index.to_numpy()
    expected = np.full(len(eligible), np.nan)

    # True Leave-One-Out: recompute training baseline on each fold without target rank leakage
    for i in range(len(eligible)):
        train_mask = np.ones(len(eligible), dtype=bool)
        train_mask[i] = False
        train_slice = eligible.iloc[train_mask]
        test_slice = eligible.iloc[[i]]

        # Compute index for training slice
        train_idx = _baseline_index(train_slice, use_spend).to_numpy(dtype=float)
        # For test point, compute its position relative to training slice without setting baseline
        if not use_spend:
            test_val = float(test_slice["log_gdp_pc"].iloc[0])
            train_vals = train_slice["log_gdp_pc"].to_numpy(dtype=float)
            test_idx = np.asarray([(train_vals <= test_val).mean()], dtype=float)
        else:
            inc_val = float(test_slice["log_gdp_pc"].iloc[0])
            inc_train = train_slice["log_gdp_pc"].to_numpy(dtype=float)
            inc_rank = (inc_train <= inc_val).mean()
            sp_val = float(test_slice[spend_col].iloc[0])
            sp_train = train_slice[spend_col].to_numpy(dtype=float)
            sp_rank = (sp_train <= sp_val).mean()
            test_idx = np.asarray([(inc_rank + sp_rank) / 2], dtype=float)

        expected[i] = _fit_predict(train_idx, outcome[train_mask], test_idx)[0]

    scored.loc[positions, "ery_expected"] = expected
    residuals = outcome - expected
    scored.loc[positions, "ery_resid"] = residuals
    sd = float(np.nanstd(residuals, ddof=0))
    threshold = min_resid_sd * sd
    if not np.isfinite(sd) or sd == 0:
        scored.loc[positions, "deviant_status"] = "within_noise"
    else:
        scored.loc[positions, "deviant_status"] = np.select(
            [residuals >= threshold, residuals <= -threshold],
            ["positive", "under_yielding"], default="within_noise")

    # Collect peer results without mutating dataframe during iteration
    peer_medians = {}
    band_widened_map = {}
    peers_map = {}
    avoidable_spend_map = {}

    spend = _numeric(scored.get("edu_spend_prim_sec_nominal_usd",
                                pd.Series(np.nan, index=scored.index)))

    for idx, row in scored.iterrows():
        if pd.isna(row["ery"]):
            continue
        iso3 = row["iso3"]
        match = match_peers(scored, iso3, k=3, min_population=min_population)
        peers = match["peers"]
        peer_medians[idx] = match["ery_peer_median"]
        band_widened_map[idx] = match["band_widened"]
        peers_map[idx] = [p["iso3"] for p in peers[:3]]

        cur_spend = spend.loc[idx]
        if match["ery_peer_median"] is not None and pd.notna(cur_spend):
            avoidable_spend_map[idx] = cur_spend * max(0.0, match["ery_peer_median"] - row["ery"])

    for col in ("peer1_iso3", "peer2_iso3", "peer3_iso3"):
        scored[col] = pd.NA
    scored["ery_peer_median"] = np.nan
    scored["band_widened"] = False
    scored["ghost_spend_avoidable_nominal_usd"] = np.nan

    for idx in peer_medians:
        scored.at[idx, "ery_peer_median"] = peer_medians[idx]
        scored.at[idx, "band_widened"] = band_widened_map[idx]
        for p_i, p_iso in enumerate(peers_map.get(idx, []), start=1):
            scored.at[idx, f"peer{p_i}_iso3"] = p_iso
        if idx in avoidable_spend_map:
            scored.at[idx, "ghost_spend_avoidable_nominal_usd"] = avoidable_spend_map[idx]

    return scored


def peer_scorecard(scored: pd.DataFrame, iso3: str,
                   peers: list[str]) -> pd.DataFrame:
    """Compare target and peer values on the documented descriptive scorecard."""
    ids = [str(iso3).upper(), *[str(peer).upper() for peer in peers]]
    available = scored.set_index(scored["iso3"].astype(str).str.upper(), drop=False)
    missing = [country for country in ids if country not in available.index]
    if missing:
        raise KeyError(f"Countries missing from scored data: {missing}")
    metrics = [metric for metric in SCORECARD_METRICS if metric in scored.columns]
    result = available.loc[ids, metrics].T
    result.columns = ids
    result.index.name = "metric"
    return result

