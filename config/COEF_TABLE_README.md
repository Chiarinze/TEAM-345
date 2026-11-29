# Coefficient Table Specification (Module D Optimizer)

This table defines the returns per **USD 1,000,000 allocated** across the 4 discretionary budget levers across three scenarios (`conservative`, `base`, `optimistic`).

### Columns
- `lever`: Integer lever identifier (1, 2, 3, 4).
- `lever_name`: Descriptive title of intervention.
- `scenario`: `conservative`, `base`, or `optimistic`.
- `retention_per_usd_m`: Additional learners retained through primary-to-secondary progression over 5 years per $1M spend.
- `lays_per_usd_m`: Learning-Adjusted Years of Schooling gained per $1M spend.
- `co2e_per_usd_m`: Metric tons of CO2 equivalent emissions avoided over 5 years per $1M spend.
- `w1, w2, w3`: Diminishing return weight multipliers applied to Tranche 1 (first 40% of lever capacity), Tranche 2 (next 35%), and Tranche 3 (final 25%). Set to `1.00, 0.70, 0.40` satisfying $w_1 > w_2 > w_3 > 0$.
- `unit_cost_basis`: Unit cost per learner/cohort assumed in the literature.
- `evidence_tier`:
  - `GEEAP-anchored`: Directly grounded in Global Education Evidence Advisory Panel (2020, 2023) "Smart Buys" reviews.
  - `GEEAP-adjacent`: Infrastructure/hardware interventions evaluated in low-grid educational trials.
  - `assumption`: Explicit team assumption for sustainability curriculum (no direct randomized controlled trial equivalent in GEEAP).
- `source_note`: Specific citation or modeling justification.

### Rules for Optimizer (Module D)
1. **Lever 2 Bundling**: Lever 2 cannot exceed $0.5 \times$ Lever 1 allocation.
2. **Equity Floor**: When $|GPI - 1| > 0.05$, Lever 3 must receive at least 25% of total budget and be directed towards the disadvantaged gender cohort.
3. **No Digital Procurement in Low Grids**: In Grid Tiers 1 and 2, one-to-one device procurement is excluded.
