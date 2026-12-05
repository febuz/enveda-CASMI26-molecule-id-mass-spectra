Public-library retrieval: accuracy, robustness and scope
========================================================

The fixed CPU probe completed on Kaggle in 279.60 worker seconds, without
pandas. It used 73,501 openly licensed ESI MS/MS records from MassBank 2026.11,
covering 7,296 metric identities. Per-hit output retains the original source
URL and record licence. No hidden competition labels were read.

Validation is a known-library identification task. The same compound remains
in the reference library, while the exact query accession and identical
normalized peak arrays are excluded. Related acquisitions and near-duplicates
can remain. Published source assignments were not remeasured in a laboratory.
This score cannot be compared directly with unseen-structure performance or
the CASMI leaderboard.

Accuracy on 128 deterministic identities
----------------------------------------

* MRR@25: 0.91927083; identity bootstrap interval approximately [0.8841, 0.9518].
* Top1: 0.8515625; Wilson interval approximately [0.7798, 0.9029].

Matching parameters were fixed before evaluation: same adduct, precursor
tolerance 10 ppm or .003 Da, fragment tolerance 20 ppm or .005 Da,
square-root intensities and at most 128 informative peaks. They were not
selected from competition-test outcomes.

Paired robustness
-------------------

============================ ========== ========== =======================
Stress                       MRR@25     Delta      Paired 95% delta interval
============================ ========== ========== =======================
Fragment jitter, 5 ppm        0.915365   -0.003906  [-0.011719, 0.000000]
Intensity noise, sigma .2     0.915365   -0.003906  [-0.011719, 0.000000]
Drop weakest 25% of peaks     0.914974   -0.004297  [-0.012891, 0.000000]
============================ ========== ========== =======================

The perturbations were applied to the same 128 measured query cases. They
are not 384 new independent molecules. This characterizes this fixed matcher;
it does not establish an improvement over the production ensemble. No
parameter was adjusted after seeing the stress results.

Unlabeled competition probe
----------------------------

120 of 400 competition molecules have a public candidate inside the fixed
same-adduct precursor window. None has a match meeting the preregistered
cosine >= .99 and at least six matched peaks. A mass-compatible candidate is
not a correct identification. No test accuracy or leaderboard score is inferred.

The public channel therefore needs development-only fusion calibration,
stronger record consistency checks, and source/instrument transfer evaluation
before use in production. In particular, evaluating it against the existing
MassBank-derived external panel without source/identity exclusions would
reintroduce benchmark spectra into its references. Such a comparison must
not be advertised as independent generalization.

Artifacts
-----------

* Code: experiments/campaign_20261116/public_library_probe.py.
* Kaggle: https://www.kaggle.com/code/develuse/casmi26-public-library-retrieval-robustness.
* Small receipts: reports/campaign_20261116/casmi26-public-library-retrieval-robustness/.
* Candidate structures remain on Kaggle in public_library/unlabeled_public_library_candidates.parquet.
* MassBank primary source: https://github.com/MassBank/MassBank-data/releases/tag/2026.11.
* Resource paper: https://doi.org/10.1093/nar/gkaf1193.

No model was promoted and no official submission made by this probe.
