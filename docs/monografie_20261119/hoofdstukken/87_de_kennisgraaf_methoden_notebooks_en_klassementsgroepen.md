# De kennisgraaf: methoden, notebooks en klassementsgroepen

De openbare notebooks van CASMI 2026 zijn een collectief laboratoriumschrift. Duizenden deelnemers probeerden ideeën uit, publiceerden ze, forkten elkaars werk en claimden scores. Dit hoofdstuk legt dat schrift vast als een **ondertekende Knitweb-kennisgraaf**. Daarna analyseren we de graaf, en via de klassementsgroepen koppelen we de methoden aan de prestaties.

De graaf is openbaar:

- interactief op [knitweb.art/chemfield/casmi26](https://www.knitweb.art/chemfield/casmi26/);
- als ondertekende records in [Knitweb/chemfield](https://github.com/Knitweb/chemfield/tree/main/ms-identification/casmi26), deelgebied *ms-identification* van het ChemField-scheikundeveld.

## 1. Constructie

**Bronnen.** De bronnen zijn de 2.046 openbare notebooks van de wedstrijd, met titel, slug, stemmen, bijgevoegde openbare datasets, forkouder en de scoreclaims die in de tekst staan. Daarnaast gebruiken we het openbare klassement (momentopname 22 november 2026) en geaggregeerde achtergrondtellingen uit Meta Kaggle (hoofdstuk 85).

**Methodecomponenten.** Die detecteren we met vaste reguliere expressies in de openbare notebooktekst, zoals `\bdreams\b`, `iceberg` en `rrf|reciprocal rank`. Een component telt als **genoemd**, niet als bewezen gebruikt. Een notebook dat de literatuur bespreekt, telt dus ook mee. Daarom spreken we van het methodelandschap, niet van de methodekeuze.

**Knopen en verbindingen.** De graaf telt 2.285 ondertekende records en 49.955 verbindingen:

| soort knoop | aantal | | soort verbinding | aantal |
|---|---|---|---|---|
| notebook | 2.046 | | `usesMethod` (notebook → component) | 29.378 |
| dataset (slug) | 169 | | `usesDataset` | 17.590 |
| methodecomponent | 46 | | `authorTeamIn` (notebook → klassementsgroep) | 1.956 |
| methodefamilie | 8 | | `coOccurs` (component ↔ component, gewicht = aantal) | 702 |
| klassementsgroep | 6 | | `groupUsesMethod` (groep → component, gewicht) | 188 |
| achtergrondcategorie | 5 | | `forkOf` | 47 |
| Kaggle-tier | 5 | | `inFamily` | 46 |
| | | | `groupBackground`, `groupKaggleTier` (aggregaat) | 24 + 24 |

**Ondertekening en verificatie.** Elk record is ondertekend met secp256k1-ECDSA door een aparte publieke sleutel (auteur `pls1ad4s…fhq`). Die is bewust niet te koppelen aan onze privé-concurrentiegraaf. De Merkle-root over de ondertekende records staat in `summary.json`. Iedereen kan zo nagaan dat de graaf niet is aangepast. De graaf gebruikt alleen gehele getallen: scoreclaims als milli-punten, gewichten als tellingen. Dat is de Knitweb-conventie voor reproduceerbare, platformonafhankelijke records.

**Wat er bewust niet in zit:**

- auteursprofielen;
- onze interne tokens;
- inferenties over personen;
- volledige notebookteksten (alleen links naar de originelen).

De koppeling tussen notebook en klassementsgroep gebruikt alleen openbare gegevens: de auteur van een openbaar notebook en het lidmaatschap van een team in het openbare klassement. Ze wordt vergrofd tot rangbanden.

## 2. De vorm van het methodelandschap

![Figuur 87.1. De kennisgraaf. Buitenring: 43 methodecomponenten, gegroepeerd en gekleurd per familie (grootte = aantal notebooks). Doorgetrokken bogen: componenten die vaker samen voorkomen dan toeval voorspelt (lift ≥ 1,25, minstens 4 notebooks). Binnenring: klassementsgroepen; gestippelde lijnen naar componenten die een groep minstens 1,15 keer zo vaak gebruikt als alle notebooks samen.](figuren/kg87_kennisgraaf.png)

**Gelijktijdig voorkomen.** Tellingen alleen zijn misleidend: de grote componenten komen in ieder notebook samen voor. We gebruiken daarom de **lift**:

$$
\mathrm{lift}(a,b) = \frac{n_{ab}\,N}{n_a\,n_b}
$$

Hierin is $n_{ab}$ het aantal notebooks met beide componenten en $N = 2.046$. Een lift van 1 is onafhankelijkheid. De sterkste associaties onthullen **recepten**: combinaties die als pakket worden overgenomen.

| paar | lift | notebooks samen |
|---|---|---|
| APRIOR + UNIQ | 81,8 | 4 |
| CatBoost + XGBoost | 71,0 | 5 |
| CFM-ID + JESTR | 51,1 | 4 |
| MAGMa + SIRIUS/CSI:FingerID | 26,0 | 32 |
| CFM-ID + SIRIUS/CSI:FingerID | 15,1 | 17 |
| MIST + MassSpecGym | 12,6 | 15 |

Er zijn twee soorten recepten.

- **Wedstrijdrecepten**, zoals APRIOR + UNIQ en boosting-ensembles. Ze zijn klein in aantal, maar worden als geheel gekopieerd.
- **Het academische recept** (MAGMa, SIRIUS, CFM-ID, MIST, MassSpecGym, JESTR). Dat vormt een herkenbaar eigen cluster in de graaf, links in figuur 87.1. Teams die vanuit de MS-literatuur komen, bouwen met die bouwstenen.

**Netwerkstructuur.**

- **De kern is dicht.** Gegevenshygiëne, kandidaatbronnen, fusie en voorwaartse modellen komen elk in 69–76% van de notebooks voor. Dat is het effect van de forklijn: een notebook dat de publieke lijn overneemt, erft alle lagen tegelijk.
- **De rand is dun en specifiek.** De academische inverse modellen en de exotische rangschikkers hangen met hoge lift aan elkaar, maar nauwelijks aan de kern.
- **Forks.** Binnen de verzameling zijn er 47 forkrelaties. Dat lijkt weinig, maar de meeste forks van publieke notebooks zijn privé of nooit gepubliceerd. De openbare graaf toont alleen het topje.

## 3. Klassementsgroepen in de graaf

De koppeling via de auteurs plaatst 1.956 van de 2.046 notebooks in een klassementsgroep. Figuur 87.2 laat zien welk aandeel van de notebooks van elke groep elke familie noemt, en hoe dat afwijkt van alle notebooks samen.

![Figuur 87.2. Links: aandeel van de notebooks per klassementsgroep dat minstens één component van een familie noemt (kleur: log₂ van de verhouding tot alle notebooks; blauw = minder, rood = meer). G1 publiceerde geen notebooks. Rechts: de componenten die in de notebooks van rang 11–500 het sterkst over- en ondervertegenwoordigd zijn ten opzichte van alle notebooks.](figuren/kg87_groepen_heatmap.png)

Aandeel van de notebooks dat minstens één component van de familie noemt:

| groep (notebooks) | spectraal & bibliotheek | bronnen & generatie | voorwaarts | invers | priors | leren rangschikken | fusie & toewijzing | hygiëne |
|---|---|---|---|---|---|---|---|---|
| G2 (12) | 83% | 75% | 67% | 75% | 67% | 33% | 67% | 75% |
| G3 (679) | 68% | 71% | 68% | 68% | 62% | 42% | 72% | 71% |
| G4 (593) | 69% | 71% | 64% | 67% | 57% | 52% | 70% | 73% |
| G5 (275) | 81% | 88% | 83% | 83% | 77% | 57% | 88% | 88% |
| G6 (397) | 72% | 77% | 69% | 65% | 35% | 41% | 69% | 82% |
| alle (2.046) | 71% | 75% | 69% | 69% | 57% | 47% | 73% | 76% |

**Patroon 1: de lagere groepen noemen méér.** G5 (rang 1.438–2.000) noemt elke familie het vaakst, tot 88%. Dat zijn de "keukentafelnotebooks": lange verkennende notebooks die alle technieken bespreken en de oudere publieke lijn bijna volledig overnemen. Uitgebreidheid is geen kwaliteit.

**Patroon 2: priors scheiden boven van onder.** Het verschil zit vooral in de priors.

- G2 en G3 noemen priors in 62–67% van hun notebooks.
- G6 doet dat maar in 35%.

Deze groepsassociatie bewijst niet dat teams zonder prior noodzakelijk onder de publieke lijn blijven. Zij motiveert een gecontroleerde toets van priorinformatie; de teksttelling stelt geen sterkste afzonderlijk causaal effect vast. Het stemt ook overeen met onze eigen ervaring: V9 tegen V7 leverde +0,010.

**Patroon 3: de sterke groepen zijn selectiever.**

- **Oververtegenwoordigd in de notebooks van rang 11–500:** LambdaRank (1,48×), NP-prior (1,43×), rang 1 vastzetten (1,34×), LOTUS, externe bibliotheek en FIORA (1,26–1,27×).
- **Ondervertegenwoordigd:** de academische modellen MAGMa (0,08×), CFM-ID, SIRIUS/CSI:FingerID en MIST (0,37–0,39×), MassSpecGym (0,55×) en, opvallend, entropiegelijkenis (0,68×).

De openbare teksten van deze groepen noemen **specifieke verfijningen van de publieke lijn** relatief vaak: herordening, een NP-prior en het beschermen van rang 1. De lage vermelding van academische modellen bewijst niet dat deze teams zulke modellen niet gebruiken. Privénotebooks en de niet-publicerende topgroep ontbreken.

**Achtergrond en tier.** De groepsknopen dragen ook de geaggregeerde achtergrond en Kaggle-tier van hun teams (hoofdstuk 85, figuur 85.1). In de graaf zijn dat de verbindingen `groupBackground` en `groupKaggleTier`. Zo zie je in één doorgang dat dezelfde groepen die de verfijningen kiezen, ook de groepen zijn met de meeste Masters. Deze beschrijvende samenhang kan door ervaring, publicatieselectie en gedeelde forklijnen worden verklaard; een causaal effect van wedstrijdervaring is hier niet geïdentificeerd.

## 4. Validiteit en beperkingen

1. **Noemen is niet gebruiken.** Patronen per familie meten de aandacht in de tekst. Voor de sterkste conclusies zijn dat robuuste verschillen tussen groepen van honderden notebooks (G3, G4, G5, G6), niet de absolute niveaus. Voor G2 (12 notebooks) is de onzekerheid groot. Met $n = 12$ heeft een aandeel van 75% een 95%-Wilson-interval van ongeveer 47–91%.
2. **Selectie van publicerende teams.** Alleen teams die publiceren, komen in de graaf. G1 publiceert niets, dus over de top 10 zegt de graaf niets.
3. **Scoreclaims.** Slechts 82 notebooks claimen een score. De medianen per component (minstens 5 claims) zijn indicatief en worden door forks gedomineerd: een populaire fork met claim 0,487 telt voor elk genoemd onderdeel.
4. **Momentopname.** Klassement en notebooks veranderen tot de deadline. De graaf is daarom geversioneerd: de momentopname staat in elk groepsrecord, en de Merkle-root verandert bij elke nieuwe versie.

## 5. Gevolgen voor onze strategie

De graaf geeft een geordende lijst van wat ontbreekt in onze zero-trust-pijplijn, gerangschikt naar onderscheidend vermogen tussen de groepen:

1. **NP-prior** (1,43×). Een eigen versie volgt direct uit COCONUT, LOTUS en NPAtlas, die we al zelf herbouwd hebben. Toets X3/X9.
2. **Diversiteit van rangschikkingsdoelen**. Onze R+fp gebruikt al LambdaRank en drie seeds. Een andere doelstelling is een nieuwe kandidaat, maar de vermeldingratio van LambdaRank bewijst geen extra ensemblewinst.
3. **Rang 1 vastzetten** (1,34×). Vooraf vastgelegd als X5 en klaar voor Colab.
4. **FIORA** (1,26×), en voorwaartse modellen in het algemeen. Een eigen training is nodig voor zero-trust. Dat is het grootste werk (G5 in de serverbacklog).

Deze lijst is geen bewijs van effect. Hij geeft de volgorde waarin we de vooraf vastgelegde toetsen het beste kunnen uitvoeren. De graaf zelf blijft openbaar en groeit mee: elke nieuwe toets en elke nieuwe versie van het klassement wordt een nieuw ondertekend record in hetzelfde ChemField-deelgebied.


## 6. Van netwerkvorm naar toetsbare nieuwe methoden

Een dichte kern geeft vooral aan welke componenten samen in de publieke teksten voorkomen. De hoge lift aan de rand kan een gespecialiseerde werkwijze tonen, maar ook één overgenomen recept met een kleine noemer. Zo zijn vier APRIOR/UNIQ-vermeldingen geen vier onafhankelijke effectmetingen. We gebruiken de graaf om ontbrekende verbindingen en meetbare foutoorzaken te zoeken. De actuele hypotheselijst met vaste IDs LAND-01 tot LAND-06 staat in `reports/method_landscape_20261123/selection.json`.

Een bruikbare toevoeging vormt een brug tussen verschillende soorten bewijs. Kandidaatgeneratie moet aansluiten op gemeten ontbrekende waarheden, niet alleen op catalogusomvang. Een voorwaarts fragmentmodel moet vooral inverse fingerprintfouten corrigeren. Energie- en polariteitspecifieke kenmerken moeten informatie behouden die de bestaande aggregatie verliest. Een rekentoewijzingsbeleid moet de bespaarde rekentijd afwegen tegen verloren rangbijdrage op dezelfde queries.

Het criterium voor complementariteit is daarom geen lage correlatie tussen ruwe scores. Op gepaarde, geldige evaluatie-identiteiten tellen we waar de nieuwe methode een oude fout herstelt, waar zij een oude juiste voorspelling beschadigt en wat de netto rangbijdrage is. De resultaten worden per scaffold, bron en verstoringsconditie uitgesplitst. Ontbrekende strata krijgen een reden. Honderd gekopieerde notebooks leveren geen honderd onafhankelijke aanwijzingen voor winst.

De vaste LambdaRank plus XE-NDCG-proef voltooide op 23 november. Alle drie geladen basismodellen bevestigden de doelstelling LambdaRank. De vaste gemengde variant verloor op de conservatiefste mengselproxy ongeveer 0,02180 MRR schoon en 0,01584 onder verstoring tegenover LambdaRank. De inferencekosten omvatten bovendien beide families. De gebruikte ontwikkelpanelen hebben de gemelde metadata- en blootstellingsbeperkingen: dit is geen bevestigde generalisatieschatting. De uitkomst blokkeert promotie en motiveert geen nieuwe zoektocht naar gunstige menggewichten op hetzelfde panel.

In eenvoudige woorden leren we van het landschap waar we moeten kijken. Daarna beslist een eigen gecontroleerde vergelijking of de nieuwe verbinding daadwerkelijk helpt. Een minder populaire methode kan waardevol zijn als zij aantoonbaar andere fouten corrigeert; een populaire methode kan al in ons bestaande model zitten.
