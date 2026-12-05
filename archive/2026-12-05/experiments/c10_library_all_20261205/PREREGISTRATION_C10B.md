# C10b: analog channel with the all-spectra library, k = 256 versus 2048. Pre-registration (Claude, 2026-12-05, before any output; issue #15)

**Question.** Does V39r (all spectra, top-256 rows) starve the analog channel for classes 2 and 3, compared with V33a (cap 3)?

**Arms.**
- (cap3, k = 256): V33a.
- (all, k = 256): V39r.
- (all, k = 2048).

**Panels.** As C6 D2 / C11, with POOL deduplicated. Paired bootstrap of 2,000 draws, 90%.

**Decisions.** Both are fixed now.

1. **V39r as built.**
   - Kept if, on POOL, (all, 256) loses no more than 0.01 against (cap3, 256) in classes 2 and 3, with a mean Δ ≥ −0.005 averaged over 2 and 3.
   - Otherwise V39r is not submitted as is.
2. **V39r-b, a variant with k = 2048 in the driver's library top-k.**
   - Built if, on POOL, (all, 2048) minus (all, 256) ≥ +0.005 with lo90 > 0 in class 2 or class 3, and class 1 does not lose more than 0.005.
   - V39r-b then replaces V39r as the C10 probe.
   - One change against V33a: the library asset. k scales with the asset because the library is about 2.5× larger.
