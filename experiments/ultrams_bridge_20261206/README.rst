UltraMS naar kandidaatfeatures: eerst een echte CPU-interfacecontrole
===================================================================

Vervolg op eigenaarstraject78. Geen uitbreiding van de afgewezen P2-proef.
De bestaande bouwer behoudt de UltraMS-duediligence/training; dit is een
kleine, afzonderlijke CPU-proef op het reeds aanwezige officiële checkpoint.

bridge.py genereert zeven kandidaatrelatieve kenmerken uit het gemeten
spectrum en de spectra die ICEBERG/GLACIER voor een kandidaat voorspellen:
twee embeddingcosines, hun gemiddelde en verschil, onderlinge simulator-
overeenkomst en twee beschikbaarheidsvlaggen. Ontbrekende embeddings zijn
NaN plus een aparte vlag; ontbrekende steun is geen echte nulcosine.
Gemengde checkpointversies en dubbele kandidaatsleutels worden geweigerd.
Er zijn nog geen getrainde combinatiegewichten of productieaansluitingen.

De functionele proef gebruikt het bestaande, echte Unsupervised-checkpoint
met SHA33fee6cd en vaste HF-revisieecf8d528. De volledige hashes staan in
hf_metadata.json. Geen modeldownload, GPU, fitting of wedstrijddata.
De twee peakarrays zijn synthetisch, geen ICEBERG/GLACIER-voorspellingen.
Controleer werkelijke CPU-forward, eindige1024-dimensional embeddings,
batch/individuele gelijkheid, permutatie, cosine-zelfmatch, missingness en
weigering van een afwijkende checkpoint-SHA. Dit bewijst uitsluitend de
interface, niet de chemische validiteit, kalibratie of scorewinst.

Voor een kwaliteitsproef moeten dezelfde queryrijen en kandidaten als de
baseline worden gebruikt, met werkelijk berekende simulatorspectra,
provenance en kalibratie van instrument/adduct/energie. Vergelijk baseline,
UltraMS-toevoeging, gecombineerde forward-kanalen en een controle met
verwisselde queryvectors bij gelijke dekking. Pas na afzonderlijke
bevestiging kan deze featurelaag in de bestaande ranker worden geleerd.

Broncontrole6december: de UltraMS-auteurs rapporteren fingerprint-retrieval
Top1=17,09%(mass) en14,08%(formula);37,7% is hier geen geverifieerd resultaat.
https://github.com/Dsadd4/UltraMS/blob/main/benchmarks/molecular_identification/README.md
De beschikbaar gestelde API codeert spectra. Een kandidaat-SMILES wordt niet
rechtstreeks door de encoder gescoord; daarvoor is deze koppeling of een
eigen getrainde fingerprint-/structuurhead nodig.
https://github.com/Dsadd4/UltraMS/blob/main/src/ultrams/inference.py

Omgevingscorrectie vóór de modelproef: de bestaande globale
Transformers5.12.1/HF1.30.0 vallen buiten UltraMS' gedeclareerde grenzen.
De eigen omgeving gebruikt daarom een aparte dependency-overlay met
Transformers4.57.6, huggingface-hub0.36.2 en tokenizers0.22.2, via publieke
PyPI-wheels geïnstalleerd met --no-deps --target. prepare_cpu_env.py zelf
installeert niets via het netwerk. Het checkpoint is niet opnieuw opgehaald.
De eerdere bootstrapmeldingen over torchgen en httpx zijn omgevingsfouten,
geen modeluitkomsten. Geen globale bestanden of bouwersomgevingen gewijzigd.

Reproduceer op node2 na prepare_cpu_env.py: zet PYTHONPATH naar de eigen
pinned_deps-directory, CUDA_VISIBLE_DEVICES leeg, HF_HUB_OFFLINE=1,
TRANSFORMERS_OFFLINE=1 en PYTHONDONTWRITEBYTECODE=1. Voer cpu_contract.py
uit met de eigen env/bin/python, --checkpoint naar het bestaande model.pt
en --out naar een nieuw JSON-rapport. Alleen code en kleine rapporten
worden in Git bewaard; binaries en symlinks blijven op node2.

Uitkomst: functioneel geslaagd, geen scoreclaim
---------------------------------------------
De echte CPU-proef is geslaagd. Twee synthetische spectra geven2x1024
embeddings en2x7kandidaatfeatures. Batch/individueel maximaalverschil
6,05e-8; volgordepermutatie0. De zelfcosine, ontbrekende voorspellingen,
ongeldige queryvector en afwijkende checkpoint-SHA zijn gecontroleerd.
Model laden en contracten duurden3,948seconden, exclusief voorafgaande
hashcontrole, restricted-checkpoint-read en omgevingsopbouw. Geen pandas,
GPU of fitting. De drie bootstrapproblemen en exacte dependencyversies
staan inruntime_bootstrap.json; het brongebonden meetbewijs staat inreport.json.
Geen voorspeld ICEBERG/GLACIER-spectrum, werkelijk kandidaatmolecuul of
wedstrijdquery is in deze functionele proef gescoord. Productieactivatie
en identificatiewinst zijn niet aangetoond.
