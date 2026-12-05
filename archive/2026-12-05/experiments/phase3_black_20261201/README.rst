Fase 3 gegevensvoorbereiding
===========================

Werkitem 28, concept-PR 29. Deze scripts bereiden een canonieke trainingsfold
en nieuwe ontwikkel- en bevestigingscohorten voor. Ze trainen geen model en
berekenen geen identificatiescores.

``collect_exposure.py`` maakt een conservatieve inventaris uit opgegeven
metadatawortels. Oude T1-trainingssleutels en algemene catalogusbestanden worden
apart geregistreerd; zij bewijzen geen eerdere evaluatie van een query. De
inventaris dekt de expliciet genoemde bestanden, niet alle ooit uitgevoerde
experimenten. Onleesbare bestanden staan in ``errors`` en moeten worden opgelost.

``freeze_cohort.py`` draait uitsluitend op Kaggle CPU met RDKit 2026.03.3.
Het verwijdert stereochemie voordat tautomeren worden gecanonicaliseerd.
De bestaande ``cas9_splits.py`` levert ring- en acyclische familiesleutels.
Queryselectie gebruikt beschikbare positieve geprotoneerde spectra van
COCONUT-natuurproducten met ondersteunde chemie. De catalogusmaskering simuleert
onbekendheid; de stoffen zijn niet bewezen afwezig uit openbare databases.

Er worden 500 DEV en 300 CONFIRM geselecteerd, elk voor de helft als
catalogue-masked en scaffold-disjoint. Voor scaffold-disjoint verdwijnen alle
trainingsidentiteiten met de achtergehouden familie. Voor catalogue-masked
blijft minstens een andere trainingsidentiteit uit dezelfde familie aanwezig.
De toegestane trainingsrijen en structuurpretraining staan in aparte bestanden.
Querymanifesten bevatten geen antwoordstructuur. Labels zijn voor de curator
en latere evaluator; training mag deze bestanden niet openen.

``validate_freeze.py`` controleert eerst stereo- en tautomeeraliassen, ring- en
acyclische families en ongeldige invoer. Na de freeze controleert het de
cohortgroottes en de daadwerkelijke identiteit- en familie-uitsluitingen.

``audit_legacy.py`` hasht de gemonteerde V7-gewichten en vergelijkt de oude
raw-key-uitsluitingslijsten met alle geselecteerde canonieke aliassen. Het
deserialiseert geen gewichten. Deze diagnose geeft geen toestemming om de
oude modellen als schone bevestigingsreferentie te gebruiken.

Het private invoerasset heet
``develuse/casmi26-phase3-black-g0-inputs``. Het bevat code, conservatieve
sleutelinventarissen en ``input_manifest.json`` met per-bestand SHA-256.
Spectra worden uitsluitend uit de officiële competition-train gelezen.
De private notebook heet
``develuse/casmi26-phase3-black-metadata-freeze``. Genereer haar met::

    python3 experiments/phase3_black_20261201/build_g0_notebook.py \
      --out experiments/phase3_black_20261201/kaggle_g0

De notebook verifieert het inputmanifest en gebruikt ``python -S`` met een
gepind ``--target``-pakketpad, zodat pandas buiten het workerproces blijft.
Versie 1 faalde in de Kaggle-``ensurepip``-bootstrap voor enige selectie;
versie 2 gebruikt dit herstelde pakketpad met dezelfde selectiecriteria.

Download alleen de samenvattende JSON-rapporten naar Git. De Parquetbestanden
met bronstructuren, bronrijen en bevestigingslabels blijven in de private
Kaggle-uitvoer. De rapporten staan onder ``reports/phase3_black_20261201``.
Een geslaagde gegevensfreeze is geen volledige G0a, geen modelvalidatie en
geen reden om de bevestigingsset al voor modelselectie te openen.
