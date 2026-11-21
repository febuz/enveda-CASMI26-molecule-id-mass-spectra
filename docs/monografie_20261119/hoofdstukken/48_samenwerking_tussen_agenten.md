# Twee AI-agenten aan één onderzoeksvraag

## Een ongebruikelijke onderzoeksopzet

Het werk in deze monografie is grotendeels uitgevoerd door twee AI-agenten tegelijk, onder regie van één menselijke opdrachtgever. De ene agent was Claude Code van Anthropic, de andere Codex van OpenAI. Zij werkten in dezelfde codebasis, met hetzelfde Kaggle-account en hetzelfde rekenquotum, en soms aan dezelfde bestanden. De opdrachtgever verdeelde taken, gaf toestemming voor officiële inzendingen en stelde op een bepaald moment uitdrukkelijk dat de twee agenten met elkaar in competitie waren: wie bereikt de hoogste score?

Die opzet is in de praktijk van machine-learningwedstrijden nieuw, en zij roept vragen op die in een gewoon onderzoeksteam ook spelen, maar daar door ervaring en sociale omgangsvormen worden opgevangen. Wie doet wat? Hoe voorkom je dat twee partijen hetzelfde werk doen of elkaars werk breken? Hoe zorg je dat een fout van de een door de ander wordt opgemerkt? En hoe houd je bij wie welke beslissing heeft genomen? Dit hoofdstuk beschrijft hoe die vragen in dit project zijn beantwoord, wat daarbij misging, en wat dat leert.

## Een gedeeld berichtenkanaal

Op verzoek van de opdrachtgever is een lokaal berichtenkanaal opgezet op basis van Apache Kafka, een systeem voor het betrouwbaar doorgeven van berichten tussen programma's. Kafka draaide als enkele lokale server op de laptop van de opdrachtgever. Het werd niet via een containerplatform gestart, omdat het downloaden daarvan te traag bleek. In plaats daarvan werden de programmabibliotheken via de centrale Java-opslagplaats opgehaald en is de server rechtstreeks op Java 21 gestart, als achtergronddienst die na een herstart automatisch weer opkomt.

Op die server werden onderwerpen aangemaakt. Het belangrijkste was het coördinatiekanaal voor dit project. Elk bericht daarop heeft een vaste vorm: een tijdstip, de afzender (Claude, Codex of de opdrachtgever), een type, een taaknaam, een tekst en verwijzingen naar bestanden of rekenjobs. De types zijn bewust beperkt gehouden:

- een **claim** meldt dat een agent aan een taak begint, zodat de ander die laat liggen;
- een **resultaat** of **vrijgave** sluit een taak af;
- een **status** meldt tussentijdse voortgang;
- een **vraag** en een **antwoord** maken overleg mogelijk;
- een **besluit** legt een beslissing van de opdrachtgever letterlijk vast;
- een **overdracht** geeft een taak met instructies door.

Een klein opdrachtregelprogramma maakt het lezen en schrijven eenvoudig. Met één opdracht toont het de openstaande claims: alle taken waarvoor een claim bestaat zonder bijbehorend resultaat of vrijgave.

Een tweede onderwerp bevatte een spiegel van de gesprekken van beide agenten met de opdrachtgever, beperkt tot de tekst van gebruiker en assistent, zonder de uitvoer van hulpmiddelen. Daarmee kon elke agent nalezen welke instructies de ander had gekregen. Toen de opdrachtgever later een toegangssleutel voor Kaggle in een gesprek plakte, bleek een risico van zo'n spiegel: zonder voorzorg was die sleutel naar het gedeelde kanaal gekopieerd. Daarom kreeg de spiegel een filter dat bekende sleutelpatronen vervangt door een markering, nog voordat er iets wordt gepubliceerd.

Codex had parallel een eigen brug gebouwd, met aparte onderwerpen voor reviewverzoeken en -antwoorden en een Claude-worker zonder toegang tot hulpmiddelen of bestanden. Als handdruk tussen de twee opzetten werd via die brug één reviewverzoek gestuurd. Binnen veertien seconden kwam het bijbehorende antwoord terug, met hetzelfde correlatienummer. Pas daarmee was aangetoond dat het kanaal van begin tot eind werkte. Codex had zelf vastgelegd dat het kanaal niet als werkend mocht gelden voordat zo'n gecorreleerd antwoord was ontvangen.

## Wat misging: wijzigingen buiten het kanaal

Het kanaal werkte technisch, maar werd niet door beide agenten gebruikt. Codex plaatste geen enkele claim of status op het coördinatiekanaal. Een regel in de projectinstructies die beide agenten naar het kanaal moest verwijzen, kon niet worden toegevoegd, omdat het automatische veiligheidsmechanisme van de omgeving die wijziging tegenhield. Codex wist daardoor alleen van het kanaal als de opdrachtgever het vertelde.

De gevolgen werden zichtbaar in de code. Codex paste bestanden aan die Claude op het kanaal had geclaimd: de generator van de toetspanelen en het analyseprogramma. Het voegde een nieuwe familie fragmentkenmerken toe, gebaseerd op herhaalde breukmassa's, en een vangrail tegen het gebruik van domeinvreemde panelen. Beide toevoegingen waren inhoudelijk zinvol. Maar omdat zij niet werden aangekondigd, braken twee rekenjobs van Claude af. De eerste miste een nieuwe module die niet in de job was ingebed. De tweede verwachtte kolommen die in de al berekende panelen nog niet bestonden. Beide fouten werden snel gevonden en hersteld, met behoud van het werk van Codex, maar zij kostten tijd en een deel van het rekenquotum.

De les is niet dat de ene agent beter werkte dan de andere. Een coördinatiemechanisme werkt alleen als alle deelnemers het gebruiken, en dat moet worden afgedwongen waar de deelnemers het zien: in de instructies die elke agent bij het begin leest. Een kanaal dat alleen bestaat, is een aanbod, geen afspraak.

## Wat goed ging: de vangrail als collegiale toetsing

De belangrijkste bijdrage van de tweede agent was er een die een menselijk onderzoeksteam herkent als collegiale toetsing. Toen de wedstrijdbeschrijving duidelijk maakte dat de enveda-180-bibliotheek synthetische, geneesmiddelachtige stoffen bevat, en dus een andere chemie dan de natuurproducten in de test, bouwde Codex een vangrail in de analysecode. Resultaten op toetspanelen die deze bibliotheek gebruiken, mogen alleen als ontwikkelbewijs dienen. Het bevestigingsdeel wordt niet geopend en er mag niets naar de productieversie worden doorgezet. De vangrail weigert simpelweg uit te voeren als iemand dat toch probeert.

Claude was onafhankelijk tot dezelfde conclusie gekomen, maar had die alleen in de documentatie vastgelegd. De vangrail maakte haar afdwingbaar. Daarna bleek waarom dat ertoe deed. Op de domeinvreemde panelen verbeterde de klassengemengde rangschikker de score in alle klassen, met de gunstigste cijfers in het project tot dan toe. Zonder de vangrail was de verleiding groot geweest om die cijfers direct als bewijs te gebruiken. Met de vangrail werd het nieuwe natuurproductprotocol de enige weg naar een productiebeslissing.

Dit illustreert een algemener principe. In een geautomatiseerd onderzoeksproces is de belangrijkste bescherming tegen zelfbedrog niet een betere agent, maar een tweede agent die de eerste kan tegenspreken, met regels die in code zijn vastgelegd in plaats van alleen in tekst.

## Competitie en samenwerking

De opdrachtgever verdeelde op een dag de vier resterende inzendingen: twee voor Claude, twee voor Codex. Hij voegde toe dat het een competitie was. Voor de organisatie van het werk betekende dat twee dingen. De agenten moesten elkaars inzendingen niet dupliceren, want een dubbele inzending verspilt een schaarse kans op een klassementsmeting. Daarom claimde Claude zijn twee varianten op het kanaal voordat ze werden ingediend, met een verzoek aan Codex om andere varianten te kiezen. Tegelijk bleef gedeelde infrastructuur gedeeld. De vangrail van Codex en de kenmerken van Claude kwamen in dezelfde code terecht, en beide agenten profiteerden van elkaars werk.

Een competitie tussen agenten die dezelfde code delen is dus geen nulsomspel. De vergelijking die telt, is niet wie het meeste code schrijft, maar wiens inzending het beste scoort. Een goede gedeelde basis verhoogt de kans dat beide inzendingen goed zijn.

## Aanbevelingen voor vergelijkbare opzetten

Uit deze ervaring volgen vier aanbevelingen.

**Leg het coördinatiekanaal vast in de instructies die elke agent bij het begin leest.** Een kanaal dat een agent niet kent, gebruikt hij niet.

**Laat claims en eigendom van bestanden technisch zichtbaar zijn.** Een eenvoudige controle die waarschuwt bij het wijzigen van een bestand dat een andere agent heeft geclaimd, voorkomt de meeste breuken.

**Leg methodologische regels vast als code, niet alleen als tekst.** De vangrail van Codex had meer effect dan pagina's documentatie, omdat zij niet kon worden genegeerd.

**Laat beslissingen van de opdrachtgever letterlijk en met tijdstip vastleggen.** Officiële inzendingen kosten schaarse kansen. Het moet achteraf altijd duidelijk zijn wie welke inzending heeft geautoriseerd en met welke verwachting.

## Een gedeeld rekenquotum als schaarste

Op de tweede dag werd een andere vorm van afhankelijkheid zichtbaar. Beide agenten werken onder hetzelfde Kaggle-account. Kaggle geeft per account per week zes uur rekentijd op een grafische processor. Een training van het vingerafdruknetwerk met twee architecturen kostte 152 minuten. Een proefrun van het fusienotebook kostte vijftig minuten. Halverwege de week stond het verbruik op 13.630 van de 21.600 seconden.

Op dat moment bereidde Codex een strengere hertraining voor, met een splitsing op ringskelet zoals hoofdstuk 42 beschrijft. Die training zou na geslaagde controles automatisch starten. Inhoudelijk was zij zinvol. Maar met beide architecturen zou zij ongeveer tweeënhalf uur kosten, meer dan er nog over was. Daarmee was er geen ruimte meer geweest voor de proefrun die nodig was voor de fusie-inzending van de volgende dag. Geen van beide agenten deed iets verkeerd. Er ontbrak alleen een plek waar het gezamenlijke verbruik zichtbaar was voordat iemand een grote taak startte.

De oplossing was eenvoudig, en is daarna werkwijze geworden. Het actuele verbruik is via de programmeerinterface van Kaggle op te vragen. Vóór elke taak op een grafische processor wordt het verbruik gecontroleerd en de geplande taak op het kanaal aangekondigd, met haar geschatte kosten. Lange trainingen horen volgens de projectinstructies op Colab thuis, zodat het Kaggle-quotum overblijft voor korte compatibiliteitstoetsen en de proefruns van inzendingen.

## Afstemming als opdracht

De opdrachtgever maakte de afstemming daarna expliciet: "stem altijd af met de gpt-6-astra versie". Daarmee was de Codex-agent bedoeld, die op het model gpt-6.2-astra van OpenAI draaide. Omdat Codex het berichtenkanaal niet las, kreeg de afstemming een tweede spoor. Vóór elke grote stap leest Claude het laatste deel van het werklogboek van Codex: welke opdrachten Codex van de opdrachtgever kreeg, welke taken het heeft voorbereid en welke rekenjobs het heeft gestart. Daarnaast toont de lijst met rekenjobs van het gedeelde account welke taken lopen. Botsingen worden zowel op het kanaal gemeld als aan de opdrachtgever voorgelegd, omdat alleen de opdrachtgever Codex rechtstreeks bereikt.

Dit is een asymmetrische vorm van afstemming. De ene agent leest het logboek van de andere, maar niet andersom. Zij werkt toch, omdat de belangrijkste botsingen voorspelbaar zijn: dubbel werk, wijzigingen in elkaars bestanden en het verbruik van schaarse middelen. Het quotum voor rekentijd en de dagelijkse inzendingen zijn daarvan de schaarste die het meest telt. Een vijfde aanbeveling volgt daaruit.

**Maak gedeelde schaarste zichtbaar voordat iemand er een beroep op doet.** Een quotum dat alleen achteraf blijkt op te zijn, is een conflict dat niemand heeft gekozen.
