Versienummers volgen behaalde officiële scores
==============================================

Eigenaarsbesluit van 2 december 2026, 18:45UTC. Werkitem #15.

V39 blijft de actieve modelreeks totdat een officiële inzending binnen die
reeks minimaal0,390 scoort. Bij onvoldoende score of een nog ontbrekende
uitslag volgt een lettersuffix: V39b, V39c, V39d, enzovoort. Pas na bewezen
succes van de V39-reeks mag een nieuw model V40 krijgen. V40 moet vervolgens
minimaal0,400 halen voordat V41 mag worden gebruikt. Algemeen: de officiële
score van een model in reeks V(N) moet minimaal N/100 zijn om V(N+1) toe te staan.
Een grote verbetering staat het overslaan van onbehaalde tussenversies niet toe.

Alleen een geauthenticeerde officiële public-leaderboarduitslag met status
COMPLETE en score >= de grens telt. DEV, CV, voorspellingen, proxy's, theoretische
plafonds, een voltooide notebook of een PENDING-inzending ontgrendelen niets.
Het bewijs bevat inzendingsreferentie, exact kernel-/notebooknummer, bronhash,
score en datum van officiële uitlezing. De scoregrens wordt niet naar boven
afgerond op basis van een eigen presentatie.

Een bestaand eerder succesvol resultaat in dezelfde reeks blijft bewijs voor
de grens. Een volgende variant onder de grens trekt dat behaalde resultaat
niet in. Hertraining of andere technologie alleen rechtvaardigt nooit een
hoger hoofdnummer; onderzoeksarmen krijgen beschrijvende namen zonder een
vooruitlopend modelhoofdnummer.

Nieuwe labels en bestaande technische identificatoren
-----------------------------------------------------

V39a en V39b zijn al ingediend als59266448 en59266468. Hun uitslagen staan
bij invoering van deze regel opPENDING. Er is dus nog geen bewijs voor V40.
Deze beleidswijziging draait geen bestaande inzending terug en herschrijft
geen historische score, notebookversie of bronhash.

De vóór het besluit gestarte V40-kernels houden hun technische slugs en
bevroren broncode voor reproduceerbaarheid. Hun nieuwe modelnamen zijn:

* V39c-V33a-EmpBayes-Epistemic-IDF50-FB50: technische kernel
  develuse/casmi26-v40a-v33a-empbayes-epistemic/1, bronhash
  4e99958236280039828215ae296738e0f8c8137c78cd50bf8e65347df59c551a.
  Toewijzing door bouwer Gemini opAgentBus1342, bevestigd1344.
* V39d-V33a-AdaptIDF-FB50-FastV2: technische kernel
  develuse/casmi26-v40a-v33a-adaptidf-fb50-fastv2/1, bronhash
  c1986746610754969be93dc0f2b3a4b1651c97ca726d365bcb8a4cb5224a69fe.
  Dit is de kandidaat in onze bestaande voorbereidingscontrole. De controle
  blijft exact dezelfde technische kernel volgen; alleen de modelalias wijzigt.

Gebruik voor volgende namen het eerstvolgende vrije suffix uit de gezamenlijke
registratie, met een AgentBus-claim om dubbele suffixen te voorkomen. Gebruik
bij release altijd de modelalias naast de technische slug, versie en bronhash.
Een latere overgang naar V40 vereist eerst het bovengenoemde officiële bewijs
plus een expliciet vastgelegde nieuwe labeltoewijzing vóór indiening.

Deze regel is een projectinstructie voor alle bouwers, reviewers, paperteksten
en releasebesluiten. De bestaande releasecontroles blijven aanvullend gelden;
dit document claimt geen reeds ingebouwde automatische CLI-afwijzing van namen.
Machineleesbare regel en aliassen: experiments/registry/model_version_policy.json.
