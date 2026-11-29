"""Coverage report for the cached World Bank pull (spec v2, section 5.4).

Reads data/raw/wb_indicators.csv and data/raw/wb_country_metadata.csv (written by
fetch_wb.py) and reports, per indicator, how many countries have any value since
2010, 2015 and 2018, plus a Nigeria section listing which required indicators have
a value after 2015.

Run from the repo root:  python src/coverage_report.py
Writes: data/processed/coverage_report.csv and data/processed/coverage_report.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

sys.path.insert(0, str(ROOT))
try:
    from src.fetch_wb import INDICATORS
except Exception:  # fetch_wb needs `requests`; fall back to codes found in the file
    INDICATORS = {}

OPTIONAL = {"SE.XPD.PRIM.PC.ZS", "SE.XPD.SECO.PC.ZS"}


def _table(df: pd.DataFrame) -> str:
    try:
        return df.to_markdown(index=False)
    except ImportError:  # tabulate not installed
        return "```\n" + df.to_string(index=False) + "\n```"


def coverage(ind: pd.DataFrame, countries: pd.DataFrame) -> pd.DataFrame:
    sovereign = set(countries.iso3)
    ind = ind[ind.iso3.isin(sovereign)]
    codes = list(INDICATORS) or sorted(ind.indicator_code.unique())
    rows = []
    for code in codes:
        d = ind[ind.indicator_code == code]
        rows.append({
            "indicator_code": code,
            "label": INDICATORS.get(code, ""),
            "required": code not in OPTIONAL,
            "countries_since_2010": d[d.year >= 2010].iso3.nunique(),
            "countries_since_2015": d[d.year >= 2015].iso3.nunique(),
            "countries_since_2018": d[d.year >= 2018].iso3.nunique(),
            "share_since_2015": round(d[d.year >= 2015].iso3.nunique() / max(len(sovereign), 1), 3),
            "latest_year": int(d.year.max()) if len(d) else None,
        })
    return pd.DataFrame(rows)


def country_detail(ind: pd.DataFrame, iso3: str) -> pd.DataFrame:
    codes = list(INDICATORS) or sorted(ind.indicator_code.unique())
    d = ind[ind.iso3 == iso3]
    rows = []
    for code in codes:
        s = d[d.indicator_code == code].sort_values("year")
        latest = s.iloc[-1] if len(s) else None
        rows.append({"indicator_code": code, "label": INDICATORS.get(code, ""),
                     "latest_year": int(latest.year) if latest is not None else None,
                     "latest_value": round(float(latest.value), 3) if latest is not None else None,
                     "has_value_after_2015": bool(len(s[s.year > 2015]))})
    return pd.DataFrame(rows)


def main(focus: str = "NGA") -> None:
    ind_path, meta_path = RAW / "wb_indicators.csv", RAW / "wb_country_metadata.csv"
    if not ind_path.exists():
        sys.exit(f"Missing {ind_path}. Run `python src/fetch_wb.py` first.")
    ind, meta = pd.read_csv(ind_path), pd.read_csv(meta_path)
    OUT.mkdir(parents=True, exist_ok=True)

    cov = coverage(ind, meta)
    cov.to_csv(OUT / "coverage_report.csv", index=False)
    det = country_detail(ind, focus)
    name = meta.set_index("iso3").country.get(focus, focus)
    missing = det[~det.has_value_after_2015].indicator_code.tolist()

    md = [f"# World Bank coverage report ({len(meta)} sovereign countries)", "",
          _table(cov), "", f"## {name} ({focus})", "",
          _table(det), "",
          f"Indicators with no value after 2015: {', '.join(missing) if missing else 'none'}."]
    (OUT / "coverage_report.md").write_text("\n".join(md), encoding="utf-8")
    pd.set_option("display.width", 200)
    print(cov.to_string(index=False))
    print(f"\n{name} ({focus}):")
    print(det.to_string(index=False))
    print(f"\nNo value after 2015: {missing or 'none'}")
    print(f"\nWrote {OUT / 'coverage_report.csv'} and {OUT / 'coverage_report.md'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "NGA")
