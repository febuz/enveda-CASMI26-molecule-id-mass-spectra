# PREREG: LightGBM-ranker op alle modelvoorspellingen en invoerkenmerken (lock-1)

Vastgelegd vóór de eerste training en vóór elke meting van deze ranker. Opdracht eigenaar 13-12 ca. 17:10Z.

## Opzet
- Basis: E5-volgorde (V39cu, LB 0,383). Plaats 1 van E5 blijft bij elk molecuul staan.
- Schild: als max(library, emax, dmax) >= 0,80 in de lijst van het molecuul, blijft de hele E5-volgorde.
- De ranker herordent kandidaten op E5-rang 2..100; daarna top 25.
- Score: z(E5) + w * z(LightGBM). w uit {0,25; 0,5; 1; 2; alleen LightGBM}, gekozen op de out-of-fold-scores van de trainingsset alleen.
- Kenmerken: losse modelscores (E5-onderdelen, fp-MLP, fragmentatie, bibliotheek, CAS9 bi en jepa, JEV-families), elk als z en afstand tot het maximum binnen het molecuul, plus invoerkenmerken uit de spectra (adduct, mode, instrument, precursor-m/z, botsingsenergie, aantal spectra en pieken).
- LightGBM lambdarank: num_leaves 15, max_depth 4, min_data_in_leaf 200, lambda_l2 20, lr 0,03, feature_fraction 0,7, bagging 0,8, 300 rondes, 3 zaden.
- Eindmodel: getraind op U0 alleen (1.162 moleculen), zodat set V een meting buiten de training blijft.

## Meting
- MRR@25 op het label, gepaarde bootstrap op group_key, 10.000 trekkingen, zaad 20261213.
- Harnascontrole eerst: E5 op U0 = 0,68769 en de V39dh-regel op U0 = 0,69364 (Gemini, top_improvements_simulation).
- Armen: A = E5; B = V39dh-regel (z(E5) + 0,31 * 0,5 * (z(bi) + z(jepa)), plaats 1 vast, schild 0,80); C = deze ranker; C0 = deze ranker zonder invoerkenmerken (alleen rapporteren); D = deze ranker zonder slot en schild (alleen rapporteren).
- Richtingen: U0 -> V 00-08 en V 00-08 -> U0. U0 -> R3DEV alleen rapporteren (subrankers hebben R3DEV in hun verleden).

## Poort voor een slot
1. C min A: ondergrens van het 95%-interval boven 0 in beide richtingen.
2. C min B: puntschatting niet onder 0 in beide richtingen.
Wordt 1 niet gehaald, dan geen inzending. Wordt alleen 2 niet gehaald, dan meld ik dat en beslist de eigenaar. Er wordt na de meting niet bijgesteld tot de poort gehaald is.

## Grenzen
Winst van rangschikkers op open sets is vandaag vijf keer niet overgedragen naar de leaderboard (V39cv 0,370, da 0,377, db 0,371, cz 0,357 tegen cu 0,383). Met plaats 1 vast is het mogelijke verlies kleiner, de mogelijke winst ook.
