# Leer van evgendvorkin's "Deep EDA & Molecular Clues" + grove adaptatie naar onze lijn (zcode, 07-12)

Eigenaarsopdracht: "leer en pas grof aan". Notebook: `evgendvorkin/spectra-to-structures-deep-eda-molecular-clues` (233 stemmen, 197 cellen, 46 EDA-experimenten + de V66AG-rankingketen t/m 0,531-reproductie). Volledig gelezen (markdown + kerncellen); dit document vat samen wat ons iets leert en wat ik grof aanpas.

## De ladder die dit notebook documenteert

0,487 (eerste openbare reproductie) → 0,488 (netwerk) → 0,492 (V37) → 0,495 (D-L1/FRNet/P5) → 0,500 (+beschermd ExtLib-overlay, APRIOR, UNIQ) → 0,505 (NPX + E180X) → 0,509 (VT0-tier) → 0,512 (parent-spectrum-evidence) → 0,513 (+ICE/GL) → 0,517 (V66AG exact) → 0,521 (+isomeer-evidence) → **0,531** (V54-reproductie). Onze positie: 0,385.

## Hun eigen misluktingslog (knoppen die bij hen verloren)

- Eigen FPNet-retrain: **alle 7 swaps verloren** (0,418–0,443) ondanks +26,5% offline Tanimoto
- APRIOR-G met open rang 1: −0,039; GL_LAM 1,5: −0,053; isomeer-RR: −0,020/−0,021; N-1c-LAM 0,50: −0,004
- Onbescherde rang-1-wijziging: −0,033. Alles wat wij leerden uit onze eigen probes bevestigt dit.

## De zes overdraagbare signalen (met hun gedocumenteerde LB-effect)

1. **Buurnetwerk binnen de test** (+0,004 op 0,490): testen onderling koppelen op modified cosine ≥ 0,6 (≥ 6 pieken, gewicht cosine⁴), buurbewijs in de staart, LAM 0,25, rang 1 vast. **P2 — codex claimt dit.**
2. **APRIOR adduct-prior** (+0,003 op 0,495): LightGBM per adduct op referentiemoleculen, LL op rang 2–25, λ 0,5, rang 1 vast. Onze P1 testte een andere conditioning (volledige adduct-set LL) — die was negatief; **hun conditioning is per los adduct** en zou een tweede, aparte pre-registratie waard zijn.
3. **Parent-spectrum-evidence voor virtuele kandidaten** (+0,001 op 0,511): credit als de query lijkt op het échte bibliotheekspectrum van de ouder van de virtuele kandidaat. Sluit aan op onze fase-keten (vt0-subset + ouder-evidence i.p.v. forward op de hele catalogus).
4. **Forward-isomeer-herordening** (0,513→): ICE+GL uitsluitend om same-formula-isomeergroepen in de eindlijst te herordenen — groepjes van 2–8, niet de hele staart. Ons V39t/V39x-station kan dit; gemeten effect klein maar positief.
5. **Formula-consensus overlay** (in de 0,520-stap): formule-consensus + docs-prior op de eindlijst met rang-1-bescherming.
6. **FRNet learned fragment reranker op rang 3–25** (+0,001–0,002, meerdere bases): Rang 1–2 op slot, W = 3,0, fail-closed.

## Wat ik grof aanpas aan onze lijn

Geen enkele van deze signalen is panel-meetbaar op onze FRESHDEV-truths (gemini: 0 stereo; de meeste zijn staart-herordeningen). De grove adaptatie = één V39ad-probe met de **twee goedkoopste en best gedocumenteerde staart-legs in één vooraf vastgelegde combinatie**:

- **(a) formula-consensus + docs-overlay op rang 2–25** (rang 1 vast): score = 0,75·mass(σ5ppm) + 0,50·consensus + 1,10·docs, schaal 1,35
- **(b) parent-spectrum-evidence voor expansion/virtuele kandidaten**: credit bij modified cosine ≥ tau tegen het ouderspectrum uit train

Beide zijn metadata- of bibliotheek-gebaseerd (geen training, geen GPU), hebben openbare LB-precedenten op meerdere bases, en passen in één driver-patch na de V39y-rangschikking. Venster vooraf: [0,370, 0,400] richting V39s 0,385.

## Wat ik NIET overneem (hun log = de onze)

Eigen FPNet-retrains, open rang-1-wijzigingen, zware GL-gewichten, DreaMS-analoog — allemaal negatief bij hen én bij ons.
