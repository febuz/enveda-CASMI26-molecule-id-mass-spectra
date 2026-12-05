# V39n: V39m + PubChem window filter fix (pre-registration, 2026-12-04, before any V39n output)

- **Owner instructions, 04-12:** "Het MOET boven 0,40 komen, onderzoek harder" and "Fix de pubchem venster filter".
- **Issue:** #15.
- **Builder and submitter:** Claude.

## Diagnosis

The X7 PubChem channel brings a ±10 ppm window of the own PubChem layer (median about 4–11k structures) down to 300 candidates. Both selection steps were biased towards well-known compounds:

1. Windows larger than 30,000 rows were first cut to the 30,000 best-documented rows (`pop` = ln SID + ln PMID). This happened before any spectrum evidence.
2. The 300 survivors were chosen by z(FPNet prob-Tanimoto) + 0.3·pop.

Why this is the likely failure on the hidden test:

- **LB evidence:** V39e/V39f added a knownness term and lost **−0.031** on the public LB (AUDIT 03-12 12:50 UTC). The hidden test is Enveda's own plant-extract measurements; well-documented decoys get pushed above less-documented truths.
- **Biased selection set:** popw 0.3 was chosen on FRESHDEV (V14: DEV +0.016). FRESHDEV truths are reference standards from public libraries, so they are biased towards known compounds. On the LB, V14 gave +0.003, which is noise.
- **Never tested:** the FP-only shortlist (idea P2) was withdrawn on 30-11 because its premise rested on visible-test locks. It was never measured on the LB.
- **Unrecoverable loss:** a truth dropped here can never be ranked. The final rankers only see the shortlist.

## Change (selection only, same budget)

- **Shortlist:** `--pubchem-k 300 --pubchem-popw 0 --pubchem-k2 0`. The top 300 are chosen by FPNet probability-Tanimoto alone (previously `150/0.3/300`).
- **Cap:** the pre-FP window cap goes from 30,000 to 150,000 rows. Above 150,000 the pop sort is still used, but only for extreme windows.
- **Unchanged:**
  - the final ranking, including the existing w_pop 0.15 on every candidate's pop;
  - the E5 rankers, BIO5 0.28, the catalogue and expansion pools;
  - the V39m FP raw-SMILES fix.
- **Isolation:** V39n − V39m measures the filter alone.

## Expectation (fixed now)

- **Uncertainty:** the direction is uncertain. FRESHDEV cannot judge it, because it is biased.
- **Window relative to V33a 0.385:** [−0.010, +0.030], so [0.375, 0.415]. The point estimate is +0.006, about 0.391.
- **Decision rule:**
  - Keep the FP-only filter in the final line if V39n ≥ V39m + 0.004, one public molecule.
  - Drop it if V39n ≤ V39m − 0.004.
  - Treat anything in between as a tie; the simpler policy stays.
- **Version rule:** V40 is unlocked only by an official ≥ 0.390.
- **Runtime:** larger windows are now FP-scored, which adds at most about 22 s per extreme window. The budget is 27,000 s; V33a took about 85 min.
- **Output check before submit:**
  - 400/400 molecules, 0 degraded, no pandas, submission and detail consistent;
  - `pubchem_median_per_molecule` stays about 300.
