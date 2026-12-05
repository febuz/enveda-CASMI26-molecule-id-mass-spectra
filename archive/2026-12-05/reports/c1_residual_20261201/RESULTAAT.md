# C1/C1b CAS9: gebouwd en getest, niet gepromoveerd

Geen van de zes onderzochte armen haalt de vooraf vastgelegde ontwikkelgrens van +0,004 MRR@25. De hoogste trainingsdelta is klein en houdt niet betrouwbaar stand op het hergebruikte R3DEV-cohort. De officiële referentie blijft V26e met 0,381; er is geen C1-inzending gedaan.

De nieuwe correctielaag is onderzocht op 3,083,746 kandidaatregels, 1.200 TRAIN-identiteiten en 300 DEV-identiteiten. TRAIN telt 3.087 querygroepen, DEV 750. Alle ontbrekende waarheden en lege kandidaatpools blijven in de evaluatienoemer. R3HOLD is niet geëvalueerd.

## Gemeten uitkomsten

De tabel toont alleen verkennende scores op een reconstructie van het vaste E5-recept. De folds scheiden de nieuwe correctielaag; zij maken de oorspronkelijke experts niet alsnog onafhankelijk. Dit zijn geen Kaggle-scores.

| Proef | Arm | ΔMRR TRAIN OOF | 90%-interval | Δklasse 2 TRAIN | ΔMRR hergebruikt DEV |
|---|---|---:|---|---:|---:|
| C1 | bi | +0.000218 | [+0.000063, +0.000377] | -0.000118 | +0.000082 |
| C1 | jepa | +0.000310 | [+0.000117, +0.000519] | +0.000034 | +0.000083 |
| C1 | both | +0.000194 | [+0.000036, +0.000349] | -0.000132 | +0.000078 |
| C1b | bi | +0.001412 | [+0.000166, +0.002706] | +0.001700 | -0.000713 |
| C1b | jepa | +0.001320 | [+0.000249, +0.002431] | +0.001469 | +0.000105 |
| C1b | both | +0.001140 | [+0.000060, +0.002268] | +0.001413 | +0.000081 |

Hoogste waargenomen TRAIN-delta (C1b-bi): 0.565004 → 0.566416. Op DEV is de delta -0.000713, met 90%-interval [-0.002494, +0.000709]. Alle zes modellen blijven onder de magnitudegrens; de opgeslagen keuze is de basisfallback.

Relevantie, rang en tijd zijn apart gemeten:

- Kandidaatdekking is voor alle armen identiek: 86.85% op TRAIN en 88.00% op DEV. Er is geen kandidaatbron toegevoegd.
- Top-1 op TRAIN: 46.6796% voor de basis en 46.7444% voor de hoogste trainingsdelta. Recall@25: 80.7256% → 80.8876%.
- De losse correctiestap gaf op 100.000 synthetische kandidaatregels exact dezelfde scores na optimalisatie: 8,009 s → 0,195 s. Dit meet alleen de correctiestap; totale CAS9-productie-inferentie is niet gemeten.
- Basisreconstructie op node2: 1484.7 s. De definitieve C1-screen duurde 129.1 s; C1b 32.7 s. Er is geen GPU gebruikt.

## Wat is geïmplementeerd

Een begrensde pairwise-logistische CAS9-correctie bovenop vaste E5-checkpoints en vaste gewichten. De oorspronkelijke bibliotheekwinnaar behoudt rang 1 bij zijn eigen dmax ≥0,7. Ontbrekende CAS9-scores geven nul correctie. Kenmerken worden gekoppeld via de oorspronkelijke panelhash en rijpositie; relatieve waarden worden na kandidaatselectie opnieuw berekend.

C1b laat de basiskenmerken tijdens het leren staan, maar gebruikt bij het toepassen alleen de nieuwe spectrale coëfficiënten. Deze tweede hypothese is na de eerste kleine uitkomsten vastgelegd, vóór haar eigen scores. Er zijn dus zes armen onderzocht; C1b is adaptieve verkenning en geen onafhankelijke bevestiging.

## Controle en bewijsgrenzen

- 12 node2-CPU-tests slagen, inclusief ontbrekende kenmerken, bibliotheekbescherming, dubbele koppelsleutels, lege pools, volledige trainingsketen en stabiele bootstrapvolgorde.
- Alle 72 bestaande CAS9-bestanden komen overeen met het oorspronkelijke hashmanifest. De CPU-FP32-fixture geeft exacte gelijkheid tussen oorspronkelijke trainingsdefinities en export voor bi en JEPA; GPU/autocast-pariteit is hiermee niet vastgesteld.
- Kaggle G0 reproduceerde de twaalf vooraf gekozen V26e-antwoorden exact in 731,72 s. Dit valideert de basisuitvoering, niet de C1-modellen.
- Exacte productiepanelpariteit, oorspronkelijke ranker-trainingsuitsluitingen, canonieke aliasuitsluitingen, een spectrumverwisselingscontrole en een ongeopend bevestigingscohort blijven nodig. De huidige panels leveren geen afzonderlijke timsTOF-bevestiging.
- De officiële beste score blijft 0,381. De dagelijkse 2%-drempel vanaf die basis is 0,38862; die is niet behaald.

## Herhalen

Op node2, vanuit `experiments/c1_residual_20261201` in de Git-clone:

```bash
bash run.sh /mnt/pmem1/casmi26/runs/c1_replay_NEW
```

Gebruik een nieuwe uitvoermap. Het script overschrijft bestaande panelreconstructies niet. Modellen en queryresultaten staan op node2 onder `runs/c1_residual_20261201/stable_model` en `stable_increment_model`; de repository bevat code, hashes en geaggregeerde bewijzen.

De volgende kwaliteitsstap vraagt eerst productiegetrouwe panelen en aantoonbaar onafhankelijke evaluatie-identiteiten. Deze uitkomst rechtvaardigt geen nieuwe gewichtenzoektocht op dezelfde DEV-resultaten.
