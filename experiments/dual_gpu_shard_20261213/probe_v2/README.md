# Dual-T4 LPT-shard probe v2 (synthetisch, Kaggle T4x2, Internet uit)

Kernel: develuse/casmi26-t4x2-polars-probe-v2 (privé). Script: `probe_v2.py`. Rapport: `t4x2_probe_v2_report.json`.

## Resultaat (3 herhalingen, mediaan)
| | Waarde |
|---|---|
| Rijen / moleculen / features | 3.237.826 / 1.500 / 72 |
| A: 1 proces, 1 GPU (features + predict) | 14,24 s (features ~6,5-6,9 s, predict ~7,4 s) |
| E2: 2 persistente workers, LPT, cuda:0 + cuda:1 | 10,90 s wall |
| Versnelling E2 t.o.v. A | **1,31×** (excl. worker-startup 2,7 s) |
| Pariteit | exact in alle 3 runs (max afwijking 0,0) |
| LPT-onbalans | 0,0 % (1.618.913 rijen per shard) |

## Wat dit wel en niet aantoont
- Wel: de LPT-shard met persistente workers geeft exact dezelfde scores en is op synthetische data sneller.
- Niet: geen echte CASMI-data, geen CAS9/L2-model, geen RDKit-deel. De winst is 1,31×, niet de 1,94× uit het worksteal-rapport.
- Predict schaalt niet lineair: elke worker doet ~5,4 s op de helft van de rijen tegen 7,4 s voor alles in A.
- dask_cudf is NIET opgenomen: in probe v1 was de pariteit niet exact (top-1 54,7 %).

## Status
Draft. Opname in de v39d-serie is een eigenaarsbesluit en vereist een eigen run op echte invoer met een nieuwe sha.
