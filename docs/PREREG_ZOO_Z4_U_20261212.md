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

# Amendement A3 (12-12-2026, 11:26Z, vóór elke Z4-uitslag op meer dan shard 00)

**Al gezien vóór dit amendement**, op shards 00–20 (2.119 moleculen): E5 0,6777; V39cp 0,648; V39cq 0,6737; L2-tims out-of-fold alleen 0,4932; vaste menging E5 + 0,5·L2 0,7224 (z-scores per molecuul). Van Z4 is nog niets gezien.

**Waarom L2 terugkomt in de meting.** De eigenaar haalde L2 op 10-12 uit Track A, omdat het niets toevoegde. Die meting was op R3DEV, zonder timsTOF-spectra, en plaats 1 lag toen vast op E5. Set U is timsTOF, en voor elk molecuul bestaat een foldmodel dat het nooit zag. Dit amendement is alleen een meting. Een notebook met L2 wordt pas ingediend na een besluit van de eigenaar.

**Nieuwe armen** (verder gelijk aan Z4c):
* Z4N: Z4c plus vijf kenmerken van L2 min de nulscore. De nulscore is de score van dezelfde kandidaat tegen het gemiddelde van alle andere spectra met dezelfde polariteit. Wat overblijft, hangt van het spectrum af.
* Z4L: Z4N plus vijf kenmerken van de ruwe L2-score.
* Z4Ne: Z4N zonder de 95 kenmerken die alleen de structuur beschrijven.
* Op R3DEV zijn de L2-kenmerken leeg, want daar is geen timsTOF.

**Poort G5.** L2 telt alleen mee als de arm op U (out-of-fold, vrij) minstens +0,010 hoger scoort dan Z4c met de ondergrens boven 0. Z4N krijgt voorrang op Z4L als het verschil kleiner is dan 0,005, en Z4Ne op Z4N bij een verschil kleiner dan 0,010. Dezelfde redenering als bij Z4e: kenmerken die alleen "lijkt op de bibliotheek" zeggen, dragen waarschijnlijk niet over.

**Vergelijking met de beste huidige lijst.** E5 zelf scoort op U hoger dan V39cp en V39cq. De tabel vergelijkt elke arm daarom met de beste van E5, V39cp en V39cq.

**Verwachting voor de leaderboard.** L2 alleen haalt op U 73% van E5, maar op de leaderboard 46% (0,179 tegen 0,385). Winst door L2 op U telt daarom voor hooguit de helft mee in een voorspelling.

**Bevestiging op U-vast.** Het ene leesmoment krijgt hooguit twee Z4-modellen: de beste arm zonder L2 en de beste arm met L2. Beide zijn dan bevroren.

# Amendement A4 (12-12-2026, 12:13Z, vóór elke Z4-training op meer dan shard 00 en vóór elk resultaat op set V)

**Al gezien vóór dit amendement.** Van Z4 nog niets (alleen een rooktest op shard 00, 30 rondes). Van set V geen enkel resultaat. Wel gemeten, zonder labels:
* de natuurstofscore (RDKit NP_Score, mediaan): set U −1,48; R3DEV klasse 1 +1,10 en klasse 2 +0,44; set V +0,98;
* hoe goed elk kenmerk set U en R3DEV uit elkaar houdt. `F_H_ctx_tims_x_abs_ppm` en `F_H_ctx_tims_x_fp_mlp` doen dat perfect (AUC 1,000), `F_G_ce_mean` met 0,870.

**Waarom dit nodig is.** De verborgen test volgt volgens de organisator het recept van enveda-np-examples: natuurstoffen, gemeten op een timsTOF. Set U is timsTOF, maar voor 97% synthetisch. R3DEV is natuurstofachtig, maar niet timsTOF. Eerder droeg winst op synthetische trainingsmoleculen niet over naar het klassement (les van 28-11).

## A4.1 Geen kenmerk mag de trainingsbron verraden
Een gemengd getraind model (U + R3DEV) kan aan het instrument en aan de botsingsenergie zien uit welke set een rij komt, en dan twee rankers in één leren. Op de echte test (timsTOF) kiest het dan het gedrag van de synthetische set.
* In **alle** Z4-armen zijn daarom leeg: de 16 kenmerken `F_H_ctx_*` en de 4 kenmerken `F_G_ce_*` (`SOURCE_FLAGS` in `z4_train.py`). Geen boom kan erop splitsen, dus aan het notebook verandert niets.
* L2 was op R3DEV leeg (A3). Dat verraadt de bron net zo goed. L2 wordt nu ook op R3DEV out-of-fold berekend. De nulscore is voor alle sets de score tegen het gemiddelde van een vaste steekproef van 400 moleculen van U per polariteit (A3 nam alle andere spectra; dat kostte een uur rekentijd voor bijna hetzelfde getal). A3 vervalt op dit punt. De poorten G2 en G3 toetsen L2 nu dus ook op natuurstoffen.
* Z3 verandert niet en blijft de vergelijking.

## A4.2 Extra armen: beide domeinen even zwaar
In Z4c telt R3DEV voor ongeveer 7% mee, omdat U dertien keer zoveel moleculen heeft. De keuzeregel (A2) weegt U en R3DEV allebei voor de helft.
* **Z4b**: als Z4c, maar de gewichten van R3DEV zijn zo geschaald dat beide sets samen even zwaar tellen.
* **Z4be**: Z4b zonder de 95 kenmerken die alleen de structuur beschrijven.
* De gewichten hebben in alle armen gemiddeld 1.
* Z4u (alleen U) doet niet mee in de keuze. Hij draait alleen als beschrijving, als er tijd over is.

## A4.3 De keuze is code
`z4_train.py choose` past de regels toe en schrijft `choice.json` één keer:
1. Per weging wint de arm zonder structuurkenmerken als hij op U (out-of-fold, vrij) hooguit 0,010 verliest (A1.5).
2. Z4j doet alleen mee als G4 slaagt. L2 alleen als G5 slaagt (A3).
3. Van de paren arm × stand die G1, G2 en G3 halen, wint de hoogste 0,5·U + 0,5·R3DEV. Binnen 0,003 geldt de volgorde: Z4b-versie, Z4c-versie, Z4j; dan route, slot, vrij.
4. Hooguit twee modellen gaan verder: het beste zonder L2 en het beste met L2.

## A4.4 Set V: één keer lezen als natuurstoftoets
* **Wat:** 1.273 natuurstofachtige moleculen (2.868 spectra) met dezelfde uitsluitingen als set U: niet in de training van FPNet v7 en niet in de training van enige actieve ranker (`receipts/V_exposure_check.json`: overal 0). Niet in U, niet op timsTOF gemeten. De precursor ligt binnen 10 ppm van de theoretische massa.
* **Vorm:** het testbestand zegt `timsTOF` bij elk spectrum, want het notebook vertakt op dat label. V volgt zo dezelfde route als de echte test. Het echte instrument staat in de labels.
* **Verschil met de echte test:** de spectra zijn niet op een timsTOF gemeten, en bij 61% ontbreekt de botsingsenergie.
* **sha256:** `V_test.parquet` `0f42c626e9328933…`, `V_labels.parquet` `b6a1d177234559da…`.
* **Rol:** V traint niets en kiest niets. Nadat `choice.json` en de eindmodellen vastliggen, leest `z4_train.py veto` V één keer.
* **Regel:** het eindmodel min Z3 in dezelfde stand moet op V ≥ 0 zijn (gemiddelde over alle moleculen, interval erbij). Anders gaat dat model niet in een notebook, wat U ook zegt.
* **Volgorde:** eerst V, daarna pas U-vast. Haalt geen model V, dan blijft U-vast dicht.
* **Klok:** is V om 17:00Z op 12-12 niet klaar, dan gaat Z4 door zonder V en vermeldt het verslag dat.
* **Tot die lezing** worden er geen scores, bins of documenten van V gemaakt. De pariteitscontrole van de lijsten draait met `--blind`.
* Na de lezing is V geen ongeziene set meer. Gebruik als trainingsdata vraagt een nieuwe preregistratie.

## A4.5 Bevestiging op U-vast
Ongewijzigd (A1.1), nu voor hooguit twee modellen in één leesbeurt (A3). Een model gaat alleen door als het V én U-vast haalt.

## Amendment A5 (2026-12-12, 13:05Z per date -u): place of training, and what L2 may lead to

Written before any Z4 arm was trained on more than two shards, and before any read of set V.

**A5.1 Training on a Kaggle T4.** My runs on node2 slow the GPU training that shares the machine, also when they only use processors of memory
node 0 (12:55Z: its GPU0 went from 98% to 48%, and back to 94% after my job left node 0). The rankers are therefore trained on a Kaggle T4.
- `z4_train.py export` writes the training rows, groups and weights of every fit. `z4_gpu_train.py` trains from them.
- Rows, groups, weights, blank columns, parameters, rounds and seeds are unchanged. Only the device differs (cuda instead of cpu).
- Check: on shards 0-1 with 20 rounds on a processor, 10 of 10 models (Z4b and Z4j, five folds) are byte-identical to those of the A4 code.
- All scoring of held-out molecules stays in `z4_train.py` on node2. The Kaggle kernel computes no score.
- The final models of every arm are trained in the same run, to save a second run. Only those named in `choice.json` are ever scored or used.

**A5.2 L2.** Two reads on open data came in before this amendment (E5 blended with the out-of-fold L2-tims score, no ranker):
- Set U, shards 0-34 without 26, 3,471 molecules: E5 0.6913, with weight 0.5 on L2 0.7316 (+0.040).
- R3DEV, 679 views: weight 0.3 gives +0.0027 [-0.0052; 0.0108]. Class 3 +0.0154 [0.0067; 0.0260], class 1 and class 2 both -0.0057.
- The spectrum-free null scores 0.002 alone on both sets, so library likeness does not explain the L2 score.

The arms with L2 are measured as registered. The owner removed L2 from Track A on 10-12. A model with L2 goes into a submission only after a new,
explicit owner decision, whatever the gates say.

**A5.3** The learning curve (25% and 50% of U) and Z4u stay descriptive. They are run only if time is left.

## Amendment A6 (2026-12-12, 13:35Z per date -u): E5 as the last step is the bar, and the clock of set V

Written while the Kaggle training run is still queued: no Z4 model exists, and nobody has computed a score on set V.

**A6.1 Why.** The last step of the notebook (Stage 11) is worse than the E5 order it starts from. On U, shards 0-34, 3,575 molecules: production
0.6536, E5 as the last step ("V39cu lists") 0.6922. The existing Z3 ranker does not reach that bar either. Z4 could therefore pass G1 (better than
Z3) and still add nothing to V39cu. Known at the time of writing, with the existing Z3 on top of the V39cu lists:

| Order | U (3,575) | against V39cu | R3DEV (679) | against E5 |
|---|---|---|---|---|
| V39cu lists / E5 | 0.6922 | | 0.5045 | |
| Z3, rank 1 fixed | 0.6894 | -0.0029 [-0.0051; -0.0007] | 0.5180 | +0.0135 [0.0074; 0.0199] |
| Z3, rank 1 free | 0.6828 | -0.0094 [-0.0164; -0.0027] | 0.5257 | +0.0211 [0.0049; 0.0383] |
| Z3, route | 0.6791 | -0.0132 [-0.0188; -0.0075] | 0.5219 | +0.0173 [0.0030; 0.0328] |

**A6.2 Base lists.** All lists on U, V and the reserved block are built on the V39cu lists instead of the production lists. "Rank 1 fixed" then means
the E5 rank 1, as it always did on R3DEV. `stage11_sim.py lists` writes the V39cu lists without reading a label, and stops when the production
settings do not give back the notebook's own lists. A Z4 notebook uses the settings of V39cu for Stage 11.

**A6.3 Extra gate G6.** A Z4 arm in a mode must beat the V39cu lists: on U out of fold the lower 95% bound of the paired difference is > 0, and on
R3DEV (the same 679 views) the mean difference with E5 is >= 0. G1 to G5 keep their thresholds; the reference Z3 now has the same base. The choice
rule takes only pairs that pass G1, G2, G3 and G6.

**A6.4 Set V.** One read, one script, every arm frozen with its sha256 on the bus before the read. V can only reject.
- Z4 (at most two models): mean difference >= 0 against Z3 in the same mode and >= 0 against the V39cu lists.
- V39cu: mean difference >= 0 against production.
- A ranker of the other session, if frozen in time: >= 0 against production and >= 0 against the V39cu lists.

**A6.5 Reserved block.** Z4 needs a lower 95% bound > 0 against Z3 in the same mode (as before) and a mean difference > 0 against the V39cu lists.

**A6.6 Clock.** A4 set 17:00Z as the latest time for set V. The runs of V take longer, because they share memory node 1 with another training. The new
latest time is 19:00Z on 12-12. Waiting costs no slot: the next one opens at 00:00Z. If V is not complete at 19:00Z, Z4 goes on without V and the
report says so.

## Amendment A7 (2026-12-12, 15:08Z per date -u): set V shrinks to 9 of its 14 shards

Written before any score on set V was computed and before any V label was read; at this time two shards of V had finished their notebook run.

**A7.1 Why.** The owner asked at 15:02Z to lower the load on node2 and to move work to Colab CPU notebooks and short runs.

**A7.2 What.** V is read on shards 00-08, 819 of the 1,273 molecules. The molecules of V were numbered in the order of sha256(key + salt), so every shard
is a random sample and the first nine are too. Shards 09-11 were stopped at 25 to 40 of 91 molecules, 12 and 13 never started. Their molecules stay
unread. They may serve later as a fresh set, under a new preregistration.

**A7.3 Unchanged.** One read, one script, all arms frozen before it; the rules of A6.4; the latest time of 19:00Z. The interval around a mean difference
becomes about 25% wider. V still only rejects, on the sign of the mean.

## Amendment A8 (2026-12-12, 15:44Z per date -u): the ranker as a share of the leading score

Written before any mix of a Z4 model was scored, and before any read of set V or of the reserved block.

**A8.1 Already seen.**
- The existing Z3 ranker as a share of the leading score, on the 1,229 open molecules of U and on R3DEV (679 views), against the V39cu lists / E5:

| Share | U, open part | R3DEV |
|---|---|---|
| 0.1 | +0.0033 [0.0003; 0.0063] | +0.0060 [0.0006; 0.0133] |
| 0.2 | +0.0039 [0.0004; 0.0075] | +0.0090 [0.0028; 0.0165] |
| 0.3 | +0.0079 [0.0028; 0.0136] | +0.0120 [0.0045; 0.0206] |
| 0.4 | +0.0069 [0.0004; 0.0137] | +0.0180 [0.0092; 0.0277] |
| 0.5 | +0.0055 [-0.0026; 0.0135] | +0.0206 [0.0101; 0.0316] |
| 0.6 | +0.0005 [-0.0085; 0.0090] | +0.0229 [0.0113; 0.0355] |

- Z4b and Z4c out of fold in the three old modes (U 3,575 molecules, V39cu lists 0.6922; R3DEV, E5 0.5045):

| Arm | U fixed / free / route | R3DEV fixed / free / route | R3DEV class 1 / 2 / 3, free |
|---|---|---|---|
| Z4b | 0.7072 / 0.7566 / 0.7283 | 0.5178 / 0.5335 / 0.5248 | 0.712 / 0.583 / 0.393 |
| Z4c | 0.7083 / 0.7611 / 0.7310 | 0.5126 / 0.5232 / 0.5189 | 0.678 / 0.593 / 0.375 |
| E5 | 0.6922 | 0.5045 | 0.738 / 0.596 / 0.295 |

**A8.2 Why.** A ranker that replaces the order wins where the truth is only in PubChem (class 3) and loses where a library knows the answer (class 1).
The hidden test has both. A share keeps the library evidence of E5 in the score.

**A8.3 What.** Two more modes for every arm and for Z3: `mix30` and `mix50`. Leading score = (1 - w) z(E5) + w z(ranker), z over all table rows of the
molecule, w = 0.3 or 0.5, then the last step of V39cu. No other weight is tried on a Z4 model. Check: with w = 0 the code gives back the V39cu lists.

**A8.4 Gates.** For a mix mode G1 becomes: at least +0.02 above the V39cu lists on U out of fold with the lower 95% bound > 0, and the lower bound of the
difference with Z3 in the same mode > 0. G2, G3 and G6 are unchanged. The choice rule stays the highest 0.5 U + 0.5 R3DEV; within 0.003 the order of arms,
then mix30, mix50, route, fixed, free.
Z3 itself in a mix mode needs no training and is a fallback: lower 95% bound > 0 against the V39cu lists on U (3,575 molecules) and >= 0 on R3DEV.

**A8.5 Set V.** Unchanged: one read, 9 shards, V only rejects. The two mix modes of Z3 are read along and need >= 0 against production and against the V39cu
lists.

## Amendment A9 (2026-12-12, 16:10Z per date -u): the joint read of set V and the order of preference

Written after the review in bus message #2698 and before any score of set V. Nothing in the gates or in the choice rule changes.

**A9.1 One read for all arms.** Set V (shards 00-08, 819 molecules) is read once, for production (P), the V39cu lists (E), the chosen Z4 model, the two mix modes of Z3,
and the four frozen arms of the other session (T, B, F, C; C for information only). Their lists, sha256: V_T 748c5176468101b9, V_B 2d216c928a547be7,
V_F d9dd8e15397bf8c1, V_C a82d378d50a37300, V_E5 c3b964bb8b33418f (equal to my V39cu lists for 819 of 819 molecules).

**A9.2 Set V only rejects.** It does not choose between arms. A Z4 model that passes set V and U-vast goes before F, B and T, in that order.

**A9.3 Extra numbers, no gate.** For the chosen mode the report also gives the gain over E weighted by the expected classes of the hidden test:
G(q) = 0.12 d1 + 0.88 ((1 - q) d2 + q d3) for q = 0.5 and q = 0.81, with the differences per class on R3DEV and a 95% interval over identities.

**A9.4 No stacking.** The Z4 ranker is not combined with the CAS9 step of the other session without a test of its own: both lean on the same molecules of set U.

**A9.5 Expectation.** The chosen pair is the best of many arm-mode pairs, so its score out of fold on shards 00-34 is somewhat too high.
The expected score comes from U-vast (shards 35-44).

**A9.6 Time.** If the folds of Z4j are not in at 18:30Z, the choice is made without Z4j and the read goes on.

**A9.7 Cat27.** No arm of this preregistration has category features. Such an arm needs its own amendment before its first score.
