Correctietekst voor hoofdstuk131
===============================

Bijbehorende review: REVIEW_H131_2026-12-04.rst. Dit is nieuwe voorgestelde
tekst voor de auteur, geen wijziging van diens ongecommitte hoofdstuk.
Geen nieuwe uitvoer- of scoreclaims.

Aanvullende bronbeschrijving: MARINA_DB_2026-12-04.rst behandelt
Zenodo-record23467495, de afzonderlijke rollen van MARINA-model, MARINA-DB
en MARINA-Bench, gesimuleerde versus gemeten spectra en CC BY-NC4.0.

Methode en kandidaatselectie
---------------------------

De voorgestelde volledige variant V39p combineert het V39o-kandidaatpad met
ICEBERG- en GLACIER-scores. V39o gebruikt Morgan-bits van de ruwe
outputstructuur, een mengsel van probability-Tanimoto en CSI-log-odds in het
PubChem-prefilter, en maximaal600 PubChem-kandidaten. Voor extreme
massavensters blijft een populariteitscap van150000 structuren bestaan.
Deze wijzigingen vergroten of veranderen de geselecteerde pool; een hogere
kandidaatdekking of officiële score is daarmee nog niet bewezen.

De bestaande recallmeting onderscheidt de oude POP-regel, FP-only en FP+CSI.
Bij K=300 zijn hun FRESHDEV-recalls0,800/0,730/0,800. Op NPDEV zijn dat
0,8488/0,7901/0,8210, op TIMSDEV0,9545/0,9091/0,9182. De gemelde verbetering
van CSI is dus ten opzichte van FP-only. Het panel is gericht op bekende
moleculen; de 30k-cap verwijderde in deze meting geen waarheden. Een grotere
productiepool en recall op onbekende natuurstoffen blijven afzonderlijke
onderzoeksvragen.

Voorwaartse modellen en daadwerkelijke fusie
------------------------------------------

ICEBERG voorspelt een fragmentatiegraaf en daarna de spectrale bijdragen
van de fragmenten. GLACIER gebruikt een single-stage transformer voor
fragmentdetectie op molecuulgrafen en voorspelt de bijbehorende intensiteiten.
Beide beginnen met een kandidaatstructuur. Hun overeenkomst met een gemeten
spectrum kan kandidaten rangschikken; zij leveren hier geen zelfstandige
de-novo-kandidaatgenerator of garantie op fysische juistheid.

In de teruggelezen V39p-bron worden groepen met minstens twee kandidaten
van dezelfde brutoformule herschikt. De code gebruikt:

.. math::

   s(c)=z(s_{\mathrm{base}}(c))+0.5z(s_{\mathrm{ICE}}(c))+0.5z(s_{\mathrm{GL}}(c)).

De z-normalisatie gebruikt de beschikbare eindige waarden binnen de groep;
een ontbrekende modelscore krijgt z=0. De vaste gewichten zijn0,5.
Kandidaten behouden de slots van hun formulegroep en de uiteindelijke uitvoer
bevat25 kandidaten. De basisscore is hier geen inverse rangscore.

De AS355-uitbreiding maakt GLACIER ook beschikbaar wanneer geprotoneerde
queryspectra ontbreken, door andere positieve adducten als[M+H]+ te labelen.
In deze bron verandert uitsluitend het adductlabel, niet de precursor of
gemeten pieken. Dit is een ongetoetste proxyhypothese; er is geen uitgevoerde
massashift of bewezen adductequivalentie. Bij de beoordeling blijven echte
[M+H]+-spectra en proxygevallen daarom herkenbaar.

Wat de bestaande ontwikkelmeting laat zien
-----------------------------------------

De vaste V26e-top60-proef met BIO-bonus en beide forward-modellen gaf over
alle300 identiteiten een gewogen delta+0,025431 tegenover alleen de BIO-bonus,
met90%-interval[+0,015157;+0,035921]. Dit is een verkennende vergelijking op
hergebruikte DEV, zonder klasse1 en zonder het volledige V33/V39-kandidaatpad.

Op de108 identiteiten zonder MassSpecGym-waarheid is die delta+0,002073,
met90%-interval[-0,009740;+0,013950]. Klasse2 verandert daar met-0,010613,
klasse3 met+0,007629. Deze uitkomst toont geen zekere gewogen verbetering.
De meting verklaart ook niet causaal het verschil met historische officiële
scores. V39p moet op zijn eigen voltooide uitvoer en resultaat worden beoordeeld.

PubChem-atlas en reproduceerbaarheid
-----------------------------------

De publieke ICEBERG-atlas bevat vooraf voorspelde spectra voor PubChem-
structuren. De auteurs omschrijven deze als ICEBERG2.1, NIST23-getraind.
Dit is een andere bron dan de MassSpecGym-checkpointarm. De eigenaar heeft
de publieke atlas op4 december toegestaan mits de gebruikte retrievalcode
wordt meegeleverd; die toestemming verandert de modelherkomst niet.

De eigen ophaalnotebook develuse/casmi26-iceberg-atlas-retrieve-20261204/1
bevat de volledige code en configuratie. De vaste CPU-controle voor C2H6O
en C3H8O is geslaagd:30 en48 spectra,8250 en13776 bytes. De feitelijke
ophaaltijden waren2,99 en2,38 seconden, exclusief notebookstart. Dit zijn
technische metingen voor kleine formules, geen CASMI-throughputbenchmark.

De publieke aanvraag bevat formule, adduct en expliciet model=iceberg.
Het ontvangstbewijs bewaart URL, UTC, responseheaders en SHA256 per MGF.
De originele bestanden blijven in de private remote uitvoer. Een toekomstige
gebruikende cel moet naar die exacte notebookversie, broncel en bestandshash
verwijzen. De servercheckpoint is niet geverifieerd; HTTP-tijdstempels bewijzen
geen modelrelease. Ontbrekende kandidaten, energieën of adducten krijgen een
zichtbare status. In de huidige V39p-bron is atlasmatching nog niet aangesloten.

Rekenbudget en vervolg
----------------------

De pijplijn combineert GPU-versnelde inferentie met CPU-voorbereiding en
matching. GPU-aanvraag is geen bewijs dat alle onderdelen op CUDA draaien.
Apparaatgebruik en doorlooptijd komen uit de bestaande volledige run.
Het bronmanifest moet de hash van de werkelijk geschreven driver vastleggen;
de nu geconstateerde oude literal wordt eerst administratief gecorrigeerd.

Conform de laatste eigenaarsinstructie testen we uitsluitend inhoudelijk
verschillende volledige modelversies opGPU, op een platform per versie.
Geen dubbele notebooks, tussenstageproeven of tweede-platformreplays.
Een eventuele meta-rangschikker blijft een apart voorstel totdat OOF-groepen,
pandas-vrije pakketcompatibiliteit, vaste keuzes en onafhankelijke evaluatie
zijn uitgewerkt. Hij start niet automatisch een nieuwe GPU-proef.
