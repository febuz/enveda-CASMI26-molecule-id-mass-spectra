# M7 Colab-momenten en interacties — 1 december 2026

Uitgevoerd op verzoek van de eigenaar, met verwerking van AgentBus #1138–1154. De bestaande V33/V34-bouwers en de dagelijkse M4-audit zijn niet gedupliceerd. Hoofdstuk 130 is voor deze lijn gereserveerd; bestaande 127/128/129 blijven intact.

De featuregenerator en de eerste GPU-screen werken. Geen van de drie armen verbetert de bevroren basis; daarom geen promotie en geen officiële inzending vanuit M7.

| Arm | Features | TRAIN querydelta MRR@25 | Hergebruikte DEV querydelta MRR@25 |
|---|---:|---:|---:|
| Lineaire kanalen | 6 | −0,003147 | −0,006412 |
| Hogere score-interacties | 22 | −0,000452 | −0,013217 |
| Spectrale conditionering | 40 | −0,000639 | −0,009816 |

Er zijn 180 TRAIN-identiteiten in 464 querygroepen en 60 reeds gebruikte DEV-identiteiten in 143 groepen. Kandidaten en pieken zijn begrensd op 128, met labelblinde selectie. R3HOLD blijft dicht. De dataset bevat gereconstrueerde C1/E5-panelen, geen bewezen exact productie-V26e-recept. De TRAIN-basisscore 0,601688 is een panelscreen, niet de officiële 0,381. Binnen de top 128 is het antwoord aanwezig bij 88,47% van deze querygroepen; dit is geen volledige kandidaatdekking. De verwisselde controle geeft OOF-delta −0,001260. Geen arm haalt de vooraf vastgelegde +0,004.

De generator levert 37 gemeten spectrale contextvelden en maximaal 40 kandidaatfeatures. Daarin zitten gewogen momenten tot orde zes, gemengde massa–intensiteitsmomenten, gerichte paar- en derde-orde producten, scoreverdelingsmomenten en geselecteerde querymomenten × kandidaatsteun. Moment 5/6 wordt berekend maar is nog geen afzonderlijk gevalideerde rankbijdrage. Neutraalverlies- en relatieve-massamomenten zijn gedeeltelijk algebraïsch redundant. De catalogus bevat daarnaast zestien concrete vervolgfeatures, alle als nog ongeteste voorstellen gelabeld.

De Colab L4-worker draaide 11,277 seconden, met 56,3 MiB maximaal toegewezen Torch-VRAM en een CPU/CUDA-featureverschil van maximaal 3,8147e-6. De invariantiecontroles slagen. De eerste notebookverbinding faalde; de tweede sessie werkte via SSH. Beide eigen VMs zijn gestopt en nul actieve assignments is geverifieerd. De getoonde balans ging van 128,12 naar 128,04 CU; de API kan vertraagd bijwerken, dus dit is geen exacte per-jobkostenclaim.

De private Kaggle CPU-kernel `develuse/casmi26-m7-moments-contracts/1` is COMPLETE met zeven geslaagde synthetische numerieke contracttests. De featurebronhash is gelijk aan Colab en de lokale bron. Dit valideert primitieve berekeningen op beide platforms, niet de volledige chemische ranker of een nieuwe Kaggle-score.

De inputpack is rechtstreeks via node2-SSH → pipe → Colab-SSH gestreamd; er is geen datasetkopie op de laptop opgeslagen en er zijn geen Kaggle-credentials geüpload. Alleen kleine manifests, receipts en parameters zijn teruggelezen. Parameters blijven onderzoeksartefacten.

De volgende inhoudelijke stap is kandidaatgebonden fragmentfout- en verliesmomenten, met nieuwe vooraf vastgelegde groepsvalidatie, dezelfde-formule-isomeren en instrumentstrata. De negatieve eerste proef wordt niet op dezelfde DEV herhaald tot toevallige winst verschijnt.

Bewijs: `screen_report.json`, `stage.json`, `verification.json`, `allocation.json`, `first_connection_failure.json`, `kaggle_contracts/contract_report.json` en `paper_receipt.json`. Code en contract staan in `experiments/moments_interactions_20261201`. Tracking-row: `2026-12-01.M7.moments-interactions.screen`.
