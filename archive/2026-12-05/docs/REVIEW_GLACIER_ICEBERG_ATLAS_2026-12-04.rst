Review GLACIER, ICEBERG en de PubChem-atlas
========================================

Vervolg: de nieuwe hoofdstuk131-werkversie is inmiddels gevonden en inhoudelijk
gereviewd, met besluit wijzigingen nodig. Zie REVIEW_H131_2026-12-04.rst en
H131_CORRECTIETEKST_2026-12-04.rst; bronSHA650ff843. Een nieuwe volledige
paperexport blijft nog te controleren. Onderstaande eerste review behoudt
haar oorspronkelijke scope van de beschikbare PDF van3 december.

Status en beoordeelde versie
---------------------------

Werkitems47 (GPU-proef),54 (atlasretrieval) en27 (paperfeitencontrole).
Dit is een inhoudelijke review van de beschikbare export van3 december,
plus concrete invoegtekst en acceptatiepunten voor Antigravity's volgende
update. Die volgende update is nog niet aangetroffen of vrijgegeven door deze
review. De gedeelde paperbronnen zijn niet overschreven.

Beoordeeld: output/paper/Molecuulidentificatie_CASMI2026_technisch_herzien_2026-12-03.pdf,
12252326 bytes, SHA2566018c133f92786944561d48ec1b6bdc1a4eed46c7674c482efad37af8d9df946.
Bronnenbundel output/paper/CASMI2026_paper_bronnen_2026-12-03.zip,
SHA2569267a20444c263f90fdb929f9c9bca6ccad18c8b6d98902c5e63f9145cad9ed4.
De volledige tekst is doorzocht. Pagina's682,683 en708 zijn ook gerenderd voor
gerichte visuele controle; dit is geen volledige visuele controle van727 pagina's.
De inhoudsopgave gebruikt atlas voor hoofdstuk76 met voorbeeldspectra; dat is
een ander onderwerp dan de externe PubChem-atlas. In de export is geen
download_mgf-reproductieroute beschreven.

Bevindingen en voorgestelde correcties
------------------------------------

1. Essentieel: model en atlas uit elkaar houden. Hoofdstuk127.5 beschrijft
   terecht de zelf opgebouwde uitvoeromgeving en MassSpecGym-gewichten.
   Dat bewijs geldt niet automatisch voor een publieke atlasaanvraag.
   De auteurs beschrijven de publieke ICEBERG-atlas als voorspellingen uit
   ICEBERG2.1 met NIST23-getrainde gewichten. Vermeld de expliciete
   eigenaarsuitzondering van4 december voor die publieke atlas, onder de
   voorwaarde dat de retrievalcode meegaat. Schrijf deze arm niet als
   NIST-vrij of als dezelfde MassSpecGym-checkpointarm op. Inhoud van de
   trainingsbibliotheek is iets anders dan publieke kandidaatstructuren.

2. Essentieel: geen verificatie van een toekomstige versie suggereren.
   Een export met historische passages is bruikbaar als archief, maar de
   actuele atlasparagraaf moet een datum, bronidentiteit en eigen status
   hebben. Maak duidelijk wat theorie, geïmplementeerde code, voltooide test,
   DEV-effect, onafhankelijke bevestiging en officiële score is.

3. Essentieel: complete replicatiekaart naast de gebruikende cellen.
   De ophaalnotebook moet broncode, vaste configuratie en eigen versie
   bevatten; iedere gebruikende cel verwijst naar notebookversie en cel.
   Per formulebestand: exacte URL/model/adduct, UTC, originele bytes,
   SHA256, responseheaders, metadata en aantallen. De server-URL alleen
   is geen onveranderlijke release. Onze implementatie claimt geen onbekende
   servercheckpoint-hash; archivering van de feitelijke bytes blijft nodig.

4. Hoog: causaliteit is te stellig op pagina685. De zin
   "ICEBERG/GLACIER faalde door memorisatie" volgt niet bewezen uit een
   verschil tussen strata en leaderboardresultaten. Vervang bijvoorbeeld
   door: "De ontwikkelmeting op alle strata was optimistischer dan de
   meting zonder MassSpecGym-waarheden. Trainingsverwantschap is een
   mogelijke verklaring; deze vergelijking is geen gecontroleerde
   causale toets van memorisatie." De afzonderlijke model/checkpoint-
   herkomst en evaluatie-identiteiten moeten daarbij traceerbaar blijven.

5. Hoog: bibliotheekherkenning is geen nieuwe molecuulgeneratie. De atlas
   kan een structuur bevatten die niet in een gemeten referentiebibliotheek
   voorkomt. Een PubChem-zoekactie kan geen structuur leveren die buiten
   de opgehaalde PubChem-pool ligt. Non-MSG is geen bewijs voor onbekend
   in alle catalogi. Rapporteer per klasse hoeveel waarheden beschikbaar
   zijn en vervolgens waar ze eindigen in de rangorde.

6. Hoog: werkelijke collision-energy- en adductdekking expliciet.
   NCE en eV zijn verschillende grootheden; missing energy, andere adducten
   en onvolledige formulebestanden krijgen een zichtbare status. Geen
   ongemelde vervanging door de best scorende energie. De retrievalrooktest
   controleert bestand/metadata; hij bewijst nog geen energiecompatibele
   overeenkomst met onze experimentele spectra.

7. Middel: literatuurgetallen moeten hun eigen taak blijven noemen.
   De GLACIER-publicatie rapporteert retrievalresultaten op MassSpecGym
   en NIST20 en een snelheidsvergelijking op2xA5000. Dat zijn geen CASMI-
   MRR25, geen Colab-T4-doorlooptijd en geen resultaten van onze code.
   De bijna8x versnelling kan niet zonder nieuwe meting aan onze pijplijn
   worden toegeschreven. Hoofdstuk132 maakt het taakverschil al expliciet;
   neem die discipline ook in de nieuwe atlasparagraaf over.

8. Middel: nieuw GPU-bewijs hoort bij de juiste proef. #47 heeft echte
   Colab-training en Kaggle-T4-replay: alle6 volledige ranglijsten gelijk,
   MRR-afwijking0. Toch is de vooraf gekozen crossencoder NO_GO_DEV:
   klasse3-MRR25 0,141003 tegenover0,231510, delta-0,090507 met
   CI95[-0,136916;-0,049937],108 identiteiten op hergebruikte DEV.
   Klasse2 verslechtert ook. Dit is een negatief resultaat voor deze
   configuratie en dit budget, geen uitspraak tegen alle cross-attention.
   Het is evenmin een test van atlasretrieval of GLACIER.

9. Middel, opmaak: boven hoofdstuk132 op pagina708 staan twee lege
   tabelkolommen en worden getallen zoals+0.00370 en-0.00029 over regels
   afgebroken. Verwijder de lege kolommen en geef numerieke kolommen genoeg
   breedte. In deze wetenschappelijke tabel bemoeilijkt de opmaak het lezen
   van de precieze resultaten. Controleer de nieuwe PDF op dit punt opnieuw.

10. Herkomst nog niet volledig vastgezet: de geslaagde atlasrookproef geeft
    Last-Modified12 februari2026 voor beide bestanden. De publieke
    auteursdocumentatie noemt ICEBERG2.1, aangekondigd op7 juli2026.
    Een HTTP-tijdstempel identificeert geen modelrelease; deze combinatie
    verifieert de versie dus niet. Archiveer bytes en headers en vraag bij
    inhoudelijke versieclaims om een expliciete bronbinding. Geen stilzwijgende
    aanname dat het serverbestand met onze lokale checkpoint identiek is.

Werkelijk uitgevoerde atlascontrole
---------------------------------

Private KaggleCPU-notebook develuse/casmi26-iceberg-atlas-retrieve-20261204/1
is COMPLETE/PASS op4 december13:09UTC. Exact ingebedde retrievalbron en
configuratie zijn teruggelezen; privacy en CPU-instelling zijn gecontroleerd.
C2H6O gaf30 spectra,8250 bytes; C3H8O gaf48 spectra,13776 bytes. Spectra zijn
geen aantallen unieke moleculen. Ophaaltijden2,99 en2,38 seconden omvatten
geen notebookstart. Deze kleine formules vertegenwoordigen geen volledige
CASMI-doorlooptijd. Geen spectra of modellen zijn lokaal gedownload.

Bewijs: reports/atlas_retrieval_20261204/validation.json en
remote/atlas_output/retrieval_receipt.json. Deze controle is technisch;
quality_tested=false en official_submission=false. De gerapporteerde
COLLISION_ENERGY-waarden zijn als onbewerkte metadata opgenomen; hun
aanwezigheid bewijst geen passende NCE/eV-conversie voor de competitie.

Invoegtekst voor de technische methode
------------------------------------

ICEBERG en GLACIER voorspellen een MS/MS-spectrum voor een gegeven
molecuulstructuur. ICEBERG combineert fragmentgeneratie door bindingsbreuken
met een model voor de intensiteiten van de fragmenten. GLACIER benadert
fragmentvoorspelling als detectie op een molecuulgraaf: een transformer
voorspelt fragmentgrenzen en bijbehorende spectrale bijdragen in een
gezamenlijke architectuur. Dit zijn voorwaartse modellen; zij genereren
hier niet de volledige kandidaatstructuur uit een onbekend spectrum.

De PubChem-atlas is een afzonderlijke uitvoerroute: vooraf berekende
voorspelde spectra worden per formule en adduct opgehaald, in plaats van
voor iedere kandidaat lokaal opnieuw een spectrum te berekenen. De auteurs
omschrijven de publieke ICEBERG-atlas als ICEBERG2.1 met NIST23-getrainde
gewichten. Gebruik van deze publieke atlas is door de eigenaar op4 december
toegestaan, mits de code voor het ophalen van spectra wordt meegeleverd.
Dat verandert de herkomst van de eerdere MassSpecGym-checkpointproeven niet.

Onze onafhankelijke ophaaltak staat in experiments/atlas_retrieval_20261204.
retrieve.py vraagt expliciet model=iceberg aan via de publieke download_mgf-
route en legt de formule, het adduct, de exacte URL en de SHA256 van de
ontvangen MGF-bytes vast. De volledige bron is opgenomen in de private
Kaggle-notebook casmi26-iceberg-atlas-retrieve-20261204. De gebruikende cel
verwijst naar de broncel en de replicatienotebook. Een kleine ophaaltest is
uitsluitend een technische controle; een meetbare CASMI-winst vraagt een
afzonderlijke vooraf vastgelegde vergelijking.

Bij zo'n vergelijking rapporteren we relevantie als kandidaatdekking,
accuratie als rangkwaliteit en tijdigheid als volledige doorlooptijd.
Ontbrekende formules, kandidaten, energieën en adducten blijven zichtbaar.
Gewichten en scoreregels worden vooraf vastgezet; er wordt geen beste
energie of mix gekozen op de evaluatiewaarheden. Hergebruikte DEV,
onafhankelijke bevestiging en officiële Kaggle-score blijven afzonderlijk.

Acceptatie van Antigravity's bijgewerkte export
---------------------------------------------

* Leg de exacte nieuwe PDF/DOCX en bronhash vast; vergelijk de nieuwe
  atlasparagrafen met deze review en de werkelijk gebruikte notebookversie.
* Controleer dat de wijziging in zowel de bron als de geëxporteerde paper
  terechtgekomen is. Geen bronwijziging als voltooide PDF-update melden.
* Controleer volledige relevante pagina's, tabellen, verwijzingen en bijlagen.
  Een algemene disclaimer maakt een specifieke onjuiste claim niet correct.
* Bind iedere concrete eigen uitslag aan een uitvoerrapport. Geen atlaswinst,
  catalogusonbekendheid of officiële score afleiden uit een rooktest.

Primaire bronnen
----------------

* https://github.com/coleygroup/ms-pred : architecturen, releases en atlaslink.
* https://arxiv.org/abs/2606.29161 : GLACIER, taak en experimentele context.
* https://iceberg-ms.mit.edu/ : actuele publieke downloadinterface.
* https://github.com/coleygroup/msms-structure-elucidation.skills/blob/main/docs/technical-guide.md
  : publieke route, atlasherkomst, energie/adductbeperkingen. Geraadpleegd
  als auteursdocumentatie; geen installatie of uitvoering van die skills.
* reports/crossencoder_isomers_20261203/validation.json,
  colab_result.json en gpu_parity_validation.json : eigen GPU-bewijs.

De nieuwe toestemming is in deze sessie direct van de gebruiker ontvangen;
AgentBus1542/1543 legt dezelfde voorwaarde vast. Dit rapport is geen nieuwe
interpretatie van bredere gebruiksrechten of wedstrijdtoelating van GLACIER-beta.
