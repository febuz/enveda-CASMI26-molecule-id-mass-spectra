# Verder onderzoek

## Geen voltooiing zonder externe toets

Een eerdere FIORA-studie op een panel van 256 identiteiten rapporteerde een kleine positieve verschuiving in MRR@25. De klassenaudit van 19 november liet echter zien dat de eerdere evaluatiepanelen kandidaatdekking garandeerden en de mogelijke verborgen-testklassen niet voldoende representeerden. Dat resultaat is daarom verkennend en geen bevestigde generalisatiewinst. De actuele bewijsstatus van de officiële inzending en de aanvullende klassenaudit staat in hoofdstuk 6. Deze slotsectie richt zich op de vragen die een volgende toets nog moet beantwoorden.

De eerste open vraag is kandidaatdekking. Een rangschikker kan een ontbrekende structuur niet op de juiste plaats zetten. Voor elk toetscohort moeten we daarom apart rapporteren hoeveel correcte structuren binnen het massavenster beschikbaar waren, hoeveel tot de eerste 25 kandidaten doordrongen en hoeveel uitsluitend door een uitbreiding van de catalogus bereikbaar werden. Een uitbreiding met publieke structuren kan de dekking verhogen en tegelijk de rangschikking moeilijker maken. De nuttige uitkomst is niet de grootste catalogus, maar een aantoonbare verbetering van de combinatie van dekking en volgorde op een buiten selectie gehouden cohort.

De tweede open vraag is meetconditie. De huidige voorwaartse simulatie gebruikt voor ondersteunde adducten een beperkte reeks native HCD-energieën. Ondersteuning voor negatieve modus, metaaladducten, meerladingsionen en gemengde energieconventies is onvoldoende aangetoond. Een gerichte meetcampagne zou voor een vooraf gekozen set van formulegelijke isomeren dezelfde precursor onder meerdere botsingsenergieën, polariteiten en waar mogelijk ionmobiliteitscondities meten. Per conditie moet worden geregistreerd of de onderscheiden pieken reproduceerbaar zijn. Daarmee kan blijken of de beste volgende stap een beter model is of een informatievere acquisitie.

De derde open vraag is overdracht tussen bronnen. Een model kan onbedoeld winnen omdat de testbron de meetstijl van zijn referentiebibliotheek deelt. Uit de bestaande projectdiagnostiek blijkt dat continue massa-afwijking sterk tussen cohorten kan verschillen. De oplossing is geen universele correctiewaarde, maar een protocol waarin hele bronnen of instrumentfamilies uit de selectie worden gehouden. Een model kan daarna pas als robuust gelden wanneer de winst niet afhankelijk blijkt van één reeds bekende bron. De groepsindeling moet op identiteit én chemisch skelet worden gecontroleerd. Een andere acquisitie van hetzelfde molecuul in training en toetsing is geen onafhankelijke generalisatie.

Een directe volgende retrievalproef vergelijkt de bestaande wortel-cosinus met gewogen en ongewogen entropy similarity op dezelfde bibliotheek en dezelfde query-identiteiten. De relevante onafhankelijke variabele is uitsluitend de spectrale overeenkomstfunctie; τ-gates, kandidaatruimte en rangfusie blijven in de primaire vergelijking vast. De resultaten moeten per foutklasse en per instrumentbron worden weergegeven. Een score die alleen klasse 1 verbetert kan waardevol zijn voor bibliotheekidentificatie, maar lost de ongedekte of spectrum-nieuwe gevallen niet op.

Een aanvullende methodevraag komt uit de astronomische molecuulspectroscopie: kan een kandidaatbeoordeling betrouwbaarder worden door meerdere verwachte fragmenten en hun energieprofielen als samenhangende hypothese te toetsen, terwijl detectiegrenzen, isobare overlap en gecorreleerde meetkanalen expliciet blijven? Hoofdstuk 16 maakt hiervan een overdraagbare maar begrensde onderzoeksopzet. De eerste proef moet een identiteits- en bron-gegroepeerde isomeerholdout gebruiken; het astronomische analogon zelf is geen resultaat en levert geen CASMI-score op.

Hoofdstuk 17 voegt drie concrete routes uit metabolomics, farmaceutische metabolietanalyse en proteomics toe: familie-gebaseerde netwerkfeatures, gerichte fragment-/neutral-loss-filters en chemisch valide onzekerheidskalibratie. Eerst is een ablatietest op de bevroren identiteitsgroepen nodig. Met name target-decoy/FDR-methoden mogen niet klakkeloos uit proteomics worden overgenomen: de chemische ruimte, ontbrekende kandidaten en constructie van realistische kleine-molecuuldecoys zijn wezenlijk anders. De methode moet op eigen entrapment-controles gekalibreerd worden voordat confidence-termen voor nieuwe moleculen worden gebruikt.

## Slaap als gecontroleerde hypothese

Het slaap- en droomraamwerk van Behrouz en collega's biedt een concreet experiment, geen rechtvaardiging om een model onbegrensd op eigen uitvoer door te trainen. De voorgestelde vier armen in hoofdstuk 7 houden architectuur, totale stappen, gegevensbudget en kandidaatcatalogus constant. Zij vergelijken nieuwe data alleen, gemeten replay, willekeurig geselecteerde synthetische oefenvoorbeelden en moeilijkheidsgericht geselecteerde synthetische voorbeelden. Een extra distillatievergelijking verandert alleen zachte labels van het eerdere model. De eerste toets gebeurt op een vastgezet ontwikkelcohort. De geselecteerde procedure krijgt vervolgens precies één nieuwe toets op een onaangeraakt cohort.

Een positief resultaat vereist tegelijk drie eigenschappen. Het moet de vooraf gekozen eindmaat verbeteren. Het moet de prestaties op oudere broncondities niet onevenredig verlagen. Het moet een gepaarde onzekerheidsanalyse over identiteiten overleven. Bij een negatieve uitkomst blijft de administratie van moeilijke en vergeten voorbeelden waardevol. Zij kan aangeven of het probleem komt door een onrealistische simulator, een slechte selectie van synthetische spectra of een fundamenteel informatieverlies in de meting.

## Quantumchemie en quantum machine learning

Voor de quantumchemische route ligt de prioriteit niet bij een groter aantal modellen. De huidige descriptors zijn berekend onder beperkte aannamen over protonering, geometrie en elektronentoestand. De volgende studie moet voor een kleine, vooraf gelote verzameling isomeren de gevolgen van deze aannamen zelf meten. Vergelijk een klassiek voorbereide geometrie met een elektronisch geoptimaliseerde geometrie. Varieer de protoneringsplaats binnen een gedefinieerde set. Onderzoek of de volgorde van descriptoren binnen dezelfde formule verandert. Alleen een descriptor die stabiel genoeg is en binnen die formulegroep aanvullende informatie draagt, verdient opname in een identificatiemodel.

Een quantum-feature-map of variational classifier is pas een volgende stap wanneer een zorgvuldig gematchte klassieke basislijn tekortschiet. De vergelijking moet gelijke invoerkenmerken, gelijke kandidaatlijsten en gelijke toetsidentiteiten gebruiken. Hardwaretests moeten shots, fouten en postprocessing vermelden. Een klassiek gesimuleerd circuit bewijst geen hardwarevoordeel. Een hardwaremeting die minder accuraat is dan een klassieke encoder kan toch informatief zijn over een toekomstige architectuur, maar mag geen voordeel voor de huidige CASMI-inzending claimen.

## Van competitie naar laboratorium

Een competitie heeft één verborgen eindscore. Een laboratorium heeft opeenvolgende beslissingen. Na de wedstrijd moet de methode worden getoetst met referentiestandaarden voor representatieve natuurproducten. De top-25-lijst wordt dan gekoppeld aan een actieplan. Bij hoge zekerheid kan een standaard of een onafhankelijke bibliotheekvergelijking volgen. Bij twee formulegelijke isomeren kan ionmobiliteit, chromatografische retentie, MSn of NMR worden gekozen. Bij onvoldoende kandidaatdekking volgt een gerichte structuurzoekactie of een nieuw geïsoleerd materiaal. De waarde van een rangmodel ligt dan niet alleen in de eerste naam die het geeft, maar ook in het verminderen van ongerichte vervolgstappen.

De komende vijf weken hebben daarom een eenvoudige wetenschappelijke beslisregel. Ieder nieuw onderdeel moet een vooraf benoemd foutmechanisme aanpakken, minstens één negatieve controle hebben en een onafhankelijk resultaat opleveren dat opgeslagen blijft. Een eventuele winnende Kaggle-uitkomst vormt dan een belangrijk empirisch resultaat. De paper kan vervolgens onderzoeken welke combinatie van meetfysica, bibliotheekdekking en leerregel die prestatie verklaart. Zonder dat bewijs blijft de juiste conclusie verder onderzoek.



## Energieprofielen, patroonherhaling en multiscale telling

De volgende methodische proef toetst of piekdetectiecounts over meerdere collision energies, fragment-onset en -survival, en formule-gebaseerde herhaalde neutral-loss-paden informatie toevoegen voor het rangschikken van formulegelijke kandidaten. De proef gebruikt kandidaat-conditionele scores, molecule identity/scaffold holdouts, een bevroren featureselectie, gepaarde bootstrap en een aparte officiële-scorekolom. Als de beschikbare CASMI-query slechts één energie bevat, beperken we de claim tot interne spectrumcounts en gebruiken we geen verzonnen energieprofiel.

Een tweede, nadrukkelijk exploratieve proef vergelijkt bezettingscounts bij meerdere massabinningschalen met eenvoudige controles zoals piekaantal en spectrale entropie. Eerst moet blijken dat de multiscale curve reproduceerbaar blijft bij redelijke wijzigingen in piekdrempel en instrumentbron. Een werkelijke Mandelbrot-iteratie wordt alleen getest met een vooraf vastgelegde spectrum-naar-complex-vlak afbeelding; zonder stabiele schaalwet of onafhankelijke rangwinst stoppen we die lijn. Elke winst moet de juiste structuurconnectiviteit voorspellen op ongeziene identiteiten; associatie met alleen een molecuulklasse telt niet als antwoordvalidatie.

## Eigen encoders en de meetbaarheid van het testdomein

Hoofdstuk 123 laat zes open vragen achter. Elke vraag heeft een concrete volgende meting:

1. **Een ontwikkelset met NP-chemie én timsTOF.** De huidige sets dekken elk maar één van beide assen. Kandidaat: de fpval-identiteiten van enveda-180 met NP-kenmerken, waarop de LB-kalibratie $t$ opnieuw wordt geschat.
2. **Kalibratie van $t$ voor instrumentwijzigingen.** Registreer elke LB-probe met de Δ op BLIND-timsTOF én op FRESHDEV/NP-DEV.
3. **Gating-modellen die overdragen.** Train rangschikkers op NP-achtige queries, met monotone beperkingen of een schadegrens, in plaats van op BLIND.
4. **Stabiel opschalen voorbij 30M parameters.** Lagere leersnelheid, langere opwarming, leersnelheid die per laag afneemt.
5. **Instrumentadaptatie.** Ontdooi alleen de laatste blokken en train op timsTOF/Bruker, met WiSE-FT en soups.
6. **Gesimuleerde NP-spectra en kenmerken over massa-haalbaarheid.** De eerste geven in de literatuur de grootste echte winst; de tweede zijn chemisch en niet geleerd, en daarmee waarschijnlijk minder domeinafhankelijk.

