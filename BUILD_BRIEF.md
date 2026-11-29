# EduYield v2 Build Brief

**Purpose:** Turn the project description into an implementation-ready checklist for the EduYield hackathon prototype.  
**Source of truth:** `EduYield v2 Project Description and Technical Specification.pdf` (Draft v2, 28 Nov 2026). Where this brief is shorter than the spec, use the spec for exact schemas and function signatures.

## Product goal

EduYield is a country-level education decision-support prototype for ministries, donors, and NGOs. It makes the gap between public education spending and learning visible, compares countries with income peers, evaluates grid-aware learning-material scenarios, and proposes a guarded budget allocation. The framing is a **learning-shortfall index priced at system spending**, not proof of misspending or a causal estimate.

The demo should let a user choose a country, inspect its Ghost Spend receipt, see comparable higher-performing peers, compare learning-material scenarios, allocate a discretionary budget, and download a Markdown policy brief whose figures come from computed outputs.

## Scope and priority

### Core

1. **A — Ghost Spend receipt:** total and peer-avoidable estimates, learning yield, gender retention cliff, footprint proxy, confidence/provenance, and a clear next action.
2. **B-lite — Income-adjusted peer comparison:** monotone wealth baseline, out-of-fold residuals, three Positive Deviants, and a descriptive scorecard.
3. **C — Circular modality comparison:** grid-tiered options, five-year lifecycle costs and footprint, visible assumptions, and sensitivity analysis.
4. **D — Budget optimizer:** linear program with diminishing-return tranches, equity and anti-e-waste guardrails, feasibility diagnostics, and post-solve impact estimates.
5. **Four-view Streamlit app**, metric provenance badges, and a Markdown policy brief.

### Stretch, only after core is stable

- SHAP peer explanation, only with bootstrap rank stability and an “associations, not causes” label.
- PDF policy brief export.

### Explicitly out of initial scope

- Rolling early-warning forecasts, silent income-peer imputation, causal claims, and sub-national analysis without suitable data. Missing observations stay missing and are shown as such.

## Key metric definitions

Use the HCI expected-years-of-school series corresponding to the LAYS observation (`HD.HCI.EYRS`, verify the code/definition before implementation):

```text
ERY = LAYS / EYS_HCI = harmonized test score / 625
Leakage = 1 - ERY
Total Ghost Spend = education spend USD * Leakage
Avoidable Ghost Spend = education spend USD * max(0, peer ERY median - own ERY)
Retention cliff (gender) = primary NER - secondary NER, in percentage points
Secondary GPI = female secondary NER / male secondary NER
```

Show Ghost Spend as a range: peer-avoidable (low) through total against the 625 benchmark (high). Avoidable spend is unavailable when peer data is insufficient. Do not clamp ERY; require `0 < ery <= 1` when building the panel.

For this lead implementation, use nominal/current USD and scope the receipt to primary + secondary government education spending. Prefer level shares and GDP from the same year. If that bundle is unavailable, use only the clearly labeled same-year per-student spend × pupil-count estimate specified in `CONTRACT.md`; otherwise leave eligible spending missing. Never include tertiary spending or substitute total all-level spend.

```text
edu_spend_total_nominal_usd = edu_exp_pct_gdp / 100 * gdp_current_usd
edu_spend_prim_sec_nominal_usd = edu_spend_total_nominal_usd * (primary_share + secondary_share) / 100
ghost_spend_total_usd = edu_spend_prim_sec_nominal_usd * (1 - ery)
dropout_spend_estimate_usd = secondary_spend_nominal_usd * relative_primary_secondary_ner_gap
```

## Data pipeline and rules

- Build a sovereign-country master panel keyed uniquely by ISO-3; keep special codes such as `OWID_KOS`. Keep aggregates and non-sovereign rows out of country modeling; store them separately in `historical_blocs.parquet` for the long-run macro visual.
- Anchor values to 2020: use the latest valid observation from 2015–2021, falling back to 2010–2014 only when needed. For each metric record `{metric}_year` and `{metric}_tier`: `Observed` (2018–2021), `Recent` (2015–2017), `Historical` (2010–2014), or `Missing`. Never silently impute.
- Cache World Bank API v2 indicator pulls locally, join on ISO-3, and produce a coverage report. Core indicators include HCI expected years, education spending (% GDP), GDP per capita at current prices (nominal), GDP current US$, total and 0–14 population; primary and secondary per-student spend plus pupil counts where share data are unavailable, rural share, national/rural electricity, primary pupil-teacher ratio, and out-of-school counts. Gender enrollment comes from the OWID starter data. Per-student spending is optional and may enter the peer baseline only if at least 80% of the training set is non-null.
- Out-of-school burden is the latest 2015–2019 count divided by population ages 0–14. Treat this as a rough burden proxy, not a precise enrollment rate.
- Required early checks: verify `HD.HCI.EYRS` and reproduce the harmonized test score for five countries; report Nigeria’s post-2015 coverage in the README; measure per-student-spend coverage; confirm CBC works on Streamlit Cloud; confirm official submission details.

### Master panel fields

At minimum, implement the schema in spec section 5.3: country identity and World Bank region/income group; `lays`, `eys_hci`, `ery`, `leakage`; primary/secondary NER by gender, cliffs, GPI and parity flag; out-of-school count/burden; GDP/population/youth/rural fields; education spending and computed USD spend; optional per-student spend; pupil-teacher ratio; national/rural electricity and grid tier; and year/tier provenance for metrics. `eduyield_scored.parquet` adds expected ERY, out-of-fold residual, deviant status, peer ISO codes, peer median ERY, and avoidable Ghost Spend.

## Module behavior

### B-lite: peers

Fit `ery_expected = f(log_gdp_pc)` with a monotone model (isotonic regression or monotone spline); optionally include per-student spend only when its coverage passes the 80% gate. Compute leave-one-out or 10-fold out-of-fold residuals so a country does not set its own baseline. Default status threshold is `0.5 * SD(ery_resid)`: positive, under-yielding, or within noise. Match peers in the same income group and within ±0.5 log GDP per capita; widen to ±0.75 then ±1.0 if needed, and report `band_widened`. Rank by standardized distance over log GDP per capita, youth share, and rural share. Return the three nearest Positive Deviants when available. Scorecard is descriptive, not causal.

### C: modality matrix

Use rural electricity as a **proxy** for school electrification/grid reliability and label it accordingly. Grid tiers and core options:

| Rural electricity | Tier | Grid-matched option |
|---|---:|---|
| under 40% | 1 | Durable multi-cohort print banks (4–5 year rotation) plus one shared solar offline hub per 40 learners |
| 40% to under 75% | 2 | Shared ruggedized device sets (about 3 learners/device), reusable print and slate kits |
| 75% or higher | 3 | Open-license circular digital textbooks with refurbishment and take-back |

Compare status-quo annual print, naive one-to-one tablets, and grid-matched modality over five years. Report TCO, paper, e-waste, and CO2e. Core equations and default placeholders are in spec section 6.3. Put every constant in `config/assumptions.csv` (`name, base, low, high, unit, source`) with a citation or `team assumption`; run ±25% one-at-a-time and combined sensitivity and report when scenario ranking changes. Results are a scenario model, not proof.

### D: optimizer

Allocate discretionary budget across four levers: (1) structured pedagogy with circular materials; (2) grid-matched infrastructure, fundable only alongside lever 1; (3) primary-to-secondary transition/retention support; (4) targeted SDG-12 sustainability curriculum, explicitly marked low-evidence/assumption-driven. Use three diminishing-return tranches with shares `(0.40, 0.35, 0.25)` and weights `w1 > w2 > w3 > 0`.

Maximize the weighted normalized impact across retention, LAYS, and CO2e. Enforce total spend ≤ budget, tranche caps, infrastructure ≤ `0.5 *` lever 1 by default, and—when `abs(GPI - 1) > 0.05`—at least 25% of budget for lever 3. Route lever 3 toward the disadvantaged gender. In grid tiers 1 and 2, never offer one-to-one digital procurement. Validate nonnegative objective weights that sum to 1. Before solving, check whether equity spend can fit within lever 3 caps; return `infeasible` with the exact failed constraint and maximum feasible floor/budget.

Calculate reported outcomes from the solved allocation and the same coefficients: learners retained over five years, LAYS gained, and CO2e avoided. Coefficients live in `config/coef_table.csv`, with conservative/base/optimistic scenarios, tranche weights, unit-cost basis, evidence tier, and source note. Label evidence as GEEAP-anchored, GEEAP-adjacent, or assumption.

## App flow and core contracts

1. **Ghost Spend:** 1820–2020 access-versus-quality context, country selector, receipt and provenance badges.
2. **Peer Explorer:** residual-versus-gender-cliff view, peer comparison scorecard, optional SHAP stretch.
3. **Modality simulator:** three scenarios, costs/footprint, sensitivity controls and assumption sources.
4. **Optimizer and brief:** budget/weights/scenario/equity controls, allocations and evidence tiers, projected impact, Markdown download.

Precompute `eduyield_scored.parquet`; load once with Streamlit caching. Solve only on user action. Views read function outputs; they do not recalculate metrics.

Implement the function signatures in spec section 12 as the module boundaries: `build_master_panel`, `score_countries`, `match_peers`, `peer_scorecard`, `ghost_spend_receipt`, `grid_tier`, `lifecycle_comparison`, `check_feasibility`, `optimize`, and `brief_markdown` (with `brief_pdf` as stretch). Freeze the return shapes before parallel module work. The Markdown brief must be populated only from these function outputs and include country/data confidence, receipt, peers, modality, plan, assumptions/limits, and provenance table.

## Suggested repository layout and stack

```text
config/assumptions.csv
config/coef_table.csv
data/raw/                 # OWID inputs and cached World Bank pulls
data/processed/           # master, scored, and historical-bloc parquet
src/fetch_wb.py
src/build_master_panel.py
src/ghost_spend.py
src/peer_engine.py
src/circular_matrix.py
src/optimizer.py
src/brief_exporter.py
tests/
app.py
requirements.txt
```

Python 3.11; pandas, numpy, requests, scikit-learn, PuLP/CBC, Plotly, Streamlit. Stretch dependencies: SHAP, LightGBM, fpdf2.

## Demo and delivery priorities

The thin slice is end-to-end on real master-panel data: select Chad (or another suitable country), show total/avoidable receipt and gender cliff, show three peers, compare tablet and grid-matched modality with sensitivity, run a USD 25M optimization, and download the Markdown brief. Record a backup demo video. Prioritize a working four-view flow and optimizer before SHAP/PDF polish. The spec gives a three-minute demo and a 30 Nov 2026, 22:59 GMT submission deadline; confirm the official brief and exact submission requirements.

## Important limitations

- Coverage is sparse and date alignment is necessary; a same-year inner join loses most countries. Badges and exclusions must make this visible.
- No silent imputation; some countries (including Nigeria in the audited starter data) may lack recent inputs.
- Peer residuals are associations, not causal explanations. Ghost Spend is not an audit of fraud or waste.
- Lifecycle conclusions depend on transparent, sourced constants and sensitivity checks.
- Sub-national analysis, SHAP, and PDF export are secondary to the working core.

## Lead contract decisions (29 Nov 2026)

This section supersedes the original all-level spend example above for the ML lead implementation. Use nominal/current USD and primary + secondary expenditure for Ghost Spend, excluding tertiary/university allocation. Prefer same-year level shares; when unavailable, the labeled per-student × same-year pupil-count estimate in `CONTRACT.md` is allowed. If neither bundle exists, keep eligible spending missing; never use total all-level spending as a substitute. The receipt also carries `spend_lost_to_dropouts_est_usd`, a clearly qualified estimate based on the primary-to-secondary NER gap; it is not observed or causal “lost spend.” See `CONTRACT.md` for frozen column names, source inputs, formulas, and function signatures. The synthetic stub must never supply pitch or policy numbers.



