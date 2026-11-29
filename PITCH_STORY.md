# Pitch Story and Evidence Sheet

## One-line story

EduYield turns a country's learning shortfall into a transparent budget signal, then compares income peers and grid-appropriate interventions so education teams can direct new spending toward learning, retention, and circular materials.

## Three-minute arc

1. **Make the gap visible.** Open a country receipt: LAYS, ERY, nominal primary + secondary public spend, and total Ghost Spend against the learning benchmark. Show peer-avoidable Ghost Spend separately so the audience sees a comparator-based range rather than a claim of fraud or proven waste.
2. **Show where the gap appears.** Compare the country's out-of-fold ERY residual and primary-to-secondary gender cliffs with up to three same-income Positive Deviants. Point out that this is descriptive, not causal.
3. **Match the modality to the grid.** Compare print, one-to-one tablets, and the grid-matched option over five years; expose costs, paper, e-waste, CO2e, and sensitivity. Call rural electricity a proxy for school power access.
4. **Turn diagnosis into a plan.** Run the optimizer on the available discretionary budget. Show allocation, evidence tier, equity routing, guardrails, and projected outcomes from the solver coefficients; download the same outputs as the Markdown brief.

---

## Current Panel Snapshot (29 Nov 2026)

These figures were rebuilt from the current normalized source files using `src/build_master_panel.py` and `src/peer_engine.py`. The panel contains **217 World Bank-listed sovereigns** after aggregate filtering; **172 have a valid same-year LAYS/HCI ERY**. Direct primary-plus-secondary spending is available for **16 countries (7.4%)** in the current World Bank cache. The per-student × enrollment fallback is implemented, but the current cache is missing the two pupil-count indicators; `python src/build_scored_panel.py` will refresh the World Bank cache before the next build. Until that fetch succeeds, treat 16 as the current direct-source coverage count.

### Slide 1: Learning and access context

- The normalized LAYS file has 601 country-year rows across 172 countries. Its 174 valid 2020 observations have mean 7.81 LAYS (sample SD 2.47).
- Lowest listed 2020 LAYS: Liberia 2.21; South Sudan 2.51; Mali 2.58; Niger 2.68; Chad 2.83.
- Latest 2015–2019 out-of-school headcounts in the aligned source: Ethiopia 10.30M (2015), Indonesia 6.99M (2018), Niger 3.62M (2017), Mali 2.95M (2018), Chad 2.51M (2019). These are headcounts, not rates.

### Slide 2: Chad (TCD), learning and peers

Chad is a good learning/peer story, but **not a complete spending receipt** with the current inputs: its primary-plus-secondary spending split is missing.

- LAYS 2.83 in 2020; HCI expected years 5.31 in 2020; ERY 0.5330 and leakage 46.70%.
- Out-of-school count 2,513,503 (2019); burden 29.57% of ages 0–14. Primary pupil-teacher ratio 56.9 (2019).
- Gender inputs are from 2016: female primary 64.07% to secondary 12.29% (cliff 51.79 pp); male primary 82.20% to secondary 25.38% (cliff 56.82 pp). Secondary GPI 0.4841; female disadvantaged.
- Rural electricity proxy 1.3% (2021), grid tier 1. GDP per capita $946.36 nominal (2021). Both years are shown because the panel aligns metrics independently.
- Same-income Positive Deviants from leave-one-out residuals: Uganda (ERY 0.6355, residual +0.0740, distance 0.0469), Sudan (0.6074, +0.0485, 0.1917), Burkina Faso (0.6458, +0.0800, 0.2888). Peer median ERY 0.6355; peer band stays at ±0.5.
- All-level education spend is about $340.2M nominal in 2021, but there is no valid same-year primary-plus-secondary split; the receipt correctly leaves eligible spending and Ghost Spend amounts unavailable.

### Slide 3: Bhutan (BTN), historical receipt illustration

Bhutan demonstrates the receipt math, with a material date caveat. It is **not a current-budget estimate**: spend is from 2014, while ERY is from 2020 and gender enrollment is from 2018. The receipt now reports this year gap and low spending confidence.

- ERY 0.6188; leakage 0.3812. Primary-plus-secondary spending is $100,008,959 nominal USD (2014, `level_share`, Historical/Low confidence).
- Resulting historical/contextual totals: total Ghost Spend $38,125,109; peer-avoidable $10,424,964. Estimated transition-gap exposure $12,801,600. These values price 2020 ERY at 2014 spend and must be labeled with both years wherever shown.
- Gender enrollment (2018): female cliff 12.00 pp; male cliff 23.42 pp; secondary GPI 1.1940, male disadvantaged.
- Three peers: West Bank & Gaza (PSE), Uzbekistan (UZB), Cambodia (KHM); peer median ERY 0.7230.

### Slide 4: Nigeria (NGA), data-confidence story

- LAYS 5.04 and HCI expected years 10.19, both 2020; ERY 0.4944, leakage 50.56%.
- Electricity (2021): national 59.5%, rural 26.3%, tier 1. Primary pupil-teacher ratio 37.6 (2019).
- Primary enrollment inputs are from 2010, and secondary NER is missing, so no current gender cliff/GPI is available.
- Total all-level government education spend is $2.326B nominal USD in 2021. The primary/secondary split is missing, so the spending badge for the receipt is Missing even though an all-level figure exists. Tertiary remains excluded.

## Optimizer coefficients: development assumptions only

The numeric rows in `config/coef_table.csv` are provisional team assumptions for wiring and testing optimizer scenarios. All rows are now labeled `assumption`. Do not put the coefficient values or resulting optimizer projections in the deck as evidence-backed impact estimates. The 2023 GEEAP report supports broad intervention categories (for example, structured pedagogy) and cautions against inputs alone; it does not supply these per-$1M retention, LAYS, CO2e, or unit-cost figures. Source and review each numeric coefficient, including its time horizon and unit, before presenting it as a result.

## Rebuild and provenance

Run `python src/build_scored_panel.py` from the repo root. It refreshes the World Bank cache when indicators are absent, builds the panel and score table, and writes a coverage report to ignored `data/processed/coverage_report.csv`. Recheck this snapshot after refresh; the statistics above describe the current local cache and may change when the pupil-count series are fetched.
