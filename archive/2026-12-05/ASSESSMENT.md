# CASMI archive, 5 December 2026

The inventory covers the 3,665 tracked files in main at `41daab1887b204d8a0f596dda4a04585d3589ab6`. For a row marked `archive`, its path relative to this directory is its original path. For `active`, its path is relative to the repository root. Git blob IDs identify exact bytes and Git modes preserve executable permissions. The old README is here alongside the historical tree.

## Basis for retention

The official competition readback identified V33a as the best scored submission and V39s as the latest submitted variant awaiting a score. Their source notebooks, build inputs, canonical release modules and Kaggle input declarations stay together. The Engine 2 lab is the current notebook for comparing engines. The 42 recent CASMI kernels visible on the authenticated account with last-run times since 3 December were all terminal. Remaining development included Engine 2 proof work in the ZCode checkout, a watcher for V39t in its separate takeover branch, and investigation of the FraGNNet Colab pilot. The ZCode and takeover branches keep their separate source histories.

The daily controller and observatory were running. Daily submission-slot and class-metric services were loaded. The submission guard scans historical review JSON and official receipts in place. The daily paper worker uses manuscript source, figures and the latest tracked complete DOCX. Those dependencies account for much of the material still outside the archive. Some Kaggle inputs are mounted from the account at execution time. The metadata in each package retains those references.

The older shared main checkout and sibling worktrees contain unpublished changes, local data and live service paths. The archive covers the versioned project. It excludes private local-only data and other worktrees. Node2 could not be reached during the assessment. Its local process state was unavailable.

## Reproduction

The retained Engine 2 contract builder expects `reports/team_reintegration_20261205/v39s/embedded/numeric_contract.py`. The original main revision omitted this input. The copy at the expected path matches both the module embedded in V39s and the tracked competition contract, SHA-256 `48f93bafacaf09f9498b27b66833a09df7658b128c1d9eb7a551ca35e3adb5c6`.

## Verification

The cleanup retained 428 original files in place and moved 3,237 into this directory. The inventory was checked against the baseline Git tree, the staged Git tree and the bytes and executable modes on disk. Offline rebuilds of V33a, V39s and the Engine 2 contract notebook reproduced their original SHA-256 values. The canonical metadata resolver found both competition notebooks, and both release-module hash pins matched. All 19 daily-controller and class-registry tests passed. Repository test discovery skips the archive. No competition submission or model run was part of these checks.
