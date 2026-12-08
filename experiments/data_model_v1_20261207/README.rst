CASMI Data Model v1.0
====================

Status: fysieke specificatie met uitvoerbare schema-/sleutelcontroles.
64 tabellen, 524 expliciete kolommen. Dit is geen bewering dat alle tabellen
al geproduceerd zijn, dat beide machines al getest zijn of dat een model beter
scoort. Werkitem #123; de reeds gepubliceerde 10k-pilot valt onder #120.

De normatieve bestanden zijn ``schema.json`` en ``PHYSICAL_TABLES.rst``.
Het tweede bestand geeft voor iedere tabel alle kolommen, Arrow-types,
null-regels, primaire sleutels, vreemde sleutels en categoriewaarden.
``build_spec.py`` genereert beide uit één bron; geen handmatig afwijkende
specificaties voor node2 en de Ada-server.

Pakketten en bestanden
---------------------

De zes domeinen worden afzonderlijke, privé versieerbare Kaggle-datasets.
De onderstaande v1-pakketten zijn een publicatieontwerp; alleen de 10k-pilot
is reeds gepubliceerd en op Kaggle teruggelezen.

.. list-table::
   :header-rows: 1

   * - Pakket
     - Fysieke kern
     - Joins
   * - M1 spectra_clean
     - query_registry, spectra_clean, adduct_hypotheses; Parquet
     - query_id; (spectrum_id, preprocess_id)
   * - M2 molecule_registry
     - chemical_structure, molecule_registry, connectivity, bronmapping,
       chemische vorm-/atoom-/bindings-/substructuurtabellen; Parquet
     - structure_id; molecule_id alleen als afzonderlijke entiteit
   * - M3 fingerprints_sparse
     - packed fingerprints + descriptor_vectors; Parquet Binary/list<float32>
     - (structure_id, feature_definition_id)
   * - M4 taxonomy_features
     - taxonomy_registry en meervoudige brongebonden annotaties; Parquet
     - structure_id, taxonomy_id, evidence_id
   * - M5 ultrams_embeddings
     - Parquet index + NPY-shards; huidig encoderprofiel 1024 dimensies
     - spectrum_id, preprocess_id, model_id, artifact_id, array_row_index
   * - M6 dreamms_embeddings
     - Parquet index + NPY-shards; huidig DreaMS-profiel 1024 dimensies
     - dezelfde expliciete, modelgebonden koppeling als M5

Daarnaast zijn er afzonderlijke control/lineage-, trainingslabel-, ranking- en
modelpakketten. Modelpakketten bewaren weights/configuratie/mappings plus
voorspellingen met hun eigen model-ID. Trainingslabels worden nooit onderdeel
van de kandidaat-featurematrix. Conformeren horen bij de chemische steunlaag
van M2, niet bij het DreaMS-domein M6.

Elke datasetrelease heeft een manifest met schema-SHA, exacte bestandshashes,
rijtellingen en afhankelijke datasetversies/manifesthashes. Een volledige
notebookrun combineert die gepinde dependencies; een gedeeltelijk pakket mag
geen volledige validatie claimen. ``validate.py --partial`` vermeldt iedere
onopgeloste FK expliciet. Inferentiemodus weigert training-only tabellen.

Parquet is het standaard tabelformaat: versie 2.6, ZSTD niveau 3,
row groups van 65.536 rijen. Arraybestanden zijn NPY met expliciet gedeclareerd
little-endian float16 of float32, shape en row map; coördinaten hebben bovendien
atoomvolgorde en eenheden nodig. CSV is voor de wedstrijdexport. JSON is voor
configuratie/manifest/evidence, niet voor miljoenen numerieke featurewaarden.
NPZ/HDF5/SQLite/ZIP kunnen een bron- of transportformaat zijn, maar vervangen
geen sleutel- of lineagecontract.

Identiteiten en centrale koppelingen
-----------------------------------

``query_id`` is een intern ID voor de onbekende competitiequerygroep.
De originele ``competition_molecule_id`` blijft afzonderlijk bewaard.
``spectrum_id`` identificeert een bron-acquisitierecord: bronbestand-SHA plus
upstream-record-ID of onveranderlijke bronrij. ``preprocess_id`` identificeert
de exacte spectrumbewerking. Meerdere spectra kunnen bij één query horen.

``structure_id`` beschrijft één exacte chemische graaftoestand, met isotopen,
lading, tautomeer- en stereospecificatie. Het ID bevat de standaardisatiepolicy,
canoniek isomeer-SMILES en canonieke enhanced-stereogroepen. Gewoon isomeric
SMILES of Standard InChI alleen is niet voldoende voor alle relatieve/AND/OR-
stereogroepen: CXSMILES en de expliciete groepering blijven daarom beschikbaar.
Een bronrij-ID is nooit zonder zijn bronbestand-SHA wereldwijd uniek.

``molecule_id`` in het interne register is geen competitie-ID en ook geen
blinde InChIKey14-cluster. Een biologische/curated entiteit vereist bewijs;
zonder dat bewijs blijft de entiteit conservatief aan één exacte structuur
gekoppeld. ``connectivity_id`` is een afzonderlijke stereovrije graafpolicy;
deze wist geen isotopen/lading en canoniseert geen tautomeren.

``candidate_id`` bindt kandidaatset, spectrum, preprocessing en structuur.
Meerdere adduct- of generatieroutes staan in ``candidate_hypotheses``; ze worden
geen onafhankelijke stemmen voor dezelfde structuur. ``query_candidate_scores``
legt de expliciete aggregatie over spectra vast.

Het officiële metric-ID blijft een aparte, eventueel uitgestelde kolom:
RDKit 2026.03.3, stereo verwijderen op een kopie, tautomeer canoniseren, IK14.
Het vervangt nooit de bronstructuur. Eerst volledige representaties rangschikken,
daarna pas de officiële eindlijst op metric-identiteit dedupliceren.

ID-encoding en payloads staan exact in ``schema.json:id_rules``. Artifact-ID's
zijn contenthashes; bestandslocaties, datasetreleases en uitvoeringen zijn
afzonderlijke relaties. Verschillende machines krijgen verschillende lineage-
run-ID's. De eis is identieke dataspecificatie en identiteitspolitiek, geen
onjuiste belofte dat timestamps, uitvoeringsmetadata of GPU-floats bitgelijk zijn.

Chemische submodules
--------------------

* Constitutionele/skelet-/positie-/functionele/ring-ketenisomeren krijgen
  bewijsgebonden structuurrelaties; isomeergroepen vermijden een O(N²)-tabel.
* Enantiomeren, diastereomeren, epimeren, anomeren, E/Z en atropisomerie hebben
  expliciete relaties en stereo-annotaties. Onbekende of relatieve configuratie
  blijft onbekend/relatief. Achirale MS/MS alleen bewijst geen absolute enantiomeer.
* Tautomeren, protomeren en isotopologen hebben eigen gekoppelde tabellen.
  Isotopologen zijn geen gewone constitutionele isomeren. Een adducthypothese
  voor het apparaat is niet hetzelfde als een oplossing-protoneringstoestand.
* Atomen, bindingen, ringen, scaffolds, functionele groepen, substituenten,
  glycosyl-/peptideachtige motieven en fragmenten verwijzen naar de canonieke
  graafatoomvolgorde via ``atom_order_sha256`` en expliciete indexlijsten.
* Functionele/glycosyl/peptide/substituentgroepen zijn getypeerde records in
  ``substructure_registry`` met afzonderlijke ``substructure_matches`` per
  voorkomen. Meerdere chemische families mogen tegelijk gelden; ontbrekende
  annotaties betekenen geen negatieve klasse.
* Conformeren verwijzen naar coördinaatbestanden met atoomoffset/-aantal en
  graafvolgorde. Energieën zijn alleen vergelijkbaar bij gelijke samenstelling,
  lading, multipliciteit, methode en omstandigheden. Een geometrisch minimum
  of SA/NP-descriptor is geen volledig stabiliteitscertificaat.
* Fragmentgraaf/formule, parent-atoommapping, gebroken bindingen, waterstofoverdracht,
  peak assignments en neutral losses blijven aparte hypotheses met bron/methode.
  Meerdere verklaringen voor één piek zijn toegestaan; een modelmatch is geen label.

Bronnen en feitelijke dekking
----------------------------

``source_inventory.json`` inventariseert alle getrackte kandidaatregistraties
op de vastgelegde commit, inclusief conflicterende/historische declaraties,
plus de Track B-inventaris en expliciete projectbronnen. Dit is geen bewijs dat
ieder bestand ingelezen is of dat iedere historische goedkeuring nog actueel is.
Per echte productie-uitvoering zijn consumed-file-hashes en actuele bronregels
nog te verbinden aan de release. LOTUS/LMSD/BIO5-bronrecordmapping en bepaalde
historische modeltraining-exposure blijven open controles, geen ingevulde zekerheden.

Concrete ankers:

* TRAIN Parquet SHA ``9423f90e...``: spectra en apart gehouden identiteitslabels.
* COCONUT november 2026: broncatalogus SHA ``4ea85337...``, 479.689 rijen,
  CC0-1.0; de 10k-structuurpilot is daarvan afgeleid.
* Eigen PubChem-pool: massa/connectivity/populariteit; de bestaande manifestpolicy
  zegt dat stereo is gestript. Die pool is geen volledige stereobron.
* ChEBI SDF release 258 is beschikbaar, nog niet naar dit v1-schema gemigreerd.
* M5 UltraMS-Unsupervised: model SHA ``33fee6cd...``, revision ``ecf8d528...``.
* M6 DreaMS: model SHA ``df698669...``, revision ``c81a6276...``; huidige adapter
  ondersteunt [M+H]+ en precursor tot 1000. Niet-bruikbare nulvectors uit de oude
  opslag worden gemaskeerd, nooit als echte embeddings geïnterpreteerd.

Migratie van bestaande bestanden
--------------------------------

* 10k-pilot: ``source_row_id`` -> bronrecord met catalogue-SHA; originele
  ``representation_key`` blijft een legacy key, niet stilzwijgend het v1-ID.
  ``isomeric_smiles``, formule, massa, lading en stereo-aantallen zijn beschikbaar.
  Enhanced stereogroepen, canonieke atoommapping en verdere chemische tabellen
  moeten uit de originele structuur worden aangevuld en gecontroleerd.
* Packed Morgan-4096 met/zonder chirality -> twee feature_definition_ID's in M3;
  radius, bitvolgorde, RDKit-versie en hash zijn verplichte configuratie.
* Oude UltraMS/DreaMS NPY-shards: absolute bronrij = shard-lo + lokale rij.
  Bind aan TRAIN-bestand-SHA, encoder-SHA en preprocessing; schrijf een expliciete
  Parquet-index. Verwerk de OK/OKD-maskers. Vertrouw niet alleen op gelijke lengte.
* Historische E5/_group/mid/cand_key: maak expliciete query-, spectrum- en
  structuur-crosswalks. Waar de bron-SMILES reeds gestript is, is herstel uit een
  echte bron nodig; een nieuwe sleutel verzint de verloren stereochemie niet terug.
* De pilotqueryjoin gebruikt 26 TRAIN-acquisities, geen labels of testwaarheid.
  Zestien kandidaatparen voor zes spectra zijn een uitvoeringstest, geen gemeten
  kandidaat-recall of rangschikverbetering.

Modelontwikkeling en evaluatie
-----------------------------

Splits worden bevroren per compound/metric-aliasgroep, met scaffoldstrata en
modelbron-exposure. De kandidaatmatrix bevat features en missing masks; labels
staan in training-only tabellen. Geen positieve trainingslabels afleiden uit de
best scorende testmatch. Feature-imputatie, priorcalibratie en normalisatie die
data gebruiken worden uitsluitend op de trainingsfold gefit.

Class 1 is de geverifieerde referentieroute, Class 2 gebruikt bibliotheekproposities
en formule/graafbewerkingen, Class 3 heeft eigen fragment-/bindingsconstructie.
Vergelijk generator-dekking vóór rangschikking. Vergelijk rankers daarna op
dezelfde bevroren kandidatenunie, met top1/top25/conditionele MRR, paired intervals
en tijd/geheugen. Connectivity-score en volledige stereochemische correctheid
zijn verschillende uitkomsten; de ene meetwaarde bewijst de andere niet.

LightRAG en bus
--------------

De bus blijft voor actuele claims, taakverdeling, eigenaarbesluiten en GO/NO-GO.
LightRAG bewaart de traceerbare schema-, bron- en experimentcontext. De node2-
bronindex staat onder ``/mnt/pmem1/casmi26/knowledge/lightrag``: 119 entiteiten,
173 relaties, MiniLM-384 op CPU, geen LLM-extractie of generatieve feiten.
De bronbundel is op 8 december in de gezamenlijke CASMI-kennisgraaf geïntegreerd
door de coordinator (#129/#2099). Een herbouw van de gezamenlijke index moet
diens embeddingprofiel behouden; meng geen 384-d en feature-hash-512-vectors.

``knowledge.py`` schrijft eerst een geïsoleerde snapshot en publiceert CURRENT
pas na index-/retrievalcontroles. De standaard custom-KG-ingang van LightRAG
heeft geen volledige transactiejournalering. Mislukte snapshots worden daarom
niet de actieve bronindex. Het queryresultaat toont bronverwijzingen en
evidence_level; het geeft geen releasegoedkeuring en produceert geen molecuullabels.
De eerste query-readback vond een numpy-float32 JSON-fout; die is expliciet
omgezet naar een Python float, met aparte query-codehash voor herleidbaarheid.

Samenwerkingsprotocol: lees eerst de actuele busclaims, zoek dan schema/bron/
eerdere uitkomst in de graaf en open de genoemde primaire artefacten. Claim de
nieuwe proef op de bus met issue-, bron- en codehash. Publiceer na uitvoering
de gemeten uitkomst als immutable artefact en koppel die via evidence/lineage;
de coordinator verwerkt de gewijzigde bundle in de gezamenlijke index.
Een conflicterende of verouderde uitspraak wordt niet overschreven: bewaar
de opvolgende evidence en de supersedes-/contradicted-status.

De gecontroleerde node2-bronindex kan uitsluitend voor brononderzoek zo worden
bevraagd, onder de bestaande CPU-cap en zonder GPU/LLM-oproep::

  cap95.sh taskset -c 25,73 python3 \
      /mnt/pmem1/casmi26/knowledge/code/knowledge.py \
      --root /mnt/pmem1/casmi26/knowledge/lightrag query \
      --text "stereochemistry tautomer structure lineage M2 M6 embeddings" \
      --top-k 5

De bijgewerkte ``knowledge_bundle.json`` bevat 143 bron-/schema-entiteiten;
dit is de invoer voor gezamenlijke herindexering, geen bewering dat de oudere
node2-snapshot van 119 entiteiten daarmee reeds is vervangen.

Huidige beperking
-----------------

Dit v1-contract migreert niet automatisch alle producenten. Array-/coördinaat-
payloadvalidatie, chemical-graph-equivalentie en echte volledige dependency-
bundels vereisen controles per producent. De generieke validator dekt fysieke
schema's, hashes, PK/FK en geselecteerde inhoudsinvarianten; hij certificeert
geen molecuulidentiteit, bronlicentie of overwinning. De Ada-server is volgens
de eigenaar naar verwachting pas op 10 december beschikbaar; de echte vergelijking
van beide machines staat daarom open. Bestaande GPU-trainingen worden niet gewijzigd.
