# Prereg dj_slag + L2_tims (verbeterpunt 4), 14-12-2026, vastgelegd vóór er iets is gerekend

Vraag: verbetert het timsTOF-model L2_tims als kenmerk de dj_slag-ranker?

Kenmerk: L2_tims-score per kandidaat (top 250 van E5), binnen de stof als z-score en afstand tot de beste (mono +1/-1),
precies zoals isdb_cols in v3/step1.py. Elke stof wordt gescoord met het cv5-foldmodel dat die stof NIET zag
(fold = cv5_folds.metric14 = group_key van de stof). Recept foldmodel = recept van de ingezette bundel (alleen refit_full verschilt).

Lekcontrole vooraf: L2_tims alleen (R2.single) op U0. Ligt die duidelijk boven de cv5-OOF van de T-laag of boven 0,30,
dan stopt de toets (lek).

Leerset: alleen U0 (1.162; allemaal timsTOF). R3DEV blijft eruit (antwoordsleutels niet lezen, 0 timsTOF).
Armen, config V2 uit step1, 5 folds x 3 herhalingen, buiten de vouw op U0:
  N    = v3-kenmerken (incl. ISDB z/gap)
  T    = N + z_tims + gap_tims
  S1-5 = N + L2_tims gepermuteerd binnen de stof (schijnarm, 5 seeds)
Beslisregel (vooraf): T gaat door naar V als (a) Delta(T-N) >= +0,003, (b) ondergrens 95%-bootstrap (groep) > 0 en
(c) Delta(T-N) groter dan de beste schijnarm. Anders stopt het en wordt V niet geopend.
V (00-08, 819, open): eenmalig, leren op U0, gepaarde bootstrap T tegen N. Rapport met trein/OOF-kloof.
Verwachting vooraf: klein of nul (de 12 v4-iteraties en de extra CAS9-koppen waren nul). Geen inzending zonder
exacte-sha-benchmark van het notebook, busbericht en guard.

## Wijziging 1 (09:26Z, vóór er een arm draaide; V niet geopend)
De lekgrens 0,30 was zonder referentie gekozen en stopte de toets (L2_tims alleen op U0: 0,532). Binnen de E5-top-250 scoren
losse signalen vanzelf hoog: cas9_bi 0,559, cas9_jepa 0,577, fp_mlp 0,568, ums 0,475. Vervangen door een directe lektoets
(diag_leak.py, 300 U0-stoffen): uitgehouden foldmodel 0,531 tegen een foldmodel dat de stof wél zag 0,721. De toewijzing klopt,
geen lek. De beslisregel (a, b, c) voor de armen blijft ongewijzigd.
