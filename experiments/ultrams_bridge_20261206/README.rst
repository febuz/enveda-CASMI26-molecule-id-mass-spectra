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
