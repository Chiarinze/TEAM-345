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

| Scenario (tier 1, e.g. Chad, Nigeria) | Cost | Paper (t) | E-waste (kg) | CO2e (t) |
| --- | --- | --- | --- | --- |
| Status-quo annual print | $8.0M | 700 | 0 | 937 |
| Naive 1-to-1 tablets | $52.3M | 0 | 142,857 | 23,439 |
| Grid-matched (durable print + solar hubs) | $8.3M | 187 | 62,500 | 1,250 |

- Naive tablets are worst on cost, e-waste and CO2e in every tier.
- In tier 1, grid-matched cuts paper by 73% and adds offline digital access for about the cost of annual print. Its CO2e is slightly above print because of the solar hubs' embodied carbon, and the ranking flips if hub embodied carbon is at its low end (250 kg) or all constants rise 15%. Say this honestly: the point is "don't buy 1-to-1 tablets in low-grid countries", not "grid-matched beats paper on carbon".
- The 20 team-assumption constants should be sourced or reviewed if time allows; hub cost, mass and embodied carbon matter most.
