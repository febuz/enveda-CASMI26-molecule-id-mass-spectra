# Statistische selectie onder een beperkt bewijsbudget

## Het probleem van 1.500 configuraties

Een groot configuratierooster lijkt een grondige zoektocht, maar elke extra keuze op dezelfde validatieset vergroot de kans dat de gekozen winnaar vooral ruis benut. Dit geldt ook wanneer elk individueel model netjes op training wordt gefit: de hyperparameters, kandidaatbronnen, fusiegewichten en beslisdrempels worden zelf op validatie geoptimaliseerd. De ontwikkelset wordt zo indirect een trainingsset voor de onderzoeksstrategie. Een goede uitkomst op dezelfde set bewijst vervolgens minder over nieuwe data.

Stel dat *K* configuraties in werkelijkheid allemaal dezelfde generalisatie-MRR *μ* hebben en dat hun gemeten DEV-score `μ + ε_k` is. Zelfs als de fouten gemiddeld nul zijn, is het maximum van de *K* metingen groter dan *μ*. De bias groeit met het aantal effectief onafhankelijke configuraties. Configuraties zijn in een rooster meestal gecorreleerd, maar dat neemt het selectie-effect niet weg. Het effect wordt ernstiger wanneer men na het zien van resultaten nieuwe configuraties ontwerpt. De oplossing is niet minder nieuwsgierigheid, maar een scherp onderscheid tussen exploratie en bevestiging.

De 1.000 nieuwe NP-DEV-identiteiten mogen dienen om mechanismen te kiezen en grote fouten te vinden. De 200 gesloten CONFIRM-identiteiten dienen pas na bevriezing van één of enkele vooraf geselecteerde varianten. Omdat deze 200 op unieke ringskeletten en vijf bronbibliotheken zijn verdeeld, toetsen zij een strenge vorm van generalisatie. Hun kleine omvang betekent tegelijk dat het betrouwbaarheidsinterval van een subgroep met 40 vragen breed blijft. Daarom mag een resultaat op één bron niet worden opgeblazen tot een algemene uitspraak over alle natuurlijke producten.

## Paired verschillen en de MRR-verdeling

Voor twee systemen A en B op dezelfde *n* moleculen definieer de per-query verschilscore `d_i = RR_i(B) − RR_i(A)`, met `RR_i=1/r_i` voor een juiste rang tot 25 en anders nul. Het gemiddelde `Δ = Σ d_i/n` is de geobserveerde MRR-winst. De verdeling van de *d_i* vertelt meer dan *Δ* alleen: zij bevat veel nullen, enkele grote sprongen en soms symmetrische verschuivingen. Een paired bootstrap resamplet moleculen, niet afzonderlijke spectrumrijen; meerdere spectra van één molecule zijn afhankelijk. Als records uit hetzelfde oorspronkelijke experiment of dezelfde bronbatch komen, is een nog conservatievere clusterbootstrap zinvol.

Een numeriek interval is geen garantie voor transport naar een andere bron. Daarom tonen we naast de bootstrap altijd leave-one-source-out- en nieuw-skelet-resultaten. Het interval kwantificeert steekproefvariatie onder het gekozen paneel; domeinverschuiving vereist een apart ontwerp. Een ‘significant’ gemiddelde terwijl één grote bron sterk verliest is voor een generaliserende methode onvoldoende.

De MRR heeft een discrete, scheve verdeling. Een sprong van rang 2 naar 1 is een verschil van 0,5, terwijl een sprong van 25 naar 24 ongeveer 0,0017 is. Een model kan daardoor met een handvol top-1-correcties winnen. Dat is wedstrijdrelevant, maar wetenschappelijk moet worden bekeken waarom juist die queries veranderden. Per-query-attributie met formule, klasse, spectraalkwaliteit en bibliotheeknabijheid kan een echt mechanisme onderscheiden van een toevallige rangwisseling.

## Voorkomen dat het leaderboard een trainingsset wordt

Een publiek leaderboard bevat labels die niet direct zichtbaar zijn. Wie er dagelijks veel kleine varianten op indient, krijgt toch feedback over die verborgen labels. De selectie van de beste score wordt daardoor een indirecte training op de publieke testfractie. Het probleem is groter wanneer de verschillen klein zijn, de publieke fractie klein is en de kandidatenruimte vaak verandert. De private eindscore kan dan terugvallen zonder dat er een softwarefout is.

Voor iedere potentiële inzending leggen we vóór het Kaggle-resultaat een verwachting vast: welke mechanistische hypothese wordt getest, wat was de paired DEV- en CONFIRM-verandering, welke subgroepen kunnen schade ondervinden, hoeveel uur en geheugen kost de notebook, en welke precieze codehash wordt ingediend. De leaderboardscore dient dan als externe plausibiliteitscontrole. Een onverwachte winst zonder onafhankelijke steun krijgt de status ‘onverklaarde leaderboardwaarneming’ en niet ‘bewezen modelverbetering’.

Een dagelijkse doelstelling van minstens één procent verbetering kan motiveren, maar mag geen statistische eis aan de natuur worden. Sommige dagen levert een goed experiment een negatief resultaat of een beter foutmodel op. De juiste voortgangsmaat is de hoeveelheid onzekerheid die betrouwbaar is weggenomen. Een false improvement die later instort kost meer tijd dan een gedocumenteerde nulluitslag.

## Calibratie naast rangkwaliteit

MRR beoordeelt de volgorde, niet de juistheid van de geclaimde kans. Een systeem kan top-1 vaak goed hebben en toch 99% zekerheid geven op fouten. Voor een ensemble dat tussen bibliotheekherkenning, structuurvoorspelling en familie-experts kiest, is dit gevaarlijk. We toetsen daarom probability calibration op TRAIN/DEV met Brier-score, log-loss en betrouwbaarheidsdiagrammen; bij kleine subgroepen rapporteren we intervallen. De uiteindelijke winst wordt nog steeds met MRR gemeten. Een lagere log-loss zonder MRR-winst kan desalniettemin nuttig zijn voor een veiligere poort en latere laboratoriumbeslissingen.

De poort moet zich kunnen onthouden van een harde override. Noem *p* de gekalibreerde kans dat een bibliotheekhit de juiste structuur is. Een override die een bestaand antwoord op rang één verdringt, is alleen rationeel als de verwachte MRR onder *p* hoger is dan onder het bestaande model. Dat hangt niet alleen af van *p*, maar ook van de kans dat het bestaande model al juist is en van de rangposities na de ingreep. Een enkele cosmetische drempel op cosine similarity kan die beslissing niet volledig representeren. De empirische tegenproef vergelijkt de override met een zachte rangfusie op hetzelfde paneel.

## Een budget voor experimenten

Compute is een onderzoeksbudget. De negen-uurs Kagglelimiet, GPU-uren en de beschikbaarheid van de eigen server dwingen tot volgorde. Een goedkope massabalans of kandidaatdekkingsaudit kan een dure retraining overbodig maken. Eerst worden invarianties en datafouten getest: klopt de formattering, massa, identiteitcanonisatie, uitsluiting en tijdmeting? Daarna volgt een ablatieset met kleine modellen en vaste kandidaten. Pas wanneer een mechanisme op een nieuw paneel overeind blijft, krijgt een groter model GPU-tijd.

De waarde van een experiment kan worden opgevat als verwachte reductie in beslisonzekerheid per compute-uur. Een experiment dat de hypothese ‘PubChem herstelt de 23 bekende massamissers binnen 30 ppm’ verwerpt, heeft grote waarde omdat het een kostbare zoekrichting schrapt. Een 20-uurstraining die achteraf 0,001 MRR op open DEV oplevert zonder mechanistische verklaring heeft weinig bewijswaarde. Deze prioritering is niet slechts efficiënt; zij beschermt tegen overfit door het aantal ongericht uitgevoerde proeven te beperken.

## Een beslisregister dat ook fouten bewaart

Voor iedere proef registreren we: onderzoeksvraag, primaire metriek, vooraf gedefinieerde minimale relevante winst, panel en uitsluitingen, code- en datasethash, verwachte runtime, werkelijk resultaat, onzekerheid, subgroepverliezen en besluit. Het besluit is ‘promoveren’, ‘verwerpen’, ‘opnieuw ontwerpen wegens fout’ of ‘onbeslist door te weinig informatie’. Er is geen categorie ‘bewezen winst’ zonder onafhankelijke bevestiging. Een softwarefout krijgt een afzonderlijke audit, zodat de nieuwe run niet als voortzetting van dezelfde proef wordt vermomd.

Deze praktijk ondersteunt ook externe reproduceerbaarheid. Een lezer van de paper moet kunnen onderscheiden wat vooraf bedacht is, wat als experiment is uitgevoerd, wat slechts lokaal werkte en wat op het officiële leaderboard is gemeten. De scheiding tussen zulke bewijsniveaus is onderdeel van de uitvinding: het maakt een complexe, adaptieve ontwikkelketen controleerbaar.
