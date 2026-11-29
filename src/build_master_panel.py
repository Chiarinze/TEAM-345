"""Build EduYield's country-level panel from normalized source CSV files.

Input file shapes and panel columns are frozen in CONTRACT.md. This module does
not fetch data or impute missing values; fetch_wb.py and source-data adapters own
those steps.
"""
from __future__ import annotations

from pathlib import Path
import re

import numpy as np
import pandas as pd

INDICATORS = {
    "eys_hci": "HD.HCI.EYRS",
    "gdp_usd": "NY.GDP.MKTP.CD",
    "gdp_pc_usd": "NY.GDP.PCAP.CD",
    "pop_total": "SP.POP.TOTL",
    "pop_0_14": "SP.POP.0014.TO",
    "rural_pop_pct": "SP.RUR.TOTL.ZS",
    "edu_exp_pct_gdp": "SE.XPD.TOTL.GD.ZS",
    "edu_exp_prim_share_pct_edu": "SE.XPD.PRIM.ZS",
    "edu_exp_sec_share_pct_edu": "SE.XPD.SECO.ZS",
    "elec_nat": "EG.ELC.ACCS.ZS",
    "elec_rural": "EG.ELC.ACCS.RU.ZS",
    "ptr_primary": "SE.PRM.ENRL.TC.ZS",
    "spend_pc_prim_pct_gdp_pc": "SE.XPD.PRIM.PC.ZS",
    "spend_pc_sec_pct_gdp_pc": "SE.XPD.SECO.PC.ZS",
    "enrol_prim_count": "SE.PRM.ENRL",
    "enrol_sec_count": "SE.SEC.ENRL",
}

ISO3_RE = re.compile(r"^[A-Z]{3}$")
SPECIAL_SOVEREIGN_CODES = {"OWID_KOS"}
NON_SOVEREIGN_CODES = {
    "AFE", "AFW", "ARB", "CEB", "CSS", "EAS", "EAP", "ECA", "EMU", "EUU",
    "FCS", "HIC", "HPC", "IBD", "IBT", "IDA", "IDB", "IDX", "LAC", "LCN",
    "LDC", "LIC", "LMC", "LMY", "MEA", "MIC", "MNA", "NAC", "OED", "OSS",
    "PRE", "PSS", "PST", "SAS", "SSA", "SSF", "SST", "TEA", "TEC", "TLA",
    "TMN", "TSA", "TSS", "UMC", "WLD"
}
TARGET_YEARS = (2015, 2021)
HISTORICAL_YEARS = (2010, 2014)

MASTER_PANEL_COLUMNS = [
    "iso3",
    "gdp_usd",
    "gdp_usd_year",
    "gdp_usd_tier",
    "gdp_pc_usd",
    "gdp_pc_usd_year",
    "gdp_pc_usd_tier",
    "pop_total",
    "pop_total_year",
    "pop_total_tier",
    "pop_0_14",
    "pop_0_14_year",
    "pop_0_14_tier",
    "rural_pop_pct",
    "rural_pop_pct_year",
    "rural_pop_pct_tier",
    "edu_exp_pct_gdp",
    "edu_exp_pct_gdp_year",
    "edu_exp_pct_gdp_tier",
    "edu_exp_prim_share_pct_edu",
    "edu_exp_prim_share_pct_edu_year",
    "edu_exp_prim_share_pct_edu_tier",
    "edu_exp_sec_share_pct_edu",
    "edu_exp_sec_share_pct_edu_year",
    "edu_exp_sec_share_pct_edu_tier",
    "elec_nat",
    "elec_nat_year",
    "elec_nat_tier",
    "elec_rural",
    "elec_rural_year",
    "elec_rural_tier",
    "ptr_primary",
    "ptr_primary_year",
    "ptr_primary_tier",
    "spend_pc_prim_pct_gdp_pc",
    "spend_pc_prim_pct_gdp_pc_year",
    "spend_pc_prim_pct_gdp_pc_tier",
    "spend_pc_sec_pct_gdp_pc",
    "spend_pc_sec_pct_gdp_pc_year",
    "spend_pc_sec_pct_gdp_pc_tier",
    "enrol_prim_count",
    "enrol_prim_count_year",
    "enrol_prim_count_tier",
    "enrol_sec_count",
    "enrol_sec_count_year",
    "enrol_sec_count_tier",
    "prim_ner_f",
    "prim_ner_m",
    "sec_ner_f",
    "sec_ner_m",
    "gender_year",
    "gender_tier",
    "oos_count",
    "oos_count_year",
    "oos_count_tier",
    "country",
    "region",
    "income_group",
    "eys_hci",
    "lays",
    "ery",
    "leakage",
    "cliff_f",
    "cliff_m",
    "gpi_sec",
    "parity_flag",
    "youth_share",
    "oos_burden",
    "log_gdp_pc",
    "grid_tier",
    "edu_spend_total_year",
    "edu_spend_total_tier",
    "edu_spend_total_nominal_usd",
    "edu_spend_prim_sec_year",
    "edu_spend_prim_sec_tier",
    "edu_spend_prim_sec_method",
    "edu_exp_prim_share_pct_edu_spend_year",
    "edu_exp_sec_share_pct_edu_spend_year",
    "edu_spend_primary_nominal_usd",
    "edu_spend_secondary_nominal_usd",
    "edu_spend_primary_method",
    "edu_spend_secondary_method",
    "edu_spend_prim_sec_nominal_usd",
    "edu_spend_year",
    "edu_spend_tier",
    "spend_currency",
    "spend_basis",
    "eys_hci_year",
    "eys_hci_tier",
    "lays_year",
    "lays_tier",
    "ery_year",
    "ery_tier",
]


def _read_csv(path: Path, required: bool = False) -> pd.DataFrame:
    if not path.exists():
        if required:
            raise FileNotFoundError(f"Required normalized input not found: {path}")
        return pd.DataFrame()
    return pd.read_csv(path)


def _normalize_keys(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty:
        return frame.copy()
    result = frame.copy()
    if "iso3" not in result.columns:
        raise ValueError("Normalized inputs must contain an 'iso3' column")
    result["iso3"] = result["iso3"].astype("string").str.strip().str.upper()
    valid = result["iso3"].str.fullmatch(ISO3_RE, na=False) | result["iso3"].isin(SPECIAL_SOVEREIGN_CODES)
    result = result[valid & ~result["iso3"].isin(NON_SOVEREIGN_CODES)].copy()
    if "year" in result:
        result["year"] = pd.to_numeric(result["year"], errors="coerce").astype("Int64")
    return result


def _tier(year: float | int | None) -> str:
    if pd.isna(year):
        return "Missing"
    year = int(year)
    if 2018 <= year <= 2021:
        return "Observed"
    if 2015 <= year <= 2017:
        return "Recent"
    if 2010 <= year <= 2014:
        return "Historical"
    return "Missing"


def _select_latest(frame: pd.DataFrame, value_col: str, metric: str,
                   target: tuple[int, int] = TARGET_YEARS,
                   historical: tuple[int, int] = HISTORICAL_YEARS) -> pd.DataFrame:
    """Select the latest valid target-window value, falling back to 2010-14."""
    if frame.empty or value_col not in frame:
        return pd.DataFrame(columns=["iso3", metric, f"{metric}_year", f"{metric}_tier"])
    data = frame[["iso3", "year", value_col]].copy()
    data[value_col] = pd.to_numeric(data[value_col], errors="coerce")
    data = data.dropna(subset=["year", value_col])
    data = data[data[value_col].map(np.isfinite)]
    target_rows = data[data["year"].between(*target)]
    fallback_rows = data[data["year"].between(*historical)]
    chosen = pd.concat([
        target_rows.assign(_window=0),
        fallback_rows.assign(_window=1),
    ]).sort_values(["iso3", "_window", "year"], ascending=[True, True, False])
    chosen = chosen.drop_duplicates("iso3", keep="first")
    chosen = chosen.rename(columns={value_col: metric, "year": f"{metric}_year"})
    chosen[f"{metric}_tier"] = chosen[f"{metric}_year"].map(_tier)
    return chosen[["iso3", metric, f"{metric}_year", f"{metric}_tier"]]


def _latest_wb_values(wb: pd.DataFrame) -> pd.DataFrame:
    if wb.empty:
        return pd.DataFrame(columns=["iso3"])
    required = {"iso3", "indicator_code", "year", "value"}
    missing = required - set(wb.columns)
    if missing:
        raise ValueError(f"wb_indicators.csv is missing columns: {sorted(missing)}")
    wb = _normalize_keys(wb)
    wb["indicator_code"] = wb["indicator_code"].astype("string").str.strip()
    wb["value"] = pd.to_numeric(wb["value"], errors="coerce")
    wb = wb[wb["indicator_code"].isin(INDICATORS.values())]
    if wb.empty:
        return pd.DataFrame(columns=["iso3"])
    long = wb.pivot_table(index=["iso3", "year"], columns="indicator_code",
                          values="value", aggfunc="last").reset_index()
    long.columns.name = None
    result = long[["iso3"]].drop_duplicates().reset_index(drop=True)
    for metric, code in INDICATORS.items():
        if code not in long:
            continue
        selected = _select_latest(long[["iso3", "year", code]], code, metric)
        result = result.merge(selected, on="iso3", how="outer")
    return result


def _same_year_learning(lays: pd.DataFrame, wb: pd.DataFrame) -> pd.DataFrame:
    """Join LAYS to HCI expected years at the same country and year."""
    cols = ["iso3", "year", "lays"]
    if lays.empty or "lays" not in lays:
        return pd.DataFrame(columns=["iso3", "lays", "lays_year", "lays_tier",
                                     "eys_hci", "eys_hci_year", "eys_hci_tier"])
    data = _normalize_keys(lays)
    data["lays"] = pd.to_numeric(data["lays"], errors="coerce")
    if "country" not in data:
        data["country"] = pd.NA
    if wb.empty or not wb["indicator_code"].eq("HD.HCI.EYRS").any():
        paired = pd.DataFrame(columns=["iso3", "year", "lays", "HD.HCI.EYRS"])
    else:
        hci = wb.loc[wb["indicator_code"].eq("HD.HCI.EYRS"),
                     ["iso3", "year", "value"]].copy()
        hci["value"] = pd.to_numeric(hci["value"], errors="coerce")
        hci = hci.rename(columns={"value": "HD.HCI.EYRS"})
        paired = data[cols].merge(hci, on=["iso3", "year"], how="inner")
    paired = paired.dropna(subset=["lays", "HD.HCI.EYRS"])
    selected = _select_latest(paired, "lays", "lays")
    if selected.empty:
        return pd.DataFrame(columns=["iso3", "lays", "lays_year", "lays_tier",
                                     "eys_hci", "eys_hci_year", "eys_hci_tier"])
    selected = selected.merge(paired[["iso3", "year", "HD.HCI.EYRS"]],
                              left_on=["iso3", "lays_year"],
                              right_on=["iso3", "year"], how="left")
    selected = selected.rename(columns={"HD.HCI.EYRS": "eys_hci"})
    selected["eys_hci_year"] = selected["lays_year"]
    selected["eys_hci_tier"] = selected["eys_hci_year"].map(_tier)
    return selected[["iso3", "lays", "lays_year", "lays_tier", "eys_hci",
                     "eys_hci_year", "eys_hci_tier"]]


def _select_single_year(frame: pd.DataFrame, values: list[str], metric: str,
                        target=(2015, 2021), historical=(2010, 2014)) -> pd.DataFrame:
    """Keep a country's latest source row in the target window, then fallback."""
    if frame.empty:
        return pd.DataFrame(columns=["iso3", *values, f"{metric}_year", f"{metric}_tier"])
    data = _normalize_keys(frame)
    for col in values:
        if col not in data:
            data[col] = np.nan
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=["year"])
    valid = data[values].notna().any(axis=1)
    data = data[valid]
    chosen = pd.concat([
        data[data["year"].between(*target)].assign(_window=0),
        data[data["year"].between(*historical)].assign(_window=1),
    ]).sort_values(["iso3", "_window", "year"], ascending=[True, True, False])
    chosen = chosen.drop_duplicates("iso3", keep="first")
    chosen = chosen.rename(columns={"year": f"{metric}_year"})
    chosen[f"{metric}_tier"] = chosen[f"{metric}_year"].map(_tier)
    return chosen[["iso3", *values, f"{metric}_year", f"{metric}_tier"]]


def _merge_metric(base: pd.DataFrame, metric_frame: pd.DataFrame) -> pd.DataFrame:
    if metric_frame.empty:
        return base
    return base.merge(metric_frame, on="iso3", how="left")


def build_master_panel(raw_dir: str, cache_dir: str) -> pd.DataFrame:
    """Build and persist `eduyield_master.parquet` from normalized raw CSVs."""
    raw_path = Path(raw_dir)
    cache_path = Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)

    lays = _read_csv(raw_path / "lays.csv", required=True)
    wb = _read_csv(raw_path / "wb_indicators.csv", required=True)
    wb = _normalize_keys(wb)
    wb["year"] = pd.to_numeric(wb["year"], errors="coerce").astype("Int64")
    wb["value"] = pd.to_numeric(wb["value"], errors="coerce")
    wb_latest = _latest_wb_values(wb)
    learning = _same_year_learning(lays, wb)
    # The learning pair owns HCI fields so expected years cannot drift away from LAYS.
    wb_latest = wb_latest.drop(columns=["eys_hci", "eys_hci_year", "eys_hci_tier"], errors="ignore")

    gender = _read_csv(raw_path / "gender_enrollment.csv")
    gender_frame = _select_single_year(
        gender, ["prim_ner_f", "prim_ner_m", "sec_ner_f", "sec_ner_m"], "gender")
    oos = _read_csv(raw_path / "out_of_school.csv")
    if not oos.empty:
        oos = _normalize_keys(oos)
        oos["year"] = pd.to_numeric(oos["year"], errors="coerce").astype("Int64")
        oos_frame = _select_latest(oos, "oos_count", "oos_count",
                                   target=(2015, 2019), historical=(2010, 2014))
    else:
        oos_frame = pd.DataFrame()
    metadata = _read_csv(raw_path / "wb_country_metadata.csv")
    metadata = _normalize_keys(metadata)

    iso_sets = [set(frame["iso3"].dropna()) for frame in
                (learning, wb_latest, gender_frame, oos_frame, metadata) if not frame.empty]
    if not iso_sets:
        raise ValueError("No sovereign ISO-3 records were found in the normalized inputs")
    observed_iso3s = set.union(*iso_sets)
    # The official World Bank country file is the authoritative country whitelist;
    # this prevents valid-looking 3-letter aggregates (for example ECS and LTE)
    # from entering country-level counts and peer models.
    sovereign_iso3s = set(metadata["iso3"].dropna()) if not metadata.empty else set()
    preserved_special = observed_iso3s & SPECIAL_SOVEREIGN_CODES
    iso3s = sorted((observed_iso3s & sovereign_iso3s) | preserved_special)
    if not iso3s:
        raise ValueError("No sovereign ISO-3 records remain after applying country metadata")
    panel = pd.DataFrame({"iso3": iso3s})
    panel = _merge_metric(panel, learning)
    panel = _merge_metric(panel, wb_latest)
    panel = _merge_metric(panel, gender_frame)
    panel = _merge_metric(panel, oos_frame)

    if not metadata.empty:
        meta_cols = [c for c in ("iso3", "country", "region", "income_group") if c in metadata]
        metadata = metadata[meta_cols].drop_duplicates("iso3", keep="last")
        panel = panel.merge(metadata, on="iso3", how="left", suffixes=("", "_meta"))
    else:
        panel["country"] = pd.NA
        panel["region"] = pd.NA
        panel["income_group"] = pd.NA
    if "country" not in panel:
        panel["country"] = pd.NA
    if "country_meta" in panel:
        panel["country"] = panel["country"].fillna(panel["country_meta"])
        panel = panel.drop(columns=["country_meta"])
    lays_names = _normalize_keys(lays)
    if "country" in lays_names:
        names = lays_names.dropna(subset=["country"]).drop_duplicates("iso3", keep="last")[["iso3", "country"]]
        panel = panel.merge(names, on="iso3", how="left", suffixes=("", "_lays"))
        panel["country"] = panel["country"].fillna(panel.get("country_lays"))
        if "country_lays" in panel:
            panel = panel.drop(columns=["country_lays"])
    panel["country"] = panel["country"].fillna(panel["iso3"])
    for col in ("region", "income_group"):
        if col not in panel:
            panel[col] = pd.NA

    numeric_inputs = [
        "lays", "eys_hci", "prim_ner_f", "prim_ner_m", "sec_ner_f", "sec_ner_m",
        "oos_count", "gdp_usd", "gdp_pc_usd", "pop_total", "pop_0_14",
        "rural_pop_pct", "edu_exp_pct_gdp", "edu_exp_prim_share_pct_edu",
        "edu_exp_sec_share_pct_edu", "elec_nat", "elec_rural", "ptr_primary",
        "spend_pc_prim_pct_gdp_pc", "spend_pc_sec_pct_gdp_pc",
        "enrol_prim_count", "enrol_sec_count",
    ]
    for col in numeric_inputs:
        if col not in panel:
            panel[col] = np.nan
        panel[col] = pd.to_numeric(panel[col], errors="coerce")
    panel["ery"] = panel["lays"] / panel["eys_hci"]
    panel.loc[~panel["ery"].between(0, 1, inclusive="right"), "ery"] = np.nan
    panel["leakage"] = 1 - panel["ery"]

    for gender in ("f", "m"):
        panel[f"cliff_{gender}"] = panel[f"prim_ner_{gender}"] - panel[f"sec_ner_{gender}"]
    panel["gpi_sec"] = panel["sec_ner_f"] / panel["sec_ner_m"].where(panel["sec_ner_m"] > 0)
    panel["parity_flag"] = np.select(
        [panel["gpi_sec"] < 0.95, panel["gpi_sec"] > 1.05],
        ["female_disadvantaged", "male_disadvantaged"], default="balanced")
    panel.loc[panel["gpi_sec"].isna(), "parity_flag"] = "Missing"

    panel["youth_share"] = panel["pop_0_14"] / panel["pop_total"].where(panel["pop_total"] > 0)
    panel["oos_burden"] = panel["oos_count"] / panel["pop_0_14"].where(panel["pop_0_14"] > 0)
    derive_pc = panel["gdp_pc_usd"].isna() & panel["gdp_usd_year"].eq(panel["pop_total_year"]).fillna(False)
    panel.loc[derive_pc, "gdp_pc_usd"] = panel.loc[derive_pc, "gdp_usd"] / panel.loc[derive_pc, "pop_total"]
    panel.loc[derive_pc, "gdp_pc_usd_year"] = panel.loc[derive_pc, "gdp_usd_year"]
    panel.loc[derive_pc, "gdp_pc_usd_tier"] = panel.loc[derive_pc, "gdp_usd_year"].map(_tier)
    panel["log_gdp_pc"] = np.log(panel["gdp_pc_usd"].where(panel["gdp_pc_usd"] > 0))
    panel["grid_tier"] = np.select(
        [panel["elec_rural"] < 40, panel["elec_rural"].between(40, 75, inclusive="left"),
         panel["elec_rural"] >= 75], [1, 2, 3], default=np.nan)
    panel["grid_tier"] = pd.to_numeric(panel["grid_tier"], errors="coerce").astype("Int64")

    # Keep all-level context separate from the primary-secondary receipt amount.
    def latest_bundle(codes: list[str]) -> pd.DataFrame:
        columns = ["iso3", "year", *codes]
        if not all(code in wb["indicator_code"].unique() for code in codes):
            return pd.DataFrame(columns=columns)
        values = wb[wb["indicator_code"].isin(codes)].pivot_table(
            index=["iso3", "year"], columns="indicator_code", values="value",
            aggfunc="last").reset_index()
        values.columns.name = None
        if not all(code in values for code in codes):
            return pd.DataFrame(columns=columns)
        values = values.dropna(subset=codes)
        values = values[(values["year"].between(*TARGET_YEARS)) |
                        (values["year"].between(*HISTORICAL_YEARS))].copy()
        values["_window"] = np.where(values["year"].between(*TARGET_YEARS), 0, 1)
        values = values.sort_values(["iso3", "_window", "year"],
                                    ascending=[True, True, False])
        return values.drop_duplicates("iso3", keep="first")[columns]

    total_codes = [INDICATORS["gdp_usd"], INDICATORS["edu_exp_pct_gdp"]]
    total_bundle = latest_bundle(total_codes)
    if not total_bundle.empty:
        total_bundle = total_bundle.rename(columns={
            "year": "edu_spend_total_year",
            INDICATORS["gdp_usd"]: "_total_gdp_usd",
            INDICATORS["edu_exp_pct_gdp"]: "_total_edu_pct_gdp",
        })
        total_bundle["edu_spend_total_tier"] = total_bundle["edu_spend_total_year"].map(_tier)
        total_bundle["edu_spend_total_nominal_usd"] = (
            total_bundle["_total_gdp_usd"] * total_bundle["_total_edu_pct_gdp"] / 100)
        panel = panel.merge(total_bundle[["iso3", "edu_spend_total_year",
                                         "edu_spend_total_tier",
                                         "edu_spend_total_nominal_usd"]],
                            on="iso3", how="left")

    level_codes = [*total_codes, INDICATORS["edu_exp_prim_share_pct_edu"],
                   INDICATORS["edu_exp_sec_share_pct_edu"]]
    level_bundle = latest_bundle(level_codes)
    if not level_bundle.empty:
        level_bundle = level_bundle.rename(columns={
            "year": "edu_spend_prim_sec_year",
            INDICATORS["gdp_usd"]: "_level_gdp_usd",
            INDICATORS["edu_exp_pct_gdp"]: "_level_edu_pct_gdp",
            INDICATORS["edu_exp_prim_share_pct_edu"]: "edu_exp_prim_share_pct_edu_spend_year",
            INDICATORS["edu_exp_sec_share_pct_edu"]: "edu_exp_sec_share_pct_edu_spend_year",
        })
        level_bundle["edu_spend_prim_sec_tier"] = level_bundle["edu_spend_prim_sec_year"].map(_tier)
        _level_total = level_bundle["_level_gdp_usd"] * level_bundle["_level_edu_pct_gdp"] / 100
        level_bundle["edu_spend_primary_nominal_usd"] = (
            _level_total * level_bundle["edu_exp_prim_share_pct_edu_spend_year"] / 100)
        level_bundle["edu_spend_secondary_nominal_usd"] = (
            _level_total * level_bundle["edu_exp_sec_share_pct_edu_spend_year"] / 100)
        level_bundle["edu_spend_prim_sec_nominal_usd"] = (
            level_bundle["edu_spend_primary_nominal_usd"] +
            level_bundle["edu_spend_secondary_nominal_usd"])
        panel = panel.merge(level_bundle[[
            "iso3", "edu_spend_prim_sec_year", "edu_spend_prim_sec_tier",
            "edu_exp_prim_share_pct_edu_spend_year",
            "edu_exp_sec_share_pct_edu_spend_year",
            "edu_spend_primary_nominal_usd", "edu_spend_secondary_nominal_usd",
            "edu_spend_prim_sec_nominal_usd",
        ]], on="iso3", how="left")
        has_direct = panel["edu_spend_prim_sec_nominal_usd"].notna()
        panel.loc[has_direct, "edu_spend_primary_method"] = "level_share"
        panel.loc[has_direct, "edu_spend_secondary_method"] = "level_share"
        panel.loc[has_direct, "edu_spend_prim_sec_method"] = "level_share"

    # Fallback: invert the World Bank per-student expenditure ratio using the
    # same-year pupil count. The metadata defines per-student expenditure as
    # government spending divided by pupils at that level; this stays nominal
    # because GDP per capita is current USD. Use only where direct level shares
    # did not produce an estimate.
    for col in ("edu_spend_primary_nominal_usd", "edu_spend_secondary_nominal_usd",
                "edu_spend_prim_sec_nominal_usd"):
        if col not in panel:
            panel[col] = np.nan
    for col in ("edu_spend_primary_method", "edu_spend_secondary_method",
                "edu_spend_prim_sec_method"):
        if col not in panel:
            panel[col] = "Missing"

    fallback_codes = [
        INDICATORS["gdp_pc_usd"], INDICATORS["spend_pc_prim_pct_gdp_pc"],
        INDICATORS["spend_pc_sec_pct_gdp_pc"], INDICATORS["enrol_prim_count"],
        INDICATORS["enrol_sec_count"],
    ]
    fallback = latest_bundle(fallback_codes)
    if not fallback.empty:
        fallback = fallback.rename(columns={
            "year": "_fallback_year",
            INDICATORS["gdp_pc_usd"]: "_fallback_gdp_pc_usd",
            INDICATORS["spend_pc_prim_pct_gdp_pc"]: "_fallback_prim_pct_gdp_pc",
            INDICATORS["spend_pc_sec_pct_gdp_pc"]: "_fallback_sec_pct_gdp_pc",
            INDICATORS["enrol_prim_count"]: "_fallback_prim_enrol",
            INDICATORS["enrol_sec_count"]: "_fallback_sec_enrol",
        })
        fallback["_fallback_primary_usd"] = (
            fallback["_fallback_gdp_pc_usd"] * fallback["_fallback_prim_pct_gdp_pc"]
            / 100 * fallback["_fallback_prim_enrol"])
        fallback["_fallback_secondary_usd"] = (
            fallback["_fallback_gdp_pc_usd"] * fallback["_fallback_sec_pct_gdp_pc"]
            / 100 * fallback["_fallback_sec_enrol"])
        fallback["_fallback_tier"] = fallback["_fallback_year"].map(_tier)
        panel = panel.merge(fallback[["iso3", "_fallback_year", "_fallback_tier",
                                      "_fallback_primary_usd", "_fallback_secondary_usd"]],
                            on="iso3", how="left")
        has_direct = panel["edu_spend_prim_sec_nominal_usd"].notna()
        use_fallback = (~has_direct & panel["_fallback_primary_usd"].notna()
                        & panel["_fallback_secondary_usd"].notna())
        panel.loc[use_fallback, "edu_spend_primary_nominal_usd"] = panel.loc[use_fallback, "_fallback_primary_usd"]
        panel.loc[use_fallback, "edu_spend_secondary_nominal_usd"] = panel.loc[use_fallback, "_fallback_secondary_usd"]
        panel.loc[use_fallback, "edu_spend_prim_sec_nominal_usd"] = (
            panel.loc[use_fallback, "_fallback_primary_usd"]
            + panel.loc[use_fallback, "_fallback_secondary_usd"])
        panel.loc[use_fallback, "edu_spend_prim_sec_year"] = panel.loc[use_fallback, "_fallback_year"]
        panel.loc[use_fallback, "edu_spend_prim_sec_tier"] = panel.loc[use_fallback, "_fallback_tier"]
        panel.loc[use_fallback, "edu_spend_primary_method"] = "per_student_x_enrollment"
        panel.loc[use_fallback, "edu_spend_secondary_method"] = "per_student_x_enrollment"
        panel.loc[use_fallback, "edu_spend_prim_sec_method"] = "per_student_x_enrollment"
        panel = panel.drop(columns=["_fallback_year", "_fallback_tier",
                                    "_fallback_primary_usd", "_fallback_secondary_usd"], errors="ignore")

    panel["edu_spend_year"] = panel.get("edu_spend_prim_sec_year", pd.Series(pd.NA, index=panel.index))
    panel["edu_spend_tier"] = panel.get("edu_spend_prim_sec_tier", pd.Series("Missing", index=panel.index)).fillna("Missing")

    for col in ("edu_spend_total_nominal_usd", "edu_spend_primary_nominal_usd",
                "edu_spend_secondary_nominal_usd", "edu_spend_prim_sec_nominal_usd"):
        if col not in panel:
            panel[col] = np.nan
    for col in ("edu_spend_total_year", "edu_spend_prim_sec_year"):
        if col not in panel:
            panel[col] = pd.NA
    for col in ("edu_spend_total_tier", "edu_spend_prim_sec_tier"):
        if col not in panel:
            panel[col] = "Missing"
    for col in ("edu_spend_primary_method", "edu_spend_secondary_method",
                "edu_spend_prim_sec_method"):
        if col not in panel:
            panel[col] = "Missing"
    panel["spend_currency"] = "nominal USD"
    panel["spend_basis"] = panel["edu_spend_prim_sec_method"].map({
        "level_share": "current-price GDP x same-year government level shares",
        "per_student_x_enrollment": "current GDP per capita x same-year government spend per student x total pupils",
    }).fillna("primary + secondary source unavailable")

    # Expose source years for every metric even when a value is unavailable.
    for metric in ["eys_hci", "gdp_usd", "gdp_pc_usd", "pop_total", "pop_0_14",
                   "rural_pop_pct", "edu_exp_pct_gdp", "edu_exp_prim_share_pct_edu",
                   "edu_exp_sec_share_pct_edu", "elec_nat", "elec_rural", "ptr_primary",
                   "spend_pc_prim_pct_gdp_pc", "spend_pc_sec_pct_gdp_pc",
        "enrol_prim_count", "enrol_sec_count"]:
        if f"{metric}_year" not in panel:
            panel[f"{metric}_year"] = pd.NA
        if f"{metric}_tier" not in panel:
            panel[f"{metric}_tier"] = "Missing"
    for metric in ("lays", "gender", "oos_count"):
        if f"{metric}_year" not in panel:
            panel[f"{metric}_year"] = pd.NA
        if f"{metric}_tier" not in panel:
            panel[f"{metric}_tier"] = "Missing"

    for tier_col in [col for col in panel.columns if col.endswith("_tier") and col != "grid_tier"]:
        panel[tier_col] = panel[tier_col].fillna("Missing")
    for method_col in ("edu_spend_primary_method", "edu_spend_secondary_method",
                       "edu_spend_prim_sec_method"):
        panel[method_col] = panel[method_col].fillna("Missing")

    panel["ery_year"] = panel["lays_year"].where(panel["ery"].notna(), pd.NA)
    panel["ery_tier"] = panel["lays_tier"].where(panel["ery"].notna(), "Missing")
    unexpected = sorted(set(panel.columns) - set(MASTER_PANEL_COLUMNS))
    if unexpected:
        raise AssertionError(f"Unexpected master-panel columns: {unexpected}")
    for col in MASTER_PANEL_COLUMNS:
        if col not in panel:
            panel[col] = pd.NA
    panel = panel[MASTER_PANEL_COLUMNS]
    panel = panel.drop_duplicates("iso3", keep="last").sort_values("iso3").reset_index(drop=True)
    if panel["iso3"].duplicated().any():
        raise AssertionError("Master panel must have exactly one row per ISO-3")
    invalid = panel["ery"].notna() & ~panel["ery"].between(0, 1, inclusive="right")
    if invalid.any():
        raise AssertionError("Valid ERY rows must satisfy 0 < ery <= 1")

    panel.to_parquet(cache_path / "eduyield_master.parquet", index=False)
    return panel





