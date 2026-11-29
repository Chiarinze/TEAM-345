# EduYield

**Where does education money stop turning into learning, and what is the lowest-waste way to fix it?**

10Alytics Global Hackathon 2026 · Education track · SDG 12 (Responsible Consumption and Production), with SDG 4

Live app: `<add the Streamlit Cloud link here after deploying>`

## What it does

EduYield is a decision-support tool for ministries of education, donors and NGOs. A home page explains the idea; then you pick a country and click **Next** through four steps. Each step opens with a plain-English answer and one chart, with the method and raw tables in expandable sections:

1. **Waste (Ghost Spend).** How much primary + secondary public spending did not turn into learning? Shown as a range: *avoidable* (what same-income peers already achieve) up to *total* (against the 625-point international benchmark), plus the secondary budget exposed to primary-to-secondary drop-out. It is a learning-shortfall index priced at system spending, not an audit of fraud or waste.
2. **Peers.** Three same-income *Positive Deviants*: countries that learn more than their income predicts. Descriptive, not causal.
3. **Materials.** Five-year cost, paper, e-waste and CO2e of annual print vs one-to-one tablets vs the option matched to the country's electricity grid, with a ±25% sensitivity test. In low-power countries (tier 1) the grid-matched option is long-lasting books plus a shared solar hub: about print's cost, 73% less paper, slightly more carbon. In tiers 2–3 printed books remain the cheapest, so the device option is shown as the best *digital* choice, not as a default.
4. **Plan and policy brief.** Splits a budget across four levers with diminishing returns and guardrails (infrastructure only alongside teaching, a gender-aware retention floor, no one-to-one tablets in low-grid countries), then exports a Markdown policy brief built only from computed outputs.

A **Nigeria spotlight** page shows why international data cannot price Nigeria's Ghost Spend (no primary/secondary spending split, no secondary enrolment rate) and adds 10 sourced national facts (UNICEF, World Bank, MICS, UBEC, federal budget).

## Run it locally

Python 3.11 or newer (tested on 3.13).

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. It reads the committed panels in `data/processed/`, so no internet connection is needed.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (public).
2. Go to https://share.streamlit.io, sign in with GitHub, and click **Create app** → **Deploy a public app from GitHub**.
3. Repository: this repo · Branch: `main` · Main file path: `app.py`.
4. Under **Advanced settings**, choose **Python 3.12** (or newer).
5. Click **Deploy**. The first build takes a few minutes; later pushes to `main` redeploy automatically.

`data/processed/eduyield_master.parquet` and `eduyield_scored.parquet` must stay committed: the deployed app has no other data source.

## Rebuild the data panels (optional)

```bash
python src/build_scored_panel.py
```

This uses the normalized OWID inputs in `data/raw/`. If the World Bank indicator cache is absent or incomplete, it refreshes metadata and indicators through API v2, then writes the master and scored Parquet panels, a scored CSV and `data/processed/coverage_report.csv`. Regenerate the panels after changing source inputs or panel logic, then re-check every pitch number.

Spending rules: the receipt prefers same-year total education spending plus primary and secondary shares. If those shares are unavailable, it can estimate each level's current-USD spend from the World Bank per-student (% GDP per capita) series multiplied by same-year pupil enrolment, and labels the method. Tertiary spending is excluded. Missing values stay missing.

## Tests

```bash
python -m pytest tests -q
```

39 tests: Module C (lifecycle comparison) and Module D (optimizer: budget, diminishing returns, bundling rule, gender-aware equity floor, infeasible floors, weight validation, no one-to-one tablets, missing-data countries, fallback, every country in the panel).

## Project structure

```text
app.py                     Streamlit app (5 pages)
.streamlit/config.toml     theme
config/assumptions.csv     Module C constants with sources (or "team assumption")
config/coef_table.csv      optimizer coefficients (provisional team assumptions)
config/nigeria_facts.csv   sourced facts for the Nigeria spotlight
data/raw/                  OWID starter files + cached World Bank pulls
data/processed/            master and scored panels (committed for deployment)
data/stub/                 synthetic rows for UI development only, never for claims
src/fetch_wb.py            World Bank API v2 pulls
src/build_master_panel.py  alignment, provenance, ERY, nominal spend
src/build_scored_panel.py  builds both panels + coverage report
src/ghost_spend.py         Module A: receipt
src/peer_engine.py         Module B-lite: income baseline, residuals, peers
src/circular_matrix.py     Module C: modality lifecycle comparison
src/optimizer.py           Module D: budget optimizer (SciPy HiGHS)
src/brief_exporter.py      Markdown policy brief
views/modality_view.py     page 3
tests/                     pytest suite
```

## Method notes and limits

- **ERY** = learning-adjusted years ÷ HCI expected years of school (same year), which equals the harmonised test score ÷ 625. Leakage = 1 − ERY.
- **Money** is nominal (current) USD, primary + secondary only. Each figure carries its source year; the receipt warns when spending and learning years differ.
- **Provenance:** every metric carries a year and tier: Observed (2018–2021), Recent (2015–2017), Historical (2010–2014) or Missing. Nothing is imputed silently.
- **Peers** are matched within the same World Bank income group on log GDP per person, youth share and rural share, using leave-one-out residuals. Associations, not causes.
- **Grid tier** uses rural electricity access as a proxy for school power.
- **Optimizer:** a linear program solved with SciPy's HiGHS (`scipy.optimize.linprog`). PuLP was dropped because PuLP 4.x no longer bundles the CBC solver. Tranche caps are sized by the smaller of the budget and each lever's full reach, so diminishing returns apply at any budget size. Per-dollar impacts are adjusted for each country's GDP per person, primary-to-secondary cliff and leakage. A rule-based fallback applies the same guardrails if the solver fails. **All optimizer coefficients are provisional team assumptions; outputs are illustrative scenarios, not evidence-backed impact estimates.**
- **Nigeria** lacks a primary/secondary spending split and secondary enrolment rates in World Bank data, so its receipt shows Missing; the spotlight page uses sourced national figures instead. Sub-national (state) analysis is on the roadmap.

## Team

Team 345: Lawal Abdulmuiz, Chidera Arinze, Onabiyi Samson Ayomide · 10Alytics Global Hackathon 2026

Data: World Bank WDI and Human Capital Index (API v2), Our World in Data / UNESCO Institute for Statistics, UNICEF Nigeria, UBEC.
