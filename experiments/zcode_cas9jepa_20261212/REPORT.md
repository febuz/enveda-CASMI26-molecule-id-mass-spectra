# REPORT: draagt cas9_jepa bij, en is een specifiek voorspelhoofd nodig? (zcode, 13-12 2026)

Antwoord op de eigenaarsvraag (12-12: "bewijs leveren of het wel of niet bijdraagt"; 13-12: "is op basis van de
laatste resultaten een specifiek voorspelhoofd nodig?"). Protocol en beslisregel staan bevroren in
`PREREGISTRATION.md` (met amendementen 1-3, alle vóór enige uitslaglezing). **Kort: ja voor het JEPA-hoofd, nee
voor het extra forward-MS2-hoofd.**

## Uitvoering

* Paneel: set U, restklasse 0, shards 00-34, **1.163 moleculen**, E5-top-100 per query (124.704 rijen; bij 1.119
  van de 1.163 zit de waarheid in de top-100). Shards 35-44, set V, U-klassen 1-2 en R3DEV ongelezen.
* **Routecorrectie (amendement 3).** De eerste kenmerkrun met het eindcheckpoint was ongeldig (MHA-fastpath aan in
  plaats van uit; stappen-CE als onbekend in plaats van lijstgemiddelde) en is verwijderd zonder een enkel
  ablatiecijfer te lezen. De gecorrigeerde route (`cas9jepa_common.py`) staat pariteit toe: tegen de onafhankelijke
  implementatie van Claude (`cas9_rerank.py`, ep18, 6 U0-moleculen, 600 kandidaat-structuren) is de grootste
  afwijking in `cas9_bi` en `cas9_jepa` **3,0·10⁻⁷** (`parity_k1.py`); met de fastpath aan was dat 0,58-0,62.
  Checkpoints: `cas9.pt` (sha16 4b8ca9ebe6aaba03), `forward_ms2.pt` (sha16 7b603120cd5569d7), strikte
  `load_state_dict`.
* Model: LightGBM lambdarank met de bevroren hyperparameters, 5 identiteitsfolds, MRR@25 op de geherordende
  top-100, gepaarde identiteits-bootstrap (2.000×, seed 20261212).

## Armen (primair, bevroren pijplijn)

| arm | kenmerken erbij | MRR@25 | Δ tegen A0 | ondergrens 90% |
|---|---|---:|---:|---:|
| A0 | basis (69 E5-kolommen) | 0,7590 | – | – |
| A1 | + cas9_bi | 0,7834 | +0,0244 | +0,0160 |
| A2 | + cas9_jepa | 0,7978 | +0,0388 | +0,0308 |
| A3 | + beide | 0,7976 | +0,0386 | +0,0302 |
| A4 | + cas9_fwd | 0,7699 | +0,0109 | +0,0040 |
| A5 | + alle drie | 0,8006 | +0,0416 | +0,0323 |

Alle vijf de armen halen de beslisregel (puntschatter positief én ondergrens > 0): de CAS9-blokken dragen bij.

## Hoofd-vraag (amendement 1)

* **JEPA-hoofd: ja.** A2 en A3 halen de regel én voegen meer toe dan A1: marginaal A2−A1 **+0,0144
  [+0,0074]**, A3−A1 +0,0142 [+0,0073]. De conditiebewuste voorspelling (adduct/CE) is meer waard dan de
  kale bi-embedder-overeenkomst.
* **Forward-MS2-hoofd: nee, als toevoeging.** A4 alleen haalt de regel tegen A0, maar A5 voegt boven de beste van
  A1-A3 maar **+0,0028 [−0,0043]** toe — de ondergrens onder nul. Bij gelijke puntschatters is het kleinere model
  de voorkeur (amendement 1). Dit past bij de onafhankelijke uitslag van Claude 1907 (#3197): de extra koppen R/F
  op de bevroren CAS9-embeddings waren ook negatief op dev0.

## Band-lekbewaking en gevoeligheid (`band_report.json`)

* Lekregel: een arm die op de andere formule-band meer dan 0,003 verliest wordt niet aangedragen. Banden: waarheid
  en E5-koploper zelfde formule 1.140, andere formule 23. **Geen enkele arm verliest op de andere band**
  (puntschatters +0,008 tot +0,090); de lekgrens passeert voor alle armen.
* Gevoeligheidscontrole met een ontdubbelde join (123.690 rijen; de bevroren join houdt 1.014 duplicaatrijen van
  identieke (molecuul, kandidaat)-paren aan): alle armen blijven boven A0 (+0,014 tot +0,044), maar de marginals
  tussen de hoofden verschuiven (A2−A1 +0,0025; A5−A3 +0,0115). **Robust:** het CAS9-blok als geheel levert in
  beide varianten +0,03 tot +0,044. **Niet robuust:** de precieze rangorde van de hoofdcombinaties; alleen het
  oordeel over het forward-hoofd ("voegt aantoonbaar niets toe boven het beste van A1-A3") geldt in beide
  varianten.

## Aandraag

**A2 (`cas9_jepa`) gaat als featurepakket** naar de notebookbouwers: kenmerk `cas9_jepa(q,m) = gemiddelde over s
van dot(JEPA(z_m, meta_s), z_s)`, module `cas9jepa_common.py` plus checkpoint-manifest (cas9.pt 4b8ca9ebe6aaba03),
verwacht gebruik: herordening van de E5-top-100 vóór de top-25-export, zoals in `cas9jepa_ablation.py`. Geen
slotclaim: de uitslag is op U (lijkt op de trainingsbibliotheek, zie preregistratie) en R3DEV/set V zijn niet
gelezen — een notebook dat het gebruikt moet door de gebruikelijke afkeurpoorten (V per klasse, #2679).

## Beperkingen

* U is geen leaderboardbelofte: 97% synthetisch, trainingsnabij; de winst is een binnen-U-rangschikkingseffect.
* Moleculen waar de waarheid buiten de top-100 zit (44) kunnen niet winnen; ze verliezen ook niet.
* De top-100 en folds zijn gereconstrueerd na het wissen van de z4-metas (amendement 2); de bandcontrole gebruikte
  de ontdubbelde variant van die reconstructie.
* R3DEV is niet gelezen (beperking, geen keuze); het hoofd-oordeel rust dus alleen op U plus de bandcontrole.

## Bestanden

`PREREGISTRATION.md` (protocol, amendementen 1-3), `cas9jepa_common.py` (route), `cas9jepa_features.py`,
`cas9jepa_ablation.py` (primair), `parity_k1.py` (pariteit), `ablation_report.json` (primair),
`band_report.json` (banden en gevoeligheid). Node2-werkmap:
`/media/knight2/claude-data/knight1/cas9jepa_20261212/`.
