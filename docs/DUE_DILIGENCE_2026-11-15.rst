Due diligence report: model, evidence and improvement space
==========================================================

Review date: 15 November 2026, ~13:40 UTC. Reviewer scope: independent audit of
the submitted model, its validation evidence, the code path that produced
``submission.csv``, competition standing, and compliance. Every claim below is
tied to a file in this repository or a fetched Kaggle artifact. No claim about
hidden-test labels is made anywhere.

Verified current state
----------------------

=========================  ====================================================
Item                       Evidence
=========================  ====================================================
Official submission        ref 58383900, 2026-11-15 12:19:07 UTC, status
                           ``PENDING`` (not yet scored). 4 of 5 daily
                           submissions remaining.
                           ``reports/official_submission/request_receipt.json``
Submitted model            Frozen 25% analogue retrieval + 75% fragment
                           LambdaRank, RRF fusion. Model/selection/assets
                           SHA-pinned. Offline Kaggle CPU kernel v1.
                           ``reports/official_submission/execution/submission_audit.json``
Test set processed         400 molecules / 1,213 spectra in 1,657 s
                           (~28 min; budget 8 h work + 1 h reserve).
                           Candidates per molecule: median 253, min 5,
                           max 952. All asserts passed.
Internal quality audit     MRR@25 0.60932 on 120 fresh identities
                           (CI 0.543–0.676); top-1 45.8%, top-5 80.0%,
                           top-25 95.0%. Dev-only selection; audit frozen
                           before evaluation. Natural products 0.496 vs
                           synthetics 0.722.
                           ``reports/kaggle_ablation_v1/fragment_ablation/metrics.json``
Leaderboard (05:28 UTC)    5,299 ranked teams. Top 0.549; #20 ≈ 0.500
                           (gold), #264 ≈ 0.488 (silver), #529 ≈ 0.487
                           (bronze). Large tie clusters at 0.487–0.504.
                           ``reports/medal_targets.json``
Reference library          ~120k spectra (one per identity+polarity from
                           competition training; source/energy priority).
Candidate catalog          Competition training structures (275,810 raw
                           keys) + COCONUT 2026-11 (479,689). PubChem
                           17.6M raw rows staged on Kaggle, retrieval-only
                           functional test so far.
Approved external models   DreaMS (offline functional pass), MIST MSG
                           (offline functional pass), GLACIER (checkpoint
                           format check only), FRIGID (approved, untested).
                           None integrated in the submitted ensemble.
Independent benchmark      MassBank 2026.11: 948 measured MS/MS / 332
                           identities frozen (targets NOT inserted into
                           the catalog); full-acquisition variant 4,686
                           spectra / 332 identities, COMPLETE.
External evaluation        **Kernel ERROR** — see finding M1.
Kaggle GPU quota           6 h/week, 0 s used. TPU 20 h/week.
                           ``reports/account_quota.json``
=========================  ====================================================

Discovered mistakes and defects
-------------------------------

Severity legend: **S1** = blocks evidence or risks a wrong submission,
**S2** = quality/coverage risk worth fixing before more experiments,
**S3** = hygiene/nit.

**M1 (S1) External frozen evaluation crashed — non-idempotent tautomer
canonicalization.**
``casmi26-external-frozen-evaluation`` v1 failed after 533 s at
``pipeline.py:268``: ``assert len({identity(s)[0] for s in guesses})==len(guesses)``.
Mechanism: ``canonical_candidates`` deduplicates candidates by the *first-pass*
identity key computed from raw catalog SMILES; the final assert recomputes
``identity`` on the *already-canonical* SMILES. RDKit's
``TautomerEnumerator`` canonicalization is not fully convergent for all
structures, so two catalog entries with distinct first-pass keys can collapse
to the same key on the second pass → AssertionError → the whole kernel dies.
A 12-molecule local spot-check did not reproduce it; the trigger is some
specific candidate(s) inside one MassBank query's mass window (catalog has
755k raw structures). Evidence:
``reports/external_evaluation_error/casmi26-external-frozen-evaluation.log``.
Impact: no external generalization number exists yet; the official submission
is NOT affected (its kernel passed the same assert on the real test).
Recommended fix: deduplicate on recomputed keys at guess time (iterate ordered
guesses, keep first occurrence per recomputed key, fill to 25), and replace
assert-crash with continue-and-log. Then rerun the kernel unchanged otherwise.

**M2 (S1) The 0.609 audit MRR structurally overstates expected leaderboard
score.** The audit protocol guarantees the target structure is in the catalog
(candidate recall = 100% by construction) and excludes the 276 evaluation
identities from the reference library. The real test's catalog coverage is
unknown; every molecule whose structure is absent from
training ∪ COCONUT scores ~0 regardless of ranker quality. Natural-product
MRR (0.496) is the closest analogue to Enveda's likely test mix, and it is
materially below the headline 0.609. Consequence: treat 0.609 as an upper
bound on in-catalog performance, not a leaderboard forecast. The pending
official score is the first real calibration point; use it, but do not tune
against the public split (see W7).

**M3 (S2) Hard timeout kills the whole run.** ``predict``/``run`` raise
``TimeoutError`` when the budget is exceeded instead of emitting best-so-far
rankings. Harmless for the current 400-molecule test (1,657 s ≪ 8 h), but any
future variant that expands the catalog (PubChem) or adds GLACIER forward
scoring per candidate can approach the budget; the failure mode should be
"degrade to analogue-only for remaining molecules", never "produce nothing".

**M4 (S2) Records drift between reality and VERSIONS.** The
``2026-11-15.fragment.submission.v1`` entry still says
``kaggle_tested: false`` / ``official_submission_requested: false`` although
the kernel completed and submission ref 58383900 exists; the final
``external.massbank.library.v1`` entry (12:28 UTC) was never committed or
pushed; ``experiment_records.json`` (3 entries) and ``VERSIONS.json``
(10 entries) duplicate roles and can diverge. Pick VERSIONS.json as the
single source of truth, have ``submit_official.py`` update it from the
receipt, and delete or regenerate the other.

**M5 (S2) The training data is heavily MassBank-derived — and that cuts both
ways.** Benchmark curation found 89,798 of 144,692 scanned MassBank records
overlapping competition training identities
(``benchmark_report.json`` → ``rejection_counts.raw_training_identity_overlap``).
Implications: (a) adding MassBank spectra as *reference library* would mostly
duplicate what the training library already contains; (b) the *hidden test*
may also contain compounds that exist in public MassBank/GNPS — if a test
spectrum's compound is public, exact/near-exact library retrieval against
allowed open sources is legitimate identification, not cheating (host permits
open noncommercial sources; NIST prohibited). No one has checked this yet.
Run the 400 test queries against a MassBank/GNPS reference matrix and count
cosine ≥ 0.99 hits; per-record licences must be retained (42,057 records were
licence-excluded during curation — reuse that filter).

**M6 (S2) None of the approved pretrained models is in the quality path.**
DreaMS, MIST, GLACIER each passed only functional tests. They are the three
largest untapped quality levers (see roadmap R2–R4), and the Kaggle GPU quota
(6 h/week, unused) plus Colab are available for exactly this.

**M7 (S3) Train/serve asymmetry of the ``library`` feature.** Ranker training
pairs and the audit were produced with the evaluated identities excluded from
the reference library, so ``library`` ≈ 0 for positives. At real inference the
test identities may or may not have spectra in the training library (host
split unknown). If they do, the LightGBM has never seen a large ``library``
value for a positive and may under-rank legitimate self-hits. Diagnose from
``inference_features.parquet`` on Kaggle: distribution of ``library`` for
top-guessed candidates.

**M8 (S3) Minor code hygiene.** (a) Stray 73-byte
``enveda-CASMI26-molecule-id-mass-spectra.zip.kaggle-partial`` committed to
GitHub — clutter from an interrupted download, remove. (b)
``reports/external_evaluation_error/`` matches the ``reports/*`` gitignore
rule, so the M1 error evidence would not reach GitHub; an explicit exception
is needed. (c) ``train_neural`` splits identities on ``sha256[:8]`` while
``select_ranker`` folds on ``sha256[8:16]`` — internally consistent but
confusing to document. (d) fragment features silently skip charge ≠ 1
spectra and unparsable adducts (queries then fall back to ±50 catalog rows
around the median mass — ``mass_fallback`` is logged in
``analogue_diagnostics/inference_audit.json`` but not surfaced in the final
submission audit). (e) BiLSTM/H2O/Synapse branches are dead code until
validated.

What is *not* wrong (checked)
-----------------------------

* **Compliance / no cheating.** Inference reads only test inputs; no test
  labels anywhere; validation identities excluded from references during
  measurement; selection on development OOF only with a frozen, single-shot
  audit; external data restricted to host-approved sources with pinned
  revisions and hashes; NIST explicitly absent; simulated MS1 kept separate
  from measured MS/MS and never scored as MS/MS. The first official
  submission was explicitly authorized by the owner.
* **Determinism/pinning.** RDKit pinned to the metric's version; model,
  selection, assets and the executed notebook SHA-verified; submission CSV
  hash recorded (``3f9b8da2…``); stable tie-breaking everywhere; metric
  identity (stereo-stripped → tautomer-canonical IK14) matches the official
  metric notebook's canonicalization order.
* **Output validity.** 400 unique molecule_ids, 1–25 valid unique-by-metric
  SMILES each, file re-read verified — and Kaggle accepted the file.
* **Mass math.** Adduct inversion proton mass (1.00728) correct; ppm
  tolerance consistent; most-common-isotope vs monoisotopic mass identical
  for organic elements (negligible ppm feature distortion).

Improvement roadmap (ranked by expected MRR impact ÷ effort, all within rules)
-----------------------------------------------------------------------------

**R0 — Land the calibration evidence (do first, ~0 cost).**
Wait for the official score of ref 58383900; fix M1 and rerun the external
evaluation unchanged; commit/push all records (M4). These three numbers
(official score, external MRR with recall < 1, external candidate recall)
decide everything below: they separate "ranking problem" from "coverage
problem".

**R1 — Public-library direct retrieval channel (high upside, one experiment).**
Per M5: embed the 400 test queries and a MassBank/GNPS open-licence reference
set in the existing sparse cosine space (or DreaMS space, R2) and report any
query with a near-identical reference hit (cosine ≥ 0.99) whose identity is
absent from our current guesses. If test compounds are public, this is the
single largest legal gain available; if not, the experiment cost is one CPU
kernel. Respect per-record licences and declare the data source.

**R2 — DreaMS retrieval + features (highest-expected model gain).**
Precompute DreaMS embeddings for the ~120k reference spectra once (GPU, well
inside 6 h/week quota); embed queries at inference; add "DreaMS-cosine to
top-k library neighbours" and neighbour-identity Tanimoto as ranker features,
replacing the hand-crafted 0.1 Da binned cosine as the primary retrieval
channel. DreaMS is the strongest published open spectral encoder; the adapter
already passed offline Kaggle tests.

**R3 — MIST spectrum→fingerprint matching (CSI:FingerID-style).**
Predict the 4096-bit fingerprint from each query spectrum, score candidates
by Tanimoto against their Morgan/fragment fingerprints, add as ranker
feature. Functional test passed; remaining work is the CASMI featurization
adapter. Strongest known signal class for in-window structural ranking and
directly targets top-1 (the dominant term in MRR).

**R4 — GLACIER forward candidate scoring.**
Score each surviving candidate by predicted-vs-observed fragmentation
(conditioned on adduct/instrument/collision energy). Discriminates isobaric
isomers that mass + fingerprint similarity confuse. Needs the ms-pred
environment forward test first (54 MB checkpoint, cheap).

**R5 — Catalog expansion via PubChem windows.**
For the 400 test queries only, add mass-window candidates from the staged
17.6M-row PubChem table (30 ppm), then let the improved ranker absorb the
dilution. Measure on the external benchmark first (targets absent by
construction → it honestly measures coverage gains, M2).

**R6 — Retrain the ranker properly once R2/R3 features exist.**
Grouped OOF over *all* training identities (not 156), LambdaRank gains
aligned to reciprocal rank, then a fresh-identity audit + the external
benchmark before any promotion. Small-sample grid noise (0.75 chosen from a
5-point grid on 156 identities; 0.5 and 1.0 within ~0.05) disappears with
more identities.

**R7 — Submission hygiene for the close.**
5 submissions/day, 1 used. Public/private split of 400 molecules is small —
resist probing; pick the final two submissions by audit + external
benchmark, not public-LB delta chasing.

Medal outlook (evidence-bound, no invented probabilities)
---------------------------------------------------------

* Bronze (top 529, ≈0.487): the huge 0.487–0.488 tie cluster shows a large
  share of the field sits at a common baseline; our submitted model is
  plausibly above it if external recall is not catastrophic — unconfirmed
  until the official score lands.
* Silver (top 264, ≈0.488): same dependency, slightly stronger.
* Gold (top 20, ≥0.500 today, top score 0.549): requires the R1–R4 channel
  gains on top of a healthy official score; cannot be honestly quantified
  today. Any "80% gold" figure remains unsupported (as earlier recorded).

Immediate next actions (in order)
---------------------------------

1. Record the official score when ref 58383900 finishes scoring; refresh
   ``VERSIONS.json`` and medal targets.
2. Implement the M1 dedup fix; rerun
   ``casmi26-external-frozen-evaluation`` unchanged; record external MRR,
   recall and the paired interval.
3. Commit and push the drifted records, this document, the M1 error log
   (after the gitignore exception), and remove the stray partial zip.
4. Launch R1 (public-library retrieval probe) and the R2 DreaMS embedding
   precompute in parallel; both are single Kaggle jobs.
5. Decide R5 catalog expansion based on external candidate recall from
   step 2.
