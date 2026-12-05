Kaggle forum and shared notebook experiments, 18 November 2026
============================================================

Purpose and current scope
-------------------------

Test useful public techniques one change at a time against the same baseline.
This does not mean running arbitrary public notebooks or treating their titles
and leaderboard numbers as our measured results. All new inference uses
Polars/Arrow/RDKit in an isolated no-pandas remote worker. No model/dataset was
restored to the laptop. These CPU heuristics do not spend the T4 reserve needed
for the separate MIST/Synapse ensemble campaign.

Eight current discussions were refreshed with the authenticated Kaggle SDK.
The public hotness and recent-run notebook listings were also refreshed. Six
inference/analysis notebooks plus the fingerprint training notebook were read,
not executed. Source URLs, metadata, input lineage and SHA-256 hashes are in
reports/research/forum_techniques_20261118/. Four popular notebooks share the
same popwenman/casmi26-scorer-train-v80 base; forks are not independent models.
The forum-list SDK endpoint rejected the competition slug, so this is a
specific-topic refresh, not a claim to have exhaustively read the entire forum.

Sources used
-------------

* Network reranking and its alternate coefficient:
  https://www.kaggle.com/code/ccuuuuy/casmi26-0-492-test-set-network-rerank and
  https://www.kaggle.com/code/akihirokkkkk/casmi26-public-alex-v14-reproduction-20261117 .
* Two-cut graph fragments and ring-position isomer generation:
  https://www.kaggle.com/code/toasthink/casmi26-gs-egnn-analysis .
  Our current fragment test is an untrained heuristic, not that notebook's
  trained GS-EGNN or a physical CID simulator.
* Fragmentation, validation and candidate prior effects:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/748524 .
* Fragment rarity as a research question:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744417 .
  This is a proposed adaptation, not a claimed published proven improvement.
* Positive-mode sub-mDa calibration hypothesis:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743395 .
  The host had not confirmed that all evaluation spectra share that calibration;
  the correction is tested as a hypothesis, not applied as a universal fix.
* Parent-count and parent-diversity experiments:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/750241 .
* Cross-instrument validation and learned ranking:
  https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/756504 .
* GPU fingerprint training:
  https://www.kaggle.com/code/aryanawasthiteykik/casmi26-gpu-training-fingerprint-v3-ranker .
  Its code describes depth3, width4096, 25 epochs and explicit validation
  exclusions; no imported checkpoint from it has been run or approved here.

First batch: eight independent comparisons
------------------------------------------

Remote notebook:
https://www.kaggle.com/code/develuse/casmi26-forum-shortlist-ablation .

The immutable first-run notebook and preregistered plan are under
experiments/forum_techniques_20261118/. There are seven proposed improvements
and one negative control, all compared independently with the unchanged
baseline, not accumulated in a chain:

1. Spectrum-network rerank, lambda0.25.
2. Same public algorithm's alternate lambda0.35, with identical graph inputs.
3. 5ppm mass-consistency gate, conditioned on low library confidence.
4. Single-cut explained intensity with0.25 reciprocal-rank fusion, as a control.
5. Add budgeted two-cut fragments, including ring splits, with the same weight.
6. Candidate-local inverse-frequency weights for matched fragment peaks.
7. A one-electron positive-MS2 mass shift in the two-cut reranker.
8. Fixed permutation of graph endpoints as a placebo for the network method.

These are controlled adaptations to our frozen candidate lists, not exact
end-to-end reproductions of the public pipelines and their pretrained models.
The 5ppm gate uses our existing library feature as its confidence proxy.
Two-cut enumeration has explicit limits: at most60 heavy atoms and96 bond pairs.
Keeping all outcomes, including regressions and null results, is mandatory.

Evaluation contract
--------------------

The 332 measured MassBank identities have already been observed in previous
project diagnostics and are DEVELOPMENT now. Their identities were excluded
from the original reference training set, but they are not a newly untouched
holdout. No actual competition test and no sealed fresh confirmation input is
mounted. The exact old top25 shortlist is retained for every method. The
expected frozen baseline is MRR@25=0.283400790140248, with an exact parity guard.
None of these rerankers can find a correct structure outside that shortlist;
top25 recall must therefore stay unchanged.

The network uses unlabeled query spectra and neighbours' frozen predicted
structures only. It does not read neighbour truth. Its transductive nature is
explicit: uncertainty needs graph-component grouping as well as an exploratory
identity bootstrap. Report an insufficient-component flag when fewer than10
components are available. The placebo is a negative control, not a candidate
method to promote. Component CIs produced by the first script for the placebo
use original-graph grouping rather than permuted-graph membership and must not
be interpreted as valid placebo dependency intervals. Its point scores remain
valid; the main network component intervals use their correct clean graph.

All methods retain MRR@25, top1/top5/top25, paired identity95% intervals,
familywise Bonferroni intervals across the eight declarations, changed-case
counts, compute times and failure/availability status. Graph construction is
shared by its two coefficients; those timings cannot be added as independent
GPU/model training costs. No new model is fitted, so no classification AUC or
arbitrary rank-score RMSE is presented as an identification metric.

The three fixed perturbations are mass jitter5ppm, lognormal intensity noise
sigma0.2 and removal of the weakest25% of peaks. The original baseline lists
remain frozen under these perturbations. This tests POSTPROCESSOR sensitivity,
not the robustness of rerunning the full inference pipeline under noisy input.

All variant predictions are frozen before labels are opened. Bootstrap
uncertainty does not make this reused development panel an independent
confirmation. There is no automatic production promotion or official submission
from this experiment. A promising technique needs grouped development selection,
frozen parameters, a new untouched confirmation and a full offline run.

Follow-up: parent count and diversity
--------------------------------------

experiments/forum_techniques_20261118/generation_plan.json predeclares a separate
64-identity, hash-selected experiment. Compare top6, top12, top20 and a
diverse20 drawn from the same frozen25 parents. Cache the same at-most80
formula-preserving ring-substituent mutations per parent across all settings.
RDKit sanitation and observed-neutral-mass consistency are required; no truth
formula or target enters generation. Labels are opened only after generation.

This measures additional candidate coverage and recovered targets, including
those absent from the original full panel. It does NOT measure MRR or prove
that a ranker can identify the generated target. The shortlist sets for top6,
top12 and top20 must be nested. Coverage and ranking must remain separate.
The own implementation is bounded positional-isomer generation, not arbitrary
new-scaffold discovery.

Other reviewed ideas
----------------------

Cross-instrument class1 validation and natural-product class2 validation are
required future protocol controls, not extra models or improvements already
measured by these experiments. Public-source membership and model pretraining
overlap must be assessed separately. Popularity/natural-product priors and
arbitrary PubChem insertion are not blindly adopted: the validation discussion
reports substantial distribution sensitivity. The existing expanded-catalogue
comparison measures that intervention separately with frozen model weights.

The fingerprint-v3 training architecture and charge-aware GS-EGNN are next
model candidates, but require allowed checkpoint lineage, actual numerical
execution and a genuine accuracy experiment before integration. A notebook
with a smoke/fast visible-test branch does not prove its full hidden-data path
works. Our research notebook always executes its real declared experiment.

Controller maintenance
------------------------

The existing MIST promotion controller stopped after a temporary DNS failure,
while its remote jobs continued. It was restarted after adding transport-only
read retries for status/log/output requests. Remote push/submission mutations
are not retried blindly. This changes control-plane resilience, not model
weights, data, selection or confirmation gates. Current state and exact job
receipts remain under reports/progress_20261118/campaign_control/.

Measured result tables are appended only after the corresponding remote report
is downloaded and its small evidence files are verified. Never interpret
RUNNING or a successful notebook push as an accuracy result.

Measured shortlist results (v1)
--------------------------------

Remote baseline MRR@25 0.2834007901; top1 0.216867. All332 identities retained.
Worker duration 947.148s shared across the whole batch; no GPU, pandas or fitting.

* network025: MRR 0.2884710713; delta +0.0050702811; top1 0.219880; worst postprocessor noise drop 0.000753.
* network035: MRR 0.2954991837; delta +0.0120983936; top1 0.231928; worst postprocessor noise drop 0.003765.
* massgate5: MRR 0.2886490559; delta +0.0052482658; top1 0.225904; worst postprocessor noise drop 0.000000.
* singlecut025: MRR 0.2855201651; delta +0.0021193749; top1 0.222892; worst postprocessor noise drop 0.001594.
* twocut025: MRR 0.2844316995; delta +0.0010309094; top1 0.219880; worst postprocessor noise drop 0.000753.
* rarity025: MRR 0.2852316191; delta +0.0018308290; top1 0.219880; worst postprocessor noise drop 0.001610.
* electron_shift025: MRR 0.2844316995; delta +0.0010309094; top1 0.219880; worst postprocessor noise drop 0.000753.
* network_placebo025: MRR 0.2833796167; delta -0.0000211735; top1 0.216867; worst postprocessor noise drop 0.000022.

Detailed identity/component and familywise intervals are in the small JSON receipt.
Placebo original-graph component intervals are excluded from interpretation and the version ledger.
No method is automatically selected or promoted by these development results.


Optimized audit version
------------------------

The original v1 redundantly recomputes every baseline candidate identity and is
retained as a slow reference run. The active v2 notebook is
https://www.kaggle.com/code/develuse/casmi26-forum-shortlist-fast-ablation .
It reuses the ordered identities from the immutable, checksum-verified old
submission and its complete prior official metric audit. It verifies32
hash-selected candidates independently, keeps an exact baseline-MRR guard, and
changes none of the eight scoring interventions. It also uses permuted graph
component membership for the placebo dependency intervals. The old v1 caveat
therefore does not apply to those v2 intervals. Successful execution or a
runtime improvement is recorded only after the remote report is collected.

The API-only run_forum_campaign_20261118.py collects this v2 report, verifies
the small per-identity metrics, records all eight versions, publishes privately
and then starts the four-setting generation-coverage experiment. It does not
open sealed confirmation, train locally, repeat ambiguous remote mutations,
or submit a research candidate.

Measured shortlist results (v2)
--------------------------------

Remote baseline MRR@25 0.2834007901; top1 0.216867. All332 identities retained.
Worker duration 56.860s shared across the whole batch; no GPU, pandas or fitting.

* network025: MRR 0.2884710713; delta +0.0050702811; top1 0.219880; worst postprocessor noise drop 0.000753.
* network035: MRR 0.2954991837; delta +0.0120983936; top1 0.231928; worst postprocessor noise drop 0.003765.
* massgate5: MRR 0.2886490559; delta +0.0052482658; top1 0.225904; worst postprocessor noise drop 0.000000.
* singlecut025: MRR 0.2855201651; delta +0.0021193749; top1 0.222892; worst postprocessor noise drop 0.001594.
* twocut025: MRR 0.2844316995; delta +0.0010309094; top1 0.219880; worst postprocessor noise drop 0.000753.
* rarity025: MRR 0.2852316191; delta +0.0018308290; top1 0.219880; worst postprocessor noise drop 0.001610.
* electron_shift025: MRR 0.2844316995; delta +0.0010309094; top1 0.219880; worst postprocessor noise drop 0.000753.
* network_placebo025: MRR 0.2833796167; delta -0.0000211735; top1 0.216867; worst postprocessor noise drop 0.000022.

Detailed identity/component and familywise intervals are in the small JSON receipt.
Fast-version placebo component intervals use the actual permuted graph membership.
No method is automatically selected or promoted by these development results.

Measured generation coverage (v1)
--------------------------------

64 reused development identities; baseline top25 coverage 0.437500. Runtime 2261.850s.
This is candidate generation, not ranked MRR or official accuracy.

* top6: newly recovered targets 0; absent from old full panel 0; union coverage 0.437500; median extra candidates 43.5.
* top12: newly recovered targets 0; absent from old full panel 0; union coverage 0.437500; median extra candidates 79.0.
* top20: newly recovered targets 0; absent from old full panel 0; union coverage 0.437500; median extra candidates 130.5.
* diverse20_of_top25: newly recovered targets 1; absent from old full panel 1; union coverage 0.453125; median extra candidates 133.0.
