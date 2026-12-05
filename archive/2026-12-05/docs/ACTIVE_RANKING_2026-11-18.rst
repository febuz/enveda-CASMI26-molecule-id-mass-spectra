Active end-to-end ranking campaign -- 18 November
================================================

The user explicitly rejected stopping at coverage research: continue to a
measurably improved, valid official submission. A winning medal/score has not
been established. No new official submission has yet been made in this campaign.

Verified progress
-----------------

* ``casmi26-polars-frozen-parity/2`` passed: all eight complete ranked top-25
  metric-key lists equal the existing official submission. Runtime 89.87s;
  pandas absent. Port uses the original numerical functions extracted into
  numeric_contract.py and the unchanged fragment heuristics.
* ``casmi26-mist-raw-spectrum-features/1`` passed: 96 feature rows from 8 raw
  public external-query identities, with catalogue-derived formula hypotheses.
  No query truth formula/fingerprint targets opened. Runtime 2.924s.
* ``casmi26-mist-raw-spectrum-t4/2`` passed on real Tesla T4, FP32: 96x4096
  probabilities, strict checkpoint loading, CPU/GPU max error1.490116e-7,
  repeat max error1.639128e-7, Torch peak330,428,416B. Worker2.028s.
  No identification accuracy measured; Colab NOT tested.9,568,256B remained
  allocated before process exit; do not describe live allocator memory as zero.

Runs and state
--------------

* ``casmi26-expanded-catalogue-ranking/1`` failed on a feature-SMILES parse
  roundtrip. Version2 is the corrected full332-identity development comparison.
* ``casmi26-fresh-catalogue-confirmation/1`` failed on the same candidate feature
  serializer issue. Version2 COMPLETE. Its ranking/robustness report is SEALED:
  do not read it before new ensemble selection is frozen. Use only query inputs
  and candidate panels for label-blind neural feature preparation.
* ``casmi26-mist-confirmation-inputs/1`` prepares neural inputs from that sealed
  query/candidate set. Check actual completion; query labels remain unopened.
* ``make_mist_ranking_preparation.py --role development`` is ready but its push
  must wait for expanded-catalogue-ranking version2 COMPLETE.
* ``make_mist_candidate_scoring.py`` is prepared, not executed. It requires both
  CPU preparation roles. It predicts MIST probabilities and scores candidate
  fingerprints on T4 without opening development or confirmation query labels.

The rare feature serializer can produce a string that no longer parses, while
the raw source representative is valid. The corrected engine uses that raw
representative for features and retains the independently checked metric key;
it counts these fallbacks. Source failures are preserved. Do not drop compounds
or invent a replacement structure to make the pipeline pass.

Validation boundary
-------------------

The previously viewed MassBank332 panel is now DEVELOPMENT for the new ensemble.
It is no longer an independent audit. The fresh128 IDs exclude the old ranker
dev/audit IDs, the earlier neural14,000-row raw preselection (canonical aliases
included), and the previously inspected known-library identities. References
are excluded by actual heavy-atom signatures and metric keys. Targets already
exist in the preexisting candidate catalogue: report conditional retrieval,
not de novo generalization. Public foundation pretraining exposure is unknown.

Do not read fresh_confirmation_report.json, sealed_fresh_labels.parquet or their
log metrics until the new ensemble/model selection is frozen on development.
The old fresh run already calculated some metrics internally; that does not
break blinding if those metrics are not viewed or used in selection. Preserve
this boundary during the remaining work.

Next concrete work
------------------

1. Collect small status/functional receipts; keep confirmation metrics sealed.
2. Finish corrected expanded ranking and MIST development/confirmation inputs.
3. Run the bounded MIST candidate scorer on T4. Candidate-side fingerprints are
   derived from candidate structures; these are not query target fingerprints.
4. Select fusion/meta-ranking on grouped development OOF only. Prefer the
   already-proven Polars/Arrow -> Parquet -> PySpark/SynapseML path for a new
   ranker; export the native booster after parity checks. No pandas.
5. Freeze model/weights, then evaluate the sealed128 and stated noise stresses.
6. Build offline general inference that reads the actual competition inputs;
   do not hardcode diagnostic/test IDs or reuse fixed per-query predictions.
   It must emit every ID exactly once, <=25 metric-unique SMILES, within9h.
7. If evidence supports improvement, execute and officially submit that notebook,
   verify the submission reference and actual scoring status. Continue improving
   if it does not support the user's requested outcome.

Control/API corrections
-----------------------

The current SDK ApiSubmission serialization contains no score fields. Earlier
empty-string public/private fields were defaults, not proof that scoring is
pending. Both historical references58383900 and58385027 are COMPLETE. Their
team is EdwinHauwertM.Sc.; no matching team was found in the checked public
leaderboard export. Official scores/rank remain unverified.

Kernel output page_size1000 is rejected with HTTP400. Use the default20 unless
a supported size is verified. Keep installed runtime packages under/tmp:
putting pinned RDKit under/kaggle/working exposes thousands of output files,
slowing paginated receipt collection. Download only small receipts/code; full
data/model binaries stay on Kaggle. Google browser retries remain stopped.

Execution update, 00:30 UTC
--------------------------

* MIST confirmation input preparation COMPLETE: 128 identities, 927 feature
  rows, 436.49 seconds, no query labels/target fingerprints or pandas.
* All three confirmation noise preparations COMPLETE. Their feature/status
  receipts can be read; fresh quality scores remain sealed.
* Expanded full ranking is still RUNNING. A bounded live-log snapshot confirmed
  24/332 identities after 1,440.53 inference seconds. This is a substantial CPU
  cost, not a measured completed model improvement. Do not report it as done.
* A separate label-blind stage profiler has been submitted to distinguish
  canonical identity, fingerprint, descriptor and fragment-feature costs.
* run_neural_campaign.py runs as a local control plane only. It gates the remote
  development preparation, bounded T4 scorer and development-only SynapseML
  selection on completed dependencies. It never opens confirmation labels or
  submits a model automatically. Its receipts live under
  reports/progress_20261118/campaign_control/.
* New selection code declares 21 fusion configurations, identity-grouped
  three-fold development OOF, and a 2,048-row per-query TRAINING-only cap.
  All validation candidates remain eligible. Export must pass native/JVM
  prediction parity. No fresh labels are mounted in that selection notebook.
* The frozen-confirmation and general offline T4 submission notebooks have
  been generated, not executed. Treat them as unverified until their actual
  remote receipts pass. They must not be described as a new official entry.
* submit_neural_official.py is prepared for the new notebook only: require
  completed offline checks, zero degraded/fallback molecules, and preserve
  one-time intent/request receipts to avoid duplicate submissions.

Remote jobs can take hours. Continue useful profiling and implementation while
waiting; preserve the selection/confirmation boundary. The final unresolved
objective remains an evidence-backed improved official submission.

Execution update, 01:14 UTC
--------------------------

The daemon restarted; the detached control plane survived. Confirmed running
PIDs were83868(uv) and83880(Python). Read the current PID receipt/process list
before restarting; ``launch_neural_campaign.py`` checks the controller lock.
Do not start duplicate notebooks or a duplicate official submission.

* ``casmi26-expanded-catalogue-ranking/2`` still RUNNING.
* ``casmi26-canonical-structure-cache/1`` RUNNING. It builds a structure-only
  normalization cache on CPU: no query IDs, peaks, features or predictions.
  Generic cache misses use the original normalizer. Final loader verifies
  hashes/schema/conflicts and32 independent hash-selected structures.
* The label-blind stage profile completed:256 candidates in four windows.
  Tautomer normalization took98.10% of the measured stages. Whole-pipeline
  cache speedup is still UNMEASURED; see STRUCTURE_CACHE_2026-11-18.rst.
* Fresh128 and all three32-identity noise-input preparations are COMPLETE.
  Their quality labels/scores are still SEALED until development selection.
* ``casmi26-qwen3-vl-vision-t4/2`` COMPLETE: official2B model offline on T4,
 32/32 valid candidate orders per mode; MRR baseline0.226042, text0.125521,
  vision0.139583; image-text95% interval includes zero. Peak4,814,961,152B;
 290.61s. Not promoted. v1 had mostly invalid generated JSON and is retained.
* ``casmi26-qwen3-vl-4b-vision-t4/1`` COMPLETE: same32 reused development IDs,
  baseline0.226042, text0.131771, vision0.144792. Peak9,981,743,616B;
 275.40s; image-text95% interval includes zero. Not promoted. Both models
  repeat exactly, with no pandas or fresh/hidden test access.

The vision test uses20 numerical peaks and adds a plot of up to64 peaks. Any
image gain would not isolate representation alone. Both models trail the
existing baseline here; do not claim that a functioning VLM improves CASMI.
See VISION_MODELS_2026-11-18.rst and the versioned Kaggle receipts.

The detached controller now gates the FULL path: development inputs -> bounded
T4 MIST scores -> development-only Synapse selection -> frozen fresh/noise
confirmation -> cached, general offline T4 submission notebook -> conditional
official submission request. Final T4 timeout is12,600s to preserve quota.
Only a passed predeclared quality gate plus zero degraded/fallback molecules
allows submission. A CPU notebook alternative remains generated. All generated
later stages are UNTESTED until their remote receipts pass.

Completed reports/version rows and failures are collected and published to the
private repository automatically, under file/process locks. API score fields
remain unavailable; no new official score or medal is established. Inspect
``campaign_control/status.json``, ``controller.log`` and exact push/request
receipts rather than assuming any later stage has run. A failure halts automatic
promotion and must be diagnosed before retrying. No Google auth loops resumed.
