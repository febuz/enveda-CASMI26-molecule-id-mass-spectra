# 2. Data model, provenance and knowledge sources

## 2.1 Contract versus completed migration

Claim C04. An Arrow or Polars schema does not establish migration of every producer. The earlier contract test validated a sample bundle; complete migration and joint production evidence remain separate tasks. Importing a ZeroPandas guard likewise does not establish that all dependencies work in a clean kernel. Distinguish design, source implementation, functional fixtures and actual activity in a complete run.

The physical model defines 64 tables with 524 Arrow columns. The primary key of `spectra_clean` is `(spectrum_id, preprocess_id)`. Each query has its own `query_id` and retains `competition_molecule_id`. The internal `molecule_id` describes a conservatively defined chemical entity. `chemical_structure` retains the full graph with source and isomeric SMILES, CXSMILES, stereo groups and charge. The metric field remains a separate derivation. The 15 checks in Kaggle CPU contract v2 cover the physical specification using fixtures. Both machines and all producers require their own migration evidence.

Physical packages M1, M2, M3 and M4 carry spectra, structures, fingerprints and taxonomy. M5 and M6 are UltraMS and DreaMS respectively. Their Parquet index maps `(spectrum_id, preprocess_id, model_id)` explicitly to `artifact_id` and `array_row_index` in NPY. The geometry support layer uses `conformer_registry` with references to coordinates. Draft notebooks use their own module names.

## 2.2 Evidence per file and prediction

Every consumed file needs its source URI, exact version, SHA256, byte size, acquisition time and transformation code. Models additionally require checkpoint, feature schema, preprocessing and training exclusions. Outputs record how many queries and structures each channel actually scored. A mounted directory or loaded checkpoint does not constitute an active model.

Claim C05. SAFE_COMPLIANT and RISK_ON_MAX are configuration labels. They do not establish permission, licensing or reproducibility. A forum reference to a dataset does not automatically cover every derived table or checkpoint. Preserve applicable source terms and the exact competition reference per artifact. This review did not reauthenticate all previously cited forum rulings; it therefore does not retain the blanket assertion that 100% of sources are permitted.

The earlier figures of 289,456 spectra and 138,299 identities likewise do not establish universal library coverage. This review lacks their bound source versions, deduplication rules and execution receipts. They remain historical source claims. New results must report unique identities under the same canonicalization and additional correct identities on a labelled panel.

## 2.3 Biological knowledge as an additional prior

GNPS can connect experimental spectra and structures. MetaCyc describes reactions and pathways; BRENDA enzyme relations; LOTUS biological occurrence; AlphaFold predicted protein structures. These relations have different evidence levels. A protein structure does not directly predict a small molecule's MS/MS spectrum or establish metabolite production. Without observed provenance, a candidate prior must not introduce an organism as an observed fact.

LightRAG can retrieve such relations with source references. It is not a new experimental measurement. Copies originating from the same publication do not count as independent confirmations. A missing knowledge file receives an availability status; a zero score must not imply biological refutation.

## 2.4 Schema, lineage and execution checks

The writer casts the Polars table to its required Arrow schema before writing Parquet. The schema follows the normative column order, data types, nullability rules and version hashes. The validator compares the files with their manifest, checks primary and foreign keys, and rejects training tables in inference mode. Its fixture deliberately changes the schema hash and file bytes. The private COCONUT pilot had a separate readback of 48 files. The contract, this bounded data output and full producer migration have separate evidence records.

```python
    arrow=frame.to_arrow().cast(expected)
    pq.write_table(arrow,path,compression='zstd',compression_level=3,row_group_size=65536,version='2.6')
```

[Normative schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/schema.json) · [Validator](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/validate.py#L22-L43) · [CPU contract evidence](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/138) · [Pilot readback evidence](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/reports/mass_factory_20261207/dataset_readback.json)
