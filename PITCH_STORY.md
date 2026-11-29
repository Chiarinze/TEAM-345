# Pitch story and evidence sheet

## One-line story

EduYield turns a country's learning shortfall into a transparent budget signal, then compares income peers and grid-appropriate interventions so education teams can direct new spending toward learning, retention, and circular materials.

## Three-minute arc

1. **Make the gap visible.** Open a country receipt: LAYS, ERY, nominal primary + secondary public spend, and total Ghost Spend against the 625 learning benchmark. Show peer-avoidable Ghost Spend separately so the audience sees a comparator-based range rather than a claim of fraud or proven waste.
2. **Show where the gap appears.** Compare the country's out-of-fold ERY residual and primary-to-secondary gender cliffs with up to three same-income Positive Deviants. Point out that this is descriptive, not causal.
3. **Match the modality to the grid.** Compare print, one-to-one tablets, and the grid-matched option over five years; expose costs, paper, e-waste, CO2e, and sensitivity. Call rural electricity a proxy for school power access.
4. **Turn diagnosis into a plan.** Run the optimizer on the available discretionary budget. Show allocation, evidence tier, equity routing, guardrails, and projected outcomes from the solver coefficients; download the same outputs as the Markdown brief.

## Numbers to fill from real outputs only

Do not use `data/stub/eduyield_master_stub.csv`, hand-picked values, or unfilled coefficient placeholders in the deck. Record values with country, year, unit, source/provenance, and the function that produced them.

| Slide number | Value | Source field/output | Unit / caveat |
|---|---|---|---|
| Country receipt | ERY and leakage | `ghost_spend_receipt` | Unitless ratio; show LAYS/HCI year and tier |
| Country receipt | Eligible primary + secondary spend | `spend_usd` | Nominal USD; spending year; tertiary excluded |
| Country receipt | Total / peer-avoidable Ghost Spend | `ghost_spend_total_usd`, `ghost_spend_avoidable_usd` | Nominal USD; learning-shortfall index, not audited losses |
| Country receipt | Transition-gap spend exposure | `spend_lost_to_dropouts_est_usd` | Nominal USD; NER-based proxy, not actual dropout cost |
| Peer view | Three peers and ERY residuals | `match_peers` | Same income group; disclose widened band and country years |
| Modality | TCO, paper, e-waste, CO2e | `lifecycle_comparison` | Five years; list assumptions and sensitivity result |
| Optimizer | Allocation and impact outcomes | `optimize` | Per scenario and explicit evidence tiers; do not publish until all needed coefficients are sourced |

## Current evidence gate

The repository does not yet contain the normalized real source CSVs. The coefficient table is a scaffold because the spec gives evidence categories, not comparable per-dollar effects. Populate the deck only after the OWID/WB source pulls, Nigeria coverage check, coefficient/source review, and real-panel output are complete. Every number should be reproducible from the corresponding source year and function output.

## Provisional pitch figures from the spec audit

These are the figures stated in the 28 Nov 2026 draft specification, not re-computed results. Re-check them against the team's source CSVs before putting them in final slides. See the source PDF, sections 4 and 9.

| Candidate slide fact | Draft-spec value | Guardrail |
|---|---:|---|
| LAYS dataset | 637 rows, 173 countries, four years (2010, 2017, 2018, 2020) | Coverage and years are sparse; don't imply an annual panel |
| 2020 LAYS | Mean 7.81 years; SD 2.48 | Dataset statistic, not an estimate of spending efficiency |
| Lowest listed 2020 LAYS | Liberia 2.21; South Sudan 2.51; Mali 2.58; Niger 2.68; Chad 2.83 | Use as example values only after checking source version |
| Mozambique gender transition cliff | Female primary NER 88.8%, secondary 19.3%; listed cliff 69.4 pp | 2015–2019 source coverage; recompute from raw rates if used |
| Rwanda transition cliff | Female primary 95.1%, secondary 38.8%; implied 56.3 pp | Draft also lists LAYS 3.93; verify the year alignment |
| Chad secondary gender parity | GPI 0.48 | Clearly name the secondary-enrollment metric |
| Burundi gender gap | 63.1 pp cliff; GPI 1.29 with boys lagging | Demonstrates gaps can run either direction |
| Largest listed out-of-school counts | Ethiopia 10.30M; Indonesia 6.99M; Niger 3.62M; Mali 2.95M; Chad 2.51M (58.6% female) | Headcounts, not rates; latest observations 2015–2019 |
| Cross-file coverage | 94 sovereign countries across all four files after latest post-2010 alignment | Do not present as full-country coverage |
| Gender data coverage | 95 countries with both primary and secondary NER in 2015–2019 | Nigeria's starter-file gender series ends in 2009 and secondary is missing |

No nominal spend, dropout-exposure, or optimizer outcome figure is approved yet: real normalized inputs and sourced coefficient values are not in this repository. Don't substitute synthetic values or blank coefficient rows.
The preliminary pitch audit figures are transcribed from the draft PDF, sections 4 and 9: [EduYield v2 Project Description and Technical Specification](EduYield%20v2%20Project%20Description%20and%20Technical%20Specification.pdf). Re-check against the raw sources before finalizing slides.
