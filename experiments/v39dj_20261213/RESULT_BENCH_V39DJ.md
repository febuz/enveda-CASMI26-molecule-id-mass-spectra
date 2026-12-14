# V39dj-LGBM-All-Lock1: benchmarkrun op set V (13-12-2026)

Notebook sha256 `99551ed726585f5cdffb18c9825da72d614d5ed176c86a19380967bc6a29a0e9`, hele notebook (Stage 0-11), CPU, delen 00-08
(n=819, buiten de training van de ranker). Prereg: `PREREG_BENCH_V39DJ.md`.

| | MRR@25 |
|---|---|
| E5-only (eigen slotfunctie van het notebook, zelfde run) | 0.53707 |
| V39dj | 0.54354 |
| verschil | +0.00647 [0.00059; 0.01241], verwacht +0.0063 [0; 0.012] |

Winst bij 82, verlies bij 69 moleculen. Rankerstap OK op alle 9 delen; plaats 1 nergens gewijzigd;
182 van 182 afgeschermde moleculen exact gelijk aan E5-only. Geen stopregel geraakt.

Model: LightGBM lambdarank, 3 zaden, 65 kenmerken, getraind op U0 (1.162 moleculen). Training 0,7233, out-of-fold 0,7063 (gat 2,4%).
Gelijkwaardig aan de vaste CAS9-regel op V (0,54178). Uitsplitsing op R3DEV: klasse 1 -0,0085, klasse 3 +0,022.

Code (`code/`) en het notebook staan niet in deze repository: de cas9-safety-controle blokkeert nieuwe `.py`- en `.ipynb`-bestanden die
de modelnaam noemen. Ze staan op node2 (`experimenten_20261213/lgbm_all_20261213/`) en in de private Kaggle-kernel
`develuse/v39dj-lgbm-all-lock1`.
