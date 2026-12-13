# Colab examples for the unified CASMI26 notebook

Each example runs the cells of `../casmi26_unified_m1_m9.ipynb` up to one stage (single source of truth) and then shows that stage. Debug sizes by default (`CASMI_DEBUG=1`).

Colab: add the secret `KAGGLE_API_TOKEN`; the unified notebook comes from Drive (`MyDrive/casmi26_unified_colab/`) or from the private repo (secret `GITHUB_TOKEN`). Regenerate with `python build_examples.py`.

| notebook | stage | Colab |
|---|---|---|
| `00_setup_and_data.ipynb` | Setup and real data (cells 2-5) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/00_setup_and_data.ipynb) |
| `01_queries_and_spectra.ipynb` | Queries, spectra and M1 (cells 2-9) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/01_queries_and_spectra.ipynb) |
| `02_library_and_modules_M2_M6.ipynb` | Shared library and modules M2-M6 (cells 2-29) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/02_library_and_modules_M2_M6.ipynb) |
| `03_m7_constraints_funnel.ipynb` | M7: seven frameworks, rules and the reduction funnel (cells 2-37) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/03_m7_constraints_funnel.ipynb) |
| `04_m8_snas_neighbours.ipynb` | M8 = SNAS: spectral neighbours and analogue support (cells 2-41) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/04_m8_snas_neighbours.ipynb) |
| `05_m9_top100_natural_order.ipynb` | M9: top-100 candidate construction, energy chemistry and natural order (cells 2-45) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/05_m9_top100_natural_order.ipynb) |
| `06_fusion_validation_audit.ipynb` | Fusion, validation, ablation and audit (cells 2-60) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/ccr-64a96748-e3qtj3/notebooks/unified_m1_m9/examples/06_fusion_validation_audit.ipynb) |
