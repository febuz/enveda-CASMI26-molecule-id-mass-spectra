# C6 — DreaMS analog channel: pre-registration (Claude, 2026-12-04, before any D2 output; issue #15)

**Owner 04-12:** "also utilize dreams checkpoints". **Host (Marie Killian):** "DreaMS checkpoint ssl_model.ckpt is allowed."

**Scope.**
- Only `ssl_model.ckpt` (Zenodo 10997887, CC BY 4.0, sha256 `4b73da58…`) is used.
- `embedding_model.ckpt`, from the same record and DreaMS' similarity model, is **not** used. Its fine-tuning data has no host ruling.
- An SSL-only NO-GO therefore does **not** close C6.
- The fingerprint-head route is not repeated: Proof 1 scored 0.43 and DreaMS-B 0.468, against v7 0.737.

## D1 (Kaggle GPU, one run, `dreams_embed.py`)
- **What it makes:** emb256 (L2-normalised PCA-256 of the 1024-d precursor-token embedding) for all train rows, in train row order.
- **Precision:** fp16 autocast. Parity is checked in D2 stage 0.

## D2 (Colab CPU, `d2_analog_screen.py`)
- **Production code:** `numeric_contract.py` (identity, fp, spectral_matrix, neutral_mass) and the analog formula of `query_features.candidate_panel`.
- **Arms:** `cos` (production binned cosine), `dre` (DreaMS cosine), and `mix` = z(cos) + z(dre) within the candidate set.
- **Hiding:** on the metric key, so no alias leak.
  - class 2: the truth's metric key;
  - class 3: also every library metric key with Tanimoto ≥ 0.7.
- **Candidates:** COCONUT within ±30 ppm of the median neutral mass. Truth duplicates are merged on the metric key.
- **Metric:** analog-alone MRR@25, expected rank under ties.
- **Panels:**
  - TIMSDEV: manifest identities from enveda-np-examples, timsTOF spectra only.
  - NPDEV: 324 identities ∩ manifest.
  - POOL: their union, deduplicated by key.
  - Strata: non-MSG and MSG.

### Validity checks (any failure → the result is not interpreted)
- **Parity:** median cosine (fp32 CPU vs emb256) ≥ 0.99. If it fails, a fp32 v2 D1 kernel is a fix, not a duplicate (#1552).
- **Row alignment:** emb rows = train rows; library `row_id` ↔ train `inchikey14` on 2,000 sampled rows.

### GO gate (per arm `dre` and `mix`, against `cos`; paired bootstrap of 2,000 draws, 90%)
1. On POOL, class 2 and class 3 together: mean Δ ≥ +0.005 **and** lo90 > 0 in at least one class.
2. No class loses more than 0.01.
3. POOL non-MSG mean Δ ≥ 0.

- **Ties:** if both arms pass, `mix` wins, because it keeps the production signal.
- **No elimination baseline is needed:** no learned model embeds candidate structures. Candidates are scored only by Tanimoto to spectrum-retrieved neighbours.

## D3 route (fixed now, before D2)
- **The single LB probe adds the passing arm as a blend outside the rankers.**
  - The final score becomes fusion + 0.25·rrf(A_X), with X ∈ {dre, mix}, A_X computed exactly as in D2 at test time, and the test spectra embedded in the notebook from the same Zenodo checkpoint.
  - The ranker's `analog` feature stays the binned-cosine version, because the rankers were trained on its distribution.
  - Base: the best LB version at build time, with exactly one change.
  - LB window: base ± 0.010.
- **What D2 can and cannot tell us:** D2 measures analog-alone quality, not the blended fusion. A D2 GO is a necessary condition; the LB decides (plan, phase 2).
- **D2 NO-GO:** no LB slot.
