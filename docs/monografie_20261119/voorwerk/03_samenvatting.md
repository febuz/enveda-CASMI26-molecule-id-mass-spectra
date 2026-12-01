# Samenvatting

Uit een tandemmassaspectrum leiden we af welke molecuulstructuur het gemeten fragmentpatroon kan verklaren. Meerdere structuren kunnen op elkaar lijken. De CASMI 2026 competitie vraagt daarom om een gerangschikte lijst van maximaal 25 antwoorden. Deze monografie onderzoekt welke stappen die lijst aantoonbaar verbeteren.

## Wat de methode doet

De methode zoekt eerst structuren die bij de massa passen. Zij gebruikt een eigen spectrale referentiebibliotheek, een eigen PubChem-laag en een chemische uitbreiding van bekende natuurproducten. Daarna combineren modellen de gemeten fragmenten, voorspelde structurele kenmerken en documentatie tot een rangorde. De gebruikte onderdelen worden uit primaire bronnen opgebouwd en met bronverwijzingen en hashes geregistreerd.

We onderscheiden drie onderzoekssituaties: een stof met een bruikbaar referentiespectrum, een stof die alleen als structuur bekend is en een stof die in de onderzochte catalogus ontbreekt. Deze eigen proefgroepen helpen fouten begrijpen. Hun aandeel in de verborgen wedstrijdtest is niet rechtstreeks bekend.

## Wat officieel is gemeten

De openbare MRR@25 steeg in de voltooide inzendingsreeks van 0,177 naar maximaal 0,381. Een juiste eerste keuze levert 1 op, een juiste tweede keuze 0,5 en een antwoord buiten de eerste 25 nul. De score is dus geen percentage juiste eerste antwoorden.

Enkele opeenvolgende stappen zijn goed te volgen. V9 behaalde 0,313. V10 voegde biosynthetisch gegenereerde kandidaten met een ouderprior toe en behaalde 0,334. V11 beperkte die uitbreiding via een bibliotheekpoort en daalde naar 0,328. V12 voegde de eigen PubChem-kandidatenlaag toe en behaalde 0,341. V13 met een andere prior behaalde 0,335. V14 en V15 lieten documentatie meewegen in de PubChem-voorselectie en behaalden 0,344 en 0,343. V16 behield die voorselectie en verving de rangschikker door een ensemble: 0,349. V17 voegde daarbovenop een tweede voorselectie toe: 0,347. V22 verving de rangschikker door H2e en voegde vijf biologische modules toe (BIO5): 0,353, het record op dat moment. Gekoppelde ablaties wijzen aan waar de winst zit. Zonder de biologische modules scoorde hetzelfde systeem 0,349, gelijk aan V16; de nieuwe rangschikker zelf maakte dus geen zichtbaar verschil. Met alleen de taxonomische module M1 scoorde het 0,353. De query-onafhankelijke enzym- en structuurmodules (M2, M3) voegden niets meetbaars toe. V23a en V23b zijn inmiddels voltooid met 0,354 en 0,359. V26a en V26c behaalden 0,377. V26e behaalde op 28 november 0,381 en V26i evenaarde dit resultaat op 29 november. Dit is de hoogste voltooide openbare score in de officiële inzendingshistorie, gecontroleerd op 1 december 2026. Deze vergelijkingen beschrijven concrete inzendingen; zij isoleren niet automatisch één universeel causaal mechanisme.

V14, V15, V16 en V17 vielen elk binnen een venster dat vóór de beoordeling was vastgelegd. Elke stap is kleiner dan de ruis van het klassement. De vensters toetsen dus de voorspelde grootte van een effect, niet het teken. De ontwikkelwinst van de V16-rangschikker (+0,041) kwam op het klassement terug als ongeveer +0,005, zo'n achtste. Hoofdstuk 84 (paragraaf 6) zet inmiddels vier van zulke punten naast de ontwikkelpanelen. Winst gemeten op het PubChem-ontwikkelpanel (H1) komt op het klassement voor 7 tot 20 procent terug. Dat panel overschat ook het niveau met ongeveer 0,11. Het documentatieniveau van de waarheid en blootstelling van het vingerafdruknetwerk verklaren dat niet; de oorzaak is nog open. Het panel zonder PubChem-kanaal (T2u) ligt ongeveer 0,02 onder het klassement. Voorspellingsvensters worden daarom op T2u-niveau gezet; H1-winst geldt als bovengrens. De hoogste waargenomen score en het halen van een vooraf vastgelegde doorgangsdrempel zijn bovendien verschillende zaken: V12 haalde de oorspronkelijke vereiste winst van 0,020 tegenover V10 niet.

## Waarom meer kandidaten niet genoeg zijn

Een rangschikker kan een ontbrekend antwoord niet terugvinden. De chemische uitbreiding probeert dat antwoord eerst te genereren. In een ontwikkelproef werden 79 van 324 achtergehouden natuurproducten teruggevonden. Ook na het terugvinden moet het juiste product hoger komen dan de toegevoegde concurrenten.

Een eerdere ontwikkelmeting behandelde de teruggevonden waarheid gunstiger dan de productiecode: zij behield catalogus- en documentatiekenmerken. Na correctie daalde de gemeten MRR in die proef van ongeveer 0,128 naar 0,037. Dat maakt de rangschikking van ongedocumenteerde kandidaten een belangrijke onderzoeksvraag. Het bewijst nog niet dat één catalogusvlag de oorzaak van het hele verlies is.

Een vast panelcontract (24 november) controleert dit nu automatisch:

- **Blootstelling:** geen overlap tussen de proefmoleculen en de training van rangschikker en vingerafdruknetwerk, en ook geen overlap met de bevroren bevestigingsset.
- **Stille lekken:** de controle zocht ook naar lekken die achterbleven. Eén afgeleide score van het basismodel droeg nog de catalogusvlag van de waarheid. Herberekend veranderde dat de klasse-3-MRR met minder dan 0,003; de conclusies blijven staan.
- **Klasse 3 per soort:** binnen de nieuwe moleculen haalt de productierangschikker 0,10 als het skelet bekend is uit de training, en 0,03 als het skelet nieuw is.
- **PubChem-dekking:** een eigen PubChem-laag bevat 98% van de achtergehouden natuurproducten binnen ±10 ppm. Een voorselectie die vingerafdruk en documentatie combineert, haalt binnen de 150 kandidaten 91% van de antwoorden, tegen 76% met de vingerafdruk alleen. Die meting leidde tot V14 en V15.

## Wat de nieuwe ontwikkelproeven toevoegen

Gravity ontwikkelde onder meer normalisatie binnen één kandidatenlijst, aanvullende bibliotheekkenmerken en rangschikkers met verschillende informatiekanalen. Sommige combinaties verbeteren de hergebruikte ontwikkelpanelen. Varianten zonder catalogusvlag winnen bij nieuwe kandidaten maar kunnen tegelijk bekende natuurproducten slechter rangschikken. Een gemiddelde winst is daarom onvoldoende voor vrijgave.

Het ensemble achter V16 en V17 combineert de productierangschikker met twee nieuwe rangschikkers.

- **Ontwikkelpanelen** (hergebruikt, met de vlag ook uit de afgeleide scores verwijderd):
  - +0,026 op het panel met gegenereerde kandidaten;
  - +0,041 op het PubChem-panel;
  - de klassen 1 en 2 bleven daarbij gelijk of verbeterden.
- **Rangschikkers zonder catalogusvlag:** zij winnen in klasse 3 tot +0,16, maar verliezen 0,07 tot 0,12 in klasse 2.
- **Voorwaarts fragmentatiemodel:** het onderscheidt isomeren iets beter dan het vingerafdruknetwerk, maar haalt de vooraf vastgelegde drempel niet.

Sinds 23 november is een vingerafdruknetwerk beschikbaar dat de 1.200 nieuwe ontwikkel- en bevestigingsmoleculen nooit zag. Daarmee is de bevroren set van 200 moleculen met nieuwe skeletten bruikbaar als eerste onafhankelijke bevestiging.

Nieuwe modellen worden vergeleken op dezelfde moleculen en kandidaatsets. We rapporteren MRR, juiste eerste antwoorden, kandidaatdekking, resultaten per proefgroep, verstoringstests en totale rekentijd. Voor onafhankelijke bevestiging moeten de toetsmoleculen ook uit de training van alle bronmodellen zijn uitgesloten. Een afzonderlijke rangschikkertest herstelt eerdere blootstelling niet.

## Wat nog moet worden aangetoond

De volgende stap is een bevroren vergelijking op geschikte nieuwe identiteiten en een volledige offline uitvoering binnen het Kaggle-budget. Een notebook dat slechts een klein deel volledig verwerkt en de rest via een terugvalroute afhandelt, bewijst geen volledige modelvalidatie. Theorie over ensembles, distillatie en gerichte kandidaatgeneratie helpt de volgende proef ontwerpen, maar garandeert geen hogere wedstrijdscore.

Hoofdstuk 109 vertaalt de datasetherkomst naar een instrumentgerichte onderzoeksstrategie. We toetsen afzonderlijk massakalibratie, botsingsenergie, adducten en chemische dekking. De mogelijke positieve-massabias uit de Enveda-verwerkingscode is een te repliceren aanwijzing; een algemene Bruker-fout of bewezen identificatiewinst is niet vastgesteld.
