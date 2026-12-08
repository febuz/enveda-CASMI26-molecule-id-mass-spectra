# Numerai Signals en cross-sectionele rangschikking van moleculen

Dit hoofdstuk legt een structurele onderzoeksanalogie tussen molecuulidentificatie uit tandem-massaspectrometrie (CASMI26) en een cross-sectionele financiële voorspelcompetitie zoals **Numerai Signals**. De analogie dient als conceptueel en methodologisch raamwerk om featuregroepen, risico's van rangschikkingsfouten en regime-verschuivingen tussen ontwikkeldata en de verborgen test scherp te scheiden. Zij bewijst op zichzelf geen scorewinst: iedere hieruit afgeleide featuregroep moet afzonderlijk via een vooraf vastgelegde ablatie en negatieve controle worden getoetst.

## 1. De formele afbeelding tussen massaspectrometrie en kwantitatieve financiën

In **Numerai Signals** ontvangt de onderzoeker markt-impulsen (nieuwsberichten, thema's, sentiment en macro-indicatoren) en moet zij voor een universum van effecten een cross-sectionele rangschikking voorspellen. In CASMI26 doet zich een verwante structuur voor, waarbij de officiële wedstrijdsleutel de stereo-vrije 14-teken `InChIKey` blijft:

| Kwantitatieve financiën (Numerai Signals) | Molecuulidentificatie (CASMI26) | Operationele betekenis in de pijplijn |
|---|---|---|
| Nieuwsbericht / markt-impuls op dag $t$ | Tandem-massaspectrum ($m/z$, intensiteit, precursor, botsingsenergie) | Ruwe observatie per query (`molecule_id`) |
| Onderwerpen en indicatoren in het nieuws | Diagnostische pieken, neutrale verliezen en fragmentatiepatronen | Signaaldragers in FPNet, UltraMS, FraGNNet en FIORA |
| Sector of index-mand (vergelijkbare schaal) | Brutoformule (`formula`, indien bekend) of kandidaatgroep | Afbakening van de vergelijkbare kandidaatset |
| Concernnaam / overkoepelend bedrijf | `InChIKey14` (officiële metric-identiteit) | Blijft het vaste evaluatiedoel van de competitie |
| Specifieke verhandelbare effectenklasse / ISIN | Volledige bron-**SMILES** (inclusief eventuele `@`/`@@` en `E/Z`) | Rijke bronrepresentatie voor feature-extractie (mits beschikbaar) |
| Geconcentreerde top-25 long-portefeuille | De `25` gerankte kandidaat-SMILES (`MRR@25`) | Positie 1 weegt $1{,}0$, positie 2 weegt $0{,}5$, positie 25 weegt $0{,}04$ |
| Market-cap / liquiditeitsprior | PubChem-populariteit (`pop`), `parent_prior` en bibliotheekdekking | Sterke basisprior in de rangschikking |
| Backtest-lek vs. out-of-sample regime | Zichtbare `test.parquet` (`train`-kopieën) vs. verborgen test | Train-kopieën zijn onbruikbaar als bewijs voor live-kwaliteit |

In `MRR@25` heeft positie 1 het hoogste gewicht. Het verdringen van een sterke basiskeuze door een onvoldoende gekalibreerd signaal kan leiden tot een fors verlies op het publieke leaderboard: zo scoorde `V39w` `0,346` tegenover `V39s` `0,385` (een gemeten officiële delta van `-0,039`, waarbij het exacte mechanisme op de verborgen test niet uit de zichtbare placeholder-`test.parquet` kan worden afgeleid; zie `docs/GTEST_2026-12-06.md`).

## 2. Portefeuillekeuzes: rang 1–2 vergrendelen als ontwerpkeuze, staart 3–25 als toetsdomein

Uit het verliesbudget op `R3DEV` (`experiments/target0485_20261206/loss_budget_report.json`) en de publieke `0,488–0,521`-notebooks (`docs/LEARNINGS_PUBLIC_GOLD_NOTEBOOKS_2026-12-06.md`) blijkt dat het vergrendelen van `rank 1–2` en het uitsluitend herordenen van de staart (`rank 3–25`) één concrete **experimentele ontwerpkeuze** is met een eigen winstplafond en risico—geen universele natuurwet. Een voldoende sterk en goed gekalibreerd model kan in principe ook een verkeerde `rank 1` herstellen; omgekeerd verkleint een vaste `top-2` het risico op grote regressies bij zwakkere of experimentele signalen.

Bij rangschikkingsfusies wordt vaak per kandidaatgroep (zoals de beweeglijke staart `rank 3–25` of per formulegroep) gestandaardiseerd (`_z`). **Belangrijk methodologisch voorbehoud:** eenvoudige $z$-standaardisatie brengt gemiddelde en schaal op één lijn, maar is **geen** factorneutralisatie in financiële zin. Zij verwijdert geen correlatie tussen een nieuwe featuregroep en de bestaande basisranker of tussen gedeelde pretraining-modellen onderling. Eventuele orthogonaliteit of toegevoegde waarde moet daarom altijd empirisch met afzonderlijke ablaties op dezelfde pool worden getoetst.

## 3. Vijf te toetsen featuregroepen vanuit de financiële analogie

De analogie suggereert vijf inhoudelijk te onderscheiden **featuregroepen** voor klasse 2 en 3 (waarbij eventuele onafhankelijkheid of meerwaarde niet wordt aangenomen, maar per arm getoetst):

- **Groep A — Bronstructuur en stereochemie-dichtheid (vóór deduplicatie):** Vergelijkbaar met het behouden van effectenklassen onder één concern alvorens te aggregeren. Indien bron-SMILES stereocentra (`@`/`@@`) of `E/Z`-bindingen bevatten, horen deze kenmerken in een gescheiden bron-sidecar vóór een eventuele `InChIKey14`-deduplicatie berekend te worden, terwijl `InChIKey14` de officiële metric-identiteit blijft (`experiments/class23_information_review_20261207/retention_contract.json`).
- **Groep B — Adduct-propensiteit (`APRIOR`) en domein-normalisatie:** De relatieve voorkeur van een structuur voor een specifiek adduct (`[M+H]+`, `[M-H]-`, `[M+Na]+`, `[2M+Na]+`), fold-safe geschat op eigen `train.parquet`-labels en gestandaardiseerd binnen de getoetste kandidaatselectie (in hoofdstuk 138 getoetst op de beweeglijke staart `rank 3–25`).
- **Groep C — Biologische en enzymatische context (`M1`–`M3`):** Taxonomie (`LOTUS`), enzym-orthologie (`Rhea`/`Swiss-Prot`, `M2`) en eiwit-ligand-pockets (`AlphaFold`, `M3`).
- **Groep D — Voorwaartse spectrale modellen en onderlinge spreiding:** Voorwaartse spectrumvoorspellers (`FraGNNet`, `FIORA`, `ICEBERG`, `GLACIER`) en spectrale embeddings (`UltraMS`). Door mogelijke gedeelde trainingsbronnen of gelijkaardige fragmentatieregels zijn deze modellen niet per definitie onafhankelijk; zowel hun gemiddelde overeenkomst als hun onderlinge spreiding dient via ablatie te worden getoetst.
- **Groep E — Batch-regime en buurnetwerk (`P2`):** Gecorreleerde patronen binnen een meetbatch, strikt begrensd op de staart en fail-closed bij ontbrekende piekoverlap.

## 4. Regime-verschuiving en de rol van negatieve controles

In kwantitatieve financiën is de belangrijkste verdediging tegen *backtest overfitting* het vergelijken van een strategie tegen een **gepermuteerde signaalcontrole** bij gelijke dekking. In CASMI26 vervult de **shuffled-query controle** (met identieke kandidaatdekking) die rol. Wanneer een nieuwe featuregroep in de echte arm weliswaar de volgorde wijzigt, maar `net_real_minus_shuf` rond nul blijft—zoals waargenomen bij zowel het `P2`-buurnetwerk op `R3DEV` (`PR #82`) als de lineaire `APRIOR`-toets op `FRESHDEV` in hoofdstuk 138—toont dat aan dat deze specifieke configuratie geen bruikbaar query-specifiek signaal toevoegt. Een `NO_PROMOTION`-besluit voorkomt dan onnodig risico op het leaderboard.
