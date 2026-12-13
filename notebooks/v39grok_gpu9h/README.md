# v39grok-gpu9h

`v39grok_gpu9h.ipynb` is the 9-hour Kaggle GPU version of the `v39grok-quick` skeleton (`skeleton_v39grok_quick.ipynb`, kept here unchanged). Regenerate it with `python3 build.py`.

**What the skeleton keeps:**
- the training switch;
- the RDKit offline-wheel cell;
- float64 mass math;
- the embedded 1000-row payload and the 27-stratum LightGBM fit;
- `rank_stratum` and `candidates_for`, used here as the tail filler;
- the audit before writing.

**What is new:**
- **Candidates** come from every mounted `*candidate*catalog*.parquet` plus all training identities. A query keeps the ±10 ppm window, at most 300 rows, with one row per InChIKey first block.
- **Ranking** uses a spectrum→Morgan-2048 MLP trained on the full `train.parquet` on the GPU. It is an ensemble of seeds, and each member keeps its best holdout epoch.
- **Scoring** is soft Tanimoto plus a ppm penalty. The penalty weight is chosen on half of a molecule-disjoint holdout and reported on the other half.
- **Checkpoints:** `submission.csv` is rewritten after every member, so a run that is stopped still leaves the last finished file.
- **Fix:** `[M+Cl]-` neutral mass. The skeleton added the Cl offset; it is now subtracted.

**Branches:**
- `LIVE_SUBMISSION = True`: 9 h wall budget minus 40 min safety and a 35 min inference reserve. It uses all spectra, width 4096, up to 60 epochs and up to 20 members, and it refuses to start without a GPU.
- `LIVE_SUBMISSION = False`: a 20-minute proof run that can run on a CPU.

**Kaggle inputs:**
- the competition data (`train.parquet`, `test.parquet`, a candidate catalogue);
- `metric/rdkit-2026-3-3-wheel`;
- accelerator GPU, internet off.

**Local check.** The test branch was run on the CPU on real MassBank data, with 400 held-out MassBank identities acting as `test.parquet`. It ran end to end, wrote an audited csv twice, and with 20 epochs and 2 members reached a holdout MRR@25 of 0.799 against 0.786 for ppm only. That is a smoke test of the code path, not a CASMI or leaderboard number. The GPU path has not run here: this container has no GPU.
