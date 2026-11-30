# Pitch Story and Evidence Sheet

## One-line story

Countries pay for school, but children don't always get the learning. EduYield prices that gap for any country, shows which similar countries do better, picks learning materials that fit the country's electricity grid, and splits the next budget for the most impact, so education money stops being consumed without results.

## Three-minute arc

1. **Make the gap visible (Step 1, Waste).** Côte d'Ivoire spent $1.55B on primary and secondary schools; children got 60% of the learning those years could deliver. Between $203M and $624M a year did not turn into learning. It is a learning-shortfall index, not a claim of fraud.
2. **Show it is fixable (Step 2, Peers).** Senegal, Kenya and Uzbekistan have similar incomes and get 66–76%. Descriptive, not causal.
3. **Don't fix it with new waste (Step 3, Materials).** One tablet per pupil costs $52.3M and leaves 143 t of e-waste; the option that fits the grid costs $30.1M with 73 t. Printed books stay cheapest. Fit the grid, not the hype.
4. **Turn diagnosis into a plan (Step 4, Plan).** $25M → $18.8M keeping children in school + $6.2M better teaching, with safeguards; Chad gets a different split including solar. Download the policy brief. Plan outcomes are illustrative.
5. **Nigeria.** International data can't price Nigeria, so we rebuilt the inputs from Nigerian sources: at least ₦76B–₦134B ($178M–$315M) a year does not turn into learning.

---

## Deck map (12 slides)

| # | Slide | Numbers to use |
|---|---|---|
| 1 | Title: EduYield, Team 345, all three names, live link | |
| 2 | The problem | 87% with some schooling (17% in 1820); typical country turns 66% of school time into learning |
| 3 | Why it is an SDG 12 problem | money consumed without the result; single-use books (600 t paper per 100k pupils over 5 years); one-to-one tablets (143 t e-waste) |
| 4 | EduYield in four steps | Waste → Peers → Materials → Plan → brief |
| 5 | Step 1: Côte d'Ivoire | $1.55B (2018); 60%; $203M avoidable, $624M total; $367M secondary money exposed to drop-outs |
| 6 | Step 2: Peers | Senegal 66%, Kenya 73%, Uzbekistan 76% vs Côte d'Ivoire 60% |
| 7 | Step 3: Materials | print $8.0M / 600 t paper / 803 t CO2e; 1-to-1 tablets $52.3M / 143 t e-waste / 23,439 t CO2e; grid-matched (CIV) $30.1M / 73 t / 12,579 t |
| 8 | Step 4: Plan (illustrative) | CIV $25M → $18.8M retention + $6.2M teaching, 25% floor for girls; Chad $25M → $12.0M / $6.4M / $3.4M / $3.2M solar |
| 9 | Nigeria from national sources | ₦326B–₦575B spent (2022); 49%; ₦76B–₦134B ($178M–$315M) avoidable; boys drop off more nationally |
| 10 | How it is built | 217 countries; World Bank + Nigerian sources; every number carries its year and quality tier; SciPy HiGHS optimiser; 46 tests |
| 11 | Impact and scale | 134 countries priced from international data + Nigeria; state-level Nigeria next; calibrate impact coefficients |
| 12 | Try it | live app, repo, team |

---

## Current panel snapshot

- **217** World Bank-listed sovereigns; **172** with a same-year learning yield (ERY); **153** with primary + secondary spending (140 from level shares, 13 from per-student × enrolment estimates); **134** with a full receipt from international data. Nigeria is priced separately from national sources.
- Median learning yield **0.6629** (66%).
- Peers: same World Bank income group, minimum population 1 million (excludes micro-states), leave-one-out residuals.

### Côte d'Ivoire (CIV): primary demo

Chosen because its spending (2018, Observed) is only two years from its learning data (2020).

- LAYS 4.81, HCI expected years 8.06 (2020); **ERY 0.5972**, leakage 40.3%.
- Primary + secondary spend **$1,549.0M** nominal (2018, level shares, Observed). **Total Ghost Spend $624.0M; peer-avoidable $202.6M**; secondary spend exposed to the primary-to-secondary gap $367.3M (estimate).
- Gender (2018): girls primary 86.6% → secondary 35.1% (cliff 51.6 pts); boys 94.0% → 45.3% (cliff 48.7 pts). Secondary GPI 0.77, girls disadvantaged.
- Out-of-school 2.24M (2019); primary pupil-teacher ratio 41.8 (2018). Rural electricity 45.2% (2021) → grid tier 2. GDP per capita $2,456.
- **Peers:** Senegal (ERY 0.660), Kenya (0.728), Uzbekistan (0.759); median 0.7279.
- **Materials (100,000 pupils, 5 years):** yearly print $8.0M, 600 t paper, 803 t CO2e · one tablet per pupil $52.3M, 143 t e-waste, 23,439 t CO2e · grid-matched (shared rugged devices, ~3 pupils each, plus reusable print) $30.1M, 240 t paper, 73 t e-waste, 12,579 t CO2e.
- **Plan at $25M (illustrative):** $18.8M keeping children in school, $6.2M better teaching + reusable books; girls' floor active. Outcomes from team-assumed coefficients: ~131,000 children kept in school over 5 years, ~62,400 learning-adjusted years, 571 t CO2e avoided.

### Nigeria (NGA): priced from national sources

World Bank data has Nigeria's learning yield but no primary/secondary spending split and no secondary enrolment by gender. We rebuilt those inputs (sources in `config/nigeria_national.csv`; method in `src/nigeria_estimate.py`) and ran the standard receipt.

- LAYS 5.04, HCI expected years 10.19 (2020); **ERY 0.4944**, leakage 50.6%. Rural electricity 26.3% (2021) → tier 1.
- **Spending 2022:** lower bound ₦1,009.99B state actual education spending (NGF 2024, p. 8) × 32.2% tagged to primary + secondary (2022 budgets, p. 17 Table 2) = **₦326B ($764M)**; upper bound × 48.1% pro-rata share + ₦89.13B federal UBEC (audited 2022) = **₦575B ($1.35B)**. Rate ₦425.98/$ (World Bank 2022).
- **Avoidable Ghost Spend $178M–$315M a year (₦76B–₦134B)**; total $386M–$682M; drop-out exposure $136M–$202M.
- **Attendance (MICS 2021):** primary girls 68.0% / boys 68.7%; secondary (mean of JSS and SSS) girls 49.0% / boys 45.4%; drop-off 19.0 / 23.3 points; GPI 1.08 → nationally boys drop off more, so the Step 4 floor protects boys. National averages hide large northern gaps for girls.
- **Peers:** West Bank and Gaza (0.660), Kenya (0.728), Uzbekistan (0.759); median 0.7279.
- **Plan at $25M (illustrative):** $12.2M teaching, $10.3M retention, $2.5M solar hubs.
- **Caveat:** both bounds are a floor (excludes LGA primary teacher pay, federal unity colleges, FCT); budget shares applied to actual spending; spending 2022 vs learning 2020.
- Context: 18.3M out-of-school children (UNICEF 2022); education fell from 9.3% to 3.6% of government spending, 2015–2023 (UNICEF 2026).

### Chad (TCD): comparison country

- ERY 0.5330 (2020). Spend $184.0M (2012), eight years before the learning data, so the receipt is illustrative: total $85.9M, avoidable $18.9M.
- Rural electricity **1.3%** → tier 1: grid-matched = long-lasting books + one shared solar hub per 40 pupils, **$8.3M**, 160 t paper (vs 600 t), 964 t CO2e.
- Peers: Uganda (0.635), Burkina Faso (0.646), Sudan (0.607).
- **Plan at $25M (illustrative):** $12.0M retention, $6.4M teaching, $3.4M sustainability lessons, $3.2M solar hubs. Shows the optimiser responds to each country's needs.

### Not in the deck

- **Bhutan (BTN):** historical illustration only (2014 spend vs 2020 learning). ERY 0.6188; total $38.1M; avoidable $10.4M; boys disadvantaged (GPI 1.19).

---

## Lines we must not cross

- Ghost Spend is a **learning-shortfall index priced at spending**, not fraud, theft or proven waste.
- **Optimizer outcomes are illustrative.** Coefficients in `config/coef_table.csv` are team assumptions; GEEAP 2023 supports the intervention categories (e.g. structured pedagogy) but not these per-dollar numbers. Every slide showing plan outcomes says "illustrative".
- **Never claim devices beat paper on carbon.** The claim is: one tablet per pupil is worst on cost, e-waste and carbon; in low-power countries the grid-matched option costs about the same as printing, uses 73% less paper and adds offline digital lessons.
- **Peers are associations**, not proof of what caused better learning.
- **Nigeria is an estimate and a floor**, shown as a range with every source.

## Likely judge questions

- *Why a range?* The avoidable figure uses similar countries (a realistic target); the total uses the world's best systems.
- *Why is Nigeria's answer that boys are disadvantaged?* That is the national MICS average; northern states show the opposite, which is why state-level analysis is next.
- *How do you know the plan works?* We don't claim impact sizes yet; the method, safeguards and country logic are the contribution. Coefficients are swappable and listed in one file.
- *Is the data current?* Every number shows its year and quality; the app warns when spending and learning years differ.

## Rebuild and provenance

Run `python src/build_scored_panel.py` from the repo root to rebuild the panels; run `python -m pytest -q` (46 tests). Recheck this sheet after any data refresh.