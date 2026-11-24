# De kandidatenruimte: van een miljoen spectra naar honderd miljoen structuren

## Het plafond dat geen rangschikker doorbreekt

De hoofdstukken 49, 52 en 54 beschrijven hoe de ordening van kandidaten stap voor stap beter werd. Ordening heeft één harde grens: een structuur die niet in de kandidatenlijst staat, kan op geen enkele plaats terechtkomen.

De gekalibreerde vertaling uit hoofdstuk 49 maakt die grens concreet. Klasse 1 en klasse 2 zijn samen ongeveer 45 procent van de test. Klasse 3 draagt bij het huidige systeem effectief niets bij, omdat de juiste structuur daar meestal ontbreekt. Een perfecte ordening van de bestaande lijsten levert dus hoogstens ongeveer 0,45 op.

Elke verdere stap richting de top moet daarom kandidaten toevoegen. Dit hoofdstuk beschrijft hoe dat in lagen gebeurt, welke lagen haalbaar zijn binnen de wedstrijd en wat de eerste laag die in dit project is gebouwd, heeft opgeleverd.

## Vier lagen, vier rollen

Het woord "bibliotheek" heeft in dit project twee betekenissen die uit elkaar gehouden moeten worden. Een **spectrale bibliotheek** bevat gemeten spectra van bekende stoffen. Een **structuurcatalogus** bevat alleen structuren, zonder spectrum. De eerste maakt directe herkenning mogelijk (klasse 1). De tweede levert de kandidaten waaruit de rangschikker kiest (klasse 2 en 3).

| Laag | Omvang | Wat het is | Haalbaar binnen de wedstrijd | Rol |
|---|---|---|---|---|
| A. Gemeten spectra | 1,02 miljoen, uitbreidbaar naar 2 à 3 miljoen | Openbare spectrale bibliotheken | Ja, beperkt door licenties en overlap | Directe herkenning in klasse 1 |
| B. PubChem-structuren | 105,9 miljoen | Structuren op massa, met documentatie per stof | Ja | Kandidaten voor klasse 2 en 3 |
| B+. In-silico-uitbreiding van natuurproducten | 2,75 miljoen (één stap) | Biochemische varianten van bekende natuurproducten | Ja | Kandidaten voor nieuwe natuurproducten |
| C. Voorspelde spectra | tot ~1 miljard | Een voorwaarts model voorspelt per structuur een spectrum | Niet binnen een Kaggle-sessie; wel op eigen hardware | Herschikking van de bovenste kandidaten |
| D. Ongeannoteerde spectra | honderden miljoenen | Spectra zonder structuur | Niet verzamelen, wel voorgetrainde modellen hergebruiken | Betere representaties voor de onbekende groep |

**Laag A** is in hoofdstuk 49 al gemeten: de stap van 120.000 naar ruim een miljoen spectra was, samen met het vertrouwen in sterke treffers, de grootste klassementsstap. Verdere groei helpt alleen voor stoffen die in de nieuwe bibliotheken staan. De opbrengst daalt dus.

**Laag C** verdient een nuancering ten opzichte van een eerdere schatting. Met een snel voorwaarts model op een grafische processor kost één voorspeld spectrum ruwweg tien milliseconden. Een miljard spectra komt dan op ongeveer 10^7 GPU-seconden, enkele weken op een eigen server met zes kaarten. Binnen een inzendsessie van negen uur en de opslaglimieten van Kaggle past dat niet, maar als vervolgonderzoek is het uitvoerbaar. De verwachte winst is wel klein: openbare teams melden met voorwaartse simulatie ongeveer +0,003.

**Laag D** is het domein van zelf-gesuperviseerde modellen zoals DreaMS, die op honderden miljoenen ongeannoteerde spectra zijn voorgetraind. Die data opnieuw verzamelen heeft geen zin. Hun gewichten als extra representatie toetsen wel (hoofdstuk 53).

## Laag B bestond al

Bij het voorbereiden van laag B bleek dat zij niet gebouwd hoeft te worden. Een openbare dataset die dit project al gebruikte voor de documentatieprior, bevat de volledige PubChem-laag *(status 23-11, zero-trust: deze derdepartij-tabel van 105,9 miljoen rijen is onder het zero-trustbesluit niet ingediend maar zelf opnieuw opgebouwd uit de primaire NCBI PubChem-FTP als eigen laag van 102,8 miljoen structuren, ingediend in V12 = 0,341; zie `03_samenvatting.md` en hoofdstuk 97)*:

- 105.875.489 structuren, met neutrale monoisotopische massa's in gesorteerde volgorde;
- stereovrije SMILES, de PubChem-identificatie en het verbindingsblok van de InChIKey;
- per structuur de documentatiegetallen: substantierecords, PubMed-artikelen en MeSH-termen;
- het aantal isomeren met dezelfde formule;
- aanvullingen met structuren die na de momentopname zijn gedeponeerd, tot oktober 2026.

Dat maakt het kanaal technisch eenvoudig. Per query worden met een binaire zoekactie op de gesorteerde massa's alle structuren binnen enkele ppm gevonden. Vingerafdrukken hoeven niet vooraf voor honderd miljoen structuren te worden berekend, wat ongeveer 60 gigabyte zou kosten. Ze worden per query alleen berekend voor de paar duizend kandidaten binnen het venster.

## Waarom meer kandidaten niet vanzelf beter is

Een eerdere proef van Codex voegde naïef een volledige externe catalogus toe aan de kandidatenlijst. De recall op de bovenste 25 steeg van 40,7 naar 44,3 procent, maar de MRR daalde van 0,283 naar 0,211. Elke extra juiste structuur kwam met tientallen lokvogels: structuren met dezelfde massa en vaak dezelfde formule, die de rangschikker niet goed van de juiste kon onderscheiden.

Daaruit volgt een vaste volgorde voor het kanaal:

1. kandidaten binnen het massavenster ophalen;
2. begrenzen op formule. Dit is de plaats waar een formulestap wél waarde heeft (hoofdstuk 53): niet voor de ordening, maar om de explosie van kandidaten in te dammen;
3. een voorselectie maken op overeenkomst met de voorspelde vingerafdruk plus de documentatieprior;
4. alleen de beste paar honderd door de volledige kenmerkberekening en de rangschikker R+fp met prior halen.

Zo wordt les 2 uit hoofdstuk 54 toegepast: nieuwe kandidaten stapelen alleen als een geleerde laag ze op hun plaats zet.

## Laag B+: nieuwe natuurproducten die nergens staan

PubChem bevat bekende stoffen. Een deel van de testmoleculen in klasse 3 is waarschijnlijk nieuw: een variant van een bekend natuurproduct die nog niemand heeft beschreven. Planten maken zulke varianten met een beperkt aantal biochemische stappen, zoals hydroxylering, methylering en glycosylering. Een voor de hand liggende uitbreiding is daarom: neem alle bekende natuurproducten en pas één zulke stap toe.

Die uitbreiding is in dit project gebouwd. Zes reactieregels zijn toegepast op 479.689 COCONUT-structuren, met hoogstens drie posities per regel:

- hydroxylering van een aromatische koolstof;
- O-methylering;
- O-demethylering;
- O-glucosylering;
- O-sulfatering;
- O-acetylering.

Dat leverde 2.751.455 nieuwe, unieke structuren op, die niet in de catalogus stonden. De berekening duurde veertien minuten op een processor van Kaggle.

**Hoeveel nieuwe stoffen kan deze laag bereiken?** De opbouw bevatte een ingebouwde toets. Vóór de uitbreiding werd een half procent van de COCONUT-structuren apart gezet: 2.394 natuurproducten, gekozen op een hash. Daarna is geteld hoeveel van die achtergehouden stoffen als product van de overige terugkwamen. Dat waren er **242, ofwel 10,1 procent**.

| Stap | Teruggevonden |
|---|---:|
| O-methylering | 97 |
| O-demethylering | 60 |
| O-acetylering | 52 |
| Hydroxylering | 49 |
| O-glucosylering | 28 |
| O-sulfatering | 1 |

Dit is een bovengrens voor stoffen uit een bekende familie. Een volledig nieuw skelet wordt met één stap niet gevonden. De lokale controle liet ook zien dat de regels doen wat ze moeten doen: quercetine ontstond uit kaempferol door hydroxylering en uit isorhamnetine door demethylering, en ferulazuur uit cafeïnezuur door methylering.

**Wat kost het aan lokvogels?** Tussen 250 en 650 dalton voegt de uitbreiding per venster van 5 ppm gemiddeld vier structuren toe, met een maximum van 69. Dat is beheersbaar, zeker vergeleken met de duizenden PubChem-structuren in hetzelfde venster. De uitbreiding heeft bovendien een natuurlijke prior: haar structuren zijn per definitie ongedocumenteerd. De documentatieprior zet ze dus achter bekende stoffen, tenzij het spectrum sterk voor hen pleit. Voor een nieuwe stof is dat precies het gewenste gedrag.

**Wat kan het opleveren?** Een ruwe schatting, uitdrukkelijk geen meting:

- 10 procent van de nieuwe natuurproducten bereikbaar;
- de juiste structuur in een derde tot de helft van die gevallen bovenaan;
- dat geeft ongeveer +0,03 tot +0,04 in klasse 3;
- met een aandeel van ongeveer 55 procent is dat +0,01 tot +0,02 op het klassement.

Twee stappen zouden meer stoffen bereikbaar maken, maar het aantal lokvogels groeit dan ruwweg kwadratisch.

## Hoe de lagen worden getoetst

Een toets van kandidaatlagen vraagt een andere opzet dan een toets van ordening. Het natuurproductprotocol uit hoofdstuk 42 kiest zijn moleculen juist omdat ze in COCONUT staan. Daardoor is de dekking per constructie hoog, 92 procent, en kan een nieuwe laag zich daar niet bewijzen. De toets voor laag B en B+ moet daarom twee dingen doen.

1. **Een populatie die niet op cataloguslidmaatschap is gekozen.** Gebruik bijvoorbeeld identiteiten uit openbare bibliotheken die niet in COCONUT staan, of haal de juiste structuur uit de catalogus voordat de kandidaten worden gegenereerd.
2. **Meten wat er gewonnen en wat er verloren wordt.** Hoeveel juiste structuren komen nieuw in de lijst? Op welke plaats komen ze? En hoeveel eerder juiste eerste antwoorden zakken weg door de nieuwe lokvogels?

Die toets is vooraf vastgelegd voor het verse bevestigingspaneel. Het PubChem-kanaal wordt door Claude gebouwd en getest; de inbouw in het notebook volgt daarna. *(Correctie 23-11, zcode: hier stond "toetst Codex"; het kanaal is als X7 door Claude gebouwd (bus #141) en in V12 ingediend.)* *(Status 21-11: de fusie met de openbare pijplijn is door de eigenaar teruggetrokken (zero-trust); dit traject geldt niet meer voor inzendingen. Status 23-11: buiten beschouwing tot de laatste dag (14-12), alleen als GPU-capaciteit overblijft; de voorbereiding is vastgelegd in het AUDIT-dossier ("Owner decision fusion").)* ~~Tot die tijd brengt de fusie met de openbare pijplijn het PubChem-kanaal indirect binnen, omdat die pijplijn zo'n kanaal al heeft.~~

## Wat dit hoofdstuk vastlegt

De weg van een miljoen naar een miljard bestaat niet uit één grotere bibliotheek, maar uit lagen met elk een eigen rol.

- **Gemeten spectra** voor herkenning.
- **Gedocumenteerde structuren** voor bekende stoffen zonder spectrum.
- **Biochemische varianten** voor nieuwe natuurproducten.
- **Voorspelde spectra en voorgetrainde representaties** voor de verfijning.

Twee van die lagen zijn nu beschikbaar: de PubChem-laag van 105,9 miljoen structuren en de natuurproductuitbreiding van 2,75 miljoen. De volgende stap is laten zien dat de rangschikker hun extra kandidaten kan benutten zonder in de lokvogels te verdrinken.
