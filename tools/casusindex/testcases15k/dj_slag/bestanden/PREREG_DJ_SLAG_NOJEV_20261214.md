# Prereg dj_slag v3 zonder JEV-samenvattingen (verbeterpunt 2), 14-12-2026 09:32Z, vóór er gerekend is

Vraag: verbetert de v3-ranker als de 12 JEV-kenmerken (z en gap van jev_model, ion, loss, contrast, for, against) eruit gaan?
Aanleiding: in v1 gaf weglaten op V 0,5462 tegen 0,5440 met; in v3 zitten ze er nog in.
Opzet als de L2_tims-toets: alleen U0 (1.162), config V2 (= v3), 5 folds x 3 herhalingen, buiten de vouw.
Armen: N = v3 (62 kenmerken); D = N zonder de 12 JEV-kenmerken (50); P1-3 = JEV-kolommen gepermuteerd binnen de stof (referentie).
Regel: D gaat door naar V als Delta(D-N) >= +0,002 en de ondergrens van het 95%-interval > 0. Anders stopt het; V blijft dicht.
V eenmalig (00-08, 819): leren op U0, gepaarde bootstrap D tegen N. Verwachting vooraf: rond nul.
