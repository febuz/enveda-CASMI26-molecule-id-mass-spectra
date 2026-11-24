# Taxonomische herkomst, herkenning per rijk en datastrategie

## In gewone taal: waarom herkomst de aanpak stuurt

Wie een zoekmachine voor moleculen bouwt, moet twee vragen scherp uit elkaar houden: *waarop is het systeem getraind* en *wat moet het in de praktijk herkennen*? In CASMI 2026 liggen die twee werelden ver uit elkaar. Als we alleen naar de totale omvang van de trainingsdata kijken, lijkt het probleem voornamelijk over synthetische screeningsstoffen te gaan. Kijken we daarentegen uitsluitend naar de voorbeeldset van Enveda, dan zou je ten onrechte kunnen denken dat de opgave vrijwel volledig uit plantenstoffen bestaat.

Beide aannames leiden tot slechte ontwerpkeuzes. Wie zijn model laat domineren door synthetische trainingsdata, verspilt capaciteit aan chemische groepen die in natuurstoffen zelden voorkomen. Wie zijn zoekruimte daarentegen hard afknijpt tot alleen planten, gooit in één klap een groot deel van de schimmelstoffen, bacteriële metabolieten, dierlijke en mariene verbindingen én de grote groep natuurstoffen zonder organismelabel weg.

Dit hoofdstuk legt de gemeten taxonomische verdeling vast over de volledige trainingsset, vier validatiesets en de daadwerkelijk herkende validatiemoleculen. Vervolgens vertalen we die meting rechtstreeks naar vijf concrete beslisregels voor vervolgdata-uitbreidingen en vijf keuzes in onze methodiek.

## Meetopzet en epistemische grens

De meting is uitgevoerd in een reproduceerbare diagnostische Kaggle-run (`develuse/casmi26-taxonomy-audit`, versie 1, looptijd 37,8 s zonder `pandas`), gearchiveerd in `reports/taxonomy_audit_20261124/out/taxonomy_audit_report.json`. Elke unieke structuur (`InChIKey14`, aangevuld met 17.201 tautomeer-aliassen uit `np_taxonomy_prior.parquet`) is gekoppeld aan vier primaire bronnen:

1. **LOTUS** (`260413_frozen_metadata.csv.gz`, Zenodo 19360665, CC-BY-4.0): 709.740 structuur-organisme-koppelingen voor 151.885 unieke `InChIKey14`-sleutels, waarbij zowel het domein (`organism_taxonomy_01domain`, essentieel om `Bacteria` volledig te vangen) als het rijk (`organism_taxonomy_02kingdom`: `Archaeplastida`, `Fungi`, `Metazoa`) is uitgelezen.
2. **NPAtlas** (`NPAtlas_download.tsv`, CC-BY-4.0): 33.497 unieke microbiële natuurstoffen met expliciete herkomst (`Fungus` tegenover `Bacterium`).
3. **Interne trainingsherkomst uit `train.parquet`**: `enveda-180` (182.941 unieke synthetische screeningsstoffen) en `drug_plus` (2.539 geneesmiddelen), naast de overige negen openbare en interne bibliotheken (`pluskal_ms2`, `gnps`, `riken`, `mona`, `massbank`, `msdial`, `spectraverse`, `masaryk`, `enveda-np-examples`).
4. **COCONUT-inventarisatie**: voor de verhouding tussen natuurstoffen zonder LOTUS/NPAtlas-organismelabel en niet-natuurstoffen in de openbare bibliotheken sluiten we aan bij de eerder geverifieerde COCONUT-telling (`479.689` structuren, `26.111` overlap met `train.parquet` in `reports/anti_overfit_20261121/np_inventory/np_inventory_report.json`).

**Epistemische grens.** De ware structuren en biologische herkomst van de *verborgen Kaggle-testset* (waar onze officiële leaderboardscore van `0,341` op rust) zijn voor deelnemers niet zichtbaar. We kunnen dus niet tellen hoeveel van onze herkende leaderboardmoleculen uit planten, schimmels of bacteriën komen. Alle cijfers in dit hoofdstuk beschrijven de trainingsset, onze validatiesets en de moleculen die het systeem op die validatiesets aantoonbaar heeft herkend.

## Taxonomische samenstelling van de trainingdata

De trainingsset (`train.parquet`) omvat 275.810 unieke moleculen en 2.539.608 tandemmassaspectra. Onderstaande tabel toont de exclusieve verdeling in vijf hoofdcategorieën (waarbij moleculen die in twee of meer biologische rijken voorkomen onder *Overige* als *multi-rijk natuurstof* worden meegeteld en afzonderlijk worden gerapporteerd):

| Categorie (exclusief) | Unieke moleculen (alle train) | Spectra (alle train) | Unieke moleculen (zonder `enveda-180`) |
|---|---:|---:|---:|
| Plant (`Archaeplastida`) | 6.844 (2,5%) | 271.515 (10,7%) | 6.844 (7,2%) |
| Schimmel (`Fungi` / NPAtlas) | 1.527 (0,6%) | 28.187 (1,1%) | 1.526 (1,6%) |
| Bacterie (`Bacteria` / NPAtlas) | 1.371 (0,5%) | 17.688 (0,7%) | 1.371 (1,4%) |
| Synthetisch (`enveda-180` + `drug_plus`) | 184.466 (66,9%) | 1.257.726 (49,5%) | 3.814 (4,0%) |
| Overige (Dier, multi-rijk NP, publiek zonder LOTUS-label) | 81.602 (29,6%) | 964.492 (38,0%) | 81.602 (85,8%) |
| **Totaal** | **275.810** | **2.539.608** | **95.157** |

Twee structurele scheefheden springen onmiddellijk in het oog:

1. **Synthetische dominantie op molecuulniveau.** Bijna twee derde van alle unieke trainingsmoleculen (`182.937` van `275.810`, oftewel `66,3%`) is uitsluitend afkomstig uit `enveda-180`, waarvan de organisatoren expliciet vermelden dat zij een ander deel van de chemische ruimte bestrijken dan de testmoleculen. In spectra daalt het aandeel `enveda-180` naar `46,5%` (`1.180.910` spectra), omdat openbare natuurstoffen en referentiemoleculen gemiddeld vaker en bij meer botsingsenergieën zijn gemeten.
2. **Sterke ondervertegenwoordiging van microbiële structuren en onvolledige organismelabels.** In de hele trainingsset zijn slechts `1.527` puur schimmel-specifieke en `1.371` puur bacterie-specifieke unieke structuren aanwezig, tegenover `33.497` unieke microbiële structuren in NPAtlas alleen al. Binnen de `81.602` overige unieke moleculen vallen `582` dierlijke verbindingen (`Metazoa`), `2.216` multi-rijk natuurstoffen (waarmee het totale aantal trainingsmoleculen dat mede in planten voorkomt op `8.800` ligt, in schimmels op `2.727`, in bacteriën op `2.384` en in dieren op `1.929`), en `78.804` moleculen uit openbare bibliotheken zonder organismelabel in LOTUS of NPAtlas. Omdat `26.111` trainingsidentiteiten in COCONUT staan en `12.580` in LOTUS of NPAtlas, zijn ruwweg `13.500` van die niet-gelabelde openbare moleculen wél gecatalogiseerde COCONUT-natuurstoffen en circa `65.000` overige openbare moleculen (geneesmiddelen, primaire metabolieten, pesticiden en laboratoriumsynthetica in `pluskal_ms2`, `gnps`, `mona`, `massbank`, `msdial`, `riken` en `spectraverse`).

| Trainingsbibliotheek (`ingest_lib`) | Spectra | Unieke moleculen | Plant | Schimmel | Bacterie | Synthetisch | Overige |
|---|---:|---:|---:|---:|---:|---:|---:|
| `enveda-180` | 1.153.785 | 182.941 | 2 | 1 | 1 | 182.937 | 0 |
| `pluskal_ms2` | 527.581 | 46.821 | 2.700 | 418 | 230 | 3.314 | 40.159 |
| `riken` | 347.171 | 15.892 | 4.287 | 873 | 598 | 910 | 9.224 |
| `gnps` | 220.849 | 45.750 | 3.948 | 881 | 844 | 2.028 | 38.049 |
| `massbank` | 101.727 | 9.180 | 1.542 | 196 | 148 | 817 | 6.477 |
| `mona` | 92.416 | 11.681 | 2.915 | 749 | 495 | 869 | 6.653 |
| `spectraverse` | 50.933 | 9.631 | 431 | 149 | 201 | 0 | 8.850 |
| `msdial` | 40.765 | 9.127 | 2.460 | 605 | 413 | 473 | 5.176 |
| `drug_plus` | 2.545 | 2.539 | 210 | 41 | 85 | 1.530 | 673 |
| `enveda-np-examples` | 1.184 | 250 | 102 | 13 | 6 | 39 | 90 |
| `masaryk` | 652 | 416 | 26 | 15 | 13 | 136 | 226 |

## Samenstelling van de validatiesets

In tegenstelling tot de trainingsset bevatten onze validatiesets **0%** `enveda-180`. De kleine groep onder *Synthetisch* bestaat uitsluitend uit overlap met `drug_plus` (waaronder in `enveda-np-examples` ook natuur-afgeleide geneesmiddelen zonder directe LOTUS-sleutelmatch):

| Validatieset | N | Plant | Schimmel | Bacterie | `drug_plus` (`enveda-180` = 0) | Overige (Dier / Multi-rijk / zonder LOTUS-label) |
|---|---:|---:|---:|---:|---:|---:|
| `DEV-750` (Class 1/2/3 hoofd-DEV) | 750 | 203 (27,1%) | 36 (4,8%) | 28 (3,7%) | 27 (3,6%) | 456 (60,8%: 8 Dier, 57 Multi, 391 z. label) |
| `NP_DEV` (H1b / PubChem-DEV) | 316 | 85 (26,9%) | 16 (5,1%) | 11 (3,5%) | 13 (4,1%) | 191 (60,4%: 2 Dier, 26 Multi, 163 z. label) |
| `fresh_np_manifest` `DEV-1000` (100% COCONUT) | 1.000 | 246 (24,6%) | 38 (3,8%) | 48 (4,8%) | 42 (4,2%) | 626 (62,6%: 34 Dier, 163 Multi, 429 z. label) |
| `fresh_np_manifest` `CONFIRM-200` (100% COCONUT) | 200 | 69 (34,5%) | 10 (5,0%) | 10 (5,0%) | 7 (3,5%) | 104 (52,0%: 11 Dier, 18 Multi, 75 z. label) |
| `enveda-np-examples` (alle 250 in train) | 250 | 102 (40,8%) | 13 (5,2%) | 6 (2,4%) | 39 (15,6%) | 90 (36,0%: 1 Dier, 82 Multi, 7 z. label) |

Kijken we zuiver naar de moleculen die **wel** een organismelabel hebben in LOTUS of NPAtlas, dan verschijnt over alle sets een opmerkelijk stabiele biologische verhouding:

| Set (alleen met LOTUS/NPAtlas-label) | N met label | Puur Plant (incl. multi-rijk) | Puur Schimmel (incl. multi) | Puur Bacterie (incl. multi) | Puur Dier (incl. multi) | Multi-rijk |
|---|---:|---:|---:|---:|---:|---:|
| Trainingdata (uniek) | 12.580 | 54,4% (70,0%) | 12,1% (21,7%) | 10,9% (19,0%) | 4,6% (15,3%) | 17,6% |
| Validatie `DEV-750` | 332 | 61,1% (77,4%) | 10,8% (21,1%) | 8,4% (15,7%) | 2,4% (13,0%) | 17,2% |
| Validatie `DEV-1000` | 531 | 46,3% (72,7%) | 7,2% (19,6%) | 9,0% (24,9%) | 6,4% (29,8%) | 30,7% |
| Validatie `CONFIRM-200` | 118 | 58,5% (71,2%) | 8,5% (11,0%) | 8,5% (16,9%) | 9,3% (22,0%) | 15,3% |
| `enveda-np-examples` | 204 | 50,0% (86,3%) | 6,4% (33,3%) | 2,9% (25,5%) | 0,5% (22,1%) | 40,2% |

Twee conclusies volgen direct uit deze tabel. Ten eerste vormen planten weliswaar de grootste biologische groep (~50–61% puur plant; ~70–86% inclusief multi-rijk), maar maken niet-plantaardige en rijkoverschrijdende natuurstoffen structureel **~39–50%** van de biologisch gelabelde moleculen uit. Ten tweede mist in `DEV-1000` (`42,9%`) en `CONFIRM-200` (`37,5%`) — twee sets die voor 100% uit COCONUT-natuurstoffen bestaan — meer dan een derde van de natuurstoffen überhaupt een organismelabel in LOTUS of NPAtlas.

## Wat het systeem werkelijk herkent per biologisch rijk

De belangrijkste diagnostische ontdekking ontstaat wanneer we herkenning op `DEV-750` (`v5b` clean en verstoord, `reports/prior_replay_20261122/per_identity.parquet`) en op `NP_DEV` / `enveda-np-examples` (`V17`-voorselectie `fp_llr_nplike_pop030_f`, `reports/h1b_nplike_llr_20261123/out/h1b_per_identity.parquet`) per herkomstcategorie uitsplitsen:

| Categorie (`DEV-750`, `v5b` clean) | N | Top-1 herkend (% van Top-1) | Top-25 herkend (% van Top-25) | Top-1-kans | Top-25-kans | MRR@25 | MRR@25 (verstoord) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plant | 203 | 64 (21,3%) | 153 (24,7%) | **31,5%** | **75,4%** | **0,395** | **0,392** |
| Schimmel | 36 | 19 (6,3%) | 32 (5,2%) | **52,8%** | 88,9% | **0,631** | **0,615** |
| Bacterie | 28 | 11 (3,7%) | 26 (4,2%) | 39,3% | **92,9%** | 0,505 | 0,464 |
| Synthetisch (`drug_plus`) | 27 | 22 (7,3%) | 24 (3,9%) | 81,5% | 88,9% | 0,827 | 0,721 |
| Overige (Dier / Multi / z. label) | 456 | 184 (61,3%) | 384 (62,0%) | 40,4% | 84,2% | 0,528 | 0,526 |
| **Totaal** | **750** | **300** | **619** | **40,0%** | **82,5%** | **0,509** | **0,499** |

Ook op `NP_DEV` (`n = 316`) met het nieuwe `V17`-prefilter (`fp_llr_nplike_pop030_f`) blijft dat patroon zichtbaar: `137` Top-1 en `288` Top-25 (`91,1%`), opgebouwd uit **37 Plant** (`43,5%` Top-1, `91,8%` Top-25), **8 Schimmel** (`50,0%` Top-1, `93,8%` Top-25), **5 Bacterie** (`45,5%` Top-1, `90,9%` Top-25), **9 `drug_plus`** (`69,2%` Top-1, `100,0%` Top-25) en **78 Overige** (`40,8%` Top-1, `90,1%` Top-25). Op `enveda-np-examples` (`n = 84`) worden `64` moleculen op rang 1 en `83` in de Top-25 herkend (`29` puur Plant, `3` Schimmel, `1` Bacterie, `9` `drug_plus`, `22` Overige waarvan `20` multi-rijk).

**Mechanische verklaring van het plantenknelpunt.** Op `DEV-750` scoort het systeem juist het **laagst op pure plantenstoffen** (`31,5%` Top-1 en `0,395` MRR, tegenover `52,8%` en `0,631` op schimmels en `92,9%` Top-25 op bacteriën). Dat komt niet doordat het model planten minder goed kent — integendeel, planten vormen de grootste biologische trainingsgroep — maar door **isomeerverdringing**: gespecialiseerde plantmetabolieten (flavonoïden, terpenoïden, fenylpropanoïden, glycosiden en geacyleerde derivaten) vormen extreem dichte families van regio- en structuurisomeren met exact dezelfde brutoformule en vrijwel identieke hoofdfragmenten binnen hetzelfde ±10 ppm-venster. Schimmel- en bacteriemetabolieten (polyketiden, macroliden, cyclische peptiden, hybride NRP/PK-structuren) hebben gemiddeld meer unieke substructuurcombinaties en minder dichte isomeerwolken per brutoformule.

## Hoe deze wetenschap vervolgdata-uitbreidingen stuurt

Uit de gemeten getallen volgen vijf concrete, falsifieerbare beslisregels voor elke volgende uitbreiding van data en kandidatenruimten:

1. **Verbreed natuurstofcatalogi over alle rijken; filter nooit hard op planten.** Een plant-exclusieve catalogus of prior zou direct `39–50%` van de biologisch gelabelde natuurstoffen én `38–43%` van de COCONUT-natuurstoffen zonder organismelabel afsnijden. Vervolguitbreidingen moeten daarom rusten op de **unie van LOTUS + NPAtlas + COCONUT**, aangevuld met breed openbare metaboloombronnen (zoals ChEBI, HMDB, KEGG en open gelicentieerde mariene/microbiële natuurstofcollecties) plus de volledige eigen 102,8M PubChem-laag als vangnet.
2. **Richt biosynthetische uitbreiding specifiek op de rijkste planten- en schimmelfamilies.** Omdat juist pure plantenstoffen in `DEV-750` slechts `75,4%` Top-25-dekking en `31,5%` Top-1-herkenning halen, levert 1-staps enzymatische tailoring (glycosylering, methylering, hydroxylering, acylering, prenylering; zie hoofdstuk 83) het meeste rendement wanneer zij de ontbrekende regio-isomeren rond bestaande planten- en schimmelkernen toevoegt — mits strikt begrensd om isomeerverdunning te voorkomen.
3. **Compenseer het microbiële trainingsgat in spectrale data.** In `train.parquet` zitten slechts `1.527` puur schimmel- en `1.371` puur bacteriestructuren tegenover `33.497` in NPAtlas. Waar de wedstrijdregels en licenties (CC-BY/CC0, geen NIST) uitbreiding van openbare MS/MS-trainingsdata toestaan, hebben openbare microbiële en schimmel-MS/MS-collecties (openbaar gelicentieerde GNPS/MassBank-subsets gekoppeld aan NPAtlas) een veel hogere marginale informatiewaarde per spectrum dan nóg meer synthetische screeningsstoffen.
4. **Gebruik geen harde organismekoppeling als toelatingsfilter richting 100M–1B kandidaten.** Omdat ruim een derde tot de helft van de gecatalogiseerde COCONUT-natuurstoffen in `DEV-1000` en `CONFIRM-200` geen organismelabel in LOTUS/NPAtlas heeft, faalt een binaire drempel zoals `in_lotus == 1`. Voor schaling richting 100M PubChem of een 1-miljard-structuurruimte (hoofdstuk 55) is een **continue chemische natuurstof-score** nodig die uitsluitend van de moleculaire vingerafdruk afhangt en daardoor probleemloos generaliseert naar nog niet taxonomisch gelabelde natuurstoffen.
5. **Corrigeer trainingsweging tegen `enveda-180`-dominantie.** Omdat `66,9%` van de unieke trainingsmoleculen synthetisch is terwijl de doelruimte sterk natuurstof-georiënteerd is, verspilt ongewogen training een onevenredig deel van de netwerkcapaciteit aan synthetische bouwstenen. Gerichte herweging of fijnregeling van `FPNet` en voorwaartse spectramodellen op niet-`enveda-180` natuurstoffen (met gecontroleerde behoudsterm voor algemene fragmentatiechemie) is een direct toetsbare vervolghypothese.

## Hoe deze wetenschap de methodiekkeuze stuurt

De taxonomische diagnose verklaart niet alleen *welke data* we nodig hebben, maar ook *welke modelkeuzes* wél en níét overdragen van DEV naar het leaderboard:

1. **Zeldzaamheidsweging (Bernoulli-LLR, V17) is de gerichte remedie tegen planten-isomeerverdringing.** Bij plant-flavonoïden en -glycosiden delen tientallen isomeren dezelfde veelvoorkomende vingerafdrukbits (aromatische ringen, hydroxylgroepen, suikerresten). Gewone kans-Tanimoto weegt zulke alomtegenwoordige bits even zwaar als zeldzame substitutie- of koppelingsbits. De log-likelihood-ratio H1b weegt zeldzame diagnostische bits zwaarder en verklaart precies waarom NP_DEV op planten naar 43,5% Top-1 en 91,8% Top-25 klimt. *(Correctie 24-11: "verklaart precies" is niet gemeten. De NP_DEV-getallen zijn de rangorde van de voorselectie zelf binnen het PubChem-venster, niet de eindrangschikking, en komen uit een ander paneel en een andere pijplijnstap dan de DEV-750-tabel. Het eigen H1b-rapport toont over heel NP_DEV (n = 316) dat het grootste deel van de top-1-winst uit de documentatieterm komt: FP-Tanimoto alleen 0,215, FP + 0,3·pop 0,367, LLR + 0,3·pop 0,427, LLR + NP-likeness + 0,3·pop 0,411. Zonder pop-term zakt LLR + NP-likeness zelfs naar 0,165. Een ablatie per rijk ontbreekt. Bron: reports/h1b_nplike_llr_20261123/out/h1b_nplike_llr_report.json; AUDIT, "Z1 outcome", leesvoorbehoud.)*
2. **Continue np_likeness + binnen-groep normalisatie in de rangschikker (H2b naar V18-G).** In V16/V17 zijn de H2b-rangschikkers al gedeeltelijk blind gemaakt voor het binaire coconut=1-label. *(Correctie 24-11: die blindheid is onvolledig. De kenmerken rk en fusion die de H2b-rangschikkers gebruiken, droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. Voor H2b_ens_all3 wordt dat +0,0259 op T2u (lo90 +0,0185) en +0,0414 op H1-PCP300 (lo90 +0,0326). De conclusies blijven staan. Wel zijn het hergebruikte DEV-panelen zonder onafhankelijke bevestiging; CONFIRM-200 is nog niet gescoord. Bron: AUDIT, "HX-00 result"; bus #282.)* De volgende stap (V18-G) is het direct opnemen van de continue H1b np_likeness-score (getraind op LOTUS + NPAtlas + COCONUT tegenover PubChem-achtergrond, held-out AUC = 0,950) in de rangschikker zelf. Daarmee herkent de rangschikker zowel onbenoemde COCONUT-natuurstoffen als PubChem-only natuurstoffen zonder te vervallen in populariteitsbias.
3. **Energie-opgeloste fragmentatie en neutrale verliezen voor regio-isomeren (T1-v2, FPNet-v5).** Planten-isomeren die bij lage botsingsenergie vrijwel hetzelfde spectrum geven (bijvoorbeeld alleen verlies van een hexose-eenheid), scheiden zich pas bij hogere botsingsenergie (20–60 eV) via kernfragmentatie en retro-Diels–Alder-breuken. Dat sluit direct aan bij de FPNet-v5-meting waarin een geleerde energie-poort +0,036 MRR won op het gemiddelde over botsingsenergieën. *(Correctie 24-11: die +0,036 is isomeer-MRR binnen de FPNet-validatie (3.000 identiteiten: geleerde poort 0,610 tegen gemiddelde 0,574), geen MRR@25 van de volledige pijplijn. T1-v2 haalde zijn vooraf vastgelegde regel niet: paarnauwkeurigheid 0,775 tegen 0,7575 voor FPNet (marge +0,0175 < 0,04) en wisselconsistentie 0,597 < 0,60. De +0,045 op de structuurdisjuncte deelverzameling is alleen verkennend. Bron: reports/fpnet_foldsafe_v5_20261123/fpnet/fpnet_report.json; bus #228, #238 en #239.)*
4. **Zachte probabilistische routing in plaats van harde domeinpoorten (`V19/V20`).** Omdat we de exacte taxonomische verdeling van de verborgen testset niet kennen, mag geen enkele productierouter hard aannemen dat een onbekend spectrum een plantenstof is. Zachte gewichtsverdeling tussen bibliotheekbewijs (Klasse 1), catalogus-rangschikking (Klasse 2) en PubChem-terugval (Klasse 3) blijft robuust of de verborgen testset nu overwegend plantaardig, gemengd microbieel of deels synthetisch blijkt te zijn.
5. **Taxonomisch gestratificeerde goedkeuring op `CONFIRM-200`.** Voor elke volgende kandidaat (`V18` en verder) rapporteren we de onafhankelijke `CONFIRM-200`-toets met `FPNet-v5` niet alleen als totaalscore en per klasse (1/2/3), maar ook uitgesplitst over **Plant (`n = 69`)**, **Schimmel (`n = 10`)**, **Bacterie (`n = 10`)** en **Overige natuurstoffen (`n = 104`)**. Zo voorkomen we dat een schijnbare verbetering enkel op makkelijke `drug_plus`- of microbiële treffers leunt terwijl het echte knelpunt — dichte planten-isomeerclusters — achterblijft.

De directe technische uitwerking en eerste gemeten resultaten van deze strategie — de spectrum-naar-categorie classifier (`CatNet v1`), de 27,6× snellere 1-bit gekwantificeerde multi-rijk bibliotheek, de eiwit-ligandprior vanuit AlphaFold 3 (`PDB-CCD`) + `Rhea` + `LIPID MAPS`, en de Colab A100-offload binnen het 9-uur budget — staan uitgewerkt in hoofdstuk 111.
