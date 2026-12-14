# Prereg dj_slag + netwerk binnen de testset (verbeterpunt 1), 14-12-2026 09:43Z, vóór er gerekend is

Vraag: helpt de buursteun van spectraal verwante stoffen in dezelfde set als kenmerk van de v3-ranker?
Netwerk: build_neighbor_network uit de repo (experiments/riskon_uncapped_review_20261209/shared_matrix_runtime.py, de versie
die ms2_mzs leest), min_cos 0,6, min 6 gedeelde pieken, alleen binnen de set (U0 met U0, V met V), zoals op de verborgen test.
Buursteun per kandidaat = apply_neighbor_propagation: som over buren van gewicht_rand x 1/(1+i) als de kandidaatsleutel in
de top 10 (E5-volgorde) van de buur staat. Kenmerken: log1p(steun) en z binnen de stof (mono +1).
Opzet en regel gelijk aan PREREG_DJ_SLAG_TIMS (sha ea810778): alleen U0, V2, 5 folds x 3, armen N, B (= N + buur), S1-5
(buursteun gepermuteerd binnen de stof). B naar V als Delta >= +0,003, ondergrens > 0 en boven de beste schijnarm.
Kanttekening vooraf: in U0 en V zijn buren verschillende stoffen; als de verborgen test dezelfde stof meermaals bevat, kan het
effect daar anders zijn. Verwachting: klein.
