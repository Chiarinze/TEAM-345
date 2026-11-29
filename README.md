# TEAM-345

10Alytics Global Hackathon 2026, Education track (SDG 4 & 12)

## Build the real data panels

From the repository root, run:

```powershell
python src/build_scored_panel.py
```

The command uses the normalized OWID inputs in `data/raw/`. If the World Bank indicator cache is absent or does not include all required series, it refreshes World Bank country metadata and indicators through API v2. It writes the master/scored Parquet files, a scored CSV, and `data/processed/coverage_report.csv`. The master and scored Parquet panels are committed so Streamlit Cloud has data at startup; regenerate them after changing the source inputs or panel logic.

The receipt prefers same-year total education spending plus primary and secondary shares. If those shares are unavailable, it can estimate each level’s current-USD spend from the World Bank per-student (% GDP per capita) series multiplied by same-year total pupil enrollment. The receipt exposes the source year and method. Tertiary spending is excluded. Missing values remain missing.

`data/stub/` contains synthetic rows for UI/contract development only. Never use stub values in pitch or policy materials. Optimizer coefficient rows are provisional team assumptions until every numeric value has a traceable evidence source and review.
