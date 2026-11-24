# Databronnen en een instrumentgerichte strategie voor CASMI

## Wat de herkomst ons leert

De competitie is samengesteld door een Enveda-team. David Healey treedt op als organisator en inhoudelijk aanspreekpunt. De officiële auteurslijst noemt daarnaast onder anderen Christoph Krettler, Tobias Kind, Marie Killian, Erik DeBloois en August Allen. Voor Enveda-180, een belangrijke eigen trainingsbron, staat Krettler als eerste auteur vermeld. Een auteurslijst legt niet vast wie ieder individueel testmolecuul selecteerde of verifieerde. Daarom schrijven we de totale dataset toe aan het team. [B1, B2]

De openbare Enveda-180-repository documenteert toegang tot oorspronkelijke Bruker-meetbestanden, Enamine-stoffen met structuurmetadata, interne Databricks-registers en koppelingen tussen stoffenpools en meetruns. Dit is projecttoegang; persoonlijke rechten zijn niet openbaar. Dezelfde repository beschrijft extractie over verschillende adducten. [B2]

Voor onze methode is deze herkomst bruikbaar omdat zij twee onderzoeksvragen oplevert. Welke bekende chemische structuren en referenties konden de samenstellers controleren? En welke eigenschappen van hun meet- en verwerkingsketen komen terug in de spectra? Alleen de tweede vraag kan een ontbrekende openbare referentie soms compenseren. Een meetcorrectie maakt een volledig ontbrekende structuur op zichzelf niet beschikbaar.

## Bronnen onderscheiden van vermoedelijke toegang

| Bevinding | Onderbouwing | Wat hieruit volgt |
|---|---|---|
| Healey is organisator; Enveda-180 heeft Krettler als eerste auteur | Officiële competitie en eigen repository [B1, B2] | Er is een herkenbaar organiserend en technisch team; één exclusieve datasetsamensteller is niet vastgesteld |
| Ruwe Bruker-bestanden en interne Databricks-registers | Eigen pipelinebeschrijving [B2] | Het team kon spectra aan stoffen en meetruns koppelen |
| Brede openbare spectrumbronnen naast Enveda-data | Officiële dataomschrijving [B3] | Brondekking en verwerkingsverschillen moeten afzonderlijk worden onderzocht |
| NMR-structuuronderzoek binnen Enveda | Publicatie met onder meer Healey, Kind en Krettler [B4] | Aanvullende expertise is aangetoond; NMR-bevestiging van ieder CASMI-testmolecuul niet |
| Reaxys-presentatie en een vacature die commerciële zoekmiddelen noemt | Elsevier-evenement en Enveda-vacature [B5, B6] | Er is organisatiebewijs voor gebruik of beoogd gebruik; inzet bij CASMI en individuele toegang blijven onbekend |

Een intern bekende structuur kan buiten openbare spectrumverzamelingen vallen. De test omvat bovendien ook analogen en synthetische verbindingen die op natuurlijke stoffen lijken. Een uitsluitend op catalogusbekendheid gebaseerde natuurproductprior kan daardoor een juist antwoord onderwaarderen. Dit motiveert een brede kandidatenruimte en een getoetste zachte prior. Het motiveert geen poging om de verborgen antwoorden uit persoons- of organisatiegegevens te reconstrueren. [B3]

## Helpt het om Bruker te doorgronden

Ja, wanneer we de volledige meetketen onderzoeken en de bijdrage meten. Een bruikbare indeling is: chemische ionvorming, acquisitie op de timsTOF, kalibratie en omzetting naar pieklijsten, en vervolgens de eigen scoreberekening. Een afwijking kan in elk van die stappen ontstaan. De naam Bruker alleen wijst de oorzaak niet aan.

Een constante massaverschuiving, een procentuele schaalfout en een ander fragmentatiepatroon vragen verschillende oplossingen. Een meetwaarde 0,00055 Da verschuiven kan een massafout herstellen. Zij kan geen ontbrekende piek terugmaken en geen verandering in relatieve intensiteiten door een andere botsingsenergie verklaren. Een apparaatgebonden model dat dat onderscheid niet maakt, kan juist nieuwe fouten introduceren.

De producent noemt onder gespecificeerde omstandigheden massanauwkeurigheden van ongeveer twee ppm met externe kalibratie en minder dan één ppm met interne kalibratie. Dit zijn productspecificaties onder voorwaarden; zij zijn geen gemeten foutverdeling van de CASMI-bestanden. [B7] Onze tolerantie moet daarom worden afgeleid uit passende, gelabelde ontwikkelmetingen en de eigen verwerking.

## Een concrete aanwijzing uit de kalibratiecode

De onderzochte bronversie van Enveda-180 gebruikt voor positieve natriumformiaatclusters een constante die overeenkomt met de neutrale natriummassa. Een deelnemer signaleerde dat dit een verschuiving van ongeveer één elektronenmassa kan geven en rapporteerde een verschil van circa 0,49 millidalton tussen positieve en negatieve fragmentmetingen. Healey antwoordde dat werd nagegaan welke testspectra met die verwerkingsversie waren gemaakt. In de geraadpleegde hostreactie is die toepasselijkheid nog niet bevestigd. De code ondersteunt de controleerbare aanwijzing; de gerapporteerde meetuitkomst is niet door ons gerepliceerd. [B8, B9]

Deze aanwijzing betreft een verwerkingskeuze. Zij is geen bewijs voor een algemeen defect van timsTOF-hardware. Ook staat niet vast dat alle meetbatches dezelfde correctie nodig hebben. De geraadpleegde code is vastgezet op commit `2fb7a301470d3ead68769e07bdf736749f67182f`; alleen kleine bronbestanden zijn voor deze audit bewaard.

De kalibratiecode bevat naast formiaatclusters ook andere ionankers en fit standaard een intensiteitsgewogen rechte lijn. Zelfs als de clusterreferenties verschoven zijn, hoeft het uiteindelijke residu daarom niet overal dezelfde constante te zijn. Dat is een gevolgtrekking uit de code, geen nieuwe meetuitkomst. Het ondersteunt de vergelijking tussen een constante en een massa-afhankelijke foutterm. [B8]

De orde van grootte volgt uit ongeveer 0,00054858 Da elektronenmassa. Voor een enkelvoudig geladen ion is een constante afwijking in Da om te rekenen naar ppm:

$$
\delta_{ppm}(m)=10^6\frac{\delta_{Da}}{m}.
$$

| m/z | Constante afwijking in Da | Afwijking in ppm |
|---|---|---|
| 100 | 0,00054858 | 5,49 |
| 200 | 0,00054858 | 2,74 |
| 500 | 0,00054858 | 1,10 |
| 1000 | 0,00054858 | 0,55 |

Dit is een rekenvoorbeeld, geen gemeten CASMI-foutcurve. Een constante afwijking kan vooral bij kleine fragmenten relatief zwaar wegen. Onze bestaande fragmentroute gebruikt een absolute tolerantie van 0,005 Da; de entropiematcher gebruikt minstens 0,01 Da. De mogelijke verschuiving is respectievelijk ongeveer elf en vijf procent van die toleranties. Een effect kan optreden bij pieken dicht bij een matchgrens, maar een grote identificatiewinst volgt hier niet uit.

Precursor en fragmentmassa worden afzonderlijk getoetst. Als beide dezelfde constante afwijking hebben, valt die bij hun massaverschil weg:

$$
(m_{prec}+\delta)-(m_{frag}+\delta)=m_{prec}-m_{frag}.
$$

Dat verklaart waarom een verliesmassakenmerk soms stabieler kan zijn. De gelijkheid geldt alleen bij dezelfde additieve fout en een passende ladingsconventie. Zij bewijst niet dat de export inderdaad beide assen gelijk heeft verschoven. Ook mag na gebruik van een protonmassa niet nogmaals een elektronenmassa worden afgetrokken. Hoofdstuk 101 behandelt die adductboekhouding.

## Instrumentverschillen scheiden van chemische verschillen

Enveda-180 biedt veel spectra op een passend instrument, maar overwegend van synthetische screeningsverbindingen. De kleinere natuurproductvoorbeelden sluiten chemisch beter aan. Buitenbronnen verbreden de chemie, maar verschillen in acquisitie en voorbewerking. Daardoor zijn instrument, bron en chemische samenstelling gedeeltelijk met elkaar verweven. [B2, B3]

De ontwikkelvergelijking moet deze verwevenheid zichtbaar maken. Op identiteiten die in verschillende bronnen zijn gemeten vergelijken we dezelfde structuur tussen instrumentgroepen, polariteiten en beschikbare energieniveaus. Alle spectra van een toetsidentiteit blijven buiten training. Waar een chemische groep maar in één instrumentbron voorkomt, kan het verschil niet als zuiver instrumenteffect worden geschat. Een bronlabel of ontbrekend veld wordt geen bewijs van een chemisch kenmerk.

Botsingsenergie wordt als gemeten context behouden. Een spectrum dat meerdere energieniveaus combineert is geen enkel spectrum op de gemiddelde energie. Een eerste model krijgt daarom de energielijst, polariteit, adduct en een indicator voor samengevoegde metingen. Het vergelijkt deze context met passende referenties. Een globale conversie van alle instrumenten naar dezelfde energierespons is pas verdedigbaar na een gepaarde toets.

Ionmobiliteit en collisional cross section kunnen elders extra structurele informatie geven. De beschreven CASMI-querykolommen leveren die waarden echter niet aan. We maken daarom geen directe CCS-afstandsfeature voor een query zonder gemeten CCS. Eventuele training met aanvullende modaliteiten blijft een afzonderlijke hypothese; voorspelde waarden tellen niet als metingen.

## Eerst het foutmodel vastleggen

Voor een gelabeld ontwikkelspectrum is het precursorresidu de gemeten m/z minus de waarde die uit de referentiestructuur, lading en adduct volgt. Een eenvoudige diagnose vergelijkt per polariteit en herleidbare bron twee modellen: alleen een constante verschuiving en een verschuiving plus een term evenredig met m/z.

$$
r_i=a_{p,s}+b_{p,s}m_i+\epsilon_i.
$$

Hier duidt p de polariteit en s een daadwerkelijk bekende bron of meetbatch aan. Als batchinformatie ontbreekt, claimen we geen batchcorrectie. Het model wordt alleen op trainingsidentiteiten geschat. De gecorrigeerde fout wordt op andere identiteiten gemeten. Een robuuste fit beperkt invloed van verkeerd geannoteerde adducten en uitschieters. Zowel mediaan als brede staarten blijven zichtbaar: een kleinere gemiddelde fout kan samengaan met meer ernstige fouten.

Voor fragmentresiduen zijn vooraf vastgelegde ionankers of betrouwbare referentiemetingen nodig. De beste formule zoeken in een zeer ruime formuleverzameling en diezelfde match gebruiken om een verschuiving te bewijzen is circulair. De proef gebruikt daarom vooraf gekozen ankers, een onafhankelijke toetshelft en een negatieve controle met verschoven lokvogelmassa's. Te weinig ankers betekent onvoldoende bewijs voor correctie, geen geschatte nulafwijking.

Een labelvrij onzekerheidsmodel is een tweede mogelijkheid. Het kan een vooraf vastgelegde menging gebruiken van een onverschoven en een verschoven massarespons. Beide mogelijkheden worden dan gewogen in plaats van alle pieken hard te verplaatsen. Menggewichten en toleranties worden op toegestane ontwikkeldata gekozen en voor bevestiging bevroren. Er worden geen nieuwe parameters geschat uit de verborgen test of de downloadbare voorbeeldtest.

## De prioriteiten voor de volgende ontwikkelfase

| Prioriteit | Proef | Primaire vraag | Concrete uitkomst |
|---|---|---|---|
| P0 | Bronnen en beschikbare velden vastleggen | Welke bron, kalibratieversie en meting is werkelijk bekend? | Versiemanifest, overlapcontrole en ontbrekende-veldenregister |
| P1 | Precursor- en fragmentresiduen onderzoeken | Is er een reproduceerbare constante of schaalafwijking? | Foutcurven per polariteit, m/z en bekende bron, met intervallen |
| P2 | Zelfde structuren tussen instrumenten vergelijken | Welke afwijking blijft bestaan als de chemie gelijk blijft? | Gepaard spectrumverschil en identificatieverschil op toetsidentiteiten |
| P3 | Energie en adducten expliciet gebruiken | Helpt gemeten acquisitiecontext boven het vaste model? | Gepaard MRR-, top-1- en robuustheidsverschil |
| P4 | Kandidatenprior herzien | Verliest het model plausibele analogen of synthetische kandidaten? | Dekking en rangschikking per documentatie- en structuurstratum |
| P5 | De geslaagde wijzigingen samen toetsen | Stapelen de bijdragen zonder kwetsbare groep te schaden? | Bevroren gezamenlijke vergelijking en volledige looptijd |

De volgorde is bewust meetbaar. Een dag brononderzoek is nuttig als die een foutklasse afbakent; steeds meer leveranciersdocumentatie lezen zonder toetsbare hypothese is geen voortgang. Grote kandidaatuitbreiding en nieuwe zware modellen krijgen pas prioriteit wanneer dekking of conditionele rangschikking daar aanleiding toe geven.

## Vier vaste vergelijkingen

De eerste identificatieproef heeft vier armen op dezelfde query-identiteiten en kandidaatsets: A0 is de ongewijzigde referentie, A1 verandert alleen de ondersteunde massabehandeling, A2 verandert alleen de acquisitiecontext en A3 combineert beide. Modelcapaciteit, kandidatenbudget en meetvolgorde worden gelijk gehouden of expliciet als kostenverschil gerapporteerd. De interactie is de winst van A3 minus de afzonderlijke winsten van A1 en A2; daardoor wordt stapeling gemeten in plaats van aangenomen.

Een aanvullende vergelijking houdt de beste spectrale route vast en verandert alleen de zachte kandidatenprior. Bekende natuurproducten, analogen en synthetische plausibele structuren blijven toegelaten. De toets rapporteert zowel aanwezigheid van de waarheid als rang gegeven aanwezigheid. Zo wordt een slechtere voorselectie niet verborgen achter een betere scorer op de overgebleven kandidaten.

Voor P1 leggen we vóór meting vast: minstens vijftig onafhankelijke identiteiten per onderzochte polariteit en dekking van minstens drie vooraf gekozen m/z-bereiken. Bij onvoldoende dekking blijft het resultaat een beperkte diagnose. Een voorgestelde correctie gaat alleen door als de absolute mediane bias op de toetsidentiteiten minstens halveert en het 95e percentiel van de absolute fout hoogstens tien procent toeneemt. Deze ontwerpdrempels zijn nog niet getest. De foutmeting vervangt vervolgens geen identificatietoets.

De analyse gebruikt moleculegebonden hersteekproeven, zodat meerdere spectra niet als onafhankelijke stoffen tellen. Voor de drie vooraf vastgelegde effectvergelijkingen A1, A2 en A3 tegenover A0 gebruiken we eenzijdige bootstrapondergrenzen op niveau 1 minus 0,05/3, met minstens 10.000 hersteekproeven. Dit is een vooraf gekozen Bonferroni-benadering met bootstrapintervallen, geen garantie bij een te kleine of niet-representatieve populatie. De volledige puntschattingen en klasseverliezen worden tevens getoond.

Voor een officiële gezamenlijke kandidaat blijven de eerder afgesproken criteria gelden: minimaal 0,020 gewogen MRR-winst tegenover de vastgezette referentie, een positieve gecorrigeerde ondergrens, geen verlies groter dan 0,005 per onderzochte groep of onder het vaste verstoringsprotocol, en een volledige offline uitvoering binnen het budget. De groepsgewichten zijn scenarioaannamen. Ontbrekende groepen krijgen geen stilzwijgende voldoende. Voor onafhankelijke bevestiging worden alle gebruikte bronmodellen op trainingsblootstelling gecontroleerd.

## Wat de eerste opvolgers ons al leren

De inmiddels voltooide ontwikkeldiagnostiek van V19 en V20 ondersteunt terughoudendheid met een eenvoudige route op bibliotheeksterkte. Tegenover V17 heeft V19 op het T2u-paneel ongeveer +0,0010 gewogen MRR en op H1 ongeveer -0,0045. V20 heeft respectievelijk -0,0062 en +0,0036, met klasseverliezen. Dit zijn twee hergebruikte panelen met elk 300 identiteiten en de oudere vaste kandidaatvoorselectie; verstorings- en onafhankelijke bevestigingsuitkomsten ontbreken hier. Zij halen de afgesproken verbetergrens niet. *(Correctie 24-11: de V17-rangschikker, het productiemodel en de H2c-experts met en zonder catalogusvlag gebruiken rk/fusion. Die kenmerken droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De conclusies blijven staan. Het gaat wel om hergebruikte DEV-panelen zonder onafhankelijke bevestiging. De spectrale H2c-expert van V20 gebruikt geen rk/fusion. Tegenover de productierangschikker wint hij in klasse 3 (+0,067 op T2u, +0,162 op H1), maar hij verliest in klasse 2 (−0,085 en −0,123). Bron: AUDIT, "HX-00 result"; bus #282; reports/h2c_modelg_20261123/out/h2c_analysis.json.)*

Deze negatieve uitkomst bewijst niet dat instrumentaanpassing niet werkt. De routekeuze corrigeert immers geen gemeten massafout en modelleert geen energie-afhankelijke fragmentatie. Zij laat wel zien waarom instrumentkennis moet uitmonden in een afzonderlijk gemeten mechanisme. Een laag bibliotheeksignaal alleen vertelt niet of de oorzaak een nieuwe structuur, een ander adduct, een energiemismatch of ruis is. De primaire projectbron is het ongewijzigde bestand `successor_diagnostic.json`; de exacte vindplaats en SHA-256 staan in het begeleidende auditmanifest.

## Wat vóór de volgende avond gereed moet liggen

De eerste overdracht bestaat uit de vastgezette bronnen, de toetsdefinities en een audit van de werkelijk beschikbare velden. Daarna volgen kleine remote CPU-diagnoses voor massaresiduen en bronoverlap. Alleen wanneer die een reproduceerbaar mechanisme tonen starten de vaste identificatievergelijkingen. GPU-training hoort bij de fase met nieuwe spectrumrepresentaties, niet bij de bron- of kalibratieaudit.

De lokale voorbereiding bevat geen nieuwe modelproef, geen massaverschuiving in productie en geen wijziging aan de lopende V19/V20-notebooks. Een uitvoerder krijgt een proefplan met duidelijke ontbrekende resultaten. Het doel voor de volgende avond is een onderbouwde beslissing over de meest kansrijke nieuwe proef en, waar alle eerdere vrijgavevoorwaarden al vervuld zijn, een kandidaat voor indiening. Een onvoltooide kalibratiehypothese krijgt geen inzendslot alleen om het plan af te ronden.

## Bronnen en bewijsgrenzen

B1. [Enveda CASMI 2026 competitie en auteursvermelding](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview). Primaire organisatorbron, geraadpleegd 24 november 2026.

B2. [Enveda-180 repository](https://github.com/enveda/enveda-180). Eigen beschrijving van auteurs, stoffenbron, verwerking en interne registers. README en kalibratiecode zijn als kleine bronbestanden met hash bewaard in `experiments/instrument_domain_20261124/evidence`.

B3. [Officiële competitie-dataomschrijving](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data). Dezelfde providertekst is via de Kaggle-inputkaart van notebook `evgendvorkin/enveda-casmi-2026`, versie 350922451, geraadpleegd. Die weergave is geen nieuwe onafhankelijke bron. Niet alle genoemde interne databronnen zijn beschikbaar voor deelnemers.

B4. [Structure characterization with NMR molecular networking](https://doi.org/10.1038/s42004-025-01839-x). Publicatie over NMR-structuuronderzoek; geen verklaring over de bevestigingsmethode van ieder CASMI-testmolecuul.

B5. [Elsevier Reaxys User Day met Enveda](https://www.youtube.com/watch?v=md49B9c6Od0). Primaire organisatorpublicatie over een presentatie van Greg Miknis uit 2023; geen bewijs van een actuele persoonlijke licentie of gebruik bij CASMI.

B6. [Enveda vacature voor Patent Agent](https://jobs.trueventures.com/companies/enveda/jobs/55683513-patent-agent). Organisatiebron die SciFinder, MineSoft Origin en PatSnap noemt. Een vacature beschrijft taken en gewenste middelen, geen controleerbare licentie-inventaris.

B7. Bruker, productdocumentatie timsTOF Pro en fleX, 4D Proteomics e-book. Fabrikantspecificaties over massanauwkeurigheid onder kalibratievoorwaarden; niet gebruikt als gemeten foutverdeling van CASMI. De vindplaats is geregistreerd in het hoofdstukmanifest.

B8. [Vastgezette Enveda-180-kalibratiecode](https://github.com/enveda/enveda-180/blob/2fb7a301470d3ead68769e07bdf736749f67182f/data_processing/ms_prepper/calibration.py). Directe broninspectie; deze externe code is niet geïmporteerd of uitgevoerd.

B9. [Possible one-electron offset in positive-mode m/z](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/743395). Primaire melding door Bryce Hedelius met reactie van organisator David Healey. De circa 0,49 millidalton is de meting van de melder, niet onze replicatie.

B10. [CODATA 2022 fundamentele constanten](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf). Bron voor de orde van grootte van de elektronenmassa. Deze openbare natuurkundige constante is geen commerciële spectrale bibliotheek.
