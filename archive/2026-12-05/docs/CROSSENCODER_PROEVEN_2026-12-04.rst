Gecontroleerde piek-graafcrossencoderproeven
=========================================

Eigenaarscorrectie4 december, na afronding: voortaan alleen inhoudelijk
verschillende volledige modelversies opGPU, geen tussenstappen en geen
dubbele Colab/Kaggle-notebooks. De hieronder beschreven replay is historisch
bewijs en geen verplicht of aanbevolen vervolgproces. queue_gpu_parity.py
is geblokkeerd voor nieuwe starts. CPU-controles blijven remote mogelijk.

Werkitem: https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/47
Oorspronkelijke publicatie model/config/trainbron: commit59844a2, 3 december.

Onderzoeksvraag en uitvoerbare armen
----------------------------------

Vaste V26e-top60-kandidatenlijsten tegenover drie nieuwe vanaf nul getrainde
modellen: losse spectrum-/graafencoders, gezamenlijke cross-attention, en
dezelfde crossencoder met trainingsspectra verwisseld binnen formule/adduct.
De hoofdarm is vooraf cross_budget. Elke arm krijgt 300 seconden training op
dezelfde GPU; daarnaast checkpoint na exact128 updates. Niet achteraf de
gunstigste checkpoint of arm kiezen. Parameteraantallen, updates en werkelijke
rekentijden worden afzonderlijk gerapporteerd.

Spectrale tokens bevatten exacte massa, neutral loss, intensiteit en werkelijk
beschikbare meetmetadata. Graaftokens bevatten atomen, bindingen, ringen en
kortste-padafstanden. Twee gezamenlijke attentionlagen volgen op twee spectrum-
en twee graaflagen. Alle tegenkandidaten zijn toegestane trainingsstructuren;
tautomeer-/stereo-equivalenten van de juiste metricidentiteit zijn geen negatief.
Geen gewichten van oude of externe modellen worden ingelezen voor training.

Voorbereiding voltooid en teruggelezen
-----------------------------------

4096 positieve trainingsidentiteiten,10968 identiteiten over alle positieve
en negatieve trainingsrollen,25005 unieke grafen en11590 spectra. Evaluatie:
600 groepen van300 canonieke identiteiten. Nul overlap van identiteit of
bronrij tussen training en evaluatie. Alle trainingsrollen behoren tot het
gehashte toegestane corpus uit de eerdere metadatafreeze; daarbovenop zijn
de300 oude evaluatie-identiteiten canoniek uitgesloten. Nieuwe fase3-labels
zijn niet geopend. Dit is een bestaande-DEV-ontwikkelproef, geen verse
bevestiging of bewijs voor catalogusonbekende moleculen.

De voorbereidingsworker duurde1373,19 seconden op Colab CPU. De private dataset
develuse/casmi26-crossencoder-inputs-20261203, versie1, ID13967569 is op4 december
ready en isPrivate=true bevestigd. Voorbereidingsrapport:
reports/crossencoder_isomers_20261203/preparation_audit.json.

Afgebroken eerste archiefcontrole en hervatting
--------------------------------------------

Op3 december lukte het aanmaken van de dataset. De onmiddellijk volgende
statuscontrole kreeg tijdelijk HTTP403; de runner stopte voordat GPU-training
begon. Er was dus geen kwaliteitsresultaat en geen uitgevoerd GPU-experiment
om te promoveren. De gemaakte dataset bleef behouden en is op4 december live
teruggevonden. De hervatting gebruikt die exacte versie en controleert alle
bestanden op de bevroren SHA-256-hashes. De archiefroutine herhaalt nu begrensd
de statuscontrole tijdens asynchrone verwerking en kan een bestaande versie1
verifiëren zonder opnieuw te publiceren.

Deze engineeringreparatie verandert model.py, features.py, prepare.py,
train.py en config.json niet ten opzichte van59844a2. Geen aanpassing van
modelkeuze, trainingsbudget of kwaliteitsgrenzen op een waargenomen uitslag.
Andere Colab-sessies en node2 worden niet gestopt of gewijzigd.

Validatiestatus
---------------

ColabCPU en KaggleCPU-contract v1 COMPLETE en geslaagd: permutatie van pieken
en atomen, gemaskeerde padding, batching, massagevoeligheid, eindige gradiënten
en echte gewichtsupdate, metricidentiteit, lege spectra en onondersteunde
chemie. Vijf kernbronnen van Kaggle zijn exact teruggelezen. Beide omgevingen
zijn geisoleerd zonder pandas.

De GPU-status is uitsluitend af te lezen uit campaign_state.json,
pipeline_exit.json, colab_gpu_fixtures.json en colab_result.json onder
reports/crossencoder_isomers_20261203. Een actieve runner is geen afgeronde
training. De hervatting draait onder een werkende supervisor met wake lock;
trainingsworker maximaal3600s, lokale bewaking maximaal75 minuten. Alleen de
eigen nieuwe Colab-VM wordt na archiefcontrole vrijgegeven.

Een latere KaggleGPU-replay laadt exact dezelfde checkpoints en invoer en
vergelijkt alle gerangschikte kandidatenlijsten. CPU-contracten en een
geaccepteerde GPU-aanvraag bewijzen die pariteit nog niet. Geen officiële
inzending en geen automatische releaseactie vanuit deze runners.

Kwaliteitsbesluit
----------------

Op4 december zijn alle drie GPU-trainingen voltooid. Primaire cross_budget:
klasse3-MRR25 0,141003 tegenover basis0,231510; delta-0,090507,
95%-interval[-0,136916;-0,049937]. Tegen de dualencoder is de delta-0,002987
en tegen de geschudde controle+0,000556; beide intervallen bevatten nul.
Klasse2 daalt van0,503516 naar0,332374. Besluit: NO_GO_DEV. Dit verwerpt deze
kleine vanaf nul getrainde variant met dit budget; het bewijst geen algemene
onbruikbaarheid van cross-attention. Geen verdere afstemming op deze uitslag.

De drie trainingsduren zijn300,008,300,033 en300,021 seconden. Colab-evaluatie
van cross_budget duurde25,90 seconden voor600 groepen. De aparte KaggleGPU-
replay develuse/casmi26-crossencoder-gpu-parity-20261203/1 is COMPLETE/PASS:
exacte invoer- en checkpoint-hashes, alle zes volledige gerangschikte lijsten
gelijk, grootste MRR-afwijking nul. Kaggle-evaluatie cross_budget49,63 seconden;
deze tijden omvatten geen installatie, voorbereiding of archivering.
Platformpariteit is geen onafhankelijke kwaliteitsbevestiging. Geen inzending.

Bewijs: reports/crossencoder_isomers_20261203/validation.json,
colab_result.json en gpu_parity_validation.json. Private modeldataset
develuse/casmi26-crossencoder-models-20261203/1 heeft34 teruggelezen bestandshashes.

Primaire klasse3-MRR25 op108 hergebruikte non-MSG-identiteiten; afwezige
waarheden blijven nul. Cross_budget moet vooraf vastgelegde positieve
intervallen tegen basis, dualencoder en geschudde controle halen; tegen de
basis bovendien minstens+0,010. Klasse2 heeft een beschermingsgate. Zelfs
slagen op deze ontwikkeling is geen onafhankelijke bevestiging. Het volledige
fase3-G0a/provenance- en bevestigingswerk blijft afzonderlijk vereist.

Uitvoerbare configuratie en reproductie
-------------------------------------

experiments/crossencoder_isomers_20261203/PROTOCOL.rst en config.json bevatten
de vaste keuzes. prepare.py bouwt de remote trainings-/evaluatieartefacten;
fixtures.py toetst de architectuur; train.py voert de drie armen uit;
gpu_pipeline.py verzorgt remote verificatie, uitvoering en private archivering.
resume_campaign.py hervat de nu bestaande dataset; summarize.py controleert
uitsluitend kleine rapporten lokaal. parity.py en queue_gpu_parity.py verzorgen
de afzonderlijke KaggleGPU-checkpointreplay. Gegevens en modellen blijven remote.
