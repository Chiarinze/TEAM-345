# Shared data and module contract (v1)

This is the integration contract for the 10Alytics EduYield prototype. Freeze names and shapes before parallel implementation. Source facts are in `BUILD_BRIEF.md` and the project specification PDF.

## Decisions for the build

- **Money basis:** nominal/current USD, with the expenditure year carried into outputs. Do not mix PPP dollars into nominal fields. If a PPP comparison is added later, use separate `_ppp_usd` columns and label it.
- **Education scope:** Ghost Spend uses primary plus secondary government education spending, excluding tertiary/university. Prefer same-year level shares. When those are unavailable, allow the clearly labeled per-student × same-year pupils estimate below; never silently substitute total all-level spending. If neither source bundle is complete, keep the amount null and show a Missing badge.
- **Dropout line:** available enrollment inputs are net-enrollment rates, not matched cohort counts. `spend_lost_to_dropouts_est_usd` is therefore an *estimated budget exposure to the primary-to-secondary transition gap*, calculated as secondary spending times the mean positive gender-specific `(primary NER - secondary NER) / primary NER` for genders with data. It is not observed spending lost or a causal estimate.
- **No silent imputation:** observations retain their own source year and tier. Missing inputs stay null.
- **Stub:** `data/stub/eduyield_master_stub.csv` is wholly synthetic and may only be used for interface/contract development, never for the pitch or policy claims.

## Input files expected from the ETL

All normalized source CSVs use ISO-3 country codes and one observation per `iso3, year`:

- `lays.csv`: `iso3,country,year,lays`
- `gender_enrollment.csv`: `iso3,country,year,prim_ner_f,prim_ner_m,sec_ner_f,sec_ner_m`
- `out_of_school.csv`: `iso3,year,oos_count`
- `wb_indicators.csv`: `iso3,indicator_code,year,value`
- `wb_country_metadata.csv`: `iso3,country,region,income_group`

WB indicators used by the panel: `HD.HCI.EYRS`, `NY.GDP.MKTP.CD`, `NY.GDP.PCAP.CD`, `SP.POP.TOTL`, `SP.POP.0014.TO`, `SP.RUR.TOTL.ZS`, `SE.XPD.TOTL.GD.ZS`, `SE.XPD.PRIM.ZS`, `SE.XPD.SECO.ZS`, `EG.ELC.ACCS.ZS`, `EG.ELC.ACCS.RU.ZS`, `SE.PRM.ENRL.TC.ZS`, `SE.XPD.PRIM.PC.ZS`, `SE.XPD.SECO.PC.ZS`, `SE.PRM.ENRL`, and `SE.SEC.ENRL`. The pupil counts support the explicitly labeled per-student fallback.

World Bank level spending shares are percentages of total government education spending. Nominal calculations:

```text
gdp_pc_usd = NY.GDP.PCAP.CD (or NY.GDP.MKTP.CD / SP.POP.TOTL)
edu_spend_total_nominal_usd = SE.XPD.TOTL.GD.ZS / 100 * NY.GDP.MKTP.CD
edu_spend_primary_nominal_usd = edu_spend_total_nominal_usd * SE.XPD.PRIM.ZS / 100
edu_spend_secondary_nominal_usd = edu_spend_total_nominal_usd * SE.XPD.SECO.ZS / 100
edu_spend_prim_sec_nominal_usd = primary + secondary, only when both level shares exist
```

## Master panel columns

One row per World Bank-listed sovereign ISO-3, plus an OWID special code such as `OWID_KOS` only when source data contains it. This metadata whitelist drops valid-looking aggregate codes such as `ECS` and `LTE`. Base schema (nulls allowed):

`iso3,gdp_usd,gdp_usd_year,gdp_usd_tier,gdp_pc_usd,gdp_pc_usd_year,gdp_pc_usd_tier,pop_total,pop_total_year,pop_total_tier,pop_0_14,pop_0_14_year,pop_0_14_tier,rural_pop_pct,rural_pop_pct_year,rural_pop_pct_tier,edu_exp_pct_gdp,edu_exp_pct_gdp_year,edu_exp_pct_gdp_tier,edu_exp_prim_share_pct_edu,edu_exp_prim_share_pct_edu_year,edu_exp_prim_share_pct_edu_tier,edu_exp_sec_share_pct_edu,edu_exp_sec_share_pct_edu_year,edu_exp_sec_share_pct_edu_tier,elec_nat,elec_nat_year,elec_nat_tier,elec_rural,elec_rural_year,elec_rural_tier,ptr_primary,ptr_primary_year,ptr_primary_tier,spend_pc_prim_pct_gdp_pc,spend_pc_prim_pct_gdp_pc_year,spend_pc_prim_pct_gdp_pc_tier,spend_pc_sec_pct_gdp_pc,spend_pc_sec_pct_gdp_pc_year,spend_pc_sec_pct_gdp_pc_tier,enrol_prim_count,enrol_prim_count_year,enrol_prim_count_tier,enrol_sec_count,enrol_sec_count_year,enrol_sec_count_tier,prim_ner_f,prim_ner_m,sec_ner_f,sec_ner_m,gender_year,gender_tier,oos_count,oos_count_year,oos_count_tier,country,region,income_group,eys_hci,lays,ery,leakage,cliff_f,cliff_m,gpi_sec,parity_flag,youth_share,oos_burden,log_gdp_pc,grid_tier,edu_spend_total_year,edu_spend_total_tier,edu_spend_total_nominal_usd,edu_spend_prim_sec_year,edu_spend_prim_sec_tier,edu_spend_prim_sec_method,edu_exp_prim_share_pct_edu_spend_year,edu_exp_sec_share_pct_edu_spend_year,edu_spend_primary_nominal_usd,edu_spend_secondary_nominal_usd,edu_spend_primary_method,edu_spend_secondary_method,edu_spend_prim_sec_nominal_usd,edu_spend_year,edu_spend_tier,spend_currency,spend_basis,eys_hci_year,eys_hci_tier,lays_year,lays_tier,ery_year,ery_tier`

For each source metric, also emit `{metric}_year` and `{metric}_tier`, where tier is `Observed` (2018–2021), `Recent` (2015–2017), `Historical` (2010–2014), or `Missing`. ERY may only be computed when LAYS and HCI expected years are valid for the same year: `ery = lays / eys_hci`, `leakage = 1 - ery`; assert `0 < ery <= 1` for rows with ERY.

Calculated spending fields also include `{metric}_year` and `{metric}_tier`; enrollment count inputs include `enrol_prim_count_year/tier` and `enrol_sec_count_year/tier`. `edu_spend_prim_sec_method` is `level_share`, `per_student_x_enrollment`, or `Missing`. Tier 2021 is treated as `Observed` to complete the declared 2015–2021 anchor window.

Derived definitions: `cliff_f = prim_ner_f - sec_ner_f`; same for male. `gpi_sec = sec_ner_f / sec_ner_m` when denominator > 0. `parity_flag` is `female_disadvantaged` below 0.95, `male_disadvantaged` above 1.05, otherwise `balanced`, or `Missing`. `oos_burden = oos_count / pop_0_14`. Grid tier is 1 below 40% rural electricity, 2 from 40% to under 75%, 3 at 75% or above, null when unknown (the Module C function may assume tier 1 but must flag it).

Outputs: `eduyield_master.parquet`; scoring adds `ery_expected,ery_resid,deviant_status,peer1_iso3,peer2_iso3,peer3_iso3,ery_peer_median,band_widened,ghost_spend_avoidable_nominal_usd` and writes `eduyield_scored.parquet`.

## Function signatures

```python
# src/build_master_panel.py
def build_master_panel(raw_dir: str, cache_dir: str) -> pd.DataFrame: ...

# src/ghost_spend.py
def ghost_spend_receipt(row: pd.Series, assumptions: dict) -> dict: ...

# src/peer_engine.py
def score_countries(master: pd.DataFrame, use_spend: bool = False,
                    min_resid_sd: float = 0.5,
                    min_population: float | None = None) -> pd.DataFrame: ...
def match_peers(scored: pd.DataFrame, iso3: str, k: int = 3,
                min_population: float | None = None) -> dict: ...   # app and panel both use 1_000_000
def peer_scorecard(scored: pd.DataFrame, iso3: str,
                   peers: list[str]) -> pd.DataFrame: ...

# src/circular_matrix.py (Module C)  -- updated 29 Nov to match the implementation (spec section 12)
def load_assumptions(path=DEFAULT_ASSUMPTIONS_PATH) -> dict: ...   # {name: {base, low, high, unit, source}}
def grid_tier(elec_rural: float | None, assumptions: Mapping | None = None) -> int: ...  # None -> 1 (flagged by callers)
def lifecycle_comparison(row: Mapping, assumptions: Mapping, learners: int = 100_000,
                         horizon_years: int = 5, sensitivity: float = 0.0,
                         rank_by: str = "co2e_t") -> dict:
    """All three scenarios: {'tier', 'tier_assumed', 'modality', 'scenarios': {s: {tco_usd, paper_t,
    ewaste_kg, co2e_t}}, 'ranking', 'ranking_flips_at', 'ranking_flip_detail', 'sensitivity_table', ...}."""
def scenario_lifecycle(modality: str, num_learners: int, grid_tier: int, assumptions: Mapping,
                       horizon_years: int = 5) -> dict: ...   # one scenario (the older per-modality form)
def footprint_baseline(row: Mapping, assumptions: Mapping, learners: int = 100_000,
                       horizon_years: int = 5) -> dict: ...   # status-quo print footprint for the receipt

# src/optimizer.py (Module D)  -- updated 29 Nov to match the implementation (spec section 12)
GUARDRAILS = {"equity_floor_share": 0.25, "parity_band": 0.05, "bundling_ratio": 0.5}

def load_coef_table(path=DEFAULT_COEF_PATH) -> pd.DataFrame: ...  # adds numeric unit_cost_usd

def check_feasibility(row: Mapping, budget_usd: float, weights: Sequence[float],
                      guardrails: Mapping | None = None, coef: pd.DataFrame | None = None,
                      scenario: str = "base") -> list[str]:
    """[] means feasible. Checks budget > 0, three non-negative weights summing to 1, a known scenario,
    and that the equity floor fits within lever 3's caps (reports the maximum feasible floor and budget)."""

def optimize(row: Mapping, budget_usd: float, weights: Sequence[float] = (0.4, 0.4, 0.2),
             scenario: str = "base", guardrails: Mapping | None = None,
             coef: pd.DataFrame | None = None, force_fallback: bool = False) -> dict:
    """weights = (retention, learning, environment). Solved with scipy.optimize.linprog (HiGHS);
    rule-based fallback with the same guardrails if the solver fails.

    Returns {'status': 'optimal' | 'infeasible', 'method', 'diagnostics': [str],
             'allocation': [{'lever', 'tranche', 'spend_usd'}], 'by_lever': {1..4: usd}, 'spent_usd',
             'caps_usd', 'outcomes': {'learners_retained_5y', 'lays_gain', 'co2e_avoided_t'},
             'binding': [str], 'evidence_tiers': {1..4: str}, 'context': {multipliers},
             'equity': {'gpi_sec', 'guardrail_active', 'disadvantaged', 'lever3_share'},
             'one_to_one_tablets_offered': False, 'lever2_modality_tier', 'note', ...}.
    """

# src/brief_exporter.py
def brief_markdown(
    receipt: dict,
    peers_data: dict,
    modality_data: dict,
    optimizer_plan: dict
) -> str:
    """Generate Markdown policy brief populated only from computed outputs."""
    ...
```

The receipt and peer payloads should preserve the spec’s described shapes, with explicit `spend_currency: "nominal USD"`, `spend_scope: "primary + secondary"`, `spend_method`, `spend_basis`, `spend_year`, data confidence/provenance, and `spend_lost_to_dropouts_est_usd`. The exporter and app consume these functions; they must not recompute metric logic.

## Required invariants

- `iso3` is unique; aggregates and rows without ISO-3 are excluded from country modeling; preserve the OWID Kosovo special code `OWID_KOS`.
- No metric has a future year relative to the selected anchor window; each metric keeps its own year/tier.
- ERY uses the HCI expected-years series and same year as LAYS; never use `SE.SCH.LIFE` as the denominator.
- Peer residuals are leave-one-out; peer matching is same income group, then ±0.5/±0.75/±1.0 in `log_gdp_pc`, with widening exposed in output. When enabled, the optional monotone baseline uses primary per-student spend only when at least 80% of eligible training rows have it.
- Optimizer coefficients currently are provisional team assumptions, even when the intervention category has GEEAP support. Never imply that GEEAP supplies the numeric impacts or CO2e estimates.


## World Bank metadata references

- [Government expenditure on education, total (% of GDP), `SE.XPD.TOTL.GD.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.TOTL.GD.ZS)
- [Expenditure on primary education (% of government expenditure on education), `SE.XPD.PRIM.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.PRIM.ZS)
- [Expenditure on secondary education (% of government expenditure on education), `SE.XPD.SECO.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.SECO.ZS)
- [GDP (current US$), `NY.GDP.MKTP.CD`](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD)
- [Government expenditure per student, primary (% GDP per capita), `SE.XPD.PRIM.PC.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.PRIM.PC.ZS)
- [Government expenditure per student, secondary (% GDP per capita), `SE.XPD.SECO.PC.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.SECO.PC.ZS)
- [Primary education pupils, `SE.PRM.ENRL`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.PRM.ENRL)
- [Secondary education pupils, `SE.SEC.ENRL`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.SEC.ENRL)

Keep total-spend and primary/secondary level-share observations aligned to the same country-year before multiplying. Their coverage can differ.

## Source-years on calculated spending

`edu_spend_total_nominal_usd` is computed only from same-year current GDP and total education expenditure share; include `edu_spend_total_year` and `edu_spend_total_tier`. `edu_spend_primary_nominal_usd`, `edu_spend_secondary_nominal_usd`, and `edu_spend_prim_sec_nominal_usd` prefer a same-year GDP + total education share + primary and secondary level-share bundle (`edu_spend_prim_sec_method=level_share`). If that is unavailable, they may be estimated from same-year per-student government expenditure and same-level pupil enrollment (`edu_spend_prim_sec_method=per_student_x_enrollment`): GDP per capita (current USD) × per-student spend (% GDP per capita) × pupils, independently for primary and secondary. This inverts the World Bank per-student series definition; it is an estimate, must show the method and shared observation year, and excludes tertiary. If neither complete bundle is available, keep the eligible amount missing. `edu_spend_prim_sec_year` and `edu_spend_prim_sec_tier` identify the inputs used.

The shared `coef_table.csv` columns follow spec section 6.4. `co2e_per_usd_m` means metric tons of CO2e avoided per USD 1M allocated. Current nonblank scenario coefficients are provisional team assumptions for interface/solver development, not estimates supplied by GEEAP or an LCA study; do not report them as evidence-backed deck results. Each source note and evidence label must describe this distinction.

## Optimizer implementation notes (29 Nov 2026)

- **Solver:** SciPy HiGHS (`scipy.optimize.linprog`) instead of PuLP/CBC. PuLP 4.x no longer bundles CBC, so the spec's "confirm CBC on Streamlit Cloud" check fails. SciPy ships with scikit-learn.
- **Tranche caps (revised 29 Nov, 9:45 pm):** each lever's room is sized by the size of its problem in that country. `need[k] = C[k] * N[k]` (cost to reach the whole target group: all children for levers 1 and 4; rural children without electricity for lever 2; children lost between primary and secondary for lever 3). `room[k] = min(need[k], B * need[k] / max(need))`, then `U[k,m] = s[m] * room[k]`. If the bundling rule leaves too little usable room to place B, rooms grow in proportion (never past need). When the equity guardrail is active, lever 3's room is raised to the floor (within need). Earlier versions used `s[m] * C*N` (all-in on one lever) and then `s[m] * min(B, C*N)` (same split for every large country); both are replaced.
- **Country context (spec 6.4):** unit costs scale with GDP per person vs a $1,000 reference (clipped 0.5–4×), and per-dollar impacts are divided by the same factor; lever 3 retention scales with the disadvantaged gender's cliff vs the 16.82 pp panel median (clipped 0.25–3×); LAYS impact scales with leakage vs the 0.3371 panel median (clipped 0.5–1.5×). Multipliers are returned in `context` and shown in the app.
- **Lever 3 reach** when cliff data is missing: out-of-school count, else the 0–14 population (an upper bound, flagged in diagnostics).
