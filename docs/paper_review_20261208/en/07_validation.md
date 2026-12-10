# 7. Validation, finalists and compute infrastructure

## 7.1 Four evidence levels

Claim C12. Distinguish static source checks, functional execution, labelled quality evaluation and official competition score. AST PASS does not establish executability; a completed kernel does not establish good ranking; a DEV gain does not establish an official score. Each record binds notebook version, source hash, data hash, candidate policy, features and checkpoints to the appropriate evidence status.

Repeatedly used R3DEV and FRESHDEV panels support development when their use is documented. Do not call them untouched if they influenced model selection. Keep all spectra and canonical aliases of an identity in one split. Add scaffold and source holdouts for difficult conditions. Removing truth_* columns from inference assets is necessary but insufficient: derived features, checkpoints and generation libraries may already have seen the same truth.

## 7.2 Paired measurement

Report each query's reciprocal rank under baseline and new model, candidate recall before selection, after selection, at 60 and at 25, plus top-1. Compute intervals by resampling molecular identities or scaffold clusters. A pure ranking ablation uses identical candidates; a generation ablation reports the changed pool. This exposes the trade-off between greater recall and additional confusing negatives.

Report counts and unavailable labels by operational condition. Unknown private class weights must not receive invented point values. One public leaderboard total cannot identify these weights. Publish mixtures only as explicit sensitivity scenarios. Report full-structure recall alongside metric recall because their truth definitions differ.

## 7.3 Finalist status

Finalist-1-Safe-060 and Finalist-2-RiskOn-RC9-10 name execution profiles. The final chapter records the subsequent official scores. Their names and 24 cells do not establish a score above 0.60. Earlier printed short notebook hashes are not reused: rebuilding changes the relevant bytes. Final manifests must contain the full hashes actually submitted.

The earlier V39bc execution hit the CatBoost query limit: 1,136 candidates exceeded the limit of 1,023. A patched fallback or restart constitutes a new run and does not inherit successful execution. Historical progress tables marked RUNNING are therefore not retained as current results. Panel outcomes remain reported DEV measurements subject to chapter 5's limitations.

## 7.4 Hardware status is time-specific

AgentBus 2098 reported node2 recovery after a power cycle at 06:26 UTC on 8 December 2026, including a successful two-GPU smoke test; message 2100 describes resumed scheduling. This is a dated operational report, not our own model-quality measurement or a guarantee of later availability. Shared GPU scheduling remains with the existing queue owner.

The TPU pilot has source code and prepared data. Earlier synthetic optimizer steps establish compatibility, not training on the molecular dataset. Its training session disappeared and replacement allocations failed; this evidence state contains no trained own TPU checkpoint. A zero paid Colab-unit balance alone does not establish that every free accelerator is unavailable.

Record accelerator, actual backend, batch size, memory, runtime, checkpoint/resume and failure status. CPU formula enumeration and GPU neural inference are different tasks. xTB and CREST are not automatically GPU-accelerated. Useful additional information per compute second matters to ranking quality, rather than utilization alone.

PR 135 repaired the CAS9 CI and blocked historical E5 scores without parity evidence.

## 7.5 What a passing workflow establishes

The schema fixture first writes valid output, then deliberately changes the expected schema hash and file bytes. A stop confirms that the validation catches invalid input. The CAS9 workflow and E5 fixture separately test admission of legacy scores. The structure test checked 60 cells and compiled the 47 code cells. Only the documented fixtures execute parts of the path. Full-data spectral, hardware and ranking costs are recorded in separate runs.

```python
    try:schema_validate_bundle(root);checks['schema_hash_binding']=False
    except ValueError:checks['schema_hash_binding']=True
    emit(data)
    with (root/'data/spectra_clean/part-00000.parquet').open('ab') as handle:handle.write(b'corrupt')
    try:schema_validate_bundle(root);checks['file_hash_binding']=False
    except ValueError:checks['file_hash_binding']=True
```

[Schema fixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/verify_contract.py#L54-L75) · [Run evidence data model](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L716-L850) · [CAS9 main workflow](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48025603630) · [Draft fixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)
