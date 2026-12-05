# 123. CAS9 in de literatuur: methodiek, toetsladder en wat de ontwikkelsets wel en niet meten

**Plaats in de monografie.** Dit hoofdstuk sluit de CAS9-lijn af en verbindt drie draden die eerder afzonderlijk zijn uitgewerkt:
- de **literatuur** over molecuulidentificatie: hoofdstuk 40 (stand van de techniek) en hoofdstuk 81 (retrieval en robuustheid);
- de **modellen** zelf: hoofdstuk 43 (vingerafdruknetwerken), 117 (JEPA en voorwaartse modellen), 119 (DreaMS-B en de weg naar een miljard) en 121 (de eerste CAS9-meting);
- de **validatieleer**: hoofdstuk 61 (domeinverschuiving), 67 (evidencebudget), 78 (gepaarde validatie) en 94 (selectiebias).

Hoofdstuk 121 beschreef de eerste CAS9-proef van drie epochs. Dit hoofdstuk beschrijft wat daarna is gemeten, op 29 en 30 november 2026, en plaatst dat in de literatuur van 2024–2026. Alle getallen komen uit `docs/AUDIT_2026-11-19.rst` en de JSON-uitslagen op node2 die daar worden genoemd.

## 1. De vraag

CAS9 is ontworpen om nieuwe molecuulskeletten beter te rangschikken. De eigenaar vroeg om drie dingen:
1. te onderzoeken welke methodiek daarvoor het best onderbouwd is (transfer learning, bevriezen van lagen, aangepaste voorspelkoppen, mixtures of experts);
2. die methodiek op CAS9 toe te passen;
3. te bepalen wat CAS9 werkelijk bijdraagt.

Het antwoord heeft drie delen:
- **De literatuur wijst op het trainingsdoel en de evaluatie, niet op de architectuur.** Het doel moet passen bij de retrievaltaak, en de evaluatie moet expliciet controleren of een winst uit het spectrum komt of uit kandidaat-priors. Voor sparse mixtures of experts of voor grootschalige zelfgesuperviseerde voortraining is in dit domein weinig bewijs.
- **CAS9 bevat een echt spectraal signaal.** Dat signaal is sterk op timsTOF-spectra, maar alleen zichtbaar in een eenvoudige combinatie met de bestaande FPNet-score, niet via een rangschikker van bomen.
- **Onze ontwikkelsets meten niet het testinstrument.** Bij die vondst hoort de belangrijkste correctie van dit hoofdstuk: FRESHDEV en NP-DEV bevatten vrijwel geen timsTOF-spectra, terwijl de test uit Bruker timsTOF bestaat.

## 2. Literatuurstudie

### 2.1 Van fingerprints naar een gezamenlijke inbeddingsruimte

Hoofdstuk 40 beschrijft drie generaties methoden: bibliotheekzoektochten, in-silico fragmentatie en de voorspelling van moleculaire vingerafdrukken (CSI:FingerID, MIST). Sinds 2024 is daar een vierde lijn bij gekomen: **contrastieve modellen die spectrum en molecuul in één ruimte inbedden**. Een kandidaat wordt daar gerangschikt op de gelijkenis tussen twee vectoren:
- JESTR (Kalia e.a., preprint 2024–2025) rapporteert winst ten opzichte van MIST en ESP op vier datasets, het sterkst op NPLIB1.
- CSU-MS2 (Analytical Chemistry 2025) schaalt dezelfde opzet op met grote gesimuleerde corpora.
- MVP en MSAlign (preprint 2026) koppelen een spectrummodel aan een moleculair foundation model.
- SpecBridge (preprint 2026) laat een gedeeltelijk fijngestemde DreaMS-encoder landen op een **bevroren** ChemBERTa-ruimte.

CAS9 hoort bij deze lijn. Het is een dual-encoder met een contrastief doel, aangevuld met een fingerprintkop en een JEPA-hulpdoel (§3).

**Wat de cijfers van deze methoden waard zijn.** Ze zijn onderling slecht vergelijkbaar. De MassSpecGym-audit (*MassSpecGym in the Wild*, ICML 2026) vond in 17 tot 18 van de 26 onderzochte artikelen evaluatieproblemen:
- datalekkage;
- shortcut learning;
- implementatiefouten en metrieken die afwijken.

De auteurs brachten daarom MassSpecGym v1.5 uit. De hoofdclaim van SpecBridge (R@1 84,7% op MassSpecGym) strookt niet met de zorgvuldigste v1.5-meting: ongeveer 31% R@1 voor een tweetrapssysteem (arXiv 2611.28096). Deze monografie gebruikt van SpecBridge daarom alleen de **richtingen** uit de ablaties, niet de absolute cijfers.

### 2.2 Het trainingsdoel: fingerprintnauwkeurigheid is niet hetzelfde als retrieval

De Waele e.a. (NeurIPS 2026, arXiv 2602.16507) laten theoretisch en empirisch zien dat fingerprintnauwkeurigheid en retrievalprestatie elkaar tegenwerken. Er bestaat een Paretofront tussen beide:
- Bitsgewijze verliezen zoals binaire kruisentropie zijn surrogaten voor nauwkeurigheid per bit.
- Lijstgewijze, contrastieve verliezen over de kandidaatverzameling zijn surrogaten voor de hit-rate.

De regret-grenzen die zij afleiden hangen af van de *similariteitsband* van de kandidaatverzameling: het verschil tussen de kleinste en grootste paarsgewijze gelijkenis. Hoe breder die band en hoe groter de onzekerheid, hoe groter het verlies wanneer op het verkeerde doel wordt gedecodeerd.

Op Enveda-180, met PubChem-kandidaten van gelijke massa (±10 ppm, maximaal 256), steeg HR@1 bij de overstap van binaire kruisentropie naar een contrastief verlies op de fingerprint:
- voor een MLP van 35,4 naar 44,2;
- voor een transformer van 53,0 naar 63,1.

Een voorgetrainde DreaMS-backbone gaf geen consistente winst boven een transformer die vanaf nul is getraind.

**Relevantie voor dit project.** FPNet v7 (hoofdstuk 43) traint met binaire kruisentropie en scoort met een probability-Tanimoto. FPNet v8 (hoofdstuk 119) trainde langer met hetzelfde doel. De doel-mismatch was dus nooit getoetst; §5.3 doet dat.

### 2.3 Piekrepresentatie en paarsgewijze massaverschillen

CAS9 representeert elke piek met Fourierkenmerken van de m/z en van het neutrale verlies ten opzichte van de precursor, en voegt een **attention bias op paarsgewijze massaverschillen** toe. Geen van beide technieken is nieuw:
- Fourier- of sinusoïdale kenmerken voor m/z zijn standaard sinds PointNovo (Qiao e.a. 2021) en Casanovo (Yilmaz e.a. 2022). Een vergelijking met gediscretiseerde tokens laat zien dat ze de volle massaprecisie behouden (arXiv 2207.02980).
- De bias komt uit de peptidesequencing. Lapin e.a. (J. Proteome Res. 2025) rapporteren +12,7% precisie bij volledige dekking door een geleerde bias uit de m/z-verschillen van alle piekparen.
- DreaMS gebruikt een Graphormer-achtige bias die over heads en blokken wordt gedeeld. MS-JEPA (arXiv 2610.37979) leert er één per head.

Hoofdstuk 121 formuleerde het al: de vernieuwing van CAS9 zit in de *toetsbare combinatie*. De afzonderlijke bouwstenen zijn bekend.

### 2.4 Voortraining, transfer learning en het bevriezen van lagen

Er zijn drie bevindingen die voor CAS9 tellen:

1. **Zelfgesuperviseerde voortraining van de spectrumkant levert weinig op wanneer er gepaarde data is.**
   - De Waele e.a. vonden geen consistente winst van DreaMS boven een model vanaf nul.
   - In *Separability is not alignability* (arXiv 2610.37979) maakte end-to-end training met een bevroren molecuulkant de voortraining van de spectrumkant vrijwel overbodig.
   - Onze eigen DreaMS-B (116M, vier bevroren lagen, Bruker-augmentatie) haalde op 4.947 blinde identiteiten een isomeer-MRR van 0,468 tegen 0,737 voor v7 (hoofdstuk 119, §6.5).
   - Daarom krijgt GeMS (tientallen miljoenen ongelabelde spectra) in de CAS9-roadmap een lage prioriteit.
2. **Eerst de kop trainen en daarna voorzichtig het geheel (LP-FT) beschermt de kenmerken buiten de verdeling.**
   - Kumar e.a. (ICLR 2022) tonen dat volledig fijnstemmen de voorgetrainde kenmerken vervormt. Op tien verschuivingsdatasets kostte dat gemiddeld 7% nauwkeurigheid buiten de verdeling.
   - Eerst een lineaire kop trainen op een bevroren romp, en daarna het geheel, verandert de kenmerken 10 tot 100 keer minder.
   - SpecBridge vond hetzelfde patroon bij gedeeltelijk ontdooien: alleen de laatste twee blokken ontdooien gaf 36,6, tegen 31,3 volledig bevroren en 33,6 bij de laatste vier.
3. **Gewichten middelen maakt robuuster.**
   - WiSE-FT interpoleert tussen het basismodel en de fijngestemde gewichten.
   - Model soups (Wortsman e.a. 2022) middelen de gewichten van meerdere fijngestemde modellen.
   - Beide verbeteren de prestatie buiten de verdeling zonder extra inferentiekosten.

In dit project zijn LP-FT en WiSE-FT toegepast op FPNet (§5.3). Het ontdooien van alleen de laatste blokken staat open als instrumentadaptatie voor CAS9 (§7).

### 2.5 Mixtures of experts en mixtures of models

Sparse mixtures of experts (Shazeer e.a. 2017; Switch Transformer, Fedus e.a. 2022) vergroten de capaciteit zonder evenredig meer rekenwerk. Voor MS/MS-retrieval vonden we geen literatuur met experts per instrument. Het knelpunt hier is bovendien niet de capaciteit maar het aantal identiteiten, ongeveer 270.000. De CAS9-schaalproef laat dat zien: 30M > 100M > 300M na drie epochs, en 100M divergeerde (§3.4).

Een **mixture of models** is wel relevant. Een gating-netwerk dat per query bepaalt welke scorebron wordt vertrouwd, is in feite een geleerde rangschikker over:
- de scores per model;
- querykenmerken: instrument, adduct, botsingsenergie en de gelijkenis met de dichtstbijzijnde trainingsbuur.

Dat is de lijn van hoofdstuk 52 en van de LambdaRank-varianten in §5. De les van §5.2 is dat zo'n gating-model alleen helpt als het traint op queries uit het doeldomein.

### 2.6 Evaluatie: kandidaat-priors en de controle met verwisseld spectrum

Twee artikelen uit 2026 vormen de methodologische kern van dit hoofdstuk:
- **De MassSpecGym-v1.5-audit** (arXiv 2611.28096). Een systeem zonder spectrum haalt al 7,9% R@1, tegen 0,4% bij willekeurige rangschikking. Met een nulspectrum valt het eindsysteem terug naar 2,8%. In de tweede trap kwam de grootste winst uit een LambdaRank-boom over scorekenmerken (R@1 21,0 → 26,8); kenmerken over massa-haalbaarheid voegden +2,5 toe. De auteurs gebruiken een nul-geïnitialiseerde residu-uitvoer en een schadegrens.
- ***Separability is not alignability*** (arXiv 2610.37979). Training met kandidaatnegatieven geeft ook **zonder spectrum** al een winst van 0,12 tot 0,14. Dat is minstens de helft van de totale winst. Gesimuleerde gepaarde spectra gaven de grootste echte winst.

Hieruit volgt de **controle met verwisseld spectrum** die in dit project voor elk model verplicht is geworden. Het spectrum van een query wordt vervangen door dat van een ander molecuul met dezelfde formule of de dichtstbijzijnde massa, terwijl kandidaten en waarheid gelijk blijven. Blijft meer dan de helft van de winst dan bestaan, dan is die winst een prior en geen spectrale informatie.

### 2.7 Naaste buren en de grens van geleerde modellen

Khoo (preprint 2026, arXiv 2610.02249) laat zien dat naaste-buurmethoden op scaffold-splits sterk zijn. Een regel die pieken met subformules annoteert en daarna buren middelt, haalt op MassSpecGym-scaffold een Jaccard van 0,381. Dat ondersteunt de analoog-steun van M8 (hoofdstuk 120, §4). Het betekent ook dat een geleerde encoder bewijs moet leveren *boven* een sterke burenbaseline, niet alleen boven een zwak fingerprintmodel.

### 2.8 Taalmodellen

Taalmodellen zonder specialistische tools generaliseren slecht in MS/MS-structuuropheldering (arXiv 2611.03308). Ons eigen S8B (Qwen3-8B met LoRA) haalde 0 van de 300 exacte treffers, met 0,5% massaconsistentie (hoofdstuk 119, §8.1).

## 3. CAS9-methodiek

### 3.1 Architectuur

CAS9 is een dual-encoder.

**De spectrumtoren** krijgt per spectrum maximaal 64 pieken $(m_i, v_i)$, de precursormassa $p$ en een metavector $x$ met precursor, polariteit, botsingsenergie en adduct.

1. Elke piek wordt een token:
$$h_i^{(0)} = W_p\,[\sin(\omega m_i), \cos(\omega m_i), \sin(\omega \ell_i), \cos(\omega \ell_i), v_i, \log(1+100v_i), m_i/1000, \ell_i/1000],$$
met $\ell_i = p - m_i$ het neutrale verlies en $\omega$ een log-verdeelde reeks van 32 frequenties.
2. Daar komen een metatoken $W_x x$ en een CLS-token bij.
3. Een pre-LN transformer (30M-configuratie: $d=512$, 8 lagen, 8 heads) krijgt per head een additieve bias
$$b_{ij}^{(h)} = \mathrm{MLP}^{(h)}\big(\phi(|m_i - m_j|)\big),$$
met $\phi$ Fourierkenmerken van het massaverschil (16 frequenties). De bias wordt over de lagen gedeeld.
4. De CLS-uitvoer wordt geprojecteerd naar een eenheidsvector $z_s \in \mathbb{R}^{512}$.
5. Een hulpkop voorspelt de Morgan-vingerafdruk (r2, 4.096 bits).

**De molecuultoren** is een residu-MLP (breedte 1.024, twee blokken) over een vector van 6.323 kenmerken:
- Morgan r2 (4.096 bits);
- Morgan r3 (2.048 bits);
- MACCS (167 bits);
- twaalf geschaalde descriptoren.

Ook deze toren eindigt in een eenheidsvector $z_m$.

De 30M-configuratie telt **46,75 miljoen** parameters, waarvan 35,01 miljoen in de spectrumtoren.

### 3.2 Leerdoelen

Het totale verlies is
$$\mathcal{L} = \mathcal{L}_{\mathrm{NCE}} + 0{,}30\,\mathcal{L}_{\mathrm{JEPA}} + 0{,}5\,\mathcal{L}_{\mathrm{FP}}.$$

- $\mathcal{L}_{\mathrm{NCE}}$ is de kruisentropie van spectrum naar molecuul over de batch (InfoNCE, Van den Oord e.a. 2018).
- $\mathcal{L}_{\mathrm{JEPA}} = 1 - \cos\big(g(z_m, x),\ \mathrm{sg}(z_s)\big)$ voorspelt de spectruminbedding uit molecuul en meetcondities (naar I-JEPA, Assran e.a. 2023). Hier staat $\mathrm{sg}$ voor stop-gradient.
- $\mathcal{L}_{\mathrm{FP}}$ is de binaire kruisentropie van de vingerafdrukkop.

**Batches.** Ongeveer 45% van elke batch bestaat uit microclusters van spectra met **dezelfde brutoformule**: moeilijke isomeernegatieven. De rest is uniform getrokken.

**Instrument.** timsTOF-spectra wegen drie keer zo zwaar. Bruker-augmentatie (kans 0,5) bootst de piekruis en de intensiteitsverdeling van het testinstrument na.

**Optimalisatie.** AdamW (lr $3\cdot10^{-4}$, weight decay 0,05, $\beta = (0{,}9;\ 0{,}98)$), 1.000 opwarmstappen en cosinusverval tot 5%.

### 3.3 Splitsing

De splitsing gebeurt op identiteit, via een hash van InChIKey-14:
- het fpval-cohort (residu 0 tot en met 2 van 100) wordt nooit getraind;
- residu 0 dient voor de epochselectie (dev_sel);
- residu 1 en 2 vormen de blinde set van 4.947 identiteiten;
- de 3.110 identiteiten van FRESHDEV en NP-DEV zijn volledig uitgesloten.

Deze splitsing is identiteit-disjunct maar niet scaffold-disjunct. Hoofdstuk 121, §3 beschrijft de V2-splitsing op familie.

### 3.4 Schaal en trainingsduur

| Configuratie | dev_sel | Blind TriModal Δ tegen vergrendeld | Opmerking |
|---|---:|---:|---|
| 30M, 3 epochs | 0,667 | +0,0049 (puntpoort net gemist) | hoofdstuk 121 |
| 100M, 3 epochs | 0,644 | – | groter is slechter |
| 300M, 3 epochs | 0,468 | – | idem |
| **30M, 8 epochs** | 0,605 → **0,687** (plateau vanaf epoch 5) | **+0,0125** (lo90 +0,009) | poort gehaald |
| 100M, 6 epochs | 0,33 → 0,27 | −0,045 | gedivergeerd bij lr $2\cdot10^{-4}$ |

Bij 8 epochs liep het gat tussen train en dev op van 13,6% naar 19,1%. Solo haalt CAS9 0,8085 tegen 0,760 voor de vergrendelde BiEnc. In de timsTOF-laag is de Δ +0,0129, op nieuwe skeletten (1.723 identiteiten) +0,0165.

**Conclusie: de lengte van de training is de hefboom, niet de grootte.** Groter wordt pas zinvol met stabiliserende maatregelen: een lagere leersnelheid, langere opwarming, leersnelheden die per laag afnemen, en de bias in fp32.

## 4. De toetsladder

De ervaring met V26f (hoofdstuk 120, §6) dwong tot een striktere bewijsvolgorde. Pad57 won in de blinde isomeertoets ruim, maar verloor op het leaderboard. Elk model doorloopt daarom vanaf nu zes treden. Elke trede heeft een vooraf vastgelegde poort, en een model dat een trede niet haalt, gaat niet door.

```mermaid
flowchart TD
  T1[T1 blinde isomeertoets<br/>kandidaten met dezelfde formule uit de catalogus] --> T2[T2 controle met verwisseld spectrum<br/>blijft minder dan 50% van de winst?]
  T2 --> T3[T3 PubChem-pools<br/>L350-F top-300, FRESHDEV / NP-DEV / BLIND]
  T3 --> T4[T4 overdracht<br/>combinatie geleerd op BLIND, toegepast op FRESHDEV en NP-DEV]
  T4 --> T5[T5 meervoudig toetsen meegewogen<br/>hoofdstuk 67 en 94]
  T5 --> T6[T6 gelabelde LB-probe<br/>de enige bevestigende toets]
```

**Definities.**
- **T1.** MRR@25 over maximaal drie spectra per identiteit. De kandidaten zijn alle catalogusidentiteiten met dezelfde brutoformule. Gepaarde bootstrap, poort Δ ≥ +0,005 met lo90 > 0.
- **T2.** Hetzelfde, maar elk spectrum wordt vervangen door dat van een andere identiteit met dezelfde formule. Daarbij heeft dezelfde precursormassa (binnen 0,02 Da) voorrang, en daarna hetzelfde instrument.
- **T3.** De PubChem-rijen van de L350-F-voorselectie, top-300, voor FRESHDEV (297 queries), NP-DEV (324) en BLIND (2.000). MRR@25 telt alle queries mee in de noemer. Vergelijkingsbasis is RAW: de FPNet-v7 probability-Tanimoto.
- **T4.** De combinatie wordt *alleen* op BLIND geschat en ongewijzigd toegepast op de NP-sets.
- **T5.** De interpretatie houdt rekening met het aantal varianten dat op dezelfde queries is bekeken.
- **T6.** Een inzending met een vooraf vastgelegd venster.

## 5. Resultaten

### 5.1 CAS9 op T1 en T2: de winst is spectraal

Met een echt spectrum is de Δ tegen de vergrendelde TriModal **+0,0126** (lo90 +0,009). Met een verwisseld spectrum zakken beide modellen naar ongeveer 0,17 en wordt de Δ −0,0002. Daarvan blijft −2% over, dus de winst is spectraal.

De hypothese dat de blinde isomeertoets wordt opgeblazen door priors aan de molecuulkant is daarmee **weerlegd**, en verklaart V26f niet.

### 5.2 CAS9 op T3 en T4: een spectraal signaal dat een rangschikker maskeert

| Arm | FRESHDEV | NP-DEV | BLIND |
|---|---:|---:|---:|
| RAW (FPNet v7) | 0,308 | 0,287 | 0,370 |
| CAS9 alleen | 0,228 | 0,239 | **0,401** |
| LambdaRank binnen de set: met CAS9 − zonder CAS9 | +0,013 (n.s.) | +0,058 | +0,114 |
| Overdracht (bomen getraind op BLIND): met CAS9 − RAW | −0,007 | −0,003 | – |
| Overdracht, residu op z(RAW): met CAS9 − RAW | +0,002 | +0,012 | – |
| Overdracht, residu: met CAS9 − zonder CAS9 | **+0,028** (lo90 +0,003) | **+0,028** (lo90 +0,003) | – |
| **Eén geleerd gewicht:** z(RAW) + z(CAS9), w = 1 gekozen op BLIND | **+0,020** (lo90 +0,002) | **+0,020** (lo90 +0,002) | +0,064 (in-sample: w gekozen op BLIND) |
| Idem, verwisseld spectrum | −0,035 | −0,053 | – |

**Wat de tabel laat zien:**
- **CAS9 voegt een spectraal signaal toe.** Bij overdracht wint het model met CAS9 +0,028 van hetzelfde model zonder CAS9, en met een verwisseld spectrum verdwijnt die winst.
- **Rangschikkers van bomen verliezen zelf.** Getraind op BLIND verliezen ze op de NP-sets 0,02 tot 0,03 tegenover RAW. Dat gebeurt ook als residu op z(RAW) en met ties gebroken op RAW. Ze leren correcties die alleen in het domein van BLIND kloppen.
- **Het minimale model werkt.** Eén gewicht zonder capaciteit voor domeinspecifieke correcties haalt de poort op beide NP-sets, en de winst stijgt op beide sets gestaag met w.

### 5.3 Vergelijkingsmethode: FPNet listwise fijngestemd

Om de doel-mismatch (§2.2) te toetsen is FPNet v7 fijngestemd met het lijstgewijze Fp-Cos-doel:
- negatieven: maximaal 127 PubChem-kandidaten van gelijke massa uit de eigen index D1;
- eerst de kop, daarna het geheel (LP-FT);
- WiSE-FT-interpolatie met v7, en een raster voor τ.

De selectie gebeurde op een interne split van trainidentiteiten.

| Variant | Interne validatie | BLIND | FRESHDEV | NP-DEV | Controle |
|---|---:|---:|---:|---:|---|
| v1: willekeurige negatieven, τ 1/256 | 0,822 → 0,918 | **+0,154** | +0,022 | +0,021 | NP-winst blijft volledig staan met verwisseld spectrum, dus een prior |
| v2: negatieven met de hoogste documentatieprior | 0,794 → 0,916 | **+0,109** | +0,003 | −0,004 | prior weg, NP-winst weg |

Het doel werkt dus, en dat bevestigt §2.2 in het eigen trainingsdomein: +0,11 tot +0,15 spectrale winst op BLIND. Op de NP-sets is spectrale winst niet aantoonbaar; de bovengrens is ongeveer +0,02. Met willekeurige negatieven leert het model vooral het verschil tussen "echt" en "willekeurig PubChem". Dat is precies de prior die *Separability is not alignability* beschrijft, en de productiepijplijn heeft die al via de documentatieprior.

## 6. Wat de ontwikkelsets meten

### 6.1 Structurele nieuwheid verklaart het gat niet

Een voor de hand liggende verklaring voor "sterk op BLIND, zwak op de NP-sets" is structurele nieuwheid. Die is getoetst: per query de hoogste Tanimoto van de waarheid met de trainingsidentiteiten.

- **De NP-sets lijken juist méér op de training.** De mediaan is 0,692 voor FRESHDEV en 0,757 voor NP-DEV, tegen 0,655 voor BLIND.
- **Binnen BLIND is de CAS9-winst vlak over de gelijkenisbanden:** +0,068, +0,066 en +0,059 voor 0,4–0,6, 0,6–0,8 en ≥ 0,8.
- **CAS9 alleen is op BLIND het sterkst bij lage gelijkenis** (+0,060). Het generaliseert dus beter dan FPNet naar structuren zonder naaste trainingsbuur.

De nieuwheidshypothese is weerlegd.

### 6.2 Het instrument verklaart het verschil tussen BLIND en de NP-sets, maar niet de overdracht naar het klassement

| Set | Aandeel timsTOF | z(RAW)+z(CAS9) − RAW (BLIND: in-sample, w gekozen op BLIND) | CAS9 alleen − RAW |
|---|---:|---:|---:|
| BLIND, timsTOF | 100% (n = 1.340) | **+0,074** | **+0,047** |
| BLIND, overige instrumenten | 0% (n = 648) | +0,046 | −0,002 |
| FRESHDEV | **0%** | +0,020 | −0,082 |
| NP-DEV | **0,3%** | +0,020 | −0,049 |

FRESHDEV en NP-DEV komen uit GNPS, MoNA, MassBank, RIKEN en MS-DIAL, dus Orbitrap- en QTOF-spectra. De test bestaat uit Bruker timsTOF. Daaruit volgen drie dingen:

1. **De ontwikkelsets voorspellen het leaderboard via kalibratie, niet via overeenkomst in domein.** De verhouding $\Delta LB \approx t\cdot\Delta DEV$ (hoofdstuk 115, 119 en 120) is empirisch vastgesteld voor wijzigingen die vooral de chemie raken. Voor wijzigingen die het instrument raken is $t$ niet gekalibreerd. Geen hoofdstuk mag FRESHDEV of NP-DEV omschrijven als "Enveda-NP op timsTOF".
2. **Op BLIND is het voordeel van CAS9 het grootst bij timsTOF,** zoals het ontwerp beoogde. De NP-sets kunnen dat deel niet laten zien.
3. **Dit verklaart het verschil tussen BLIND en de NP-sets, maar bewijst geen overdracht naar het klassement.** V26f is het tegenvoorbeeld. Pad57 won +0,093 op de blinde isomeerset van 4.947 identiteiten, waarvan er 3.547 (ongeveer 72%) timsTOF-spectra hebben, en verloor toch 0,014 op het timsTOF-klassement. Een sterke winst op held-out timsTOF-identiteiten uit enveda-180 is dus ook niet LB-voorspellend. Mogelijke oorzaken: identiteiten uit dezelfde bibliotheek tegenover een verborgen testselectie, de kandidaatverdeling, en de fusie.
4. **Geen enkele ontwikkelset is bevestigend.** FRESHDEV en NP-DEV dekken NP-chemie en de LB-kalibratie, maar geen timsTOF. BLIND-timsTOF dekt het instrument alleen *nominaal*; V26f laat zien dat ook die as het klassement niet voorspelt. Het leaderboard is daarom de enige bevestigende toets.

### 6.3 Meervoudig toetsen

De eenvoudige combinatie is de vierde CAS9-variant op dezelfde 297 en 324 queries, na de rangschikker binnen de set, de overdracht en het residu. Het gekozen gewicht ligt bovendien op de rand van het raster. Na correctie voor vier varianten (hoofdstuk 67 en 94) is een ondergrens van +0,002 zwak bewijs. De poolresultaten rechtvaardigen een **gelabelde LB-probe** (T6), geen promotie. De verwachte LB-winst bij $t$ = 0,4–0,6 is +0,008 tot +0,012. Dat getal is onzeker, omdat $t$ voor instrumentwijzigingen niet gekalibreerd is (§6.2). V26f laat bovendien zien dat zo'n verwachting kan omslaan in verlies. Een probe moet daarom een venster hebben dat verlies toelaat, en is diagnostisch, geen promotie.

## 7. Kennisgaten en vervolgonderzoek

| Kennisgat | Waarom het telt | Volgende meting |
|---|---|---|
| Er is geen ontwikkelset met NP-chemie én timsTOF | geen enkele interne toets is voor CAS9 bevestigend | een timsTOF-NP-cohort samenstellen uit de fpval-identiteiten van enveda-180 met NP-kenmerken (classifier of NPClassifier), en de LB-kalibratie $t$ daarop opnieuw schatten |
| De LB-kalibratie voor instrumentwijzigingen | $t$ komt uit chemiewijzigingen | elke LB-probe registreren met de Δ op BLIND-timsTOF én op FRESHDEV/NP-DEV |
| Waarom rangschikkers van bomen slecht overdragen | gating-modellen zijn de natuurlijke "mixture of models" | trainen op NP-achtige queries; monotone beperkingen; schadegrens (§2.6) |
| Stabiel opschalen voorbij 30M | 100M divergeerde | lr $\le 1\cdot10^{-4}$, opwarming van 5.000 stappen, leersnelheid per laag, bias in fp32 |
| Instrumentadaptatie | het CAS9-voordeel is timsTOF-specifiek | alleen de laatste twee blokken ontdooien en de kop trainen op timsTOF/Bruker (§2.4); WiSE-FT en soups |
| Gesimuleerde NP-spectra | de grootste echte winst in de literatuur (§2.6) | ICEBERG met NIST-vrije gewichten, en ISDB na de herkomstcontrole van CFM-ID |
| Kenmerken over massa-haalbaarheid | chemisch, niet geleerd, dus waarschijnlijk minder domeinafhankelijk | subformule- en verliesdekking per kandidaat als kenmerk (§2.6, §2.7) |

### 7.1 Implementatiepariteit: het fast path van PyTorch (30-11)

Bij het bouwen van de kenmerkleverancier voor R3 bleek dat CAS9 op de CPU andere scores gaf dan in het trainingspad. Na uitsluiting van alle andere oorzaken (identieke klassen, checkpoint, molecuulvectoren en uitlijning; precisie maakt niet uit) bleek de oorzaak het **MHA-fast path van PyTorch 2.6**.

Dat pad wordt bij CPU-inferentie zonder CUDA-autocast genomen en verwerkt de float-attention-bias per head van CAS9 (§3.1) verkeerd. CAS9 alleen haalde daardoor op 300 BLIND-queries een pool-MRR van 0,109, tegen 0,476 in het trainingspad. Met het fast path uit is de overeenkomst bijna perfect (Spearman 0,99997).

**Gevolg voor de V28-lijn.** Die zette CAS9 via dit pad in, dus de negatieve V28-toets zegt niets over CAS9. Alle poolresultaten van §5 zijn wel met het juiste pad gemaakt.

**Methodologische les.** Elk inferentiepad, of het nu een notebook is of kenmerken voor een rangschikker, krijgt een **pariteitspoort** tegen het trainingspad: rangcorrelatie ≥ 0,999 op een vaste set queries, vóórdat er resultaten mee worden gemeten. Dat hoort als trede T0 vóór de toetsladder van §4.

## 8. Aansluiting op de andere hoofdstukken

- **Hoofdstuk 40 en 81.** De literatuur van §2 vult de vierde lijn aan (contrastieve gezamenlijke ruimtes) en de evaluatievalkuilen van 2026. Hoofdstuk 40 verwijst hiernaar.
- **Hoofdstuk 43 en 119.** FPNet en DreaMS-B zijn de vergelijkingsmodellen. §5.3 toetst het trainingsdoel van FPNet, en §2.4 plaatst de uitkomst van DreaMS-B.
- **Hoofdstuk 52 en 108.** De geleerde rangschikker is de natuurlijke vorm van een mixture of models. §5.2 laat zien waar die bij overdracht faalt.
- **Hoofdstuk 61.** §6 levert het eerste gemeten geval van domeinverschuiving in dit project. Hoofdstuk 61 is daarmee aangevuld.
- **Hoofdstuk 67, 78 en 94.** §6.3 past het evidencebudget en de selectiebias toe op de CAS9-varianten.
- **Hoofdstuk 120.** De uitkomst van V26f (0,367) was de aanleiding voor de toetsladder. Hoofdstuk 120, §6 beschrijft die uitkomst.
- **Hoofdstuk 121 en 122.** Hoofdstuk 121 beschrijft de eerste meting en de splitsing op familie; hoofdstuk 122 het datacontract. Dit hoofdstuk levert de gemeten stand die het scenario in hoofdstuk 122 nodig had.
- **Hoofdstuk 99.** De kennisgaten van §7 staan daar als onderzoeksvragen.

## Literatuur bij dit hoofdstuk

Preprints zijn gemarkeerd. Van een preprint worden alleen de richtingen en de eigen ablaties gebruikt.

- Assran M, et al. Self-supervised learning from images with a joint-embedding predictive architecture (I-JEPA). *CVPR* 2023.
- Bushuiev R, et al. MassSpecGym: a benchmark for the discovery and identification of molecules. *NeurIPS Datasets and Benchmarks* 2024.
- Bushuiev R, et al. Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS. *Nature Biotechnology* 2025.
- CSU-MS2: contrastieve spectrum–structuur-retrieval met grote gesimuleerde corpora. *Analytical Chemistry* 2025. doi:10.1021/acs.analchem.5c01594.
- De Waele G, Wydmuch M, Dembczyński K, Kotłowski W, Waegeman W. On objective mismatch in molecular retrieval from tandem mass spectrometry. *NeurIPS* 2026. arXiv:2602.16507.
- Fedus W, Zoph B, Shazeer N. Switch Transformers: scaling to trillion parameter models with simple and efficient sparsity. *JMLR* 2022.
- Goldman S, et al. Annotating metabolite mass spectra with domain-inspired chemical formula transformers (MIST). *Nature Machine Intelligence* 2023.
- Kalia et al. JESTR: Joint Embedding Space Technique for Ranking candidate molecules. arXiv:2411.14464 (*preprint*).
- Khoo LMS. Nearest-neighbour baselines for fingerprint prediction from MS/MS spectra under different assumptions. arXiv:2610.02249 (*preprint*, 2026).
- Kumar A, Raghunathan A, Jones R, Ma T, Liang P. Fine-tuning can distort pretrained features and underperform out-of-distribution. *ICLR* 2022.
- Lapin J, et al. Pairwise attention: leveraging mass differences to enhance de novo sequencing of mass spectra. *Journal of Proteome Research* 2025.
- *MassSpecGym in the Wild: uncovering and correcting evaluation pitfalls in AI-driven molecule discovery.* *ICML* 2026. arXiv:2606.19624.
- MSAlign: aligning molecule and mass spectra foundation models for metabolite identification. arXiv:2605.19752 (*preprint*, 2026).
- Qiao R, et al. Computationally instrument-resolution-independent de novo peptide sequencing for high-resolution devices (PointNovo). *Nature Machine Intelligence* 2021.
- *Separability is not alignability: representations for spectrum-to-molecule retrieval* (MS-JEPA). arXiv:2610.37979 (*preprint*, 2026).
- Shazeer N, et al. Outrageously large neural networks: the sparsely-gated mixture-of-experts layer. *ICLR* 2017.
- SpecBridge: bridging mass spectrometry and molecular representations via cross-modal alignment. arXiv:2601.17204 (*preprint*, 2026; alleen de richtingen uit de ablaties gebruikt).
- *Auditing two-stage MS/MS molecular retrieval on MassSpecGym v1.5: reranking gains, candidate priors and spectrum dependence.* arXiv:2611.28096 (*preprint*, 2026).
- *LLMs depend on specialist tools for out-of-distribution generalization in MS/MS structural elucidation.* arXiv:2611.03308 (*preprint*, 2026).
- *Contrastive domain generalization for cross-instrument molecular identification.* arXiv:2602.00547 (*preprint*; alleen het abstract gelezen).
- van den Oord A, Li Y, Vinyals O. Representation learning with contrastive predictive coding. arXiv:1807.03748, 2018.
- Wortsman M, et al. Model soups: averaging weights of multiple fine-tuned models improves accuracy without increasing inference time. *ICML* 2022.
- Wortsman M, et al. Robust fine-tuning of zero-shot models (WiSE-FT). *CVPR* 2022.
- Yilmaz M, Fondrie WE, Bittremieux W, Oh S, Noble WS. De novo mass spectrometry peptide sequencing with a transformer model (Casanovo). *ICML* 2022.
- Sinusoïdale tegenover gediscretiseerde m/z-codering in transformers. arXiv:2207.02980.

**Projectbronnen.**
- `docs/AUDIT_2026-11-19.rst`, de items van 29 en 30 november: CAS9 8 epochs, de spectrumcontrole, #1b–#1d, LW v1 en v2, de diagnoses voor nieuwheid en instrument.
- `docs/ONDERZOEK_METHODIEK_MODELLEN_2026-11-29.md`.
- `docs/CAS9_ROADMAP_2026-11-29.md`.
- Op node2: `runs/L350F/{cas9_pool_test*,lwft*_pool_test,novelty_diagnostic,instrument_diagnostic}.json` en `runs/cas9_30M_ctl_ep8/out/cas9_spectrum_control.json`.

## Aanvulling 5 december 2026 — afsluiting CPU-pariteitsaudit (#10)

De in dit hoofdstuk genoemde BLIND-diagnoses en de 37-query-smoke via de getroffen CPU-overlay zijn historisch gerapporteerde resultaten en geen geldig CAS9-kwaliteitsbewijs. De onafhankelijke exact-ep8-controle bevat 40 queries/5.688 rijen: mediane Spearman 0,999968709 over 39 informatieve queries, maximale absolute afwijking 0,001763821 en dezelfde rang 1 in alle 40 queries. De oorspronkelijke gate van 0,99 is gehaald. Dit is numerieke compatibiliteit, geen nieuwe MRR-meting of trainingsuitsluitingsbewijs.

De volledige broninventaris, checkpoint-/invoerhashes, PyTorch- en autocastcontext, historische correcties en de nieuwe afgeschermde CPU-ingang staan in [de afsluitaudit van issue #10](../../issue10/README.md). De oude R3-pariteitsuitzondering blijft ongeschikt als algemene CAS9-vrijgave. Alle oude CAS9-experimentroutes staan in het archief; actieve herintroductie wordt door een afzonderlijke CI-controle tegengehouden totdat de caller aantoonbaar de gecontroleerde ingang gebruikt. Officiële scores blijven ongewijzigd.
