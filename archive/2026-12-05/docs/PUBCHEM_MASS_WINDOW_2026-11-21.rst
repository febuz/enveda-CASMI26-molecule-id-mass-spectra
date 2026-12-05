PubChem-venster versus de 23 ontbrekende doelen
===============================================

De private Kaggle-CPU-run develuse/casmi26-pubchem-coverage versie 4
doorzocht voor alle 300 NP DEV-vragen de 105,9 miljoen structuren
van de publieke PubChem-tier plus twee supplementen. De neutrale
querymassa is zonder antwoordstructuur teruggewonnen uit de
bestaande kandidaatmassa- en ppm-foutkolommen; de maximale mediane
reconstructiefout per vraag is 0,0075 ppm. Dezelfde zoekregel gold
voor iedere vraag: 10 ppm en het huidige 30-ppm-venster met een
minimum van 3 mDa.

De huidige catalogus mist 23 van 300 doelen. In het PubChem-venster
is nul van deze 23 gevonden op basis van zowel de metrische
InChIKey14 als de oorspronkelijke InChIKey14 van de bron-SMILES.
De directe PubChem-sleutel dekt in totaal 261 van de 300 op
30 ppm. Dit is een ondergrens voor alle metrisch equivalente
tautomeren: niet alle PubChem-SMILES zijn opnieuw met het
wedstrijdalgoritme gecanoniseerd.

Het 30-ppm-venster bevat mediaan 10.637 PubChem-kandidaten per
vraag, 90e percentiel 41.441 en maximum 54.955. Voor de 23
missers is de mediaan 3.999. Een volledige brute-force-toevoeging
zou dus veel afleiders binnenbrengen zonder dat deze directe
sleuteltoets één van de 23 ontbrekende antwoorden toevoegt.
Die tak krijgt geen prioriteit voor de volgende rankerproef.

Een post-hoc controle van de bron-SMILES laat voor alle 23
missers een exacte massa buiten het huidige venster zien;
hun mediane afwijking is 533 ppm. Over alle 300 vallen 272
bronstructuren binnen het venster. De vijf gevallen waarin
de huidige kandidatenlijst het doel toch bevat terwijl de
gekozen bron-SMILES buiten het venster ligt, vragen controle
op meerdere bronstructuurvarianten. Daarom volgt een aparte
diagnose van alle SMILES-, formule- en adductvarianten per
identiteit voordat een oorzaak wordt vastgesteld.

Dit is DEV-foutanalyse, geen onafhankelijke bevestiging en geen
officiële Kaggle-score. De gereserveerde HOLDOUT is gesloten
gebleven. De waarheid werd uitsluitend na de uniforme
massaretrieval gebruikt om dekking en massa-afwijking te meten.

De vervolgdiagnose bevestigt dat geen van de 23 missers een tweede
bronstructuurvariant bezit en dat bij alle 23 ook iedere bronformule
buiten het venster valt. Zie ``MASS_GAP_DIAGNOSIS_2026-11-21.rst``.
Dit bewijst nog geen specifieke oorzaak: de ruwe precursor,
adductannotatie, ionisatiemodus en bronmetadata moeten per geval
worden onderzocht.

Sinds de herkomstbeslissing van 21 november dient deze externe
PubChem-tier uitsluitend als auditreferentie. Een eventuele nieuwe
kandidaatlaag wordt onafhankelijk uit de oorspronkelijke NCBI-bron
opgebouwd, met eigen parser en herleidbare licentie. De negatieve
dekkingsuitkomst rechtvaardigt geen promotie naar productie.

Artefacten: reports/pubchem_coverage/pubchem_coverage_report.json,
reports/pubchem_coverage/pubchem_coverage_per_identity.parquet en
experiments/pubchem_coverage/audit.py. Het uitvoerlog en de
private bronversie staan bij de Kaggle-run
https://www.kaggle.com/code/develuse/casmi26-pubchem-coverage.
