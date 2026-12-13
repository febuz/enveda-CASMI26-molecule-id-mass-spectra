# Leer van de succesvolle openbare notebooks — diepte-analyse (zcode, 06-12)

Aanleiding: eigenaarsopdracht "vergelijk nog enkele succesvolle notebooks en leer". Zes openbare notebooks gedownload (code-only) en diep gelezen met drie parallelle lezingen. Aanvulling op `LEARNINGS_GOLD_NOTEBOOKS_PJMATHEMATICIAN_2026-12-04.md` en Claude's #1614/#1617.

## De ladder die we hebben gelezen

| LB | notebook (auteur) | nieuwe stap |
|---|---|---|
| 0,465 | frozen baseline (in de stack) | basispipeline |
| 0,487 | guhongbin extlib | externe bibliotheek-overlay |
| 0,488–0,495 | FR 3-25, P5-tail, buurnetwerk (+0,004), D-L1 | zie hieronder |
| 0,498 | APRIOR + UNIQ (goodpjw2008) | adduct-propensiteit + uniekheid |
| 0,500 | FR na P5 | volgorde van operaties |
| 0,505 | NPX + E180X (kozykappa) | NP-kennislagen |
| 0,509 | **47,7M virtuele natuurproducten** (ishankarnick) | dekking, margin-gated |
| 0,517 | V66AG (josepedrosolano) | tweemotorenstack |
| 0,520 | **formula-consensus overlay + ICE+GL-tail** (kozykappa) | bewijs-overlay |
| 0,521 | GLACIER-invoer incl. [M+Na]+ (één regel) | adductdekking |

## Wat écht werkte (met LB-delta's uit hun eigen ladder)

1. **Buurnetwerk tussen testmoleculen (+0,004 op 0,490).** Kanten tussen query's met modified cosine ≥ 0,6 (≥6 gematchte pieken), kantgewicht cosine⁴; elke buur levert zijn top-5 kandidaten op ranggewicht; kandidaatscore = Σ gewicht·Σ w·Tanimoto(kandidaat, bewijs); her-rangschikking `z(−ln rang) + 0,35·z(netwerkscore)`, rang 1 vast. Dit is analoge-propagatie bínnen de verborgen test — niet tegen een bibliotheek.
2. **47,7M virtuele NPs (+0,009 op 0,500).** Offline: alle 710k pool-structuren door de eigen 45 éénstaps-transformaties; producten die de pool nog niet heeft = `casmi26-vt0`. Op inferentie: massavenster −3/+4,6 ppm ≈ 2.800 rijen per query, score = FPNet-logit-priktdot + routeprior, top-50, dan neurale her-rangschikking van de eerste 40 met twee spectrum-structuur-transformatoren (0,125 + 0,375). Merge pas bij marge: binnenkomer mag pas vóór antwoord i als `s > z_i + 1,0` (rang 1: +1,5), max 10 invoegingen + 8 vullingen op rang 3–10, alleen op de sterke stratum.
3. **APRIOR (+0,003 op 0,495).** Eén LightGBM per adduct: structuur → adduct-propensiteit (Morgan-count-FP + zuur/base-SMARTS + descriptors), LL-her-rangschikking van rang 2–25 (λ 0,5), rang 1 nooit. Getraind op enveda-180-achtige 60k NPs — voor ons regels-clean te hertrainen op onze eigen 91k identiteiten.
4. **Formula-consensus overlay + ICE+GL-tail (0,517→0,520).** Overlay-signaal = 0,75·massascore(σ 5 ppm) + 0,50·formule-consensus(positiegewogen 1/√(1+i) in de top-10) + **1,10·docs** (citaties 0,46, LOTUS-herkomst 0,31, SID 0,13, bronbreedte 0,10); schaal 1,35; rang 1 alleen verdrongen door een uitdager op plek 2–4. ICE+GL daarna: basis 1/(i+1), elk λ 0,5, GLACIER-invoer H1N1 (echte [M+H]+, [M+NH4]+/[M−H2O+H]+ als proxy's onder de massagrens).
5. **GLACIER-invoer AS355 incl. [M+Na]+ (+0,001)** — letterlijk één regel (`H1N1` → `AS355`).
6. **FRNet-fragmentscore op rang 3–25 (+0,001 tot +0,002, meerdere bases).** Rang 1 ÉN 2 op slot; W = 3,0; fail-closed per molecule.

## Wat ook bij hen niet werkte (hun ablatielog, bevestigt de onze)

- **Eigen FPNet-retrain met offline +26,5 % Tanimoto: alle 7 varianten verloren op het LB (0,418–0,443)** — precies onze V39w-les.
- **APRIOR-G die rang 1 mocht veranderen: −0,039** — exact het bedrag van onze V39w-verliezen ook.
- GLACIER-gewicht 1,0→1,5: −0,053. Strengere overlay: −0,007. DreaMS-analoog: 0,500→0,472/0,423 (wij: NO-GO). E180X: nul-effect. UNIQ-varianten: allemaal 0,495 (nul).
- **Rang-1-bescherming is hun duurste les: een onbewaakte rang-1-verandering kostte −0,033.**

## De vijf structuurlessen voor onze lijn

1. **Het onderscheid dat alles verklaart: rang 1–2 beschermen, de staart (3–25) bewegelijk houden.** Alle winst zit in rang 3–25 met marge-toegang; alle grote verliezen komen van rang-1-beweging door zwakke signalen.
2. **Bewijs-lagen stapelen werkt alleen met rang-sloten en margins**, en de volgorde van operaties is zelf een knop (FR na P5 gaf +0,002; ICE+GL werkte pas ná de overlay).
3. **Structuur-afgeleide priors die je uit eigen trainlabels leert (APRIOR-stijl) zijn goedkoop en droegen +0,003** — portabel naar onze 91k identiteiten zonder regelsrisico.
4. **Het buurnetwerk is de enige hefboom die de verborgen test zélf gebruikt als bewijsbron** (analoge propagatie binnen de test) en gaf +0,004 — onze analoge-propagatielijn (C6/prvsiyan) keek naar de bibliotheek, niet naar de testburen.
5. **Dekking winnen kan, maar alleen margin-gated** (47,7M-les): de invoeging mag de ranglijst alleen verstoren met een bewezen marge, op het sterke stratum, met neurale bevestiging.

## Aanvulling na de derde lezing (dennis6886 + alexchilton, 06-12)

- **"Parent spectrum reranking" is geen MS1-vergelijking.** Het is de query-MS/MS tegen de opgenomen train.parquet-bibliotheekspectra van het **ouderstructuur** van elke virtuele kandidaat, met de biotransformatie-massaverschuiving toegestaan (modified cosine, regel-gebaseerd, ≥4 gematchte pieken). En het werkt alleen bínnen het virtuele venster: de bonus wordt daarna weer van de scores afgetrokken ("order only"), zodat de fusie met de pijplijn op hetzelfde signaal blijft. Fail-closed: bij een fout blijft de kale kanaalstand staan.
- **De complete alexchilton-ablatietabel (30+ rijen) bevestigt één patroon:** op hun bases bewoog alleen `w_mid` (gewicht van het neuraal signaal op rang 2–25) het bord (+0,004); RRF-offset 3→1 kostte −0,002; GLACIER-gewicht 1,5 kostte −0,020; een aangeleerde isomeer-re-ranker kostte −0,020/−0,021; N-1c-netwerk-LAM 0,25→0,50 kostte −0,004; zeven eigen FPNet-swaps verloren allemaal ondanks +26,5 % offline Tanimoto. Alles andere was vlak.
- **Kalibratie van beslisregels:** "dezelfde code kan ~0,002 per run verschillen" (tijd-guard-variantie bij hun) — verschillen onder ±0,002 zijn ruis; onze ±0,004-regels zijn dus correctly sized.
- **Offline panelen voorspelden het bord bij hen slecht**: het buurnetwerk scoorde offline −0,0033 maar +0,001 op het bord; FIORA-blend offline −0,0139. Ook hun offline-overwinningen vertaalden niet — samen met onze drie dev-naar-LB-missers is de les nu tweezijdig.

**Aanpassing van P2 (buurnetwerk)**: LAM **0,25** (niet 0,35/0,50 — 0,50 kostte bij hen −0,004), tau 0,6, ≥6 pieken, kantgewicht cosine⁴, vóór eventuele andere overlays, rang-1-slot, fail-closed. Bij alexchilton leverde precies die configuratie +0,001 op 0,487; in de ishankarnick-lijn stond hij op 0,35 met rang-1-slot binnen een +0,004-stap.

## Concreet voor ons (voorstellen, nog niet besloten)

- **P1 (goedkoopst, panel-testen eerst): APRIOR-stijl adduct-propensiteit uit eigen train.parquet**, rang 2–25, rang 1 vast, λ 0,5 — hetzelfde patroon als hun +0,003.
- **P2: buurnetwerk binnen de verborgen test** (modified cosine ≥ 0,6 tussen onze 400 query-spectra, top-5-buurbewijs, 0,35-z-mix, rang 1 vast) — hun +0,004; panel op DEV met dezelfde metrics als het engine-2-bewijs.
- **P3 (na V39x/FraGNNet-gating): margin-gated virtuele-dekking-laag** volgens het 47,7M-recept.
- **Niet doen**: rang-1-open overlays, sterkere GLACIER-gewichten, eigen FPNet-retrains op offline-metriek, DreaMS-herhalingen — hun log en de onze vallen daar samen.
