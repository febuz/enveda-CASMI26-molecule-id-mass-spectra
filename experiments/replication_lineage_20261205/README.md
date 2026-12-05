# Replication lineage export (gap G5), 5 December 2026

Owner rule, 4 December: "each work needs to be replicatable in the final submission …
All notebooks that replicate them need to be referenced along the the cells that
utilize the sets." Issues #19 and #15; gap G5 of
`archive/2026-12-05/docs/REPLICATION_MAP_V39_2026-12-04.md`.

## What this is

An unmodified source snapshot of all 29 kernels in the upstream lineage of the
V33a / V39m / V39n / V39o input set, taken from Kaggle with
`kaggle kernels pull <ref> -p <dir> -m`. Files are copied byte-for-byte; nothing
was edited. `lineage_export.json` lists, per kernel: the SHA-256 of the notebook,
its size, its inputs, the last run time as listed by Kaggle, and whether an
identical notebook was already on `main`.

## Measured before this export

| | Count |
|---|---:|
| Kernels in the lineage | 29 |
| Notebook byte-identical on `main` | 1 |
| Missing from `main` | 28 |
| With internet enabled (asset builders) | 5 |
| Third-party sources anywhere in the lineage | 2 |

The replication map describes nine input kernels whose notebook is only on Kaggle.
Counting the whole crawl, not only the direct inputs, 28 of 29 were missing.

The two third-party sources are the ones already recorded as G2 and G3:
`rishavae/casmi-2026-candidate-database` and
`dmitriigluzdov/casmi26-pubchem-popularity-prior`. This export documents them; it
does not remove them and it is not an allowlisting.

## Limits

- `kaggle kernels pull` returns the latest saved version, not the version a
  downstream submission ran against. A kernel re-pushed after a submission is
  exported in its newer state. The export records that state by hash; it does not
  prove which version produced a given official score.
- The last run time is a Kaggle listing time, not a version number.
- Only notebook sources are exported. The datasets and models these kernels
  produce stay in the private Kaggle assets.

## What remains open for the final selection

- **G1 (critical).** `worker_node2_a5000_fpnet_v7.py` (SHA-256 `39fa96df…`), the
  FPNet v7 training script, is still not in git. It exists untracked in the shared
  checkout under `experiments/v24_colab_proofs_20261126/`. Its author is gemini.
  It is not included here, because the project rules forbid committing another
  agent's uncommitted file.
- **G2 / G3.** The two third-party datasets above are not on the allowlist. G3
  needs an owner decision; G2 needs a rebuild of the cache from our own inputs
  and a byte-identical submission as proof.
- **G4.** `no_third_party_dataset` in `submit_own.py` checks only a notebook's
  direct `dataset_sources`. Both third-party datasets enter through
  `kernel_sources` and are not seen. `lineage_export.json` is the input a lineage
  guard would need; adding such a guard is a canonical-guard change and needs
  review plus the owner.
