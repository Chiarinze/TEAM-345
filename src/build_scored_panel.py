"""Build reproducible master/scored panels and a per-metric coverage report."""
from __future__ import annotations

from pathlib import Path
import pandas as pd

from build_master_panel import INDICATORS, build_master_panel
from peer_engine import score_countries

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REQUIRED_WB_CODES = set(INDICATORS.values())


def ensure_world_bank_inputs() -> None:
    """Fetch/cache WB inputs when missing or lacking newly required series."""
    indicator_path = RAW / "wb_indicators.csv"
    metadata_path = RAW / "wb_country_metadata.csv"
    if not metadata_path.exists():
        from fetch_wb import fetch_country_metadata
        RAW.mkdir(parents=True, exist_ok=True)
        fetch_country_metadata()
    if not indicator_path.exists():
        from fetch_wb import fetch_all_indicators
        RAW.mkdir(parents=True, exist_ok=True)
        fetch_all_indicators()
        return
    existing = set(pd.read_csv(indicator_path, usecols=["indicator_code"])
                   ["indicator_code"].dropna().astype(str))
    missing_codes = REQUIRED_WB_CODES - existing
    if missing_codes:
        from fetch_wb import fetch_all_indicators
        RAW.mkdir(parents=True, exist_ok=True)
        fetch_all_indicators(codes=sorted(missing_codes))


def write_coverage_report(master: pd.DataFrame, scored: pd.DataFrame) -> pd.DataFrame:
    metrics = [
        "ery", "gdp_pc_usd", "elec_rural", "edu_spend_total_nominal_usd",
        "edu_spend_prim_sec_nominal_usd", "prim_ner_f", "prim_ner_m",
        "sec_ner_f", "sec_ner_m", "oos_count", "enrol_prim_count", "enrol_sec_count",
    ]
    rows = []
    n = len(master)
    for metric in metrics:
        values = master[metric] if metric in master else pd.Series(dtype=float)
        nonnull = int(values.notna().sum())
        year_column = {
            "edu_spend_total_nominal_usd": "edu_spend_total_year",
            "edu_spend_prim_sec_nominal_usd": "edu_spend_prim_sec_year",
            "prim_ner_f": "gender_year", "prim_ner_m": "gender_year",
            "sec_ner_f": "gender_year", "sec_ner_m": "gender_year",
        }.get(metric, f"{metric}_year")
        years = master.get(year_column, pd.Series(pd.NA, index=master.index))
        rows.append({
            "metric": metric, "countries_total": n, "countries_available": nonnull,
            "coverage_pct": round(100 * nonnull / n, 1) if n else 0.0,
            "year_min": int(years.dropna().min()) if years.notna().any() else pd.NA,
            "year_max": int(years.dropna().max()) if years.notna().any() else pd.NA,
        })
    report = pd.DataFrame(rows)
    report.to_csv(PROCESSED / "coverage_report.csv", index=False)
    return report


def main() -> None:
    ensure_world_bank_inputs()
    PROCESSED.mkdir(parents=True, exist_ok=True)
    master = build_master_panel(str(RAW), str(PROCESSED))
    scored = score_countries(master, min_population=1_000_000)
    scored.to_parquet(PROCESSED / "eduyield_scored.parquet", index=False)
    scored.to_csv(PROCESSED / "eduyield_scored.csv", index=False)
    report = write_coverage_report(master, scored)
    print(f"Built {len(master)} sovereign-country rows; {int(master.ery.notna().sum())} with ERY")
    print(report.to_string(index=False))


if __name__ == "__main__":
    main()
