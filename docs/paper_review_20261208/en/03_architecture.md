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
