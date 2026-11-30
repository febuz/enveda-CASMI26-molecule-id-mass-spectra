# Uitgewerkte voorbeelden en leeswijzer voor het toekomstige leerboek

## Van onderzoekspaper naar leerboek

Deze monografie bevat formele definities, algoritmische keuzes, statistische modellen en projectmetingen. Een toekomstige leerboekversie kan de inhoud herschikken in lessen met voorkennis, leerdoelen, begrippenkaders, oefeningen en antwoorden. Dit hoofdstuk legt alvast een didactische laag over de kernredeneringen. Elk voorbeeld is gekoppeld aan een concreet getal of een beschreven uitvoer. Een voorbeeld verduidelijkt de berekening, maar vervangt geen nieuwe validatie.

## Voorbeeld 1: wat betekent MRR@25?

Stel dat vier spectra vier ranglijsten opleveren. De eerste juiste structuur staat respectievelijk op rang 1, rang 2, rang 5 en ontbreekt in de lijst. Hun bijdragen zijn dan 1, 1/2, 1/5 en 0. De gemiddelde score is:

$$
\mathrm{MRR@25}=\frac{1+\frac12+\frac15+0}{4}=0.425.
$$

In gewone woorden krijgt een perfecte eerste keuze de volle bijdrage. Een juiste kandidaat op plaats vijf telt mee, maar veel minder. Een juiste stof die niet in de eerste 25 voorkomt, krijgt voor deze metric geen bijdrage. Daarom moet een systeem zowel de juiste kandidaat weten te vinden als haar hoog genoeg rangschikken.

Dit voorbeeld laat ook zien waarom top-1 en MRR verschillende vragen beantwoorden. Top-1 vraagt welk deel van de lijsten meteen goed is. MRR beloont daarnaast kandidaten die niet eerste, maar wel vroeg in de lijst staan. Recall@25 beantwoordt weer een andere vraag, namelijk of de juiste structuur ergens in de 25 kandidaten voorkomt.

## Voorbeeld 2: identiteitslekkage door spectra te splitsen

Stel dat één verbinding drie spectra heeft, gemeten bij verschillende botsingsenergieën. Een rijgewijze willekeurige splitsing kan twee spectra in training zetten en het derde in validatie. De validatie lijkt dan nieuw, maar het molecuul is al gezien. Als het model de stof gedeeltelijk herkent uit de twee trainingsspectra, meet deze proef vooral herkenning van nieuwe acquisities van een bekende stof.

Voor generalisatie naar ongeziene moleculen moeten alle drie spectra samen in dezelfde split vallen. In gewone woorden: dezelfde student mag niet met twee versies van hetzelfde antwoord oefenen en met de derde versie examen doen. Als de beoogde toepassing juist nieuwe energieën van bekende stoffen betreft, is de rijgewijze evaluatie wel relevant. De splitsing moet dus de toekomstige gebruikssituatie nabootsen en expliciet worden benoemd.

## Voorbeeld 3: een model kan niet rangschikken wat ontbreekt

Neem een query waarvoor de correcte structuur niet in de kandidaatcatalogus staat. Zelfs als een ranker alle kandidaten perfect sorteert ten opzichte van elkaar, blijft het juiste antwoord afwezig. De score voor die query is nul. Een generator kan de juiste structuur alsnog toevoegen, maar vergroot tegelijk de lijst met concurrerende structuren.

In gewone woorden kan een bibliothecaris de juiste boekvermelding niet bovenaan zetten wanneer het boek niet in de catalogus staat. Een uitbreiding helpt dus alleen als zij nieuwe juiste identiteiten terugbrengt en de ranking de extra onjuiste kandidaten beheerst. Dit is waarom hoofdstukken 81 en 91 dekking en ranking apart meten.

## Voorbeeld 4: resultaat uit de ruis-augmentatiepilot

Een T4-pilot vergeleek fingerprints voorspeld uit echte trainingsspectra met dezelfde trainingsopzet aangevuld met synthetische ruis. De gemiddelde fingerprint-RMSE was 0,13414565 voor real-only en 0,13413985 voor real-plus-noise. Het verschil, augmented minus real-only, was −0,00000580. Het 95%-bootstrapinterval liep van −0,00003028 tot +0,00002101.

De puntschatting ligt dus net aan de gunstige kant, maar het interval omvat nul. De proef toont geen overtuigende RMSE-verbetering. Bovendien zijn MRR en structuuridentificatie niet gemeten. In gewone woorden is het alsof twee meetinstrumenten vrijwel dezelfde waarde geven en de onzekerheidsmarge beide kanten op loopt. We kunnen niet concluderen dat ruisaugmentatie beter is, en we kunnen uit deze pilot niets zeggen over de ranglijstscore.

De exacte metriekafbakening is belangrijk. Dit was RMSE over 2.048 fingerprintbits op een ontwikkelset. Het was geen Kaggle-score, geen officieel testresultaat en geen structurele identificatiemeting. Het locked testdeel bleef gesloten en de variant is niet naar productie gepromoveerd.

## Voorbeeld 5: klassegemiddelden kunnen een verschil verbergen

Een eerdere gepaarde scorekaart rapporteerde voor V5 tegenover V4 een stijging van schone MRR met 0,024 in klasse 1, 0,039 in klasse 2 en 0,039 in klasse 3. Top-1 steeg in dezelfde klassen met respectievelijk 0,020, 0,043 en 0,040. Op het ontwikkelpaneel verbeterden de gemiddelden dus in elk van de drie groepen.

De aparte robuustheidsverandering was −0,00006 met een 95%-interval van −0,0119 tot +0,0121. Dat ondersteunt geen claim dat V5 robuuster werd. De meting betreft bovendien eerder gebruikte ontwikkelidentiteiten en is daarom een herberekening van bestaande gegevens, geen onafhankelijke bevestiging. In gewone woorden: de nieuwe variant scoorde op het bekende oefenblad beter, maar we hebben niet bewezen dat zij beter bestand is tegen veranderde spectra of nieuwe moleculen.

## Voorbeeld 6: waarom lege cellen geen nul mogen zijn

Neem een rank-only variant. Zij levert alleen kandidaatvolgordes en geen fingerprintwaarschijnlijkheden. Fingerprint-RMSE is dan niet gelijk aan nul. De metriek is niet van toepassing omdat er geen voorspelde kansen zijn om met fingerprintlabels te vergelijken. De cel moet dus tekst bevatten als “Niet van toepassing: geen fingerprintuitvoer”.

Een tweede geval is een record met een adduct dat de parser niet ondersteunt. De score ontbreekt doordat de route het record niet verwerkt. Dat is een uitvalreden, geen nulscore voor een correct afgehandelde query. Een derde geval is een geldige query zonder bibliotheekmatch. Dat is juist een gemeten groep met nul bekende overlap. Deze drie situaties vragen drie verschillende interpretaties, ook als een spreadsheet ze anders allemaal als lege vakjes of nullen zou weergeven.

## Voorbeeld 7: wat een openbare leaderboardscore bewijst

Een officiële score toont hoe één concrete submission op het door Kaggle gebruikte beoordelingsdeel presteerde. Zij bewijst niet automatisch dat elke molecuulklasse verbeterde, dat het private deel even goed zal zijn, of dat een specifieke component de winst veroorzaakte. Causale attributie vergt een ablatietest waarin alleen die component verschilt en de overige inputs, kandidaatset en scoring gelijk zijn.

In gewone woorden is een hogere score na een receptwijziging geen bewijs dat juist het nieuwe ingrediënt de verbetering veroorzaakte. Daarvoor is een gecontroleerde vergelijking nodig. De monografie bewaart daarom voor iedere variant de submissionreferentie, codehash, databronnen, preregistratie en validatieresultaten.

## Onderwijsopbouw voor de latere uitsplitsing

De toekomstige leerboekversie kan de inhoud in zeven modules ordenen:

1. massaspectra lezen: precursor, fragmenten, polariteit, adduct en botsingsenergie;
2. molecuulidentiteit: SMILES, tautomeren, InChIKey en wedstrijdcanonicalisatie;
3. candidate retrieval: bibliotheken, massa-vensters en kandidaatdekking;
4. rangschikking: MRR@25, top-1, recall@25 en supervised ranking;
5. modelcombinatie: aanvullende bronnen, correlatie van fouten en ablaties;
6. validatie: identiteitssplitsing, bronshift, bootstrap en ontbrekende waarden;
7. compute en reproduceerbaarheid: precomputatie, latency, geheugen, hashes en wedstrijdlimieten.

Elke module hoort drie lagen te behouden: eerst een intuïtieve uitleg, vervolgens de formele definitie en daarna een reproduceerbaar voorbeeld met code of data. Een vierde laag geeft een oefenvraag met uitwerking. De paper blijft de bron van technische details en bewijsstatus; het leerboek kan de uitleg uitbreiden zonder de meetresultaten te veranderen.

## Leesroute: van fingerprintmodel naar eigen encoder (CAS9)

De hoofdstukken over eigen modellen zijn over de tijd geschreven en staan verspreid over de delen. In logische volgorde gelezen:

| Stap | Hoofdstuk | Vraag die het beantwoordt |
|---|---|---|
| 1 | 40, 81 | Wat is de stand van de techniek, inclusief contrastieve retrieval (2024–2026)? |
| 2 | 43 | Hoe werkt het fingerprintnetwerk FPNet, de basisscore RAW? |
| 3 | 52, 108 | Hoe combineert een geleerde rangschikker meerdere scores? |
| 4 | 117 | Welke hulpdoelen zijn geprobeerd (JEPA, voorwaarts MS2)? |
| 5 | 119 | Waarom faalden DreaMS-B (voorgetraind, bevroren) en S8B (8B-taalmodel)? |
| 6 | 120 | Waarom werd V26f verwacht te winnen, en waarom verloor hij (§6)? |
| 7 | 121 | Hoe is CAS9 opgebouwd, en wat liet de eerste meting zien? |
| 8 | 122 | Welk datacontract hoort bij CAS9 en de V28-lijn? |
| 9 | **123** | Wat zegt de literatuur, wat is de toetsladder, en wat meten de ontwikkelsets werkelijk? |
| 10 | 61, 67, 94 | Algemene validatieleer: domeinverschuiving, evidencebudget en selectiebias |
| 11 | 99 | Welke vragen zijn nog open? |

**Begrippen die in deze route steeds terugkomen:**
- **RAW** is de FPNet-v7 probability-Tanimoto.
- **BLIND** is de held-out set uit de trainingsbibliotheken: 67% timsTOF.
- **FRESHDEV** en **NP-DEV** zijn de sets die het klassement voorspellen, maar ze bevatten vrijwel geen timsTOF (hoofdstuk 123, §6.2).
- Een **controle met verwisseld spectrum** toetst of een winst uit het spectrum komt.
- Een **poort** is een vooraf vastgelegde beslisregel.

## Leesregel bij kwantitatieve voorbeelden

Alle getallen in dit hoofdstuk zijn terug te voeren op de genoemde scorekaart of rapport. Ze gelden alleen voor de vermelde split, metriek en variant. Een ontwikkelresultaat is geen leaderboardresultaat. Een fingerprint-RMSE is geen MRR. Een puntschatting met interval over nul is geen bewezen winst. Elke toekomstige update moet de bronartefact-hash en bijbehorende noemer naast de afgeronde waarde bewaren.
