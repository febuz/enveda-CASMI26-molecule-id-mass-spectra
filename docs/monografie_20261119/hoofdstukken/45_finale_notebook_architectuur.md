# De architectuur van het finale wedstrijdnotebook

## Doel van dit hoofdstuk

Een wedstrijdinzending is in deze competitie geen bestand met antwoorden, maar een programma. Kaggle voert het notebook opnieuw uit op een verborgen testset, zonder internet, binnen negen uur, op een machine met een beperkte hoeveelheid geheugen en rekenkracht. Een methode die in een onderzoeksomgeving werkt, maar in die omgeving faalt, levert niets op. In dit project faalden twee vroege inzendingen precies daarom: ze draaiden zonder problemen op de zichtbare testset en faalden op de verborgen.

Dit hoofdstuk beschrijft hoe het finale notebook is opgebouwd: welke codeblokken het bevat, welke gegevens en modellen het gebruikt, welke berekeningen op de grafische processor en welke op de centrale processor plaatsvinden, en hoe het zich beschermt tegen tijdgebrek en onverwachte invoer. Het hoofdstuk is tegelijk ontwerp en verantwoording. Elk blok krijgt een beschrijving van zijn taak, zijn invoer en uitvoer, zijn kosten, en de toets die bewijst dat het correct werkt. De volgorde van de blokken volgt de volgorde van uitvoering.

## Randvoorwaarden van de uitvoeringsomgeving

Vijf eigenschappen van de Kaggle-omgeving bepalen het ontwerp.

**Geen internet.** Alle software die niet standaard in de Kaggle-omgeving zit, en alle modellen en gegevens, moeten als Kaggle-dataset of als uitvoer van een ander notebook worden meegeleverd. Dat geldt voor de vastgelegde RDKit-versie, de gewichten van de neurale netwerken, de getrainde rangschikkers en de vooraf gebouwde bibliotheken.

**Verborgen heruitvoering met andere invoer.** De zichtbare testset is een plaatsvervanger, getrokken uit de trainingsdata. Bij de beoordeling wordt het notebook opnieuw uitgevoerd met een verborgen testset die groter of kleiner kan zijn en andere moleculen bevat. Het notebook mag dus geen enkele aanname doen over het aantal moleculen, de identificatiecodes of de inhoud van de testset.

**Een tijdslimiet van negen uur.** Bij overschrijding wordt de uitvoering afgebroken en is er geen score. Het notebook moet daarom zijn eigen tijd bewaken en tijdig overschakelen op een eenvoudiger pad.

**Beperkt geheugen.** Een standaardmachine met grafische processor heeft ongeveer 29 gigabyte werkgeheugen en één of twee grafische processors met elk 15 à 16 gigabyte. Een bibliotheek van een miljoen spectra, honderdduizenden kandidaatstructuren en de bijbehorende kenmerken passen erin, maar alleen als tussenresultaten tijdig worden vrijgegeven.

**Een beperkt rekenquotum.** Elke uitvoering met grafische processor tijdens het ontwikkelen telt mee voor een wekelijks quotum van zes uur. De beoordelingsrun op de verborgen testset is een aparte uitvoering. Het notebook moet daarom twee modi kennen: een snelle modus tijdens het vastleggen, die alleen controleert dat alles werkt en een geldig bestand schrijft, en een volledige modus bij de beoordeling.

## Overzicht van de blokken

Het notebook bestaat uit elf blokken, in vier fasen.

| Fase | Blok | Taak | Processor |
|---|---|---|---|
| Voorbereiding | 0 | Configuratie, modusdetectie, tijdbewaking | – |
| | 1 | Offline software, versie- en hashcontrole | CPU |
| | 2 | Invoer lezen en valideren | CPU |
| Kandidaten | 3 | Kandidaatstructuren per molecuul | CPU, 4 processen |
| | 4 | Kandidaatvingerafdrukken en descriptoren | CPU, 4 processen |
| Bewijs | 5 | Bibliotheekzoektocht | GPU |
| | 6 | Entropie-overeenkomst op de beste treffers | CPU |
| | 7 | Vingerafdruknetwerk | GPU |
| | 8 | Fragmentatiekenmerken | CPU, 4 processen, parallel aan 5 en 7 |
| Beslissing | 9 | Kenmerken samenvoegen en rangschikken | CPU |
| | 10 | Poort voor sterke treffers, eindvolgorde, controle en wegschrijven | CPU |

Het belangrijkste structurele principe is de **verwerking per fase in plaats van per molecuul**. De eerste productieversie verwerkte één molecuul tegelijk: kandidaten zoeken, bibliotheek doorzoeken, kenmerken berekenen, rangschikken, en dan het volgende molecuul. Dat is eenvoudig, maar het maakt slecht gebruik van een grafische processor, die efficiënt is bij grote batches en inefficiënt bij duizenden kleine opdrachten. Het finale notebook verwerkt daarom per fase alle moleculen tegelijk. De bibliotheekzoektocht doorzoekt alle testspectra in een paar grote batches. Het vingerafdruknetwerk voorspelt alle spectra in één doorgang. Pas de rangschikking, die per molecuul een aparte groep kandidaten heeft, werkt weer per groep, maar die is goedkoop.

Een tweede principe is **overlap van CPU- en GPU-werk**. De fragmentatiekenmerken worden met RDKit op de centrale processor berekend. Dat is per kandidaat duur en vormt in de eerste productieversie het grootste deel van de rekentijd. Deze berekening wordt direct na blok 3 in een pool van vier processen gestart. Terwijl die processen draaien, voert de grafische processor de bibliotheekzoektocht en het vingerafdruknetwerk uit. Pas in blok 9 wordt op de fragmentresultaten gewacht.

## Blok 0: configuratie en modusdetectie

```python
from pathlib import Path
import os, time, json
T0 = time.monotonic()
BUDGET = 8.0 * 3600                      # harde grens ruim onder de 9 uur
INPUT, WORK = Path('/kaggle/input'), Path('/kaggle/working')
TEST = next(INPUT.rglob('test.parquet'))
VISIBLE_SHA = '...'                       # sha256 van de zichtbare plaatsvervanger, vastgelegd bij het bouwen
IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or sha256(TEST) != VISIBLE_SHA
MODE = 'full' if IS_RERUN else os.environ.get('CASMI_COMMIT_MODE', 'smoke')
def remaining(): return BUDGET - (time.monotonic() - T0)
```

Dit blok legt alle instellingen op één plaats vast: het tijdsbudget, de paden en de modus. De modus `smoke` bij het vastleggen verwerkt een klein aantal zichtbare moleculen door de volledige keten, zodat elk blok minstens één keer is uitgevoerd, en schrijft een geldig bestand. De modus `full` verwerkt alle moleculen. Kaggle zet bij de beoordelingsrun een omgevingsvariabele; openbare wedstrijdnotebooks gebruiken die op dezelfde manier. Omdat het ontbreken van die variabele niet tot een lege beoordeling mag leiden, controleert het notebook daarnaast de hash van het testbestand. Wijkt die af van de bij het bouwen vastgelegde hash van de zichtbare plaatsvervanger, dan is het per definitie een andere testset en draait de volledige keten. De fout die hier moet worden vermeden is asymmetrisch: een onterechte volledige run tijdens het vastleggen kost alleen quotum, een onterechte snelle run tijdens de beoordeling kost de hele score.

De tijdbewaking is een functie die in elk later blok wordt aangeroepen. Elk blok heeft een eigen begrote tijd, en als de resterende tijd onder een drempel zakt, schakelt het notebook over op het eenvoudiger pad van blok 10.

## Blok 1: offline software en integriteitscontrole

Dit blok installeert de vastgelegde RDKit-versie uit een meegeleverd wielbestand, en controleert voor elk meegeleverd model en elke bibliotheek de SHA-256-hash tegen een manifest. De metriek van de wedstrijd hangt af van de RDKit-versie, omdat de tautomeercanonisatie tussen versies kan verschillen. Een andere versie kan dus andere sleutels opleveren en daarmee correcte antwoorden als fout laten tellen. Het notebook weigert door te gaan als een hash niet klopt, omdat een stil verwisselde modelversie erger is dan een zichtbare fout.

## Blok 2: invoer lezen en valideren

De testset wordt met Polars gelezen. Ontbrekende of ongeldige velden worden gerepareerd volgens vaste regels: pieken met niet-positieve of oneindige waarden worden verwijderd, een ontbrekende ionisatiemodus wordt uit het adduct afgeleid, en een molecuul zonder bruikbare precursormassa krijgt een kandidatenlijst uit de breedste zoektocht. Elke reparatie wordt geteld en in het uitvoeringsverslag opgenomen. Het blok maakt geen aanname over het aantal moleculen of spectra.

## Blok 3: kandidaatstructuren

Voor elk molecuul wordt de neutrale massa berekend uit de precursormassa en het adduct, als mediaan over de spectra van dat molecuul. De kandidaten zijn alle structuren in de catalogus, de trainingsstructuren en COCONUT, binnen 30 ppm met een minimum van 0,003 dalton. Elke kandidaat krijgt de wedstrijdsleutel: de eerste veertien tekens van de InChIKey na verwijdering van stereochemie en tautomeercanonisatie met de vastgelegde RDKit-versie. Kandidaten met dezelfde sleutel worden samengevoegd. De oorspronkelijke structuurtekenreeks wordt bewaard voor de uitvoer, omdat de wedstrijd de sleutel opnieuw uit die tekenreeks berekent.

De canonisatie is de duurste stap van dit blok. Een vooraf berekende cache met de sleutel voor elke structuur in de catalogus maakt haar vrijwel gratis. De cache bevat alleen structuurinformatie en geen enkele gegevens over de testset.

## Blok 4: kandidaatvingerafdrukken en descriptoren

Voor elke unieke kandidaatstructuur worden de Morgan-vingerafdruk met 4.096 bits en de moleculaire descriptoren berekend. Dit gebeurt één keer per structuur, ook als zij bij meerdere moleculen als kandidaat voorkomt. De vingerafdrukken worden als bitmatrix in het geheugen gehouden voor blok 7.

## Blok 5: bibliotheekzoektocht op de grafische processor

Dit is het blok met de grootste winst door de grafische processor. De bibliotheek bevat ruim een miljoen referentiespectra, elk als ijle vector van ongeveer 48.000 vakken: fragmentmassa's in vakken van 0,1 dalton, dezelfde massa's met een halve vakbreedte verschoven, en neutrale verliezen, met in totaal ongeveer 72 miljoen niet-nul-waarden. Op de centrale processor kost een zoektocht van één spectrum tegen deze bibliotheek ongeveer een tiende seconde. Op de grafische processor wordt een batch van honderden spectra in één matrixvermenigvuldiging verwerkt.

```python
import torch
L = torch.sparse_csr_tensor(crow, col, val, size=(n_lib, n_bins), device='cuda')   # fp32
def search(Q_batch, keep_mask, k=256):
    S = (Q_batch @ L.T).to_dense()          # [batch, n_lib], fp32 cosine (beide genormaliseerd)
    S[:, ~keep_mask] = 0.                    # polariteit per query apart toegepast
    top = torch.topk(S, k, dim=1)            # beste treffers per spectrum
    return top.values.cpu(), top.indices.cpu()
```

De bibliotheek wordt niet tijdens de uitvoering opgebouwd, maar vooraf als Kaggle-dataset meegeleverd, in het formaat dat direct op de grafische processor kan worden geladen. Dat bespaart de acht minuten die de opbouw uit de trainingsdata kost. Het geheugengebruik is ongeveer 600 megabyte voor de bibliotheek, plus een tussenresultaat van een gigabyte per batch van 256 spectra. Dat past ruim op een grafische processor van 16 gigabyte.

De scores worden in 32-bit precisie berekend. De beslissing in blok 10, of een treffer boven de drempel van 0,7 ligt, moet exact overeenkomen met de beslissing in de toetsopzet waarop die drempel is gekozen. Een 16-bit berekening kan scores rond de drempel net aan de andere kant laten uitvallen. De toets voor dit blok is een pariteitscontrole: voor een vaste set spectra moeten de beste 256 treffers op de grafische processor gelijk zijn aan die van de referentie-implementatie op de centrale processor, die in de toetsopzet is gebruikt. Bij gelijke scores mag de volgorde verschillen; de toets vergelijkt daarom verzamelingen, en per treffer de score binnen een tolerantie van 10⁻⁵.

## Blok 6: entropie-overeenkomst

Voor de beste 32 treffers van elk spectrum wordt de entropie-overeenkomst berekend volgens Li en collega's. Deze berekening werkt op de oorspronkelijke pieken in plaats van op vakken, en heeft daarom de pieklijsten van de bibliotheekspectra nodig. Die worden als compacte reeksen van m/z- en intensiteitswaarden met een indexvector meegeleverd. Het blok draait op de centrale processor; met 32 vergelijkingen per spectrum en enkele duizenden testspectra kost het minder dan een minuut.

## Blok 7: het vingerafdruknetwerk

Het vingerafdruknetwerk voorspelt voor elk testspectrum de kans op elk van de 4.096 vingerafdrukbits. Alle spectra worden in één batchreeks verwerkt.

```python
model = load_fpnet(FPNET_DIR / 'fpnet_mlp.pt', cfg).cuda().eval()     # fp32-gewichten
with torch.inference_mode():
    P = torch.cat([torch.sigmoid(model(*batch)) for batch in loader(spectra, bs=2048)])
P_mol = segment_mean(P, molecule_index)                               # [n_mol, 4096]
# kansgewogen Tanimoto met elke kandidaat van het molecuul
inter = (P_mol[cand_mol] * FP_cand).sum(1)
fp_sim = inter / (P_mol[cand_mol].sum(1) + FP_cand.sum(1) - inter)
```

Als zowel het perceptron als de transformer de toetsopzet doorstaan, worden hun kansen gemiddeld. De berekening gebeurt in 32-bit precisie. Bij enkele duizenden spectra kost dit op de grafische processor enkele seconden en op de centrale processor enkele minuten; het blok heeft daardoor een natuurlijke terugvaloptie als de grafische processor onverhoopt niet beschikbaar is.

## Blok 8: fragmentatiekenmerken

Voor elke kandidaat worden de fragmentatiekenmerken berekend: de oorspronkelijke versie met enkelvoudige breuken, en de tweede versie met enkelvoudige en tweevoudige breuken inclusief ringbindingen, spaarzaamheidsweging en waterstofverschuivingen. Dit is het rekenintensiefste deel van het notebook en draait in een pool van vier processen. Het wordt direct na blok 3 gestart, zodat het overlapt met blokken 5 tot 7. De hypothesen per structuur worden in een cache gehouden, omdat dezelfde structuur bij meerdere moleculen kan voorkomen.

## Blok 9: samenvoegen en rangschikken

Alle kenmerken komen per kandidaat in één tabel: de analoge zoekscore, de directe bibliotheekovereenkomst met de marge tot de tweede treffer en het aantal spectra met een treffer, de entropie-overeenkomst, de fragmentkenmerken van beide versies, de descriptoren, en de vingerafdrukovereenkomst. De klassengemengde rangschikker, een LightGBM-model met het LambdaRank-doel, getraind op de trainingspanelen van de toetsopzet met drie willekeurige startwaarden, voorspelt een score per kandidaat. De drie voorspellingen worden gemiddeld. De rangschikker draait op de centrale processor; bij enkele honderdduizenden kandidaten kost dat seconden.

## Blok 10: poort, eindvolgorde en uitvoer

De regel voor sterke treffers, of een opvolger die op de toetsopzet is gekozen, wordt toegepast. De kandidaten worden geordend, opnieuw gecontroleerd op unieke wedstrijdsleutels berekend uit de uitvoertekenreeks, en aangevuld tot maximaal 25. Het bestand wordt eerst onder een tijdelijke naam geschreven, opnieuw ingelezen en gecontroleerd: elke testidentificatie precies één keer, geen lege velden, alle tekenreeksen geldig. Pas daarna krijgt het bestand de definitieve naam.

Dit blok bevat ook het **terugvalpad**. Als de tijdbewaking aangeeft dat de resterende tijd niet voldoende is voor de volledige keten, worden de overgebleven moleculen gerangschikt op de directe bibliotheekovereenkomst en, als die ontbreekt, op de vingerafdrukovereenkomst. Beide zijn dan al berekend, omdat de GPU-blokken alle moleculen in één keer verwerken. Het terugvalpad levert altijd een geldig bestand op. Het aantal moleculen dat dit pad nam, staat in het uitvoeringsverslag.

## De datasets van de inzending

Het notebook gebruikt uitsluitend gegevens waarvan de herkomst en de licentie zijn vastgelegd.

| Dataset | Inhoud | Herkomst | Gebruik |
|---|---|---|---|
| Wedstrijddata | train.parquet: 2,54 miljoen spectra van ruim 275.000 identiteiten uit openbare bibliotheken en de enveda-bibliotheken | Organisatie | Bron van bibliotheek, trainingsdata voor de netwerken en de rangschikker |
| COCONUT, editie november 2026 | 479.689 natuurproductstructuren | Openbare database, CC0 | Kandidatencatalogus |
| RDKit 2026.03.3 | Cheminformatica, vastgelegde versie | Officieel wiel | Wedstrijdmetriek, vingerafdrukken, fragmentatie |
| Afgeleide bibliotheek | Meervoudige spectrale bibliotheek, ijle matrix en pieklijsten | Afgeleid van train.parquet | Blokken 5 en 6 |
| Structuurcache | Wedstrijdsleutel per catalogusstructuur | Afgeleid van catalogus | Blok 3 |
| Vingerafdruknetwerken | Gewichten van perceptron en transformer, 32-bit | Getraind op train.parquet | Blok 7 |
| Rangschikkers | Drie LightGBM-modellen | Getraind op klassengesimuleerde panelen uit train.parquet | Blok 9 |

De organisatie bevestigde in het wedstrijdforum dat artefacten die uit de trainingsdata zijn afgeleid, en openbare databases zoals COCONUT en PubChem, mogen worden gebruikt. Elke afgeleide dataset heeft een manifest met de hash van elk bestand, de versie van de code die het bestand maakte, en een verwijzing naar de notebookuitvoering waarin het is gemaakt.

## Toetsen per blok

Elk blok heeft een vaste toets die bij elke nieuwe versie wordt uitgevoerd, in de snelle modus bij het vastleggen.

- Blok 1: alle hashes kloppen; de RDKit-versie is de vastgelegde.
- Blok 2: een testset met verwisselde identificatiecodes, een gehalveerd aantal moleculen en opzettelijk beschadigde pieken levert een geldig bestand op met precies de juiste identificatiecodes.
- Blok 3: voor een vaste set moleculen zijn de kandidatenlijsten gelijk aan die van de referentie-implementatie.
- Blok 5: de pariteitscontrole tegen de CPU-referentie.
- Blok 7: de voorspellingen zijn gelijk aan die van de trainingsomgeving binnen een tolerantie van 10⁻⁵ in 32-bit precisie.
- Blok 10: elke uitvoerregel heeft unieke, geldige sleutels; het bestand wordt na het schrijven opnieuw gelezen en gecontroleerd.

Een volledige vergelijking van de score op de toetsopzet tussen het finale notebook en de onderzoeksimplementatie sluit de reeks af. Het notebook moet op de ontwikkeldata van de toetsopzet dezelfde rangen opleveren als de analyse waarop het ontwerp is gekozen.

## Wat dit ontwerp oplevert

Het ontwerp scheidt drie dingen die in de eerste versies door elkaar liepen: wat het model doet, hoe het snel genoeg wordt uitgevoerd, en hoe het zich beschermt tegen fouten. Elk modelonderdeel is afzonderlijk op de toetsopzet beoordeeld voordat het in het notebook komt. Elk uitvoeringsonderdeel heeft een eigen toets. En de beschermingsmechanismen, tijdbewaking, terugvalpad en uitvoercontrole, zorgen ervoor dat een onverwachte situatie leidt tot een iets lagere score in plaats van geen score.

De geschatte uitvoeringstijd op de verborgen testset, uitgaande van ongeveer 400 moleculen en 1.200 spectra zoals in de zichtbare set, is ongeveer een half uur. Het grootste deel daarvan gaat naar de fragmentatiekenmerken. Dat laat ruimte voor een grotere verborgen testset en voor eventuele uitbreidingen, zoals een voorwaarts fragmentatiemodel voor de moeilijkste kandidaten.

## Rekenplaatsing: zoveel mogelijk op de grafische processor, methodetoetsen op de centrale

De opdrachtgever formuleerde voor de rekenplaatsing een eenvoudig principe: zware productie- en trainingsberekeningen zo efficiënt mogelijk op de grafische processor, en methodetoetsen, die alleen moeten aantonen dat een berekening klopt, op de centrale processor, waar zij geen schaars quotum kosten. Dat principe is in de code zo vertaald.

**Apparaatonafhankelijke rekenkernen.** De drie rekenkernen die naar de grafische processor zijn verplaatst, zijn geschreven in PyTorch met het apparaat als parameter. De bibliotheekzoektocht vermenigvuldigt een ijle matrix van referentiespectra met een dichte batch queryvectoren en neemt de beste 256 treffers per spectrum. De entropie-overeenkomst vergelijkt een query in één bewerking met alle 32 beste bibliotheektreffers, door de afstanden tussen alle piekparen als driedimensionale tensor te berekenen en de koppeling van dichtstbijzijnde pieken met vectorbewerkingen uit te voeren. De Tanimoto-overeenkomst tussen vingerafdrukken wordt een matrixvermenigvuldiging van bitmatrices, die voor binaire vectoren exact gelijk is aan de definitie in RDKit.

**Eerst de methode, dan de snelheid.** Dezelfde code draait eerst op de centrale processor, in een aparte methodetoets tegen de referentie-implementatie in numpy en RDKit die in de toetsopzet is gebruikt. Die toets meet de grootste afwijking per kern en de overlap van de beste-treffersets. Pas als de methode exact overeenkomt, draait de code op de grafische processor, waar alleen nog de numerieke precisie wordt gecontroleerd.

**Precisie per bewerking.** Massa's worden in 64-bit drijvende komma vergeleken, omdat de toleranties van 0,005 tot 0,01 dalton precies dezelfde beslissingen moeten opleveren als de referentie. Scores worden in 32 bit berekend, het datatype van de referentie. Bitmatrices worden in 32 bit vermenigvuldigd; voor gehele getallen onder 2²⁴ is dat exact.

**Wat bewust op de centrale processor blijft.** Het ontleden van structuren, de tautomeercanonisatie en het genereren van fragmenthypothesen gebeuren met RDKit, dat geen grafische versie heeft. Bovendien domineert juist dit deel de kosten van de fragmentkenmerken: ongeveer drie milliseconden per kandidaat voor de hypothesen, tegen enkele honderdsten van een milliseconde voor het vergelijken met de pieken. Het vergelijken naar de grafische processor verplaatsen zou dus weinig opleveren. Deze stappen draaien in een pool van processen, tegelijk met het werk op de grafische processor.

**Waar de grafische processor het meeste oplevert.** Bij de inzending zelf, met enkele honderden moleculen, is de winst bescheiden: de bibliotheekzoektocht gaat van enkele minuten naar seconden. De grote winst ligt in de ontwikkeling. Het trainen van de vingerafdruknetwerken op 2,5 miljoen spectra is op een centrale processor vrijwel onhaalbaar en duurt op een T4 minder dan drie uur. Het berekenen van de kandidaatpanelen voor de toetsopzet, dat op de centrale processor uren kost, wordt met de bibliotheekzoektocht op de grafische processor aanzienlijk sneller, zodat nieuwe ideeën vaker kunnen worden getoetst.

**Uitkomst van de methodetoets.** De toets op de centrale processor gebruikte een bibliotheek van 30.000 echte trainingsspectra en 64 queries uit andere rijen. De beste 256 treffers van de nieuwe zoektocht waren voor alle 64 queries dezelfde verzameling als die van de referentie, met een grootste scoreverschil van 3·10⁻⁷, de afronding van 32-bit getallen. De gebatchte entropie-overeenkomst week op 3.200 paren hoogstens 6·10⁻¹⁷ af, en de Tanimoto-overeenkomst via matrixvermenigvuldiging hoogstens 3·10⁻⁸. De toets duurde 22 seconden en verbruikte geen grafisch quotum. De methode is daarmee exact; op de grafische processor resteert alleen de precisiecontrole.

**De eerste volledige uitvoeringstoets.** Het notebook draaide in de V4-configuratie op de zichtbare testset, op de centrale processor. Het bestand met antwoorden had exact dezelfde SHA-256-hash als dat van de V4-inzending, die op het klassement 0,263 scoorde. De nieuwe architectuur reproduceert de beoordeelde productieversie dus bit voor bit: de vooraf gebouwde bibliotheek van ruim een miljoen spectra, de gedeelde kenmerkcode van toetsopzet en notebook, en de configuratiegestuurde scoring. Een gekozen rangschikker of regel is daarna alleen configuratie, geen nieuwe code. De run verwerkte 400 moleculen in 34 minuten, zonder teruggevallen moleculen.

## Het fusienotebook: twee pijplijnen in één sessie

> **Status 21-11 (eigenaarsbesluit, zero-trust):** het fusienotebook is teruggetrokken vóór enige inzending; de kernel `casmi26-fusion-helios496` is verwijderd. Niets uit deze sectie is ooit ingediend. De tekst blijft staan als technische documentatie van het ontwerp en als leermateriaal (deadline-architectuur, terugvalgedrag); de opvolger is een fusie van eigen motoren. *Status 23-11 (eigenaar, 14:00 UTC):* de route staat niet langer afgesloten, maar buiten beschouwing tot de laatste dag (14-12), en alleen als dan GPU-capaciteit overblijft. De voorbereiding is vastgelegd in het AUDIT-dossier ("Owner decision fusion"): openbare cellen ongewijzigd, bronnen- en licentiecontrole, een ontwerp met een strikt eigen fase en een reserve van 900 s, venster 0,476–0,530. Er is nog niets gebouwd of ingediend.

Naast het eigen notebook is een tweede inzendingsvorm gebouwd: het fusienotebook. Het voert het sterkste openbare notebook ongewijzigd uit en daarnaast het eigen systeem, en voegt hun antwoordlijsten samen volgens de regel uit hoofdstuk 47. De opbouw volgt uit één harde randvoorwaarde: de hele sessie, met beide systemen, moet binnen negen uur klaar zijn.

**Cel 0: de sessieklok.** De eerste cel schrijft het starttijdstip van de sessie naar een bestand. Elke latere tijdsbeslissing rekent vanaf dat ene tijdstip, ook die van de openbare pijplijn.

**Cel 2: het eigen systeem.** Deze cel draait als eerste het complete eigen notebook, met de blokken 0 tot en met 10 uit dit hoofdstuk, als afgeschermd subproces. De begroting is vast: dertig minuten in de verborgen herberekening en twintig minuten in de proefrun. Moleculen die buiten de begroting vallen, krijgen de eenvoudige bibliotheekscore uit blok 10. Daarom levert de cel altijd een complete lijst, of niets. De cel schrijft twee dingen weg. Het eerste is per molecuul de geordende lijst, met de officiële sleutels en de vlag voor een sterke bibliotheektreffer. Het tweede is een klein statusbestand. Dat bestand is nodig, omdat de openbare cellen hierna variabelen met dezelfde namen kunnen overschrijven. De hele cel staat in een vangconstructie: elke fout leidt tot de status "eigen systeem niet beschikbaar", nooit tot het afbreken van de sessie.

**Invoer vastpinnen.** Openbare datasets bevatten kopieën van wedstrijdbestanden, zoals de testset. Een zoekopdracht naar "het eerste bestand met deze naam" kan dus de verkeerde kopie vinden. Daarom wordt elk invoerbestand gezocht onder de naam van de bron waar het vandaan moet komen. De testset wordt alleen geaccepteerd in een map die ook de trainingsset en het voorbeeldantwoord bevat.

**De openbare cellen, met één ingevoegde regel.** Daarna volgen alle cellen van het openbare notebook, ongewijzigd. Direct na de cel die de openbare sessieklok start, staat één extra regel. Die zet de openbare klok op het echte begin van de sessie, min een reserve van zes minuten. Zo tellen alle openbare tijdsbewakingen mee met de tijd van het eigen systeem, en stoppen zij zes minuten eerder dan in het origineel. In die minuten kan de fusie draaien. De openbare stappen gaan met minder tijd om volgens hun eigen regels: een stap die niet klaar is, laat de vorige volgorde staan.

**De bewaarcel.** Na de openbare cellen wordt het openbare antwoord gekopieerd. Het blijft ook als bestand staan op de plaats waar Kaggle het antwoord zoekt. Elke volgende stap kan het alleen vervangen door een volledig en gecontroleerd nieuw bestand.

**De fusiecel.** De laatste cel voegt de twee lijsten samen. De officiële sleutels van de eigen kandidaten komen al uit het eigen systeem. Alleen de openbare kandidaten moeten nog worden genormaliseerd. Dat gebeurt parallel over de beschikbare processorkernen en, als dat in de afgeschermde omgeving niet mag, serieel. De cel heeft een harde deadline van 31.900 seconden na de start van de sessie. Is die deadline bereikt voordat alles klaar is, dan schrijft de cel niets en blijft het openbare antwoord staan. Een fusie die slaagt, schrijft eerst een tijdelijk bestand, controleert dat elke testmolecule precies één regel heeft, en vervangt pas daarna het antwoord.

Het ontwerpprincipe is dat het fusienotebook in het slechtste geval het openbare notebook is, met iets minder rekentijd. Elke stap die kan falen, valt terug op het openbare antwoord in plaats van de inzending te breken. Die eigenschap is niet vanzelf ontstaan. De eerste versie liet het eigen systeem na de openbare pijplijn draaien en zou in de echte herberekening nooit aan bod zijn gekomen, zoals hoofdstuk 47 beschrijft.

![Figuur 8. Tijdsverdeling van het fusienotebook in de verborgen herberekening: eerst het eigen systeem, dan de ongewijzigde openbare pijplijn, waarvan de tijdsgrenzen zes minuten zijn vervroegd, en tot slot de fusie vóór de harde deadline.](figuren/fig08_fusie_tijdlijn.png)
