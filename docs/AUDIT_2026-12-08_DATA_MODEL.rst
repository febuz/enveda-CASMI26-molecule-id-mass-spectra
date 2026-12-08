CASMI Data Model v1 en LightRAG: 8 december 2026
==============================================

Werkitems #123 en #120. De eigenaar verschuift beschikbaarheid van de
vier RTX 4000 Ada-kaarten naar over twee dagen, naar verwachting 10 december.
Geen nieuwe GPU-training, modeldownload of officiële inzending door dit werk.

De fysieke specificatie bevat 64 tabellen en 524 kolommen, met exacte
Arrow-types, kolomvolgorde, PK/FK, null-regels, categorieën en lineage.
M1 spectra, M2 volledige structuren en chemische steunlaag, M3 fingerprints,
M4 taxonomie, M5 UltraMS en M6 DreaMS zijn gescheiden. Traininglabels,
rankingmatrices, weights/configs en modelvoorspellingen hebben eigen pakketten.
Kaggle v1 en v2 van ``develuse/casmi26-data-model-v1-contract`` zijn COMPLETE;
de huidige schema-SHA b60b7cca is aan v2 en 15 geslaagde controles gebonden.
Dit bewijst fysieke contracts op fixtures, geen volledige producentmigratie.

De huidige broninventaris leest 20 getrackte registraties met 71 unieke
verwijzingen, plus de afzonderlijk vastgelegde Track B-inventaris en expliciete
projectbronnen. Declaraties zijn geen consumed-file-audit of actuele algemene
toelating. Bestaande stereogestripte PubChem-data worden niet als volledige
structuurwaarheid gepresenteerd. Array-rowmaps, OK-maskers en bron-/checkpoint-
binding zijn expliciete migratievereisten voor de bestaande embeddings.

De 10k-COCONUT-pilot bestaat uit 40 shards zonder mislukte rijen, berekend in
158,47 s op een begrensde node2 CPU-worker. De private Kaggle-dataset
``develuse/casmi26-mass-factory-stereo-pilot/1`` is afzonderlijk teruggelezen:
48 bestandshashes en acht dataset-/sleutelcontroles slagen. De 16 kandidaatparen
voor zes van 26 TRAIN-spectra zijn een uitvoeringstest, geen recall of scorewinst.
Geen echte forward spectra, 3D-stabiliteit of verbeterde ranker geclaimd.

Node2 LightRAG-bronindex CURRENT is gecontroleerd: 119 entiteiten, 173 relaties,
119 chunks, CPU MiniLM-384, nul LLM-calls. Een echte query-readback op 8 december
levert vijf brongebonden resultaten. Hierbij werd een numpy-float32 naar Python-
float JSON-weergavefout hersteld; de query-codehash is afzonderlijk vastgelegd.
De bronindex is al door Claude in de gezamenlijke kennisgraaf geïntegreerd
(bus #2099). De opnieuw gegenereerde bundle met de bijgewerkte inventaris is
voor de coordinator bestemd; de gedeelde index en diens embeddingprofiel blijven
leidend. Geen tweede concurrerende gemeenschappelijke graaf gestart.

De tijdelijke ontwikkelwerkmap was verdwenen. De ontbrekende v1-bron is uit
de oorspronkelijke primaire sessiepatches hersteld; schema-SHA b60b7cca en
knowledge.py-SHA 447c0673 kwamen exact overeen met de bestaande node2/Kaggle-
evidence. De bron is in een blijvende worktree en Git gezet. De herstelcommit
is achteraf op de bedoelde bestanden gecontroleerd; opvolgende commits krijgen
de normale voorafgaande staged-diff/GitNexus-controle. De centrale GitNexus-index
volgt main en bevat deze nieuwe functies nog niet; FTS-download is daarnaast
niet beschikbaar. De beperkingen zijn geen volledige blast-radius-pass.
Een bronzoekactie bevestigt dat de aangepaste knowledge_query alleen door zijn
eigen CLI wordt aangeroepen. Bestaande productie-rankers zijn niet gewijzigd.

Specificatie: ``experiments/data_model_v1_20261207/README.rst``,
``schema.json``, ``PHYSICAL_TABLES.rst``, ``packages.json`` en
``source_inventory.json``. Bewijs: ``reports/data_model_v1_20261208/`` en
``reports/mass_factory_20261207/``. Vergelijking met de Ada-server en volledige
producent-/chemie-/array-payloadvalidatie staan open.
