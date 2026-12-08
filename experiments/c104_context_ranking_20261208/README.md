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

De inferentie neemt een Parquet-shortlist op _group en cand_key, met baseline_rank, dmax en de featurekolommen in de LightGBM-checkpointvolgorde. De modelhash en drempel staan in het manifest. Bij toepassing op het volledige panel draagt baseline_rank de oude rang. De uitvoer voegt de nieuwe rang toe en bewaart de overige kolommen. Het evaluatiebestand bevat de referenties en wordt pas na het voorspellen gebruikt. [Privé model en testbestanden](https://www.kaggle.com/datasets/develuse/casmi26-c104-ranking-fixture) · [Kaggle CPU-controle](https://www.kaggle.com/code/develuse/casmi26-c104-ranking-check)

Gebruik `case_trace.py` en `replay_e5.py` met de vastgelegde R3-, E5-, FPNet- en trainingssnapshot op node2. `fit_ranking.py` schrijft de featurematrix, gewichten en evaluatiebon. `export_fixture.py` maakt de pseudonieme inferentiebundel. `check_inference.py` controleert de hash, alle 750 vergelijkingen en beide exacte C1-04-ranglijsten. `build_case_pdf.py` maakt de paper opnieuw met de twee bewaarde JSON-bonnen, ReportLab, RDKit en Poppler. [Rekenbewijs](case_trace_result.json) · [E5-bijdragen](e5_replayed.json)
