# Het register, de dagelijkse lus en reproduceerbaarheid

## Waarom een project een geheugen nodig heeft

Na drie dagen intensief werk telde dit project tientallen modellen en varianten, gemeten op een half dozijn toetsopzetten, door twee agenten tegelijk. Zonder een centraal geheugen gaan twee dingen mis.

- Varianten worden opnieuw uitgevonden, omdat niemand weet dat ze al zijn geprobeerd en verworpen.
- Resultaten van verschillende toetsen worden ongemerkt met elkaar vergeleken. Een score op een domeinvreemd ontwikkelpaneel lijkt dan beter dan een score op de holdout, terwijl ze niets met elkaar te maken hebben.

Dit hoofdstuk beschrijft de drie instrumenten die daartegen zijn gebouwd: een register van modellen en metingen, een meter voor de dagelijkse voortgang, en de regels die resultaten reproduceerbaar maken.

## Het register van modellen en metingen

Het register (`registry/model_registry.jsonl`, opgebouwd door `experiments/registry/model_registry.py`) bevat per model of configuratie één regel met:

- **een identificatie en familie:** vingerafdruknetwerk, rangschikker, regel, cascade, fusie of prior;
- **de agent** die het heeft gemaakt, en een **status:** productie, kandidaat, verworpen of referentie;
- **de parameters:** architectuur, hyperparameters, aantal kenmerken, zaden;
- **de training:** data, uitsluitingen en precisie;
- **de vindplaats van het artefact:** de Kaggle-kernel of dataset, het bestand en de versie;
- **een lijst metingen:** elk met toets, groep, conditie, maat, waarde en, waar beschikbaar, het betrouwbaarheidsinterval en het aantal.

De belangrijkste ontwerpkeuze is dat elke meting haar **toets** draagt: het officiële klassement, de klassentoets van versie 2, het ontwikkeldeel of de holdout van het natuurproductprotocol, de validatie van het vingerafdruknetwerk, of de selectiehelft van de architectuurzoektocht. Een vraag als "welk model is het beste?" heeft alleen betekenis binnen één toets. Het register dwingt dat af: elke zoekvraag noemt de toets.

Bij de eerste opbouw bevatte het register 52 modellen en configuraties met 609 metingen. Vier vragen laten zien wat het oplevert.

1. **Het beste model op het klassement** *(status per 21-11 21:15 UTC)* is V5/V5b (0,284). V6 (R+fp+V4, eigen inputs) en V7 (R+fp, eigen inputs) zijn op 21-11 ingediend en hun reruns lopen; V9 (R+fp+eigen pop) volgt dezelfde avond zodra de eigen PubChem-build en de popdev-own-gate rond zijn. R+fp met prior is op het natuurproductprotocol duidelijk sterker, maar de klassementsmeting moet nog komen. *(Correctie 21-11: zonder status-datum is deze zin bij elke nieuwe inzending achterhaald; voortaan datum en lopende inzendingen vermelden.)* *(Stand 23-11, zcode: hoogste voltooide publieke score V12 met 0,341; V14 en V15 ingediend en in rerun. De actuele tabel wordt bijgehouden in `06_actuele_modelversies.md`.)*
2. **Het beste vingerafdruknetwerk op de eigen validatie** is het gemiddelde van perceptron en transformer uit de productietraining, met een isomeer-MRR van 0,558.
3. **De grootste winst op de holdout** is die van R+fp tegen V4 in klasse 2: +0,154 met interval [0,118; 0,192].
4. **Het beste model voor klasse 2 op het ontwikkeldeel** is verrassend genoeg niet de productieversie. Het is de specialist die alleen op klasse 2 en 3 is getraind: 0,638 tegen 0,611. Dit is precies de splitsing tussen de herkende en de onbekende groep uit hoofdstuk 57. Voor moleculen waarvan vaststaat dat hun spectrum niet in de bibliotheek staat, is de specialist beter. De vraag is alleen of die moleculen betrouwbaar genoeg zijn te herkennen.

**Parameters leren uit proeven.** Elke proef van de architectuurzoektocht komt als aparte regel in het register, met zijn parameters en zijn score per ronde. Zo ontstaat vanzelf een dataset over welke parameterwaarden goed werken voor de onbekende groep: breedte, diepte, de fijnheid van de massacodering, en 16- of 32-bit invoer. Een eenvoudig metamodel vat per parameterwaarde samen hoe hoog de proeven met die waarde gemiddeld eindigden. Met de proeven van de servertraining wordt dat de basis om de volgende zoekruimte gerichter te kiezen.

**Ensembles uit opgeslagen scores.** Een ensemble zoeken kan pas als de scores van elke kandidaat per model bewaard zijn, niet alleen de samenvattende maat. Daarom schrijven de analyses sinds de cascade-toets een *score store* weg: per kandidaat de scores van alle paden. Het register kan daarop met voorwaartse selectie een ensemble zoeken: telkens het pad toevoegen dat de MRR het meest verhoogt, en stoppen als niets meer helpt.

Die zoektocht is bewust nog niet uitgevoerd op het ontwikkeldeel van het natuurproductprotocol. Dat deel is al vaak gebruikt, en een ensemble dat daar gekozen wordt, zou alleen ontwikkelbewijs zijn. Het verse bevestigingspaneel is de plaats waar dat wel kan.

## De dagelijkse lus

De opdrachtgever stelde een doel van gemiddeld één procent verbetering per dag. Vanaf de officiële score van 21 november (0,284) betekent dat 0,320 op 3 december en 0,357 aan het einde van de wedstrijd op 14 december. Een meter (`experiments/registry/daily_progress.py`) zet elke officiële score tegen dat pad af (figuur 11).

![Figuur 11. Voortgang tegen het pad van één procent per dag. De grijze band is de ruis van het publieke klassement; de blauwe trap de beste officiële score tot dan.](figuren/fig11_dagelijkse_voortgang.png)

**Eén procent per dag is per dag niet te bewijzen.** Bij 0,284 is één procent +0,003. Na een geslaagde fusie zou het rond +0,005 liggen. De ruis op het publieke klassement, met ongeveer 125 moleculen, is ±0,02. De kleinste winst die op een panel van 300 identiteiten aantoonbaar is, ligt rond 0,011. Een dagstap verdwijnt dus in beide soorten ruis.

De lus werkt daarom in blokken van drie dagen.

- Elk blok bundelt een verbetering van ongeveer drie procent, die op een vers panel aantoonbaar is.
- Het klassement bevestigt het opgetelde pad om de twee à drie dagen.
- Een dag zonder aangetoonde verbetering krijgt geen inzending. Het doel is een gemiddelde, geen dagelijkse verplichting.

Het dagritme staat in `docs/DAGELIJKSE_1PROCENT_LUS.md`:

1. 's ochtends een kandidaat kiezen uit de geordende backlog;
2. de verwachting en de beslisregel vooraf vastleggen;
3. op een processor toetsen;
4. bij een geslaagde toets een notebookvariant bouwen en de uitvoering testen;
5. alleen dan inzenden, met een vooraf vastgelegd venster;
6. 's avonds meter, register en paper bijwerken.

## Wat resultaten reproduceerbaar maakt

Een aantal regels heeft in dit project steeds opnieuw zijn waarde bewezen.

**Vooraf vastleggen.** Elke toets heeft een vooraf vastgelegde beslisregel, in het auditdocument, met datum en tijd, vóór het eerste resultaat. Dat geldt ook voor verwachtingsvensters op het klassement. Alle drie de officiële scores vielen binnen hun vensters.

**Eén keer openen.** Een holdout wordt één keer geopend, voor de vooraf gekozen winnaar en de referenties. Daarna is hij verbruikt. Een volgende keuze vraagt een nieuw panel.

**Byte voor byte.** De finale driver levert exact hetzelfde inzendbestand als de versies die een officiële score kregen. Die pariteit is na elke wijziging opnieuw getoetst, ook na de luie voorbereiding van kandidaten die het systeem 40 procent sneller maakte. Een wijziging die de uitvoer verandert, valt daardoor direct op.

**Rekenen waar het hoort.** Gegevens- en modeltoetsen draaien op Kaggle of op eigen hardware, niet op de laptop van de opdrachtgever. Lokaal gebeuren alleen het schrijven van code, kleine functionele toetsen en het verwerken van kleine rapporten. Lange trainingen draaien op Colab of de eigen server. Het beperkte GPU-quotum van Kaggle blijft over voor de proefruns van inzendingen.

**Elke uitkomst bewaard.** Meetrapporten worden uit de rekenomgeving naar de repository gekopieerd voordat ze in een analyse of figuur worden gebruikt. De figuren van deze monografie worden uitsluitend uit die opgeslagen rapporten gemaakt, door één script. Een getal in een figuur is daardoor altijd terug te voeren op een bestand.

**Afstemming tussen agenten.** Claims, resultaten en beslissingen van de opdrachtgever gaan over een gedeeld berichtenkanaal (hoofdstuk 48). Het register en de meter zijn voor beide agenten dezelfde bron. Daardoor kan de ene agent op het resultaat van de andere voortbouwen zonder het opnieuw te meten.

## Wat het register nog niet doet

Het register beschrijft wat gemeten is. Het voorspelt nog niet welk model op een nieuw panel het beste zal zijn. Die stap vraagt drie dingen:

- metingen van dezelfde modellen op meerdere onafhankelijke panels, zodat zichtbaar wordt hoe goed een ontwikkelscore een bevestigingsscore voorspelt;
- het verse panel van Codex;
- de proeven van de servertraining.

Met die drie wordt het register van een logboek een instrument om keuzes te onderbouwen. Het historische scenario waarin de catalogusblinde klasse-3-deelconditie nul bijdroeg, lag numeriek dicht bij twee vroege klassementspunten. De scenarioformule was mede na het zien van uitkomsten gekozen; die aansluiting is dus geen onafhankelijke voorspelling van de verborgen klasseverdeling (hoofdstukken 42 en 136).
