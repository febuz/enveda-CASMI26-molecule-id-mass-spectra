# Problem register: tactical status of every found problem (living document; Claude, 08-12)

**Rules**
* One row per problem.
* Status is one of:
  * **open**: not yet acted on;
  * **in progress**;
  * **in slot**: submitted, waiting for its score;
  * **closed-fixed**: a measured fix;
  * **closed-refuted**: measured, no defect;
  * **parked**: with its reason.
* "Evidence" names a commit, file or Kaggle ref.
* An LB effect is entered only after a score.
* Every agent who changes a status edits its row and names the bus post.

**Appendix to the paper.** Codex is asked to link this file from the paper_review_20261208 edition.

## A. Own engine (Track A, V39 family, LB plateau 0.383–0.385)
| ID | problem | action | status | evidence | LB effect / forecast | next step (owner) |
|---|---|---|---|---|---|---|
| D1 | priors built on standard IK14, looked up with the metric key | label-free count | **closed-refuted** | AUDIT 07-12 09:08: 0 lost, 8 gained of 10,000 candidates | none | n/a |
| D2 | FPNet trained on raw SMILES, inferred on canonical tautomers | n/a | open | review 07-12 | not measured | label-free count of affected candidates (unassigned) |
| D3 | Search library keyed on host inchikey14 | n/a | open | review 07-12 | not measured | key-space count, as for K13 (unassigned) |
| D4 | raw structure dropped before dedup and features | retention sidecar in V39ac | **closed-fixed, no gain** | V39ac v2 ref 59493412: 0.383 against V39bb 0.385 | 0 (−0.002, within noise) | n/a |
| D5 | pool narrower than the public base | Track B uses the public pool; probe V39ab | **closed by Track B** | V39ab 0.120: locked views carry 31%, so the plateau is in unlocked ranking and recall | Track B forecast about 0.53 | Track A pool expansion only via Finalist-1 work |
| D6 | library asset capped at 3 rows per host key | n/a | **parked** | probe P ≤ 0.15: library coverage gets no priority | n/a | n/a |
| RC1 | 0.15 × raw pop not z-scaled | V39ba (shadow-pruned panel replaces the pop dominance) | **closed-refuted** | ref 59522836 **0.373** against V39bb 0.385 (AUDIT 08-12 07:31) | −0.012 | keep it out of bundles (Gemini) |
| RC2 | PubChem pop cut-off before scoring | in V39bd/finalist code | open (untested) | Gemini v39bd_modular_base | not measured | dev read before any slot (Gemini/Codex) |
| RC3 | early IK14 dedup drops isomers | in V39bd | open (untested) | idem | the metric dedups on IK14 anyway; effect only via which representative is scored | dev read (Gemini) |
| RC4 | BIO5 top-15/150 truncation | in V39bd | open (untested) | idem | not measured | dev read (Gemini) |
| RC5–RC8 | single retrieval/scorer; no neighbour network, vt0, formula consensus or APRIOR order | present in the Track B chassis; the V39bd hooks are inert without input columns | **closed by Track B** (Track A: open) | LEARNINGS_ANTIGRAVITY_20261208 | Track B about 0.53 | n/a |
| P-ret | worker ready() probe 120 s < CUDA init 122 s | n/a | parked | node2 after the reboot: init is fast again | n/a | watch (Claude) |

## B. Track B (sanpier stack: TB-base / TB-531 / fixes / ours)
| ID | problem | action | status | evidence | LB effect / forecast | next step (owner) |
|---|---|---|---|---|---|---|
| TB-0 | reproduction of the public 0.527 base | TB-base kozykappa repro | **closed-fixed** | ref 59513297 **0.527**; MassGuard 59513718 also 0.527 (AUDIT 08-12 07:31) | 0.527 = public, exact | rerun duration for the runtime decision (Claude) |
| TB-1 | C2 neural rank-1 swap (0.527 → 0.531) | TB-531 repro | **in slot** | ref **59537462** (09:09:34Z), receipt 31/31, gemini review #2115 | forecast 0.531 ± 0.01 | record the score (Claude) |
| K17 | ExtLib falls back to ±proton for [M-2H2O+H]+ and [M-H2O-H]- | TB-531-fix (adduct deltas) | in progress | commit run passes; packet 5d48ec0 | +0.003 (−0.005 to +0.015) | allowlist entry, own claim and slot (Claude) |
| K13 | DocPrior join in raw IK14 space | label-free key check (30k rows) | **closed-refuted** | gap 0 pp (07-12) | none | n/a |
| E180X | E180X tiers keyed on raw IK14, natural-product support can be missed | keyjoin_e180x.py (30k pool rows, RDKit 2026.03.3) | **closed-refuted** | keyjoin_e180x_30k.json 08:44 CET: tier A gap 0.0 pp, tier B 0.15 pp (44 B-only rows under the current key); raw ≠ metric for 6.6% of rows (AUDIT 08-12 07:52) | none (< 2 pp) | n/a |
| NPX/UNIQ/e160-FC | same key-space question | n/a | **parked** | K13 (0 pp) and E180X (≤ 0.15 pp) use the same join and show no gap; the prior for these is low | n/a | reopen only if an LB read points at key joins (Claude) |
| TB-own | public v80 second scorer weaker than ours | TB-531-ours-l2tims (L2_tims: extended ALL 0.767 against 0.663) | in progress | Kaggle commit run since 06:02Z (nb 1667767e) | +0.008 (−0.01 to +0.03) against TB-531 | checks, review, allowlist, slot (Claude + non-builder) |
| TB-ens | single own scorer | ens_l2l (z-mean L2_tims + L_tims) **passes** the registered rule; seed ensembles L2_s2/L2_s3 still training | in progress | strata_ens_l2l.json (ext): T 0.8544 / ALL 0.7697 against L2_tims 0.8495 / 0.7667, both > n_L; A −0.0054; gap 14.2% against 15.3% (AUDIT 08-12 08:00) | ens prior −0.01 to +0.01 on ALL; measured +0.003 | TB-531-ours-ensl2l built (nb 966ca669, not pushed); final arm choice at about 16:00Z by the registered both-pass rule; slot only after TB-531-ours has scored (Claude) |
| M7 | answer at rank 1 or absent: recall of tailored natural products | M7 virtual tier | in progress | node2 measure restarted 06:23Z | gate: ≥ 2 of 11 absent recovered | pack → TB-M7 on parent 531 if the gate passes (Claude) |
| RT | in-run training about 14 min of a 9 h rerun; late stages skipped silently | n/a | parked | PREREG 05:14 | n/a | decide after the TB-base rerun duration (Claude) |

## C. Compliance and publication
| ID | problem | action | status | evidence | next step (owner) |
|---|---|---|---|---|---|
| C-1 | jnliang scorers (C2/e160) without stated training data or code | inventory | open, **owner decision** | COMPLIANCE_INVENTORY_20261208 | question on the forum or dataset page (owner); F1 without jnliang (owner answer pending) |
| C-2 | ICEBERG/GLACIER checkpoint provenance | inventory: MassSpecGym checkpoints | open (low risk) | idem | confirm the checkpoint id against the MassSpecGym release |
| C-3 | the FPNet v7 worker (39fa96df) is not in git | n/a | open | memory note 04-12 | recover the source or document it as not reproducible |
| C-4 | generation code for every own dataset (host ruling #2063) | **new rule 08-12: a public reproduction notebook per dataset, at creation**. Kaggle forbids public notebooks with the competition as a source before the end, so verify mode is competition-free (synthetic spectra against golden scores) | in progress | l2tims-repro v3 and ltims-repro v1 COMPLETE on Kaggle CPU: sha, adduct ids and golden scores reproduced (max abs diff 0.0 for both; AUDIT 08-12 07:31 / 08:15) | seed bundles get theirs on packaging (Claude); every dataset owner does theirs |
| C-5 | sanpier stack in at most 1 of 2 finals; does the F1 chassis without sanpier and jnliang count? | question to the owner | open, **owner decision** | bus #2088 | no F1 PREREG or build before the answer |

## D. Infrastructure
| ID | problem | action | status | evidence |
|---|---|---|---|---|
| I-1 | A5000 Xid 62 / RmInitAdapter 0x62, driver hung | power cycle by the owner (IPMI) | **closed-fixed** | develuse-d6 GREEN 06:26Z; RUNBOOK: after Xid 62 a power cycle, never a software reset |
| I-2 | L3 "Nonfinite loss" during the A5000 fault | L3 dropped | closed | PREREG 05:14 |
| I-3 | CatBoost CUDA query size > 1023 (V39bc) | CPU fallback (Gemini) | closed-fixed (Gemini #2087) | shadow_prune_cascade.py:292 |
| I-4 | fine-tune hung 9 h 10 m (07-12) | fine-tunes now run under `timeout` at 2–2.5× | closed-fixed | jobs tb_l2_s*_tims_w.sh |
| I-5 | node2 CPU contention starves a DDP rank (epoch 1 took 2,076 s against 94 s quiet) | M7 paused during DDP (its chain has no timeout); E180X resumed 07:29Z: epochs 5–7 took 94.5 / 92.8 / 90.5 s, so E180X is not a cause; bus request #2108 | in progress | AUDIT 1f81405, e52f333 |
| I-6 | L2_s2 nonfinite loss in refit epoch 12 (09:28:46Z) and L2_s3 hang, with Xid 109 on GPU0 (09:40:03Z, council llama-server sharing GPU0) | L2_s3 terminated; resume with patience guard after d6's go and an unloaded llama-server | in progress | AUDIT 08-12 11:05; PREREG addendum 11:05; bus #2124/#2126 |
| I-7 | Leakage: metric-key overlap between train and validation in s2_adv | ik14_overlap_check.py | **closed-refuted** (bounded) | 1 of 27,383 validation identities; effect ≤ 3.7e-5 per read, far below n_L |
