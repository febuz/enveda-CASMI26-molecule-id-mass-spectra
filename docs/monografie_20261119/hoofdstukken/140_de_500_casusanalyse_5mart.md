# De 500-casusanalyse (5mart): methode, vondsten en codeverbeteringen

*Claude, 10 december 2026. Concept: de gepaarde A/B/C/D-uitslagen volgen na de 500-casusruns. Op 15 december 2026 zijn die uitslagen er nog steeds niet; A/B/C/D blijft dus een ontwerp en geen resultaat.*

## Waarom 500 casussen

Rond 0,38 stond de score van het eigen spoor stil. Het klassementsgetal laat niet zien waar een molecuul verloren gaat:
* de juiste structuur komt niet in de kandidatenpool;
* een selectiestap gooit haar weg;
* of de rangschikking zet haar niet bovenaan.

De eigenaar vroeg daarom om een integrale aanpak. Dezelfde 500 moleculen worden steeds opnieuw door de keten gevolgd:
meting → kandidaten → selectie → scores → top-25. Elke verbetering wordt eerst op die casussen getoetst, pas daarna
volgt een inzending.

**Cohort.** 455 uitgebreide dossiers en 45 eerdere ontwikkelcasussen. Samen 262 DEV en 238 TRAIN, met de klassen 125 / 175
/ 200.
* De beschermde eindcohort blijft dicht.
* Twee ontwikkelcasussen hebben spectra die een ander molecuul identificeren dan hun sleutel. Ze blijven in de telling, met
  die reden in het dossier.

## Werkwijze

1. **Dossier per casus** (vast schema). Per casus:
   * de referentiestructuur en de sterkste concurrent, met 21 features;
   * de bronkanalen;
   * pool-aanwezigheid (ruw → voorbereid → E0);
   * rang per stap;
   * bibliotheekcontrole;
   * instrument, adduct, klasse en taxon.
2. **Twintig verbeterpunten per casus.** Een vaste regelbank van 45 hefbomen in tien categorieën kent elke casus een
   casusspecifieke score toe. De categorieën:
   * retrieval;
   * massa en precisie;
   * bibliotheek;
   * augmentatie;
   * datasets;
   * neurale schattingen;
   * ranker;
   * identiteit;
   * fusie;
   * rekenwerk.

   Het mogelijke winstdeel van een casus (1 − RR) wordt naar rato verdeeld. Het gesommeerde aandeel per hefboom is een
   bovengrens voor de prioriteit, geen voorspelling.
3. **Inventaris en datamodel.**
   * Elke gebruikte en nieuwe dataset is in de runtimeweergave geprofileerd: 34 datasets, 23.759 kolommen.
   * Identifiers zijn ingedeeld naar het sleutelniveau van DATAMODEL_V1: representatie, structuur, ik14_std, metric_key,
     query, spectrum.
   * De lineage staat in dbt: bronnen, T1–T6-modellen, sleutelaudits en exposures per notebook.
4. **Featurefabriek.** Vijfhonderd nieuwe kenmerken, alleen uit wat het notebook tijdens de run heeft. Training en
   inferentie zijn daardoor dezelfde code. Tien families:
   * structuur;
   * spectrum×structuur (twintig diagnostische neutrale verliezen);
   * venstertransformaties;
   * isomeer- en scaffoldgroepen;
   * interacties;
   * hogere orde;
   * afgeleiden (tolerantiecurve in eerste en tweede orde, groepsgradiënten);
   * context.
5. **Vier armen** (protocol van Codex):
   * A: oude data, oude methode;
   * B: geïntegreerde data, oude methode;
   * C: oude data, verbeterde methode;
   * D: beide.

   Elke arm krijgt volledige retrieval met fold-veilige gewichten.

   Acceptatie is "winst met bescherming":
   * de ondergrens van het 95%-interval van de gemiddelde MRR-winst > 0;
   * geen klasse verliest meer dan 0,005;
   * de selectiedekking daalt niet.

## Vondsten (gemeten)

| Vondst | Meting | Gevolg |
|---|---|---|
| De popgewicht-klem `min(popw, 0,10)` uit de V39bd-"RC2b-fix" | Behoud van de waarheid in het PubChem-kanaal (klasse 3, hoge resolutie): 84% → 95% bij K300 met z(fp)+1,0·z(pop). Geen train/dev-gat. In de laagste populariteitskwartiel nog +8 pp. | PopW; geen klem meer |
| Het pop-0-quotum (75 plaatsen) | De eigen PubChem-laag bevat ≈ 0 structuren met pop 0: mediaan 0, maximum 1 per venster | Het quotum doet niets |
| Fusie na E5 (stages 6–11) | R3DEV-replay: 0,4927 tegen E5 alleen 0,4924 | De hefboom is pool en E5, niet de fusie |
| Novel-hide-artefact | In R3 komen klasse-3-waarheden alleen via de expansie binnen. Een ranker die op R3 traint, leert "expansion ⇒ waarheid". De gemeten winst van +0,11 is grotendeels dit artefact. E5 gebruikt de feature niet. | expansion, coconut en nat buiten nieuwe rankers; nieuwe kandidaten nooit als expansion markeren |
| Sleutelniveaus | metric_key ≠ ik14_std in 4,93% van de PubChem-laag | Joins via de structurenbrug |
| catalog-fp (9,02M) | De waarheid buiten de pool terug in 2 van 79 gevallen; +331 rijen per venster | Eigenaar: toch volledig opnemen. Verdunning en sanpier-label gedocumenteerd. |
| Laatste 6 inzendingen | Catalogus, stereo M2/M3/M4 en ltims gebruikt geen enkele inzending | 5mart-integratie |
| 500 casussen × 20 punten | Bovenaan staan isomeerdiscriminatie bij gelijke formule (hard negatives, isomeerdruk, atom-pair, positiebewuste FPNet-bits, voorwaartse spectra), dan het massa-anker, in-silico-bibliotheekdekking, catalogusdekking en PopW | Volgorde van het verbeterplan |
| 500 features (R3DEV, 5-fold, artefactvrij) | Basis 0,527 → +479 features 0,555; E5 0,509 | E6-ranker |

Die laatste regel is een afzonderlijke meting op R3DEV en geen uitslag van de A/B/C/D-opzet. Houd beide gescheiden: R3DEV bevat geen enkel timsTOF-spectrum, terwijl de verborgen test volledig timsTOF is.

## Codeverbeteringen (met commits)

| Verbetering | Commits |
|---|---|
| PopW-arm en Max-arm (A2/A4/A3/A8, signed ppm) | f901c243, 8486c017, 50a0b7e6 |
| 5mart-bouwer | 78cd3906 |
| Kernelmap, met een registry die de guard-bronpolicy doorstaat | — |
| dbt-project en inventaris | a1a7689c, cc0b1bed |
| structure_index (T1 + L4) | 2012fab4 |
| Featurefabriek en case-levers | 2012fab4, a1a7689c |

**Onderdelen van de 5mart-bouwer:**
* een catalogus-kanaal zonder expansion-vlag;
* PubChem K1500 met venster-sidecar;
* een E6-stage;
* gedeelde fingerprints voor l2tims en ltims, plus de hub.

## Beperkingen

* **Geen timsTOF in R3,** terwijl de verborgen test volledig timsTOF is. De DEV→LB-overdracht was historisch ongeveer nul.
* **fp_mlp verschilt tussen training en inferentie** (FPNet v5 tegen v7). E6 gebruikt daarom vooral venster-genormaliseerde
  vormen.
* **ltims en FPNet v7 (deploy)** hebben de R3-identiteiten gezien. In de casusruns zijn ze "niet beschikbaar".

## Drie dingen die apart gemeten moeten worden (toegevoegd 15 december 2026)

Een enkel eindgetal per variant verbergt drie verschillende effecten. De oplossingsverslagen na de deadline laten zien hoe duur dat is: bij het team op plaats 2 haalde de publiek sterkste fusie 0,569 publiek en 0,427 privé, terwijl de twee geselecteerde runs op 0,551 publiek en 0,486 en 0,483 privé uitkwamen. Wie alleen het eindgetal leest, trekt daar de verkeerde conclusie uit.

Meet daarom afzonderlijk:

1. **Generatie.** Hoeveel nieuwe juiste identiteiten voegt de generator toe aan de pool? Dit is een recallmaat en wordt gemeten vóór enige rangschikking.
2. **Rangwinst.** Wat doet de rangschikker binnen een vaste formulepool? Bij een zuivere herschikking van dezelfde 25 kandidaten moet recall@25 exact gelijk blijven; elke afwijking is een fout in de opzet en moet worden onderzocht vóór enige interpretatie.
3. **Selectie.** Wat zou een achteraf gekozen maximum hebben opgeleverd? Dit is geen resultaat maar een bovengrens, en hoort in een eigen kolom naast de werkelijk geselecteerde inzending.

Voor de vergelijking op dezelfde 500 identiteiten en vaste kandidatenlijsten gelden vier condities: A behoudt de basis, B wijzigt alleen de eerste keuze, C gebruikt alleen de paarsgewijze route, D kiest per spectrum één volledige lijst volgens een vooraf vastgelegde regel. Gebruik alleen waarneembare signalen, train de keuze buiten de evaluatiefold, en registreer per identiteit de oude en nieuwe rang, winst en verlies op rang 1, MRR@25, recall@25 en rekentijd. Rapporteer per klasse gepaarde verschillen met een bootstrapinterval per molecuul.

## De 455-casusuitbreiding en de V39cp-testcaseronde (toegevoegd 15 december 2026)

Naast de 500-casusopzet hierboven bestaat een tweede, grotere casusverzameling met een eigen index. Deze paragraaf legt vast wat daaruit af te lezen is. Bron: de casusindexpagina `casmi26_455_extra_20261209/00_index.html`, uitgelezen op 15 december 2026 in de toestand notebook V39cp, emmer MRR 0–0,2, casus U5K_0007.

**De ronde.** Notebook `V39cp_v2_U`, sha256 `bdec00ddb4a39e70`, met de zoo-ranker Z3/A2 en plaats 1 vastgezet. Over 1.229 casussen geeft die ronde MRR 0,672, met 653 casussen op rang 1. De publieke score van de bijbehorende inzending was 0,381, ingediend op 12 december.

| Emmer | Casussen | Wat die rang betekent |
|---|---:|---|
| MRR 0,8–1,0 | 653 | rang 1 |
| MRR 0,6–0,8 | 0 | geen rang mogelijk |
| MRR 0,4–0,6 | 224 | rang 2 |
| MRR 0,2–0,4 | 163 | rang 3, 4 of 5 |
| MRR 0–0,2 | 189 | rang 6 of hoger, of buiten de top 25 |

De lege emmer is geen gat in de waarneming maar een eigenschap van de maat: de reciproke rang neemt alleen de waarden $1, \tfrac12, \tfrac13, \ldots$ aan, en tussen 0,5 en 1,0 ligt geen enkele daarvan. Dat de telling precies op 1.229 uitkomt en de verboden emmer leeg blijft, is een geslaagde sluitcontrole op de index zelf: het sluit uit dat de emmers uit een afgeleide of afgeronde grootheid zijn gevuld.

**Afscherming en lekcontrole.** Voor deze ronde zijn 4.615 InChIKey-blokken verwijderd uit de spectrabibliotheken (50.399 rijen in de volledige, 18.151 in de cap-3-variant), uit de referentiecatalogus (2.080 rijen), uit de trainingscatalogus (4.615 rijen) en uit de trainingsvlag van de prior. De lekscan vond het antwoord daarna niet terug in bibliotheken, referenties of trainingscatalogus, en geen actief model is op deze moleculen getraind (bus #2641 en #2644). Dit is een negatieve controle op datalekken, niet op structuurprioren; de permutatietoets uit hoofdstuk 136 blijft daarnaast nodig.

**Wat bewust buiten de index blijft.** Van 3.386 moleculen staan de uitkomsten niet op de pagina: de controleklassen 1 en 2 van FPNet v7 (bus #2643) en het vooraf vastgelegde deel in de shards 35 tot en met 44 (preregistratie Z4, A1.1). De eigenlijke eindtoets is de doorsnede van die twee: **688 moleculen die geen enkele ranker heeft gezien** (bus #2646). Zolang die doorsnede niet is uitgelezen, is elke uitspraak over generalisatie van deze ronde voorlopig.

**Status.** De pagina merkt de ronde aan als nog niet bevestigd. De cijfers hierboven zijn daarom een vastlegging van wat de index toont, geen bevestigd resultaat. Bij bevestiging hoort te worden gemeld welke van de 688 moleculen zijn gebruikt en of de afscherming op dat moment nog gold.
