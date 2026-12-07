# MetaCyc-pathways: globale ondersteuning en identiteitsfolds

**Bewijsnotitie, 6 december 2026; onafhankelijke inhoudsreview gevraagd.**
Huckvale en Moseley bouwen in hun broncode pathwayrepresentaties uit de som
van kenmerken van geannoteerde compounds. Hun latere split betreft
compound–pathway-rijen. Onze onderstaande identiteitsfolds beantwoorden een
andere vraag en reproduceren hun classificatie of model niet.

Een vooraf geregistreerde node2-CPU-diagnose controleerde bestaande
onderzoeksbestanden met 9.005 metric-identiteiten en 126.256 unieke
identiteit–pathway-relaties over vijf bevroren folds. In globale ondersteuning
telt de gehouden identiteit voor elke eigen relatie per definitie mee. Na
uitsluiting van de volledige held-out fold hadden 39 relaties geen
ondersteuning uit de trainingfold. Het gemiddelde aandeel van de gehele
held-out fold in de globale ondersteuning, gewogen over held-out relaties,
liep uiteen van 0,2101 tot 0,2578. Dit is geen effect van één identiteit,
geen grootte van prestatievertekening en geen CASMI-MRR. De vijfvoudige
verdeling verklaart mede de orde van grootte.

De praktische consequentie voor een toekomstige spectrumproef is dat men
pathwayrepresentaties, vocabulaire en eventuele normalisatie op uitsluitend
de trainingfold bouwt en alle spectra en canonical-aliases van gehouden
identiteiten uitsluit. Een spectrum–pathway-koppeling moet daarnaast apart
worden getoetst. De huidige proef bevat geen spectrumvoorspelling, fit of
negatieve controle voor spectrumafhankelijkheid. De relaties zijn getypeerde
compound–pathway-annotaties; zij vormen geen gemeten MS/MS en voorspellen
geen klein molecuul rechtstreeks uit een AlphaFold-eiwitstructuur.

Bronnen: https://doi.org/10.1186/s12859-025-06358-z en
https://doi.org/10.6084/m9.figshare.27317163. Het MetaCyc-archief heeft
SHA256 `3ebdb2cb018f5eac53b03a741cd3f75cb0f91b01233538abbb5574b26b0e1de8`;
onderliggende rechten zijn nog niet vrijgegeven voor herdistributie. De
onderzoeker draaide de auteurscode niet. Report SHA256
`bcde1728d97d1e979c332f0acc3137d08d1de5a4493fbafba68bdc1605bab047`,
runtime 0,341 s op node2, RDKit 2026.03.3, Polars 1.33.1 en zonder pandas.
Het rapport gebruikt reeds eerder onderzochte data: onafhankelijke
bevestiging, Kaggle- en Colab-validatie ontbreken.

## Officiële momentopname, 16:36 UTC

Een nieuwe geauthenticeerde Kaggle-readback bevestigt V39x (ref 59418480)
publiek 0,385, V39y (59419486) 0,381 en V39z (59423157) 0,383. V39v
(59445648) staat nog PENDING zonder publieke of private score. De beste
geverifieerde publieke referentie blijft 0,385; het afzonderlijke relatieve
2%-doel is 0,3927. Deze resultaten zijn geen M4- of BIO5-J4-ablaties en
bewijzen geen bijdrage van een afzonderlijk bestanddeel. Op dit moment zijn
vier van vijf dagelijkse Kaggle-slots gebruikt. De eigenaar heeft via de
lopende coördinatie het resterende slot aan Claude gelaten en Codex op de
paper gericht; dit is geen inzendingsclaim. De momentopname staat in
`reports/daily_release_20261206_1635/`.
