# 6. Error analysis and evidence strength

## 6.1 What the code supports

Claim C11. The ten earlier root-cause items are code observations and research hypotheses, not a causal decomposition of the leaderboard gap. The historical scorer contains an unscaled popularity term; truncating before additional scoring may discard candidates; early metric deduplication may discard full-structure variants; a BIO5 anchor based on its own leading candidates may reinforce errors. These are concrete mechanisms to test. Their joint existence does not establish how many official points each mechanism costs.

The finalist drafts reviewed on day one also showed startup, export and integration problems. The completed versions are documented in the final chapter. An improved CFG source representation addresses the JSON/Python confusion but requires a clean-process test. Late CTX binding does not fix the first cutoff. Existing score hooks do not establish full model inference. Tolerance for missing mandatory features remains inconsistent with the intended fail-fast contract. These are functional defects to fix before attributing performance, rather than questions for future model research.

## 6.2 Comparing public notebooks

The draft contains a table of ten public notebooks with reported scores around 0.465 to 0.531. This review did not completely reauthenticate their exact notebook versions, execution receipts and source files. The table is therefore not republished as a current leaderboard benchmark. Its ideas remain search directions: analogue retrieval, external spectra, adduct conditioning, virtual candidates, forward scoring and neural rank-1 replacement.

Gains of +0.004, +0.009 or +0.08 from different notebooks must not be added. Sources, query distributions, candidate pools and other changes differ. A notebook improving after several changes provides evidence for that complete version, not an isolated ablation. An unchanged score likewise does not establish that every change was useless: gains and losses can cancel.

## 6.3 Three error tables

The first table records, per labelled molecule, which source first inserts the true metric identity and at which selection stage it disappears. The second records ranks before and after each scorer family within the same candidate pool. The third records operational failures: unavailable assets, missing score coverage, invalid identity, timeout and fallback. Keep these failure types separate.

Compare Safe and Risk-On initially with identical ranker, weights, margins and tie-breaks. Change only the source set and measure differences in raw union, selected pool and official metric on the same labelled panel. Then vary ranking separately. This establishes whether a second finalist adds complementary candidates or merely different tuning.

An independent error analysis also reports negative outcomes. The historical MassGuard execution changed no visible top-25 lists; this does not establish a quality gain. Submission 59513718 subsequently returned public MRR@25 of 0.527, equal to TB-base at displayed precision. New finalists do not inherit the historical V39ac score.

## 6.4 Where does the correct candidate disappear?

The collector compares the stored upstream panel with the prepared pool. Its label is traced to the canonical structure of the mapped acquisitions. A reference missing from the first file marks an earlier pool boundary. A rank greater than 25 within the same pool marks ranking loss. In this example, 41 of the 45 references are already present in the first file and all 41 survive preparation. The first trace measures the boundary of what the old panel retained. Class 3 in this harness is a library and catalogue condition and can contain a recovered catalogue or expansion row.

```python
        recovered = [row for row in before if row["cand_key"] == truth]
        after = panel_groups.get(case["gid"], [])
        after_keys = {row["cand_key"] for row in after}
        if not after_keys <= before_keys or any(row["label"] != (row["cand_key"] == truth) for row in after):
            raise ValueError("A case does not reconcile to raw-panel membership and metric labels")
```

[Panel construction and source flags](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/archive/2026-12-05/experiments/audit_20261119/harness_t9.py#L323-L431) · [Labels and relationships](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1069-L1114) · [Candidate provenance](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L148-L182) · [45 case records](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json)
