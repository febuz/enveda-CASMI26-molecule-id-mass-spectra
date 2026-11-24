# De datasets: samenstelling, herkomst en valkuilen

## Waarom de data een eigen hoofdstuk krijgen

In de meeste verslagen van machine-learningwedstrijden staan de modellen centraal en worden de data in een alinea afgehandeld. Voor deze wedstrijd zou dat het belangrijkste deel van het verhaal weglaten. De grootste verbetering in dit project, de stijging van 0,177 naar 0,263, kwam niet uit een nieuw model, maar uit een ander gebruik van gegevens die al beschikbaar waren: een referentiebibliotheek met acht keer zoveel spectra, en een rangschikker die een directe bibliotheektreffer leerde vertrouwen. De vraag welke data er zijn, waar ze vandaan komen, wat ze wel en niet representeren, en hoe ze de toetsing kunnen misleiden, bepaalt in deze wedstrijd meer dan de keuze tussen architecturen.

Dit hoofdstuk beschrijft elke gegevensbron die in de inzending wordt gebruikt of die voor de ontwikkeling is onderzocht, met de gemeten omvang, de herkomst en licentie, en de specifieke valkuilen die zij met zich meebrengt.

## De wedstrijddata

### De trainingsset

De organisatie levert één grote trainingsset met 2.539.608 tandemmassaspectra. Elk spectrum heeft een lijst van fragment-m/z-waarden met genormaliseerde intensiteiten, een precursormassa, een adduct, een ionisatiemodus, en voor een deel van de spectra een botsingsenergie en een instrumenttype. Elk spectrum is gekoppeld aan een structuur, gegeven als genormaliseerde SMILES, als molecuulformule en als de eerste veertien tekens van de InChIKey.

De spectra beschrijven ongeveer 275.810 verschillende structuren, gemeten aan de ruwe InChIKey-sleutel. Gemiddeld zijn er dus ruim negen spectra per structuur, maar die verdeling is zeer scheef: veel structuren hebben één of twee spectra, sommige honderden, gemeten bij verschillende energieën, adducten en instrumenten.

De trainingsset is een samenvoeging van een aantal bronbibliotheken, aangegeven in een kolom met de bronnaam. Twee daarvan zijn voor deze wedstrijd bijzonder.

**enveda-np-examples** bevat natuurproducten die door de organisator op hetzelfde type instrument zijn gemeten als de testset: een timsTOF met ionmobiliteit. Het gaat om enkele honderden structuren. Deze bibliotheek is het dichtst bij de verborgen testset, en de structuren hebben bijna allemaal ook spectra in andere, openbare bibliotheken.

**enveda-180** werd in de eerste analyses van dit project, op basis van de naam, voor een kleine bibliotheek gehouden. Een meting tijdens het bouwen van het vingerafdruknetwerk liet zien dat de twee enveda-bibliotheken samen 183.191 verschillende structuren bevatten, twee derde van alle structuren in de trainingsset. Een groot deel daarvan heeft geen spectrum in enige andere bibliotheek. Voor de toetsing is dit van groot belang: deze structuren zijn de beste beschikbare benadering van testmoleculen zonder openbaar spectrum.

Een volledige taxonomische uitsplitsing van deze 275.810 trainingsidentiteiten, alle validatiesets en de daarop herkende moleculen (gekoppeld aan LOTUS, NPAtlas, COCONUT en `enveda-180`) is opgenomen in hoofdstuk 110, inclusief de gevolgen voor vervolgdata-uitbreidingen en methodiekkeuze.

De overige bronnen zijn openbare spectrale bibliotheken, waaronder MassBank, GNPS, MoNA en de bibliotheek van Pluskal en collega's. Een controle tijdens het samenstellen van een onafhankelijke toetsset liet zien hoe sterk die overlap is: van 144.692 doorzochte MassBank-records hadden er 89.798 een structuur die ook in de trainingsset voorkomt.

### De zichtbare testset

De zichtbare testset bevat 1.213 spectra van 400 moleculen, gemiddeld ruim drie spectra per molecuul. De precursormassa's liggen tussen 245 en 460. Er komen zeven adducten in voor: [M+H]⁺, [M+Na]⁺, [M+K]⁺, [M+NH₄]⁺, [M−H]⁻, [M+Cl]⁻ en [M+CH₂O₂−H]⁻.

De organisatie vermeldt dat deze set een plaatsvervanger is, getrokken uit de trainingsdata. Bij de beoordeling wordt het notebook uitgevoerd op een verborgen testset met andere moleculen. De zichtbare set is daarom geschikt om te controleren of het notebook technisch werkt, en ongeschikt om modellen op te kiezen. Een forumdeelnemer meldde twee inzendingen te hebben verspild aan het analyseren van de zichtbare set, voordat dit punt duidelijk werd.

In dit project wordt de zichtbare set uitsluitend gebruikt voor twee dingen: de verdeling van het aantal spectra per molecuul en van de adducten, waarmee de queries in de toetsopzet worden samengesteld, en de technische uitvoeringscontrole van het notebook. Er wordt nooit een model of drempel op gekozen.

## Openbare structuurdatabases

### COCONUT

COCONUT is een openbare database van natuurproductstructuren, met een CC0-licentie. De in dit project gebruikte versie van november 2026 bevat 479.689 structuren. Samen met de structuren uit de trainingsset vormt zij de kandidatencatalogus: voor elk testmolecuul worden alle structuren uit deze twee bronnen binnen de massatolerantie als kandidaat beschouwd.

De rol van COCONUT is het vergroten van de dekking. Een testmolecuul zonder spectrum in de trainingsset kan alleen worden gevonden als zijn structuur in de catalogus staat. De toetsopzet liet zien hoe beperkend dit kan zijn: van de 197 structuren uit de enveda-180-bibliotheek zonder openbaar spectrum stond er geen enkele in COCONUT. Synthetische of zeldzame structuren die niet als natuurproduct zijn gecatalogiseerd, vallen hier buiten.

### PubChem

PubChem is de grootste openbare structuurdatabase, met meer dan honderd miljoen structuren. In dit project is een massavenster-doorzoeking van 18 miljoen PubChem- en COCONUT-rijen uitgevoerd, waarmee op een diagnostisch panel 201 in plaats van 135 van 332 structuren werden teruggevonden. Toch is PubChem niet in de inzending opgenomen. De reden ligt in ervaringen van andere deelnemers: het toevoegen van PubChem-kandidaten verlaagde in meerdere gerapporteerde gevallen de score op het leaderboard, omdat het per testmolecuul honderden tot duizenden extra isomeren toevoegt, die de juiste structuur naar beneden drukken, terwijl maar weinig testmoleculen alleen in PubChem voorkomen. Of dit voor ons systeem ook geldt, is een open vraag die op de toetsopzet kan worden onderzocht, en die in hoofdstuk 99 als verder onderzoek staat.

## Afgeleide datasets

De inzending gebruikt een aantal datasets die in dit project uit de bovenstaande bronnen zijn afgeleid. Elk heeft een manifest met de hash van elk bestand en een verwijzing naar de uitvoering waarin het is gemaakt.

**De meervoudige referentiebibliotheek.** Uit de trainingsset worden per structuur en ionisatiemodus maximaal drie spectra gekozen, volgens een vaste voorrangsregel: eerst de enveda-bibliotheken, daarna de bibliotheek van Pluskal, daarna de overige, en binnen elke groep de spectra met een botsingsenergie het dichtst bij 30 elektronvolt. Dat levert 1.024.092 spectra op. Elk spectrum wordt opgeslagen als ijle vector van ongeveer 48.000 vakken voor de cosinuszoektocht, en daarnaast als compacte lijst van maximaal 64 pieken voor de entropie-overeenkomst.

**De structuurcache.** Voor elke structuur in de catalogus is de wedstrijdsleutel vooraf berekend. Dit is de duurste chemische berekening in de keten, en de cache maakt haar tijdens de inzending vrijwel gratis. De cache bevat uitsluitend structuurinformatie.

**De klassengesimuleerde panelen.** Voor de toetsing en voor het trainen van de klassengemengde rangschikker zijn kandidaatpanelen berekend voor enkele duizenden structuren uit de enveda-bibliotheken, in drie gesimuleerde klassen en, voor de evaluatie, in een schone en een verstoorde conditie. Hoofdstuk 42 beschrijft de opbouw.

**De getrainde modellen.** De vingerafdruknetwerken zijn getraind op alle trainingsspectra, behalve die van de structuren die de toetsopzet in welke rol dan ook gebruikt. De klassengemengde rangschikker is getraind op het trainingsdeel van de panelen. De bevroren productierangschikker uit de eerste versie is getraind op 156 structuren en blijft als kenmerkleverancier in de keten.

## Valkuilen die in deze data schuilen

Vier eigenschappen van de data hebben in dit project tot misleidende metingen geleid, of hadden dat kunnen doen.

**Berekende in plaats van gemeten precursormassa's.** In een deel van de openbare bibliotheken is de precursormassa uit de structuur berekend en niet gemeten. De afwijking tussen precursormassa en structuurmassa is dan vrijwel nul, terwijl zij op een echte meting enkele ppm bedraagt. Een rangschikker die op zulke data wordt getraind, kan leren dat een perfecte massa-overeenkomst de juiste structuur aanwijst. Op het externe ontwikkelpanel was de mediane afwijking voor de juiste kandidaat 0,04 ppm, op de wedstrijddata 1,95 ppm. Een eerdere rangschikker legde 56 procent van zijn informatiewinst bij dit kenmerk. De oplossing is het kenmerk weg te laten of grof te discretiseren, en te toetsen op data met realistische meetfouten.

**Bekendheid als verborgen variabele.** Stoffen in openbare bibliotheken zijn per definitie stoffen die iemand heeft gemeten, en vaak stoffen die veel worden bestudeerd. Alles wat met bekendheid samenhangt, zoals het aantal vermeldingen in PubChem of de aanwezigheid in een gecureerde database, lijkt op een validatieset van bibliotheekstoffen een sterke voorspeller. Op testmoleculen zonder openbaar spectrum valt dat voordeel grotendeels weg. Een forumdeelnemer mat het verschil: een populariteitsprior was op een validatieset van bibliotheekstoffen 0,50 MRR waard en op het leaderboard 0,075.

**Duplicaten onder verschillende namen.** Dezelfde structuur kan in verschillende bronnen met een andere schrijfwijze, een andere tautomere vorm of een andere stereochemische aanduiding voorkomen. De wedstrijd vergelijkt op de eerste veertien tekens van de InChIKey na tautomeercanonisatie zonder stereochemie. Wie validatie-identiteiten op een andere sleutel uitsluit, laat aliassen van de ware structuur in de bibliotheek achter. In dit project gebeurt elke uitsluiting zowel op de ruwe sleutel als op de wedstrijdsleutel, en voor structuren met dezelfde molecuulformule wordt de wedstrijdsleutel expliciet berekend.

**Overlap met voorgetrainde modellen.** Externe modellen zoals DreaMS, MIST en FIORA zijn getraind op openbare spectra. Een deel van de structuren in onze toetssets kan in hun training hebben gezeten. Een model dat zo'n structuur goed herkent, toont dan geherkende, geen gegeneraliseerde kennis. Voor de eigen modellen in de inzending is dit uitgesloten door de expliciete uitsluiting. Voor externe modellen kan het niet worden uitgesloten, en daarom worden hun bijdragen alleen als aanvullend en met dit voorbehoud gerapporteerd.

## Licenties en toegestaan gebruik

De wedstrijdregels staan het gebruik van externe data en modellen toe, mits zij openbaar beschikbaar zijn. De organisatie verduidelijkte in het forum dat de trainingsset als openbaar te beschouwen is, omdat zij uit openbare bibliotheken is samengesteld, en dat artefacten die alleen via de trainingsset een niet-commerciële beperking erven, mogen worden gebruikt. Openbare databases zoals PubChem en COCONUT zijn eveneens toegestaan. Commerciële bibliotheken zoals die van NIST zijn uitgesloten.

Voor elke afgeleide dataset is de licentie van de bron vastgelegd. COCONUT valt onder CC0. Bij de samenstelling van een onafhankelijke toetsset uit MassBank zijn 42.057 records uitgesloten omdat hun individuele licentie hergebruik niet expliciet toestond. Dat laat zien dat ook binnen een openbare bibliotheek de licenties per record kunnen verschillen.

## Wat deze data wel en niet kunnen beantwoorden

De beschikbare data beantwoorden de vraag hoe goed een systeem bekende structuren kan terugvinden in een vaste catalogus, gegeven spectra van een bepaald instrumenttype. Zij beantwoorden niet de vraag hoe goed een systeem werkelijk onbekende structuren kan voorstellen. Elke structuur in de toetsing staat ergens in een database, en de toetsing meet ordening binnen een gegeven kandidatenlijst plus de kans dat de juiste structuur in die lijst zit.

Voor de wedstrijd is dat precies de juiste vraag, omdat ook de wedstrijd een kandidatenlijst van maximaal 25 structuren beoordeelt. Voor de toepassing in een laboratorium, waar een werkelijk nieuw natuurproduct moet worden opgehelderd, is het een beperking die expliciet benoemd moet blijven. Hoofdstuk 99 beschrijft hoe generatieve methoden, die structuren voorstellen in plaats van ze uit een catalogus te kiezen, die grens zouden kunnen verleggen.
