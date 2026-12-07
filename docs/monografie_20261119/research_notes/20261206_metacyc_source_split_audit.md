# MetaCyc-auteurscode: pathwayrepresentatie en split — bronlezing 6 december

Statische hercontrole van de reeds op node2 aanwezige uitgepakte Figshare-v1-
bron; de auteurscode is niet uitgevoerd en dit is geen reproductie van hun
resultaten. In `pathway_predictor/dataset.py` worden eerst per compound
atoomkleurentellingen opgebouwd. Daarna wordt voor iedere pathway de som van
de kenmerken van de geannoteerde compounds berekend; ambiguïteitskolommen
worden door de aantallen pathwaycompounds gedeeld. De code maakt een
compound–pathway-index met labels en normaliseert de featuretabellen vóór
de opgeslagen dataset. Gelezen bron SHA256:
`cf878ef6cf923bd930ec91d51c65ba47cb92e69474117d6ef7366b0d00cefef4`.

`pathway_predictor/base_model.py` gebruikt vervolgens
`StratifiedShuffleSplit` op de labels van de compound–pathway-rijen; in de
gelezen methode is geen groepering op de CASMI-metricidentiteit zichtbaar.
Bron-SHA256:
`d064e17af479384ae7a27e187f14168898d1a0d5cde65dd40d371bc7267fb221`.
Dit beoordeelt de overdraagbaarheid naar onze vraag over ongeziene
metricidentiteiten: het bewijst niet dat de oorspronkelijke auteursvraag of
hun gerapporteerde classificatiescore ongeldig is. Onze eerdere vijfvoudige
metric-key-uitsluitingscontrole is een apart, vooraf geregistreerd
tegenvoorbeeld en geen reproductie van die CV.

Voor een CASMI-featureproef moeten pathwayprototypes, vocabulary, scalers en
eventuele spectrum-naar-pathway-modellen uitsluitend binnen de trainingsfold
worden opgebouwd, met uitsluiting van alle spectra en raw/metric-aliases van
de held-out identiteit. Een vaste kandidaatprior is geen spectrumconditioneel
bewijs. Toets boven de frozen baseline met M1/M2/M3-controles, gepaarde MRR en
een spectrumverwisseling en degreematched-permutatie; houd een onafhankelijke
bevestiging apart. Rechten voor MetaCyc-afgeleide wedstrijdassets moeten eerst
worden vastgesteld. Dit is een voorstel, geen uitgevoerde modelproef.

Bronnen: https://doi.org/10.1186/s12859-025-06358-z en
https://doi.org/10.6084/m9.figshare.27317163. Eerdere identiteitsscreen en
licentiecontrole: `archive/2026-12-05/reports/daily_m4_20261201/`.

## BIO5-J4, afzonderlijke kandidaatlookup

Na voorregistratie voltooide node2 de lookupdiagnose op een eerder gebruikt
FRESHDEV-PubChem-panel in 508,109 s. Van 297 querygroepen hadden 294 panelregels;
de noemer bleef 297. In 43.179 regels veranderde het ruwe tegenover het
metric-key lookupresultaat voor 87 M2- en 64 M3-scalars. In de eerste 150 regels
per query volgens de bevroren RAW-proxy waren dit 67 en 47 van 28.834 regels.
Het report heeft SHA256
`67221a7fef4492eb3ac0b8be331d5827b73085dfa22975b2b2e8e566c4800804`;
de lokale hash en aantallen zijn op consistentie gecontroleerd, een
onafhankelijke inhoudsreview is aangevraagd. De RAW-orde is geen bewezen
productiepariteit, het panel is hergebruikt en er zijn geen labels, rangscores,
MRR of nieuwe officiële prestaties gemeten. In conflicttellingen telt ook
afwezig tegenover aanwezig als verschil; dit bewijst geen biologisch conflict.

De latere ontvangstcontrole van 6 december geeft V39x/ref 59418480 als
COMPLETE met publieke score 0,385; V39y en V39z zijn dan nog PENDING. Dit is
geen resultaat van de J4-proef. De beste publieke referentie 0,385 en het
afzonderlijke relatieve 2%-doel 0,3927 blijven gelijk.
