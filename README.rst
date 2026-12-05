CASMI26 competition workspace
============================

The competition baseline is `V33a <experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23/notebook.ipynb>`_.
Its official public MRR@25 was 0.385 (submission 59219019).
The `V33a builder <experiments/v33_bio5_m23_20261201/build_v33.py>`_
reads the frozen V26e notebook. Both packages retain their original paths.

The latest submitted variant in the 5 December 2026 cleanup was
`V39s <experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid/notebook.ipynb>`_.
Its kernel completed and its official submission 59387036 was pending at the
12:27 UTC status check. Its `release receipt <reports/official_submission/casmi26-v39s-v33a-library-hybrid/>`_
binds it to the submitted source.

Current engines and experiments
-------------------------------

* `Engine 2 Kaggle lab <notebooks/kaggle_engine2_lab/engine2_experiments.ipynb>`_ contains the four controlled experiments and ranked engine contributions.
* `Engine 2 source <experiments/own_engine2_recovery_20261205/>`_ contains preparation, training, contract checks and the notebook builders. The full Kaggle training run ended in ERROR. Engine 2 recovery and proof work was active in the dedicated ZCode worktree.
* `Fusion <experiments/engine_fusion_20261205/>`_ contains the ranking rule and the notebook integration code.
* `FraGNNet pilot <experiments/fragnnet_own_20261205/>`_ (own training, OFAT A1): the fold-safe MGF pipeline works after four format fixes. Pilot on 2,000 identities: DAG generation takes 0.24 s per molecule on 12 cores. See `the 05-12 AUDIT <docs/AUDIT_2026-12-05.rst>`_.
* `Release tooling <experiments/final_notebook/>`_, the `daily controller <experiments/daily_cycle_20261201/>`_ and the `registry <experiments/registry/>`_ use the surrounding source packages, policy files and evidence at their existing paths.

Archive
-------

`The dated archive <archive/2026-12-05/>`_ mirrors the original paths of
retired notebooks, experiments, reports and documentation.
`The file inventory <archive/2026-12-05/inventory.tsv>`_ records the
disposition, original Git blob and mode of every file in the assessed main
revision, 41daab1887b204d8a0f596dda4a04585d3589ab6.
Use that revision for a complete historical checkout with the original layout.
