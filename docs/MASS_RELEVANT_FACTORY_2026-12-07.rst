Massarelevante structuur- en MS/MS-fabriek: voorbereiding
=======================================================

Status en hardware
------------------

Ontwerp, 7 december 2026; geen nieuwe dataset of gemeten versnelling.
De eigenaar meldt dat de vier RTX 4000 Ada-kaarten op een afzonderlijke server
staan die morgen online komt. Host, CPU, RAM, opslag en netwerk daarvan zijn
nog onbekend. Die kaarten worden vandaag niet als beschikbare capaciteit geteld.
De A6000 blijft onder de bestaande node2-queue; een vrije GPU-meting is geen
toestemming om de planning over te nemen. VRAM van afzonderlijke kaarten is
geen gedeelde geheugenpool.

Vandaag: bronnen en representaties inventariseren, selectie en bestandsschema
vastleggen. Morgen, na beschikbaarheid: hardware inventariseren en een begrensde
benchmark draaien. Daarna pas een onderbouwde productieraming vastleggen.
Dit document is de voorbereiding; de benchmarkworker is nog niet gebouwd.

Bronnen en geschiktheid
----------------------

* De bestaande COCONUT-catalogus bevat 479.689 rijen, waarvan 356.794 met
  stereotokens. Bronherkomst, hashes en de TRAIN-only controle staan in
  ``reports/v30_rich_restart_20261207/``. Dit is een bruikbaar startpunt voor
  full-structure-retentie, geen garantie op exacte identiteit van een query.
* De bestaande eigen PubChem-pool bevat volgens zijn manifest 102.780.720
  connectivitygroepen. De SMILES zijn stereochemisch gestript. Gebruik deze
  pool uitsluitend als voorlopige massa-/connectivity-index; haal de originele
  isomerische bronstructuren opnieuw op of herstel ze uit originele records
  voordat ze als volledige structuren worden gepubliceerd.
* ChEBI SDF release 258 is beschikbaar op node2; extractie, atomaire stereo,
  record-ID's en rijtellingen moeten nog worden gecontroleerd.
* OMol25 bevat meer dan 100 miljoen DFT-berekeningen over ongeveer 83 miljoen
  moleculaire systemen, inclusief niet-evenwichtstoestanden en complexen.
  Het is geen kant-en-klare bibliotheek van 83 miljoen stabiele unieke SMILES.
  De data hebben CC-BY-4.0; UMA-modelgewichten hebben een afzonderlijke licentie.
* PubChemQC biedt kwantumchemische berekeningen, niet automatisch experimentele
  stabiliteitscertificaten of voorwaartse MS/MS-spectra. Controleer per release
  methode, lading, multipliciteit, eenheden en hergebruikvoorwaarden.

Per dataset EN model: bron-URL, revisie, licentie, SHA-256, trainingsbronnen en
beslissing in de source registry vastleggen. Openbaar beschikbaar betekent
niet automatisch toegestaan voor de competitie. Geen ongecontroleerde
voorgeleerde gewichten in productie opnemen.

Selectie en omgekeerd afpellen
-----------------------------

1. Bouw een bron-unie met de originele isomerische SMILES en bronrecord-ID's.
   Onderscheid bronrecord, volledige representatie en officiële metric-key.
   Bewaar ontbrekende/onbepaalde stereo als onbekend; verzin geen configuratie.
2. Bereken exacte massa, formule, formele lading, componenten, isotopen,
   stereodekking, atoom-/ringkenmerken, SA- en NP-descriptoren. Maak
   descriptoren en onzekerheden apart beschikbaar, geen enkelvoudig
   ononderbouwd label 'stabiel'. Sanitisatie is geen stabiliteitsbewijs.
3. Maak een gesorteerde massa-index. Leid per spectrum massa-intervallen af
   uit precursor, lading en expliciete adducthypothesen. Behandel isotopen,
   onbekende adducten, toleranties en eenheden als hypotheses met provenance.
   Gebruik 5 of 10 ppm alleen als getoetste instelling, niet als universele regel.
4. Pas formule-/elementconstraints toe waar betrouwbaar; behoud een apart
   fallbackpad als een formule of adduct onzeker is. Meet hoeveel gelabelde
   correcte kandidaten elke filter verliest, inclusief candidate recall.
5. Gebruik fragmentformules, neutral losses, structuurembeddings en voorspelde
   spectra als gradueel bewijs. Voorspel eerst de relevante kandidaat-unie,
   niet blind alle structuren voor alle queries en meetcondities.
6. Rangschik op volledige representaties. Dedupliceer pas bij de officiële
   top-25-export volgens de vastgelegde RDKit-metric. Behoud daarnaast de
   volledige structuren met hun onzekerheid voor chemische evaluatie.

Een competitie-ID is uitsluitend een join-handle voor inferentie. Train op
gelabelde TRAIN/open referenties met compound-/aliasgroepen en scaffoldstrata,
nooit op de veronderstelde beste match van een test-ID als waarheid. Pas het
Class-2/3-protocol uit ``experiments/v30_rich_restart_20261207/CLASS23_PROTOCOL.md``
toe: coverage eerst, rangschikking daarna op dezelfde bevroren kandidaat-unie.
Formule- en massaovereenkomst maken een bibliotheekmatch niet vanzelf Class 1.

Drie productielagen
------------------

* Basislaag: 5 miljoen en eventueel 10 miljoen bronstructuren met goedkope
  descriptoren en massa-index. Rapporteer aantallen bronrecords, volledige
  representaties en connectivitygroepen afzonderlijk. Vul niet willekeurig
  aan tot 10 miljoen als dat geen bruikbare coverage toevoegt.
* Voorwaartse laag: één goedgekeurd model op de voor de kandidaat-unie
  relevante polariteiten/adducten/energieën. Geen stilzwijgende omzetting van
  NCE naar eV. Ondersteuning en calibratie zijn modelafhankelijk; ontbrekende
  voorspellingen blijven expliciet ontbrekend.
* Verdiepingslaag: extra model, fragmentatie-DAG's en conformer-/tautomeer-
  onderzoek alleen voor onzekere kandidaatgroepen. Vergelijk energieën binnen
  dezelfde samenstelling, lading en rekenmethode; ruwe totale energieën van
  verschillende formules zijn geen rangscore. Een MLIP-minimum is geen
  bindingsdissociatie-energie of bewijs van synthetiseerbaarheid.

Benchmark op de Ada-server
-------------------------

* Inventariseer GPU-model/VRAM, driver/CUDA, CPU-kernen, RAM, vrije opslag,
  filesystem en uploadbandbreedte. Leg code-, bron- en checkpoint-hashes vast.
* Selecteer deterministisch 10.000 structuren, gestratificeerd naar massa,
  atomen, ringen, lading en stereo. Bewaar moeilijke/falende gevallen.
* Meet eerst één kaart, daarna vier onafhankelijke shardworkers op dezelfde
  bevroren paneldefinitie. Meet graph-/DAG-preparatie, inferentie en schrijven
  apart én samen; voer geen vier identieke volledige campagnes uit.
* Log cold start, warm throughput, piek-VRAM/RAM, p50/p95/shardtijd, storingen,
  timeouts en aantallen spectra versus structuren. Varieer batches uitsluitend
  binnen deze capaciteitsmeting en behoud identieke voorspelde condities.
* Gebruik vervolgens een begrensde schaalcontrole van maximaal 100.000
  structuren. Checkpoint per shard met atomic rename en hashes, zodat een
  herstart reeds geverifieerde shards overslaat. Geen automatisch opschalen
  naar miljoenen zonder deze meting en de bron-/kwaliteitscontrole.
* GPU-training blijft op de beschikbare A6000-queueslot of een apart afgesproken
  slot; vier inferentieworkers vereisen geen verdeelde training of pooled VRAM.

Rekenraming: scenario's, geen gemeten Ada-snelheid
------------------------------------------------

FIORA rapporteert 431 seconden voor 14.100 spectra op een NVIDIA A100, ongeveer
0,03 seconde per voorspelling. De paper noemt mini-batching als verdere
optimalisatie. Dit is een referentie, geen benchmark voor de RTX 4000 Ada.
Bij fictief gelijke 0,03 s per spectrum op ieder van vier workers, zonder
overhead, is alleen inferentie:

===================  ===========  ============
Condities/structuur   5 miljoen    10 miljoen
===================  ===========  ============
1                    10,4 uur     20,8 uur
3                    31,3 uur     62,5 uur
6                    62,5 uur     125,0 uur
===================  ===========  ============

Elke extra modelpass telt afzonderlijk. Een model kan condities delen/batchen;
meet dat voordat lineair vermenigvuldigen een productieraming wordt. Snellere
of tragere modellen, CPU-preparatie en onvoldoende I/O kunnen dit sterk wijzigen.
De eerdere 4-10 uur voor 10 miljoen met 3D plus meerdere modellen is niet gemeten.

De projectaudit van 6 december vermeldt voor FraGNNet stage 03: 22.913,6 s voor
200.028 moleculen met 40 workers, ongeveer 4,58 core-s/molecuul. Lineair geeft
dit 6.361 en 12.722 core-uren voor 5 en 10 miljoen, vóór overhead. Dit is
historische projectrapportage, geen nieuwe run en geen garantie voor deze
structuurverdeling. CPU-preparatie kan dus de bottleneck zijn.

Opslag en Kaggle-verpakking
--------------------------

Schrijf versieerbare Parquet/Arrow-tabellen met Polars/Arrow; geen pandas.

* ``structures``: representation-ID, originele/full SMILES, bronrecord-ID,
  source hash, formule, massa, lading, stereo-/isotoopstatus en descriptors.
* ``predictions``: representation-ID, model/checkpoint hash, polariteit,
  adduct/lading, CE plus eenheid, sparse m/z/intensiteit, fout- en dekkingsstatus.
* ``query_candidates``: bevroren spectrum-ID/rijhash, massahypothese,
  representation-ID, featurewaarden, bron van iedere constraint; geen testlabels.
* ``labels``: alleen gelabelde trainings-/evaluatiedata, apart van queryfeatures.
* ``manifest``: rijtellingen, schema, softwareversies, bronlicenties en hashes
  van alle shards; brondata zijn immutable. Publiceer privé, zoals het repo.

Voorbeeldpayloads in decimale GB, vóór metadata/indices/compressie:
256 float32-descriptoren kosten 5,12 GB per 5 miljoen structuren;
float16 kost 2,56 GB. Honderd pieken met float32 m/z en float16 intensiteit
kosten 600 bytes per spectrum: bij drie condities 9 GB per 5 miljoen
structuren, of 18 GB per 10 miljoen. Bewijs vooraf dat kwantisatie en top-100
truncatie de gewenste ranking behouden; archiveer model-/normalisatiekeuzes.
3D-conformers, DAG's, fingerprints, SMILES en provenance komen daar nog bij.
Voorspel geen totaalgrootte van 10-30 GB zonder een echte shardmeting.

Uploadtijd volgt uit gemeten bytes en effectieve uplink; Kaggle-input- en
datasetlimieten moeten bij publicatie opnieuw worden gecontroleerd. Verifieer
na upload hashes en voer een CPU-lees/join/metric-contract uit. De bestaande
V30 CPU-contractuitslag geldt niet automatisch voor nieuwe shards.

Acceptatie en bronnen
--------------------

Eerste oplevering: 10k-100k-pilot met bronherkomst, exacte representatieretentie,
gemeten capaciteit en groepsgescheiden coverage-/rankingcontrole. Volgende
stap: de rendabele kandidaat-unie, daarna eventueel 5-10 miljoen basisrecords.
Geen scorewinst of volledige stereochemische oplossing geclaimd zonder meting.

* FIORA paper, tabel 2 en runtime-sectie:
  https://pmc.ncbi.nlm.nih.gov/articles/PMC11889238/
* OMol25 project: https://facebookresearch.github.io/fairchem/omol25/
* OMol25 paper: https://arxiv.org/abs/2505.08762
* UMA modellicentie: https://huggingface.co/facebook/UMA/blob/main/LICENSE
* PubChemQC project: https://nakatamaho.riken.jp/pubchemqc.riken.jp/
* Eigen bron-/stereocontrole: ``reports/v30_rich_restart_20261207/RESULTAAT.md``.
* Historische DAG-preparatie: ``docs/AUDIT_2026-12-06.rst``, correctie FraGNNet.
