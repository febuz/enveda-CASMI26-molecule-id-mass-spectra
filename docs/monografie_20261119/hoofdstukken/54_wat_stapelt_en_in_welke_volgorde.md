# Wat stapelt: volgorde, samenwerking en wat niet werkt

## Waarom de volgorde ertoe doet

Een verbetering heeft geen vaste waarde. Wat zij oplevert, hangt af van wat er al in het systeem zit. Een grotere referentiebibliotheek kostte in klasse 1 score toen de rangschikker bibliotheektreffers niet vertrouwde, en leverde veel op zodra dat vertrouwen er wel was. De documentatieprior leverde bovenop de vaste regel van V4 minder op dan bovenop de geleerde rangschikker.

Wie een systeem stap voor stap opbouwt, moet daarom twee vragen beantwoorden. Welke technieken versterken elkaar? En in welke volgorde moeten ze worden toegevoegd? Dit hoofdstuk vat de antwoorden samen die in dit project zijn gemeten. Elke stap verwijst naar de meting waarop hij rust; de details staan in hoofdstuk 49 en 52.

![Figuur 7. Gemeten effecten in de volgorde waarin ze stapelen (1–6) en de combinaties die niet stapelen (×), met 95%-intervallen. Blauw: winst van minstens 0,011, de kleinste aantoonbare winst bij ongeveer 300 identiteiten. Rood: verlies. Grijs: onbeslist of kleiner dan 0,011. De rijen komen van verschillende toetsen; vergelijk binnen een rij, niet tussen rijen.](figuren/fig07_stapeling.png)

## De stapel in zes stappen

**Stap 1: een grote bibliotheek en vertrouwen in sterke treffers, tegelijk.** Afzonderlijk zijn beide maatregelen zwak of zelfs schadelijk. De bibliotheek alleen kost in klasse 1 0,059, vertrouwen alleen levert 0,129 op. Samen leveren ze 0,350, waarvan 0,280 interactie is (figuur 2). Dit is het duidelijkste voorbeeld van een volgordeafhankelijkheid: vertrouwen heeft pas zin als de juiste stof in de bibliotheek kan staan. Op het klassement gaf deze stap +0,086.

**Stap 2: de documentatieprior.** Een maat voor hoe goed een stof in PubChem is beschreven, opgeteld bij de gestandaardiseerde score. Op het natuurproductprotocol levert de prior +0,033, op het klassement +0,021. Hij stapelt op alles wat volgt, omdat hij informatie toevoegt die nergens anders in het systeem zit: de bekendheid van een stof, niet haar spectrum of haar structuur. Om dezelfde reden is hij volledig robuust tegen ruis in het spectrum.

**Stap 3: de klassengemengde rangschikker in plaats van de vaste regel.** De vaste regel van stap 1 kost in klasse 2 en 3 score, omdat hij ook isomeren met een gelijkend spectrum naar boven haalt. Een rangschikker die op alle drie de klassen is getraind, leert wanneer een treffer betrouwbaar is. Op de holdout verbetert hij klasse 2 met 0,154 en klasse 3 met 0,146, zonder klasse 1 te schaden (figuur 4).

Deze stap vervangt een onderdeel van stap 1, maar heeft stap 1 wel nodig. Zijn belangrijkste kenmerken, de bibliotheekmarges en de tellingen van treffers, bestaan alleen dankzij de grote bibliotheek.

**Stap 4: de kenmerken van het vingerafdruknetwerk.** Bovenop de rangschikker voegen ze 0,035 tot 0,043 per klasse toe. De voorwaarde is dat het netwerk de toetsstoffen nooit heeft gezien. Anders lijkt het kenmerk sterker dan het is, en leert de rangschikker het te zwaar te wegen.

**Stap 5: de prior opnieuw, nu bovenop de rangschikker.** Hier zit een tweede positieve interactie. Bovenop V4 leverde de prior +0,024 tot +0,040 per klasse; bovenop de rangschikker +0,051 tot +0,076. Onder verstoring loopt dat op tot +0,094.

Een plausibele verklaring is dat de rangschikker isomeren vaak bijna gelijk scoort. De gestandaardiseerde rangschikkerscore laat dan ruimte voor de prior om die bijna-gelijkspelen te beslechten. De vaste regel van V4 dwong juist harde keuzes af, waar de prior niets meer aan kon veranderen. De volgorde binnen de score is daarom: eerst de rangschikkerscore standaardiseren binnen de lijst, dan de prior optellen.

**Stap 6: fusie met de sterkste openbare pijplijn.** *(Status 21-11: TERUGGETROKKEN door eigenaarsbesluit vóór enige meting of inzending — zero-trust; fusiekernel verwijderd. Deze stap geldt alleen nog als onderzoeksmateriaal; de opvolger is een fusie van eigen motoren. Status 23-11: buiten beschouwing tot de laatste dag (14-12), alleen als GPU-capaciteit overblijft; de voorbereiding is vastgelegd in het AUDIT-dossier ("Owner decision fusion"), er is niets gebouwd of ingediend.)* Deze stap was voorbereid en vooraf vastgelegd, maar is nooit gemeten. De verwachting rust op een andere vorm van complementariteit. De openbare pijplijn vindt structuren via PubChem die het eigen systeem niet in zijn lijst heeft. Het eigen systeem is sterk in klasse 1 en, na stap 3 tot 5, in de ordening van isomeren.

De ladder op het klassement, met de vooraf vastgelegde vensters voor de volgende stappen, staat in figuur 1 (hoofdstuk 47).

## Wat niet stapelt

Even leerzaam zijn de combinaties die niets opleverden of schade deden.

| Combinatie | Gemeten | Waarom het niet stapelt |
|---|---|---|
| Grotere bibliotheek zonder vertrouwen | Klasse 1 −0,059 | De extra spectra worden lokvogels zolang de rangschikker treffers wantrouwt |
| Twee vlaggen bovenop de prior | Ontwikkeldeel +0,003, klassement 0 | Dezelfde informatie als de prior: bekendheid en herkomst |
| Herhalingskenmerken bovenop de rangschikker | −0,011 tot +0,006 | Overlapt met de fragmentkenmerken die al aanwezig zijn |
| Fragmentterm bovenop R+fp+prior (Codex) | Proxy 0,6271 → 0,6260 schoon, 0,6063 → 0,6036 verstoord; geen klasse wint overtuigend | De rangschikker gebruikt de v2-fragmentkenmerken al; op V5 gaf dezelfde term nog +0,012 |
| Margeregel bovenop de fragmentterm (Codex) | Klasse 1 −0,018 | Een harde regel die bekende stoffen verkeerd behandelt |
| Vaste drempelregel bovenop de rangschikker | Klasse 2 en 3 −0,04 tot −0,06 | Een harde beslissing overschrijft een zachte, beter geïnformeerde |
| Cascade met router en specialisten | Klasse 1 +0,03, klasse 2 en 3 −0,03 tot −0,05 | Routeringsfouten (AUC 0,80) sturen onbekende stoffen naar de verkeerde specialist |
| Entropiekenmerken | Klasse 1 +0,038 schoon, ±0 verstoord | Gevoelig voor ruis: de winst verdwijnt onder verstoring |

De cascade-uitkomsten per variant en klasse staan in figuur 9 (hoofdstuk 52).

## Vijf lessen over stapelen

**1. Complementaire informatiekanalen stapelen, overlappende niet.** Het scherpste voorbeeld is de fragmentterm van Codex: bovenop V5 gaf hij +0,012, bovenop de rangschikker die dezelfde fragmentkenmerken al gebruikt niets meer. De sterkste combinaties brengen elk iets binnen dat de rest niet heeft: het spectrum via de bibliotheek, de structuur via het vingerafdruknetwerk, de bekendheid via de prior. De zwakste combinaties herhalen informatie die er al was. Twee vlaggen voor bekendheid naast een prior voor bekendheid voegen niets toe. Herhaald fragmentbewijs naast fragmentbewijs ook niet.

**2. Zachte bewijzen stapelen, harde beslissingen niet.** Een geleerde rangschikker combineert bewijzen per kandidaat. Een vaste regel of een harde routering neemt één beslissing per molecuul. Elke harde regel bovenop een geleerde rangschikker kostte in dit project score, hoe zinvol de regel afzonderlijk ook was. Een regel hoort daarom als kenmerk in de rangschikker, niet als laag erboven.

**3. Voorwaarden bepalen de volgorde.** Een techniek die een signaal gebruikt, moet na de techniek komen die dat signaal levert:

- vertrouwen na de bibliotheek;
- de rangschikker na de bibliotheekkenmerken;
- de vingerafdrukkenmerken na een foldveilig netwerk;
- de prior na het standaardiseren van de rangschikkerscore.

**4. Interacties kunnen beide kanten op gaan, en alleen meten laat zien welke kant.** Bibliotheek en vertrouwen versterken elkaar, net als prior en rangschikker. Vaste regel en rangschikker hinderen elkaar. Geen van deze uitkomsten was vooraf zeker. Daarom is elke combinatie apart getoetst, met een vooraf vastgelegde beslisregel en een minimale winst van ongeveer 0,011.

**5. Robuustheid stapelt niet vanzelf.** De prior is volledig robuust, de vertrouwensregel is het kwetsbaarste deel van het systeem. In klasse 1 houdt hij onder verstoring 80 procent van zijn score over. Een stapel is zo robuust als zijn kwetsbaarste laag. Elke nieuwe laag wordt daarom ook onder verstoring gemeten.

## Wat de volgende lagen moeten doen

De stapel tot nu toe verbetert vooral de ordening van kandidaten die al in de lijst staan. De grootste resterende afstand ligt in klasse 3, waar de juiste structuur vaak helemaal niet in de lijst staat. Volgens de gekalibreerde vertaling uit hoofdstuk 49 is het plafond van het eigen systeem zonder nieuwe kandidaten ongeveer 0,45. De volgende lagen moeten dus kandidaten toevoegen, met de rangschikker en de prior als filter, en niet nog meer ordening.

De naïeve uitbreiding van de catalogus kostte 0,07 MRR. Ook hier geldt les 2: nieuwe kandidaten stapelen alleen als een geleerde laag ze op hun plaats zet, niet als ze ongefilterd worden toegevoegd.

## Klassementsbevestiging van de stapelvolgorde (21 november)

V6 bevestigt de volgorde van dit hoofdstuk op het klassement. Eerst komen de kandidaten (catalogus en bibliotheek, ongewijzigd). Daarna de klassengemengde rangschikker R+fp in plaats van de fusiescore. Bovenaan staat de V4-regel voor sterke treffers.

Dat levert 0,298 op, +0,035 boven V4. De vertaling met klasse 3 als nul voorspelde +0,032. De documentatieprior komt als volgende laag bovenop deze stapel. Dat is V8, met de prior zelf herbouwd uit NCBI-FTP.

Twee lessen over de volgorde zijn op 21 november gemeten:

- Filters op de spectra *vóór* het model (E1a, E1b, QEC-1) stapelen niet. Ze verwijderen informatie die de latere lagen gebruiken.
- Een laag die per kandidaat combineert (de rangschikker) stapelt wel, ook bovenop een harde poort (V4). De twee werken in verschillende klassen: de poort in klasse 1, de rangschikker in klasse 2.

**Aanvulling na V7 (0,303).** De V4-poort stapelt *niet* op de rangschikker: V7 zonder poort scoort 0,005 hoger dan V6 met poort, binnen de ruis. Een laag die per kandidaat combineert, maakt een harde regel op een van haar eigen invoersignalen overbodig. De juiste volgorde is dus: kandidaten, rangschikker en daarna eventueel de prior. Een harde bibliotheekregel hoort er niet meer bij.
