# Node2, DreaMS en Bruker-ruis: kwantisatie, 361 miljoen kandidaten en de weg naar een miljard

Dit hoofdstuk legt het werk van 27 en 28 november 2026 vast. Het gaat om de inzet van het eigen GPU-systeem *node2* (RTX A6000 en RTX A5000), en om de stap van fingerprintverbetering naar een kandidatenruimte van honderden miljoenen structuren. De eigenaar gaf daarbij drie opdrachten:

- *"Gebruik de a5000 en a6000 met de ideeën van antigravity"*;
- *"ga voor 350 miljoen"*;
- *"De 1 miljard moet met adaptieve voorspelhoofden, DreaMS en bevroren eerste transformerlagen"*, aangepast aan *"de Bruker hardware ruis"*.

Alle beslisregels in dit hoofdstuk zijn vóór de uitkomst vastgelegd in de auditlog (`docs/AUDIT_2026-11-19.rst`).

## 1. Wat het klassement zei

| Inzending | Wijziging | Publieke score | Gepaarde lezing |
|---|---|---:|---|
| V25d | N128-fusie | 0,365 | |
| V25c v2 | FPNet-V6 TF/MLP-gemiddelde, `FULL_LIMIT=0` | 0,371 | |
| V26a | V25c + CSI:FingerID-log-odds (50/50) | **0,377** | V26a − V25c = **+0,006** |
| V26c | V26b (TriBlend) + FPNet-v7 | open | |
| V26e | V26a met alleen V6 → v7 | open | venster $[0{,}371;\,0{,}389]$ |

De belangrijkste les gaat over **overdracht**.

- **Bij kandidaatgenererende hefbomen** kwam maar een fractie van de ontwikkelwinst door:
  - de PubChem-route: ongeveer $0{,}007/0{,}097 \approx 7\%$;
  - de NP-uitbreiding: ongeveer een derde.
- **Bij de CSI-log-odds-term** kwam alles door: $+0{,}0052$ op FRESHDEV en $+0{,}006$ op het klassement, een overdrachtsfactor van ongeveer $1{,}15$.

Een fingerprint-scoreterm verandert alleen de volgorde binnen bestaande kandidaten. Daardoor lijkt de ontwikkelset hier sterk op de test. Een kandidatenbron hangt daarentegen af van de vraag of testwaarheden in die bron zitten, en dat verschilt per cohort.

## 2. FPNet-v7 en waarom v8 de verkeerde kant op ging

FPNet-v7 is het V6-recept, maar met de transformer 12 rondes getraind in plaats van 6, op de A5000. Beide modellen kozen hun ronde op dezelfde identiteiten, en daarop scoort v7 beter (gepaarde isomeer-MRR@25 op 7.396 achtergehouden fpval-identiteiten):

$$\Delta_{\text{v7}-\text{V6}} = +0{,}0227 \quad (90\%\colon +0{,}0190 \ldots +0{,}0266).$$

In de volledige E5-pijplijn op FRESHDEV:

- V25c met v7 tegen V25c met V6: $+0{,}0037$;
- de V26a-formule met v7: $+0{,}0065$, ondergrens $+0{,}0013$.

**v8** (24 rondes) won op fpval opnieuw ($+0{,}027$), maar verloor op FRESHDEV ($-0{,}0013$ en $-0{,}0073$).

De verklaring is selectie op dezelfde verzameling. Kies je de beste ronde op cohort $V$ en meet je de winst ook op $V$, dan krijg je een opwaartse bias die groeit met het aantal geprobeerde rondes $k$. Bij ruis $\sigma$ per ronde is die bias ongeveer $\sigma\sqrt{2\ln k}$. v8 had twee keer zoveel rondes om uit te kiezen, en FRESHDEV, dat bij de keuze niet gebruikt is, legde de echte opbrengst bloot.

**Gevolg voor het ontwerp:** elk nieuw model krijgt een strikte driedeling: train, dev_sel voor de keuze, en blind voor één gepaarde poort. Pad 5+7 en DreaMS-B gebruiken die al.

## 3. De kandidatenlaag L350: 361,5 miljoen structuren

### 3.1 Opbouw

- **Moedermoleculen:** 483.524 unieke natuurstoffen uit COCONUT en de *quantized NP library* (LOTUS, NPAtlas, COCONUT).
- **Omzettingen:** 43 biochemische tailoring-omzettingen (hydroxylering, methylering, glycosylering, acylering, prenylering en hun omkeringen), elk massagecontroleerd.
- **Stap 1:** 10,8 miljoen producten.
- **Stap 2:** 350,3 miljoen ruwe producten.
- **Na ontdubbelen** tegen de moedermoleculen en PubChem (canoniek met RDKit): 258,7 miljoen unieke gegenereerde structuren, plus 102,8 miljoen uit PubChem, samen **361.485.111**.

### 3.2 Terugvinden als maat

De 324 NP-DEV-identiteiten (336 canonieke vormen, met tweelingen) zijn vóór het genereren uit de moedermoleculen gehaald.

| | Teruggevonden | Aandeel |
|---|---:|---:|
| na stap 1 | 157 | 46,7% |
| binnen 2 stappen | 195 | **58,0%** |
| ter vergelijking: oude laag (6 reacties, 1 stap) | | 23,7% |

De meeste treffers zijn terugwegen: demethylering, dehydroxylering, deglycosylering, hydrogenering. De waarheid ontstaat uit een gedocumenteerd familielid dat een extra groep draagt. Dat is precies het mechanisme achter nieuwe natuurstoffen. Maar ook dit cohort bestaat uit gedocumenteerde natuurstoffen, dus de overdracht naar de test zal lager liggen (zie §1).

### 3.3 Verdunning

Het venster van $\pm10$ ppm rond de waarheid bevat mediaan 10.821 kandidaten (p90: 49.283). Met de verdunningsformule uit hoofdstuk 83,

$$M(N,q)=\frac{1-(1-q)^{N+1}}{(N+1)\,q},$$

wordt duidelijk waarom: de grotere dekking moet groter zijn dan wat de rangschikking verliest door het extra aantal kandidaten. Dat beslist de DEV-toets van de volledige pijplijn, niet het aantal.

### 3.4 Stap 3 en de crash

Een derde stap zou ongeveer 5,4 miljard ruwe rijen opleveren. Het hoofdproces hield daarvoor 248 miljoen moedermoleculen als Python-lijst in het geheugen. Tegelijk draaiden twee GPU-evaluaties en een externe cronjob van 444 GB. Node2 crashte om 03:16 UTC. Na de herstart meldde het systeem 440 GiB RAM in plaats van 503, en was de P4618-NVMe niet meer zichtbaar.

Stap 3 is daarom geschrapt. De 1-miljardbouw (§7) streamt en heeft een geheugenbewaking.

## 4. Kwantisatie en compressie (Q350)

**De vraag:** volstaat een opgevouwen fingerprint ("quants") als voorfilter voor honderden miljoenen kandidaten? Dit is getoetst met 297 FRESHDEV-queries, de V6-ensemblekansen en de vensters uit L350.

**Opvouwen:** de Morgan-bit is $h \bmod 4096$. Omdat $4096 \equiv 0 \pmod f$, geldt $(h \bmod 4096) \bmod f = h \bmod f$. De vouw $i \bmod f$ is dus exact gelijk aan `fpSize=f`. Aan de querykant vouwen we de kansen met noisy-OR:

$$p^{(f)}_j = 1-\prod_{i\equiv j\,(f)}\left(1-p_i\right).$$

| Opslag | recall@1000 | Δ t.o.v. exact | ms per venster | B/kandidaat (zstd) |
|---|---:|---:|---:|---:|
| exact 4096 (dicht) | 0,801 | – | 39,9 | 95,6 |
| **S: sparse 4096 (verliesloos)** | **0,801** | **0** | **1,8** | **88,6** |
| F2048 | 0,798 | −0,003 | 19,8 | 70,7 |
| F1024 | 0,791 | −0,010 | 9,9 | 51,6 |
| F512 | 0,778 | −0,024 | 5,1 | 36,2 |
| F256 | 0,754 | −0,047 | 2,6 | 24,6 |

Waarom verliesloos wint: een Morgan-fingerprint heeft gemiddeld maar 72,6 van de 4096 bits aan. Opslag als indexlijst kost ongeveer $72{,}6 \times 2$ B voor compressie, en na zstd evenveel als een dichte bitset. De score is een gather-som: $\sum_{i \in \text{on}} p_i$ in plaats van een volle matrixvermenigvuldiging. Dat maakt hem 22× sneller dan exact dicht, zonder verlies.

Opvouwen kost alleen diepe recall. In een tweetrapsroute (top-1000, dan exact herrangschikken) is de MRR@25 voor alle varianten gelijk. De downstream-rangschikkers gebruiken echter juist de diepe recall.

## 5. Het Bruker-domein

**De organisatoren (Data-pagina):**

- de verborgen test bestaat uit ongeveer 1.500 spectra van ongeveer 400 moleculen, *alle op een Bruker timsTOF*, 157–1.159 Da;
- `enveda-np-examples` is *"the closest library to the test set"*.

In de train is 48% timsTOF, vrijwel allemaal uit `enveda-180` (synthetische, medicijnachtige verbindingen).

**Ruisprofiel B1** (steekproef van 50k spectra per familie):

| Familie | Pieken (mediaan) | Pieken < 1% van de basispiek | Precursorfout (p05–p95) |
|---|---:|---:|---|
| timsTOF | 139 | 89% | −0,05 … +3,5 ppm |
| Orbitrap | 22 | 30% | −1,7 … +1,3 ppm |
| QTOF | 14 | 0% | −12 … +6 ppm |

De Bruker-ruis is dus een dicht tapijt van zeer zwakke pieken, met een kleine positieve massa-afwijking. Gematcht op massa en botsingsenergie komt de zichtbare test overeen met `enveda-180`.

**De aanpassing in DreaMS-B:**

- een instelbare intensiteitsvloer;
- augmentatie van Orbitrap- en QTOF-spectra naar het timsTOF-profiel (zwakke pieken in vrije posities, ppm-verschuiving);
- FiLM-conditionering op het instrument;
- weging van timsTOF-spectra.

## 6. DreaMS-B: transfer learning met bevroren lagen

### 6.1 Het voorgetrainde model

DreaMS (Bushuiev et al., *Nature Biotechnology* 2025) is zelf-gesuperviseerd voorgetraind op GeMS-A10, ongelabelde MassIVE-spectra. De organisatoren noemen GeMS en DreaMS expliciet als toegestane voorgetrainde modellen; de eigenaar keurde *"dreaMS met eigen transfer learning"* goed.

Het checkpoint (`ssl_model.ckpt`, sha256 `4b73da58…`) heeft:

- 116,06 miljoen parameters;
- een Fourier-encoder met 5.997 frequenties;
- 7 transformerlagen met $d=1024$ en FFN 4096;
- een Graphormer-bias op m/z-verschillen.

### 6.2 Een eigen, pandas-vrije kern

De DreaMS-code laadt pandas in de data- en annotatiemodules; het netwerk zelf heeft het niet nodig. Onze kern (`dreams_b_core.py`, MIT-naamsvermelding) is pure torch, met data via Polars en PyArrow. De pariteit met de oorspronkelijke wiskunde, op 256 echte spectra: $\max|\Delta| = 1{,}0\cdot10^{-5}$, minimale cosinus 0,9999999.

Er zijn drie exacte versnellingen.

1. **Graphormer-bias.** Het origineel sommeert over de verschiltensor $(B,N,N,980)$. Omdat $\sum_k (f_{ik}-f_{jk}) = s_i - s_j$ met $s=\sum_k f_k$, rekenen wij direct met $(B,N,N)$.
2. **Attentie via SDPA.** Het origineel maskeert de *rijen* van opgevulde queries (uniforme attentie), niet de keys. Wij repliceren dat exact door die rijen gelijk te stellen aan $\bar V$.
3. **Bevroren lagen zonder gradiënten.** De lagen 0–3 rekenen onder `no_grad`, zodat hun activaties niet bewaard worden.

### 6.3 Efficiënt batchen over twee ongelijke GPU's

Gemeten trainingsdoorvoer (bf16, lagen 0–3 bevroren, 48,3 miljoen trainbare parameters):

| GPU | bs 256 | bs 512 | bs 1024 | bs 1024, 33 tokens |
|---|---:|---:|---:|---:|
| A6000 | 2.600/s | 2.760/s | 2.842/s | 5.053/s |
| A5000 | 2.358/s | 2.441/s | 2.509/s | 4.420/s |

- **Het oorspronkelijke attentiepad** is 1,58× trager.
- **De PCIe-verbinding** tussen de GPU's haalt 20 GB/s. Een gradiëntsynchronisatie van 96 MB kost daarmee ongeveer 5 ms op een stap van 190–360 ms.

Daarom draait DDP met **ongelijke batches**: 544 op de A6000 en 480 op de A5000. Om de DDP-gemiddelding exact te houden, schalen we het verlies per rank:

$$\mathcal{L}_r = \frac{W}{B}\sum_{x\in b_r} w_x\,\ell(x),\qquad \frac{1}{W}\sum_r \nabla\mathcal{L}_r = \frac{1}{B}\sum_{x\in b}\nabla\big(w_x\,\ell(x)\big),$$

met $B=\sum_r |b_r|$. Daarnaast groeperen **lengtebuckets** (17/33/61 tokens) de korte Orbitrap- en QTOF-spectra, wat bijna 2× winst geeft. Gemeten: 7,6 minuten per epoch over 2,35 miljoen spectra.

### 6.4 Poorten (vooraf vastgelegd)

- **Poort 1:** isomeer-MRR@25 op blinde identiteiten, DreaMS-B − v7 $\ge +0{,}01$ met lo90 $>0$.
- **Secundair:** de mix van DreaMS-B en v7 verslaat v7.
- **Daarna:** de FRESHDEV-pijplijn met dezelfde regel als bij v7.

### 6.5 Uitkomst (28-11)

- **Blinde isomeertoets** (4.947 identiteiten): DreaMS-B **0,468** tegen v7 **0,737**, Δ −0,270 (lo90 −0,278).
- **Ensemble met v7:** −0,056.
- **Publieke data:** voegde maar +0,012 toe.

Poort 1 is niet gehaald en DreaMS-B is gesloten. Bevroren voorgetrainde lagen met Bruker-augmentatie bleken niet genoeg om een gericht getraind fingerprintmodel te verslaan. Dat sluit aan bij de literatuur: voortraining van de spectrumkant geeft weinig zodra er gepaarde data is (hoofdstuk 123, §2.4). CAS9 trekt daaruit de les dat het vanaf nul traint op het retrievaldoel, met timsTOF-weging (hoofdstuk 123, §3).

## 7. Op weg naar een miljard: de "virtuele miljard"

**Het probleem bij 1 miljard kandidaten:**

- het venster groeit ongeveer 3×: mediaan rond 30k, p90 rond 130k;
- de opslag is ongeveer 125 B per kandidaat (sparse 4096 plus SMILES), dus voor 1 miljard ongeveer 125 GB;
- het privé-Kaggle-quotum is waarschijnlijk 100–200 GB in totaal.

**De oplossing** is massagerichte generatie per query in de notebook:

- alleen moedermoleculen waarvan massa plus delta (1 of 2 stappen, $43^2$ paren) in het venster valt;
- mee te nemen: de 483k moederstructuren (ongeveer 30 MB) en de omzettingen;
- de opgeslagen laag blijft PubChem met sparse fingerprints (ongeveer 12 GB).

**Eis:** de pariteit met de opgeslagen L1B op node2 wordt per venster getoetst.

**Tijdschatting** (gemeten snelheden):

| Proces | Duur |
|---|---|
| L350-meetbouw | ≈ 3,6 h |
| L1B-proef (10%) | ≈ 1 h |
| L1B volledig | ≈ 8–9 h |
| DreaMS-B fijnafstemmen | ≈ 1,5–2 h op twee GPU's |

## 8. Twee aanvullende sporen

### 8.1 Een generatief 8B-model

Naast de fingerprintroute start een generator. Qwen3-8B-Base (8,19 miljard parameters, Apache-2.0) wordt met LoRA fijnafgesteld van spectrumtekst naar canonieke SMILES:

- 264.563 trainingsparen (67% timsTOF);
- 300 blinde timsTOF-evaluaties: geldigheid, massaconsistentie en exacte treffer@25.

Dit is een kandidatenbron voor nieuwe natuurstoffen (klasse 3, 55% van het gewicht), naast L350 en de virtuele miljard. De eerlijke verwachting is bescheiden. De novo-generatie vanuit MS/MS haalt in de literatuur lage exacte top-k-scores, maar ook een paar procent recall in klasse 3 telt.

**Uitkomst (28-11): NO-GO.** De training draaide 240 minuten: 1.950 van de 3.628 stappen, ongeveer 62.000 voorbeelden. De blinde toets op 300 timsTOF-identiteiten, met 25 samples per identiteit, gaf:
- 98,2% geldige SMILES;
- maar **0,5%** consistent met de precursormassa;
- hit@1, @5 en @25 **0 / 0 / 0**;
- een mediane beste Tanimoto van 0,24.

De LoRA leerde de SMILES-grammatica, niet de afbeelding van spectrum naar structuur. Dat past bij de literatuur over taalmodellen zonder specialistische tools (hoofdstuk 123, §2.8). De ontwerpregel die eruit volgt, *rangschikken in plaats van genereren*, is de basis van CAS9.

### 8.2 Een gescheiden onderzoeksspoor met publieke externe spectrumsets

Op verzoek van de eigenaar meten we wat transfer learning met de meestgebruikte publieke sets oplevert: `samartalwar` MassBank-harmonized en `taeyangg4` GNPS-extlib, samen 289.456 spectra en 138.299 nieuwe identiteiten na filtering. NIST14-MATCHES-rijen en onze DEV- en blinde identiteiten zijn eruit gehaald.

Het spoor blijft strikt gescheiden *"tot de call dat het acceptabel is"*. Er komt geen registry-regel, dataset of notebook, en de herkomst staat in het assetregister. De beslisfactoren zijn:

- de licentie (CC BY-NC-SA 4.0) tegenover de MIT-winnaarslicentie;
- de gepropageerde annotaties;
- de NIST-gerelateerde delen in de bronbibliotheken.

## 9. Lessen

1. **Fingerprint-scoretermen** dragen bijna volledig over naar het klassement; kandidatenbronnen maar ten dele. Prioriteer dus de kwaliteit van de spectrum→fingerprint-voorspelling.
2. **Selectie en meting op hetzelfde cohort** geven een systematische bias; v8 bewijst het. Een blinde poort is verplicht.
3. **Verliesloze sparse opslag** verslaat lossy opvouwen, zowel in kwaliteit als in snelheid.
4. **Schaal vraagt infrastructuurdiscipline:** streamen, een geheugenbewaking, gescheiden werkmappen, en geen parallelle zware jobs naast vreemde processen.
5. **Het testdomein is Bruker timsTOF.** Elk model moet apart op timsTOF gerapporteerd en geconditioneerd worden.
6. **Naschrift (30-11).** De sets FRESHDEV en NP-DEV, waarmee het klassement wordt voorspeld, bevatten vrijwel geen timsTOF: 0% en 0,3%. Les 5 geldt dus ook voor de evaluatie. Een instrumentspecifieke winst is op die sets onzichtbaar (hoofdstuk 123, §6.2).
