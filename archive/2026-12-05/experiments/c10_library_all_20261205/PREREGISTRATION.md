# C10: library cap 3 → all train spectra, class-1 screen. Pre-registration (Claude, 2026-12-04, before output; mission 0.45, issue #15)

**Change.** The production library uses at most 3 spectra per (identity, polarity), about 1.02 M rows. C10 uses every train spectrum, about 2.54 M rows. This is a spectrum-evidence change, so the plan sends it through a screen before the LB.

**Simulation (`c10_class1_screen.py`, Colab CPU).**
- **Queries:** the timsTOF spectra of the enveda-np-examples identities.
- **Hiding:** every enveda-np-examples row of those identities is removed from the library.
- **Panel:** the identities that keep at least one other-source row, so they are class 1 after hiding.
- **Arms**, on the same remaining rows:
  - `cap3`: the production priority rule, re-applied;
  - `all`: every remaining row.

**Metrics.** Production direct score; COCONUT ±30 ppm candidates plus the truth.
- MRR@25 of the truth by `library` (mean over spectra) and by `dmax`;
- top-1 hit rate;
- paired bootstrap of `all − cap3` (2,000 draws, 90%).

**GO (into one LB probe).**
- **Condition:** Δ MRR@25 (`library` **or** `dmax`) ≥ +0.005, lo90 > 0, and top-1 not lower.
- **LB probe:** V33a (or the best version at build time) with the library asset swapped for the all-spectra asset, and exactly that one change.
- **Runtime:** if the larger matrix does not fit the CPU notebook budget, the same probe runs as a GPU notebook. The library cosine goes onto the GPU as a sparse/dense matmul.
- **LB window:** base ± 0.010.

**Caveats (written before the result).**
- The rankers were trained on cap-3 library features. A ranker that sees more, and stronger, direct hits may shift. The LB decides.
- This tests class 1 only. Classes 2/3 are unaffected by construction, apart from the analog neighbours, which can only improve with more reference rows.
