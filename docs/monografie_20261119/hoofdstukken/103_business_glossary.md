# Business glossary voor data modellen en onderzoeksbewijs

## Doel en versie

Deze glossary versie 1.1 (aanvulling 7 december 2026: BG051–BG062) legt de betekenis van de kerntermen in deze monografie vast. De definities horen bij het logische model uit hoofdstuk 102. Implementatievelden zijn voorbeelden uit de bestaande code en bestanden; de glossary introduceert geen nieuwe gemeten prestaties. De termen kunnen later als beheerde begrippen in Chemfield en LightRAG worden gepubliceerd.

| Term-ID | Begrip | Definitie en gebruiksregel |
|---|---|---|
| BG001 | Moleculaire identiteit | Connectiviteit onder een gespecificeerde canonicalisatie. Vermeld metric-key én algoritmeversie. |
| BG002 | Structuurrepresentatie | Aangeleverde of gegenereerde schrijfwijze, zoals SMILES. Verschillende representaties kunnen dezelfde wedstrijdidentiteit hebben. |
| BG003 | Spectrum | Eén acquisitie met precursor, ionisatiecondities en fragmentpieken. Een spectrum is geen onafhankelijke moleculaire identiteit. |
| BG004 | Query | Identificatievraag die één of meerdere spectra groepeert en één ranglijst oplevert. |
| BG005 | Adduct | Geannoteerde ionvorm met bekende massaschuiving en lading, zoals [M+H]+. Een onparseerbare annotatie krijgt een foutstatus. |
| BG006 | Polariteit | Positieve of negatieve ionmodus van de meting. Afleiden uit een ander spectrum van dezelfde stof vereist een aparte onderbouwing. |
| BG007 | Botsingsenergie | Acquisitieconditie voor fragmentatie met vastgelegde eenheid. Een energielijst en haar gemiddelde zijn verschillende gegevens. |
| BG008 | Retentietijd | Tijdpositie onder een concrete chromatografische methode. Overdracht tussen kolommen of gradiënten vraagt kalibratie. |
| BG009 | Meetbron | Oorspronkelijk laboratorium of spectrumrepository. Onderscheid dit van de catalogus waaruit kandidaten komen. |
| BG010 | Bronrelease | Gedateerde versie van oorspronkelijke gegevens met toegangs- en gebruiksvoorwaarden. |
| BG011 | Asset | Concreet bestand of checkpoint met inhoudshash, formaat, omvang en locatie. Een slug alleen is onvoldoende identiteit. |
| BG012 | Datasetversie | Vastgelegde bundel assets met een doel en bronmanifest. Publicatie verandert haar trainingsblootstelling niet. |
| BG013 | Lineage | Herleidbare afleidingsrelaties tussen bron, transform, dataset, model, run en resultaat. |
| BG014 | Provenance | Breder bewijs over oorsprong, auteur, licentie, tijdstip en bewerking. Lineage is een onderdeel hiervan. |
| BG015 | Kandidaat | Eén mogelijke structuur voor een query. Een kandidaat is nog geen bevestigde identificatie. |
| BG016 | Kandidaatset | Unieke identiteiten die de scorer voor een query ontvangt, met bronrelaties en generatorversie. |
| BG017 | Kandidaatdekking | Aandeel evaluatie-identiteiten waarvan de waarheid beschikbaar is vóór uiteindelijke ranking. Leg de exacte selectiestap vast. |
| BG018 | Kandidaatdruk | Aantal concurrerende structuren per query of massavenster. Meer kandidaten betekent niet automatisch hogere dekking. |
| BG019 | Isomeerconcurrentie | Aantal concurrerende structuren met dezelfde relevante formule. Het totaal aantal massavensterkandidaten is een andere maat. |
| BG020 | Bibliotheekoverlap | Aanwezigheid van dezelfde gevalideerde identiteit in een benoemde spectrale bibliotheekversie. Een hoge gelijkenisscore alleen bewijst deze overlap niet. |
| BG021 | Experimentele klasse | Door een panelmasker bepaalde herkennings- of onbekendheidsconditie. Zij is geen gemeten stofklasse of vaststaand aandeel van de verborgen test. |
| BG022 | Scaffold | Volgens een benoemde methode afgeleid moleculair skelet dat kan worden gebruikt voor splitsing. Een lege of acyclische scaffold vereist expliciete behandeling. |
| BG023 | TRAIN | Identiteiten die het fitten van modelparameters beïnvloeden. Vermeld ook eventuele pretraining. |
| BG024 | DEV | Data voor architectuur, drempel, feature- en modelselectie. Herhaald gebruik kan selectieoptimisme veroorzaken. |
| BG025 | CONFIRM | Vooraf gereserveerde populatie voor een bevroren vergelijking. De onafhankelijke rol vervalt na gebruik voor keuzes. |
| BG026 | Blootstelling | Gebruik van gegevens of uitkomsten in training, checkpointselectie, analyse of andere modelkeuzes. Leg doel en tijdstip vast. |
| BG027 | Datacontaminatie | Ongewenste overdracht waardoor de beoordeling informatie bevat die voor de gekozen onbekendheid had moeten worden uitgesloten. |
| BG028 | Hindsight | Achteraf gemaakte keuze of uitleg met kennis van een resultaat. Een vooraf bestaande formule kan alsnog adaptief voor een slot worden gekozen. |
| BG029 | Modelversie | Combinatie van architectuur, gewichten, featureschema, code en trainingsherkomst. |
| BG030 | Ensemble | Vastgelegde combinatie van voorspellers met gewichten of selectieregels. Het aantal notebooks bewijst geen foutdiversiteit. |
| BG031 | Run | Eén uitvoering met inputversies, platform, instellingen en status. Een geslaagde uitvoercontrole bewijst geen nauwkeurigheidswinst. |
| BG032 | Fallback | Expliciet gedocumenteerde vervangingsroute bij tijd-, input- of uitvoerproblemen. Rapporteer hoeveel queries hiervan gebruikmaakten. |
| BG033 | MRR@25 | Gemiddelde inverse rang van de eerste juiste identiteit binnen de eerste 25. Afwezig betekent nul bijdrage. |
| BG034 | Top-1 | Aandeel queries met de correcte identiteit op de eerste positie. Het is geen synoniem voor MRR. |
| BG035 | Recall@25 | Aandeel queries waarvan de juiste identiteit in de geëxporteerde eerste 25 aanwezig is. |
| BG036 | Fingerprint-RMSE | Wortel van de gemiddelde gekwadrateerde fout van voorspelde bitkansen tegenover bitlabels op een beschreven populatie. |
| BG037 | Brier-score | Gemiddelde gekwadrateerde kansfout. Bij dezelfde binaire fingerprintdefinitie is de fingerprint-RMSE de wortel hiervan. |
| BG038 | Robuustheid | Prestatie onder vooraf vastgelegde plausibele verstoringen of domeinverschuivingen. Vermeld recept en referentiemeting. |
| BG039 | Causaal effect | Verschil door een afgebakende ingreep onder expliciete aannamen en controles. Een versieverschil alleen identificeert dit effect niet. |
| BG040 | Ablatie | Gecontroleerde vergelijking waarin een component of informatiebron volgens een vooraf gekozen ontwerp wordt weggelaten of gewijzigd. |
| BG041 | Preregistratie | Vóór de relevante uitkomst vastgelegde hypothese, varianten en beslisregel met controleerbare chronologie. Een lokale datum alleen is beperkt bewijs. |
| BG042 | Promotiepoort | Vooraf vastgelegde criteria voor doorstroom naar een volgende onderzoeks- of inzetfase. De hoogste waargenomen score hoeft de poort niet te halen. |
| BG043 | Officiële inzending | Platformgeregistreerde modelbeoordeling met kernelversie en referentie. Een lokaal CSV-bestand is nog geen inzending. |
| BG044 | Publieke score | Score op het door Kaggle publiek beoordeelde deel. Houd deze gescheiden van ontwikkel- en private resultaten. |
| BG045 | Private score | Platformscore voor de verborgen eindbeoordeling. Deze kan na de wedstrijd een andere rangorde opleveren. |
| BG046 | Onbeslist | Uitkomst waarbij de gegevens de vooraf gekozen beslisgrens niet voldoende onderscheiden. Het is geen gemeten nul-effect. |
| BG047 | Ontbrekende waarde | Niet beschikbare of niet-toepasselijke meting met expliciete reden. Numerieke nul is alleen voor een daadwerkelijk berekende nul. |
| BG048 | Openbaar | Zonder private toegang gedeelde asset. Dit verleent op zichzelf geen herdistributierecht of toestemming voor iedere gebruiksvorm. |
| BG049 | NIST-afleiding | Asset of checkpoint dat inhoud of training ontleent aan een uitgesloten NIST-bron. Openbare beschikbaarheid van de afleiding neemt de herkomst niet weg. |
| BG050 | Bewijsclaim | Afgebakende uitspraak met bron, bewijsstatus, toepassingsgebied en beperkingen. Een gesigneerd record borgt integriteit, niet de waarheid van de claim. |

## Aanvulling 1.1 (7 december 2026): rekenwerk en dataproductie

Deze termen komen uit de GPU-jobs en de moleculenproductie op node2. Ze beschrijven hoe grote berekeningen worden
opgedeeld, bewaakt en hervat. Het zijn werkwijzen, geen prestatieclaims.

| Term-ID | Begrip | Definitie en gebruiksregel |
|---|---|---|
| BG051 | Shard | Vast deel van een grote rekenklus dat als één eenheid wordt verwerkt en weggeschreven, bijvoorbeeld 2.000 seeds per shard. Een shard is klein genoeg om na een storing opnieuw te draaien. Alle shards samen geven hetzelfde resultaat als één doorlopende run. |
| BG052 | Checkpoint | Opgeslagen tussenstand waarvandaan een onderbroken berekening verdergaat zonder opnieuw te beginnen. Bij training: modelgewichten en optimizerstand na een epoch. Bij dataproductie: een voltooide shard met bon. |
| BG053 | Shardbon | Klein bestand naast een shard met het aantal rijen, de sha256, de rekentijd en de omvang. Een herstart slaat een shard alleen over als bon en hash kloppen. |
| BG054 | Atomair wegschrijven | Eerst naar een tijdelijk bestand schrijven en dat pas na voltooiing hernoemen. Een half geschreven bestand kan zo nooit voor een afgerond resultaat doorgaan. |
| BG055 | Binding | Vastlegging van inputs, code-hash en shardgrootte in de uitvoermap. Een herstart met andere inputs of code in dezelfde map wordt geweigerd, zodat shards van verschillende versies nooit worden gemengd. |
| BG056 | Kalibratiemeting (doorlooptijd) | Korte proefrun op een klein deel van het werk. Gemeten worden het tempo, de uitvoer per eenheid en de omvang. Daaruit volgen de raming van de volledige doorlooptijd en opslag en de keuze van het aantal workers. Niet te verwarren met de kalibratie van modelkansen of retentietijden (BG008). |
| BG057 | Worker | Parallel proces dat shards verwerkt. Meer workers verkorten de doorlooptijd zolang CPU, geheugen en schijf niet de grens zijn. Op een gedeelde machine krijgen workers een lage prioriteit, zodat een GPU-training voorgaat. |
| BG058 | Seed | Bestaande structuur waarop een expansieregel wordt toegepast. Seeds die tot een evaluatiepanel behoren, worden uitgesloten om lekkage te voorkomen. |
| BG059 | Expansieregel | Chemische reactieregel (reactie-SMARTS) die een bekende natuurstofbewerking nabootst, zoals hydroxylering of glycosylering. De regel wordt op iedere passende positie toegepast, zodat positie-isomeren behouden blijven. Een product is een structuurhypothese, geen aangetoonde natuurstof. |
| BG060 | Massaband | Opdeling van een structuurtabel naar neutrale massa in vaste stappen, hier 50 Da. Een massavenster hoeft dan alleen de relevante bestanden te lezen. |
| BG061 | Sidecar | Aanvullende tabel die via een sleutel aan een bestaande dataset hangt, in plaats van die dataset opnieuw te publiceren. |
| BG062 | Watchdog | Bewakingsproces dat een job stopt als er te lang geen nieuw checkpoint verschijnt, zodat een hangende GPU-job niet ongemerkt rekentijd blokkeert. Na een stop moet de job expliciet worden herstart en moet die herstart worden gecontroleerd. |

## Gebruik in analyses en samenwerking

Een scoreverzoek moet ten minste BG004, BG029, BG031, de metriekterm, split en bronversie benoemen. Een publicatieverzoek moet BG010–BG014 en BG048 omvatten. Een onafhankelijkheidsclaim moet BG023–BG028 en het panelmanifest beschrijven. Zo worden dezelfde woorden door onderzoekers, software-agents en reviewers met dezelfde betekenis gebruikt.

Bij een nieuwe betekenis wordt een nieuwe term of expliciete versie toegevoegd. Een historische termdefinitie blijft bij de bestaande claims terugvindbaar. De huidige glossary is een documentartefact; centrale term-ID-validatie in alle scripts is nog niet geïmplementeerd.
