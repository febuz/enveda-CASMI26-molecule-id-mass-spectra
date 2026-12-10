# 3. Architecture before the first selection

## 3.1 The decisive boundary

Claim C06. A downstream model cannot evaluate a structure that never reaches its input. This is a data-flow limitation, not an inherent limitation of subprocesses. A subprocess can read a correct shared table; in-process code can still bind it too late. In the inspected finalist builder, stage 5 calls casmi_final.main() before binding e5_dump.parquet to CTX. This order does not establish candidate construction before the first cutoff.

The intended design opens one candidate registry before catalogue selection starts. Library retrieval, analogue search, virtual transformations and M7 insert structures into it. Each relation preserves original SMILES, full-structure identity, metric group, source, possible parent and generation action. Computed features and a frozen selection policy follow. On labelled data, measure truth retention before and after each cutoff.

## 3.2 Required scorers and missing values

Claim C07. A required model must stop when weights, required features or requested predictions are unavailable. Score tables use molecule_id and structure_id; duplicate keys, unknown structures and unexplained missing rows are contract violations. Avoid glob-first file selection without version checking. A manifest records the bytes actually consumed, including large files. A list truncated to 500 filenames does not provide complete lineage.

An optional channel may be absent when the ranker was trained for that condition and receives an explicit availability mask. This differs from a measured zero score. Generic nan_to_num hides the distinction. The current allowance that zero-fills a small proportion of missing panel features therefore does not meet the intended mandatory contract.

The neighbour network must read the actual ms2_mzs and ms2_normalized_intensities columns. Empty defaults for unknown column names may silently disable a module. Remove self-edges between spectra of the same molecule and limit contributions from correlated neighbours. Label test-test propagation as transductive inference and check applicable competition conditions.

## 3.3 Two levels and correct export

Full structures remain separately scoreable within each metric group. Select a representative using available structural evidence and record unresolved stereochemistry. Then rank metric groups for at most 25 slots. A larger group does not automatically receive additional votes merely because it contains more stereoisomers.

Export follows the exact molecule_id order of sample_submission.csv. Multiple spectra for a molecule produce one row. Missing or extra IDs, invalid SMILES and duplicate metric keys are errors. Successful AST parsing establishes syntax only: the JSON tokens true and false are valid Python names but cause NameError when undefined. Therefore also execute the generated configuration in a clean Python process.

## 3.4 Join scores before ranking

The replay joins every score on `(_group, cand_key)` in the legacy panel. `validate="1:1"` catches duplicate candidate rows and the null check exposes a missing mandatory score. The v1 migration scores by candidate identity, aggregates acquisitions explicitly, and retains `structure_id` until the exact structure is chosen. The draft uses M9 top-100 construction before final ranking. The draft exporter sorts query IDs and chooses the first registered SMILES per metric key. Exact sample IDs, output order and the best supported full variant require a separate end-to-end check.

```python
    panel = panel.join(ranks, on=pair, how="left", validate="1:1")
    if panel["s_E1U"].null_count():
        raise ValueError("Stored meta-ranker does not cover the paired replay pool")
```

[Candidate construction and matrix](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2511) · [Query aggregation](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L183-L226) · [Paired replay code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/collect_cases.py#L140-L151) · [Draft export and evidence](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/140) · [Export contract](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2698-L2733)
