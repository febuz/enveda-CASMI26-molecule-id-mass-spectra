Review Antigravity-hoofdstukken 137 en 138
========================================

Reviewer: Codex. Versie: merge69d7a3f / inhoud1cc6e36 (PR105), 7december2026.
Scope: beide hoofdstukken, de bijbehorende476regels studiecode, report.json,
primaire Numerai-documentatie en de eerdere read-only identiteitsreviewPR104.
Oordeel: bruikbare onderzoeksanalogie, MAJOR REVISION vóór wetenschappelijke
presentatie als aangetoonde verklaring. NO_PROMOTION voor deze APRIOR-
configuratie blijft een passend conservatief besluit. Geen nieuwe modelscores
of productiecode in deze review; de hoofdstukken zijn niet stilzwijgend herschreven.

P1. Ontbrekende stereo wordt ten onrechte volledig aan dedup toegeschreven
------------------------------------------------------------------------

Vindplaats: h138:23-28; h137:14-15 en34; studie:173-175,199-202,215-236.
De gemeten nul voor has_stereo zegt dat de onderzochte representatie geen
expliciete stereoannotaties bevat. De audit toont geen gekoppelde ruwe
bron-vóór-/na-keten en meet niet hoeveel labels vóór dedup wel stereo hadden.
De eerdere trainaudit vond al vrijwel uitsluitend stereo-vrije normalized_smiles.
Dus '100% verdwenen doordat dedup' is niet uit deze observatie af te leiden.
Eén SMILES per key bewijst evenmin op zichzelf waar varianten zijn verdwenen.

139groepen met meerdere volledige InChIKeys zijn geen bewezen139groepen
stereoisomeren. Verschillen kunnen onder meer isotopen/andere InChI-lagen
betreffen. Er zijn1612groepen met meerdere SMILES, maar verschillende strings
zijn niet noodzakelijk verschillende stereovormen. n_chiral_tot omvat
potentiële, ongedefinieerde centra:2.854 is geen gemeten absoluut configuratiegetal.

Vervang h138:28 bijvoorbeeld door: 'In dit ontwikkelpanel is geen expliciet
gedefinieerde stereochemie aanwezig. De huidige audit lokaliseert het verlies
niet in één verwerkingsstap. Een brongekoppelde vergelijking moet aantonen
welke representaties beschikbaar waren en wanneer ze zijn samengevoegd.'
Bewaar rijke bronvormen en metricidentiteit apart. Dat is een correct
ontwerpprincipe, geen bewijs dat een nieuw stereokenmerk al scorewinst geeft.
De financiële mapping mag isomere SMILES daarom geen nieuw officieel target
noemen: de wedstrijdlabeldefinitie blijft de officiële metricidentiteit.

P1. Zichtbare placeholder ondersteunt de V39w-oorzaak en top2-regel niet
---------------------------------------------------------------------

Vindplaats: h137:18,20,24-28. V39w0.346 versus0.385 is een officiële
CASMI-delta van-0.039. De uitspraak 'precies daardoor'
koppelt dat verschil echter causaal aan zichtbare librarylocks. Die zichtbare
set bevat train-kopieën; de bouwer heeft de389/400-lockpremisse en de
verborgen klassenmengsels daarom ingetrokken (GTEST/AUDIT06-12).
Een associatie van veranderingen op dat voorbeeldbestand identificeert de
foutoorzaak van de verborgen test niet.

Er volgt ook geen universele regel dat klasse2/3 alleen op rangen3-25 kunnen
verbeteren. Een voldoende goed gekalibreerd model kan juist een verkeerde
rang1 herstellen. Beschermde top2 is één vooraf vastgelegde experimentele
beperking met een eigen winstplafond, geen afgeleide natuurwet. De eerdere
P2-screen heeft voor die specifieke configuratie onvoldoende winst aangetoond.
Vervang de causale toeschrijving door de gemeten delta plus onbekend mechanisme;
beschrijf de top2-lock als te vergelijken ontwerpkeuze met budget en risico.

P1. z-scoren is geen factorneutralisatie of bewijs van onafhankelijkheid
-----------------------------------------------------------------------

Vindplaats: h137:27-28,30-38. Standaardisatie verandert schaal en gemiddelde,
maar verwijdert geen correlatie met de bestaande ranker of met andere
featurefamilies. Factorneutralisatie betreft een projectie/residualisatie
ten opzichte van gekozen blootstellingen. 'Causale families', 'orthogonaal'
en 'onafhankelijke analisten' zijn hier niet gemeten.

Gebruik 'featuregroepen' en 'extra informatie te toetsen met ablaties'.
Correlaties en gedeelde pretraining kunnen modelstemmen afhankelijk maken.
Query/pool/context is het concrete normalisatiedomein; een bekende formule
mag niet zonder metadata als harde waarheid worden verondersteld. De code
standaardiseert APRIOR op de beweeglijke staart(385-390), niet algemeen op
één bewezen formule. Maak die uitvoeringsscope expliciet.

P1. Absolute fold-safe-claim en rapportreproduceerbaarheid zijn onvoldoende
-------------------------------------------------------------------------

Vindplaats: h138:32; studie:130-171. De uitsluiting vergelijkt ruwe host-
inchikey14-strings. Er is geen metric-canonieke aliascontrole en een ontbrekend
exclusion-bestand stopt de run niet. Daarom is volledige canonieke uitsluiting
niet aangetoond door deze code alleen. Vereis fail-closed invoerhashes,
identiteitscrosswalk en aantallen uitgesloten aliassen. PR104 vond bij
1800querykeys147verschillen met metrickeys en één aliaspaar binnenR3DEV;
dat bewijst geen lek in deze APRIOR-proef, wel dat stringgelijkheid niet
algemeen als canonieke veiligheid mag worden gepresenteerd.

report.json mist bron-/invoer-/exclusion-hashes, CLI-argumenten, modelgewichten,
querynoemers en adduct/modelbeschikbaarheid.472 exact gebonden groepen is
niet uit het gepubliceerde rapport te controleren. Het r3-auditdeel rapporteert
nul rijen: glob p0*/p*.parquet(243) vindt de bekende p*/panels/*.parquet-bestanden
niet. 'Niet gemeten' moet null plus reden zijn, geen nulvariatiebevinding.

P1. Gewogen interval en shufflecontrole hebben beperkingen
--------------------------------------------------------

Vindplaats: h137:42; h138:34-42; studie:30,335-358,360-374,410-424.
d_wcomp gebruikt0.20/0.55 en normaliseert die binnen klasse2/3 naar som1.
Dit is een scenario, geen officieel CASMI-gemiddelde en geen bekende verborgen
klassenverhouding. Het bootstrap resamplet onafhankelijk binnen elke klasse;
het behoudt de gezamenlijke afhankelijkheid van dezelfde identiteit in
klasse2 en3 niet. Voor een gecombineerde delta moeten identiteitsclusters
gezamenlijk worden getrokken. Meld per-klasse en scenarioresultaten apart.

De permutatie kan hetzelfde adduct teruggeven; rapporteer die fractie en de
meetcontext. Dat is op zichzelf geen fout. Alleen vier adductmodellen worden
getraind; een ontbrekend model geeft toch waarde0
als score. Door adducten te verwisselen kan de echte en de controlearm dus
verschillende modeldekking krijgen. Leg een gedeeld beschikbaarheidsmasker
vast en rapporteer effectieve aantallen. De combinatie van alle queryadducten
tot één meerderheidsetiket moet eveneens expliciet worden verantwoord.

Een interval dat nul omvat bewijst niet dat een feature geen queryspecifieke
informatie bevat. Het ondersteunt 'in deze proef niet overtuigend aangetoond'.
Een zwakke lineaire featureconfiguratie rechtvaardigt geen verwerping van de
hele adductfamilie. Het huidige NO_PROMOTION kan zonder die sterkere claim blijven.

P2. De chemische groepsnamen komen niet overeen met de descriptors
----------------------------------------------------------------

Vindplaats: h138:32,42; studie:64-89. n_acid telt koolstof met minstens twee
zuurstofburen, ook esters en acetalen. n_nitro telt alle stikstofatomen, geen
nitrogroepen of gevalideerde basische plaatsen. De vector bevat bovendien een
constantebias; twaalf vectorposities zijn niet twaalf chemische descriptoren.
De synthetische remoteCPU-probe van de exacte functie bevestigt deze voorbeelden;
zie descriptor_probe.json. Geen model-/rankingproef is herhaald.

Noem de tellers naar wat ze berekenen, of implementeer afzonderlijk gevalideerde
SMARTS voor de gewenste functionaliteiten en voer dan een nieuwe benoemde proef
uit. Het negatieve resultaat kan niet causaal aan 'te weinig fysisch-chemische
variatie binnen één formule' worden toegeschreven; modelcapaciteit, sampling,
conditionering en descriptorbeperkingen zijn alternatieve verklaringen.
De eerste120000 unieke key/adductparen worden in bestandsvolgorde gekozen;
dat is geen representatieve steekproef van intrinsieke ionisatiepropensiteit.
Geobserveerde adductlabels hangen ook van meet-/broncondities af.

P2. Beperk de financiële en biochemische analogieën
--------------------------------------------------

Vindplaats: h137:3,7-16,36-37; h138:7-11,43.
Numerai Signals is geen verplichte nieuwsbericht-naar-aandelen-taak. Deelnemers
leveren aandelenvoorspellingen/eigen signalen; nieuws is hoogstens één mogelijke
bron. Het financiële doel en de tijdsdimensie verschillen van één onbekende
molecuulidentiteit per spectrum. Noem dit een gedeeltelijke methodologische
analogie; leid er geen identieke wiskundige verliesfunctie uit af.

Enzymen zijn vaak stereoselectief, maar niet ieder enzym vormt/herkent maar
één configuratie. AlphaFoldstructuur en algemene pLDDT-features bewijzen geen
kandidaatspecifieke enzymreactie. Voorwaartse modellen en een embedding zijn
verschillende modeltypen; hun huidige invoer kan stereochemie negeren.
Gewone achirale ionmobiliteit onderscheidt enantiomeren niet automatisch;
chiraalselectieve interactie of andere specifieke chemie is nodig. Mogelijke
diastereomeereffecten zijn geen reeds gemeten CASMI-verbetering.

Behoud van rijke broninformatie mag nooit worden vertaald naar verwijderen
van de uitsluitingsmaskers voor de ware identiteit. h138:43 ('s_knn zonder
vroegtijdige InChIKey14-maskering') moet ondubbelzinnig onderscheid maken tussen
informatiedestructieve dedup en verplichte fold-/truth-exclusie.

Wat kan behouden blijven
------------------------

* De koppeling van rangschikking, onzekerheid, gegevensherkomst en domeinverschuiving.
* De beschrijvende tellingen/adductfrequenties, met correcte scope en definities.
* Het concrete negatieve APRIOR-resultaat voor de onderzochte configuratie.
* Het voorstel rijke representaties naast metricidentiteit te bewaren.
* Het conservatieve besluit de huidige configuratie niet live te activeren.

Primaire externe controlebronnen
--------------------------------

Numerai Signals overview en datadefinitie, gelezen07-12-2026:
https://docs.numer.ai/numerai-signals/signals-overview
https://docs.numer.ai/numerai-signals/data
De overview beschrijft ook orthogonalisatie voor de score; de datadefinitie
beschrijft aandelen per datum en toekomstige rendementstargets.

Chirale MS/IM-MS context, reviewartikel:
https://pubs.rsc.org/en/content/articlehtml/2025/cs/d4cs01202j
De online volledige tekst was bij heropening niet toegankelijk; zoekindextekst
beschrijft het achirale karakter van MS en chirale derivatisatie. De kernstelling
wordt ook beschreven in: https://doi.org/10.1002/chir.20806 .

Integratieadvies
----------------

Vraag Antigravity om de twee hoofdstukken en de meetclaims te reviseren op
deze punten. Behoud de ruwe negatieve metingen, versieer aanpassingen aan
uitsluitingen/descriptors/controle apart en laat oude rapporten intact. Een
paperlint-pass controleert structuur, niet causaliteit of experimentele bewijskracht.
