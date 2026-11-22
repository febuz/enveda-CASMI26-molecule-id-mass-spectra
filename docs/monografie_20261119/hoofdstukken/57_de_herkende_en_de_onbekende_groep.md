# De herkende en de onbekende groep

## Twee problemen onder één maat

De wedstrijdmaat behandelt alle testmoleculen gelijk. Inhoudelijk bestaan ze uit twee groepen die om een totaal andere aanpak vragen.

- **De herkende groep.** Van deze stoffen bestaat ergens een gemeten referentiespectrum. Zodra de bibliotheekzoektocht dat spectrum vindt, is de identificatie met hoge zekerheid te geven. Het probleem is dan vooral: de treffer herkennen en vertrouwen, en een isomeer met een gelijkend spectrum niet voor de juiste stof aanzien.
- **De onbekende groep.** Van deze stoffen bestaat geen referentiespectrum, en soms staat zelfs de structuur nergens. Hier moet het systeem uit het spectrum zelf afleiden welke structuur past: via het vingerafdruknetwerk, de fragmentverklaring en de documentatieprior. Voor nieuwe stoffen moet de structuur eerst nog in de kandidatenlijst komen.

Dit hoofdstuk beschrijft hoe het project die twee groepen uit elkaar houdt, welke technieken bij welke groep horen, en wat de metingen tot nu toe laten zien.

## Hoe de groepen worden gedefinieerd

In de klassentoets zijn de groepen per constructie bekend. Klasse 1 is herkenbaar. Klasse 2 en 3 zijn onbekend: in klasse 2 staat de structuur nog in de catalogus, in klasse 3 zijn ook de spectra van naaste verwanten verborgen.

Voor het vingerafdruknetwerk geldt een strengere definitie. Een validatie-identiteit hoort bij de **onbekende groep** als geen enkele trainingsstof er een Tanimoto-overeenkomst van 0,7 of meer mee heeft. Dat is dezelfde drempel als voor klasse 3. Een netwerk dat een naaste verwant heeft gezien, kan een stof herkennen aan die verwantschap. Op de onbekende groep moet het werkelijk uit het spectrum redeneren.

Codex mat hoe de ontwikkelset van het natuurproductprotocol zich verhoudt tot de trainingsset van de rangschikker:

- geen enkele identiteit overlapt exact;
- van de 300 identiteiten hebben er 176 een ringskelet dat in de training niet voorkomt, en 80 een bekend skelet;
- 44 zijn acyclisch;
- de mediane hoogste Morgan-overeenkomst met de training is 0,44.

Het grootste deel van de ontwikkelset is dus ook structureel onbekend.

In de echte test zijn de groepen niet gegeven. Een **klasse-router** schat per molecuul de kans dat het spectrum van de juiste stof in de bibliotheek staat. Hij gebruikt de sterkste bibliotheek-, entropie- en vingerafdruksignalen in de kandidatenlijst. Op het ontwikkeldeel scheidt hij de groepen met een AUC van 0,80. Een tweede router schat of de juiste structuur in de lijst staat, met een AUC van 0,92.

## Wat bij de herkende groep hoort

Voor de herkende groep tellen drie technieken.

1. **Een grote spectrale bibliotheek.** Van 120.000 naar ruim een miljoen spectra.
2. **Vertrouwen in sterke treffers.** In de klassengemengde rangschikker gebeurt dat via de bibliotheekmarges en de tellingen van treffers, niet meer via een harde regel.
3. **Precisie bovenaan.** In de herkende groep telt vooral de eerste plaats. Een specialist die alleen op klasse 1 is getraind, wint daar 0,03 tot 0,05.

Het kwetsbaarste punt van deze groep is ruis. Onder verstoring houdt de regel voor sterke treffers in klasse 1 maar 80 procent van zijn score over. Pieken die wegvallen en ruis duwen echte treffers onder de drempel. De ruiscorrectie die nu wordt getoetst, richt zich vooral op deze groep: pieken boven de precursor verwijderen, isotopen ontdubbelen en per venster alleen de sterkste pieken houden.

## Wat bij de onbekende groep hoort

Voor de onbekende groep tellen andere technieken.

1. **Het vingerafdruknetwerk.** Het netwerk voorspelt uit het spectrum welke structuurfragmenten aanwezig zijn. In de rangschikker voegt dat 0,035 tot 0,043 per klasse toe.
2. **De documentatieprior.** Bovenop de rangschikker levert zij 0,05 tot 0,08 op, ook onder verstoring.
3. **Hoge precisie in de invoer.** De transformer zag massaverschillen van 0,01 dalton niet, omdat zijn massacodering daarvoor te grof was. Juist die verschillen onderscheiden elementen. De architectuurzoektocht kan nu kiezen voor een fijnere codering tot ongeveer 200 cycli per dalton, en voor een invoerlaag die volledig in 32-bit rekent (hoofdstuk 43).
4. **Een architectuur die voor deze groep is gekozen.** De automatische zoektocht selecteert op de onbekende groep en rapporteert de gekozen architectuur apart per groep, op een helft die de zoektocht nooit heeft gezien.
5. **Nieuwe kandidaten.** Voor stoffen die nergens staan helpen alleen nieuwe kandidaten: de PubChem-laag en de biochemische uitbreiding van bekende natuurproducten. Die laatste maakt naar schatting een op de tien nieuwe natuurproducten uit een bekende familie bereikbaar (hoofdstuk 55).

## Waarom de groepen niet simpelweg worden gesplitst

Een voor de hand liggend ontwerp is: eerst de groep bepalen, dan per groep een specialist laten rangschikken. De cascadetoets uit hoofdstuk 52 laat zien waarom dat nog niet werkt.

De specialist voor klasse 1 wint in klasse 1, maar zodra de router een onbekend molecuul naar hem stuurt, gaat het mis. Die specialist heeft geleerd sterke treffers te vertrouwen. Bij een onbekend molecuul is de sterkste treffer per definitie een andere stof. Met een router van AUC 0,80 gebeurt dat vaak genoeg om in klasse 2 en 3 0,03 tot 0,05 te kosten.

Het omgekeerde geldt ook. De specialist voor klasse 2 en 3 scoort op die klassen 0,638 tegen 0,611 voor de klassengemengde rangschikker. Toegepast op herkenbare moleculen zou hij echter juist de bibliotheektreffer wantrouwen.

De klassengemengde rangschikker is daarom het veilige midden: hij weegt de bewijzen per kandidaat en neemt geen harde beslissing per molecuul. Een splitsing loont pas als de router zeker genoeg is. Een concreet voorstel voor het verse panel:

- moleculen met een routerkans van minstens 0,9 naar de specialist voor klasse 1;
- moleculen met een kans van hoogstens 0,1 naar de specialist voor klasse 2 en 3;
- de rest naar de klassengemengde rangschikker.

Of die drempels werken, kan alleen een vers panel uitwijzen. Op het al vaak gebruikte ontwikkeldeel zijn ze achteraf bedacht.

## Bandbreedten per groep

Voor beide groepen is per molecuul een kans op een juist eerste antwoord geschat, met een kruisgevalideerde combinatie van drie schatters. Over alle moleculen samen zijn die kansen redelijk gekalibreerd: de verwachte kalibratiefout is 0,04. Per klasse zijn ze echter 0,05 tot 0,07 te optimistisch.

Daar zit een les in. Een kalibratie die voor het geheel klopt, hoeft niet voor elke groep te kloppen, en juist het onderscheid tussen groepen is waar het om gaat. Kalibratie per groep, bij voorkeur met conforme kandidatenverzamelingen (hoofdstuk 53), is daarom de volgende stap. De grootte van zo'n verzameling is zelf een maat voor de onzekerheid. Eén kandidaat betekent een herkend molecuul. Twintig kandidaten betekenen een onbekend molecuul, waarvoor de fusie meer gewicht aan de openbare pijplijn kan geven.

## Wat de groepen samen betekenen voor de score

De gekalibreerde vertaling uit hoofdstuk 49 geeft de verhouding:

- de herkende groep, klasse 1, is ongeveer een kwart van de test;
- het onbekende deel met een structuur in de catalogus, klasse 2, ongeveer een vijfde;
- de echt nieuwe stoffen, klasse 3, ongeveer de helft.

Het huidige systeem haalt het grootste deel van zijn score uit de eerste twee. De onbekende groep is dus niet alleen de moeilijkste, maar ook de grootste. Daarom richt het werk voor de komende dagen zich vooral op die groep: de architectuurzoektocht op de eigen server, de nieuwe kandidaatlagen en de toets met zekere routering op het verse panel.
