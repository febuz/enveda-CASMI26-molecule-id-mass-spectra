# Herstel van BIO5 en MetaCyc als afzonderlijke onderzoekslijn

De biologische onderzoekslijn blijft onderdeel van CASMI26. Deze aanvulling reconstrueert de eerdere versies, verbindt de oorspronkelijke hypothese met de werkelijk beschikbare bestanden en beschrijft welke technische stappen nu uitvoerbaar zijn. Het toevoegen van een bron, een feature of een module is nog geen gemeten verbetering. V17 en V22 zijn historische controles; de actuele gecontroleerde referentie is V26e met een officiële publieke MRR@25 van 0,381.

## De oorspronkelijke vraag behouden

Het onderzoeksdoel is een verbinding tussen kleine moleculen, hun gemeten fragmentatie, biologische herkomst, enzymatische omzettingen en eiwitstructuren. Eiwitten, koolhydraten, lipiden en andere metabolieten krijgen daarin een eigen chemische representatie. De relaties tussen deze groepen zijn de mogelijke informatiedrager; een groot eiwit wordt niet opgevat als een direct sjabloon voor het fragmentatiespectrum van een klein molecuul.

Het principe “as above, so below” gebruiken we als een hypothese over informatieoverdracht tussen schaalniveaus. Het is geen natuurwet of bewijs dat gelijkende eiwitstructuren dezelfde metabolieten produceren. Een bruikbare keten vereist controleerbare tussenstappen: organisme naar eiwit, eiwit naar functie, functie naar reactie, reactie naar substraat of product en vervolgens een chemische kandidaat naar een gemeten of afzonderlijk voorspeld MS/MS-spectrum.

Taxonomie begrenst de biologische context. Orthologie beschrijft evolutionaire verwantschap van genen en eiwitten, maar bepaalt niet zelfstandig enzymfunctie of substraatspecificiteit. Structurele overeenkomst en pLDDT uit AlphaFold zijn bovendien andere soorten informatie dan experimentele interacties of gemeten metabolietproductie. De kennisbank bewaart die relaties met hun eigen bewijsniveau en bron.

## Vijf modules en hun werkelijke status

De bestaande BIO5-benamingen blijven herkenbaar. We vervangen ze niet door een nieuwe lijst die eerder werk laat verdwijnen.

| Module | Biologische vraag | Stand van bewijs en implementatie |
|---|---|---|
| M1 taxonomie en natuurlijke producten | Past een kandidaat bij de beschikbare biologische context? | Bestaande LOTUS/NPAtlas-laag; historisch gematchte bijdrage aangetoond. |
| M2 enzymen en orthologie | Ondersteunen enzym- en reactierelaties een kandidaat? | Bestaande onderzoeksmodule; geen afzonderlijke actuele scorewinst bewezen. |
| M3 structurele eiwitsteun | Zijn structuur- of pocketrelaties aanvullende aanwijzingen? | AlphaFold/AlphaFill-onderzoekslijn; aanwezigheid van een bron is geen functioneel bewijs. |
| M4 pathways en reactienetwerken | Voegt context tussen verbindingen en routes iets toe boven M1/M2? | MetaCyc-koppeling wordt als aparte uitbreiding onderzocht; nog niet opgenomen in de actuele ranking. |
| M5 overdracht tussen schaalniveaus | Zijn interacties tussen chemische en biologische lagen voorspellend? | De eerdere implementatie faalde een negatieve controle en blijft uit de productielijn. Een nieuwe hypothese moet opnieuw worden getoetst. |

De eerder vastgelegde gematchte V22-ablaties geven noBIO5 0,349 en M1-only 0,353. De volledige BIO5-variant gaf eveneens 0,353 afgerond. Daarmee is een historische bijdrage van M1 ondersteund, maar geen aanvullende afgeronde bijdrage van M2 en M3 in die configuratie. Deze waarden leveren geen bewijs voor een zelfstandige AlphaFold-winst van zeven procent. De controles en hun scope zijn beschreven in hoofdstuk 126 en de onderliggende officiële inzendingsdossiers.

## De echte featurebestanden zijn teruggevonden

De externe H2e-bestanden zijn beschikbaar op node2 en hoeven niet opnieuw door de eigenaar te worden aangeleverd. E_bal bevat 57 features en E_spec 55. Alle 55 E_spec-features staan ook in E_bal. Het verschil bestaat precies uit `coconut` en `rk`.

| Bestand | Aantal | SHA-256 |
|---|---:|---|
| E_bal/features.json | 57 | 62e9a996237ceccc689a8aaf4986f4d1f9d3614030981a5bd4de615d17a83a6b |
| E_spec/features.json | 55 | e27ab9e965b9ed7c4f3d1848dcf162d5c5b7d9ad8ade789f246f8a198d6761f1 |

De lijsten omvatten kandidaatchemie, massa-afwijking, bibliotheek- en analoogsteun, fragmentkenmerken, spectrale entropie, fingerprintovereenkomst en relatieve waarden binnen de kandidaatgroep. Het ontbreken van een naam zoals M1 of M2 in deze lijsten bewijst niet dat de volledige notebook geen biologische informatie gebruikt: zulke priors kunnen na de getrainde rankers worden toegevoegd. Een overlaponderzoek moet daarom zowel featurelijsten als de uiteindelijke scoreberekening volgen.

Voor MetaCyc ontbreken expliciete pathway-ID's en reactierollen in deze twee lijsten. Dat maakt zulke relaties mogelijke nieuwe informatie. Het bewijst nog niet dat een nieuwe chemische featurevector onafhankelijk is van de bestaande fingerprints of dat zij de juiste kandidaat beter onderscheidt.

## Wat Huckvale en Moseley daadwerkelijk onderzoeken

Huckvale en Moseley onderzoeken het voorspellen van de betrokkenheid van verbindingen bij MetaCyc-pathways. Hun publicatie en gegevensverwijzing zijn beschikbaar via DOI 10.1186/s12859-025-06358-z en Figshare DOI 10.6084/m9.figshare.27317163. De methode gebruikt chemische representaties en pathway-kenmerken voor een verbinding-routeclassificatie. Dit is een andere taak dan het rangschikken van kandidaatstructuren bij een onbekend MS/MS-spectrum.

De gerapporteerde MetaCyc-dataset omvat 9.847 verbindingen en 4.055 pathways. Het product daarvan is 39.929.585 mogelijke paren. Dat aantal mag dus niet worden gelezen als 39,9 miljoen experimenteel bevestigde biologische relaties. De publicatie rapporteert bovendien MCC voor pathwayvoorspelling; deze waarde wordt niet omgezet in een verwachte CASMI-MRR.

De Figshare-API is tijdens deze hervatting wel bereikbaar vanaf node2. De metadata noemen versie 1, een `MetaCyc.zip` van 587.127.553 bytes en een CC BY 4.0-itemlicentie. Het gepubliceerde MD5 is `0d4655c4328ab9b26055b6aa0c83f2aa`. De technische audit downloadt en controleert het archief op de server, bekijkt de inhoud zonder code uit te voeren en schrijft een SHA-256-manifest. De itemlicentie wordt afzonderlijk geregistreerd van de rechten en voorwaarden op de onderliggende MetaCyc-brongegevens. Tot die controle is afgerond blijft competitieherdistributie geblokkeerd.

## Een toetsbaar M4-featurecontract

De volgende zes features zijn onze eigen ontwerpkandidaten, niet zes kant-en-klare scores uit de publicatie.

| Voorstel | Koppelketen | Belangrijkste controle |
|---|---|---|
| Pathway-specificiteit | Kandidaat naar gecureerde pathway-relaties | Corrigeer voor algemene, veelbesproken metabolieten en pathway-grootte. |
| Samenhang met onafhankelijke ankers | Kandidaat en zekere andere identificaties naar gedeelde routes | Sluit de query-identiteit en haar aliassen uit; verwissel ankers als negatieve controle. |
| Reactierol en enzymsteun | Kandidaat naar substraat/product, reactie, enzym en organisme | Bewaar reactierichting en bewijsniveau; een EC-klasse is geen unieke substraatidentificatie. |
| Massa-consistente omzetting | Query-precursor/adduct en een bekende omzetting naar een producthypothese | Gebruik geen exacte massa van het verborgen antwoord als invoer. |
| Orthologie en structuurcontext | Eiwitaccessie naar familie, structuur en onderbouwde functie | Structurele overeenkomst en betrouwbaarheid worden niet gelijkgesteld aan activiteit. |
| Dekking en onzekerheid | Beschikbare bronkoppelingen naar een expliciet beschikbaarheidsmasker | Een ontbrekende annotatie is geen bewezen biologische afwezigheid. |

Chemische identiteit wordt in meerdere kolommen bewaard. De officiële metriek gebruikt de voorgeschreven stereovrije, tautomeergecanonicaliseerde connectiviteitssleutel. Voor biologische koppelingen blijven ook volledige InChIKey, stereochemie, oorspronkelijke bron-ID en transformatiestappen beschikbaar. Daardoor wordt een grove metricmatch niet stilzwijgend een specifieke enzym-substraatclaim.

Ook pathway-kenmerken kunnen informatie lekken. Wanneer een pathwayvector uit alle bekende leden is opgebouwd, moet worden gecontroleerd of de evaluatie-identiteit daarin is terug te vinden. Voor een zelfstandige generalisatieclaim worden splits per identiteit gemaakt en geleerde aggregaties binnen de trainingsfold opgebouwd. Een splitsing van losse verbinding-pathwayparen hoeft onbekende molecuulidentiteiten niet af te zonderen; het precieze publicatieprotocol wordt tegen de gedownloade code gecontroleerd voordat het wordt overgenomen.

Wanneer de CASMI-query geen organisme-informatie bevat, wordt geen plant, bacterie of schimmel als feit ingevuld. Een taxonomische verdeling uit onafhankelijke ankers blijft een schatting met onzekerheid. Het spectrum blijft de primaire chemische aanwijzing. Voorspelde spectra worden apart gelabeld; een pathwayannotatie of AlphaFold-structuur wordt niet als een gemeten spectrum geteld.

## Lessen uit de laatste spectrale proeven

De C1- en C1b-prototypes voegden een begrensde CAS9-correctie toe aan een vast E5-recept. Op 1.200 trainingsidentiteiten en 300 hergebruikte DEV-identiteiten zijn zes armen onderzocht. De hoogste trainingsdelta was +0,001412 MRR@25, maar de bijbehorende DEV-delta was -0,000713. Geen variant haalde de vooraf vereiste +0,004; beide opgeslagen keuzes behouden de basisfallback.

Twaalf CPU-tests slagen, de 72 kenmerkbestanden kwamen overeen met hun oorspronkelijke hashmanifest en een herhaling reproduceerde de modelparameterbestanden en scoreverschillen. De optimalisatie van alleen de correctiestap gaf op een synthetische fixture 8,009 naar 0,195 seconde met exact gelijke scores. Deze meting is geen volledige CASMI-runtime en bewijst evenmin een nieuwe officiële score. Deze negatieve en beperkte uitkomsten blijven onderdeel van de paper.

## Dagelijkse uitvoering en bewijsvoering

De dagelijkse cyclus bestaat uit onderzoek, releasecontrole en paperonderhoud. De aansturing draait in een eigen Git-clone met een werkende shellsandbox op de Mac; model- en data-experimenten blijven op node2, Kaggle of Colab. Een wakelock ondersteunt de doorlopende aansturing. De controller registreert pogingen, resultaten en blokkades, voorkomt overlappende cycli en stopt bij de via de Kaggle-API geverifieerde competitiedeadline van 14 december 2026 om 23:59 UTC.

Het doel is dagelijks een nieuwe gecontroleerde inzending binnen het gezamenlijke quotum. De bouwer blijft de indiener en een andere reviewer moet GO geven voor de exacte notebookhash en versie. Bronbeleid, uitsluitingen, uitvoertijd, 400 verwachte query-ID's, geldige kandidaten, claim, lock en dry-run blijven releasevoorwaarden. Een kandidaat zonder geldige controles krijgt geen verzonnen inzendbewijs om het dagdoel af te vinken. Pending, gescoord en fout blijven verschillende toestanden.

De paper koppelt iedere nieuwe conclusie aan bron, versie, noemer, metriek, onzekerheid, platformstatus en bewijsbestand. Resultaten uit de literatuur, ontwikkelproeven, officiële scores en historische verwachtingen blijven gescheiden. Voor M4 zijn achtereenvolgens bron- en licentieaudit, reproductie van de relevante representaties, feitelijke overlap met kandidaten en groepsgewijze ablaties nodig. Er wordt niet opnieuw gestart met een algemeen advies dat de al aanwezige bestanden negeert.

## Bronnen en bewijsbestanden

- Huckvale ED en Moseley HNB. Predicting the pathway involvement of metabolites annotated in the MetaCyc knowledgebase. DOI: https://doi.org/10.1186/s12859-025-06358-z.
- Oorspronkelijk gegevensitem: https://doi.org/10.6084/m9.figshare.27317163; metadata: https://api.figshare.com/v2/articles/27317163.
- Huidige implementatie en technische audit: `experiments/daily_cycle_20261201/inspect_metacyc.py` en de bijbehorende remote `audit.json`.
- C1/C1b: `reports/c1_residual_20261201/RESULTAAT.md`, `report.json`, `increment_report.json` en `execution_metadata.json`.
- Historische attributie: hoofdstuk 126 en de officiële V22-ablatiedossiers. De actuele 0,381 is een officiële referentiescore, geen aan MetaCyc of AlphaFold toegeschreven opbrengst.
