# PREREG dj_slag wisselmodel voor plaats 1 — eenmalige lezing van set V

Vastgelegd op 2026-12-14T12:01Z (claude, casusindex), vóór de lezing van V.

## Wat wordt getoetst
Bovenop dj_slag-v3 (ingezonden 14-12 08:51Z, V 0,5494) komt een wisselmodel voor plaats 1:
- LightGBM met 3 klassen (plaats 1 juist / uitdager juist / geen van beide), per molecuul de top 5 van v3 als uitdagers;
- kenmerken: de 60 v3-kenmerken (verschil, uitdager, plaats 1), v3-scoreverschillen, rangen binnen de lijst, en bewijs per kandidaat (42 verliezen en diagnostische ionen uit het spectrum × heeft de kandidaat de groep, bewijs.py);
- geleerd op alle 1.873 leermoleculen (U0 + R3DEV, v3-scores buiten de vouw), 3 seeds, 400 rondes;
- vaste beslisregel: wissel naar de uitdager met de grootste verwachte winst als p_uitdager·(1 − 1/rang) > 0,5·p_plaats1.

Twee armen:
- **A**: het schild van v3 (libmax ≥ 0,70) blijft staan; daar wordt nooit gewisseld.
- **B**: ook onder het schild mag gewisseld worden.

## Stand buiten de vouw (leerset, vóór V)
- A: U0 +0,037 [0,028; 0,047], R3DEV +0,021 [0,008; 0,036].
- B: U0 +0,086 [0,072; 0,101], R3DEV +0,028 [0,011; 0,045].
- Voorbehoud B: de U0-antwoorden zijn uit de bibliotheken gemaskeerd, dus op U0 kan een bibliotheektreffer nooit het antwoord zijn. De U0-winst van B is daardoor opgeblazen.

## Beslisregel (vast)
1. Kies **B** als V(B) − V(v3) ≥ +0,005, de ondergrens van het 95%-interval (groepsbootstrap) > 0 en V(B) ≥ V(A).
2. Anders **A** als V(A) − V(v3) ≥ +0,005 en de ondergrens > 0.
3. Anders blijft v3 ongewijzigd.

Set V wordt één keer gelezen met wissel_v.py; er is daarna geen afstemming op V.

## Bestanden (node2, knight1/casusindex_nbextra_20261214)
- wissel_v.py sha256 bb2a56cc925a9efeb05961160caef897caef8295382e0fa98bc0cf3c5028382c
- bewijs.py sha256 7367b2d5a2b345485711967b06d1286ca8264fd4a478b2977c6b421796073889
