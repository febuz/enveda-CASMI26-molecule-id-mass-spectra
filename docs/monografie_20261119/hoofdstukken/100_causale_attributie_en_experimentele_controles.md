# Causale attributie en experimentele controles

## De vraag achter een scoreverschil

Een modelwijziging kan de kandidaatset, de voorbewerking, de gewichten, de kanskalibratie en de beschikbare rekentijd tegelijk veranderen. Een hogere score na zo'n wijziging beantwoordt de vraag hoe de complete nieuwe versie op het gekozen beoordelingsdeel presteert. Om te verklaren welk onderdeel de verandering veroorzaakt, is een gerichte ingreep nodig. Dit hoofdstuk definieert de te schatten effecten, de relevante controles en de grenzen van de bestaande vergelijkingen.

De analyseeenheid is de molecuulidentiteit. Alle spectra van die identiteit worden gezamenlijk verwerkt volgens dezelfde aggregatieregel. Een classificatie van afzonderlijke spectrumrijen kan daarnaast nuttig zijn, maar heeft een andere noemer. Het vergelijken van twee versies vereist dezelfde identiteitspopulatie, dezelfde waarheidssleutel en dezelfde gepinde canonicalisatie. De gebruikte implementatie verwijdert stereochemie vóór tautomeercanonicalisatie en vergelijkt het connectiviteitsblok van de InChIKey onder RDKit 2026.03.3.

In eenvoudige woorden moet een eerlijke vergelijking twee antwoorden op dezelfde vraag naast elkaar zetten. Als de ene methode op moeilijke moleculen wordt beoordeeld en de andere op gemakkelijke moleculen, kan een scoreverschil door de toets ontstaan. Als beide dezelfde moleculen verwerken, kan het verschil nog steeds uit meerdere gelijktijdige softwarewijzigingen komen. Daarom hoort iedere vergelijking een expliciete interventie te hebben.

## Effectdefinitie op een bevroren panel

Laat $A=0$ de bevroren baseline voorstellen en $A=1$ de vooraf vastgelegde wijziging. Voor identiteit $i$ is $Y_i(A)$ de wederkerige rang van het eerste correcte antwoord, met nul wanneer de correcte identiteit buiten de eerste 25 antwoorden valt. Het gemiddelde gepaarde effect op het panel $P$ is

$$
\widehat{\tau}_P=\frac{1}{|P|}\sum_{i\in P}\bigl[Y_i(1)-Y_i(0)\bigr].
$$

In deze computationele setting kunnen beide potentiële uitkomsten voor hetzelfde gelabelde validatierecord werkelijk worden berekend. Er hoeft geen molecuul willekeurig aan slechts één versie te worden toegewezen. De noodzakelijke controle is dat beide uitvoeringen dezelfde informatie en hetzelfde rekenschema krijgen, behalve het onderdeel dat de interventie definieert. Toevalsbronnen, zoals modelseed en kandidaatvolgorde bij gelijke scores, worden vastgezet of gepaard herhaald.

De causale formulering geldt voor de ingreep op deze vastgelegde populatie en uitvoeromgeving. Zij impliceert geen overdracht naar een ander laboratorium, nieuwe chemische families of het verborgen private beoordelingsdeel. Voor overdracht moet de bron van het panel overeenkomen met de gewenste toepassing, of moet het effect afzonderlijk onder bron- en scaffoldverschuiving worden getoetst.

Een korte rekenoefening maakt het effect concreet. Voor drie moleculen verandert de correcte rang van respectievelijk 2 naar 1, 1 naar 2 en 10 naar 5. De gepaarde effecten zijn $+0.5$, $-0.5$ en $+0.1$. Het gemiddelde bedraagt $0.0333$. Het eerste paar trekt voordeel en nadeel exact tegen elkaar weg. De derde query levert de nettoverbetering. Het tellen van alleen gewonnen queries zou die afweging verhullen.

## Een causale kaart van de pipeline

De conceptuele graaf bestaat uit de volgende gerichte verbindingen. De meetbron beïnvloedt spectrumkwaliteit, adductverdeling, massa en het type chemische structuren. De structuur en meetcondities beïnvloeden het waargenomen spectrum. De kandidaatgenerator gebruikt precursorinformatie en beschikbare catalogi om een kandidaatset te vormen. De rangschikker gebruikt die set, het spectrum, modelgewichten en eventueel priors om scores te leveren. Rekentijd en resourcegrenzen beïnvloeden welke delen volledig worden uitgevoerd. De eindscore wordt bepaald door de volledige uitvoer, de waarheid en de gebruikte identiteitsmetric.

| Oorzaak | Tussenstap | Waarneembare uitkomst | Benodigde controle |
|---|---|---|---|
| Nieuwe databron | Meer kandidaten en nieuwe afleiders | Kandidaatrecall en uiteindelijke MRR | Bevroren scorer en dezelfde queries |
| Andere modelgewichten | Veranderde kandidaatvolgorde | MRR, top-1 en recall@25 | Dezelfde kandidaatset en preprocessing |
| Andere kanskalibratie | Andere relatieve kanaalschaal | Fusievolgorde en vervangingen | Dezelfde checkpoints en kalibratie alleen op train/DEV |
| Meer kandidaten | Meer featureberekeningen | Latency, uitval of fallback | Gelijk budget plus afzonderlijke volledige run |
| Andere bronmix | Andere moeilijkheidsgraad | Gewijzigd gemiddelde | Dezelfde identiteitspopulatie of expliciete herweging |
| Selectie op DEV | Keuze voor een gunstig ogende variant | Optimistisch gerapporteerde DEV-winst | Een onaangeroerd bevestigingspanel |

De tabel verbindt iedere verklaring met een meting. Een nieuwe catalogus kan tegelijk de kans verhogen dat het antwoord beschikbaar is en de kans verlagen dat het antwoord hoog eindigt. Het effect van die uitbreiding loopt via beide paden. Door alleen de kandidaatrecall te tonen wordt de tweede route onzichtbaar. Door alleen MRR te tonen blijft onduidelijk of falen door afwezigheid of door slechte ordening komt.

## Dekking en ordening als afzonderlijke mechanismen

Definieer $C_i(A)$ als één wanneer de ware structuur aanwezig is in de volledige kandidaatset van versie $A$. Definieer $R_i(A)$ als de rang na scoring. Omdat een afwezig antwoord nul bijdraagt, geldt exact

$$
\mathrm{MRR@25}(A)=\Pr\bigl(C(A)=1\bigr)\,
\mathbb E\!\left[\frac{\mathbb 1[R(A)\le25]}{R(A)}\;\middle|\;C(A)=1\right].
$$

De eerste factor is kandidaatdekking. De tweede factor beschrijft de kwaliteit van de rangschikking onder de queries waarvoor het antwoord beschikbaar is. Dit is een boekhoudkundige ontbinding, geen bewijs dat de factoren onafhankelijk zijn. Nieuwe kandidaten kunnen de samenstelling van de voorwaardelijke populatie veranderen.

Voor een ontwikkelpanel met 100 identiteiten kan een baseline bijvoorbeeld 60 antwoorden in de catalogus hebben en daarop een gemiddelde getrunceerde wederkerige rang van 0,50 halen. De totale MRR is dan $0.60\times0.50=0.30$. Een uitbreiding vindt 70 antwoorden maar laat de voorwaardelijke rangkwaliteit dalen tot 0,40. Dan wordt de totale MRR $0.70\times0.40=0.28$. De dekking nam toe terwijl het bruikbare eindresultaat verslechterde. De cijfers zijn didactisch en behoren niet tot een projectmeting.

Een directe uitbreidingstest gebruikt daarom drie gekoppelde populaties. De eerste omvat identiteiten die onder beide versies aanwezig zijn en meet verdunning van bestaande antwoorden. De tweede omvat alleen nieuw teruggevonden antwoorden en meet de kwaliteit van de nieuwe dekking. De derde omvat antwoorden die onder beide ontbreken en beschrijft het resterende bereikprobleem. Deze groepen worden op basis van kandidaatbeschikbaarheid gevormd en met hun volledige noemers gerapporteerd. Hun uitkomsten worden niet als onafhankelijke steekproeven samengevoegd.

## Beperkte causale lezing van V9 tot en met V13

De officiële publieke scores zijn 0,313 voor V9, 0,334 voor V10, 0,328 voor V11, 0,341 voor V12 en 0,335 voor V13. De referenties zijn respectievelijk 58699932, 58714147, 58726472, 58734466 en 58745805. Deze versiegebonden resultaten staan in hoofdstuk 94 en de indieningsbewijzen onder `reports/official_submission/`.

V10 tegenover V9 is de bedoelde vergelijking voor toevoeging van eenstapsuitbreiding met ouderprior. Het openbare verschil van +0,021 is het totale effect van de uitgevoerde versies op het publieke beoordelingsdeel. Het is geen afzonderlijke schatting van alleen chemische generatie, omdat kandidaatselectie en het gebruik van ouderinformatie onderdeel van die toevoeging zijn. Het aantal nieuw gevonden waarheden op het verborgen deel is niet beschikbaar om de twee mechanismen daar rechtstreeks uiteen te trekken.

V11 tegenover V10 vergelijkt een hardere beschikbaarheidspoort voor de uitbreiding. Het verschil van −0,006 ondersteunt de hypothese dat de poort bruikbare nieuwe kandidaten kan blokkeren. Een definitieve verklaring vergt logs die per query aangeven of de poort actief was, welke kandidaten verdwenen en hoe de juiste rang veranderde. De publieke totaalscore alleen levert die decompositie niet.

V12 tegenover V10 voegt het eigen PubChem-kanaal toe en scoort +0,007. De vooraf gestelde promotiedrempel was +0,020, zodat deze vergelijking die eigen drempel niet haalt. V12 blijft de hoogste waargenomen publieke score. Het onderscheid tussen de beste waarneming en het halen van een vooraf vastgelegde promotievoorwaarde hoort expliciet in de conclusies.

V13 tegenover V10 vergelijkt de nulprior voor uitbreiding met de ouderprior. Het verschil van +0,001 is klein. Door scoreafronding, beperkte beoordelingsomvang en adaptieve keuze van het laatste slot kan dit verschil niet worden voorgesteld als breed bewezen superioriteit van één prior. De E0-formule bestond eerder op DEV, maar de keuze haar na V10/V11 in te dienen gebruikte al beschikbare feedback. Dat selectiemoment hoort in de interpretatie.

## Gemeten tegenvoorbeelden voor eenvoudige ensembleverklaringen

De X4-proef combineerde kanalen met gelijke gewichten op 300 eerder gebruikte NP DEV-identiteiten. De minst gunstige schone ontwikkelproxy daalde met 0,06408. De klasse-2-verandering was −0,11679, met een gepaard bootstrapinterval van −0,14685 tot −0,08691. Een combinatie van uitsluitend zwak gecorreleerde kanalen verloor eveneens. Het bronbestand is `reports/competitor_checks_20261123/out/x_experiments.json`.

Dit geeft een duidelijke causale les binnen deze bevroren ontwikkelvergelijking. Het vervangen van de reeds geleerde combinatie door die specifieke gelijke middeling schaadde de rangorde. Daaruit volgt geen universeel verbod op ensembles. Het laat zien dat geringe correlatie tussen kandidaatkolommen onvoldoende is om een nuttige combinatie te selecteren. Correlatie tussen scores is bovendien een andere grootheid dan correlatie tussen modelresiduen of queryfouten.

De staartproef behield de eerste kandidaat en de hele top-25-verzameling. Herordenen op fingerprintbewijs verlaagde de minst gunstige schone proxy met 0,02486. Herordenen op fragmentbewijs verlaagde haar met 0,02188. De onder verstoring gemeten verschillen waren respectievelijk −0,03028 en −0,02432. De proeven zijn vastgelegd onder `reports/tail_reorder_20261123/out/tail_reorder.json` en zijn wederom verkennend op hergebruikte DEV.

De invariantie van top-1 en de top-25-set is in deze versie door de constructie bedoeld. Zij moet in een promotierun ook met uitvoerasserties worden gecontroleerd. Als die invarianties gelden, kan een negatieve MRR-verandering alleen ontstaan door slechtere onderlinge posities van correcte antwoorden binnen de staart. Dit is een nauwere verklaring dan de algemene formulering dat een nieuw kanaal slecht werkt.

In eenvoudige woorden kan het eerste antwoord goed beschermd zijn terwijl het juiste derde antwoord naar plaats twintig verschuift. De eerste-keuze-accuratesse blijft gelijk en de MRR daalt. Een bescherming van rang 1 begrenst dus het type schade, maar maakt de rest van de lijst niet automatisch beter.

## Interacties vereisen meer dan één ablatie

Stel dat $A$ een kandidaatuitbreiding en $B$ een nieuw fingerprintmodel is. Een volledige tweefactorenproef berekent vier versies op dezelfde queries. Het interactie-effect is

$$
\widehat{\tau}_{AB}=\overline{Y}_{11}-\overline{Y}_{10}-\overline{Y}_{01}+\overline{Y}_{00}.
$$

Een positief effect betekent dat de gezamenlijke winst boven de optelsom van de afzonderlijke ingrepen ligt, voor deze populatie en instellingen. Dat kan bijvoorbeeld gebeuren wanneer een sterkere ranker juist de door de uitbreiding toegevoegde kandidaten goed weet te ordenen. Een negatief effect kan ontstaan wanneer beide kanalen hetzelfde signaal dubbel tellen of de extra kandidaten een voorfilter overbelasten.

Deze vergelijking vereist een volledig rooster. Een serie waarin achtereenvolgens uitbreiding, prior, nieuw model en extra retrieval worden toegevoegd kan niet zonder aanvullende runs aan elk onderdeel een unieke bijdrage toewijzen. Shapley-achtige attributies kunnen meerdere volgordes middelen, maar vereisen de relevante subsetuitkomsten en duidelijke coalitiedefinities. Een geschatte bijdrage uit ontbrekende runs blijft een modelaanname.

## Rekentijd en kalibratie kunnen de uitkomst veranderen

De volledige keten en een fallback zijn verschillende behandelroutes. Een notebook dat één query volledig verwerkt en 399 queries via fallback afhandelt, controleert een beperkt uitvoerpad. Het biedt geen volledige nauwkeurigheidsmeting van de nieuwe methode. Als een uitbreiding het aantal kandidaten verhoogt en daardoor vaker een tijdslimiet raakt, loopt een deel van haar totale effect via runtime. Die route is operationeel relevant, maar moet zichtbaar zijn.

Wij rapporteren daarom zowel kwaliteit bij gelijke volledige verwerking als kwaliteit bij een gelijk uitvoerbudget. De eerste vergelijking vraagt of de nieuwe informatie inhoudelijk bruikbaar is. De tweede vraagt of het complete systeem binnen de wedstrijdlimiet beter presteert. Voor beide worden volledige queries, fallbackaantallen, uitvalredenen, latency, geheugen en source-hashes vastgelegd.

Een vergelijkbare controle geldt voor kanskalibratie. Een nieuwe bron kan goede relatieve scores leveren en toch ongeschikt zijn voor directe optelling door een andere schaal of offset. Kalibratie wordt alleen geschat op de daarvoor toegewezen ontwikkelgroepen. Op bevestigingsdata blijft de functie bevroren. Een achteraf op dezelfde bevestigingslabels gekozen schaal kan geen onafhankelijke bevestiging van het oorspronkelijke kanaal leveren.

## Bewijsgrenzen en onafhankelijke bevestiging

Een bootstrapinterval over identiteiten beschrijft de onzekerheid van de gepaarde effecten op het geëvalueerde panel. Een scaffold-geclusterde gevoeligheidsanalyse onderzoekt of sterk verwante structuren die schatting domineren. Geen van beide herstelt automatisch de selectie van de gunstigste uitkomst uit veel eerdere pogingen. Voor die selectiestap is een vooraf vastgelegde bevestiging op ongebruikte data nodig.

De bevestiging begint met een manifest van identiteiten, bronversies en toegestane metadata. Alle spectra en relevante aliasrepresentaties van die identiteiten moeten buiten de training en de gebruikte kalibratie vallen. Ook checkpointselectie telt als blootstelling. De NAS-rapporthelft die is gebruikt om het beste checkpoint te kiezen, kan daarom niet als onaangeroerde bevestiging worden opgevoerd. Een gepubliceerde productiecheckpoint met lege uitsluitlijst vraagt een nieuwe uitsluitingstraining voordat foldveilige NP-beoordeling mogelijk is.

De primaire promotievoorwaarde is een positieve ondergrens van het gepaarde MRR-verschil volgens de vooraf vastgelegde bootstrap. Top-1 en stress-MRR krijgen daarnaast vooraf gekozen non-inferioriteitsgrenzen. Iedere beschermde klasse heeft haar eigen noemer en toegestane grens. Als onvoldoende nieuwe identiteiten beschikbaar zijn om een klein effect te onderscheiden, luidt de uitkomst onbeslist. Een hogere puntschatting alleen rechtvaardigt geen causale generalisatieclaim.

## Leesbare uitleg na een formeel resultaat

Iedere afleiding in de toekomstige leerboekversie hoort drie elementen te bewaren. Eerst staat precies welke interventie, populatie en uitkomst worden bedoeld. Vervolgens volgt de wiskundige berekening met alle symbolen en noemers. Daarna vertaalt een klein voorbeeld de berekening naar een beslissing van een chemicus of modelbouwer. De uitleg mag een resultaat vereenvoudigen, maar de voorwaarden en beperkingen blijven zichtbaar.

Voor de huidige paper betekent dit dat uitspraken zoals meer kandidaten helpen, diversiteit helpt en rang 1 beschermen helpt telkens worden vervangen door een specifieke vraag. Welke kandidaten komen erbij, welke fout verdwijnt, op welke identiteiten en tegen welke runtimekosten? Die vragen verbinden theorie met een gecontroleerde proef en maken ook een negatieve uitkomst bruikbaar voor de volgende ontwikkelkeuze.
