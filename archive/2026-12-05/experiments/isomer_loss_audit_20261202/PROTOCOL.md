# Isomeerdiagnose op vaste pool — issue 36

Vóór uitvoering vastgelegd in prereg.json. Alleen bestaande V26e-top60-cache,
600 groepen / 300 identiteiten, klasse 2 en 3. Geen voorbeeldtest, nieuwe modellen,
gewichtsselectie, holdoutopening of officiële inzending. De labels worden uitsluitend
voor diagnostiek gebruikt. Non-MSG is geen bewezen cataloguszwart cohort.

De exacte verliesidentiteit per query is:

`1 = baseline_RR25 + (slot_RR25 - baseline_RR25) + (present - slot_RR25) + (1 - present)`.

`slot` is de eerste bestaande positie met dezelfde formule als de waarheid.
Een oracle verwisselt uitsluitend structuren binnen dezelfde formulegroep, met
behoud van alle formuleposities. Daarna mag een tweede oracle vrij herordenen.
De drie verschillen meten respectievelijk de ruimte van deze binnenformule-
permutatie, resterende rangruimte en ontbrekende waarheid. Dit is een geordende
counterfactual en geen unieke causale attributie: de binnenformuleverplaatsing
kan ook tussenliggende kandidaten met andere formules passeren. Formulefouten
bij afwezige waarheid zijn niet afzonderlijk identificeerbaar uit deze cache.

Vooraf vaste strata: klasse2/3, alle/MSG/non-MSG; geen beste stratum kiezen.
Bootstrap: 10.000 identiteitsdraws met gedeelde indices voor beide klassen,
seed 20261202, descriptief 90%-interval. Alle 600 groepen blijven behouden.
De cached rang en labels zijn overgenomen, zonder chemische herberekening.
De pool is geen exacte V33a-productiereferentie. Geen extrapolatie naar hidden LB.

Vervolgproef na diagnose: bevroren 2x2 op één productiegetrouwe OOF-referentie:
basis, binnenformule-correctie, extra kandidaten, combinatie. Eerst één bestaande
forwardscore met vooraf vast gewicht; vervolgens uitsluitend op trainingsfolds
een residuele paarsgewijze rangschikker leren. Behoud query-identiteiten en alle
canonieke aliases over spectra/klassen binnen één fold. Geen formule-oracle,
ware nieuwheidsklasse of waarheid als modelinput. Meet verlies op eerder juiste
queries, MRR@25, kandidaatrecall en runtime. Nieuwe bevestigingsidentiteiten
blijven nodig voordat een positieve DEV-delta als verbetering wordt beschouwd.
