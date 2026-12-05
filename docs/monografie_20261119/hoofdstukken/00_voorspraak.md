# Onderzoeksvraag en bijdrage

Een tandemmassaspectrum is een indirecte waarneming van een molecuul. De precursor en fragmenten beperken welke structuren mogelijk zijn, maar leggen de connectiviteit doorgaans niet uniek vast. Een zoekmethode moet daarom omgaan met meerduidige chemische informatie, onvolledige catalogi en een beperkt rekenbudget. In CASMI 2026 krijgt die opgave een concrete vorm: produceer voor ieder molecuul een gerangschikte lijst van maximaal 25 unieke identiteiten, waarna een verborgen heruitvoering de lijst beoordeelt.

De hoofdvraag van dit werk is welke verbinding van chemische beperkingen, geleerde representaties en gecontroleerde rangschikking de juiste identiteit aantoonbaar bereikbaar maakt en hoger plaatst. We onderzoeken die vraag als één inferentieketen. Daarmee wordt voorkomen dat een aantrekkelijk deelresultaat wordt verward met een betere identificatiemethode. Dezelfde structuur kan immers ontbreken uit de kandidaatset, aanwezig zijn maar laag eindigen, of door een uitvoeringsfout niet in het ingediende bestand terechtkomen.

## Een meetbaar onderscheid

We onderscheiden relevantie als exact kandidaatbereik, accuratie als kwaliteit van de rangorde en tijdigheid als gemeten uitvoering van de volledige keten. Bij een vaste populatie ontleedt MRR@25 zich in poolrecall maal gemiddelde reciproke rang gegeven aanwezigheid. Die identiteit maakt een praktische diagnose mogelijk. Zonder dekking helpt alleen herordenen niet; met dekking garandeert een groter aanbod nog geen betere rang. Een goed technisch ontwerp moet beide mogelijkheden kunnen onderscheiden.

Het eerste deel van de monografie verklaart welke informatie ionisatie, massa, fragmentatie en meetcontext leveren. Het tweede deel vertaalt die informatie naar kandidaten en kenmerken. De resultatenhoofdstukken beoordelen vervolgens de gevolgen van afzonderlijke en gecombineerde wijzigingen. De theoretische verdieping bespreekt uitbreidingen die pas na hun eigen controles als operationele verbetering kunnen worden beschouwd. Deze ordening geeft iedere technische bespreking een plaats in hetzelfde argument.

## De concrete bijdrage

De operationele bijdrage is een offline-identificatiesysteem met een controleerbaar chemisch identiteitcontract, gedeclareerde brongegevens, een meertrapskandidaatroute en een ensemble van rangschikkers. De methodologische bijdrage is de koppeling van die uitvoering aan identiteitsgescheiden panelen, expliciete blootstellingscontroles en afzonderlijke registratie van ontwikkelresultaten, uitvoeringstoetsen en officiële scores. De analyse van negatieve uitkomsten is daarbij even belangrijk als de hoogste score: zij laat zien waar een intern succes niet naar de competitie overdraagt.

De nieuwste vaste-pooldiagnose lokaliseert bovendien ruimte voor verbetering. In een klasse-3-stratum van 108 identiteiten buiten één training op exacte sleutel ligt de bestaande MRR op 0,23151 terwijl de waarheid bij 70 identiteiten al in de top60 voorkomt. Dat gegeven ondersteunt tegelijk betere isomeerdiscriminatie en onderzoek naar ontbrekende kandidaten. Het is geen bewijs voor een haalbare oracle-score, voor catalogusafwezigheid van het hele stratum of voor onafhankelijke bevestiging.

De onderzochte integratie van forwardmodellen, inverse fingerprints, biologische documentatie en CAS9 wordt vanuit die foutstructuur beoordeeld. Een extra model telt wetenschappelijk mee wanneer het op dezelfde queries andere relevante fouten corrigeert, niet omdat zijn architectuur groter is of zijn eigen benchmarkscore hoog. De expliciete interactie tussen toevoegingen maakt deze eis toetsbaar.

## Grenzen en leesafspraak

De monografie geeft geen universele oplossing voor structuuridentificatie uit MS/MS. Zij analyseert een afgebakende competitie en een reeks eigen ontwikkelpanelen. Een officiële totaalscore is niet dezelfde bewijssoort als een gecontroleerde ablatie. Een canonieke sleutel is een operationele chemische identiteit en geen volledige farmacologische gelijkheid. Een formulebegrensde generator is een onderzoeksroute zolang hij geen nieuwe exacte waarheden op een passend uitgesloten cohort terugvindt.

Actuele conclusies staan daarom in de samenvatting, het gedateerde modeloverzicht en hoofdstuk 97. Historische metingen behouden hun oorspronkelijke referentie en protocol. Hoofdstuk 45 verbindt beide niveaus door dezelfde grootheden en uitvoeringscontracten te gebruiken. Zo kan de lezer iedere voorgestelde verbetering volgen van informatiebron, via berekening en toets, naar de conclusie die de gegevens werkelijk dragen.
