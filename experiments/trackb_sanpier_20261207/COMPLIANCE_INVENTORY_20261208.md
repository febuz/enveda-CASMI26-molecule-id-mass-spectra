# Track B input compliance inventory, 8 December 2026 (Claude; improvement plan priority 6)

**What was checked.** Host ruling relayed on bus #2063:
* the NIST ban covers checkpoints and intermediate tables;
* the original training or generation code, and permissible data, must be provided ("within a reasonable delta").

**Source.** The public Kaggle dataset metadata of all 23 dataset inputs of TB-531 (`kaggle datasets metadata`, one request
each, 05:40 UTC). The descriptions were searched for NIST, the training data and the code. **These are the publishers' own
statements. Nothing here has been verified by retraining.** The final decision is the owner's.

| input | used in | training data / content (per description) | code | risk |
|---|---|---|---|---|
| ahmedberatozer/casmi26-iceberg | ICE forward model (isomer re-scorer) | ICEBERG 2.1, **MassSpecGym msg_all checkpoint** (MassSpecGym = public MoNA/MassBank/GNPS, no NIST) | ms-pred (MIT) | low; confirm the checkpoint id matches the MassSpecGym release |
| ahmedberatozer/casmi26-glacier | GL forward model | GLACIER, **MassSpecGym checkpoint** | ms-pred (MIT) | low; same check |
| ishankarnick/casmi-scorer-x1full | VT scorer (0.375) | competition train.parquet only | bgunshui public training notebook | low |
| bgunshui/casmi26-scorer-v2-model | VT scorer (0.125) | empty description | training notebook bgunshui/casmi26-scorer-train-public (cited by x1full) | medium: data not stated on the dataset |
| popwenman/casmi26-scorer-train-v80 (kernel) | Stage-2 second scorer (replaced in TB-ours), VT | kernel output; the kernel is the training code | yes | low |
| sanpier/casmi-spectrum-model-v1 | Stage-2 anchor scorer | ships train.py, prepare.py, data_audit.json, split manifest | yes | low |
| **jnliang/casmi26-scorer-v7-crossphys, v7-xinst, v9-fwdfrag, v10-fwdfrag, v11-isomercross** | e160 neural scores; **C2 (V10, V9, CrossPhys, V11)** | **empty descriptions, CC0** | **none stated** | **high: no stated training data or code** |
| ishankarnick/casmi26-vt0, vtlp, vtpid | virtual tier | "built from the pool only, no NIST data" | last cell of the author's notebooks | low |
| taeyangg4/casmi26-extlib-gnps-full | ExtLib | GNPS + MassBank; 117 GNPS-NIST14-MATCHES rows | stated | low: the kernel excludes those 117 rows (rule 750330, `excluded_rows=117` in the log) |
| taeyangg4/casmi26-fr3to25-clean | FR 3-25 reranker | described | stated | low |
| samartalwar/…-massbankharmonized | ExtLib source B | MassBank | stated | low |
| dmitriigluzdov/* (4 sets) | pool, priors, NP table, FPNet | long descriptions with build code | stated | low to medium: check the FPNet training data line |
| sanpier/catalogue-experiment-saner | catalogue | described | stated | low |
| metric/rdkit-2026-3-3-wheel | metric RDKit | tool | n/a | none |
| develuse/casmi26-tb-scorer-l2tims (own) | TB-531-ours second scorer (l2tims); ens_l2l member | competition train.parquet only (sanpier-kit model code, Apache-2.0; adv adduct vocabulary; timsTOF fine-tune) | public reproduction notebook develuse/casmi26-tb-scorer-l2tims-repro (golden check passes on Kaggle CPU, max abs diff 0.0); tb_scorer.pt sha256 9152c7519318d3b5… | low |
| develuse/casmi26-tb-scorer-ltims (own) | TB-531-ours second scorer; ens_l2l member | competition train.parquet only (sanpier-kit model code, Apache-2.0; adv adduct vocabulary; timsTOF fine-tune) | public reproduction notebook develuse/casmi26-tb-scorer-ltims-repro (golden check passes on Kaggle CPU, max abs diff 0.0); tb_scorer.pt sha256 7c0ab5a7ac3fab06… | low |

Own datasets (rows added 08-12 11:10 UTC, Alexander council review point 1). The guard treats develuse/* inputs as own (`third` excludes them in submit_own.py); every kernel that uses them carries a source_registry entry. Kaggle dataset versions are recorded with the reproduction notebooks.

## Consequences
1. **ICEBERG/GLACIER are probably not NIST-trained** (MassSpecGym checkpoints). The earlier worry in bus #2063 is likely
   unfounded for these two. Remaining step: confirm the exact checkpoint against the MassSpecGym release.
2. **The jnliang scorers are the open risk.** C2 (the step from 0.527 to 0.531) and the e160 neural scores depend on them.
   If they cannot be documented, a compliant Track B final needs them removed or replaced, for example with our own
   L2_tims family, and that variant measured in its own slot.
3. **Our own scorers** (L_tims, L2_tims, the planned L2_s2) are trained on competition data only, with code in this
   directory. They are the compliant replacement path for the neural slots.

## Next steps (owner decision)
* Ask on the forum or the dataset pages for the jnliang scorers' training code and data. Forum posts are the owner's.
* Prepare a TB variant without the jnliang scorers, so its cost can be measured if needed. It would not be pushed without
  an addendum.
