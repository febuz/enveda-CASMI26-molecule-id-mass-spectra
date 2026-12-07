# Numerai Signals en cross-sectionele rangschikking van moleculen

Dit hoofdstuk legt een structurele analogie tussen molecuulidentificatie uit tandem-massaspectrometrie (CASMI26) en een cross-sectionele financiële voorspelcompetitie zoals **Numerai Signals**. De analogie dient niet als metafoor achteraf, maar als wiskundig en methodologisch raamwerk om feature-families, risico's van rangschikkingsfouten en regime-verschuivingen tussen ontwikkeldata en de verborgen test scherp te scheiden.

## 1. De formele afbeelding tussen massaspectrometrie en kwantitatieve financiën

In **Numerai Signals** ontvangt de onderzoeker markt-impulsen (nieuwsberichten, thema's, sentiment en macro-indicatoren) en moet zij voor een universum van verhandelbare effecten een cross-sectionele rangschikking voorspellen. In CASMI26 doet zich exact dezelfde structuur voor:

| Kwantitatieve financiën (Numerai Signals) | Molecuulidentificatie (CASMI26) | Operationele betekenis in de pijplijn |
|---|---|---|
| Nieuwsbericht / markt-impuls op dag $t$ | Tandem-massaspectrum ($m/z$, intensiteit, precursor, botsingsenergie) | Ruwe observatie per query (`molecule_id`) |
| Onderwerpen en indicatoren in het nieuws | Diagnostische pieken, neutrale verliezen en fragmentatiepatronen | Signaaldragers in FPNet, UltraMS, FraGNNet en FIORA |
| Sector of index-mand (vergelijkbare balansgrootte) | Brutoformule (`formula`) | Harde massafilter en normalisatiedomein (`_z` per formule) |
| Concernnaam / overkoepelend bedrijf | `InChIKey14` (2D-connectiviteit zonder stereochemie) | Wedstrijdsleutel voor evaluatie, maar grover dan de echte structuur |
| Specifieke verhandelbare effectenklasse / ISIN | Volledige isomere **SMILES** (inclusief `@`/`@@` en `E/Z`) | Het daadwerkelijk te voorspellen molecuul met eigen 3D-/enzymgedrag |
| Geconcentreerde top-25 long-portefeuille | De `25` gerankte kandidaat-SMILES (`MRR@25`) | Fout op positie 1 weegt $1{,}0$, positie 2 weegt $0{,}5$, positie 25 weegt $0{,}04$ |
| Market-cap / liquiditeitsprior | PubChem-populariteit (`pop`), `parent_prior` en bibliotheekdekking | Sterke basisprior, mits niet blind tegen het spectrum in ingezet |
| Backtest-lek vs. out-of-sample regime | Zichtbare `test.parquet` (`train`-kopieën) vs. verborgen test | Train-kopieën geven schijnzekerheid (`0,964` pseudo-MRR vs. `0,385` LB) |

Deze afbeelding verklaart waarom een ogenschijnlijk kleine modelwijziging op het leaderboard enorm kan uitslaan: in `MRR@25` gedraagt positie 1 zich als een geconcentreerde kernpositie. Het verdringen van een zekere bibliotheektreffer (een "blue chip" in klasse 1) door een onvoldoende gekalibreerd nieuw model leidt tot een asymmetrisch verlies, vergelijkbaar met het vervangen van een liquide kernpositie door één ongeteste factor-bet (`V39w` verloor precies daardoor `0,039` op het publieke bord).

## 2. Portefeuille-discipline: rang 1–2 vergrendeld, staart 3–25 beweeglijk

Uit zowel het verliesbudget op `R3DEV` (`experiments/target0485_20261206/loss_budget_report.json`) als de analyse van de publieke `0,488–0,521`-notebooks (`docs/LEARNINGS_PUBLIC_GOLD_NOTEBOOKS_2026-12-06.md`) volgt één consistente regel voor portefeuilleconstructie:

1. **Beschermde kern (`rank 1–2`):** Wanneer een referentiebibliotheek (`V39s`) een sterke directe match heeft of de basisranker een hoge marge toont, is de verwachte winst van herordenen op positie 1 negatief zodra het extra signaal ruis bevat.
2. **Staart-alpha (`rank 3–25`):** In klasse 2 en 3 zit de werkelijke rangschikkingswinst in het herschikken van kandidaten op posities `3–25` binnen dezelfde brutoformule, mits de kandidaatruimte rijk genoeg is en het extra signaal aantoonbaar orthogonaal is aan de basisscore.
3. **Cross-sectionele neutralisatie:** Net zoals een financiële factor eerst binnen zijn sector wordt genormaliseerd, moet een spectraal of biologisch signaal binnen dezelfde brutoformule (en waar mogelijk binnen dezelfde query-adduct/energiecontext) worden ge-$z$-scoord (`_z`), zodat verschillen in molecuulgrootte of ionisatierijkdom niet als valse zekerheid worden meegeteld.

## 3. Vijf causale feature-families vanuit de financiële analogie

De analogie levert vijf scherp gescheiden feature-families op voor klasse 2 en 3:

- **Familie A — Effectenklasse en stereochemie-dichtheid (vóór deduplicatie):** In Numerai worden dochter-tickers en preferente aandelen niet vóór de feature-berekening weggegooid. In CASMI26 betekent dit dat stereocentra (`n_chiral_tot`, `n_chiral_def`, `frac_chiral_def`), `E/Z`-bindingen en de spreiding van scores over stereo-isomeren (`isomer_pool_count`, `isomer_score_spread`) berekend moeten worden *voordat* er eventueel op `InChIKey14` wordt samengevoegd.
- **Familie B — Adduct-propensiteit (`APRIOR`) en sector-neutralisatie:** De gevoeligheid van een molecuul voor een specifiek adduct (`[M+H]+`, `[M-H]-`, `[M+Na]+`, `[2M+Na]+`) is analoog aan de gevoeligheid van een aandeel voor een specifiek nieuwsthema. Dit signaal is fold-safe te leren uit uitsluitend de officiële `train.parquet`-labels.
- **Familie C — Biologische en enzymatische fundamentals (`M1`–`M3`):** Taxonomie (`LOTUS`), enzym-orthologie (`Rhea`/`Swiss-Prot`, `M2`) en eiwit-ligand-pockets (`AlphaFold`, `M3`) vormen de fundamentele aanbodketen (*supply chain*): kan de natuur dit molecuul daadwerkelijk biosynthetiseren?
- **Familie D — Forward-physics consensus en meningsverschil (`disagreement`):** Onafhankelijke voorwaartse modellen (`FraGNNet`, `FIORA`, `ICEBERG`, `GLACIER`) en spectrale embeddings (`UltraMS`) fungeren als onafhankelijke analisten op hetzelfde nieuwsbericht; niet alleen hun gemiddelde cosinus, maar ook hun onderlinge spreiding (*analyst dispersion*) draagt informatie.
- **Familie E — Batch-regime en buurnetwerk (`P2`):** Gecorreleerde reacties binnen dezelfde meetbatch, strikt begrensd op de staart (`rank 3–25`) en fail-closed bij ontbrekende piekoverlap.

## 4. Regime-verschuiving en de les van negatieve controles

In kwantitatieve financiën is de belangrijkste verdediging tegen *backtest overfitting* het vergelijken van de echte strategie tegen een **gepermuteerde signaalcontrole** (willekeurig verwisselde nieuwsdagen bij gelijke dekking). In CASMI26 vervult de **shuffled-query controle** exact die rol. Wanneer een nieuwe feature in de echte arm weliswaar beweegt, maar `net_real_minus_shuf` rond nul blijft (zoals gemeten in hoofdstuk 138 voor zowel kale `APRIOR` als het `P2`-buurnetwerk op `R3DEV`), bewijst dat dat de feature geen echte query-specifieke informatie toevoegt. Het strikte `NO_PROMOTION`-besluit voorkomt dan dat een schijnwinst op een ontwikkelpanel wordt omgezet in een live verlies op het leaderboard.
