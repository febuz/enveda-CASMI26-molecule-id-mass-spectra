Fresh NP development and confirmation manifest
===============================================

This metadata-only selection is frozen before scoring a new model.
Eligible structures must be natural products in COCONUT with a public
training spectrum from RIKEN, GNPS, MassBank, MoNA, MS-DIAL,
Spectraverse or Masaryk. All identities in v4 eval/train, the
historical audit list and the original validation manifest are
excluded. Enveda-180 and Enveda-np-examples identities are excluded.
The source for a query is the public library with the most
competition-allowed-adduct spectra, with fixed tie order.

Select 200 confirmation identities with distinct nonempty Murcko ring
scaffolds absent from the 1,117 actually fitted R+fp training
identities. Reserve up to 40 per major query library and fill the
remainder by the fixed hash. Exclude those confirmation scaffolds from development.
Then take 1,000 development identities: up to 200 from each of the
five major public query libraries, with a deterministic hash fill
from the remainder. All choices use the literal salt in select.py;
no spectrum similarity, model score or test label is consulted.

This generates an exclusion list for future fingerprint-network
retraining. The current fpnet may have seen these identities, so
the frozen manifest does not itself certify independent model
generalization. The 200 confirmation identities and their spectra
remain closed until one finalist is frozen. Because COCONUT
membership is required, this panel measures source and scaffold
transfer within the current structure catalogue; it does not
measure retrieval of novel structures outside that catalogue.

The Kaggle job runs on private CPU, offline with RDKit 2026.03.3.
Its outputs are the exact-key manifest, exclusion JSON, source counts
and source hashes. Building panels and scoring are later, separate
steps.
