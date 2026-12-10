## Logica-review van de 60 cellen van het bronnotebook

Hieronder staat de volgorde van de vastgepinde conceptversie. Het betreft 47 codecellen en 13 Markdown-cellen. De kolom Datamodel koppelt ieder celblok aan de v1-doelrepresentatie. De legacy objecten en de v1-tabellen gebruiken verschillende sleutels. De broncode, tests en uitgevoerde resultaten bepalen de status van elk blok.

De data-vrije CI op deze revisie slaagde. De tests controleren opbouw, compilatie, fail-fast en een aantal chemische en algebraïsche invarianten. De 45 cases komen uit een eerdere R3DEV-run en beoordelen de werking van de code in die run. Werkelijke end-to-end-uitvoer van het concept staat open. [Concept-PR](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/140) · [CI-uitvoering](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668) · [Testcode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/test_unified.py)

Belangrijkste integratiepunten zijn de exacte structuur vóór metrische ontdubbeling, de aparte acquisitiesleutel, expliciete beschikbaarheid van verplichte features, en export tegen de sample-ID's. De conceptcode importeert pandas. Het fysieke v1-pad gebruikt Polars en Arrow. Trek de data-vrije checks dus door naar de werkelijke productiecontracten voordat een vergelijkbare uitvoering wordt geclaimd.

### Start, contract en invoer

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L895-L1011)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part1.py#L7-L40) | Uitleg | Beschrijft het architectuurdoel en de modulevolgorde. Dit is een leeswijzer.  Structuur |
| [2](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part1.py#L43-L158) | Code | Bepaalt profiel, werkpad en begrenzing. De celharnas registreert status, tijd en geheugen. Alleen deze cel kan de optionele invoer ophalen.  Startpad en compilatie |
| [3](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part1.py#L161-L227) | Code | Verklaart SpectrumRec, PairTable, statuscodes en de adducttabel. Het veld spec_id draagt de querysleutel in deze notebook.  Startpad en compilatie |
| [4](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part1.py#L230-L266) | Code | Registreert bronnen, profieltoegang en manifesthashes. Een toegestane profielnaam vormt geen licentieverificatie.  Startpad en compilatie |
| [5](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part1.py#L269-L402) | Code | Normaliseert identiteit en leest echte invoer. MOL wordt op metric_key geïndexeerd. Bewaar vóór deze brug alle exacte structuren. De negatieve test stopt hier als bestanden ontbreken.  Gerichte fixture en compilatie |

### Spectrale signalen

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L931-L1068)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [6](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L7-L12) | Uitleg | Beschrijft M1 en de input van de spectrale laag.  Structuur |
| [7](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L13-L49) | Code | Verwerkt m/z en intensiteiten, berekent entropie en compatibiliteit. Bewaar preprocessing samen met het spectrum-ID.  Compilatie |
| [8](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L50-L61) | Code | Koppelt testmetingen aan querygroepen. Controleer het joinschema en weet welke acquisities in de groep blijven.  Compilatie |
| [9](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L62-L98) | Code | Maakt een split op identiteit en toont query- en kandidaatinformatie. De blik op de ware rang is alleen voor ontwikkeling.  Compilatie |

### Moleculen en fingerprints

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2083-L2157)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [10](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L101-L106) | Uitleg | Beschrijft descriptors en Morgan-fingerprints.  Structuur |
| [11](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L107-L126) | Code | Berekent molecuulkenmerken en sparse fingerprints. De configuratie en bitbetekenis horen bij iedere featureversie.  Gerichte fixture en compilatie |
| [12](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L127-L167) | Code | Bouwt de referentiebibliotheek per identiteit en polariteit en past referentie-uitsluitingen toe.  Compilatie |
| [13](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L168-L172) | Code | Doet de M2-vormcontrole op een echte split wanneer die data beschikbaar zijn.  Compilatie |

### Taxonomie

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2158-L2245)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [14](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L175-L181) | Uitleg | Beschrijft de taxonomielaag die deze notebook M3 noemt.  Structuur |
| [15](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L182-L204) | Code | Berekent taxonomische compatibiliteit uit kandidaattags en context. De uitkomst blijft een prior.  Compilatie |
| [16](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L205-L213) | Code | Leest de eigen NP-asset en maskers onder het bronbeleid. Controleer de rijmapping van array naar tabel.  Compilatie |
| [17](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L214-L217) | Code | Toetst de taxonomieroute op een werkelijke split als de vereiste data beschikbaar zijn.  Compilatie |

### Embeddings

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2246-L2363)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [18](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L220-L225) | Uitleg | Beschrijft de representatie- en embeddingkanalen.  Structuur |
| [19](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L226-L266) | Code | Definieert de Ridge-fingerprintbackend en de grens naar andere encoders. Een adapter is pas actief nadat hij werkelijk scores schrijft.  Compilatie |
| [20](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L267-L273) | Code | Toont behandeling van ontbrekende externe backends. Maak de afwezigheid herkenbaar in de kandidaatmatrix.  Compilatie |
| [21](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L274-L277) | Code | Valideert de vorm van M4-features wanneer passende data en backend beschikbaar zijn.  Compilatie |

### Fragmentatie

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1857-L2034)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [22](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L280-L286) | Uitleg | Beschrijft fragmentfeatures en de voorwaartse route.  Structuur |
| [23](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L287-L323) | Code | Vergelijkt lichte fragmenthypothesen met gemeten pieken. Uitkomsten blijven voorspelde toewijzingen.  Compilatie |
| [24](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L324-L331) | Code | Definieert de externe hook voor forwardmodellen. De cel toont gating; scorebestanden zijn aanvullend bewijs.  Compilatie |
| [25](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L332-L336) | Code | Voert een vorm- en waardetest uit op de fragmentfeatures van het ontwikkelpanel.  Compilatie |

### Conformeren en quantumchemie

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1788-L1856)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [26](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L339-L346) | Uitleg | Beschrijft geometrische ondersteuning en de QM-begrenzing.  Structuur |
| [27](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L347-L385) | Code | Berekent snelle conformerfeatures. Een mislukte geometrie geeft onvoldoende informatie over stabiliteit.  Gerichte fixture en compilatie |
| [28](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L386-L418) | Code | Evalueert een korte lijst met GFN2-xTB. Budget, geometrie en convergentie bepalen of een resultaat beschikbaar komt.  Gerichte fixture en compilatie |
| [29](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part2.py#L419-L423) | Code | Controleert de geometriefeatures van een real-data split als die beschikbaar is.  Compilatie |

### Kandidaatgeneratie en regelfunnel

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2448)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [30](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L7-L30) | Uitleg | Introduceert zeven regelkaders en hun funnel.  Structuur |
| [31](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L31-L62) | Code | Registreert elke regel met één kader en een hard/zacht-vlag. Beoordeelt paren op de geïmplementeerde regeluitkomsten.  Gerichte fixture en compilatie |
| [32](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L63-L84) | Code | Past chemische en elektronische regels toe, met aparte behandeling van componenten, lading en radicalen.  Gerichte fixture en compilatie |
| [33](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L85-L112) | Code | Vertaalt 3D-, QM- en energie-indicatoren naar harde, zachte of onbekende uitkomsten volgens de geregistreerde regel.  Gerichte fixture en compilatie |
| [34](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L113-L131) | Code | Toetst massa en fragmentevidence. Ontbrekende isotopeninformatie blijft onbeoordeeld.  Gerichte fixture en compilatie |
| [35](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L132-L168) | Code | Definieert begrensde moleculaire bewerkingen. De operatorbron en het toegepaste pad moeten herleidbaar blijven.  Gerichte fixture en compilatie |
| [36](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L169-L206) | Code | Zoekt via bewerkingen binnen massavenster en budget. De onderzochte voorstellen zijn een steekproef van chemische ruimte.  Gerichte fixture en compilatie |
| [37](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L207-L272) | Code | Berekent doorsnedes, overlap, onbesliste gevallen en retentie. Eén funnel gebruikt steeds dezelfde query-kandidaatparen.  Gerichte fixture en compilatie |

### Specifieke analogen en top-100

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2448)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [38](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L275-L285) | Uitleg | Beschrijft SNAS als ondersteuning door spectrale buren.  Structuur |
| [39](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L286-L322) | Code | Definieert slots en leidt formuleverschillen uit toegestane referenties af. Controleer de trainingsexposure van die regels.  Gerichte fixture en compilatie |
| [40](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L323-L342) | Code | Maakt analoogfeatures uit buurstructuren met de afgesproken DEV-uitsluitingen.  Compilatie |
| [41](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L343-L350) | Code | Toetst referentie-uitsluiting en beschikbaarheid op de data waarop de buurroute draait.  Compilatie |
| [42](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L353-L371) | Uitleg | Beschrijft M9-voorstellen uit vijf kandidaatkanalen.  Structuur |
| [43](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L372-L498) | Code | Zoekt plausibele formules en berekent energiecontext. De formuleprior is onderscheiden van chemische identiteit.  Gerichte fixture en compilatie |
| [44](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L499-L682) | Code | Past de SMILES-gate toe, combineert kandidaatbronnen en begrenst de geordende pool. Controleer bron en structuur-ID vóór samenvoegen.  Gerichte fixture en compilatie |
| [45](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L683-L732) | Code | Meet formuledekking, kanaaldekking, unieke bijdragen en Recall@K onder twee expliciete cataloguscondities.  Functiedefinitie, rekenproef open |

### Features, leren en uitvoering

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2449-L2646)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [46](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L7-L16) | Uitleg | Introduceert BIO, gezamenlijke features en statuscombinatie.  Structuur |
| [47](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L17-L62) | Code | Laadt de brongebonden taxonomie-, enzym- en AlphaFold-features. Open slots blijven technisch herkenbaar.  Compilatie |
| [48](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L63-L141) | Code | Bouwt de matrix, fit modellen per fold en voegt featureblokken samen. Alleen trainingsfolds mogen de transformaties leren.  Compilatie |
| [49](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L142-L150) | Code | Toetst de integratie op meerdere echte rijen wanneer die aanwezig zijn.  Compilatie |
| [50](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L153-L158) | Uitleg | Beschrijft de centrale rangschikker en het gebruik van externe ranglijsten.  Structuur |
| [51](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L159-L194) | Code | Fit Atlas Fusion per querygroep op gebonden kolommen. Bewaar exacte featurevolgorde, gewichten en modelhash.  Compilatie |
| [52](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L195-L228) | Code | Berekent rangmetrics met pessimistische tie-handling voor de hier gebruikte evaluatiefunctie en voert gegroepeerde CV uit.  Compilatie |
| [53](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part4.py#L229-L257) | Code | Laat toegestane externe ranglijsten toe onder profielbeleid. Dekking, rechten en versie vragen controle.  Gerichte fixture en compilatie |
| [54](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L7-L47) | Code | Berekent Tanimoto in geheugenbegrensde blokken. De CUDA-tak is een apart uitvoeringspad.  Compilatie |
| [55](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L48-L72) | Code | Verdeelt batches over beschikbare devices. De code beschrijft de planning; meet echte doorlooptijd op de doelhardware.  Compilatie |

### Validatie, logging en export

[Datamodel v1](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2647-L2733)

| Cel | Type | Wat gebeurt er en wat moet worden gecontroleerd?  Uitgevoerde controle |
| --- | --- | ---  --- |
| [56](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L75-L84) | Uitleg | Introduceert de onafhankelijke validatie- en ablatiedoelen.  Structuur |
| [57](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L85-L111) | Code | Detecteert split- en referentie-overlap en maakt de CV-folds. Lees de scope van iedere check voordat het resultaat als bewijs telt.  Compilatie |
| [58](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L112-L144) | Code | Vergelijkt modelarmen en maakt een gepaarde bootstrapdiagnose. Het gekozen panel en de kandidaatsets definiëren de noemer.  Compilatie |
| [59](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L147-L175) | Code | Schrijft een JSONL-oorzaakketen en optioneel MLflow. Verbind de log met echte invoer- en outputhashes.  Compilatie |
| [60](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part5.py#L176-L245) | Code | Fit en exporteert. De functie sorteert op query-ID en kiest eerst geziene SMILES per metrische sleutel. Echte export vereist de exacte sample-ID-set en de gewenste volledige representatie.  Compilatie |

## Bewijsketen bij een nieuwe run

Bind eerst het cohort aan de bronhash, de acquisitie en de kandidaatset. Schrijf daarna de positie van de referentie op ieder selectiemoment en noteer per scorer de gekoppelde kandidaten, beschikbaarheid en checkpoint. Gebruik voor release de volledige invoer en export-ID's. De referentielabels horen uitsluitend in de evaluatieroute.

[Lineage, splits en experimentbewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L453-L850) · [45-case replaycode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/collect_cases.py) · [Sha256-gebonden meetbewijs](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/main/docs/paper_review_20261208/case_evidence.json)
