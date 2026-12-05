# V37–V41 eigen prototypes na GLACIER

Werkitem [#25](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/25).
Vijf afzonderlijke, kleine prototypes. Deze code reproduceert de gepubliceerde
architecturen niet volledig. Er zijn geen externe oudergewichten geïmporteerd.

| Variant | Eigen eerste implementatie | Vervolg naar volledige variant |
|---|---|---|
| V37 | Listwise neuraal rangschikken met fingerprints en zes fragment-/massakenmerken | Formula-conditioned graph/Bayesian flow generator en EvidenceRank-ablatie |
| V38 | Spectrum→fingerprint, vijf dichtheidshypothesen, autoregressieve SMILES-decoder | TRAIN/DEV-gekalibreerde hypothesen, toegestane MS-GPT LM/LoRA adapter |
| V39 | Bidirectionele token-denoising, iteratieve generatie, exact-massafilter 10 ppm | SAFE-tokenisatie, echte mass-shell lower-bound pruning, grotere eigen pretraining |
| V40 | Eigen encoder met gemaskeerde spectra en optionele GLACIER-trainingviews | Extra toegestane moleculen, JEPA target-encoder, spectrum-onafhankelijke controle |
| V41 | Eenbindingsfragmenten met geleerde actiegewichten | Meerstaps-DAG, halting, ionenchemie en vergelijking met GLACIER-scores |

## Uitvoeren

Datavoorbereiding gebeurt op node2. Modeltests gebeuren op Kaggle.

```sh
python3 experiments/post_glacier/prepare_data.py
python3 experiments/post_glacier/prepare_extra.py
kaggle datasets create -p /mnt/pmem1/casmi26/runs/post_glacier/data --dir-mode zip
python3 experiments/post_glacier/launch.py
kaggle kernels push -p experiments/post_glacier/kaggle
kaggle kernels status develuse/casmi26-post-glacier-five-pilots
kaggle kernels output develuse/casmi26-post-glacier-five-pilots -p reports/post_glacier/kaggle
```

De notebook controleert de inputhash en gebruikt RDKit 2026.03.3 voor de metriek.
GLACIER draait in een apart upstream milieu. De simulatiestap ondersteunt dezelfde
TRAIN-identiteiten als extra view plus 64 aparte competitie-TRAIN-structuren.
Deze extra structuren worden tegen alle pilotidentiteiten uitgesloten en hun
gemeten spectra worden niet aangeboden. De grote extra-corpusproef volgt later.

Alle varianten hebben een harde modelbudgetlimiet van 7200 seconden en gebruiken
60 epochs op de deterministisch gekozen kleine steekproef. Het proces schrijft
checkpoint, checkpoint-hash, voorspellingen en per-identiteit gepaarde resultaten.
Bij een fout blijft bewijs van de andere varianten bewaard en faalt de totale job.

## Interpretatie

De labelvrije FPNet-shortlist bevat maximaal 64 unieke metrische sleutels per
panel. Truth wordt nooit aan de pool toegevoegd. Alleen protonated positieve
spectra worden gebruikt. Hierdoor is dit een conditionele rangschikproef.
De 128/32/32 gevraagde bronidentiteiten kunnen na spectrumselectie en uitsluiting
van canonieke aliassen kleiner worden. Het manifest bevat de werkelijk gebruikte
aantallen. R3DEV/R3HOLD zijn eerder onderzochte cohorten, geen verse bevestiging.

MRR@25, top-1 en kandidaatdekking worden eerst per canonieke identiteit gemiddeld.
Gepaarde bootstrap-intervallen resamplen identiteiten. De scorecard vergelijkt
met oorspronkelijke FPNet-volgorde binnen dezelfde pool. Een rechtstreekse V26e
vergelijking over de volledige pool en alle vier klassen staat nog open.
De officiële V26e-score 0,381 mag niet worden vergeleken met deze pilot-MRR.

Voor verdieping zijn een positieve ondergrens van het gepaarde interval,
behouden dekking, geldige metrische sleutels, aanvaardbare totale looptijd en een
verse gegroepeerde bevestiging nodig. Er is geen automatische release of inzending.

## Bekende beperkingen van deze eerste code

V38 dichtheidsschalen zijn vooraf vaste perturbaties, nog geen gekalibreerde
posterior. V39 filtert complete producten op massa, nog geen partial-token
mass-shell search. V40 is een voorspellende proxy met fingerprint-supervisie,
nog geen volledige MS-JEPA. V41 gebruikt één bindingsknip met neutrale afgesloten
fragmenten. Dat is een chemische proxy, geen gevalideerde modellering van alle
ionfragmentatiepaden. Een kleine pilot kan juist uitwijzen dat generatie vrijwel
geen geldige massa-passende nieuwe structuren oplevert. Dat resultaat moet worden
behouden, niet verborgen door een fallback-rangschikscore.

## Aanvullende strategie na de eerste meting

1. **V37 behoudt de sterke beginscore.** De volgende rangschikker leert een
   begrensde correctie op FPNet/V26e in plaats van de bestaande score volledig te
   vervangen. Vergelijk fragmentkenmerken aan/uit en een model zonder spectrum.
   Kies de correctiesterkte uitsluitend op gegroepeerde DEV-OOF voorspellingen.
2. **V38 krijgt een bruikbare molecuulprior.** Train een eigen kleine decoder op
   een grotere toegestane structuurset of audit eerst de oorspronkelijke LM-weights.
   Kalibreer fingerprint-onzekerheid op DEV. Meet per extra GPU-minuut hoeveel
   nieuwe correcte metrische identiteiten binnen het massavenster verschijnen.
3. **V39 voorkomt verspilde generatie.** Voeg SAFE/bloktokenisatie en aantoonbare
   massagrenzen voor gedeeltelijke producten toe. Controleer geldigheid en massa
   vóór dure rangschikking. De niet-commerciële oudergewichten blijven uitgesloten.
4. **V40 scheidt architectuur van extra data.** Vergelijk dezelfde encoder met
   echte spectra, met simulaties van dezelfde moleculen en met extra moleculen.
   Schaal na een gunstige gepaarde proef van 64 naar 5.000 en daarna 50.000
   toegestane extra structuren. Audit ook overlap van oudermodel-training,
   simulatorfouten en instrument-/energieverschillen. Een held-out-vrije
   simulatieaanvraag bewijst geen held-out-vrije opleiding van het oudermodel.
5. **V41 leert eerst een nuttige correctie.** Breid één knip uit naar een begrensde
   DAG met hoogstens 100 knopen. Vergelijk geleerde actie- en stopkansen met vaste
   regels, willekeurige gewichten en GLACIER, bij dezelfde kandidaatpool en tijd.

Alle schaalstappen vereisen vooraf vastgezette data en meetregels. De beste
pilotarm wordt pas competitiekandidaat na verse bevestiging en een volledige
V26e-vergelijking. De oorspronkelijke R3-panelencoders en hun trainingsuitsluitingen
zijn in deze kleine proef niet opnieuw geaudit. De pilot is dus geen onafhankelijke
bevestiging van de volledige historische keten.

Voor de paper bouwt `build_book.py` een volledige v74 uit het bestaande volledige
v73-DOCX en hoofdstuk 132. Het basebestand en zijn SHA256 staan in het evidencebestand.
De render is op node2 gecontroleerd. De paper bevat geen afgeleide officiële score.

De actieve CPU-herhaalrun kan zonder modeldata op de laptop worden opgevolgd met
`python3 experiments/post_glacier/collect_run.py --version 2 --publish`.
De collector controleert bron- en invoerhashes, haalt kleine meetrapporten op en
registreert terminale uitkomsten. Hij publiceert uitsluitend op deze onderzoeksbranch,
in issue 25 en op de AgentBus. Hij doet geen officiële competitie-inzending.
Een rode volledige pijplijn blijft rood, ook als afzonderlijke armen wel voltooiden.
