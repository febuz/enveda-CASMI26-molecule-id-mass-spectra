# CASPER 1BN — opzet van het algemene verslag

*Het formele fundament (wiskundig model, canoniek datamodel `casmi-dm`, statistiek van
de evaluatie, architectuur) staat in `CASPER_1BN_technische_paper.md`; dit document is
het verhalende deel.*

*Status: skelet, 15 december 2026. Dit vervangt de opzet "verslag van onze oplossing"
door een vakverslag over de beste logica van CASMI 2026, met bronvermelding, gericht
op een CASPER-architectuur van ongeveer een miljard parameters.*

## Waarom deze omzetting

De monografie v77 beschrijft wat wij hebben gebouwd. Dat is de verkeerde eenheid van
analyse. Onze voorlopige privéplaats was 4.832 van 7.425 (0,340; de uitslag staat nog als
*Preliminary*), tegen plaats 2.148 publiek (0,531); de winnende logica is grotendeels
niet van ons. Een verslag dat iets waard is voor commercialisatie beschrijft de beste
beschikbare logica en zegt er eerlijk bij van wie zij is.

Leidend beginsel: **ere wie ere toekomt.** Elke methodische uitspraak krijgt een
auteur en een vindplaats. Waar wij iets zelf hebben gemeten, staat dat als eigen
meting; waar wij iets overnemen, staat de bron. Waar wij ons hebben vergist, staat dat.

## Deel I — Wat de wedstrijd werkelijk mat

De publieke ranglijst besloeg ongeveer 125 moleculen. Eén molecuul dat op rang 1
verschuift, verandert de publieke score met ongeveer 0,008. Daartegenover stonden
ruim 7.400 teams met meer dan 262.000 inzendingen (wuliaokaola, 2e plaats). Een
publieke score is onder die verhouding geen meting maar een loterij met geheugen:
wie er honderden keren op selecteert, selecteert ruis.

## Deel II — De convergente bevinding

Vier teams, onafhankelijk van elkaar, met dezelfde uitkomst:

| Bron | Plaats | Lokale CV ↔ privé | Publiek ↔ privé | Vindplaats |
|---|---|---|---|---|
| bamps53 | 3 | sprong van 12 plaatsen door validatie, niet modelaantal | — | writeup 768212 |
| tanakaai24 | 63 | Spearman **+0,962** | Spearman **−0,572** | writeup 768115 |
| dit team | 4.832 (voorlopig) | Pearson **+0,944** (set V, n=5) | **−0,36** (n=5) | eigen meting, 15-12 |
| wuliaokaola | 2 | e2e-alleen 0,46–0,49 privé | elke fusie met de publieke stack 0,36–0,45 | writeup 768161 |

**Dit is de centrale les van CASMI 2026.** Een lekvrije eigen validatieset voorspelt
het verborgen deel; de publieke ranglijst voorspelt het niet en werkt in meerdere
gevallen averechts.

De vier gevallen splitsen zuiver in twee paren, en dat is het eigenlijke bewijs:

- **Wie de publieke score negeerde, won.** bamps53 koos op CV en externe sets;
  wuliaokaola liet bewust hun hoogste publieke score (0,569) vallen. Zij eindigden
  3e en 2e. chronoscop (18e) formuleert de regel het scherpst: *de publieke ranglijst
  alleen als veto, nooit als selectiecriterium.*
- **Wie de publieke score liet meewegen bij de eindkeuze, verloor plaatsen.**
  tanakaai24 schrijft letterlijk: "We let H's public score talk us out of our best
  entry" (0,418 geworden 0,411). Wij deden hetzelfde. machalx (6e) koos S119 met
  0,455 terwijl zijn eerdere S109 privé 0,483 haalde.

Het verschil zit niet in de modellen maar in het selectiecriterium.

Een vijfde team bevestigt het patroon zonder getallen: japanopendatalab (119e, publiek
452e naar privé 119e) meldt dat een strikt herkomstgefilterde variant hun hoogste-publieke
gemengde variant privé versloeg [B: topic 768230]. Voor de kwantitatieve vergelijking van
de publiek-privé-val over vier teams, zie technische paper §5.5.

**Nagerekend (15-12, eigen berekening uit hun openbare tabellen).** tanakaai24
publiceerde `ranks.csv` en `methods.csv` (790 moleculen, 16 inzendingen). Uit die
tabellen volgt Spearman lokaal↔privé **+0,962** en publiek↔privé **−0,572**, exact
hun claim. Ook lokaal↔publiek is negatief (−0,494): de publieke score meet iets
anders dan de lokale. Beperkingen: dit controleert de statistiek, niet dat de 790
moleculen lekvrij zijn; de zestien varianten zijn aan elkaar verwant; en de set is
zelf geïtereerd (zij noemen de uitkomst retrospectief). Een kruistoets tegen onze set V
vraagt dat onze pijplijn op hun spectra draait en is nog niet gedaan.

## Deel III — De ideale logica, met bronvermelding

### III.1 Wat de winnaar wegliet (MarvinTMB, 1e, 0,509 — writeup 768119)

Van plaats 2452 publiek naar plaats 1 privé. Zijn oplossing bevat **geen**
library-cosine shields, **geen** rank-1 locks of swap-marges, **geen** ppm-herordening,
**geen** regels op trainingsset-lidmaatschap, **geen** NP-likeness-overrides en
**geen** populariteitsterm bij het rangschikken. Code onder MIT, reproductiebasis
tag `v13-winning-submission`, commit `4f4a5b34e81a42bb91c2193a0ee28ab0bb33bdbb`.

Dat de winnaar deze technieken wegliet is een feit uit zijn write-up. Dat zij de reden
van zijn resultaat zijn, is **onze interpretatie** en niet door hem geclaimd; hij noemt
als vermoeden over de concurrentie het stapelen van honderden marginale wijzigingen,
geselecteerd op publieke score. De technische paper (`CASPER_1BN_technische_paper.md`,
§6) onderbouwt een voorzichtiger uitspraak: vergrendelingen en marges zijn niet
per se fout, maar hun parameters zijn niet te schatten uit 124 publieke moleculen.
**Wij gebruikten er minstens twee**
(populariteitsweging in Safe-PopW, rang-1-vergrendeling in de zoo-ranker). Zie deel IV.

### III.2 Validatie als eerste klasse (bamps53, 3e — writeup 768212)

- Strikte 2D-structuurisolatie: elke overlappende 14-teken-InChIKey en elke
  stereochemie-gestripte tautomeer uit alle bovenstroomse modellen verwijderd.
- Samengestelde driedelige CV: twee externe holdouts (~1.960 moleculen) plus
  gesimuleerde klasse 2 en klasse 3 timsTOF-toetsen.
- Vooraf vastgelegde poorten en lekaudits; elke wijziging moest standhouden onder
  100-voudige geneste scaffold-CV én een feature-shuffle-controle binnen het molecuul.
- Rangschikkers met paarsgewijze structuurgelijkenis-attentie tussen kandidaten.

### III.3 Eind-tot-eind boven stapelen (wuliaokaola, 2e — writeup 768161)

Eén model van spectrum naar SMILES, met GLACIER hertraind op echte spectra als
simulator voor de downstream-modellen. Zij lieten hun hoogste publieke score (0,569)
bewust vallen wegens onreproduceerbaarheid van de publieke stack en overfitting;
die inzending bleek privé 0,427, tegen 0,486 voor wat zij wel kozen.

### III.4 De round-trip encoder (Kamil Machalica, 6e, 0,455 — writeup 768179)

Zijn round-trip encoder (RTE) zet spectra en structuren in dezelfde vectorruimte,
zodat een kandidaat ook scoorbaar is wanneer er geen referentiespectrum bestaat: de
structuur wordt alleen gecodeerd en met het gemeten spectrum vergeleken. **Dat is
precies het gat waar klasse 2 en klasse 3 vallen.** Spectrumzijde: de 100 sterkste
pieken op m/z gesorteerd. Structuurzijde: 4.096-bits Morgan radius 2 plus
formuletellingen. Contrastief, 30.000 stappen, batch 512; per positief voorbeeld 16
nabije isomeren, 8 structuren met dezelfde formule en 8 massatreffers binnen 10 ppm.
Alleen de RTE-cosinus zet 79,3% van de concurrenten onder de waarheid (82,7% op de
PubChem-deelverzameling).

Hij selecteerde S119 (0,455) terwijl zijn S109 privé 0,483 haalde. Opnieuw dezelfde
fout als in deel II.

**Voor de kanaalweging is zijn aanpak het enige gemeten precedent in de top.** Beide
modellen gebruikten een specialist voor ionen buiten [M+H]+ en [M−H]−, en wanneer een
directe ion een bruikbare scan opleverde, woog hij de overige scans op 0,25×. Dat is
een geleerde, asymmetrische weging, geen gelijke verdeling.

### III.5 Voorwaartse modellen en herrangschikking op piekniveau (chronoscop, 18e, 0,438 — writeup 768144)

- Voorwaartse modellen (structuur → spectrum), vanaf nul getraind op `train.parquet`.
  Het eerste model bracht de publieke score van 0,258 naar 0,355: hun grootste
  enkele stap.
- Rangschikkerstapel op out-of-fold bewijs: twee LightGBM- en twee listwise-groepen,
  drie seeds, 85 kenmerken.
- Langer en breder trainen dan het geërfde 8-epoch-recept leverde meetbare winst.
- **XENC-M**: herrangschikking op piekniveau over een raster kandidaten × pieken met
  axiale attentie, die structuren uit de trainingsbibliotheek nooit verplaatst.
  +0,0082 op CV en +0,0143 op 1.192 externe moleculen.
- Correcties voor de verschuiving van de test: lagere priorgewichten op
  timsTOF-queries, een label-shift-offset en het verwijderen van een geërfde
  klasse-1-poort.
- **De publieke ranglijst alleen als veto gebruikt**, nooit als selectiecriterium.
- **Folds als componenten:** union-find over de officiële sleutel, IK14 en bekende conflict- en bijna-kopierijen
  (`fivefold_balanced_components_shared_representatives_v1`), catalogus vóór de foldtoewijzing bevroren,
  controle dat sleutel, component en spectrumhash nooit tussen train en held-out voorkomen. Eigen
  repository `chronoscop/Enveda-CASMI-2026` (MIT, 17 MB, gelezen, niet uitgevoerd). Koppeling aan onze
  AlphaFill-opzet: technische paper §9.3.
- **Privé:** final A 0,409 en final B (18e) 0,438, publiek 0,438 en 0,443; kleine val.
- **Wat het leert voor het plan:** 94 % van de in-lijst klasse-2-verliezen zijn isomeren met dezelfde formule; een sleutelruimtefout in
  één join kostte 0,0088; geërfde korte trainingsrecepten verborgen winst (technische paper §9.3 en §11).

> **Correctie op onze eigen H136.** Wij schreven de spectrapermutatie op als
> voorgestelde, nog niet uitgevoerde toets. Dat klopt niet meer: chronoscop noemt
> *shuffled-spectra placebos* als vast onderdeel van hun validatie. De toets bestaat
> en is in de praktijk gebruikt; de eer daarvoor is van hen.

### III.6 De mengverhouding leren in plaats van vastzetten (ianchute, 79e, 0,405 — writeup 768083)

Bouwt op de publieke 0,531-notebook van sanpier, die ruim een dozijn scores per
kandidaat met handgezette regels combineert, en **leert** in plaats daarvan hoeveel
elke score mag wegen. Hun holdout houdt alleen structuren over die geen enkele
voorgetrainde scorer heeft gezien. Dat is de juiste manier om een publieke stack te
gebruiken: niet overnemen, maar de vrije parameters eruit leren onder eigen controle.

### III.7 Retrieval op schaal (Ali en Elias, 104e, 0,400 — writeup 768094)

Massagesorteerde database van 90,4 miljoen neutrale structuren tussen 140 en 1.300 Da,
en een driver die elk model vanaf nul herbouwt. Alles getraind op `train.parquet`,
op twee goedgekeurde publieke uitgaven na. Dit is het meest bruikbare vertrekpunt
voor onze reproductie, omdat de herbouw expliciet is meegeleverd.

### III.8 De fysicaroute (kadirov0, 0,382 — writeup 768189)

DAG- en RRKM-fragmentatiefysica met timsTOF-specifieke behandeling en
Murcko-consensus, met openbare notebooks en een GitHub-repository (`TriTetra/enveda-casmi26`),
inclusief ablatietabel van 0,363 naar 0,382. Waardevol omdat het de enige lijn in de
top is die fragmentatie fysisch modelleert in plaats van statistisch.

### III.9 Herkomstbeheer (japanopendatalab, 119e, 0,399 — writeup 768230)

Van publiek 452e (0,535) naar privé 119e (0,399). Bewust geen modeldetails of code:
de post beperkt zich tot geaggregeerde verificatie en herkomstbeheer. Daarin zit de
bijdrage die voor commercialisatie het zwaarst weegt.

- **Licentie per rij en mechanische poorten.** Audit van 9.572.454 ruwe records naar
  6.346.194, met 112.767 niet-commerciële en 2.916.946 uitgesloten corpusrecords in
  quarantaine en 0 residuen na verificatie. De vermelde posten tellen op tot 9.375.907;
  196.547 records (2,05 %) worden niet gespecificeerd.
- **Primaire bronnen gelezen.** Zij concluderen dat de wedstrijddata zelf CC BY-NC 4.0
  zijn met een data-securitybepaling. Dat is door ons nagelezen op de Kaggle-datapagina en
  in de regels (§4a en §4b) en klopt (technische paper §4.5).
- **Twee openbare datasets onder CC BY 4.0** op Hugging Face: een chemische catalogus
  (4.160.142 structuren) en 811.943 witte MS/MS-spectra uit MSnLib, GNPS en MassBank
  2026.11. De rijtellingen zijn door ons geverifieerd via de datasets-server; de overige
  cijfers (sleutels, formules, tellingen per licentie, poortwaarden) niet.
- **Verificatiepoorten vóór en na uitvoering:** parity 0,0, 0 ongeldige parses over 400
  doelen, 0 dubbele sleutels, 0 NaN/Inf, 0 SHA-256-afwijkingen over 104 uitvoerbestanden.
  Dit zijn hun eigen opgave en zijn niet herberekend.

**Wat dit voor ons verandert.** Onze `source_registry.json` heeft geen gestructureerd
licentieveld; hun aanpak wel. Dat is het gat dat technische paper §4.5 sluit met P5.

### III.10 Gepoorte rangschikking en balans in de validatie (4e plaats, 0,465 — writeup `casmi-2026-4th-place-solution`)

Team Jensen's mole(cule)s (vijf auteurs), 4e van 7.425, privé 0,465, publiek 0,526. Stage 1 alleen:
0,512 publiek en 0,472 privé; hun conservatieve blend 0,524 en 0,476. De bijdrage zit in de
methode en in het eerlijk melden van wat hun lokale toetsen misleidde.

- **Kandidaten uit twee routes:** zoeken op neutrale massa in PubChem, LOTUS, COCONUT, LIPID MAPS,
  ChEBI, PubChemLite en NPAtlas, plus spectrumvergelijking met MSnLib, MassBank, GNPS, MoNA en de
  trainingsbibliotheek (cosinus ≥ 0,95 en voorsprong ≥ 0,03 geeft een *beschermde* vraag die
  niets meer verandert), plus Transformers met bundelzoeken (128 en 2×64) die tot acht nieuwe
  structuren per vraag toevoegen.
- **Zeven modelfamilies, 35 scoremodellen, 106 kenmerken:** FormulaCF, MIST, FRNet, fragment-cross-encoder,
  hoge-resolutie-spectrumvoorspeller, GINE en SpecGPT; ranker is een ensemble van 36 LightGBM, 12 XGBoost
  en 4 ListNet, met monotone beperkingen op geselecteerde kenmerken.
- **Drie gepoorte rankers** ($s=g\,p_D+(1-g)\,p_G$) zodat extra gegenereerde voorstellen een sterke
  databasetreffer niet verdunnen (technische paper §6.4).
- **Vier Transformers in twee richtingen** (peaks→structuur en structuur→peaks), LoRA in vijf folds,
  isomerenronde met 23 formule-gelijke alternatieven, INT8-opslag; checkpoints gekozen op een apart
  paneel met 176 klasse-3-moleculen.
- **Variantiebehoudende herweging:** de herranker bepaalt wie leidt binnen een kop, Stage 1 houdt de
  scherpte; daarna een veiligheidsmarge alleen op rang 1 en een lichte voorkeur voor natuurproducten
  onder rang 1.
- **Balans in de validatie:** elke klasse een derde van de score, gewichten vastgelegd vóór selectie;
  grouped CV op 498.699 spectra, 256.710 structuren; antwoorden alleen bij een coördinator.
- **Sleutelvolgorde:** eerst stereochemie weg, dan tautomeer-canonicalisatie, dan de eerste 14
  tekens van de InChIKey. Eigen meting van hen: de volgorde verandert 0,52 % van de
  natuurproduct-sleutels. Dit is dezelfde `metric_key` als de onze.
- **Herkomst:** NIST20/23, METLIN, commerciële AnalytiCon/MEGx-subsets, AGPL-bibliotheken en historische
  CASMI-testsets bewust uitgesloten (zie technische paper §4.5).
- **Wat misleidde:** gesimuleerde nieuwheid beloont elke verschuiving naar generatie (technische paper
  §6.4); lokale regio-isomeren (−0,018 privé); rangfusie gaf geen winst; publiek verschil van 0,002
  tussen twee blends was ruis.

Code, adapters en gewichten zijn onder MIT aangekondigd maar nog privé tijdens de prijsverificatie
(15-12). MIT op de code verandert niets aan de beperking op gewichten getraind met wedstrijddata
(zie VII.5 punt 4). Dit wordt niet gereproduceerd zolang de repository niet openbaar is.

## Deel IV — Waar wij ernaast zaten

Eerlijkheid is hier het nut. Onze eigen lijn gebruikte populariteitsweging en een
vaste eerste plaats: precies twee van de zes technieken die de winnaar bewust wegliet.
Onze set V voorspelde de private uitslag goed (r = 0,944), maar wij hebben die
voorspelling niet laten winnen van de publieke score bij de eindselectie. Dat is
dezelfde fout die tanakaai24 (63e) en Deveshu Pathak beschrijven.

## Deel V — Naar CASPER van een miljard parameters

> **Stand 15-12:** het plan en de trainingsstrategie staan nu uitgewerkt in de technische paper, hoofdstuk 11 (conclusie)
> en Addendum A (4 × RTX 4000 Ada, EPYC 9254, met rekenscript). Doel: 0,80 MRR@25; de vereiste per klasse staat in §11.1.

*Te schrijven. Leidende vragen:*

1. Welke onderdelen verdienen parameters en welke horen in de data? De winnaar laat
   zien dat heuristieken die de trainingsverdeling exploiteren niet generaliseren;
   een groot model moet die verleiding structureel uitsluiten, niet per regel.
2. Eén eind-tot-eind-model (2e plaats) of een gescheiden voorwaarts/achterwaarts
   stelsel? Het verschil bepaalt waar de miljard parameters landen.
3. Paarsgewijze structuurattentie (3e plaats) als rangschikkingslaag binnen een
   vaste formulepool.
4. Hoe de validatiediscipline uit III.2 in de trainingslus zelf wordt verankerd.

## Deel VI — Generalisatie buiten MS/MS

*Te schrijven. Vraag van de eigenaar, 15 december.*

De hypothese is dat de CASPER-logica niet aan massaspectrometrie hangt maar aan de
vorm van het probleem: **een meting die een stof onderbepaalt, plus een kandidatenruimte,
plus een rangschikking onder bewijs.** Per techniek uit te werken:

| Techniek | Wat de meting zegt | Kandidatenruimte | Wat CASPER zou toevoegen |
|---|---|---|---|
| XRF | elementsamenstelling, geen binding | mineralen en fasen met die elementen | fasetoekenning onder matrixeffecten |
| ICP-OES | elementconcentraties, destructief | samenstellingsbalans | massabalans-sluiting als harde eis |
| UV-VIS en VIS | elektronische overgangen, chromoforen | gekleurde complexen, oxidatietoestanden | toestandstoekenning, bijvoorbeeld vanadium-redox |
| IR en Raman | functionele groepen en bindingen | substructuren | substructuur naar structuur, als MS/MS-fragmenten |
| pH en potentiometrie | speciatie bij gegeven pH | protonatietoestanden en complexen | randvoorwaarde die kandidaten uitsluit |

Twee aantekeningen die in het verslag moeten staan:

- **Feitelijke correctie.** De Bruker Impact II is een UHR-QTOF-massaspectrometer, geen
  ICP-OES. Voor ICP-OES gaat het om instrumenten als de Agilent 5800, de PerkinElmer
  Avio of de Thermo iCAP. Dat onderscheid moet kloppen in een commercieel stuk.
- **Eigen apparatuur als ankerpunt.** De Hitachi X-MET8000 maakt XRF de eerste techniek
  waarop dit met eigen metingen te toetsen is, en die sluit aan op de staalslak- en
  vanadiumlijn.

De sterkste commerciële these is niet één techniek maar de **fusie**: XRF geeft
elementen, IR geeft bindingen, UV-VIS geeft oxidatietoestand, pH geeft speciatie.
Elk alleen onderbepaalt de stof; samen bepalen ze haar. Dat is precies het
meervoudig-bewijsprobleem dat CASMI 2026 voor MS/MS heeft opgelost.

## Deel VII — Wat gereproduceerd moet worden

Zonder reproductie is dit een literatuurstudie, geen verslag. Benodigd:

1. De winnende oplossing op tag `v13-winning-submission` draaien en de 0,509 narekenen.
2. De eind-tot-eind-route van de 2e plaats, voor zover de code openbaar is.
3. De CV-opzet van de 3e plaats op onze eigen data, als toets op onze set V.
4. Per reproductie vastleggen: bron, commit, licentie, en of het getal uitkomt.

**Reproduceerbaarheid van de top is zelf een bevinding.** MarvinTMB (1e) heeft geen
publieke datasets en geen publieke notebooks: zijn zeven afhankelijkheden zijn privé
en de code telt circa 628.000 regels Python. Zijn 0,509 is alleen narekenbaar door
vanaf de broncode te hertrainen. kadirov0 (0,382) levert daarentegen een notebook met
28 publieke datasets die direct forkbaar is, en tanakaai24 publiceerde evaluatieset
en scorenotebook, waarmee hun +0,962 tegen onze set V toetsbaar is. Voor
commercialisatie telt dit zwaar: de beste oplossing is de minst overdraagbare.

**Lopende reproductie:** `develuse/repro-kadirov0-e006` (privé, GPU, geen internet),
verwachte privé-score 0,382 volgens de auteur. Licentie nog vast te leggen.

### VII.5 Inventaris: wat is openbaar, onder welke licentie

Gezocht op de Kaggle-API (kernels en datasets per gebruiker) en GitHub, 15 december.
"Niet gevonden" betekent: niet onder dezelfde naam aangetroffen. Links die alleen in
de opmaak van een write-up staan, zijn in de tekstexport niet zichtbaar; die cellen
zijn dus voorlopig.

| Team | Plaats | Privé | Openbare code | Openbare data en gewichten | Licentie | Herbouw mogelijk |
|---|---|---|---|---|---|---|
| MarvinTMB | 1 | 0,509 | GitHub `CarsonBurke/casmi` (78 MB) | geen; 7 Kaggle-datasets privé | MIT | alleen door hertraining |
| wuliaokaola | 2 | 0,486 | niet gevonden | 18 `casmi26-*` datasets (o.a. `e2e-mix5`, `fpnet-prodreal`, `fp-libsearch`) | **CC BY-NC 4.0** | assets ja, trainingscode niet gevonden |
| bamps53 | 3 | 0,473 | niet gevonden | niet gevonden | n.v.t. | onbekend |
| Machalica | 6 | 0,455 | niet gevonden | niet gevonden | n.v.t. | onbekend |
| chronoscop | 18 | 0,438 | GitHub `chronoscop/Enveda-CASMI-2026` (8 MB) | geen | MIT | ja, code |
| tanakaai24 | 63 | 0,411 | notebook + dataset `casmi26-local-cv-790` | evaluatieset, 790 moleculen | tabellen CC BY-SA 4.0, notebook Apache 2.0, brondata eigen voorwaarden | ja, en nagerekend |
| ianchute | 79 | 0,405 | kernel `79th-solution-0-405-gnps-learned-blend` | bouwt op sanpiers publieke notebook | niet via API vast te stellen | gedeeltelijk |
| Ali en Elias | 104 | 0,400 | GitHub `aliozanmemeto/casmi26-solution` (1,4 MB), driver die elk model herbouwt | getraind op `train.parquet` | MIT | **ja, ontworpen daarvoor** |
| japanopendatalab | 119 | 0,399 | bewust geen | 2 datasets: chemische catalogus (4,16 M structuren) en 811.943 witte spectra | CC BY 4.0 | data ja; model niet openbaar |
| kadirov0 | — | 0,382 | 2 publieke kernels, GitHub `TriTetra/enveda-casmi26` | dataset met gewichten | dataset **CC0-1.0**, repo **geen licentie** | ja (kernel loopt) |

**Wat dit betekent voor commercialisatie, in volgorde van gewicht:**

1. **De 2e plaats is niet commercieel bruikbaar zoals gepubliceerd.** Alle gecontroleerde
   modelassets van wuliaokaola staan onder CC BY-NC 4.0. De sterkste eind-tot-eind-route
   kan daarmee leerstof zijn, geen bouwsteen. Een commerciële CASPER moet die lijn
   zelf opnieuw trainen op eigen data.
2. **MIT dekt de code, niet de data.** Winnaar, chronoscop en Ali en Elias publiceren
   code onder MIT. Of de daarmee getrainde gewichten commercieel bruikbaar zijn, hangt
   af van de trainingsdata, en die zijn de wedstrijddata (CC BY-NC 4.0, regels §4a).
   Alleen bij Ali en Elias is herbouw ontworpen als eigenschap. Een eerdere versie van
   dit document noemde MIT hier "de schone route"; dat was te kort door de bocht.
3. **Een repository zonder licentie is niet vrij** (standaard: alle rechten
   voorbehouden). `TriTetra/enveda-casmi26` is bruikbaar als lectuur, niet als basis,
   tot de auteur een licentie toevoegt. Zijn Kaggle-dataset is als CC0 verklaard; of dat
   standhoudt hangt af van de data waarop de gewichten zijn afgestemd (technische paper §4.5).
4. **De wedstrijddata zijn niet commercieel te gebruiken.** De Kaggle-datapagina vermeldt
   CC BY-NC 4.0 en de regels (§4a) staan gebruik alleen toe voor niet-commerciële doelen,
   deelname en academisch onderzoek; §4b verbiedt doorgeven. Gelezen op 15-12, en
   onafhankelijk door japanopendatalab zo gelezen. Dit is een lezing van de tekst, geen
   juridisch advies. Gevolg: een commerciële CASPER kan niet zonder meer op `train.parquet`
   worden getraind. Routes: toestemming van de sponsor, trainen op alleen CC0/CC BY-data
   (ongeveer 0,81 M spectra), of onderzoeksmatig houden. De keuze is aan de eigenaar. De
   voorwaarden van de externe bronnen (GNPS, MassBank) zijn bij ons per record vastgelegd
   (CC0, CC BY, CC BY-SA); CC BY-SA legt bij bewerking ShareAlike op.

**Kruistoets set V ↔ tanakaai24: voorbereid, niet uitgevoerd** (`docs/casper_1bn/repro/KRUISTOETS_SET_V.md`).
Hun set is voor onze pijplijn niet schoon: 108 van hun 790 moleculen (13,7%) zitten in
onze eigen externe bibliotheek, waarvan 107 van de 114 MassBank-2026.11-moleculen.
Een eerlijke toets draait op de 682 overige. De volledige keten (`safe` heeft 14
kernel-bronnen) opnieuw doorrekenen past niet in het rekenbudget; een toets per
component is wel denkbaar maar toetst iets anders dan de privé-voorspelling.

**Rekenwerk is het knelpunt.** Dit gaat niet op de laptop en node2 draait op load 45
tot 55. Dit vraagt een expliciet besluit over rekenkracht.
