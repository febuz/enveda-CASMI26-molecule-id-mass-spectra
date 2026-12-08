# V30 vervolg: Class 2 en Class 3

Status: ontwerp naar aanleiding van de door de eigenaar aangeleverde forumreactie.
Dit is geen externe replicatie, volledig bevroren preregistratie of gemeten winst.
De eerdere contractvalidatie bewijst gegevensbehoud en chemische binding, geen
molecuulidentificatie of betere rangschikking.

## Identificatie en inferenceroute

Een passende precursor, formule en adduct zijn noodzakelijke controles voor een
kandidaat. Zij bewijzen niet dat een nabij bibliotheekspectrum van hetzelfde
analyte afkomstig is. Ook meerdere isomeren kunnen aan die controles voldoen.
Een structurele bronannotatie plus een hoge cosine wordt dus geen geverifieerde
Class 1-identificatie. De koppeling van volledige referentiestructuur aan het
referentiespectrum moet herleidbaar zijn. Een vertrouwde inferenceroute blijft
bovendien een routebeslissing; de werkelijke evaluatieklasse wordt vastgesteld
uit de gelabelde toetsopzet en de vooraf vastgelegde referentie-universums.

Class 1 blijft een bevroren controle op regressies. Nieuwe ontwikkeling richt zich
op Class 2 en Class 3. Een onzekere near-match gaat als voorstel naar Class 2 en
wordt niet als opgeloste query geteld. Voor Class 3 moet constructie ook kunnen
werken wanneer er geen bruikbaar analoog in de broninventaris aanwezig is.

## Twee afzonderlijke vergelijkingen

### Kandidaatdekking

Vergelijk op dezelfde identiteitsgroepen en vooraf begrensde rekentijd:

- de bestaande labelvrije kandidaatpool;
- formule-/massabegrensde structuurconstructie;
- begrensde lokale graafbewerkingen rond beschikbare analogen;
- de unie van beide constructieroutes.

Gebruik voor iedere route dezelfde query-afgeleide formulehypothesen, meetcontext
en harde chemische controles. Geen waarheidsgestuurde formule, bronvariant of
analoge seed. Registreer ruwe union-recall, recall na selectie, top60/top25-dekking,
nieuwe metrische identiteiten, geldigheid en tijd. Extra dekking mag niet als een
verbetering van de rangschikker worden gerapporteerd.

### Rangschikking en stereo-/contextbijdrage

Bevries vervolgens de gemeenschappelijke kandidatenunie. Geef iedere rangschikarm
exact dezelfde metrische identiteiten, labels en bronvarianten. Vergelijk de
huidige basis met behouden acquisitie-/structuurcontext, met chirale kenmerken,
en met een passende verwisselingscontrole. Houd modelselectie, trainingsomvang
en rekenbudget vergelijkbaar. Rangschik volledige representaties vóór de finale
metric-dedup; stereovarianten verbruiken geen extra plaatsen in de officiële top25.

De echte Class 3-constructieroute gebruikt fragment- en bindingsbewijs met massa,
formule en geldigheidsvoorwaarden. Zij krijgt een afzonderlijke dekkingstoets,
ook voor queries zonder geschikte analoge seed. Een mislukte constructie blijft
in de noemer staan.

## Dataverdeling en bewijs

Splits op canonieke compound-/metric-aliasgroepen, niet op spectrumrijen. Alle
spectra, bronaliassen en herhaalde metingen van een identiteit blijven bij elkaar.
Controleer upstream blootstelling, bron-pretraining en kalibratie eveneens. Gebruik
scaffold-disjuncte strata aanvullend, zonder compound-disjunctie daarmee te vervangen.
Catalogusmaskering blijft gelden bij bronannotatie en kandidaatconstructie.

Pas keuzes uitsluitend op TRAIN en gegroepeerde DEV-OOF aan. CONFIRM/HOLD blijven
voor de vastgezette bevestiging. Rapporteer per klasse bereikbaarheid, top1,
MRR@25, ontbrekende metadata en totale looptijd. Bootstrap over identiteitsgroepen;
een gedeelde identiteit in verschillende strata is geen onafhankelijk datapunt.

Exacte stereochemische juistheid vraagt een afzonderlijk, aantoonbaar geannoteerd
labelpaneel. COCONUT-annotaties van kandidaten zijn daarvoor geen query-waarheid.
De genoemde leaderboardvergelijking verklaart geen stereochemieverlies en wordt
niet als effectgrootte of grond voor hyperparameterselectie gebruikt.

## Uitvoercontrole

Controleer de finale uitvoer op de exacte sample-ID-set, rijtelling, ongeldige
SMILES, niet-eindige scores en dubbele officiële metric-sleutels. Controleer
bronbehoud ook vóór die uitvoer: een geldige, metric-unieke CSV kan afkomstig zijn
uit een pipeline die stereochemie of energie-eenheden eerder al heeft verwijderd.

De volgende kwaliteitsrun start pas met een gehashte data-/configuratiebevriezing,
volledige uitsluitingen en passende bron-/modelrechten. De afzonderlijke G0a-poort
van de constructorlijn blijft van kracht. Er wordt geen officiële inzending of
nieuwe GPU-campagne door deze protocolupdate gestart.
