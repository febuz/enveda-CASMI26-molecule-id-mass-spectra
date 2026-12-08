Beslisprotocol: meer modelcapaciteit alleen bij aantoonbare extra informatie
=========================================================================

Doel: een hogere officiële MRR@25, uiteindelijk richting 0,50. De laatste
geverifieerde referentie in deze werkstap is V39s 0,385. V39ac2 ref59493412
is bij controle PENDING. Voor 0,50 is +0,115 absolute winst nodig; deze
featurelaag claimt daarvan nog geen deel gerealiseerd te hebben.

E0: bevroren ranker en kandidaat-unie. E1: dezelfde rankerinstellingen en
dezelfde unie, met familiepercentielen en missingness. E2: E1 plus vooraf
vastgelegde tweeweginteracties. E3: E2 plus derde/vierde centrale momenten
en de vastgelegde drieweginteracties. Geen willekeurige combinatiezoektocht
op het publieke leaderboard. De volledige featureset blijft uitzetbaar.

Elk experiment vereist de scorematrixhash, checkpoint-hashes, aggregatiebeleid
voor acquisitieviews, model-family-map, aliasgroepsplits, kandidaat-uniehash en
gelabelde query-universumhash. TRAIN/OOF voedt de ranker; hergebruikte DEV is
voor selectie, geen nieuwe onafhankelijke bevestiging. De bestaande gereserveerde
holdout wordt niet voor deze ontwikkeling geopend. Ground truth ontbrekend in
de pool telt als nul bij end-to-end MRR, naast een aparte conditionele MRR.

Rapporteer gepaard per identiteit, klasse en locked/unlocked: raw-union recall,
selectie-recall, recall@25, top-1, MRR@25, effecten met intervallen en CPU/GPU-tijd.
Een stijging door kandidaatuitbreiding wordt niet aan ranking toegeschreven.
Vergelijk een volgende biologische graaflaag apart, pas nadat elke gebruikte
relatie gehashte brondata, een gecontroleerde identiteitsbrug, bewijsniveau en
toelaatbare split-/tracklineage heeft. Semantische tekstgelijkenis voldoet niet.

Tot de OOF-scorematrix beschikbaar is, zijn alleen functionele contracten en
integratie met echte kennisgraafartefacten gemeten. Geen promotie, gewichts-
wijziging of officiële inzending volgt automatisch uit deze CPU-tests.
