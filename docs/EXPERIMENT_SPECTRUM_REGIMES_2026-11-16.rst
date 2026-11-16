Spectrum categories, Markov regimes and calibrated confidence
============================================================

Question
--------

Can spectrum categorisation select better specialists than the current global
fragment/analogue ensemble? Can a Markov model improve that routing? Can we
attach useful probabilities to the first predicted structure?

These are three separate empirical questions. A large regime-membership weight
does not demonstrate a correct chemical class or correct molecular structure.
ROC AUC measures discrimination; Brier, log loss and reliability bins assess
probability calibration. The competition is still scored by MRR@25.

Primary literature
------------------

* CANOPUS predicts chemical classes from fragmentation spectra, supporting the
  feasibility of a chemical-class first stage. It does not establish that
  adding a class gate improves this competition's structure ranking:
  https://www.nature.com/articles/s41587-020-0740-8
* DreaMS learns spectrum representations useful for retrieval and downstream
  annotation. Embedding-based chemical regimes are a later option, after a
  working feature export and independent validation:
  https://www.nature.com/articles/s41587-025-02663-3
* CFM-ID models competitive molecular fragmentation. A probabilistic process on
  a fragmentation graph is conceptually different from ordering unrelated
  molecules or treating m/z-sorted peaks as successive experimental states:
  https://academic.oup.com/nar/article/42/W1/W94/2437594
* Guo et al. explain why classification scores require calibration before
  interpreting them as correctness probabilities:
  https://proceedings.mlr.press/v70/guo17a.html

Theory before execution
-----------------------

Hard category filtering can discard the true structure. If a gate is right
with probability p and an expert has conditional mean reciprocal rank r,
the optimistic wrong-route-zero approximation is p*r. For an illustrative
global MRR of 0.60 and specialist MRR of 0.70, p must exceed 0.60/0.70, or
85.7%, just to break even. These numbers are illustrative, not measured.

The implemented soft mixture retains the same candidate pool and uses:

  score = .25*RRF(analogue) + (.75-alpha)*RRF(global)
          + alpha*sum_c gate[c]*RRF(specialist[c])

RRF is 1/(10+rank). Alpha is chosen on development OOF only from 0, .25, .50.
The global model always retains at least .25 weight. Soft routing does not
guarantee unchanged top-25 recall, but it never removes candidates before ranking.

Fourteen observed spectrum features describe ion mode, adduct, precursor mass,
fragment count, entropy, intensity concentration, relative fragment mass and
water/CO2 losses. K=3 categories are fitted using development spectra only,
with equal total clustering weight per molecule. A category specialist needs
at least 20 development identities; otherwise the global model is reused.

These categories are empirical spectral regimes. No chemical taxonomy labels
are claimed, and no chemical-class AUC is manufactured from cluster assignments.

A fixed sticky hidden-Markov alternative uses transitions 0.8 to the same
regime and 0.1 to each other regime. Energy observations are sorted only within
the same molecule, adduct, polarity and known instrument, and only when at
least two distinct measured collision energies in eV exist. Equal-energy
observations are averaged. Missing/NCE-only energy is not converted to eV.
The transition matrix is an experimental prior, not a measured physical law.
There is no chain across unrelated molecules or arbitrary row order.

For 400 molecules with roughly 1,200 spectra and 128 peaks each, the category
feature pass considers approximately 154,000 peak entries. Three 14-dimensional
centroid distances require roughly 50,400 component comparisons. These overheads
should be small relative to generating fragment features for every candidate.
The expert rankers can add up to three tree-prediction passes; actual training
and inference times are reported by the remote run. No speed claim is made
before measurement. No additional GPU quota is required for this first test.

Validation protocol
-------------------

The existing 156 development identities receive three identity-grouped OOF
predictions. Category fitting and specialist training exclude each validation
fold. All route choices use development OOF MRR only. An improvement below
0.005 OOF MRR selects the unchanged global model. The selection, specialist
models and confidence calibrator are saved before opening external labels.

The independent 332-identity MassBank panel and precomputed frozen-model
candidate features are evaluated afterward. The catalogue is unchanged; true
structures are not inserted. Every frozen baseline score must reproduce the
previous external inference feature artifact. Paired identity bootstrap
intervals distinguish a measured gain from sampling noise.

The panel's baseline results were already observed before this experiment.
The new choice is development-only, but this is not a new never-seen holdout.
A fresh confirmation set is required before production promotion. Colab
execution remains pending; no dual-platform validation is claimed.

Confidence is a separate fixed L2 logistic regression fitted to development
OOF top1-correctness labels and score-gap/category-entropy features. External
reports contain ROC AUC and average precision for top1 correctness, Brier,
log loss, five-bin reliability, mean confidence and actual top1 accuracy.
This predicts whether the first structure is correct, not which chemical
class is true. The 156-identity calibration sample is small and has a different
candidate-coverage distribution from the external benchmark. Reported
probabilities must be assessed against the reliability bins, not treated as
guaranteed percentages or prize probabilities.

Current verified reference
--------------------------

The fixed external model produced MRR@25 0.2834007901, top1 accuracy
0.2168674699 and candidate recall 0.4066265060 on 332 identities. Analogue-only
MRR was 0.1683858811. The paired delta interval was [0.0861806364, 0.1452358146].
These are external validation figures, not competition leaderboard scores.
The 59.3% of external targets absent from the generated candidate pool cannot
be recovered by a ranker or regime gate alone. Catalogue expansion remains a
separate coverage task.

Run and recovery
----------------

Private Kaggle notebook:
https://www.kaggle.com/code/develuse/casmi26-spectrum-categories-markov-confidence

Version 1 omitted acquisition metadata that was absent from the old validation
manifest. Version 2 restores the actually measured energy/instrument fields
from the competition training file before applying any Markov transitions.
Version 1 is superseded for Markov conclusions; outputs are not selected by
their external score.

Code is in categorization_experiment.py and make_categorization_notebook.py.
The experiment notebook also supports Colab via CASMI_INPUT_ROOT. Attach or
download the same competition training file, ensemble assets, fragment-ablation
output, independent benchmark and frozen external-evaluation output there.
Do not run this data/model experiment on the laptop.

The Kaggle output contains frozen_plan.json, frozen_selection.json, expert
models, external_per_molecule.csv and categorization_report.json. Only small
reports and code return to Git; data and model weights remain on Kaggle.
