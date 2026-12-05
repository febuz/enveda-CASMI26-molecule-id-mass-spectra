# De volledige inferentieketen

De onderzoeksvraag uit hoofdstuk 5 wordt operationeel gemaakt door een functie die alle spectra van één molecuul omzet in maximaal 25 unieke kandidaatidentiteiten. De score ontstaat pas aan het einde van deze keten. Een nauwkeuriger deelmodel kan het eindresultaat alleen verbeteren als het de relevante kandidaten bereikt, aanvullende informatie levert en binnen het uitvoeringsbudget beschikbaar is. Dit hoofdstuk beschrijft die afhankelijkheden voor de vastgelegde V33a-basis en onderscheidt daarvan de latere forward- en CAS9-proeven.

## Query en chemisch identiteitcontract

Schrijf de query als $q=(S_q,a_q,z_q,e_q)$, waarin $S_q$ de beschikbare spectra bevat, $a_q$ de adductinformatie, $z_q$ de bijbehorende lading en $e_q$ de beschikbare botsingsenergieën. Een query kan verschillende acquisities en polariteiten hebben. Niet elk metadata-element is voor elk spectrum ingevuld; ontbrekende waarden worden volgens een vast invoercontract afgehandeld en geteld. Het aantal spectra is geen extra gewicht in de uiteindelijke MRR. De ranglijst hoort bij de molecuulidentiteit.

De scorer vergelijkt geen letterlijke SMILES. We definiëren

$$
\kappa(G)=\operatorname{IK14}\bigl(\operatorname{Taut}_{2026.03.3}(\operatorname{RemoveStereo}(G))\bigr).
$$

Hier is $G$ een geldige molecuulstructuur, Taut de vastgelegde tautomeercanonisatie en IK14 het eerste blok van de InChIKey. Deze bewerkingen worden in de genoemde volgorde uitgevoerd. De outputcontrole berekent de sleutel opnieuw uit de werkelijk ingediende tekenreeks. Een sleutel die eerder in een cache is opgeslagen, vervangt die eindcontrole niet. De cache mag alleen een aantoonbaar equivalente berekening versnellen.

Uit de ionmassa volgt een hypothese voor de neutrale massa. Algemeen geldt $m/z=(M+\Delta_a)/|z|$, dus $M=|z|(m/z)-\Delta_a$, met $\Delta_a$ de volgens het adductcontract gesigneerde massa-aanpassing. Deze vergelijking veronderstelt dat adduct en lading correct zijn geïnterpreteerd. Een kandidaat die door een fout daarin buiten het zoekvenster valt, kan later niet door betere rangschikking worden gerepareerd. De primaire evaluatie gebruikt daarom query-afgeleide massa- en adducthypothesen, geen massa of formule uit het referentieantwoord.

## Kandidaten en voorselectie

De operationele verzameling ontstaat uit de aanwezige structuurcatalogus, de eigen PubChem-laag en de vastgelegde chemische uitbreiding. Noem de na ontdubbeling beschikbare verzameling $C(q)$. Goedkope compatibiliteit en documentatie begrenzen vervolgens het aantal kandidaten waarvoor dure kenmerken worden berekend. De overblijvende verzameling schrijven we als $C_K(q)$; $K$ benoemt de afkapgrens van deze specifieke stap en is niet automatisch gelijk aan de uiteindelijke lijstlengte 25.

Dit onderscheid maakt de foutanalyse reproduceerbaar. We registreren of de waarheid in $C(q)$ zit, of zij de voorselectie $C_K(q)$ overleeft en welke rang zij uiteindelijk krijgt. Een hogere dekking vóór voorselectie kan samengaan met een lagere dekking erna. Extra structuren concurreren immers om dezelfde plaatsen en om hetzelfde rekenbudget. Het is daarom onjuist een catalogusuitbreiding uitsluitend op het aantal toegevoegde moleculen te beoordelen.

Documentatie geeft in deze keten een statistische voorafvoorkeur. Zij is geen aanvullende spectrale waarneming. De gebruikte herkomst, publicatie- en biologische kenmerken krijgen een vaste definitie en worden ook berekend voor de nieuw toegevoegde kandidaten. Een evaluatie die de juiste kandidaat bijzondere bronvlaggen of documentatie laat behouden terwijl productie die kenmerken niet heeft, meet een ander probleem. Het panelcontract uit hoofdstuk 112 bewaakt juist deze overgang tussen ontwikkelrepresentatie en productie.

## Spectraal bewijs en voorspelde fingerprints

De referentiebibliotheek levert overeenkomsten tussen experimentele spectra. De productiecode legt normalisatie, massaschaal, top-k-selectie en omgang met polariteit vast; een andere keuze daarin verandert de betekenis van de overeenkomst. Spectrale gelijkheid garandeert bovendien geen unieke constitutionele structuur. Isomeren kunnen veel fragmenten delen. Omgekeerd kan dezelfde structuur door energie, adduct of instrument een ander fragmentpatroon tonen. Bibliotheekscore en meetcontext moeten daarom gezamenlijk worden geïnterpreteerd.

Het inverse model voorspelt per bit $j$ een fingerprintkans $p_j(q)$. Een kandidaat heeft een berekende bitvector $b(G)$. De verwachte overlap kan als een zachte Tanimoto-compatibiliteit worden geschreven:

$$
T_p(q,G)=\frac{\sum_j p_j(q)b_j(G)}{\sum_j p_j(q)+\sum_j b_j(G)-\sum_j p_j(q)b_j(G)+\varepsilon}.
$$

De kleine positieve $\varepsilon$ voorkomt delen door nul. Alle termen zijn dimensieloos. Deze score vergelijkt een kansvector met een binaire structuurrepresentatie. Zij is geen posterior-kans dat de gehele structuur correct is. In de operationele FPNet-v7-route worden de transformer- en MLP-voorspellingen gecombineerd; de concrete volgorde van middelen, afkappen en typeconversie hoort bij het vastgelegde recept.

Naast overlap gebruiken we een Bernoulli-log-likelihoodratio tegenover trainingsfrequenties $\pi_j$:

$$
\ell(q,G)=\sum_j\left[b_j(G)\log\frac{p_j(q)}{\pi_j}+(1-b_j(G))\log\frac{1-p_j(q)}{1-\pi_j}\right].
$$

Kansen worden vóór de logaritme van nul en één weggehouden. De vergelijking beloont overeenstemming op minder algemene bits anders dan op veelvoorkomende bits. Een probabilistische interpretatie vraagt echter gekalibreerde kansen en conditionele bitonafhankelijkheid. Morgan-bits delen substructuren en zijn gecorreleerd. In deze toepassing is de ratio daarom een compatibiliteitskenmerk, niet zonder verdere validatie een exact Bayesiaans bewijs.

De multi-spectrumaccumulatie van V39b werkt op een andere plaats in de keten dan een kandidaatpoolafhankelijke bitprior. Per inverse modelfamilie combineert zij de logits van bruikbare acquisities. Schrijf $p_{ij}$ voor de kans voor bit $j$ uit acquisitie $i$, $n_q$ voor het aantal bruikbare acquisities en $w_i$ voor de genormaliseerde gewichten, met $\sum_i w_i=1$. Het vastgelegde recept is

$$
a_j(q)=\operatorname{logit}(\pi_j)+\sqrt{\min(n_q,4)}\sum_i w_i\left[\operatorname{logit}(p_{ij})-\operatorname{logit}(\pi_j)\right],\qquad \widehat p_j(q)=\operatorname{sigmoid}(a_j(q)).
$$

De gewichten hangen logaritmisch af van het aantal bruikbare pieken. Bij één acquisitie valt de formule terug op de oorspronkelijke kans. De wortelfactor is een expliciete temperingskeuze en verzadigt bij twee; zij volgt niet uit een bewijs dat de spectra onafhankelijke waarnemingen zijn. De V39c-variant verandert daarentegen de bitprior op basis van de kandidaatpool en weegt meningsverschil tussen inverse modellen mee. Een uitslag van V39b is dus geen geïsoleerde toets van het EmpBayes-onderdeel van V39c. Beide wijzigingen vragen hun eigen volledige en gezamenlijke evaluatie.

Ook de referentiepopulatie van $\pi_j$ doet ertoe. De operationele prior wordt uit een vastgelegde trainingsbron geschat en gehasht. In een bevestigende fold moet die schatting uitsluitend toegestane trainingsidentiteiten gebruiken. De V39-onderzoeksvarianten toetsen onder meer een kandidaatpoolafhankelijke prior en een afzwakking van bits waar de twee inverse modellen van mening verschillen. Hun losse ontwikkelresultaten bewijzen niet de winst van de gezamenlijke variant.

## Rangschikking en biologische kenmerken

Voor iedere kandidaat verzamelen we een kenmerkvector $x(q,G)$ met onder meer bibliotheekcompatibiliteit, fingerprintcompatibiliteit, fragmentinformatie, massa-afwijking en documentatie. De rangschikker berekent een score $h_\theta(x)$; een ensemble combineert meerdere dergelijke scorers. De V33a-referentie gebruikt de bevroren E5-gewichten 0,40/0,20/0,15/0,10/0,15 en BIO5-gewicht 0,28. De featurevolgorde, expertbestanden en gewichten zijn samen onderdeel van het model. Een correct checkpoint met een andere kolomvolgorde is geen correct uitgevoerde referentie.

Een rankingdoelfunctie leert relatieve volgorde binnen een querygroep. De resulterende getallen zijn dus niet automatisch gekalibreerde kansen. De BIO5 M2/M3-kenmerken veranderen de relatieve voorkeur voor biologisch gedocumenteerde kandidaten. De testquery bevat geen bewezen organisme of extract waarmee de herkomst van de stof kan worden vastgesteld. De biologische laag is hier een documentatiekenmerk. Haar scorewinst kan niet zonder een gerichte controletest als bewijs voor een enzymatisch mechanisme worden gelezen.

Deze afbakening verbindt het operationele model met de algemene Bayes-redenering. De identiteit heeft een kans gegeven spectrum en context, maar het vervangen van log-likelihood en log-prior door afzonderlijk gestandaardiseerde scores maakt hun som nog geen exact posterior-model. De paper vermeldt daarom zowel de inspiratie als de feitelijke scoreconstructie. De gebruikte code, de gewichten en de uitsluitingen bepalen welke constructie werkelijk is getest.

## Voorwaarts fragmentatiebewijs

Een forwardmodel voorspelt uit een kandidaatstructuur fragmenten of pieken onder een benoemd adduct en een benoemde energie. Het levert een tweede richting van compatibiliteit: kan deze kandidaat het gemeten spectrum verklaren? De proeven met ICEBERG en GLACIER gebruiken zulke voorspellingen als aanvullende scores voor een beperkte kandidatenpool. Het forwardmodel creëert in deze proeven geen nieuwe uiteindelijke molecuulstructuren.

De geïmplementeerde herordening in de V35/V36-lijn werkt binnen dezelfde formulegroep. Voor elke groep worden basis- en forwardcompatibiliteit gestandaardiseerd; de vastgelegde constructie gebruikt $z(s)+0{,}5z(f_{\mathrm{ICE}})+0{,}5z(f_{\mathrm{GL}})$, of alleen de aanwezige ICE-term. Alleen ondersteunde invoer wordt gescoord. Ontbrekende voorspellingen moeten worden onderscheiden van een gemeten slechte overeenkomst. De herordening behoudt de door de formulegroep bezette posities, zodat zij een tussen formules verkeerd toegewezen plaats niet kan herstellen.

Deze constructie heeft een duidelijk experimenteel bereik: zij toetst de rangschikking van al aanwezige kandidaten. Een positieve verandering daarin bewijst geen verbetering van kandidaatdekking. Omgekeerd kan een full-pipelineverschil meer omvatten dan deze herordening alleen. Hoofdstuk 97 behandelt daarom de vaste-pooldiagnose en de officiële inzendingen afzonderlijk.

## CAS9 als aanvullende compatibiliteitsfunctie

CAS9 gebruikt twee encoders. De spectrumtoren maakt van piekmassa, neutraal verlies, intensiteit en meetcontext een vector; de molecuultoren verwerkt de berekende structuurrepresentatie. De hier onderzochte 30M-configuratie gebruikt acht transformerlagen, modelbreedte 512 en acht attentionhoofden. De molecuulinvoer heeft 6323 componenten: 4096 Morgan-bits met radius 2, 2048 met radius 3, 167 MACCS-bits en twaalf descriptoren. De molecuultoren heeft breedte 1024 en twee residuele blokken. Beide torens projecteren naar 512 dimensies en normaliseren de uitvoer op L2-norm.

De kernscore kan daardoor worden geschreven als

$$
s_{\mathrm{CAS9}}(q,G)=\frac{f_\theta(S_q)^{\mathsf{T}}g_\phi(G)}{\tau},\qquad \|f_\theta\|_2=\|g_\phi\|_2=1.
$$

De schaal $1/\tau$ is leerbaar. De spectrumattention gebruikt daarnaast een per-hoofd bias uit Fourierkenmerken van paarsgewijze massaverschillen. Het model heeft een aanvullende fingerprintkop en een predictor voor de relatie tussen structuurrepresentatie en spectrumcontext. Deze beschrijving volgt de concrete CAS9-implementatie; zij impliceert niet dat een toekomstige graafdecoder al aanwezig is.

Contrastieve training kan de compatibiliteit van juiste paren verhogen tegenover moeilijke onjuiste kandidaten, waaronder structuurverwanten met dezelfde formule. Bij training zijn labels voor zulke paren toegestaan. Bij evaluatie blijft de kandidaatroute query-afgeleid. Alle aliassen en spectra van een held-out identiteit moeten buiten de training blijven; gedeelde skeletten vragen een afzonderlijke generalisatietoets. Een gunstig resultaat in een vooraf aangeboden isomerenpool is daardoor nog geen end-to-end-identificatieresultaat.

De eerdere CPU/GPU-pariteitsdiagnose onderstreept dat de architectuur alleen niet de implementatie vastlegt. Een overschreven referentiebestand gaf een misleidende foutmelding. Een nieuwe, onveranderlijke referentie met het exacte ep8-checkpoint gaf voor 39 informatieve queries een mediane rangcorrelatie van 0,999968709; één singleton werd apart behandeld. Dit bevestigt numerieke uitvoeringscompatibiliteit voor die fixture. Het voorspelt geen leaderboardwinst. De officiële V28b-score van 0,378 blijft een resultaat van de hele toenmalige kandidaatroute, niet een geïsoleerd oordeel over CAS9.

## Herleidbaarheid en reproduceerbaarheid

Een manifest met de hashes van de gebruikte bestanden maakt het mogelijk te controleren welke bytes een uitvoering heeft gelezen. Dat bewijst nog niet dat die bytes opnieuw uit de beschreven bron kunnen worden opgebouwd. We onderscheiden daarom herhaalbare inferentie met bestaande gewichten, reproduceerbare training en herbouw van de dataketen. Voor ieder niveau zijn andere gegevens nodig: uitvoeromgeving en checkpoint; trainingscode, splits, seeds en instellingen; en vastgelegde bronreleases met downloadchecksums.

De projectaudit van 3 december heeft voor de V39e/V39f-afhankelijkheidsketen concrete gaten vastgelegd. Het FPNet-v7-trainingsscript was volgens die audit nog niet in Git opgenomen, hoewel de gewichten en trainingsmanifesten aanwezig waren. De canonieke structuurcache was mede opgebouwd uit de dataset rishavae/casmi-2026-candidate-database. Die cache bewaart normalisaties en sleutels; zij is geen spectrumvoorspeller, maar haar herkomst hoort wel bij het bronregister. Ook gebruikte de selectie van FRESHDEV/CONFIRM-identiteiten een prior uit een derdepartijdataset. Dat is een selectieafhankelijkheid, ook wanneer de rijen geen trainingsinput vormen.

Daarnaast waren enkele upstreamdownloads rollende bronnen zonder volledig vastgelegde release. Een vastgelegd uitvoerbestand kan daardoor integer zijn terwijl een nieuwe databouw andere bytes oplevert. De paper behandelt deze punten als open reproduceerbaarheidsbevindingen. De benaming eigen asset betekent een eigen upload of bouwstap; zij bewijst op zichzelf geen volledig onafhankelijke bronketen. Een bronbeleid dat uitsluitend gedeclareerde namen valideert, kan een onvolledige declaratie niet automatisch ontdekken. De audit staat in docs/REPRODUCIBILITY_AUDIT_V39_2026-12-03.md, commit 44bb9ba; zij is geen bewijs dat de genoemde gaten inmiddels zijn opgelost.

## Evaluatie van de hele keten

Voor een vaste evaluatiepopulatie schrijven we $Z_q=1$ als de juiste identiteit in $C_K(q)$ zit en anders nul. Definieer $R_K=\mathbb E[Z_q]$ en $A_K=\mathbb E[u_q\mid Z_q=1]$. Omdat $u_q=0$ wanneer de waarheid ontbreekt, volgt exact

$$
L=\mathbb E[u_q]=R_K A_K.
$$

Bij $R_K=0$ nemen we $A_K=0$ als conventie. Deze identiteit veronderstelt dezelfde populatie, kandidaatdefinitie en weging aan beide kanten. Zij laat zien welke informatie een losse MRR niet bevat. Een verbetering kan uit hogere dekking, betere conditionele rangschikking of beide voortkomen. Tijdigheid wordt daarnaast gemeten als totale walltime en piekgeheugen, inclusief laden, voorbereiden en wegschrijven. Een snelheid van een los neuronaal blok vervangt die meting niet.

Het geschikte integratie-experiment gebruikt dezelfde queries voor vier armen: referentie, alleen nieuwe kandidaten, alleen een gewijzigde rangschikker en beide. Met scores $L_0,L_A,L_B,L_{AB}$ is de interactie

$$
I_{AB}=L_{AB}-L_A-L_B+L_0.
$$

Een negatieve interactie betekent dat de gezamenlijke winst onder de som van de losse winsten ligt. Zij bewijst op zichzelf niet dat het ene model chemisch fout redeneert; beide modellen kunnen dezelfde succesvolle gevallen aanspreken. Rapporteer daarom ook foutoverlap, nieuwe juiste identiteiten en regressies. Een identiteitsbootstrap trekt alle spectra en klassen van een identiteit gezamenlijk. Afzonderlijke trekkingen per klasse verliezen de tussen-klassenafhankelijkheid.

## Uitvoering en vrijgave

Het notebook is een offline programma met gedeclareerde datasets, software en modellen. Alle versie- en bronhashes worden voor uitvoering gecontroleerd. De huidige vrijgave verlangt dat de complete vastgelegde run alle verwachte queries verwerkt zonder beperkte full-limit en zonder gedegradeerde terugval. Een snelle smoke-run blijft nuttig tijdens ontwikkeling, maar vervangt die complete vrijgavetoets niet. Het aantal zichtbare voorbeeldmoleculen wordt niet als aanname in de verborgen inferentiecode gebruikt.

De laatste stap schrijft CSV, detailbestand en audit uit dezelfde eindlijst. De controle herleest het bestand, herberekent de metricidentiteiten en controleert unieke query-ID's, geldige structuren, maximaal 25 antwoorden, ontdubbeling en de overeenkomst tussen bestand en hash. Daarmee wordt voorkomen dat een nieuwe rangorde in het CSV staat terwijl het detailbestand nog een eerdere volgorde beschrijft. Een snellere implementatie die enkele posities verandert wordt als nieuwe uitvoering gerapporteerd; het label byte-identiek vergt daadwerkelijk gelijke bytes.

Deze contracten zijn onderdeel van de wetenschappelijke methode: zij bepalen welke predictor is geëvalueerd en of een verschil aan een modelwijziging kan worden toegeschreven. De volgende hoofdstukken gebruiken ze om opeenvolgende officiële resultaten, gepaarde ontwikkelmetingen en nieuwe onderzoekshypothesen gescheiden te beoordelen.
