Fragmentbewijs op Colab en Kaggle: eerste ontwikkeluitkomst
========================================================

Werkitem: https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/45

Besluit
-------

De vooraf vastgelegde bindingsbreuk-/neutral-loss-rangschikker haalt op Colab
de ontwikkelgate niet. Niet promoveren en niet indienen bij de competitie.
Een volledige uitvoering op een GPU is geen bewijs van kwaliteitswinst.
De afzonderlijke Kaggle-GPU-platformcontrole is aangevraagd; de actuele
uitvoeringsstatus staat in reports/fragment_gpu_proof_20261203/gpu_status.json.
Zolang die run niet compleet is en vergeleken, is dual-platformvalidatie open.
Een afzonderlijk gestart proces bewaakt maximaal 90 minuten de exacte versie,
haalt uitsluitend kleine rapporten op en vergelijkt die automatisch zodra
beschikbaar. Het kan geen competitie-inzending starten. GPU-runtime is apart
begrensd op 3600 seconden. PID, startreceipt en actuele status staan onder
reports/fragment_gpu_proof_20261203/background_*.json. Een wake lock is aan
dat echte bewakingsproces gekoppeld. Na het bewakingsplafond blijft een nog
onvoltooide platformtoets expliciet onbewezen.

Wat daadwerkelijk is uitgevoerd
------------------------------

Kaggle CPU-kernel casmi26-fragment-proof-cpu-20261203/1 is COMPLETE. Fixtures
voor stereo- en tautomeeridentiteit, lege spectra en onondersteunde chemie
slagen. Colab draaide dezelfde worker op een Tesla T4, met RDKit 2026.03.3
en PyTorch 2.14.1+cu130. Alle vijf folds en beide trainingsarmen zijn afgerond;
600 groepen, 300 canonieke identiteiten. De workerduur is 144,77 seconden;
de supervisor mat 147,69 seconden. Dit sluit VM-toewijzing, pakketinstallatie,
gegevensoverdracht en archivering uit. De VM is na archivering vrijgegeven.

Bronhash: 9d77888c50f48dac0e9f8dc34cf7150d006355c122a24bbae4621f0bdab525ff.
De CPU/GPU-fixture en eerste echte querymatches hebben nul maximale absolute
kenmerkafwijking. Dit bewijst uitsluitend de geteste matchingpariteit.

Nieuwe kenmerken beschrijven overeenkomst van gemeten pieken en neutral losses
met heuristische fragmentmassa's na een/twee bindingsbreuken. De nieuwe ranker
is 16->16 tanh->1, vaste basisoffset, vijf canonieke-identiteitsfolds, 60 epochs,
geen hyperparameterzoektocht. Alleen kandidaten met dezelfde formule wisselen
bestaande posities. De geschudde controle verwisselt volledige kenmerkvectoren
binnen dezelfde formulegroep en krijgt dezelfde training.

Uitkomst op 108 non-MSG-identiteiten
----------------------------------

Klasse 2: basis MRR25 0,503516, geleerd 0,488648; delta -0,014867;
gepaard conditioneel CI95 [-0,036416; +0,001211]. Zeven groepen verbeteren,
zeven verslechteren. Nul nieuwe top1, drie verloren top1. De geschudde arm
haalt 0,507961.

Klasse 3, primair: basis MRR25 0,231510, geleerd 0,230095; delta -0,001416;
gepaard conditioneel CI95 [-0,013465; +0,007329]. Zes groepen verbeteren,
acht verslechteren. Nul nieuwe top1, een verloren top1. De geschudde arm
haalt 0,232231. De geleerde arm verbetert dus niet ten opzichte van de basis
en verslaat de geschudde controle niet. De vooraf vereiste +0,010 met een
positieve 95%-ondergrens wordt niet gehaald; de klasse2-beschermingsgate evenmin.

Deze vaste variant wordt afgewezen. Geen nieuwe gewichten kiezen op deze
uitslag. Het resultaat verwerpt niet alle isomeermodellen: dit zijn
heuristische bindingsbreukmassa's, geen geleerd forwardmodel, geen volledige
fragmentatiegraaf en geen energieafhankelijk model. Geen nieuwe structuren
zijn gegenereerd. Van 600 groepen zijn 68 volledig onondersteund/leeg voor
de gekozen adduct-/piekregels; die houden de basisvolgorde en blijven meetellen.

Bewijsgrenzen en opslag
----------------------

Hergebruikt DEV en een vaste V26e-top60-pool, geen volledige V33a-productie.
Non-MSG is geen bewezen cataloguszwart cohort. OOF geldt voor de nieuwe ranker,
niet automatisch voor alle eerdere bronscoremodellen. De 95%-intervallen
resamplen canonieke identiteiten, conditioneel op de bestaande fits; zij
omvatten geen volledige hertrainingsonzekerheid. De inputasset queries.parquet
bevat ook context buiten FRESHDEV en is als geheel ingelezen; uitsluitend de
bij de 300 FRESHDEV-identiteiten geselecteerde rijen zijn gebruikt voor de
splits, kenmerken, training en scores. Er is geen kwaliteit op BLIND/R3EVAL
berekend. De nieuwe fase3-bevestigingslabels zijn niet geopend.

De tien Colab-checkpoints, OOF-tabel en resultaat zijn bewaard in de private
dataset develuse/casmi26-fragment-proof-colab-20261203, versie 1, dataset-ID
13965674. Alle twaalf bestanden zijn remote opnieuw gedownload en op SHA-256
geverifieerd. De metadata-API bevestigt isPrivate=true. Alleen kleine
rapporten zijn lokaal opgehaald; geen model- of spectrumbestanden.

Fase3-voorbereiding teruggelezen
------------------------------

Metadatafreeze casmi26-phase3-black-metadata-freeze/2 is COMPLETE. De vier
kleine rapporten zijn exact teruggelezen en gecontroleerd: 500 DEV en 300
CONFIRM, elk gelijk verdeeld over catalogue-masked en scaffold-disjoint;
15 checks geslaagd. Nul overlap met de opgegeven historische inventarissen,
trainingsidentiteiten en achtergehouden families. Dit bewijst niet de
volledigheid van de historische inventarissen. Geen kwaliteitsmeting op
de nieuwe bevestiging. Oudere modellen zijn niet geschikt verklaard als
bevestigende referentie. Volledige G0a, referentiehertraining en de eigen
generator blijven afzonderlijk uit te voeren werk.

Reproduceerbare bronnen
----------------------

Protocol, vaste parameters en worker:
experiments/fragment_gpu_proof_20261203/{PROTOCOL.rst,prereg.json,worker.py}.
Kleine Colab- en Kaggle-receipts: reports/fragment_gpu_proof_20261203/.
Freeze-audit: reports/phase3_freeze_readback_20261203/verified_data_freeze.json.
Geen officiële inzending, geen nieuwe hoofdversie en geen leaderboardclaim.
