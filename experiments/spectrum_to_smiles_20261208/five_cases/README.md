# Five cases step by step (companion to the C1-04 PDF, issue #148)

A Dutch PDF that walks five of the 45 R3DEV review cases from training spectrum to SMILES: C1-04, C1-10, C1-01, C2-08 and
C3-04. Each case covers:

* the measurement context, neutral mass and search window;
* the candidate path, the class and the dataset hits;
* the E5 decomposition and the BIO replay (E0);
* the orderings and the C104 swap;
* the structures, the features per step and the diagnostic fragments.

Every calculation cell runs at build time and asserts against the stored scores. All numbers are harness numbers on
R3DEV, not leaderboard numbers.

## Build steps

1. `build_extract_kernel.py` builds the Kaggle CPU kernel `develuse/casmi26-five-case-extract`.
   * Inputs: `develuse/casmi26-e5full-foldsafe` and `develuse/casmi26-spectrum-to-smiles-inputs`.
   * Outputs: `cases45_rows.parquet` and `cases45_check.json` (45/45 cases, 0 mismatches against case_evidence).
2. `node2_case_trace.py` runs read-only on node2. The program comes in on stdin and the JSON goes to stdout; nothing is
   written on node2. Prepend `CE_B64='<base64 of case_evidence.json>'`. It outputs:
   * acquisitions and peaks;
   * library spectra of the same structure;
   * candidate SMILES, kingdom bits and structure SVGs;
   * the C104 swap decision.
3. `build_five_case_pdf.py TRACE CHECK ROWS CASE_EVIDENCE OUT_DIR` writes the HTML. It uses pyarrow, no pandas. Print it
   to PDF with
   `chrome --headless=new --no-pdf-header-footer --print-to-pdf=OUT.pdf file://<OUT_DIR>/CASMI26_vijf_casussen_NL.html`.

The inputs and the PDF stay out of Git because they contain training-derived spectra and SMILES.

## Findings that go beyond the review table

* **C1-04:** k350 and k500 share the formula C52H80O24, so their |ppm| is identical. Mass changes cannot reorder them.
  * emax is 0 because entropy is computed only for the 32 best library rows per acquisition (`ENT_ROWS = 32`).
* **C2-08:** four of the five rankers prefer the truth. The documentation prior `pop_e1` decides for the isomer.
  * Dropping `pop_e1` entirely helps class 2 on the 45 views but hurts classes 1 and 3.
  * Damping only its spread within a formula group was tested afterwards (prereg bfaf1e27). On R3TRAIN it
    lowers the class mean at every damping strength and is not recommended; see `experiments/pop_coconut_20261208/RESULT.md`.
* **C3-04:** all spectral features are equal across the TG positional isomers. The class-3 `coconut` flag decides
  (0 for the truth by design, HX-00b; 1 for the catalogue isomers).
  * Both DAG ions needed for an sn-2 intensity rule are present in the spectra.
