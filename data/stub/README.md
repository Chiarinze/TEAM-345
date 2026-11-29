# Synthetic Stub Data (Frozen Contract)

`eduyield_master_stub.csv` and `eduyield_scored_stub.csv` (and their `.parquet` counterparts) contain synthetic values for contract, UI, and test development across all 93 base columns and 103 scored columns.

### Files Available:
- `eduyield_master_stub.csv` / `.parquet`: Conforms exactly to `MASTER_PANEL_COLUMNS` from `CONTRACT.md`. Contains 16 synthetic sovereign countries across Low, Lower-Middle, and Upper-Middle income groups and Grid Tiers 1, 2, and 3.
- `eduyield_scored_stub.csv` / `.parquet`: Output of `score_countries(master_stub)`, adding:
  - `ery_expected`
  - `ery_resid`
  - `deviant_status` (`positive`, `within_noise`, `under_yielding`)
  - `peer1_iso3`, `peer2_iso3`, `peer3_iso3`
  - `ery_peer_median`
  - `band_widened`
  - `ghost_spend_avoidable_nominal_usd`

### Guardrail:
Never use these files for actual pitch slides, policy numbers, or public claims. They are solely for UI scaffolding and optimizer testing while real World Bank and UNESCO data ingestion is completed.
