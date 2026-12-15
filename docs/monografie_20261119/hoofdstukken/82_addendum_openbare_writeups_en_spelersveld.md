# Addendum over het openbare spelersveld en Kaggle-write-ups

## Doel en bewijsstatus

Dit addendum vat de openbare competitielandschapsscan samen die op 22 november 2026 is vastgelegd. Het is een tijdgebonden onderzoeksnotitie en geen volledige audit van ieder team, iedere inzending of elke private score. De primaire broninventaris bevat openbare Kaggle-discussies, notebooks, Meta Kaggle-gegevens en repositoryverwijzingen. Een openbare score bewijst niet dat de beschreven methode die score heeft veroorzaakt. De interne tracker anonimiseert deelnemers waar de koppeling tussen profiel, team en write-up niet robuust is.

Bij iedere claim onderscheiden we vier statussen. Een officiële wedstrijdrecord of rechtstreeks gelezen write-up is een waarneming. Een methode die uit een write-up wordt samengevat is een gerapporteerde methode. Een koppeling van methode aan een leaderboardbeweging is een inferentie tenzij de auteur de ablation duidelijk beschrijft. Een voor onze pijplijn voorgestelde proef blijft een hypothese totdat zij op vooraf vastgelegde data is getest.

## Huidige CASMI-spelers en openbare patronen

De interne openbare-profielscan op 22 november onderzocht teams uit de top 100 met meer dan honderd inzendingen en volgde met een automatische ronde over de top 2.000. De analyse identificeerde sterke ML-engineeringpatronen, maar vond geen duidelijke MS- of metabolomics-specialisatie in de onderzochte topgroep. Dit is een beperkte profielbevinding. Publieke profielen kunnen expertise missen en pseudonieme accounts zijn niet betrouwbaar aan personen te koppelen.

In de topgroep komen retrieval met her-rangschikking, labeloverdracht via meerdere bronnen, gradient-boosted rangschikkers, transformer- of fingerprintcomponenten en ensembles terug. In posities 30–94 zijn veel publieke varianten afgeleid van dezelfde gedeelde assetlijn. De tracker rapporteert dat 103 van 112 onderzochte openbare notebooks met score minstens 0,46 één gemeenschappelijke assetset gebruikten. Deze telling is gebaseerd op de onderzochte notebookverzameling en mag niet worden gelezen als census van alle competitie-inzendingen.

Enkele publiek beschreven lijnen geven bruikbare voorbeelden. Legends werd in de concurrentieanalyse gekoppeld aan een vijfde plaats in CAFA 6 en aan een architectuur met meerdere kNN-kanalen, een supervised ensemble, consistentiefilter, exacte rang-1-regels en seed-middeling. Kilupy beschreef een brede combinatie met DreaMS, JESTR, ICEBERG/FIORA, PubChem, een eigen prior en LightGBM. De publiek gemelde score rond 0,504 laat zien dat veel componenten combineren op zichzelf geen topresultaat garandeert. OzanM rapporteerde een betere offline fingerprintmodelvariant en een isomeer-her-rangschikker die op het klassement niet hielpen. De gemelde negatieve uitkomsten zijn relevant omdat zij laten zien dat offline winst niet gelijkstaat aan leaderboardwinst.

Andere gerapporteerde technieken zijn klasse-3-kandidaatgeneratie, formuleprioren, databron- of bibliotheekpriors, ICEBERG/GLACIER-scores binnen formulecompatibele kandidaten, reciprocal-rank fusion, PubChem-joins, APRIOR en UNIQ. De precieze implementaties en testopzetten verschillen. De methodebenamingen dienen als zoekindex naar de write-ups, niet als bevestiging dat alle teams dezelfde implementatie gebruikten.

## Gecontroleerde inventaris van write-ups uit recente Kaggle-wedstrijden

De repository bevat een Meta Kaggle-inventaris van 306 write-up-kandidaten uit wedstrijden van 2023–2026. De meerderheid heeft alleen een automatische scan op publieke tekst. Een kleinere geverifieerde primaire lijst bevat drie rechtstreeks gelezen solution write-ups. De statusnotitie bij die lijst zegt expliciet dat tekst is gelezen en niet uitgevoerd en dat wedstrijdtitel en rang nog een systematische Meta Kaggle-kruiscontrole behoeven. Deze write-ups worden daarom gebruikt om ideeën te identificeren, niet om prestaties op CASMI te voorspellen.

De geverifieerde set omvat de write-up *Distill is all you need* van sayoulala voor de LMSYS Chatbot Arena-wedstrijd, de derdeplaats-write-up over een twin-tower-architectuur en Squeezeformer voor Stanford Ribonanza RNA Folding, en de write-up over een vijf-modellenensemble met lengte-adaptieve allocatie van k2011yi. De eerste beschrijft modelcompressie of distillatie in een zeer ander taakdomein. De RNA-write-up gebruikt sequentie- en structurele representaties die niet rechtstreeks overeenkomen met MS/MS. De vijf-modellenensemblemethode geeft een algemeen ontwerpidee voor variabele compute en fusie, maar haar taakgebonden lengtesignaal is niet zonder meer van toepassing op spectra.

Andere geïnventariseerde primaire voorbeelden zijn CAFA 5-write-ups met graph convolution, Py-Boost, kNN-achtige overdracht en ensemblemethoden; Ribonanza-write-ups met transformer, CNN en structurele kenmerken; en slaap- of tijdreekscompetities met recurrente netwerken, U-Net en gradient boosting. Deze voorbeelden zijn opgenomen omdat zij technieken bevatten die overdraagbaar kunnen zijn op abstract niveau. Hun biologische labels, sequenties en validatieschema's zijn geen vervangende CASMI-data.

De inventaris bevat URL, topic-ID, auteur zoals vermeld, datum, titel, bronstatus, inhoudshash en gescande sleuteltermen. Een hash maakt het vastgelegde tekstsnapshot controleerbaar, maar bewijst geen juistheid van auteursclaims. Bij hergebruik wordt de actuele openbare pagina opnieuw gecontroleerd en wordt onderscheid gemaakt tussen de oorspronkelijke post, latere edits, reacties en externe code.

## Wat kan inhoudelijk worden overgenomen

### Meerdere informatiekanalen

De multi-source kNN-aanpak uit protein annotation suggereert dat verschillende vormen van naburigheid gecombineerd kunnen worden. Voor spectra kan dat betekenen dat spectrale gelijkenis, structurele fingerprint, formule en onafhankelijke documentatieprior elk een eigen score leveren. De analogie is alleen nuttig als kanalen niet dezelfde fout dupliceren. Meet daarom correlatie tussen per-query fouten en marginale winst per kanaal.

### Supervised her-rangschikking

Een tweede rangschikker kan candidate-generatoruitvoer combineren met query- en kandidaatfeatures. De CASMI-implementatie moet querygroepen intact houden tijdens cross-validation, identiteiten tussen train en validatie scheiden en features uitsluitend uit toegestane bronnen afleiden. Een rankingmodel moet vergeleken worden met de bevroren retrievalrangorde en een eenvoudige regelgebaseerde baseline.

### Compressie en precomputatie

Solution write-ups uit compute-intensieve wedstrijden laten zien dat precomputatie, distillatie en efficiënte kandidaatselectie de beschikbare inference-tijd kunnen vergroten. Voor CASMI kan dit betrekking hebben op compacte indexen, vooraf berekende fingerprints, kandidaatcache en batchgewijze scoreberekening. Elk gecomprimeerd artefact moet dezelfde top-25 produceren als de referentie op een representatieve testset, of de veranderde prestaties moeten volledig worden gemeten. Versnelling is een resourcewinst, geen nauwkeurigheidswinst.

### Adaptieve compute

Een modelensemble met variabele compute kan spectrumgroepen met hoge onzekerheid meer scoringbudget geven. Dat kan latency besparen wanneer eenvoudige queries vroeg met voldoende zekerheid eindigen. De CASMI-test moet bepalen of onzekerheidsschatting betrouwbaar samenhangt met foutkans en of adaptieve truncatie target recall niet schaadt. Vergelijking vraagt dezelfde totale compute- of latencybegroting.

### Negatieve resultaten bewaren

De gerapporteerde offline-winst die op het klassement niet standhield, is methodologisch belangrijk. Experimentele logs moeten mislukte varianten, seeds en uitvalredenen behouden. Dit voorkomt dat alleen gunstige leaderboardbewegingen worden verteld en helpt beoordelen of een feature werkelijk nieuwe informatie bevat.

## Kwantitatieve context en interpretatie

De automatische scan over 2.000 plaatsen vond 2.399 van 2.402 teamleden en 1.615 CASMI-notebooks. In de onderzochte populatie correleerde het aantal inzendingen positief met publieke score (Spearman ongeveer 0,29), terwijl het hoogste Kaggle-niveau zwakker correleerde (ongeveer 0,10). Er werd geen statistisch overtuigende relatie gevonden tussen profielkennis van chemie of eigen MS-componenten en publieke score. De steekproef, selectie op top 2.000 en mogelijke team- en leaderboardconfounders beperken causale interpretatie. De correlatie betekent dus niet dat extra inzendingen de kwaliteit verbeteren. Zij is verenigbaar met selectie door meer pogingen en met verschillen in inzet of tijd.

De brede samenvoeging van modellen kent een ander risico. Bij sterk gecorreleerde fouten verlaagt toevoeging van modellen de ensemblevariantie weinig. Wanneer leaderboardresultaten herhaald gebruikt worden voor modelkeuze, kan de gekozen publieke score stijgen zonder overeenkomstige verbetering op verborgen of nieuwe data. Dit motiveert een onaangeroerd confirmatiepaneel, gepaarde clusterbootstrap, vooraf geregistreerde beslisgrenzen en begrenzing van het aantal officiële inzendingen.

De actuele leaderboardpositie en score zijn momentopnamen. Deze monografie rapporteert alleen scores met officiële inzendingsreferentie, status en raadpleegdatum. Posities van andere teams veranderen en worden daarom niet uit een oude export als actuele waarheid gepresenteerd.

## Implicaties voor onze methode

De write-ups leiden tot toetsbare, begrensde experimenten. We testen kandidaatdekking afzonderlijk van rangschikking, voeren ablaties uit per bron, meten foutcorrelatie en rapporteren latency en geheugen naast MRR@25. Nieuwe data wordt uitgesloten van ontwikkel- en bevestigingspanelen tenzij de licentie en wedstrijdregels haar gebruik toestaan. Bekende openbare spectra kunnen retrieval ondersteunen, maar moeten op bron, licentie en identiteitsblootstelling worden vastgelegd.

De kandidaatgenerator krijgt een recalldoel en kandidaatvolumegrens. De rangschikker wordt per molecuulidentiteit gevalideerd. Ensemblegewichten worden op out-of-fold uitkomsten bepaald en daarna bevroren. Een kandidaat krijgt geen officiële inzending uitsluitend omdat één leaderboardscore gunstig is. Vereiste gates zijn vooraf vastgelegd en omvatten externe validatie, top-1, MRR, recall, robuustheid en toepasselijke probabilistische foutmaten.

Voor nieuwe of onbekende structuren is dekking de primaire beperking. Retrieval kan niet identificeren wat niet in de index staat. Structurele generatie of catalogusuitbreiding kan dekking vergroten, maar creëert een moeilijker rangschikkingsprobleem. Daarom worden uitbreiding en ranking als twee opeenvolgende hypothesen behandeld. De herkomst van gegenereerde kandidaten en het aandeel dat werkelijk nieuwe identiteiten vertegenwoordigt, worden expliciet gerapporteerd.

## Grenzen van de spelersanalyse

De analyse identificeert geen geheime informatie en doet geen uitspraak over ongeoorloofd gedrag van individuele deelnemers. Hoge aantallen inzendingen, accountgeschiedenis of scorebewegingen zijn op zichzelf geen bewijs van leakage of leaderboard-fitting. De forumdiscussies over zichtbare testinformatie zijn signalen voor risicoanalyse en moeten aan de wedstrijdregels en primaire hostuitspraken worden getoetst. Deelnemers worden in de deelbare tekst alleen bij openbare, relevante write-ups genoemd.

De geverifieerde write-up-set is klein en domeinbreed. De CASMI-spelersscan is afhankelijk van de dekking van publieke profielen en notebooks. De bevinding dat in de topgroep geen zichtbare MS-expertise aanwezig was, is daarom een afwezigheid in de geraadpleegde openbare informatie, geen vaststelling over de werkelijke kennis van deelnemers.

## Reproduceerbare bronnen

- Interne spelersveldnotities: `docs/competitors/COMPETITOR_TRACKER.md` en de gehashte openbare inhoudsinventarissen onder `reports/research/top3_solutions_2023_2026/`.
- Sayoulala, *1st Place Solution: Distill is all you need*, Kaggle LMSYS Chatbot Arena discussion topic 527629. https://www.kaggle.com/competitions/lmsys-chatbot-arena/discussion/499756
- Dan4o, *3rd Place Solution: AlphaFold Style Twin Tower Architecture + Squeezeformer*, Stanford Ribonanza RNA Folding discussion topic 460403. https://www.kaggle.com/competitions/stanford-ribonanza-rna-folding/discussion/460403
- K2011yi, *1st Place Solution: Five-Model Ensemble with Length-Adaptive Allocation*, Kaggle discussion topic 689386. De vastgelegde snapshot dient voor de exacte openbare link te worden gecontroleerd vóór publicatie.
- U900, *Private 2nd/Public 5th solution: Py-Boost and GCN*, CAFA 5 discussion topic 434064. https://www.kaggle.com/competitions/cafa-5-protein-function-prediction/discussion/434064
- GOCurator, *1st Place Solution for the CAFA5*, discussion topic 466917. https://www.kaggle.com/competitions/cafa-5-protein-function-prediction/discussion/466917
- Vigg, *1st place solution: Transformer model with Dynamic positional encoding + CNN for BPPM features*, Stanford Ribonanza RNA Folding discussion topic 460121. https://www.kaggle.com/competitions/stanford-ribonanza-rna-folding/discussion/460121
- De Kaggle CASMI 2026-regels en leaderboard zijn dynamische bronnen. De stand moet bij elke publicatie opnieuw worden gecontroleerd.

## Overzicht na de deadline (15 december 2026)

De scan hierboven is een momentopname van 22 november 2026 en blijft ongewijzigd staan. Onderstaand overzicht is apart opgenomen omdat het op andere gegevens berust: de oplossingsverslagen die na het sluiten van de wedstrijd zijn gepubliceerd. **Alle scores in deze tabel zijn door de teams zelf gerapporteerd.** Onze controle van de bijbehorende code was statisch; er is geen enkele claim onafhankelijk opnieuw uitgevoerd.

Geselecteerde inzendingen en achteraf gevonden maxima staan in aparte kolommen. Een achteraf gevonden maximum is geen resultaat van de wedstrijd: het is wat een team had kunnen halen met kennis die het bij de selectie niet had.

| Plaats | Auteur / team | Gerapporteerde methode | Geselecteerd (privé) | Achteraf hoogste (privé) | Bewijsstatus |
|---|---|---|---:|---:|---|
| 1 | MarvinTMB | De-novogeneratie met post-hoc PMI, drie fysicafamilies binnen dezelfde formule, beslislaag met 29 parameters | 0,509 | — | Auteursclaim; code onder MIT, versie `v13-winning-submission` statisch gelezen |
| 2 | wuliaokaola e.a. | Formule- en SMILES-generatie met rangtraining op lastige kandidaten met gelijke formule | 0,486 en 0,483 (beide publiek 0,551) | 0,427 bij publiek 0,569 | Auteursclaim; niet nagerekend |
| 6 | machalx | 25 gissingen, twee eindkeuzes | 0,455 | 0,483 | Auteursclaim; niet nagerekend |
| 18 | chronoscop | Voorwaartse modellen met herrangschikking op piekniveau | 0,409 | 0,438 | Auteursclaim; meerdere onderdelen tegelijk gewijzigd |
| 104 | aliozanmemeto | Gepubliceerde reconstructie met materiaalherkomst en massafiltering | — | — | Bruikbaar als extra controle op herkomst |

Twee waarschuwingen bij deze tabel. Bij plaats 2 haalde de publiek sterkste fusie (0,569) privé 0,427, ruim onder de twee geselecteerde runs: een eindscore alleen onderbouwt dus geen uitspraak over klasse-3-recall. Bij plaats 18 veranderden meerdere onderdelen tegelijk, zodat het verschil van 0,029 niet volledig aan herrangschikking op piekniveau mag worden toegeschreven. Een nieuwe uitvoering van code bewijst bovendien geen eerste publicatiedatum.
