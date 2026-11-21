# De route naar de top van het klassement

## Waar de punten vandaan moeten komen

Met twee scores op het publieke klassement, 0,177 voor de productieversie en 0,263 voor V4, en met de metingen per klasse uit de toetsopzet, is een ruwe boekhouding van de wedstrijdscore mogelijk. Onder de aanname dat stoffen van klasse 3 in onze huidige catalogus niet te vinden zijn, komen de twee leaderboardpunten overeen met ongeveer een kwart van de test in klasse 1 en een vijfde in klasse 2. De resterende ruim vijftig procent valt in klasse 3.

Voor V4 levert dat de volgende verdeling op. Klasse 1, met een gemiddelde reciproke rang van ongeveer 0,74, draagt ruwweg 0,18 bij aan de score. Klasse 2, met ongeveer 0,40, draagt 0,08 bij. Klasse 3 draagt vrijwel niets bij. Samen is dat de gemeten 0,263.

De openbare notebooks scoren rond 0,49, en de gouden grens ligt rond 0,50. Zelfs met een perfecte score in klasse 1 en een sterke verbetering in klasse 2 komt een systeem dat in klasse 3 niets scoort niet boven ongeveer 0,35. De top van het klassement moet dus in klasse 3 een substantiële score halen. Dat betekent dat de juiste structuur voor een groot deel van die moleculen wel in de kandidatenlijst van de sterkste teams staat, en dat zij die structuur ook redelijk hoog weten te plaatsen.

Deze redenering verschuift de vraag. Het gaat niet primair om een beter model voor de moleculen die we al vinden, maar om het vinden van moleculen die we nu helemaal missen, en om het juist ordenen van de kandidaten die daarbij binnenkomen.

## Wat de sterkste openbare pijplijn anders doet

De openbare notebooks die rond 0,49 scoren, zijn omhulsels rond een bevroren basispijplijn die op 0,465 scoorde. Die basispijplijn is als gecodeerd notebook in de openbare versies opgenomen en kon voor deze analyse worden ontleed. Zij combineert vier onderdelen die in dit project ontbraken.

**Een documentatieprior.** Voor elke kandidaat wordt een maat berekend voor hoe goed de stof in PubChem is gedocumenteerd: de logaritme van één plus het aantal substantierecords, plus de logaritme van één plus het aantal gekoppelde PubMed-artikelen. Die maat wordt met een gewicht van 0,15 opgeteld bij een gestandaardiseerde spectrale score. De achterliggende waarneming is opvallend. Onder alle PubChem-structuren binnen 10 ppm van de juiste massa is de juiste structuur bij 66 procent van de natuurproducten uit het panel de best gedocumenteerde. Bij andere trainingsmoleculen is dat slechts 2 procent. De testmoleculen komen uit biologische extracten, en natuurproducten in extracten zijn vaak bekende, veel bestudeerde stoffen.

**Een PubChem-kanaal.** Naast de kandidaten uit de trainingsset en COCONUT doorzoekt de pijplijn een PubChem-laag van ruim 105 miljoen structuren op massa, en ordent de structuren met de juiste formule op een combinatie van vingerafdrukovereenkomst en documentatieprior. Een sterk kandidaat uit dit kanaal kan onder strikte voorwaarden naar de eerste plaats worden verplaatst. Dit is de route waarlangs stoffen buiten onze catalogus kunnen worden gevonden.

**Een vingerafdruknetwerk op alle data.** De openbare FPNet is op de volledige trainingsset getraind. Een openbare, foldveilige versie laat zien wat zo'n netwerk werkelijk kan. Op identiteiten die het nooit heeft gezien, plaatst het de juiste structuur bij 68 procent van de moleculen op de eerste plaats binnen de kandidaten van de juiste massa. Op ongeziene natuurproducten uit het panel is dat 33 procent. Op structuren die het wel heeft gezien, is het 97 procent. Dat laatste getal illustreert waarom een score op geziene moleculen weinig zegt.

**Voorwaartse simulatie.** De voorspelde spectra van de beste kandidaten, met ICEBERG en GLACIER, worden vergeleken met het gemeten spectrum om de bovenste plaatsen te herschikken.

## De afweging tussen overnemen en zelf bouwen

Er zijn twee manieren om deze onderdelen te benutten. De eerste is de openbare pijplijn integraal overnemen en daarop verder bouwen. Veel teams doen dat: honderden teams staan op precies dezelfde publieke score van 0,492. De tweede is de onderdelen afzonderlijk in het eigen systeem opnemen en elk ervan toetsen.

Voor de tweede route pleiten drie argumenten. Het eerste is methodologisch. De openbare lijn is grotendeels op het publieke klassement geoptimaliseerd, dat slechts ongeveer 130 moleculen bevat. Een forumbijdrage documenteerde dat geen van de latere toevoegingen met kruisvalidatie was bevestigd. Bij de overgang naar het private klassement, met de overige moleculen, kan een deel van die winst verdwijnen. Een team dat elk onderdeel op een toetsopzet heeft getoetst, die zelf door het klassement is bevestigd, heeft daar een voordeel.

Het tweede argument is inhoudelijk. Het eigen systeem heeft inmiddels een onderdeel dat de openbare lijn niet in deze vorm heeft: een gemeten, klassenafhankelijke behandeling van directe bibliotheektreffers, met een bibliotheek van ruim een miljoen spectra. Of de openbare lijn klasse 1 even goed behandelt, is niet bekend. Twee systemen met verschillende sterktes kunnen samen meer opleveren dan elk afzonderlijk.

Het derde argument is wetenschappelijk. Deze monografie wil kunnen uitleggen waarom elk onderdeel werkt. Een overgenomen pijplijn met tientallen handmatig afgestelde regels laat zich moeilijk zo verantwoorden.

De keuze is daarom de onderdelen van de openbare lijn één voor één op te nemen, te beginnen met de onderdelen waarvan de verwachte winst het grootst en de toetsing het eenvoudigst is.

## De volgorde van de stappen

**Stap één: de documentatieprior.** Dit is de goedkoopste toevoeging, omdat de prior voor de bestaande kandidatencatalogus al als openbare tabel beschikbaar is. V5 is daarom gedefinieerd als V4 met de prior toegevoegd: een gestandaardiseerde fusiescore plus 0,15 maal de prior, met de regel voor sterke bibliotheektreffers ongewijzigd bovenaan. De toetsopzet kan deze stap niet beoordelen, omdat haar moleculen uit bibliotheken komen en daardoor juist goed gedocumenteerd zijn. Een prior die met bekendheid samenhangt, zou er onterecht sterk uitzien. Het oordeel komt daarom van het klassement. Vóór de inzending is een verwachtingsvenster van 0,243 tot 0,383 vastgelegd.

**Stap twee: de klassengemengde rangschikker met vingerafdrukkenmerken.** Dit is de stap die de toetsopzet wel kan beoordelen, omdat zij de ordening binnen een gegeven kandidatenlijst betreft. Een rangschikker die op alle drie de klassen is getraind, kan leren wanneer een sterke bibliotheektreffer de juiste identiteit is en wanneer een isomeer met een gelijkend spectrum. De vaste regel van V4 kan dat onderscheid niet maken: in de trainingsdata van de toetsopzet kost zij in klasse 2 en 3 ongeveer 0,17 aan reciproke rang, tegenover een winst van 0,17 in klasse 1.

**Stap drie: het PubChem-kanaal.** Voor moleculen zonder sterke bibliotheektreffer worden kandidaten uit de PubChem-laag gehaald, binnen 5 ppm, geordend op de vingerafdrukovereenkomst van het eigen netwerk plus de documentatieprior. De beste van deze kandidaten doorlopen dezelfde kenmerkberekening en rangschikker als de overige kandidaten. Dit is de stap die klasse 3 bereikbaar moet maken.

**Stap vier: verfijning bovenaan.** Voorwaartse simulatie van de beste twintig kandidaten, en het combineren van het eigen vingerafdruknetwerk met de foldveilige openbare netwerken.

Elke stap krijgt dezelfde behandeling: een vooraf vastgelegde verwachting, een meting op de toetsopzet waar die zinvol is, en een inzending als de verwachting dat rechtvaardigt. Zo wordt de afstand tot de top niet door gokken overbrugd, maar door een reeks gecontroleerde stappen, elk met een meetbare bijdrage.

## De eerste stap gemeten: de documentatieprior

Stap één is inmiddels op het klassement getoetst, in twee varianten tegelijk. V5 voegde alleen de documentatieprior toe aan V4: een gestandaardiseerde fusiescore plus 0,15 maal de prior. V5b voegde daar twee vlaggen aan toe, elk met gewicht 0,12. De eerste vlag geeft aan dat een spectrale bibliotheek de stof in PubChem heeft gedeponeerd, de tweede dat het een natuurproduct is. Beide inzendingen scoorden 0,284 op het publieke klassement, tegenover 0,263 voor V4. Dat is een stijging van 0,021, ongeveer acht procent relatief. Beide scores lagen binnen het vooraf vastgelegde verwachtingsvenster.

Twee conclusies volgen hieruit. De documentatieprior helpt ook op de verborgen test, al is de winst kleiner dan de 0,075 die een forumdeelnemer rapporteerde. Dat verschil is verklaarbaar: in V4 worden de stoffen met een directe bibliotheektreffer al door de regel voor sterke treffers bovenaan gezet, en juist voor die goed gedocumenteerde stoffen zou de prior anders het meest opleveren. De twee extra vlaggen voegden niets toe, want beide varianten scoorden exact gelijk. Voor de finale configuratie wordt daarom alleen de documentatieprior behouden. Elke extra instelling die op het publieke klassement geen meetbaar verschil maakt, is op het private klassement een risico zonder aangetoonde opbrengst.

Met drie punten op het klassement, 0,177, 0,263 en 0,284, is de reeks tot nu toe consistent met de verwachtingen die vooraf zijn vastgelegd. Dat is de basis waarop de volgende, grotere stap kan worden gezet: de klassengemengde rangschikker met de kenmerken van het vingerafdruknetwerk, die in de ontwikkelresultaten in klasse 2 en 3 ongeveer 0,2 aan reciproke rang toevoegde.

## Een tussenstap: twee systemen samenvoegen

De stappen hierboven bouwen het eigen systeem onderdeel voor onderdeel uit. Dat kost tijd, en de wedstrijd heeft een einddatum. Daarom is parallel een tweede route voorbereid: het beste openbare notebook en het eigen systeem samen laten draaien en hun antwoordlijsten volgens een vooraf vastgelegde regel samenvoegen.

**Waarom samenvoegen kan helpen.** De openbare pijplijn en het eigen systeem zijn op verschillende sterktes gebouwd. De openbare lijn heeft een PubChem-kanaal, een documentatieprior, voorwaartse simulatie en vele lagen herschikking. Zij vindt dus stoffen die het eigen systeem nooit in zijn kandidatenlijst krijgt. Het eigen systeem heeft een bibliotheek van ruim een miljoen spectra en een gemeten regel voor directe bibliotheektreffers. Daarmee is het in klasse 1 sterk. Als de fouten van de twee systemen deels onafhankelijk zijn, is een samengevoegde lijst beter dan elk van beide.

**De regel.** Voor elke kandidaat wordt een score berekend uit de plaats in beide lijsten:

  score = 0,6 / (3 + rang in de openbare lijst) + 0,4 / (3 + rang in de eigen lijst).

Een kandidaat die in een van beide lijsten ontbreekt, krijgt voor die lijst nul. Dit heet gewogen reciproque-rangfusie. Het openbare systeem krijgt het grootste gewicht, omdat het op het klassement veel hoger scoort. De constante 3 zorgt ervoor dat het verschil tussen rang 1 en rang 2 telt, maar niet alles beslist. Er geldt één uitzondering. Is de eigen eerste kandidaat zelf een sterke directe bibliotheektreffer, met een overeenkomst van minstens 0,7 met een referentiespectrum, dan komt die kandidaat op plaats 1 en de openbare eerste kandidaat op plaats 2. Kandidaten worden samengevoegd op de officiële wedstrijdsleutel: de eerste veertien tekens van de InChIKey, na tautomeernormalisatie en zonder stereochemie.

Deze regel is vastgelegd voordat er één fusieresultaat bestond. Er is niets aan afgesteld op het klassement. De verwachting is ook vooraf vastgelegd: een publieke score tussen 0,476 en 0,530. De ondergrens laat toe dat de fusie iets kost. De bovengrens ligt boven de gouden grens.

**Het tijdsprobleem.** Het eerste ontwerp liet het eigen systeem na de openbare pijplijn draaien. Bij nadere lezing bleek dat ontwerp onbruikbaar. De openbare pijplijn begrenst haar eigen stappen op 8,2 tot 8,8 uur na de start van haar sessieklok. Binnen de limiet van negen uur blijft daarna geen tijd over. In de verborgen herberekening zou het eigen systeem dus altijd zijn overgeslagen, en de "fusie-inzending" zou ongemerkt gelijk zijn aan de openbare. Een uitvoeringstest op de zichtbare data had dat niet laten zien. Die test is kort, en de openbare pijplijn rekent dan maar op twaalf moleculen.

Het ontwerp is daarom omgedraaid. Het eigen systeem draait eerst, met een vaste begroting van veertig minuten. Daarna volgen de openbare cellen ongewijzigd. Er is één ingevoegde regel, die de sessieklok van de openbare pijplijn op het echte begin van de sessie zet. Zo tellen alle tijdsbewakingen van de openbare pijplijn de tijd van het eigen systeem mee, en houden haar eigen stappen op tijd op. Tot slot volgt de fusie, met een harde deadline. Lukt zij niet op tijd, of faalt zij om een andere reden, dan blijft het openbare antwoord ongewijzigd staan.

Dit voorbeeld laat iets algemeens zien over het hergebruik van andermans pijplijnen. Een notebook dat uit vele lagen van verschillende auteurs bestaat, heeft impliciete aannames, hier over de beschikbare tijd. Die aannames zijn niet zichtbaar in de korte proefrun, maar beslissen wel over het resultaat van de echte herberekening. Wie zo'n pijplijn opneemt, moet haar tijdsbewaking lezen, niet alleen haar uitvoer.

**De proefrun.** De herziene versie van het fusienotebook draaide in vijftig minuten op een T4. Alle vooraf vastgelegde controles slaagden.

- Het eigen systeem leverde voor alle 400 voorbeeldmoleculen een lijst. In de proefrun deden het volledig 24 moleculen, de rest kreeg de eenvoudige bibliotheekscore.
- De verschoven sessieklok was zichtbaar in de uitvoer.
- De fusie verwerkte alle moleculen in minder dan drie seconden.
- Bij 20 moleculen was de eigen eerste kandidaat een sterke bibliotheektreffer. In 10 daarvan verving die het openbare antwoord op plaats 1.

De proefrun liet ook een knelpunt zien. Het eigen systeem besteedde 975 van zijn 1.501 seconden aan het voorbereiden van kandidaten en fragmentberekeningen voor alle moleculen. Dat gebeurde vóórdat de begroting werd bewaakt, ook voor moleculen die daarna toch de eenvoudige route kregen. Bij een verborgen test die veel groter is dan de voorbeeldtest, zou die voorbereiding de tijdslimiet van het eigen systeem kunnen overschrijden. Daarom bereidt het systeem kandidaten nu pas voor wanneer een molecuul aan de beurt is, binnen de begroting. De eenvoudige route gebruikt bovendien de bibliotheekkern op de grafische processor. Omdat de berekening per molecuul gelijk blijft, moet de uitvoer zonder tijdsdruk byte voor byte gelijk zijn aan V5. Een proefrun op de centrale processor controleert dat.
