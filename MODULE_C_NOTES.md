# Module C, View 3 and policy brief: handoff notes (Sam)

## Files

| File | What it is |
| --- | --- |
| `config/assumptions.csv` | 34 constants: `name, base, low, high, unit, source`. 14 cite a published source or the spec; 20 are marked `team assumption`. |
| `src/circular_matrix.py` | Module C: `load_assumptions`, `grid_tier`, `lifecycle_comparison`, `scenario_lifecycle`, `footprint_baseline` |
| `views/modality_view.py` | View 3: `render_modality_view(row, assumptions)` |
| `src/brief_exporter.py` | `brief_markdown(receipt, peers, circular, plan, assumptions)` |
| `tests/test_circular_matrix.py` | 16 tests: `python -m pytest tests -q` |
| `src/coverage_report.py` | Coverage report: `python src/coverage_report.py` (after `fetch_wb.py`). Writes `data/processed/coverage_report.csv` and `.md`, with a Nigeria section. |
| `config/nigeria_facts.csv` | 10 sourced Nigeria facts for the spotlight card (UNICEF, World Bank, MICS 2021, federal budget, UBEC) |

## Wiring into app.py

```python
from src.circular_matrix import load_assumptions, lifecycle_comparison
from views.modality_view import render_modality_view
from src.brief_exporter import brief_markdown

assumptions = load_assumptions()                 # config/assumptions.csv
circular = render_modality_view(row, assumptions) # View 3; returns the comparison dict
md = brief_markdown(receipt, peers, circular, plan, assumptions)
st.download_button("Download policy brief", md, f"eduyield_brief_{row['iso3']}.md")
```

Module A can call `footprint_baseline(row, assumptions)` for the receipt's footprint line.

## Contract note for the team

`lifecycle_comparison` follows the spec PDF section 12 signature `(row, assumptions, learners=100_000, horizon_years=5, sensitivity=0.0)` and returns all three scenarios, the ranking and `ranking_flips_at`. CONTRACT.md lists an older per-modality signature; that is available as `scenario_lifecycle(modality, num_learners, grid_tier, assumptions, horizon_years)`. Please update CONTRACT.md to match.

## Results to know before the pitch (100,000 learners, 5 years, base constants)

Updated 29 Nov evening: 6 of the most influential constants now have published sources (textbook cost, books per learner, book mass, tablet cost, solar hub cost, solar hub carbon). 14 team assumptions remain; none of them changes the headline below.

| Scenario (tier 1, e.g. Nigeria, Chad) | Cost | Paper (t) | E-waste (kg) | CO2e (t) |
| --- | --- | --- | --- | --- |
| Status-quo annual print | $8.0M | 600 | 0 | 803 |
| Naive 1-to-1 tablets | $52.3M | 0 | 142,857 | 23,439 |
| Grid-matched (durable print + solar hubs) | $8.3M | 160 | 62,500 | 964 |

- Naive tablets cost 6.5x print and emit 29x the CO2e. They are the worst option on cost, e-waste and carbon in every tier.
- Tier 1 grid-matched: same cost as print (+4%), 73% less paper, adds offline digital access; CO2e is 20% above print.
- That carbon ranking is close: grid-matched beats print if learners use more or heavier books (high end of the sourced ranges) or a hub serves 60 learners. Pitch line: "don't buy 1-to-1 tablets in low-grid countries; grid-matched gives digital access at print's cost and near print's carbon."
- Tiers 2 and 3: devices cost $30-32M per 100k learners, still well under naive tablets ($52M).
