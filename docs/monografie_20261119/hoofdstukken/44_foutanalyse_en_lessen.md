# Wat er misging, en wat dat leert over onderzoek met een verborgen test

## Waarom een hoofdstuk over fouten

Wetenschappelijke verslagen beschrijven meestal wat werkte. De weg ernaartoe, met de keuzes die achteraf verkeerd bleken, verdwijnt uit beeld. In een wedstrijd met een verborgen testset is die weg echter het meest leerzame deel. De vraag is niet alleen welk model uiteindelijk het beste scoorde, maar waarom een team weken lang met grote zorgvuldigheid aan verbeteringen werkte die op de wedstrijd vrijwel geen effect hadden. Dit hoofdstuk beschrijft die vergissingen in dit project, systematisch en zonder ze te verzachten. Het doel is tweeledig: andere onderzoekers in vergelijkbare situaties behoeden voor dezelfde fouten, en voor dit project vastleggen welke werkwijze van nu af aan geldt.

De analyse is opgesteld als een audit van al het eerdere werk, uitgevoerd op 19 november, nadat de officiële score van 0,177 bekend was en de interne metingen tussen 0,40 en 0,61 lagen. De bevindingen zijn gerangschikt naar hun vermoedelijke invloed op de wedstrijdscore.

## Bevinding 1: de validatie leek niet op de test

De zwaarste fout was dat de interne validatie een andere vraag stelde dan de wedstrijd. Hoofdstuk 42 beschrijft dit in detail. Kort samengevat: de validatie simuleerde uitsluitend situaties waarin de ware stof geen referentiespectrum had, terwijl een aanzienlijk deel van de test juist uit stoffen met zo'n spectrum bestaat. Tegelijk stond de ware structuur in de validatie altijd in de kandidatencatalogus, terwijl dat in de test voor een groot deel niet zo is.

Het opmerkelijke is dat dit probleem op 15 november al was opgemerkt. Een due-diligence-rapport van die datum benoemde zowel de overschatting door honderd procent catalogusdekking als de mismatch tussen training en gebruik van het bibliotheekkenmerk. In de vier dagen daarna werd een groot aantal nieuwe experimenten uitgevoerd: een herschikking met een voorwaarts fragmentatiemodel, een classifier van ringskeletten, quantumchemische voorcategorieën, een relatieve rangschikker. Geen van die experimenten herstelde het validatieprobleem. Ze werden allemaal op dezelfde soort panels gemeten.

De les is procedureel. Een bekend validatieprobleem is geen voetnoot bij een rapport. Het is een blokkade die moet worden opgelost voordat nieuwe modelkeuzes op die validatie worden gebaseerd. Een team dat een gebrek in zijn meetinstrument kent en toch doorgaat met meten, verzamelt precieze getallen over de verkeerde grootheid.

## Bevinding 2: de bibliotheek liet de helft van de directe treffers weg

De tweede fout zat in de bouw van de referentiebibliotheek. De productieversie hield per identiteit en ionisatiemodus één spectrum aan en nam daarvan een willekeurige steekproef van 120.000. Bij 275.810 trainingsidentiteiten betekende dat dat ongeveer de helft van de stoffen die direct herkend hadden kunnen worden, geen enkel referentiespectrum in het systeem had.

De beperking had waarschijnlijk een praktische oorsprong: een kleinere bibliotheek is sneller en neemt minder geheugen in. Maar zij werd nooit opnieuw tegen haar kosten afgewogen. De meting in hoofdstuk 42 laat zien dat een bibliotheek van ruim een miljoen spectra tijdens de uitvoering in ongeveer acht minuten kan worden opgebouwd, ruim binnen het tijdsbudget van negen uur. De beperking kostte dus veel en bespaarde weinig.

De les: technische beperkingen die vroeg in een project om pragmatische redenen worden ingevoerd, moeten periodiek opnieuw worden getoetst. Wat op dag één een redelijke vereenvoudiging is, kan op dag tien de grootste beperking van het systeem zijn.

## Bevinding 3: een sterke treffer werd niet vertrouwd

De derde fout was subtiel en hing met de eerste samen. De rangschikker werd getraind op voorbeelden waarin de ware identiteit altijd uit de bibliotheek was verwijderd. Het kenmerk dat de directe bibliotheekovereenkomst van een kandidaat meet, was daardoor voor de juiste kandidaat altijd ongeveer nul. Het model leerde nooit dat een sterke directe treffer een aanwijzing is voor de juiste identiteit.

Bij het gebruik op de wedstrijddata, waar zulke treffers wel voorkomen, wist het model er niets mee te doen. De gemeten gevolgen zijn duidelijk. Met een volledige bibliotheek, waarin de ware stof wel aanwezig was, daalde de score in klasse 1 licht, omdat het model de treffers negeerde en de extra spectra extra afleiders opleverden. Pas met een expliciete regel die sterke treffers vertrouwt, steeg de score in klasse 1 van 0,394 naar 0,744.

De les is algemeen bekend in machine learning, maar wordt in de praktijk vaak gemist: de verdeling van de kenmerken in de training moet overeenkomen met die bij het gebruik. Een kenmerk dat in de training altijd dezelfde waarde heeft voor de positieve klasse, kan het model niets leren over de situaties waarin het anders is.

## Bevinding 4: een onderbemeten rangschikker

De lerende rangschikker van de productieversie was getraind op 156 identiteiten. Voor een rangschikker met 23 kenmerken en honderden kandidaten per query is dat weinig. Tien van die 23 kenmerken waren bovendien algemene moleculaire descriptoren, zoals de berekende verdelingscoëfficiënt, het polaire oppervlak en het aantal ringen. Die beschrijven de kandidaat, maar niet de overeenkomst tussen spectrum en structuur. Een rangschikker die veel gewicht aan zulke kenmerken geeft, leert een voorkeur voor bepaalde soorten moleculen, niet een vaardigheid om het spectrum te lezen.

Bij een eerdere variant van de rangschikker bleek 56 procent van de totale informatiewinst van de beslisbomen afkomstig van één kenmerk: de afwijking tussen de gemeten en de berekende massa, op het niveau van minder dan een miljoenste deel. Op het externe ontwikkelpanel was die afwijking voor de juiste kandidaat mediaan 0,04 ppm, op de wedstrijddata 1,95 ppm. De verklaring is dat precursormassa's in openbare bibliotheken vaak uit de structuur zijn berekend in plaats van gemeten. Een model dat leert dat een vrijwel perfecte massa-overeenkomst het juiste antwoord aanwijst, leert een eigenschap van de bibliotheek, niet van de chemie.

De les: bij elk kenmerk met grote voorspellende kracht moet de vraag worden gesteld of die kracht ook bij de werkelijke toepassing bestaat. Een kenmerk dat te goed werkt, is een waarschuwing.

## Bevinding 5: rekenkracht ging naar procedures in plaats van score

Het project besteedde veel tijd en rekenkracht aan zaken die de score niet direct beïnvloedden. Elk experiment kreeg uitgebreide ontvangstbewijzen, hashes en versieregistraties. Voor tabellen van enkele duizenden rijen werd een gedistribueerd rekenframework ingezet. Er werden een classifier van negen ringskeletfamilies gebouwd, met 34,8 procent nauwkeurigheid en geen aantoonbare winst in de rangschikking, en quantumchemische voorcategorieën, die sterk met molecuulgrootte samenhingen en de rangschikking ook niet verbeterden. Een monografie werd gestart met een doel van honderdduizend woorden.

Reproduceerbaarheid en zorgvuldige documentatie zijn waardevol, en sommige van deze verkenningen waren wetenschappelijk interessant. Het probleem was de volgorde. Ze werden uitgevoerd terwijl de grootste fouten in het systeem, de bibliotheek en de validatie, nog onopgemerkt of onopgelost waren. Een uur besteed aan het herstellen van de bibliotheek leverde in klasse 1 meer op dan dagen aan ringskeletclassificatie.

Een specifiek procedureel element verdient vermelding. Een projectregel verbood het uitvoeren van experimenten op de eigen laptop, en schreef voor dat alle data en modellen op Kaggle of Colab bleven. Die regel had goede redenen: privacy, licenties en het voorkomen van grote downloads. Maar zij maakte van elke test een rondgang via een externe dienst, met wachttijden van minuten tot uren. Snelle iteratie, waarin een idee binnen minuten wordt getoetst en verworpen, werd daardoor onmogelijk. Dit is een afweging die bewust gemaakt moet worden, niet een vanzelfsprekendheid.

Ook het indieningsproces kende problemen. Twee vroege inzendingen faalden bij de verborgen heruitvoering, terwijl de status op voltooid stond. Het foutveld werd pas later gecontroleerd. Dat kostte inzendingsruimte en tijd. De les is eenvoudig: controleer bij elke inzending alle velden van de statusmelding, niet alleen het statusveld.

## Bevinding 6: verbeteringen binnen de ruis

Veel gerapporteerde verbeteringen lagen binnen de meetonzekerheid. De herschikking met het voorwaartse fragmentatiemodel verbeterde de MRR op 256 identiteiten met 0,011. Dat komt overeen met ongeveer drie moleculen, en hoofdstuk 8 laat zien dat het hele verschil door twaalf moleculen werd gedragen. De klassengemengde verkenningen, de ringskeletrouter en de quantum-experts lieten geen winst buiten de ruis zien.

Een forumdeelnemer gaf een nuttig ijkpunt. Het opnieuw trainen van dezelfde rangschikker met een andere willekeurige startwaarde veranderde de score op hun validatieset met tot 0,007. Eén molecuul is op de volledige test ongeveer 0,0025 waard, op het publieke leaderboard ongeveer 0,008. Verschillen kleiner dan ongeveer 0,005 zijn met de gebruikelijke panelgroottes niet betrouwbaar te onderscheiden van toeval.

De les: rapporteer altijd de verwachte ruis naast een gemeten verschil. Train met meerdere startwaarden en meet op voldoende moleculen. En geef een verschil dat binnen de ruis valt geen naam als verbetering, ook niet in een tussentijds verslag.

## Een zevende bevinding: de verleiding van achteraf passende verklaringen

Tijdens de audit zelf deed zich een fout voor die illustratief is. Bij het vertalen van de resultaten per klasse naar een verwachte wedstrijdscore was vooraf een mengformule vastgelegd. Die formule voorspelde voor de productieversie 0,110, ver onder de werkelijke 0,177. Daarna werden twee andere formules bedacht, waarvan één de werkelijke score goed benaderde. De eerste neiging was die formule als gekalibreerd te presenteren. Een onafhankelijke review wees erop dat dit precies de fout was die elders in het project werd bekritiseerd: met één bekend punt en een vrije keuze van de formule bewijst een goede overeenkomst niets.

De correctie was om alle drie de formules te rapporteren, expliciet te vermelden welke vooraf en welke achteraf was gekozen, en alleen conclusies te trekken die onder alle drie standhielden. Vervolgens werd vóór de inzending een verwachtingsvenster vastgelegd. De officiële score van 0,263 viel binnen dat venster. Daarmee werd de toetsopzet prospectief bevestigd, in plaats van achteraf passend gemaakt.

Deze episode laat zien dat methodologische discipline geen eenmalige keuze is. De verleiding om een resultaat te presenteren als sterker dan het is, keert bij elke nieuwe analyse terug. Een tweede paar ogen, en de gewoonte om voorspellingen vooraf vast te leggen, zijn de beste bescherming.

## Een achtste bevinding: een geslaagde proefrun bewijst weinig over de echte herberekening

Elke inzending begint met een proefrun op de kleine, zichtbare voorbeeldtest. Pas daarna rekent Kaggle het notebook opnieuw op de verborgen test. Het fusienotebook liet zien hoe ver die twee uit elkaar kunnen liggen. In het eerste ontwerp draaide het eigen systeem na de openbare pijplijn. In de proefrun ging dat goed, want de openbare pijplijn rekent dan maar op twaalf moleculen en is snel klaar. In de verborgen herberekening begrenst diezelfde pijplijn haar stappen op 8,2 tot 8,8 uur, zodat er binnen de limiet van negen uur geen tijd overblijft. Het eigen systeem zou daar altijd zijn overgeslagen. De proefrun zou zijn geslaagd, de inzending zou een score hebben gekregen, en niemand zou hebben gezien dat er nooit is gefuseerd.

Het omgekeerde kwam ook voor. In de proefrun van het herziene ontwerp sloeg de openbare stap FRIGID zichzelf over. Zijn deadline in de proefrun is 0,4 uur na de start van de sessieklok, en het eigen systeem rekende op dat moment nog. In de echte herberekening heeft FRIGID 8,2 uur, en speelt dit niet. Maar de proefrun toetst dat pad dus niet.

De les is dat elke tijdsafhankelijke beslissing in een notebook twee keer moet worden doorgerekend, één keer voor elke modus. Voor elke stap wordt opgeschreven wanneer zij in de proefrun en in de herberekening begint en eindigt. Een proefrun bewijst dat de code loopt. Over het tijdsverloop van de herberekening zegt zij niets.

## Wat nu de werkwijze is

Uit deze bevindingen volgt een werkwijze die voor de rest van het project geldt.

1. **Eén test-achtige validatie als enige maatstaf.** De klassengesimuleerde toetsopzet is de basis voor alle keuzes. Zij is prospectief bevestigd door een leaderboardscore binnen een vooraf vastgelegd venster.
2. **Scheiding tussen ontwikkelen en bevestigen.** Keuzes worden gemaakt op een ontwikkeldeel. Een bevestigingsdeel wordt per beslissing één keer geopend, nadat de keuze is bevroren.
3. **Selectieregels in code, vóór de resultaten.** De criteria voor het kiezen van een variant staan in de analysecode voordat de resultaten bestaan.
4. **Rapportage per klasse en onder alle mengformules.** Een verbetering moet zichtbaar zijn in de klasse waarvoor zij bedoeld is, en mag geen onaanvaardbaar verlies in andere klassen veroorzaken.
5. **Rapportage per instrument** (toegevoegd 30-11). "Test-achtig" in regel 1 betekent: test-achtig in de klassemenging en gekalibreerd op het klassement. Het betekent niet test-achtig in instrument. De ontwikkelsets FRESHDEV en NP-DEV bevatten vrijwel geen timsTOF, terwijl de test uit timsTOF bestaat. Een winst die het instrument raakt, moet daarom apart op timsTOF worden gerapporteerd en via een gelabelde probe worden bevestigd (hoofdstuk 123, §6.2).
5. **Vooraf vastgelegde verwachting bij elke inzending.** Elke officiële inzending krijgt vooraf een verwachtingsvenster, zodat zij tegelijk een toets van de toetsopzet is.
6. **Prioriteit naar de grootste fout.** Voordat een verfijning wordt onderzocht, wordt gevraagd of er een grotere fout in het systeem zit. Een audit van het hele systeem gaat vóór nieuwe verkenningen.
7. **Coördinatie tussen agenten.** Het werk wordt uitgevoerd door meerdere AI-agenten naast elkaar. Zij coördineren via een gedeeld berichtenkanaal, waarin zij taken claimen en resultaten melden, zodat geen twee agenten hetzelfde werk doen of elkaars wijzigingen overschrijven.

## Slotbeschouwing

Een verborgen testset is een strenge leermeester. Zij beloont geen inspanning, geen elegantie en geen documentatie. Zij beloont alleen het juiste molecuul op de eerste plaats. In de eerste weken van dit project was er veel van het eerste en weinig van het laatste. De ommekeer kwam niet uit een nieuw model, maar uit een betere vraag: waarom lijken onze metingen niet op de wedstrijd? Het antwoord op die vraag leverde in één stap meer op dan alle eerdere verfijningen samen. Dat is misschien de belangrijkste les van dit hoofdstuk: in onderzoek met een onbekende doelverdeling is de kwaliteit van de validatie belangrijker dan de kwaliteit van het model.
