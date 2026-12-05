CASMI26: further improvement research, 17 November 2026
======================================================

The first priority is candidate coverage, followed by ranking added candidates.
The reused external panel contains 332 identities. The frozen catalogue covers
135, or 40.66%. The soft-specialist MRR is 0.296368. Since missing structures
score zero, overall MRR is coverage multiplied by conditional MRR when the
target is present. Here the latter is approximately 0.729. Adding candidates
can raise coverage while making ranking harder; neither factor can be ignored.
These are existing diagnostic results, not new independent confirmation.

New remote audit
-----------------

``develuse/casmi26-candidate-coverage-dilution-audit`` scans the already-attached
18,030,902-row PubChem/COCONUT catalogue using the observed precursor/adduct
neutral masses. The fixed tolerance is max(0.003 Da, 30 ppm), matching the
existing candidate window. Arrow batches and NumPy interval searches avoid an
all-queries-by-all-structures matrix. Labels are opened only after the filtered
candidate files and their hashes have been written.

The label-aware verifier canonicalizes raw-key matches to establish verified
coverage. Unresolved raw-key aliases remain unresolved; they are not declared
absent. The reported hit rate is a lower bound. Candidate counts refer to raw
catalogue rows before official metric deduplication. Verification time is not
an end-to-end model inference runtime. No new MRR is claimed by this audit.

Version 1 reached the end guard after the scan but failed because a transitive
Arrow operation imported pandas. Its failure and exact source are preserved.
The second source iteration uses Python -S with an allowlist of existing NumPy, Polars, Arrow and
RDKit packages, without pandas or network installation. Its completion status
and measurements belong in the separate versioned receipt.

Measured result: coverage and dilution
-------------------------------------

The isolated source iteration completed as Kaggle notebook version 3. Source
and runtime readbacks match SHA-256; its per-identity CSV is byte-identical to
the failed first iteration. All 332 query IDs are present.

===================== ============== ====================
Candidate catalogue   Verified hits  Coverage lower bound
===================== ============== ====================
Existing baseline     135 / 332       40.66%
Attached broad pool   190 / 332       57.23%
Union of both         201 / 332       60.54%
===================== ============== ====================

The union adds 66 verified identities, a 19.88 percentage-point gain in this
diagnostic. Eleven baseline hits are not verified in the broad pool, so replacing
the baseline catalogue would discard existing candidates. Preserve their union.
This is an availability improvement, not a measured ranking/leaderboard gain.

The broad raw candidate count per query has median 1,147.5, p90 6,312.4 and
maximum 12,000. Baseline median is 41 and maximum 732. Raw counts include
duplicates and must not be described as unique metric identities.

Mass-window generation took 83.23 seconds on Kaggle CPU; complete generation
plus label-aware verification took 296.79 seconds. Peak RSS was 425.83 MiB.
No pandas was imported and no GPU was used. This does not time the later
fingerprint/fragment features or model ranking.

Nine of 329 canonicalized SMILES selected through raw-key matches disagreed
with the corresponding verified query-alias metric keys. This targeted sample
is not an error-rate estimate for the full catalogue. It demonstrates why raw
InChIKey14 matches need the competition's tautomer normalization. All retained
query-label SMILES themselves re-canonicalized consistently in this audit.

Receipts: reports/progress_20261117/coverage_v2/candidate_coverage/
candidate_coverage_report.json and source_and_repeat_verification.json in the
parent evidence directory. Full filtered candidate files remain on Kaggle.

Measured result: fixed mass-window study
----------------------------------------

The separate CPU replay completed without pandas. It verified every filtered
input hash and reproduced the preceding 30-ppm coverage/counts. The grid was
fixed at 5, 10, 20 and 30 ppm, always retaining the 0.003-Da absolute floor.

========= =================== ================= ================
Tolerance Query-candidate rows Median raw window Verified union
========= =================== ================= ================
5 ppm     246,309             355.5             201 / 332
10 ppm    296,430             498.0             201 / 332
20 ppm    492,904             768.0             201 / 332
30 ppm    711,840             1,147.5           201 / 332
========= =================== ================= ================

At 5 ppm, query-candidate associations fall 65.40% while all 201 verified hits
are retained on this panel. These are scoring-work units, not distinct global
structures: overlapping query windows can use the same catalogue row. The
generation audit's 667,730 selected global rows therefore differs from 711,840
30-ppm query-candidate associations. No model inference speedup was measured.

A uniform-density calculation using each query's actual tolerance and the
absolute floor predicted 28.22% of 30-ppm rows remaining at 5 ppm. The measured
fraction was 34.60%. Chemical catalogues are not uniform in exact mass; the
simple theory overestimated the candidate-count reduction.

Five label-blind candidate-composition samples, each with 512 hashed SMILES,
contained 34--93 molecular formulae. Their dominant formula fractions ranged
from 17.58% to 48.05%. These were four hash-selected query windows and the
largest window, not an unbiased chemical population estimate. They show why
MIST's parent-formula input needs hypothesis generation and measured recall,
rather than assuming one formula from precursor mass. The true query formula
was not used to choose or construct these samples.

This study took 214.08 seconds on Kaggle CPU and peaked at 276.94 MiB RSS.
The benchmark construction had already required mass consistency within
max(0.003 Da, 10 ppm), favouring narrow tolerances. No production tolerance was
changed and no new MRR was measured. Confirm on independently selected source
instruments before applying the narrower filter. Receipts:
reports/progress_20261117/window_study_v1/window_study/window_study_report.json.

Ranked implementation work
--------------------------

1. Expand candidates while retaining an efficient mass index. Measure recall,
   unique metric identities per window, ranking MRR, runtime and peak memory
   together. Existing frozen weights provide an initial diagnostic; subsequent
   selection requires grouped development data and an untouched confirmation
   panel. Do not use this repeatedly observed external panel for selection.

2. Connect MIST to raw CASMI spectra with uncertain precursor formulae. The
   publisher requires a precursor formula and outputs 4,096-bit radius-2 Morgan
   fingerprints without chirality. Build candidate formula hypotheses from
   observed mass and candidate structures, assign compatible fragment formulae,
   and retain multiple plausible parent formulae. Never substitute the label
   formula in an evaluation. Existing cache inference is not this raw-input test.
   Source: https://github.com/coleygroup/MIST/blob/main/docs/data.md and
   https://github.com/coleygroup/MIST/blob/main/README.md .

3. Validate the compatible MSG GLACIER forward path before integrating it.
   The publisher documents an architecture mismatch with ordinary ms-pred
   JointModel, including different token-mapper widths. Use the MIST compatibility
   loader with strict state loading and its documented ms-pred revision. The
   existing checkpoint-format check does not prove spectral generation. Start
   with a few molecules, then a fixed candidate batch, CPU/T4 numerical parity
   and measured simulation throughput. The MSG route has an existing host
   permission record; NIST variants remain outside our approved model chain.
   Source: https://github.com/coleygroup/MIST/blob/main/docs/glacier.md .

4. Add frozen DreaMS embedding retrieval as a separate evidence channel. Our
   downloaded checkpoint is the 1,024-dimensional embedding model, not a ready
   spectrum-to-SMILES model. Build reference embeddings once, exclude evaluation
   metric identities, pool collision energies consistently and transfer analogue
   fingerprints or rerank reference structures. Use a fixed simple fusion first.
   Source: https://github.com/pluskal-lab/DreaMS and its pinned HF model metadata.

5. Allocate extra compute to uncertain retrievals. Retrieval confidence can
   trigger additional formula hypotheses or forward simulations. Calibrate on
   grouped development data and evaluate the budget/quality tradeoff. The CASMI
   metric does not reward abstention; keep valid ranked outputs for every query.
   The selective-prediction paper motivates confidence diagnostics, not a
   guaranteed MRR gain: https://arxiv.org/abs/2603.10950 .

6. Keep FRIGID as a later branch for structures absent from catalogues. Its
   pipeline conditions on fingerprints and chemical formulae, and uses forward
   models during refinement. Those dependencies need the same non-oracle
   inputs and permitted checkpoint lineage. The published de novo benchmark is
   not our catalogue-retrieval or CASMI leaderboard score.
   Source: https://arxiv.org/abs/2604.16648 .

7. Audit adduct, charge and instrument coverage before widening a neural model's
   domain. Current DreaMS support is positive [M+H]+ at precursor m/z <=1000.
   Existing fallback must remain for unsupported spectra. Add per-cohort recall
   and accuracy rather than silently treating unsupported spectra as negatives.

8. Keep Markov switching behind sequence eligibility checks. Earlier development
   data had no eligible ordered energy series for that test. Current soft-gating
   gains do not establish a Markov gain. A new experiment needs real within-
   molecule energy sequences and an appropriate grouped validation protocol.

9. Resolve the earlier library-feature train/serve asymmetry with a mixed-task
   diagnostic. Identity-excluded training cannot teach a direct-library positive
   case that is deliberately removed from its references. Compare a known-
   library, held-out-acquisition cohort with a separate identity-excluded cohort;
   preserve both results. Inspect feature importance and score direction before
   adding a learned gate. No new evidence in this research run resolves that
   existing finding.

Research exclusions and provenance
----------------------------------

SpecBridge's current arXiv entry is withdrawn following a preprocessing/evaluation
problem. Its advertised improvement is not used to select or justify our models.
Source: https://arxiv.org/abs/2601.17204 .

An open website or a PubChem atlas does not establish that simulated spectra
were generated by a permitted checkpoint. The ms-pred project offers separate
MassSpecGym and NIST models; retain the MSG lineage. Removing NIST compounds
from an atlas does not itself remove NIST training influence from a model.
Source: https://github.com/coleygroup/ms-pred .

Primary-source revisions and SHA-256 values are recorded in
reports/research/improvements_20261117/primary_sources.json. No weights or full
training datasets were downloaded onto the laptop. Current code remains private;
research runs do not automatically become production or official submissions.

Memory and compute calculations
-------------------------------

For the 17,595,828-row PubChem portion, dense float32 MIST fingerprints would occupy about
288.3 GB (268.5 GiB), before any model or metadata. Packed 4,096-bit fingerprints
would occupy 9.01 GB (8.39 GiB). Candidate mass filtering and bounded blocks are
therefore required. For 15,000 DreaMS reference spectra, 1,024 float32 embedding
values require 61.44 MB (58.59 MiB), excluding model/context memory.

For 400 queries and 100 candidates each, two forward-simulation energies require
80,000 simulations. A one-hour budget requires at least 22.23 simulations per
second end to end. That is a benchmark requirement, not measured GLACIER speed.
The nine-hour notebook limit also includes preprocessing and all other models.

Only measured paired MRR/top1 and stress comparisons can support promotion.
Neither the coverage audit nor a numerical hardware test establishes a new
RMSE reduction, gold probability or official leaderboard score.
