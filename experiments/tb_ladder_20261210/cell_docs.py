"""Per-cell explanations for the TB-ladder notebooks (Claude lane2, 10-12-2026; owner: explain at every cell what it is
for and whether it is data preparation or ranker methodology). Keyed by cell id; cells without an id by '^' + the start
of their source. Written from each cell's code and header comments. instrument.py puts them in a markdown cell before
the cell."""
F = 'Illustration only (drawn when `SHOW`); it does not change submission.csv.'
D = lambda title, cat, text: {'title': title, 'cat': cat, 'text': text}

DOCS = {
    '__timer__': "**T · Cell timer** · *infrastructure (measurement only)*\n\nTimes every following cell: wall time, CPU time, "
                 "CPU time of the stage subprocesses, and the running total against Kaggle's 9 h GPU limit. The rows are written to "
                 "`cell_timing.json`. It changes no data and no ranking. A commit run scores the 12 visible molecules; the hidden "
                 "rerun scores about 400.",
    '__summary__': "**S · Timing summary** · *infrastructure (measurement only)*\n\nThe slowest cells with their share of the "
                   "total, the headroom to 9 h, and the pipeline's own stage times (`STAGES`).",
    'cfb27552': D('Configuration', 'setup',
                  "**Purpose:** switches and constants for the whole run: which answer variant is submitted (`VARIANT`), the "
                  "parity rollbacks, the external-library tier threshold and the on/off flags of the late stages. "
                  "**In → out:** nothing → global settings. **Knobs:** the variables in this cell, for example `VARIANT`, "
                  "`EXTLIB_TIER2_TAU` and `RUN_FR325_AFTER_P5`."),
    'a82668e3': D('Session: paths, run mode, display helpers', 'setup',
                  "**Purpose:** sets the input and output paths and detects commit run versus hidden rerun (`IS_RERUN`) and the "
                  "GPU. Defines the table and figure helpers that later cells use. **In → out:** Kaggle environment → globals."),
    '6fa052e1': D('Figure 1: what a move is worth, toy rank fusion', 'figure only', F),
    'cd33fea2': D('Figure 2: the visible test file at a glance', 'figure only', F),
    '9f48b4e6': D('Figure 3: pipeline architecture map', 'figure only', F),
    'c802e720': D('Pinned sources', 'data preparation (code)',
                  "**Purpose:** defines `MODULES` and `FROZEN_B64`, both sha-pinned. `MODULES` holds the six helper modules of "
                  "the public 0.466 notebooks plus `consensus.py` and `outsiders.py`. `FROZEN_B64` is the public 0.465 pipeline "
                  "notebook, byte for byte. Nothing is written yet: `materialise_sources()` in K9 does that. Kept as one cell."),
    '1926f3fb': D('Stage machinery (definitions)', 'infrastructure',
                  "**Purpose:** defines the stage functions. K9 calls them; nothing is computed here.\n"
                  "* `run_stage` runs one stage as a subprocess, keeps its log and records its time in `STAGES`.\n"
                  "* `run_public_pipeline` runs the six public stages.\n"
                  "* `score_final_lists` and `score_outside_candidates` are the neural scorers.\n"
                  "* Also `materialise_sources`, `build_consensus` and `choose_and_submit`."),
    '55ad3d85': D('Fragment re-scorer modules', 'ranker methodology (code)',
                  "**Purpose:** writes two sha-checked modules. `frag_rescore.py` is an untrained MetFrag-lite score: how much "
                  "MS/MS intensity a candidate's ≤2-bond fragments explain. `parallax_physical.py` is the physical re-rank "
                  "applied two cells later. **In → out:** embedded source → two .py files."),
    'tb-own-bundle': D('Own scorer arm(s) (Track B)', 'ranker methodology (scoring)',
                       "**Purpose:** loads our own scorer arm(s) from the `develuse/casmi26-tb-scorer-*` datasets, with sha and "
                       "adduct ids checked. They take the second scorer slot that the public v80 model has in the base notebook. "
                       "With more than one arm, it also defines the per-molecule z-mean that combines them. "
                       "**In → out:** scorer datasets → `OURS_BUNDLE`, `_tb_seed_zmean`."),
    'c3e82948': D('K9 driver', 'data preparation + ranker methodology',
                  "**Purpose:** the main run, in six timed parts:\n"
                  "1. sources and model bundles;\n"
                  "2. the public six-stage pipeline: candidate pools, features, library match and base ranking;\n"
                  "3. the public neural scorer on the final lists;\n"
                  "4. our scorer arm(s) and the stage-2 fusion 0.5·z(public) + 0.5·z(ours);\n"
                  "5. outside candidates, scored and fused the same way;\n"
                  "6. consensus, variant choice and `submission.csv`.\n\n"
                  "**Time:** the pipeline prints each stage, and the summary lists `STAGES`."),
    'dd805858': D('Parallax physical re-rank', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** checks that the variant files exist and applies the fragment-physics re-rank "
                  "(`parallax_physical.apply`). Then it validates `submission.csv`: ids, and 1 to 25 SMILES per molecule. "
                  "**In → out:** submission.csv → submission.csv."),
    '644d4fc1': D('Provenance-aware re-ranker module', 'ranker methodology (code)',
                  "**Purpose:** writes the public provenance-aware re-ranker (`parallax_public_provenance.py`), sha-checked. "
                  "The next cell runs it."),
    '9388988b': D('Provenance-aware re-rank', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** runs the provenance-aware re-ranker on `submission.csv`, then validates the result: columns, "
                  "ids, and 1 to 25 unique SMILES."),
    '3d46a71b': D('Stages 5-6: timsTOF mass prior, DocPrior, IK14 dedup', 'ranker methodology (prior + re-rank)',
                  "**Purpose:** merges the v8 timsTOF mass prior, Variant M, DocPrior and the population prior. Then it "
                  "de-duplicates on InChIKey-14 and applies the v8 mass rank-1 rule. Each try-block is timed as its own part. "
                  "**In → out:** submission.csv + priors → submission.csv."),
    'd1ff3fc8': D('Omni-adduct N-1c network re-rank', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** a within-test molecular network: test molecules with analogous spectra support each other's "
                  "candidates. A timsTOF mass guard is applied. **Knob:** `N1C_LAM` (0.35)."),
    'cbc6314a': D('Stage 6c N-1c D-L1 (train anchors)', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** a network re-rank of ranks 2-25; rank 1 is locked. It uses train.parquet spectra as anchors, "
                  "an edit-mass plausibility check and a 2-step graph. It has its own time and memory checks."),
    'd87e690b': D('Stage 6c dual-mode neutral-mass sync', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** aligns ranks 2-25 on the consensus neutral mass across adduct modes; rank 1 is protected. "
                  "**Knob:** `DUAL_MODE_MAX_PPM` (3.0)."),
    '3f782d85': D('Stage 7: external spectral library promotion', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** promotes candidates with an adduct-aware external library match (ExtLib2, τ 0.78, K 3). It "
                  "adds flash spectral entropy (CES-FSE) and tautomer-aggregated voting (TAP-SV)."),
    '0f6d2c0a': D('Stage 7b P5 tail recall expansion', 'ranker methodology (candidate generation)',
                  "**Purpose:** fills ranks 3-25 with transformable-first candidates from engine 1; ranks 1-2 are locked."),
    '7847b3ca': D('Stage 7b FR 3-25 fragment-graph re-ranker', 'ranker methodology (scoring)',
                  "**Purpose:** a learned fragment-graph model re-scores ranks 3-25 and blends the result with the current "
                  "order. Ranks 1-2 are locked."),
    'cf6e51c3': D('Stage 8a APRIOR adduct-pattern prior', 'ranker methodology (prior)',
                  "**Purpose:** an empirical prior on which adducts a structure shows, learned from the train data; it "
                  "re-ranks 2-25. **Time:** skips itself once the session budget `_AP_SESSION_S` (counted from `NB_T0`) is "
                  "spent."),
    'ba92f3e8': D('Stage 8b UNIQ structure uniqueness', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** one structure should not be the top answer for many test molecules. Conflicts are resolved "
                  "with spectral and fingerprint evidence. **Time:** session budget `_UNIQ_SESSION_S`."),
    'bbc3ee37': D('Stage 8c NPX natural-product likeness', 'ranker methodology (prior)',
                  "**Purpose:** a learned natural-product versus synthetic score reorders the lists. "
                  "**Time:** session budget `_NPX_SESSION_S`."),
    '744d0d55': D('NPF natural-product family prior', 'ranker methodology (prior)',
                  "**Purpose:** estimates which biosynthetic families the test's natural products come from and re-ranks 2-25 "
                  "accordingly. **Time:** skips after 8.7 h of session time."),
    '392bcfa1': D('Stage 8d E180X synthetic-library demotion', 'ranker methodology (prior)',
                  "**Purpose:** demotes candidates that occur only in synthetic libraries. **Time:** session budget "
                  "`_EX_SESSION_S`."),
    '8b93e4db': D('Layer report', 'figure only', "What each layer changed in this run, read from the stage files. " + F),
    '82efecd4': D('Figures 4-6: run timeline, diagnostics, one molecule', 'figure only', F),
    '20a4dc7e': D('Figure 7: tautomer multiplicity bias (simulation)', 'figure only', F),
    'c348bef1': D('Figure 8: rank-1 margin gating (simulation)', 'figure only', F),
    'cd954d14': D('Figure 9: N-1c network simulation', 'figure only', F),
    '02a202b3': D('Figure 10: ExtLib overlay simulation', 'figure only', F),
    "^# Files published in the exact scored notebook": D('Analog-channel input files', 'data preparation (code)',
                  "**Purpose:** writes the analog channel's code and data files, sha-checked, to "
                  "`_v66ag_public_analog_input`. Kept as one cell."),
    '2af1d661': D('Analog channel', 'ranker methodology (candidate generation + scoring)',
                  "**Purpose:** for molecules whose answer is not in PubChem, it generates analogs of mass-shifted spectral "
                  "neighbours (hydroxylation, methylation, glycosylation and others). It ranks them with LightGBM and inserts the "
                  "best. **Knob:** `SUPPORT_ON`."),
    'tb-vt-keep-v80': D('VT keeps the public v80 scorer (Track B)', 'ranker methodology (scoring configuration)',
                        "**Purpose:** sets `OURS_BUNDLE` back to the public v80 bundle for the VT stage, exactly as in the base "
                        "notebook."),
    'b0eaed96': D('Virtual natural-product tier (VT)', 'ranker methodology (candidate generation + scoring)',
                  "**Purpose:** takes every one-step derivative of the candidate-pool structures (the vt0 tier). Each is scored "
                  "by fingerprint fit, a route prior and three neural scorers. The best one goes into the list, at most one per "
                  "list, at ranks 3-8. **Time:** capped by `VT_CFG['BUDGET_S']` (6000 s). "
                  "**In → out:** submission.csv + tier files → submission.csv."),
    '479e6fd5': D('VT × analog agreement', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** promotes a derivative when the VT tier and the analog channel agree on it. "
                  "**Knobs:** `AGREE_ON`, `AGREE_VARIANTS`."),
    "^# ours: snapshot of the answer lists": D('Snapshot before the overlays', 'infrastructure',
                  "Copies submission.csv to `submission_pre_overlay.csv` for the STRAT cell."),
    "^# Cell 36: e160_0524_strat": D('e160 late overlays (0.524)', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** the exact 0.524 late stages: formula-consensus overlay, analog rank-2 insert, ICE+GL isomer "
                  "fusion, H1N1 keep-1 and the 2-seed V11."),
    "^# ===== Ours: the weak group": D('Weak-group helper', 'ranker methodology (definitions)',
                  "Defines `_weak_group`: lists with no library match ≥ 0.825 where the external library left rank 1 alone "
                  "(positive spectra)."),
    "^# ===== Ours (STRAT)": D('STRAT: late stages by molecule group', 'ranker methodology (fusion / re-rank)',
                  "**Purpose:** applies the late overlays only to the molecule group they can help (answer at ranks 2-4). Every "
                  "other list keeps its snapshot. **Knob:** `STRAT_ON`."),
    "^# ===== ours (7 Dec, real attempt": D('Neural rank-1 swap (0.531)', 'ranker methodology (scoring)',
                  "**Purpose:** on lists where the neural scorers agree on a challenger, the challenger takes rank 1 and the old "
                  "leader rank 2. Every other list stays unchanged. On any error or time guard, submission.csv stays as it was."),
    "^import csv as _v66ag_csv": D('Output proof', 'guard / audit',
                  "Checks submission.csv (ids, at most 25 SMILES) and the analog output, and writes `000-v66ag-proof.json`."),
    'tb-stage-receipts': D('Stage receipts (Track B)', 'guard / audit',
                           "Read-only. Lists which late stages left their files, with sizes, times and status fields."),
    'tb-audit-writer': D('Audit writer (Track B)', 'guard / audit',
                         "Writes the guard files `submission_audit.json`, `molecule_detail.jsonl` and "
                         "`source_policy_report.json` from what the run left behind. It never writes submission.csv."),
}
CLEANUP_MD = ("**Z · Output cleanup** · *guard / audit*\n\nRemoves every output file except the guard files and "
              "`cell_timing.json`, so the guard can list the output in one page.")
