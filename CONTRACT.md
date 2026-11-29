# Shared data and module contract (v1)

This is the integration contract for the 10Alytics EduYield prototype. Freeze names and shapes before parallel implementation. Source facts are in `BUILD_BRIEF.md` and the project specification PDF.

## Decisions for the build

- **Money basis:** nominal/current USD, with the expenditure year carried into outputs. Do not mix PPP dollars into nominal fields. If a PPP comparison is added later, use separate `_ppp_usd` columns and label it.
- **Education scope:** Ghost Spend uses primary plus secondary government education spending when both level shares are observed. Tertiary/university spending is excluded. If the level split is unavailable, keep this amount null and show a Missing badge; do not silently substitute total all-level spending.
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

WB indicators used by the panel: `HD.HCI.EYRS`, `NY.GDP.MKTP.CD`, `NY.GDP.PCAP.CD`, `SP.POP.TOTL`, `SP.POP.0014.TO`, `SP.RUR.TOTL.ZS`, `SE.XPD.TOTL.GD.ZS`, `SE.XPD.PRIM.ZS`, `SE.XPD.SECO.ZS`, `EG.ELC.ACCS.ZS`, `EG.ELC.ACCS.RU.ZS`, `SE.PRM.ENRL.TC.ZS`, and optional `SE.XPD.PRIM.PC.ZS`, `SE.XPD.SECO.PC.ZS`.

World Bank level spending shares are percentages of total government education spending. Nominal calculations:

```text
gdp_pc_usd = NY.GDP.PCAP.CD (or NY.GDP.MKTP.CD / SP.POP.TOTL)
edu_spend_total_nominal_usd = SE.XPD.TOTL.GD.ZS / 100 * NY.GDP.MKTP.CD
edu_spend_primary_nominal_usd = edu_spend_total_nominal_usd * SE.XPD.PRIM.ZS / 100
edu_spend_secondary_nominal_usd = edu_spend_total_nominal_usd * SE.XPD.SECO.ZS / 100
edu_spend_prim_sec_nominal_usd = primary + secondary, only when both level shares exist
```

## Master panel columns

One row per sovereign ISO-3. Base schema (nulls allowed):

`iso3,country,region,income_group,lays,eys_hci,ery,leakage,prim_ner_f,prim_ner_m,sec_ner_f,sec_ner_m,cliff_f,cliff_m,gpi_sec,parity_flag,oos_count,oos_burden,gdp_usd,gdp_pc_usd,log_gdp_pc,pop_total,pop_0_14,youth_share,rural_pop_pct,edu_exp_pct_gdp,edu_spend_total_nominal_usd,edu_exp_prim_share_pct_edu,edu_exp_sec_share_pct_edu,edu_exp_prim_share_pct_edu_spend_year,edu_exp_sec_share_pct_edu_spend_year,edu_spend_total_year,edu_spend_total_tier,edu_spend_prim_sec_year,edu_spend_prim_sec_tier,edu_spend_year,edu_spend_tier,edu_spend_primary_nominal_usd,edu_spend_secondary_nominal_usd,edu_spend_prim_sec_nominal_usd,spend_currency,spend_basis,spend_pc_prim_pct_gdp_pc,spend_pc_sec_pct_gdp_pc,ptr_primary,elec_nat,elec_rural,grid_tier`

For each source metric, also emit `{metric}_year` and `{metric}_tier`, where tier is `Observed` (2018–2021), `Recent` (2015–2017), `Historical` (2010–2014), or `Missing`. ERY may only be computed when LAYS and HCI expected years are valid for the same year: `ery = lays / eys_hci`, `leakage = 1 - ery`; assert `0 < ery <= 1` for rows with ERY.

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
                    min_resid_sd: float = 0.5) -> pd.DataFrame: ...
def match_peers(scored: pd.DataFrame, iso3: str, k: int = 3) -> dict: ...
def peer_scorecard(scored: pd.DataFrame, iso3: str,
                   peers: list[str]) -> pd.DataFrame: ...

# src/circular_matrix.py (Module C)
def grid_tier(rural_elec_pct: float | None) -> int | None: ...
def lifecycle_comparison(
    modality: str,
    num_learners: int,
    grid_tier: int,
    assumptions: dict,
    horizon_years: int = 5
) -> dict:
    """Return 5-year TCO, paper_t, ewaste_kg, co2e_t, and sensitivity metrics."""
    ...

# src/optimizer.py (Module D)
def check_feasibility(
    budget_usd: float,
    weights: dict,
    gpi: float | None,
    grid_tier: int | None
) -> dict:
    """Return {'feasible': bool, 'reason': str | None, 'max_feasible_budget': float | None}."""
    ...

def optimize(
    budget_usd: float,
    weights: dict,
    scenario: str,
    gpi: float | None,
    grid_tier: int | None,
    coef_table: pd.DataFrame
) -> dict:
    """Solve 3-tranche LP allocating budget across 4 levers.

    Return {'allocations': dict, 'outcomes': dict, 'status': str, 'evidence_tiers': dict}.
    """
    ...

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

The receipt and peer payloads should preserve the spec’s described shapes, with explicit `spend_currency: "nominal USD"`, `spend_scope: "primary + secondary"`, data confidence/provenance, and `spend_lost_to_dropouts_est_usd`. The exporter and app consume these functions; they must not recompute metric logic.

## Required invariants

- `iso3` is unique; aggregates and rows without ISO-3 are excluded from country modeling; preserve the OWID Kosovo special code `OWID_KOS`.
- No metric has a future year relative to the selected anchor window; each metric keeps its own year/tier.
- ERY uses the HCI expected-years series and same year as LAYS; never use `SE.SCH.LIFE` as the denominator.
- Peer residuals are leave-one-out; peer matching is same income group, then ±0.5/±0.75/±1.0 in `log_gdp_pc`, with widening exposed in output. When enabled, the optional monotone baseline uses primary per-student spend only when at least 80% of eligible training rows have it.
- Coefficients are labeled `GEEAP-anchored`, `GEEAP-adjacent`, or `assumption`; no unlabeled optimizer values enter the brief/deck.


## World Bank metadata references

- [Government expenditure on education, total (% of GDP), `SE.XPD.TOTL.GD.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.TOTL.GD.ZS)
- [Expenditure on primary education (% of government expenditure on education), `SE.XPD.PRIM.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.PRIM.ZS)
- [Expenditure on secondary education (% of government expenditure on education), `SE.XPD.SECO.ZS`](https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SE.XPD.SECO.ZS)
- [GDP (current US$), `NY.GDP.MKTP.CD`](https://data.worldbank.org/indicator/NY.GDP.MKTP.CD)

Keep total-spend and primary/secondary level-share observations aligned to the same country-year before multiplying. Their coverage can differ.

## Source-years on calculated spending

`edu_spend_total_nominal_usd` is computed only from same-year current GDP and total education expenditure share; include `edu_spend_total_year` and `edu_spend_total_tier`. `edu_spend_primary_nominal_usd`, `edu_spend_secondary_nominal_usd`, and `edu_spend_prim_sec_nominal_usd` are computed only when GDP, total education share, and both level shares are observed for the same year; include `edu_spend_prim_sec_year` and `edu_spend_prim_sec_tier`. If the level-share bundle is unavailable, keep the total all-level number for context but the primary-secondary receipt input remains null.

The shared `coef_table.csv` columns follow spec section 6.4. `co2e_per_usd_m` means metric tons of CO2e avoided per USD 1M allocated. The current scaffold leaves all impact values blank; it must not be loaded as solver input until values have documented sources or explicit, reviewed team assumptions.
