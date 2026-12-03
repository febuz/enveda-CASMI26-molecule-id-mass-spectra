# Leeswijzer

De hoofdvraag van deze monografie is hoe we uit een gemeten fragmentpatroon een bruikbare ranglijst van molecuulstructuren verkrijgen, en welk bewijs nodig is om een verbetering geloofwaardig te noemen. De hoofdstukken volgen die vraag op verschillende detailniveaus. De samenvattingen geven de huidige conclusie. De chemische hoofdstukken verklaren waar de informatie in een spectrum vandaan komt. De methodehoofdstukken leggen vast hoe de computer die informatie gebruikt. De resultatenhoofdstukken toetsen vervolgens of de verwachte winst daadwerkelijk is gemeten.

## Eén redenering door het hele boek

De redenering begint bij de query: alle spectra en meetcontext van één molecuul. Daaruit volgen kandidaatstructuren. Alleen een structuur die in die verzameling voorkomt, kan door een gewone rangschikker worden teruggevonden. Een generator kan de verzameling uitbreiden; een betere scorer kan een aanwezige waarheid hoger plaatsen. Beide veranderingen moeten uiteindelijk in dezelfde volledige uitvoering een geldige lijst opleveren. Dit onderscheid tussen relevantie, accuratie en tijdigheid vormt de verbinding tussen de hoofdstukken.

Relevantie betekent hier exact kandidaatbereik onder de gekozen chemische identiteit. Accuratie betreft de uiteindelijke plaats van die identiteit. Tijdigheid betreft gemeten walltime en middelengebruik van de hele keten. Een hoge spectra-overeenkomst bewijst geen correcte structuur, een hoge dekking geen goede rangschikking en een snelle deelberekening geen snelle complete inzending.

## Leesroutes

Wie de methode technisch wil reconstrueren, leest eerst de symbolen en hoofdstuk 5 over de score, daarna hoofdstuk 45 over de volledige inferentieketen. Hoofdstuk 83 verbindt kandidaatgeneratie met rangschikking. Hoofdstukken 121 tot en met 123 verdiepen de CAS9-modelontwikkeling; hoofdstuk 128 koppelt definities en code. Waar een beschreven uitbreiding nog geen productiefunctie heeft, staat dat uitdrukkelijk vermeld.

Wie de resultaten wil beoordelen, begint bij het actuele versieregister in het voorwerk, leest de historische attributie in hoofdstuk 49 en de synthese in hoofdstuk 97. Hoofdstuk 127 behandelt de beperkte informatiewaarde van kleine leaderboardverschillen en de kalibratie van verwachtingen. Een vroegere verwachting wordt daar niet achteraf aangepast aan haar uitslag.

De hoofdstukken over chemie, ionisatie, instrumenten en fragmentatie verklaren de fysische beperkingen van deze keten. De theoretische verdieping bespreekt welke aanvullende informatie mogelijk beschikbaar is. Zij is geen lijst van reeds gemeten productieverbeteringen. Oude experimenten blijven als gedateerde voorgeschiedenis aanwezig; de actuele stand volgt uit de peildatum en de officiële referenties in het voorwerk.

## Wat de bewijsniveaus betekenen

Een theoretische afleiding maakt een mechanisme precies. Een ontwikkelproef onderzoekt dat mechanisme op een benoemd panel. Een uitvoeringstoets controleert code, invoercontract, chemische normalisatie en uitvoer. Een bevestigingsproef gebruikt vooraf afgeschermde identiteiten. De officiële publieke score komt uit een verborgen heruitvoering door Kaggle. Geen van deze toetsen vervangt de andere.

De eenheid van generalisatie is de molecuulidentiteit. Alle spectra van die identiteit behoren bij dezelfde trainings- of evaluatiefold. Wanneer een resultaat nieuwe skeletten betreft, geldt bovendien een expliciete skeletuitsluiting. Een vermelding buiten één trainingsbibliotheek is daarvoor onvoldoende. De manier waarop vooraftraining en synthetische spectra zijn geselecteerd hoort eveneens bij deze controle.

## Hoe formules en resultaten worden gelezen

Bij iedere formule staan grootheden, toepassingsbereik en aannamen. Een formule voor een rangscore is niet automatisch een gekalibreerde kans. Een berekend oracle-plafond gebruikt informatie die het operationele model niet heeft. Een gevoeligheid voor veronderstelde klassegewichten is geen meting van de verborgen klasseverdeling.

Resultaattabellen noemen daarom de noemer, metriek, referentie en bewijssoort. Een onbekende of lopende score blijft leeg met een status; zij wordt nooit als nul of als voorspelde winst ingevuld. Verwijzingen naar modelversies volgen de scoregrensregel van 2 december. Paperedities, technische kernels en modelnamen zijn afzonderlijke identificatoren.
