# Prereg dj_slag v4 AutoML (H2O, ~5000 kenmerken), 14-12-2026 10:25Z, vóór er gerekend is

Opdracht eigenaar 14-12: set met ~5000 kenmerken (precisie omlaag, float64 alleen voor massa, continue variabelen naar 5 bins
en/of z-scores, stofklasse-dummies en kennisgraafrubricaties), getest met H2O AutoML (>= 3 uur) op 1 Kaggle-GPU-sessie,
geïntegreerd als featurebouwer van dj_slag v4. Onderzoek, geen inzending vandaag.

Data: dataset develuse/casmi26-dj-slag-v4-featurestore (privé). U0 (1.162 stoffen, 290.500 kandidaten, label + fold =
S.folds(gk,5,0), dezelfde folds als de N-arm van vandaag), V (819 stoffen, ZONDER labels). R3DEV niet.
Uitgesloten kolommen: group_key, pool, truth_rank_pool, cov_class, fold als kenmerk; library/emax/dmax alleen voor het schild.
Kenmerken (featurebouwer djfeat_v4 in het notebook): v3 62; ruwe signalen (float32, massa float64); z en 5 kwintiel-bins per
signaal binnen de stof; vraagkenmerken; 27cat L1-L4- en ClassyFire/NPClassifier-dummies met 'onbekend'; overeenstemming met
de E5-top-10 per niveau; Morgan-bits (r2, 2048). Zeldzame dummies/bits (< 300 rijen in U0) vallen af; plafond 5000.
Armen (zelfde folds, U0 buiten de vouw):
  L  = LightGBM lambdarank, v3-config (V2, 3 seeds, init -ln(rang)), v3 62 kenmerken (referentie in hetzelfde notebook)
  A  = H2O AutoML op v3 62 (45 min)
  B  = H2O AutoML op de volle set (3 uur)
Score: MRR@25 met final_order (plaats 1 vast, schild libmax >= 0,70), primair logit(p) - ln(rang), ook p alleen.
Regel: B gaat naar V (scoren op node2) als Delta(B - L) >= +0,005 (teamgrens, zie Codex) en ondergrens 95%-interval
(bootstrap per stof) > 0. Indicatief ook Delta(B - A) (effect van de kenmerken) en Delta(A - L) (effect van de leerder).
Kanttekening vooraf: AutoML kiest zijn leider op dezelfde folds, dus de OOF van A en B is licht optimistisch; Codex mat op de
kleine set +0,0014 met geneste folds. Verwachting: klein, mogelijk winst in klasse 3.
