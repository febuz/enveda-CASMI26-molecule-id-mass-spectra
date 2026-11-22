# De spelers van CASMI 2026: wie er meedoet, hoe ze spelen en wat de top onderscheidt

Een wedstrijd is meer dan een probleem en een maat. Er spelen ook duizenden deelnemers, en hun keuzes vormen samen het klassement waartegen wij ons meten. Dit hoofdstuk beschrijft die populatie. Het gaat om **groepen, niet om personen**. Alle getallen zijn aggregaten van openbare bronnen:

- het openbare klassement (momentopname 22 november 2026, 07:34 UTC; 5.748 teams);
- de openbare Meta Kaggle-dataset (accountleeftijd, Kaggle-tiers, medailles, aantallen openbare notebooks, datasets en forumberichten);
- de 2.046 openbare notebooks van de wedstrijd (hoofdstuk 87).

Namen, onze interne tokens en inferenties over individuen staan niet in dit hoofdstuk. Profielonderzoek per team staat alleen in de privétracker.

## 1. Klassementsgroepen

We delen het klassement in zes rangbanden. De grenzen volgen uit de doelen van dit project: de top 10, de top 100, de top 500 en het kwartiel waarboven een team bij de beste 25% hoort (rang ≤ 1.437 van 5.748).

| groep | rangen | teams | mediane score | mediaan aantal inzendingen | openbare notebooks van leden |
|---|---|---|---|---|---|
| G1 | 1–10 | 10 | 0,530 | 247 | 0 |
| G2 | 11–100 | 90 | 0,502 | 98 | 12 |
| G3 | 101–500 | 400 | 0,496 | 49 | 679 |
| G4 | 501–1.437 | 937 | 0,492 | 25 | 593 |
| G5 | 1.438–2.000 | 563 | 0,481 | 19 | 275 |
| G6 | 2.001 en lager | 3.747 | 0,333 | 7 | 397 |

Drie dingen vallen direct op.

**De scores liggen dicht op elkaar.** Tussen rang 101 en rang 1.437 zakt de mediaan maar van 0,496 naar 0,492. Het hele middenveld zit binnen 0,005. Dat is kleiner dan de standaardfout van één publieke meting ($\sigma\approx 0{,}02$, hoofdstuk 84). Een groot deel van die rangen is dus ruis.

**Inzet loopt steil op met de rang.** De mediaan van het aantal inzendingen halveert ongeveer per groep: 247, 98, 49, 25, 19, 7. In hoofdstuk 84 lieten we zien dat het maximum van $N$ ruizige pogingen gemiddeld $\sigma\sqrt{2\ln N}$ boven het werkelijke vermogen ligt. Een team met 247 pogingen krijgt zo alleen door selectie ongeveer $0{,}02\cdot\sqrt{2\ln 247}\approx 0{,}066$ cadeau. Een team met 25 pogingen krijgt ongeveer $0{,}051$. Het verschil van $0{,}015$ is groter dan de hele afstand tussen G2 en G4.

**De top publiceert niets.** De tien beste teams hebben samen nul openbare notebooks over deze wedstrijd. De teams op rang 11–100 hebben er twaalf. De openbare kennis komt vooral uit het brede middenveld: G3 en G4 schreven samen 1.272 van de 1.956 notebooks waarvan de auteur in het klassement staat. Wie het best presteert, houdt zijn methode dus voor zich. De openbare methodekaart van hoofdstuk 87 beschrijft het veld, niet de winnaars.

## 2. Achtergrond: wetenschapper, programmeur of wedstrijdspeler?

Voor elk team van de top 2.000 hebben we het sterkste openbare signaal over de leden bepaald, in een vaste volgorde:

- academisch publicerend;
- Kaggle-competitieprofessional (competitietier Master of hoger, of minstens vijf medailles);
- ervaren data scientist of programmeur (minstens vijf eerdere wedstrijden, tien notebooks of notebooktier Expert);
- ervaring met chemie- en biowedstrijden;
- nieuw account (aangemaakt na de opening van CASMI, zonder andere wedstrijd);
- weinig publiek signaal.

Academisch publicerend kunnen we alleen vaststellen via een naamovereenkomst in een publicatiedatabase. Dat is een inferentie, en die rapporteren we hier niet per groep.

![Figuur 85.1. Linksboven: mediaan aantal inzendingen per klassementsgroep. Rechtsboven: achtergrond van de teams (sterkste openbare signaal). Linksonder: Kaggle-competitietier van het hoogst geplaatste lid. Rechtsonder: de afgeleide methodelijn per groep (inferentie, geaggregeerd; zie de waarschuwing in paragraaf 4).](figuren/kg85_spelers.png)

De verrijking in de top 100 is de verhouding tussen het aandeel van een categorie in de top 100 en haar aandeel in de top 2.000:

| categorie (sterkste signaal) | teams in top 2.000 | in top 100 | verrijking top 100 |
|---|---|---|---|
| Kaggle-competitieprofessional | 220 | 21 | 1,91× |
| ervaren data scientist / programmeur | 952 | 44 | 0,92× |
| nieuw account | 196 | 8 | 0,82× |
| weinig publiek signaal | 623 | 25 | 0,80× |

Naar competitietier van het hoogst geplaatste lid:

| tier | teams | verrijking top 100 |
|---|---|---|
| Grandmaster | 10 | 2,0× |
| Master | 91 | 2,6× |
| Expert | 366 | 1,5× |
| Contributor | 1.495 | 0,76× |

Het patroon is eenduidig. **Wedstrijdervaring telt, algemene programmeer- of domeinervaring niet aantoonbaar.**

- Teams met een Master in hun midden komen 2,6 keer zo vaak in de top 100 als je bij toeval verwacht.
- Teams die vooral als programmeur of data scientist actief zijn op Kaggle, maar geen wedstrijden winnen, zitten op het gemiddelde.
- Ervaring met eerdere chemie- en biowedstrijden lijkt te helpen: van de 556 teams met dat label staan er 42 in de top 100, tegen 28 verwacht (1,5×). Maar dat label overlapt sterk met wedstrijdervaring, want wie veel wedstrijden speelt, speelt ook chemiewedstrijden. Als sterkste signaal, zonder het label professional of data scientist, gaat het om maar 9 teams. Een eigen effect van domeinervaring is daarom niet aan te tonen.

Een regressie van de publieke score op het aantal inzendingen en de achtergrond bevestigt dit (top 2.000, $n = 2.000$):

$$
\text{score} = 0{,}4846 + 0{,}0017\,\ln(1+\text{inzendingen}) + 0{,}0014\cdot\mathbb{1}[\text{professional}] + \dots,\qquad R^2 = 0{,}087
$$

De standaardfouten zijn 0,0001 voor het inzendingseffect ($t\approx 17$) en 0,0006 voor het professionele effect ($t\approx 2{,}3$). De andere achtergronden liggen binnen hun standaardfout bij nul.

- **Inzendingen:** een verdubbeling levert $0{,}0017\cdot\ln 2\approx 0{,}0012$ op. Dat is precies de orde van de winnaarsvloek ($\sigma\sqrt{2\ln N}$ groeit langzaam in $N$).
- **Professionals:** zij krijgen daarbovenop $0{,}0014$. Dat is klein, maar systematisch. Het is wat je verwacht van spelers die beter weten welke inzending ze aan het eind kiezen (hoofdstuk 84, paragraaf 5).

## 3. Pseudoniemen en meervoudige accounts

56% van de teams in de top 2.000 gebruikt uitsluitend een pseudoniem of handle. Dat zegt niets over prestaties: de verrijking in de top 100 is 0,96×. Voor de analyse is naamstijl dus irrelevant. Voor de herkomst van kennis betekent het dat de helft van de openbare bijdragen niet naar een persoon of instelling terug te voeren is, en dat moet ook niet. Koppelingen over platformen heen (sociale media) leggen we bewust niet.

Kaggle verbiedt meervoudige accounts. Een zwak openbaar signaal daarvoor zijn veel nieuwe accounts zonder andere wedstrijdgeschiedenis die op dezelfde dag zijn aangemaakt.

- In de top 2.000 zijn er 331 leden met een account dat na de opening van CASMI is aangemaakt, verspreid over 69 dagen.
- 284 van hen delen hun registratiedag met een ander zo'n account. Bij uniforme registratie verwacht je $331\,(1-(1-1/69)^{330})\approx 328$.
- De grootste groep op één dag telt 12 accounts.

Er is dus **geen overschot** en geen aanwijzing voor grootschalig gebruik van meervoudige accounts. Gelijktijdige scoreverlopen zouden een sterkere toets zijn, maar Meta Kaggle bevat geen inzendverloop zolang de wedstrijd loopt.

## 4. Hoe de groepen spelen: de afgeleide methodelijn

Voor elk team leiden we een methodelijn af uit drie dingen: zijn score, zijn openbare CASMI-artefacten en de herkomst van de datasets in zijn notebooks.

- **Privé-methode boven de publieke lijn:** score ≥ 0,515, waar geen openbaar notebook komt.
- **Publieke forklijn met afstemming:** 0,492–0,515.
- **Oudere publieke variant:** 0,46–0,49.
- **Eigen componenten:** eigen MS-modellen of generatoren boven op een publieke lijn.

**Waarschuwing.** Deze indeling gebruikt de score zelf. Dat de groepen netjes op hun eigen lijn vallen (figuur 85.1, rechtsonder) is dus voor een deel **circulair** en geen onafhankelijk bewijs. Wat de figuur wel laat zien, is de kaart van het veld:

- **G1:** alle tien teams zitten boven elke openbare lijn. Hun methode is onbekend.
- **G2 en G3:** bijna geheel de publieke forklijn tot 0,495–0,500, met afstemming.
- **G4 en G5:** de oudere publieke varianten rond 0,477–0,487.

Het onafhankelijke deel is het kleine aantal teams met **eigen componenten op een publieke lijn**: eigen CASMI-datasets met DreaMS-, MIST-, generatie- of voorwaartse-modelcomponenten. In de top 2.000 zijn dat er 18:

| groep | teams met eigen componenten | aandeel van de groep |
|---|---|---|
| G2 | 5 | 5,6% |
| G3 | 4 | 1,0% |
| G4 | 6 | 0,6% |
| G5 | 3 | 0,5% |
| top 2.000 | 18 | 0,9% |

In G2 komen zij dus ongeveer 6 keer zo vaak voor als gemiddeld. Bij zulke kleine aantallen is dat een indicatie, geen bewijs. Het past wel bij hoofdstuk 80. Een eigen MS-model levert pas iets op als het **boven op** de sterke publieke lijn komt. Wie een eigen pijplijn bouwt zonder de publieke prior en bibliotheekpoort, valt terug: zie de academische modellen in hoofdstuk 87, paragraaf 3.

## 5. Wat dit voor ons betekent

1. **Onze positie.** Met uitsluitend eigen assets (zero-trust) staan we op 0,334, in G6, terwijl het hele middenveld de publieke lijn van 0,49 deelt. De afstand tot de top 25% is daarom vooral een **afstand in componenten die publiek beschikbaar zijn maar die wij niet overnemen**. Het gaat om de PubChem-pool en de documentatieprior van een derde partij. Het is geen afstand in modelleerkunst. Hoofdstuk 87 kwantificeert welke componenten dat zijn.
2. **Inzet is geen strategie.** Het inzendingseffect is grotendeels selectie op ruis. Voor het private klassement telt het werkelijke vermogen, niet het geselecteerde maximum. Onze vooraf vastgelegde vensters en de keuzeregel voor de finale inzendingen (hoofdstuk 84) beschermen ons hiertegen.
3. **De top publiceert niet.** Hoe de winnaars werken, zullen we pas uit de write-ups na afloop leren. Tot die tijd is de beste informatiebron de openbare methodekaart van de middengroepen, die we in de hoofdstukken 86 en 87 uitwerken.
