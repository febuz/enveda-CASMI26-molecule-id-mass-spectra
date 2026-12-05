# FPNet-v5 checkpoint preflight

Codex takeover of the zcode checkpoint audit,24 November2026.

Directly verified metadata: v5 has3,110 declared exclusions and covers all1,200
fresh identities. Its report contains only `mlp`. The actual local MLP file
hash matches the pinned remote-run evidence. Production has an empty exclusion
array and reports `mlp`, `tf`, `ensemble`. Actual V16/V17 execution logs load
both `fpnet_mlp.pt` and `fpnet_tf.pt`; their driver averages those predictions
and chooses that ensemble for PubChem prefiltering.

This blocks calling a new unchanged-production evaluation independent on the
fresh cohort. It does not establish test-label contamination in the competition.
No CONFIRM ranking outcomes were read by this audit. A new MLP-only evaluation
is a changed checkpoint regime and must have its own frozen candidate identity.
The ranker, NP prior, CatNet and retrieval training coverage remain separate
checks. A fold-safe checkpoint alone does not certify the complete pipeline.

`foldsafe_v5_manifest.json` pins the config, exclusion list, training report,
weights, required identity list, source kernel and version. `verify_bundle`
rejects unexpected transformer/CNN files, missing or changed files, incorrect
model inventories, missing exclusions and production-mode training.
`resolve_bundle` additionally rejects zero or multiple matching directories.
The preflight never imports Torch or reads labels/spectra.

Remote check: `develuse/casmi26-checkpoint-safety-preflight` v1. It checks actual
v5 and production mounts, accidental old-transformer mixing, changed weight
hashes and directory ambiguity. CPU metadata checks consume no GPU quota.
Use the returned explicit directory instead of `next(rglob('fpnet_config.json'))`
in a new confirmation worker. Existing frozen V16/V17/V21 notebooks are preserved.

Call before feature extraction or opening confirmation outcomes:

```python
bundle, audit = resolve_bundle(INPUT_ROOT, REQUIRED_KEYS_JSON, PINNED_MANIFEST)
# Pass this exact bundle to the new MLP-only worker. Never merge old checkpoints.
```

Audit evidence: `reports/evening_release_20261123/checkpoint_audit/audit.json`.

## Version2 directory discrimination and separate ensemble

MLP/TF runs can share identical config and exclusion bytes. Resolution now
matches pinned config AND pinned training-report digest AND exact checkpoint
inventory. Genuine duplicate identical bundles still fail.
`resolve_fpnet_ensemble` verifies two separate bundles and returns explicit MLP
and TF paths with the original50/50 probability policy; model folders are never
merged. Ten remote regression checks passed in kernelversion2. The TF-positive
regression uses a synthetic metadata twin, not actual trained v5 TF weights; the
real TF checkpoint still requires separate verification after training.
