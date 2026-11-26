# Pad 8: het publieke FPNet-recept, zelf en fold-safe hertraind

Claude, 26-11-2026, ±23:20 UTC. Eigenaar: "Je begint de code te reviewen en bereidt de hertraining voor"; "Dit mag als 8e ontwikkelpad verkend worden of het de score verbeteren kan op het leaderboard"; "Met goed maat houden voor het risico gelopen zodat we uiteindelijk enkel onze risicobereidheid hoeven te delen".

## 1. Codereview van de publieke bron

* **Bron:** github.com/cubres/enveda-casmi-2026, commit `477897993f00`, map `reproduction/legacy-v2/`. Dit is de trainingscode achter `prvsiyan/casmi26-fp-models-v2` (`fp_single_s2.pt`, `fp_merged_m1.pt`), die in bijna alle publieke notebooks boven 0,46 zit.
* **Licentie:** alleen de 29 bronbestanden uit `NOTICE` vallen onder Apache-2.0 (`LICENSE_SCOPE.md`). Uitdrukkelijk **niet** gelicentieerd zijn de modelgewichten, caches, kandidaatstructuren en upstream-data. Code overnemen of aanpassen mag dus, met naamsvermelding. De gewichten zelf hebben geen licentie.
* **Gelezen:**
  * `fpmodel.py`, `train_fp4.py` (M1) en de verschillen met `train_fp3.py` (S2);
  * `speclib.py`, `build_dataset.py`, `build_fps.py`, `build_pool.py`, `build_coconut.py`;
  * de README's, de licentiebestanden en de commando's.
* **Beveiliging:**
  * geen netwerkverkeer, geen inloggegevens en geen dynamische code;
  * wel `pickle.load` op eigen tussenbestanden en `torch.load` bij een hervatting. Dat is veilig zolang de bestanden van onszelf zijn. Onze versie gebruikt npz/json in plaats van pickle.
  * Niets van de broncode is lokaal uitgevoerd.
* **Data (compliance):**
  * alleen `train.parquet` (wedstrijddata) en de COCONUT-CSV van september 2026 (CC0);
  * geen NIST, geen MassBank of GNPS van buiten de wedstrijddata, geen andere externe spectra.
  * Volgens de host zijn `train.parquet` en modellen die erop getraind zijn uitdrukkelijk toegestaan (thread 745841).
* **Methode:**
  * **Model:** een transformer over de pieken (d=512, 6 lagen, 8 heads). De m/z-waarden en neutrale verliezen krijgen een sinusoïdale embedding. Een globaal token draagt precursor, botsingsenergie, modus, adduct en instrumentfamilie. Er gaan maximaal 128 pieken in, met diversiteit per venster van 50 Da.
  * **Doel:** 6.930 geselecteerde bits uit Morgan r2 4096 + Morgan r3 4096 + RDKit-pad 2048 + MACCS 167 (bitfrequentie 0,005–0,995).
  * **Verlies:** BCE plus een **contrastieve hard-negative term**: de juiste structuur tegen 63 lokvogels met dezelfde massa (±10 ppm) uit de pool van trainings- en COCONUT-structuren. De score is f·z, de exacte Bayes-loglikelihood op een constante na.
  * **Augmentatie:** piekuitval, intensiteitsruis en m/z-ruis van ±5 ppm. Bij M1 worden met kans 0,6 spectra van dezelfde structuur samengevoegd, zoals bij de test (1–16 spectra per molecuul).
  * **Training:** batch 256, lr 2e-4, warm-up 2.000 stappen. S2 stopt na maximaal 24.000 stappen (gekozen checkpoint: 20.000), M1 na maximaal 50.000 (gekozen: 24.000). Selectie op hard-negative top-1.
* **Gebreken:**
  * de seed wordt pas na de modelinitialisatie gezet, dus het resultaat is niet reproduceerbaar;
  * de validatie gebruikt elke keer een nieuwe willekeurige steekproef met merge-ruis, wat de checkpointkeuze ruisig maakt;
  * de herkomst van de FP-logit-invoer van hun rangschikker is onopgelost.
* **Verschil met onze FPNet's:** de contrastieve term tegen kandidaten met dezelfde massa en de merge-augmentatie. Die sturen direct op wat ons scoort: isomeren in dezelfde massavensters uit elkaar houden. Naar verwachting zit hier de winst.

## 2. Hertraining: eigen implementatie, fold-safe

* **Code:** eigen code, een aanpassing van `fpmodel.py` en `train_fp4.py` onder Apache-2.0 met naamsvermelding (`NOTICE`). Verbeteringen:
  * de seed vóór de initialisatie, en deterministische kernels;
  * een vaste validatieset met vaste merge-seed;
  * npz/json in plaats van pickle;
  * periodieke checkpoints, zodat een weggevallen Colab-sessie kan hervatten.
* **Data:** `train.parquet` en onze eigen COCONUT-catalogus (`coconut_catalog.parquet`, sha `81f3edc1…`, CC0).
* **Fold-safe:** alle 3.110 identiteiten uit onze evaluatie-uitsluitlijst (`fpnet_excluded_identities.json` van fpnet-foldsafe-v5) gaan uit de training **en** uit de pool, dus ook niet als lokvogel. Daarmee blijven DEV, HOLDOUT, FRESHDEV en CONFIRM-200 bruikbaar als rechter.
* **Varianten:** eerst M1 (merge 0,6), daarna S2 (single). De publieke lijn gebruikt beide.
* **Rekenkracht:** Colab-GPU (L4/A100, ehhauwert, ±143 CU vrij), of de eigen server. Niet de Kaggle-GPU: daarvan blijft deze week maar 2,7 uur over.
* **Integratie in de driver:** een nieuwe FPNet-familie "ctr". Per kandidaat de gecentreerde score f·z op dezelfde 6.930 bits. Kandidaatfingerprints worden in de notebook berekend, of vooraf voor de vaste pools.

## 3. Fasen en beslisregels (vooraf vastgelegd)

* **A. Retrieval-screen.** Vergelijk ctr met FP4_A3 (prod + v5) op de same-formula-retrieval van de uitgesloten identiteiten, één keer gelezen, met hetzelfde protocol als Gemini's V6-screen.
  * Door bij MRR ≥ FP4_A3 + 0,02, met een ondergrens van het 90%-interval > 0.
* **B. Paneel.** Voeg z(ctr) als blend toe aan H2e/E5h. Het gewicht w komt uit {0,1; 0,2; 0,3}, gekozen met cross-fit op DEV. Daarna één lezing op FRESHDEV.
  * Door bij dLB ≥ +0,005, ondergrens 90% > 0, en klasse 2 ≥ −0,005.
* **C. Klassement.** Een gelabelde probe: de beste V24-lijn met ctr, gepaard met dezelfde lijn zonder ctr.
* Faalt fase A, dan stopt het pad. Met fase B is het een bewijsprobe, zonder fase B alleen een verkennende probe.

## 4. Risicomaat: maatvoering voor de eigenaar

Elk onderdeel van een inzending krijgt per dimensie een score van 0 tot 3. Het risico van een inzending is **het maximum per dimensie** over al haar onderdelen: de zwakste schakel telt. Aan het eind geeft de eigenaar alleen zijn **risicobereidheid**, de hoogste toegestane score per dimensie. De keuze van de definitieve inzendingen volgt dan mechanisch: de hoogste score binnen die bereidheid. Het register staat in `docs/RISK_REGISTER.json` en wordt per nieuw onderdeel bijgewerkt.

| Dimensie | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| **R1 data/NIST** | alleen wedstrijddata en primaire open bronnen, zelf opgehaald | publieke bron met gedocumenteerde toegestane data, door ons geverifieerd | gedocumenteerd, niet geverifieerd | trainingsdata onbekend |
| **R2 reproduceerbaarheid** (hosteis) | eigen code en pijplijn, door ons opnieuw gedraaid | publieke gelicentieerde code, door ons opnieuw gedraaid | publieke code, niet opnieuw gedraaid | code of data ontbreekt |
| **R3 licentie** | eigen / CC0 / MIT / Apache | CC-BY / CC-BY-SA | niet-commercieel (nu toegestaan) | geen of onduidelijk |
| **R4 gedeeld lot** | eigen | idee of methode publiek, implementatie en gewichten eigen | publieke artefacten die veel teams gebruiken | fork |
| **R5 evaluatielek** | fold-safe aangetoond | fold-safe aannemelijk | deels | getraind op onze evaluatie-identiteiten |
| **R6 looptijd** | < 6 u, gemeten | 6–7 u | 7–8,5 u of niet gemeten | > 8,5 u |

**Huidige stand** (de looptijd volgt uit meetrun V0):

| Onderdeel of route | R1 | R2 | R3 | R4 | R5 | R6 |
|---|---|---|---|---|---|---|
| Onze V24-lijn (V24/V24b/V24e) | 0 | 0 | 0 | 0 | 0 | 2 |
| **Pad 8**: zelf hertraind publiek recept | 0 | 1 | 0 | 1 | 0 | volgt |
| De publieke checkpoints van prvsiyan direct | 1 | 2 | 3 (geen licentie op de gewichten) | 2 | 3 | – |
| Fusie met het publieke notebook van 0,496 | 2–3 | 3 | 2 | 3 | 3 | 3 |
