# Geautomatiseerde beslislaag van snelle classificatie naar gerichte rekentijd

De eerdere CatNet-classificatie en de losse momentfeatures worden verbonden door een afzonderlijke beslislaag. Het doel is rekentijd gericht te verdelen: eenvoudige vragen met een goedkope route afhandelen en de zware modellen reserveren voor onzekere vragen. Daarbij moeten twee verschillende zekerheden uit elkaar blijven. Een juiste groepsindeling, zoals plant of lipide, bewijst nog niet dat het juiste kleine molecuul binnen die groep is gevonden.

## Twee beslissingen met afzonderlijk bewijs

De eerste beslissing betreft classificatie en prioritering. De module ontvangt de volledige kansverdeling over biologische bronannotaties, eventueel aangevuld met een afzonderlijke chemische multilabelverdeling. Zij kiest een onderbouwde specialistgroep of geeft een brede route terug. Alle kandidaten blijven aanwezig; onbekende annotaties en kandidaten met meerdere labels worden niet weggelaten.

De tweede beslissing betreft een goedkope eindvoorspelling. Alleen een afzonderlijk gecertificeerde molecuulvoorspeller mag de zware route overslaan. Hiervoor wordt top-1-correctheid en mogelijke teruggang in MRR@25 tegenover de volledige route op een apart auditcohort getoetst. Als dat bewijs ontbreekt of de goedkope uitvoer ongeldig is, roept de cascade daadwerkelijk de zware scorer aan. Zo wordt een hoge taxonomische softmax niet stilzwijgend een betrouwbare molecuulidentificatie.

## Gescheiden classificatieassen

De huidige taxonomieas gebruikt de vijf CatNet-categorieën plant, schimmel, bacterie, synthetische bron en overige of ambigue annotatie. Dit zijn operationele bronlabels uit databanken, geen onafhankelijk bewezen herkomst van ieder onbekend spectrum. De chemische as ondersteunt meerdere gelijktijdige labels, bijvoorbeeld lipide en suikerhoudend. Zij heeft een eigen classificatiemodel en calibratie nodig. Een ontbrekende chemische classifier leidt tot een expliciete unavailable-status.

De asnamen worden in iedere kandidaatgroep bewaard, bijvoorbeeld taxonomy:plant en chemistry:lipid. Daardoor kan een molecule een plantaardige herkomst en een lipideklasse hebben zonder dat deze twee eigenschappen met elkaar concurreren in één softmax. Ook een glycosylering of onbekende bron hoeft niet tot een onjuiste exclusieve keuze te leiden.

## Calibratie en gecontroleerde onthouding

De primaire prioriteringsregels gebruiken een vooraf vastgelegde drempelgrid van 0,50 tot 0,99. Per label wordt op onafhankelijk geaggregeerde identiteitseenheden de eenzijdige exacte Clopper-Pearson-bovengrens voor de annotatiefout berekend. De toetsmarge wordt met Bonferroni verdeeld over de vaste labels en drempels. De eerste configuratie vraagt minimaal vijftig identiteiten en een bovengrens van maximaal twee procent labelrisico, met totale delta 0,05.

Dat is een conservatieve selectievoorwaarde voor bronlabels onder de statistische aannames. Het is geen bewijs van twee procent fout op verborgen moleculen, en evenmin de officiële doelstelling van twee procent scorewinst per dag. Bij weinig schimmel- of bacterievoorbeelden kan de regel terecht geen besluit ondersteunen. Minder dekking is dan een gemeten beperking, geen reden om de drempel achteraf te versoepelen.

De inferentie controleert modelsnapshot, labelschema, eindige kansen, normalisatie, beleidsfingerprint, domein en een expliciete out-of-distribution-vlag. Foute of verouderde invoer krijgt een machineleesbare reden voor terugval. De aanwezigheid van een zeer hoge modelconfidence vervangt deze controles niet. Een gewijzigd model moet opnieuw worden gecalibreerd.

## Uitvoering met behoud van kandidaten en querycontext

De planner maakt een stabiele partitie: eerst kandidaten die bij een ondersteunde specialistgroep horen, daarna alle overige kandidaten. Meerdere labels leveren geen dubbele kandidaten op. De scorer ontvangt steeds de volledige oorspronkelijke pool plus de indices van de huidige deelbatch. Dit is essentieel omdat standaardisatie binnen een deelbatch een andere rangschikking kan geven dan standaardisatie binnen de hele query.

De score-uitvoer wordt in de oorspronkelijke kandidaatvolgorde teruggezet. Dit maakt de module inzetbaar als orchestratielaag zonder direct een bestaande gevalideerde ranker te vervangen. Prioritering op zichzelf levert nog geen besparing op de totale hoeveelheid scorerwerk op. GPU-besparing ontstaat pas wanneer een goedgekeurde goedkope eindroute de zware callback echt niet hoeft aan te roepen, of wanneer een afzonderlijk gemeten specialist minder werk verricht.

## Molecuulniveau CPU-exit en CAS9

Het aparte exitcertificaat vraagt een identitygescheiden audit van de goedkope voorspeller. De primaire standaard gebruikt minimaal driehonderd identiteiten en simultane bovengrenzen van maximaal één procent voor zowel een onjuist top-1-antwoord als een lagere RR25 dan de volledige route. De vooraf bepaalde drempelgrid en beide foutsoorten zijn meegenomen in de toetsmarge. De classificatiepolicyhash en de goedkope scorerhash zijn aan het certificaat gebonden. De finale goedkope uitvoer moet bovendien 25 unieke, toegestane sleutels bevatten.

Zonder echte onafhankelijke molecuuluitkomsten kan er geen operationeel exitcertificaat worden afgegeven. Synthetische tests tonen alleen dat de code een gecertificeerd voorbeeld zonder zware callback afhandelt en een onzeker of fout voorbeeld wel doorstuurt. Zij bewijzen geen percentage goedkope echte CASMI-antwoorden.

De zware route kan naar bestaande gevalideerde modellen of naar een toekomstige eigen CAS9 gaan. De modelkeuze accepteert CAS9 alleen wanneer trained, production_ready en checkpoint-SHA expliciet aanwezig zijn. De eerdere afgewezen C1/CAS9-correcties worden daardoor niet als productiemodel geactiveerd. Als CAS9 nog niet geschikt is, blijft de actuele gevalideerde rangschikker beschikbaar als fallback.

## Jev van TypeSafe AI en het eerdere onderzoeksprotocol

De eigenaar verwees expliciet naar Jev van TypeSafe AI. Het gaat hier niet om TypeScript of JEPA. Het protocol uit 23 november over Jev, lokale confidence-routing en exacte boomgrenzen is teruggevonden en wordt behouden. De huidige primaire documentatie beschrijft getypeerde Choice- en Noul-antwoorden met kansinformatie, waarmee software afzonderlijke beslissingen kan combineren.

De nieuwe Jev-adapter bouwt een onderzoeksverzoek met een bronclassificatie, afzonderlijke chemische ja/nee-vragen en een vraag naar voldoende bewijs. Zij leest ook opgeslagen antwoordvoorbeelden terug. Vraagdefinities en modelrevisie bepalen een eigen providerfingerprint. Een CatNet-calibratie kan niet voor Jev worden hergebruikt omdat dezelfde labelnamen geen identieke voorspeller betekenen.

De Choice-confidence is volgens TypeSafe afgeleid van de kansverdeling. Bij een vaste hoeveelheid keuzes levert een extra confidence-drempel naast dezelfde hoogste kans geen tweede onafhankelijke controle op. Ook een Noul-antwoord is een modelkans en geen gemeten chemisch bewijs. Een eventueel Jev-model moet dus op spectra en de eigen taak worden geëvalueerd.

In deze uitvoering is geen live Jev-aanroep gedaan. Er is geen geconfigureerde Jev-credential aangetroffen en een ondersteunde lokale uitvoering voor de offline Kaggle-rerun is niet vastgesteld. De onderzoeksadapter verzendt geen wedstrijdtestdata en voert zelf geen netwerkverzoeken uit. Leveranciersbenchmarks tegenover taalmodellen worden niet vertaald naar chemische nauwkeurigheid of besparing tegenover onze bestaande modellen.

## Functionele verificatie en grenzen

Zesentwintig functionele contracttests zijn daadwerkelijk op Kaggle CPU uitgevoerd. Zij controleren onder meer abstentie bij beperkte steun, ontbrekende of ongeldige kansen, modelsnapshot en domein, onafhankelijkheid van chemische multilabels, kandidaatbehoud, querybrede context, stabiele score-uitvoer, vroeg stoppen in een synthetisch gecertificeerd geval, terugval bij een ongeldige top-25 en de weigering om een ongetrainde of afgewezen CAS9 te kiezen. De bronhashes worden tegen de lokale code gecontroleerd.

De echte CatNet-proef gebruikt bestaande, voor de classifier uitgesloten DEV-identiteiten en canonieke identiteitssplits. Deze data zijn eerder gebruikt en vormen dus geen nieuwe onafhankelijke bevestiging van identificatiekwaliteit. CONFIRM blijft gesloten. De huidige catalogusannotaties zijn bovendien niet automatisch identiek aan de historische CatNet-labels. Die scope wordt samen met encoder-, checkpoint-, taxonomie- en inputhashes vastgelegd.

## Echte CatNet-uitvoering en het operationele besluit

De voorbereiding omvatte 1.000 oorspronkelijke DEV-sleutels en 4.798 spectra. Canonicalisatie leverde 999 metricidentiteiten op. Eén canonieke groep had conflicterende bronlabels en is uit deze classificatieaudit gehouden. Een vooraf vastgelegde hash verdeelde de resterende identiteiten in 492 calibratie- en 506 auditgevallen, zonder gedeelde metricidentiteiten. CONFIRM is niet geopend; de upstream classifierblootstelling aan alle canonieke aliassen is nog niet volledig opnieuw geaudit.

De L4-toewijzing faalde met Service Unavailable. De begrensde vervolgproef draaide werkelijk op een Tesla T4 en de sessie is daarna afgesloten. De bevroren CatNet-inferentie duurde 1,102 seconde voor de 4.798 spectra; het fitten van de beleidsregels 0,602 seconde. De beslislaag had een mediane looptijd van 0,346 ms per auditquery en een p95 van 0,425 ms. Dit zijn afzonderlijke componentmetingen, geen versnelling van de volledige CASMI-keten.

Bij de vooraf gekozen tweeprocent-bovengrens voor annotatiefouten voldeed geen enkele prioriteringsregel. Alle 506 auditqueries gingen naar de brede route. De acceptatiedekking is daarmee nul, en de fout onder geaccepteerde queries is niet nul procent maar onbepaald: er zijn geen geaccepteerde gevallen. De laag doet hier wat zij moet doen: onvoldoende bewijs wordt een expliciete terugval in plaats van een ongefundeerde versnelde beslissing.

De top-1-classificatie op deze 506 gevallen was 71,94 procent tegenover de huidige cataloguslabels. Dit is niet rechtstreeks vergelijkbaar met het eerdere resultaat van 65 procent: de bronlabels, de canonieke groepering en de evaluatienoemer verschillen. Er is geen nieuw classificatiemodel getraind en geen verbetering van de molecuulidentificatie bewezen.

Een aparte goedkope molecuulvoorspeller met onafhankelijke validatie ontbreekt nog. De CPU-exit blijft daarom uitgeschakeld. Er is geen gemeten GPU-besparing, geen nieuwe MRR-winst en geen officiële inzending vanuit M8. De directe vervolgbehoefte is betere, afzonderlijk gevalideerde klassevoorspelling en een goedkope molecuulroute met voldoende onafhankelijke auditgevallen. Drempels worden niet op deze ongunstige uitkomst verlaagd.

## Bronnen en uitvoerbare bestanden

- Eigen M8-code en vooraf vastgelegde voorwaarden: experiments/decision_layer_20261201, met README.md, PROTOCOL.md, decision_layer.py, cascade.py, cli.py en jev_adapter.py.
- Eerdere Jev-onderzoekslijn: experiments/confidence_routing_20261123/PROTOCOL.md en hoofdstuk 106.
- TypeSafe Choice en request/responsevorm: https://docs.typesafe.ai/primitives/choice.
- TypeSafe confidence en de relatie met kansverdelingen: https://docs.typesafe.ai/confidence.
- SciPy exact binomiaal interval: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html.
- Selectieve classificatie en onthouding: https://www.jmlr.org/beta/papers/v24/21-0048.html.

## Uitbreiding op 6 december: spectrale buren voor de onzekere rangschikking

Een hoge score van een kandidaat bewijst niet dat de identiteit correct is. De afzonderlijke foutenbudgetanalyse op het bestaande gereconstrueerde E5-panel maakte dat opnieuw zichtbaar. In 750 R3DEV-querygroepen met 300 identiteiten ontbrak het juiste molecuul 90 keer uit de geselecteerde pool en stond het 73 keer onder rang 25. Van de 140 winnaars met een bibliotheekscore van minstens 0,70 waren er 58 onjuist. Dit zijn beschrijvende paneluitkomsten; het panel heeft geen bewezen numerieke pariteit met de productieversie. De grens van de geselecteerde pool mag daarom niet worden vertaald naar de verborgen wedstrijdscore. De bron en de gegevenshashes staan in experiments/target0485_20261206/loss_budget_report.json.

De nieuwe P2-module onderzoekt een afzonderlijke route om de onzekere rangschikking te verbeteren. Zij maakt een netwerk van spectra die voldoende fragmentpieken delen, eventueel na verschuiving met het precursormassaverschil. Matching is een-op-een: dezelfde piek mag niet meerdere keren steun leveren. Alleen spectra met dezelfde ionisatiemodus en hetzelfde adduct komen in aanmerking. Per query worden maximaal vijf buren gebruikt, met een vaste minimale cosine van 0,60 en minstens zes gematchte pieken. De vierde macht van de cosine verzwakt de bijdrage van matige buren. Dit is een vooraf gekozen weging, geen nieuw bewezen verband tussen moleculaire schaalniveaus.

Een kandidaat krijgt steun als zijn chemische vingerafdruk lijkt op de oorspronkelijk hoog gerangschikte kandidaten van de buren. De steun gebruikt de oorspronkelijke top vijf van iedere buur; aangepaste voorspellingen worden niet opnieuw door het netwerk verspreid. Zo ontbreekt een iteratieve bevestigingslus. De uiteindelijke correctie heeft een vast gewicht van 0,25 boven op de binnen de volledige querypool gestandaardiseerde basisscore. Alleen de bestaande posities 3 tot en met 25 mogen van plaats wisselen. De eerste twee posities, de overige kandidaten en de gehele kandidaatset blijven gelijk. Die bescherming begrenst mogelijke schade maar certificeert geen correct antwoord.

Het netwerk ontvangt geen identiteitslabels of doelantwoorden. Op het ontwikkelpanel wordt per klasse een afzonderlijk netwerk gebouwd, met hoogstens één query per identiteit. Anders zouden herhaalde metingen van hetzelfde molecuul kunstmatig steun kunnen leveren. Ontbrekende chemische informatie veroorzaakt expliciete terugval; een ongeldige of afwijkende identiteit wordt niet stilzwijgend vervangen. De chemische verwerking gebruikt RDKit 2026.03.3, verwijdert stereochemie vóór tautomeercanonicalisatie en bewaart de oorspronkelijke kandidaatsleutels.

Zeven technische contractgroepen zijn op node2 CPU uitgevoerd en geslaagd. Zij controleren onder andere massa- en adductmatching, dubbele pieken, lege netwerken, ongeldige invoer en exact kandidaat- en kopbehoud. De bronhash in het teruggelezen rapport is gelijk aan de vastgelegde code. Dit bewijst functionele eigenschappen van de module; het bewijst geen identificatiewinst, GPU-besparing of verbetering op Kaggle. De aanvullende kwaliteitsscreen gebruikt hergebruikt R3DEV, een vaste verwisselde-spectracontrole en bootstrap op identiteitseenheden. R3HOLD blijft gesloten. Zelfs een gunstige uitkomst vereist daarna een afzonderlijke bevestiging en productie-integratie voordat deze route als onderdeel van de beslislaag mag worden aangeboden.

Code en vooraf vastgelegde proef: experiments/neighbor_tail_20261206/network.py, screen.py, test_contracts.py en PREREG.rst. Technisch bewijs: contract_report.json. De productie-ranker en de M8-certificaten worden door deze onderzoeksproef niet gewijzigd.

De bescherming heeft ook een meetbare bovengrens. Als de eerste twee posities en alles na rang 25 vast blijven, kan een waarheid op rang 3 tot en met 25 hoogstens naar rang 3 verhuizen. Het label-oracle op dezelfde 750 ontwikkelqueries komt daardoor uit op een querygemiddelde van 0,5498 tegenover 0,5068 voor de gereconstrueerde basis: maximaal 0,0430 winst op dit panel, zelfs met kennis van de juiste antwoorden. Dat is een bovengrens en geen bereikt modelresultaat. Zij kan niet naar de officiële score worden vertaald. De gevraagde absolute wedstrijdverbetering van 0,100 vraagt daarom onderzoek aan meer dan alleen een beschermde staartcorrectie; kandidaatdekking en de betrouwbaarheid van de kernrangschikker blijven aparte werkpunten. Het berekende plafond en de gebruikte bronhash staan in experiments/neighbor_tail_20261206/top2_oracle_bound.json.

De vaste P2-screen is inmiddels afgerond: het gemiddelde per identiteit steeg van 0,503633 naar 0,503828, een delta van 0,000194 met een beschrijvend bootstrapinterval van 0 tot 0,000528. De verwisselde controle veranderde de MRR niet. Klasse 1 en 2 kregen geen MRR-winst; klasse 3 steeg met 0,000389. Slechts 50 van de 750 queries kregen bruikbare buursteun en 39 lijsten veranderden. De eerste twee posities, de gehele kandidaatset en posities vanaf 26 bleven overal behouden. De vooraf vastgelegde doorgangsregel werd niet gehaald. P2 blijft daarom uitgeschakeld en krijgt geen officiële inzending. De kwaliteitsproef duurde 482,489 seconden op node2 CPU, inclusief chemische preprocessing. De volledige metingen en bronbinding staan in report.json en RESULTAAT.rst naast de code. Dit resultaat is geen verbetering van de officiële CASMI-score.

## UltraMS als aanvullend kandidaatkanaal: functionele brug

Een spectrale embedding is een kenmerk van de query en geeft op zichzelf nog geen verschillende scores aan de kandidaatmoleculen. De nieuwe afzonderlijke UltraMS-brug vergelijkt daarom de embedding van het gemeten spectrum met de embeddings van de spectra die ICEBERG of GLACIER voor een kandidaat voorspellen. De kandidaat krijgt zo twee overeenkomsten, hun gemiddelde en verschil, de onderlinge overeenkomst tussen de voorspelde spectra en twee beschikbaarheidsvlaggen. Ontbrekende informatie blijft expliciet ontbrekend. Een vergelijking met een eigen getrainde structuur- of fingerprinthead is een andere onderzoeksroute. Geen van deze routes wordt door de bestaande M8-policy automatisch gecertificeerd.

De functionele brug is op node2 CPU uitgevoerd met het echte vrijgegeven UltraMS-Unsupervised-checkpoint, waarvan de volledige hash overeenkomt met de officiële modelrelease. De test gebruikte twee synthetische piekenreeksen, dus nog geen werkelijke kandidaatvoorspellingen van ICEBERG of GLACIER. De uitvoer had de verwachte afmetingen van twee maal 1024 voor de embeddings en twee maal zeven voor de kandidaatfeatures. Het maximale verschil tussen afzonderlijke en gebatchte berekeningen was ongeveer 6,05 maal tien tot de macht min acht; permutatie van de batch veranderde de teruggezette uitvoer niet. De controle van ontbrekende informatie en weigering van een afwijkende checkpointversie slaagden.

Deze proef bewijst uitsluitend de functionele interface. Zij gebruikte geen wedstrijddata, GPU of training. Model laden en de contractcontroles duurden 3,948 seconden; voorafgaande hashcontrole en omgevingsopbouw vallen daarbuiten. Drie aanvankelijke importproblemen zijn opgelost in een eigen omgeving zonder pandas, met vastgelegde compatibele bibliotheekversies. De omgevingen van andere bouwers bleven intact. Bronhashes, dependencyversies en de beperkingen staan in experiments/ultrams_bridge_20261206/report.json en runtime_bootstrap.json. Er is nog geen identificatiewinst, besparing in de volledige keten of productie-integratie aangetoond.

De volgende kwaliteitstoets vereist echte kandidaatvoorspellingen op exact dezelfde queries als de referentie, met gedeelde instrument-, adduct- en energiecontext en dezelfde kandidaatset. Een controle met verwisselde queryvectors moet dezelfde dekking hebben. De verschillende UltraMS-afgeleiden vormen één familie van bewijs en mogen niet als onafhankelijk stemrecht worden opgeteld. Trainingsoverlap, kalibratie en onafhankelijke bevestiging blijven voorwaarden voor een eventuele toepassing in de beslislaag. Officiële API en modelbron: https://github.com/Dsadd4/UltraMS.


## UltraMS met werkelijk gemeten en voorspelde spectra: afgebakende kwaliteitstoets

De vervolgproef uit experiments/ultrams_real_pairs_20261206 gebruikt echte gemeten spectra en bestaande ICEBERG/GLACIER-voorspellingen. Van twintig gemeenschappelijke raw-MSG-uitgesloten pilotidentiteiten hadden vier verschillende meetcontexten; die zijn vóór kwaliteitsmeting uitgesloten. De zestien exact gepaarde identiteiten blijven volledig in de noemer, inclusief één query zonder bruikbare pieken. Na metric-deduplicatie delen alle armen 632 kandidaten. Acht kandidaataliases en één afwijkend oud waarheidslabel zijn expliciet geregistreerd. De bevroren officiële UltraMS-encoder verwerkte 2493 spectra in 228,883 seconden op node2 CPU, zonder training of GPU. Dit betreft een klein hergebruikt positief FRESHDEV-panel, geen productiepariteit of verse bevestiging.

De vaste RAW-plus-ICEGL-basis behaalt 0,149897 MRR@25. De vooraf vastgelegde toevoeging van 0,25 maal de gestandaardiseerde UltraMS-overeenkomst behaalt 0,147656: een delta van −0,002241 met een beschrijvend gepaard bootstrapinterval van −0,009933 tot 0,003769. De verwisselde controle heeft delta −0,001335. De eerste twee posities en kandidaatpool blijven behouden. De doorgangsregel wordt niet gehaald; deze configuratie wordt niet geactiveerd. Dat verwerpt niet het hele UltraMS-kanaal. Andere heads en projecties vereisen een nieuwe vooraf vastgelegde proef en mogen niet op deze zestien gevallen worden gekozen.

De geselecteerde kandidaatpool bevat slechts zes van de zestien juiste structuren. Top25 is vijf van zestien en top1 twee van zestien bij beide armen; één correcte eerste positie behoort tot de lege query met ongewijzigde basisranking. De conditionele MRR van 0,393750 geldt uitsluitend voor de zes aanwezige structuren. Een ranker kan de tien ontbrekende structuren niet terughalen. Officiële klassemetingen en raw-generatorrecall zijn hier niet beschikbaar. Meetenergie en gecachte CE20/35 zijn niet exact gekoppeld; volledige canonieke pretrainingblootstelling is onbekend. Er is geen officiële scorewinst aangetoond. Bronbinding, individuele noemers en controles staan in quality_report.json, preparation.json, encoding.json en RESULTAAT.rst.
