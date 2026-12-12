# PREREG Z4: zoo-ranker hertraind op de ongeziene set U

Claude 0440f7, 12-12-2026, geschreven vóór het eerste rankerresultaat op U. Vervolg op `PREREG_ZOO_20261211.md` en het Z3-addendum.

## Vraag
Wordt de volgorde van de kandidaten beter als de zoo-ranker (arm A2, 524 kenmerken) leert van ongeveer 4.600 ongeziene moleculen in plaats van 300?

**Waarom dit kan werken.** Z3-A2 is getraind op R3DEV (750 views, 300 moleculen) en had een train/validatie-gap van 28,5 %. De winst zat vrijwel helemaal in klasse 3 (waarheid alleen in PubChem): +0,086 zonder slot. U bestaat volledig uit dat regime.

**Waarom dit kan falen.** In U staat de waarheid nooit in de bibliotheek of de train-catalogus. Een ranker die alleen U ziet, kan leren dat een bibliotheekmatch altijd fout is. Komen bibliotheekmoleculen in de echte test wel voor, dan kost dat punten. Daarom wordt samen met R3DEV getraind en per klasse getoetst.

## Data
* **U:** 4.615 timsTOF-moleculen (13.425 spectra) buiten de training van FPNet v7 en alle actieve rankers (`receipts/U_exposure_check.json`). Run: notebook V39cp v2, alle 45 shards. 16 moleculen komen voor in oude panelen van 19-11 (geen actief model); de uitslag wordt ook zonder deze 16 gegeven.
* **R3DEV:** `zoo_20261211/inputs_prodpool`, 679 views met een fold.
* **Kenmerken:** precies de inferentiecode van Stage 10c (`zoo_stage10c.prepare`, `feature_factory_500`). Controle vooraf: de drie Z3-boosters geven op deze kenmerken dezelfde scores als de notebookrun (verschil < 1e-4).
* **JEV:** de 9 kenmerken en de demote-vlag uit `jev/ruleset.py` (code bevroren 12-12 08:48Z) voor de eerste 200 kandidaten volgens `_e5`; daarbuiten leeg (NaN).

## Vast vóór de start
* **Folds:** 5 folds op metric key. U: `jev.ranker.fold_of`. R3DEV: de bestaande kolom `fold`. Fold k laat fold k van beide sets tegelijk weg; geen molecuul van U zit in R3DEV.
* **Trainingsrijen:** alleen moleculen met de waarheid in de pool; de waarheid, de eerste 100 volgens `_e5` en 50 willekeurige andere (seed 20261212). **Toetsen gebeurt altijd op alle kandidaten.**
* **Model:** XGBoost `rank:ndcg` met exact de Z3-parameters en 500 rondes. Eén seed (20261210) voor de folds, drie seeds voor het eindmodel. Elk molecuul weegt even zwaar. Geen parameterzoektocht.

## Armen
| arm | training | kenmerken |
|---|---|---|
| E5 | – | volgorde van de E5-blend |
| Z3 | R3DEV (bestaand model) | A2 |
| Z4u | U | A2 |
| Z4c | U + R3DEV | A2 |
| Z4j | U + R3DEV | A2 + JEV |

Elke arm wordt berekend met slot op rang 1 (de plaats 1 van E5, zoals in de Z3-toets) en zonder slot. Ter vergelijking ook de echte eindlijsten V39cp, V39cq en productie op U.

## Maat en poorten
Maat: MRR@25 over alle moleculen, waarheid buiten de pool = 0. Intervallen: gepaarde bootstrap over metric keys, 2.000 keer.

1. **G1 (U):** beste Z4-arm min Z3, beide zonder slot: ≥ +0,02 en ondergrens van het 95 %-interval > 0.
2. **G2 (R3DEV, gemiddeld):** Z4-arm (buiten de fold) min Z3 (buiten de fold), zonder slot, alle 679 views: ≥ 0.
3. **G3 (klasse 1 en 2 op R3DEV):** per klasse niet meer dan 0,02 lager dan E5. Faalt G3 zonder slot maar niet met slot, dan komt het slot terug.
4. **JEV telt alleen mee** als Z4j − Z4c op U ≥ +0,005 is met ondergrens > 0.

## Beslisregel
* G1, G2 en G3 gehaald: eindmodel op alle data (3 seeds), nieuwe notebookversie in de V39-familie, één probe op 13-12 via de canonieke guard.
* G1 niet gehaald: geen nieuwe versie; de uitslag gaat naar het logboek.
* De eerste 20 shards mogen worden gebruikt om de code te testen en om te bepalen of het bouwwerk aan het notebook vast kan beginnen. De beslissing valt op de volledige set.

## Wat al bekend was bij het schrijven
Shard 00 (24 moleculen): V39cp haalt MRR 0,67, de waarheid zit 23 van 24 keer in de pool en de JEV-ranker verandert niets. Daar is hier niets op gekozen.

## Grenzen
U komt uit de competitie-train (vooral synthetische stoffen, 88 % [M+H]+). De MRR op U zal hoger liggen dan het leaderboard (0,386 voor deze lijn) en is alleen bruikbaar om versies onderling te vergelijken. FPNet koos zijn epoch op dit validatiedeel (laatste epoch won), een kleine rest-invloed die alle armen delen.

# Amendement A1 (12-12-2026, vóór de eerste training van Z4 en vóór elk Z4-cijfer)

Aanleiding: review van de opzet. Waar A1 afwijkt van de tekst hierboven, geldt A1.

## A1.1 Vast achtergehouden deel: U-vast
* Shards **35–44** van set U (1.040 moleculen, `U/U_holdout_35_44.parquet`, sha256 begint met `9adb46c1692f1654`). De case-id's staan in willekeurige volgorde, dus dit is een aselecte steekproef. Geen molecuul gedeeld met shards 00–34 of met R3DEV (metric key en InChIKey-14: 0).
* **Geen enkel model en geen enkel gewicht traint ooit op U-vast**, ook de JEV-ranker niet. De folds, G1, G4 en elke keuze gebruiken alleen shards 00–34 (3.575 moleculen).
* U-vast wordt één keer gelezen om het gekozen eindmodel te bevestigen. Daarna is het de vaste meetset per notebookversie. Het eindmodel Z4 ziet shards 00–34 wel; voor een versie met Z4 gelden die cases in de documenten als "door Z4 gezien".
* Bevestiging: op U-vast moet het eindmodel min Z3 (zelfde slot) > 0 zijn met ondergrens van het 95 %-interval > 0. Lukt dat niet, dan gaat Z4 niet in een notebook.

## A1.2 Slot zoals in het notebook
Het notebook zet niet plaats 1 van E5 vast, maar **plaats 1 van de productielijst** (`zoo_compose`, `prod[0]`). Productieregels die de zoo niet scoorde, houden hun plaats. Op U gebruikt de toets exact die regel met `pre_compose_lists.jsonl`. Op R3DEV bestaat geen productielijst; daar blijft het slot plaats 1 van E5, zoals in de Z3-toets.

**Pariteit, verplicht vóór G1:** met de Z3-scores moet de toets per molecuul dezelfde sleutellijsten geven als `molecule_detail.jsonl` (V39cp) en `molecule_detail_v39cq.jsonl` (V39cq).

## A1.3 Controle van het R3DEV-pad, verplicht vóór G2 en G3
De bewaarde Z3-foldmodellen (`z3_prodpool/models/A2/fold{k}_seed*.json`, gemiddelde van 3 seeds), toegepast op de views van fold k, moeten per view `mrr_A2` en `mrr_A2_unlocked` uit `zoo_views.parquet` teruggeven. Dat toetst in één keer de kenmerken, de kolomvolgorde, het slot en de MRR-code.

## A1.4 Poort G3 opnieuw
G3 vergelijkt met **Z3 bij dezelfde slotstand**: op R3DEV klasse 1 en klasse 2 (alle views van de klasse) niet meer dan 0,02 lager. Reden: de vraag is of Z4 de huidige Z3 vervangt. De vergelijking met E5 wordt ook gegeven, maar beslist niet. (Z3 zonder slot staat op klasse 1 zelf al 0,021 onder E5; de oude G3 zou dus ook het huidige model afkeuren.)

## A1.5 Extra arm Z4e: alleen bewijs, geen stofprofiel
95 van de 524 kenmerken beschrijven alleen de kandidaat zelf (functionele groepen, ringen, massa, logP, TPSA, vulling van de fingerprint) of die eigenschap maal de meetomstandigheid. Daarmee kan een ranker leren hoe een stof uit de trainingsbibliotheek eruitziet. Op U en R3DEV, beide uit dezelfde train, levert dat punten op; op de echte test niet per se.
* **Z4e** = Z4c zonder deze kenmerken (lijst in `z4_train.py`, `STRUCTURE_ONLY`).
* **Keuzeregel:** haalt Z4e op U-OOF minstens Z4c − 0,010, dan wordt Z4e gekozen. Anders Z4c, en dan meldt het verslag hoeveel van de winst uit het stofprofiel komt.

## A1.6 Gewichten
Elke groep (view) weegt 1 / aantal views van dat molecuul, zodat elk molecuul even zwaar telt.

## A1.7 Leercurve (beschrijvend, geen poort)
De gekozen arm ook met 25 % en 50 % van de U-trainingsmoleculen per fold. Dit laat zien of meer ongeziene moleculen nog zouden helpen.

# Amendement A2 (12-12-2026, 10:28Z, vóór de eerste training op meer dan shard 00)

**Derde slotstand "route".** In U staat de waarheid nooit in een bibliotheek. Een ranker die vooral U ziet, kan dus leren dat een sterke bibliotheekmatch fout is. Daarom wordt elke arm ook zo getoetst:
* heeft minstens één kandidaat `library` ≥ 0,7 (zelfde drempel als de U-ranker van de andere sessie), dan blijft plaats 1 vast zoals in A1.2;
* anders is plaats 1 vrij.

Z3 wordt met dezelfde drie standen gemeten (slot, vrij, route). De poorten G1, G2 en G3 gelden per stand, steeds tegen Z3 in **dezelfde** stand.

**Keuze tussen de standen.** Van de standen die G1, G2 en G3 halen, wint de hoogste som van U-OOF (gewicht 0,5) en R3DEV (gewicht 0,5). Bij een verschil kleiner dan 0,003 gaat de voorkeur naar route, dan slot, dan vrij. De keuze wordt gemaakt op shards 00–34 en R3DEV, dus vóór het lezen van U-vast.

**Vergelijking met wat er nu draait.** Het verslag geeft ook het verschil van de gekozen stand met de beste huidige lijst (V39cp of V39cq), omdat dat de winst is die een nieuwe versie echt oplevert.
