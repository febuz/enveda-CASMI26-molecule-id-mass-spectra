# C1 voorbereiding op een vaste V26e referentie

V31D heeft officieel 0,325 behaald tegenover V26e 0,381. De variant wordt afgewezen. V27g is zonder officiële score teruggetrokken. Deze uitslagen rechtvaardigen geen optelling van ontwikkelwinsten tot een nieuwe leaderboardverwachting.

## Afbakening

Deze stap completeert bestaande CAS9-kenmerkbestanden voor bestaande trainingspanelen. Er worden geen nieuwe modellen getraind, geen gewichten gekozen en geen wedstrijdinzendingen gedaan. Het vaste CAS9-30M-ep8-checkpoint blijft de bron; de parallelle 80-epochtraining wordt niet aangepast of tussentijds overgenomen.

De audit van 1 december vond 36 van 72 bestanden aanwezig. Alle 36 verwijzen met de juiste hash naar hun oorspronkelijke panel. P01, p03, p04 en p07 missen elk negen bestanden. Zes bestanden hebben minder dan 99% eindige CAS9-rijscores. Dit is geen verklaring voor het V31D-verlies: die inzending gebruikte CAS9 niet.

## Ontbrekende querykenmerken

De 12 queries met volledig ontbrekende kenmerken in de oorspronkelijke bestanden zijn teruggevonden in hun groepsbestanden. Een afzonderlijke preprocessingcontrole laat zien dat hun spectra na de bestaande filters leeg zijn. Er zijn daarvoor geen modelgewichten geladen of voorspellingen gemaakt.

Deze queries blijven in de evaluatienoemer. Een ontbrekend nieuw signaal geeft nul correctie op de basis. Rapporteer dekking over alle queries en afzonderlijk over queries met bruikbare spectra. Hernoem de oude 99%-eis niet achteraf tot een geslaagde kwaliteitstoets.

## Uitvoering en bewijs

De bestaande provider draait op node2, CPU met lage prioriteit, vier featurisatieworkers en uitgeschakelde CUDA. Hij schrijft alleen ontbrekende bestanden. Na afloop controleert een aparte taak volledigheid, parenthashes en ontbrekende spectra opnieuw. De processen doen geen officiële inzendingen.

Bewijs staat in `reports/continue_20261201/sidecar_audit.json`, `missing_spectra_diagnosis.json` en `c1_data_preparation_plan.json`. De remote uitvoer staat onder `/mnt/pmem1/casmi26/runs/c1_evidence_20261201/`.

## Eerstvolgende kwaliteitstoets

Na complete gegevens volgt een productiegetrouwe replay met het ongewijzigde V26e-recept, inclusief kandidaten, voorselectie, documentatieprior en tie-breaks. De twee nieuwe vragen blijven gescheiden: helpt CAS9 bij herordening van vaste kandidaten, en helpt CAS9 later ook bij kandidaatselectie?

Nieuwe scores zijn aanvullende kenmerken of een begrensde correctie op V26e. De afgewezen N2/A2/V31D-configuratie wordt geen nieuwe basis. CPU-pariteit met de trainingsroute, volledige kandidaatkoppeling en de behandeling van ontbrekende queries gaan vooraf aan interpretatie van MRR.

FRESHDEV en R3EVAL zijn herhaald ingezien en leveren uitsluitend verkennende resultaten. Een bevestigingscohort moet vóór modelselectie aantoonbaar nog ongeopend en identity-disjoint zijn. Er wordt geen nieuwe inzending geselecteerd op alleen een positieve oude ontwikkelproxy.

## Identiteitscontrole

De 1.800 query-identiteiten van de acht delen staan allemaal in de 3.110 uitsluitingen van de CAS9-training. De CAS9- en LW-uitsluitingsbestanden hebben dezelfde SHA-256. Er is in deze controle geen query gevonden waarvan de afwezigheid uit de modeltraining onbekend is. Dit is een controle op ruwe identiteitssleutels; canonieke tautomeer- en aliasequivalentie en een ongeopend bevestigingscohort blijven aparte releasevoorwaarden.

## Afsluitende gegevenscontrole

De aanvulling is voltooid: 72 van 72 bestanden, met alle oorspronkelijke panelhashes intact. Bij 16 queries zijn de spectra na de bestaande preprocessing leeg; die queries behouden de basisvoorspelling. Alle 72 bestanden bevatten herhaalde `(mid, cand_key)`-paren. De gecontroleerde export koppelt daarom op `(panel_sha256, panel_row)` en verifieert de oorspronkelijke sleutelvolgorde rij voor rij. Oorspronkelijke bestanden zijn niet aangepast.

Gebruik de ruwe CAS9-bi- en JEPA-scores. Herbereken z-scores en rangen binnen de uiteindelijke querygroep en kandidaatpool; de eerder opgeslagen afgeleide waarden zijn geen bewijs van productiepariteit. De export staat op node2 onder `runs/c1_evidence_20261201/row_keyed/`. Het manifest is opgeslagen als `reports/continue_20261201/row_alignment_manifest.json`.
