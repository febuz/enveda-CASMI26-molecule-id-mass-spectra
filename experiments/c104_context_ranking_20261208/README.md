# CASMI26 rangdiagnose C1-04

De gecontroleerde uitrol zet k350 bovenaan na zowel de oorspronkelijke E5- als E0-rangschikking. De twee replays bewaren elk 522 kandidaatrijen. De PDF bevat de originele SMILES, beide structuurtekeningen, de berekening van de massarang, de herberekende bijdragen aan E5 en E0, de opgeslagen E1U-scores en een afbeelding van het uitgevoerde rekenblok. [Nederlandse paper](../../output/pdf/casmi26_c1-04_rangdiagnose_nl.pdf)

## Selectie en rangbeslissing

De basisvolgorde is de bewaarde E0-score met de metrische kandidaatsleutel als tweede sorteersleutel. Selecteer de eerste twaalf kandidaten en maximaal zes extra kandidaten met een positieve directe bibliotheekscore. LightGBM LambdaRank gebruikt onder meer de scoreafstand tot rang 1, gemeten library-bewijs, berekende fragmentovereenkomst, fingerprintscore, herkomst en structuurkenmerken. Het model vergelijkt de sterkste geselecteerde kandidaat met de bestaande koploper. De rangwissel vereist een scorevoordeel van minstens 0,50 en een bestaande koploper met dmax onder 0,70. Het bevat één ruil tussen twee bestaande posities. [Inferentiecode](apply_ranking.py)

De uitgebreide variant voegt per acquisitie adduct en polariteit, instrumentgroepen, botsingsenergie, hogere momenten van de intensiteitsgewogen m/z-verdeling, precursorresiduen, fragmentdekking, neutral losses en interacties toe. Bij C1-04 is de berekende natriumdekking voor k350 en k500 gelijk, 0,01963. In de negatieve acquisitie zijn de waarden 0,02520 en 0,37768. De aanvullende variant kiest k299. Die uitkomst laat zien waarom de cohortscore en individuele gevalsuitkomsten apart zichtbaar moeten blijven. [Featuregeneratie](context_features.py) · [Ablaties en kenmerken](ranking_report.json)

## Gemeten resultaat

Vier vaste, op canonieke identiteit gegroepeerde R3TRAIN-folds leveren de voorspellingen waarop de beslisdrempel is gekozen. Het eindmodel is op R3TRAIN gefit en vervolgens op de 750 reeds gebruikte R3DEV-views van 300 andere identiteiten gemeten. R3HOLD bleef afgeschermd. De gebruikte E0-basis is de gearchiveerde C1-replay. Eerder bedroeg het verschil met de volledige E5-reconstructie maximaal 0,08642 over 41 van 3837 views. Voor C1-04 zijn beide oorspronkelijke scorevolgordes opnieuw berekend. [Trainingsscript](fit_ranking.py) · [Historische pariteit](../joint_matrix_20261206/results/e1_r3_report.json)

| R3DEV | Views | MRR@25 E0 | MRR@25 rangschikker | Gewonnen rang 1 | Verloren rang 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Klasse 1 | 150 | 0,7323 | 0,7407 | 2 | 0 |
| Klasse 2 | 300 | 0,5973 | 0,6119 | 7 | 0 |
| Klasse 3 | 300 | 0,3035 | 0,3386 | 16 | 0 |
| Totaal | 750 | 0,5068 | 0,5283 | 25 | 0 |

De gepaarde 95%-bootstrapinterval voor de totale winst is [0,0126; 0,0321] over identiteiten. Voor klasse 1 loopt het interval van 0,0000 tot 0,0217. Recall@25 bedraagt 0,7827 voor beide ordeningen. De uitgebreidere acquisitievariant haalt 0,5287 over alle views en 0,7340 op klasse 1, met één gewonnen en één verloren eerste plaats binnen die klasse. De eenvoudiger rangschikker kiest k350 en geeft in deze vergelijking minder verlies op rang 1. De cijfers horen bij deze ontwikkelreplay. [Afzonderlijke uitvoeringsbon node2](node2_inference_receipt.json)

## Uitvoeren en hergenereren

De inferentie neemt een Parquet-shortlist op _group en cand_key, met baseline_rank, dmax en de featurekolommen in de LightGBM-checkpointvolgorde. De modelhash en drempel staan in het manifest. Bij toepassing op het volledige panel draagt baseline_rank de oude rang. De uitvoer voegt de nieuwe rang toe en bewaart de overige kolommen. Het evaluatiebestand bevat de referenties en wordt pas na het voorspellen gebruikt. [Privé model en testbestanden](https://www.kaggle.com/datasets/develuse/casmi26-c104-ranking-fixture) · [Kaggle CPU-controle](https://www.kaggle.com/code/develuse/casmi26-c1-04-ranking-check)

Gebruik `case_trace.py` en `replay_e5.py` met de vastgelegde R3-, E5-, FPNet- en trainingssnapshot op node2. `fit_ranking.py` schrijft de featurematrix, gewichten en evaluatiebon. `export_fixture.py` maakt de pseudonieme inferentiebundel. `check_inference.py` controleert de hash, alle 750 vergelijkingen en beide exacte C1-04-ranglijsten. `build_case_pdf.py` maakt de paper opnieuw met de twee bewaarde JSON-bonnen, ReportLab, RDKit en Poppler. [Rekenbewijs](case_trace_result.json) · [E5-bijdragen](e5_replayed.json)

## Vier afzonderlijke casuspapers

| Casus | Beslissing | Geverifieerd bronbewijs |
| --- | --- | --- |
| [C1-03 · Schimmel](../../output/pdf/casmi26_c1-03_rangdiagnose_nl.pdf) | k117 op rang 1, beschermd door de directe score 0,980477 | MoNA-rij 1509527 en QNP-rij 363013 |
| [C2-02 · Bacterie](../../output/pdf/casmi26_c2-02_rangdiagnose_nl.pdf) | k221 op rang 1 via kandidaatchemie en spectrumfeatures | QNP-rij 459554 en nul directe match na bron- en klassefilter |
| [C3-12 · Plant](../../output/pdf/casmi26_c3-12_rangdiagnose_nl.pdf) | k389 gaat van 3 naar 2 door BIO | QNP-rij 338242 voor k389, pluskal-rij 1973567 voor de concurrerende k526 |
| [C3-06 · Precisie](../../output/pdf/casmi26_c3-06_rangdiagnose_nl.pdf) | Afwezig in de E5-pool, teruggevonden in de bredere QNP-massazoekruimte | Drie RIKEN-acquisities met 231,000 m/z en QNP-rij 39625 |

`series_evidence.py` zoekt de referentierijen terug en reconstrueert E5 en E0 per casus. De bewijsuitvoer bevat de gemeten en berekende features per kandidaat en de exacte featurevolgorde per expert. Voor de oorspronkelijke C1-04 reproduceert acquisitie 2 de directe match met pluskal-rij 1975695. `build_series_pdfs.py` bouwt de vier documenten uit de casusdata en batchbon. [Casusbewijs](series_evidence.json) · [Beslissingen per casus](series_batch_cases.json)

## Toepassing op volledige kandidaatpanels

De batchlaag koppelt de kandidaten op zoekgroep en identiteit, scoort de shortlist en zet een eventuele rangwissel terug in het volledige panel. De beslisbon meldt per zoekgroep het directe bewijs, de geselecteerde topkandidaat en of een rang is gewisseld. Invoer voor de rangbeslissing bestaat uit meet- en kandidaatfeatures. Het ontwikkellabel komt alleen voor in de evaluatie.

De node2-uitvoering verwerkte 3.083.746 rijen voor 3.837 zoekgroepen, inclusief 3.087 trainingsviews voor de uitvoeringstest. De beslislaag scoorde 48.274 kandidaten of 1,57% van het volledige panel. Er volgden 263 rangwissels, waarvan 64 in de afzonderlijke 750 R3DEV-views. De 783 koplopers met directe score vanaf 0,70 hielden rang 1. De batchstap kostte 1,83 seconden bij vooraf berekende features. [Batchcode](batch_rank.py) · [Batchbon](batch_receipt.json) · [Kaggle CPU-bon](kaggle_inference_receipt.json)

Het massaonderzoek uit C3-06 is als afzonderlijke selectiestap toegepast op 300 R3DEV-identiteiten. Vier hadden meerdere grof gerapporteerde QQ-precursors. De gewone zoekvensters gaven bij die vier 0 catalogustreffers voor de referentie. Het getoetste afrondingsvenster gaf er 4, inclusief drie andere identiteiten. Voor C3-06 groeide de shortlist vóór klassefilters van 15 naar 954 QNP-structuren. Dit meet catalogusdekking vóór kandidaatselectie en ranking. [Precisiecode](mass_context_audit.py) · [Massa-audit](mass_context_receipt.json)
