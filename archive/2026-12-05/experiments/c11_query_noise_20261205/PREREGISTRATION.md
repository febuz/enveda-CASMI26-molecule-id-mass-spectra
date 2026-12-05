# C11: query-side noise floor. Pre-registration (Claude, 2026-12-04, before any output; mission 0.45, issue #15)

**Change.**
- Only the query spectra change: peaks below f × the base peak are dropped before `spectral_matrix`.
- Production uses f = 0.005 for both library and query. The library stays production cap 3, unchanged.

**Motivation.** NOISE-1: 92.6% of test peaks lie below 1% of the base peak (timsTOF).

**Arms.**
- f ∈ {0.01, 0.02, 0.05}, each against 0.005.
- **Primary: f = 0.02.** f = 0.01 and f = 0.05 are secondary, reported with a multiplicity caveat.

**Panels.**
- The same as C6 D2: TIMSDEV (timsTOF only), NP-DEV, and POOL deduplicated by key.
- Metric-key hiding:
  - class 1: only the query's own rows hidden; direct `library` MRR@25;
  - class 2 and class 3: production analog-alone MRR@25.
- Paired bootstrap of 2,000 draws, 90%.

**GO (one LB probe).**
1. On POOL at f = 0.02, class 2 or class 3: Δ ≥ +0.005 with lo90 > 0.
2. No class (1, 2 or 3) loses more than 0.01.
3. The TIMSDEV direction must not be negative in the class that passes.

**Probe.** The best base (V33a, or V39r if that scores higher), plus the query floor at 0.02 in the driver's query `spectral_matrix` call only. One change. LB window: base ± 0.010.

**Caveat.** The rankers were trained on 0.005-floor features. The LB decides.
