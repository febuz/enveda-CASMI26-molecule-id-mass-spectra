# De decompositieprobe V39ab: vergrendelde en onvergrendelde lijsten op de verborgen test

Dit hoofdstuk beschrijft de eerste inzending die niet bedoeld was om de score te verhogen, maar om haar te ontleden. Op 7 december verving de probe V39ab-V39s-LockOnly-PROBE (verder: V39ab) een deel van de V39s-uitvoer door een antwoord dat per constructie nul scoort. Wat overbleef, was de bijdrage van de *vergrendelde* lijsten aan de publieke score. De probe is gelabeld als meting en telt nooit mee voor de finaleselectie.

## 1. Aanleiding: verschillen kwamen niet meer over

Sinds 28 november lagen ongeveer dertig officieel gescoorde varianten tussen 0,377 en 0,385, wat zij ook veranderden: rerankers, nieuwe bibliotheken, ICEBERG, UltraMS, atlasfusie. De LB-terugtoets G1 van 6 december (pre-registratie, addendum 22:17 UTC) maakte dat kwantitatief.

* **Achttien gescoorde afgeleiden.** Over 18 gescoorde afgeleiden van V33a en V39s voorspelde het midden van het venster gemiddeld +0,0081. Gerealiseerd werd gemiddeld −0,0089.
* **Geen enkele afgeleide won.** Geen van de 18 versloeg zijn ouder, en 15 waren slechter.
* **"Geen verandering" voorspelde beter.** De RMSE van het venstermidden was 0,0215, tegen 0,0147 voor de voorspelling "geen verandering".

De overdracht van ontwikkelverschillen naar het klassement is daarmee niet te onderscheiden van nul, met een negatieve bias. Een ontwikkelverschil alleen geldt sindsdien niet meer als LB-voorspelling.

Daarom stelde de probe een andere vraag. Niet: helpt wijziging X? Maar: waar komt het niveau van 0,385 vandaan? Alleen een ingediende inzending kan dat zeggen. De downloadbare test is een kopie uit de trainingsdata en zegt niets over de verborgen test (hoofdstuk 127, de uitvoergrens).

## 2. Het onderscheid: vergrendeld en onvergrendeld

Een testquery (*view*) heet in dit hoofdstuk **vergrendeld** als zijn E0-top-1 een structurele bibliotheekhit heeft met $d_{max} \ge 0{,}7$. De E0-top-1 is rang 1 naar de basisscore, na deduplicatie per view en kandidaatsleutel, met de hoogste basisscore behouden en gelijke scores beslist op de sleutel. De drempel is dezelfde als die van de driver in hoofdstuk 127. Het meetpunt verschilt wel: hier de E0-top-1 vóór de armen, daar de top-1 na BIO5.

**Vergrendeld is een waarneembare eigenschap, geen verborgen klasse.** Een vergrendelde lijst kan op twee manieren ontstaan.

* **Terechte vergrendeling.** De juiste structuur staat in de bibliotheek en op rang 1.
* **Valse vergrendeling.** Een gelijkende bibliotheekstructuur staat op rang 1, maar is niet de juiste identiteit.

Vergrendeld valt dus niet samen met klasse 1 uit hoofdstuk 136. Op FRESHDEV bestaan per constructie alleen valse vergrendelingen. Daar stond in geen enkele vergrendelde lijst de juiste structuur op rang 1: 0/36 in klasse 2 en 0/46 in klasse 3 (hoofdstuk 127). FRESHDEV kan de bijdrage van terechte vergrendelingen dus niet meten.

Met $L$ de verzameling vergrendelde views, $N$ het aantal moleculen in het publieke deel van de verborgen test en $RR_v$ de reciproke rang van view $v$ (0 buiten de top 25) splitst de publieke score zich exact:

$$\mathrm{LB} = P + U, \qquad P = \frac{1}{N}\sum_{v \in L} RR_v, \qquad U = \frac{1}{N}\sum_{v \notin L} RR_v .$$

## 3. Ontwerp van de probe

De probe draait het V39s-notebook met de gepatchte driver van V39aa. De vlag `--e5-dump` schrijft alleen het E5-frame weg en verandert de uitvoer niet. Daarna past `probe_step.py` de inzending aan.

* **Vergrendelde views** houden hun V39s-inzendingsregel en detailregel byte voor byte.
* **Alle andere views** krijgen één SMILES, `C` (methaan, 16 Da). De massa's in de test liggen tussen 157 en 1.159 Da, dus methaan kan nooit het antwoord zijn: deze views scoren precies 0.

De publieke score van de probe is daarmee $P$. Dat geldt onder één aanname: de driver levert op de verborgen test dezelfde lijsten als bij de gescoorde V39s. Dat is dezelfde driver, en de dump-vlag verandert de uitvoer niet. De inzending ging, zoals elke inzending, door de canonieke guard: claim, tien minuten wachten, dry-run, live.

## 4. Vooraf vastgelegde verwachting en beslisregel

Prior en beslisregel zijn vastgelegd op 7 december om 01:45 UTC, voordat het probe-kernel had gedraaid en voordat de V39aa-score bestond (commit 58bd38f).

* **Prior, niet verankerd.** Met de ontwikkelsamenstelling (19,5% vergrendelde views) en de E0-MRR's op de ontwikkelpanelen zou $P \approx 0{,}135$ zijn. De klassemix van de verborgen test is onbekend. De 80%-band is daarom breed: [0,04; 0,33].
* **Beslisregel.**
  * $P \ge 0{,}30$: minstens 78% van 0,385 komt van vergrendelde views. Het vervolgwerk wordt dan bibliotheekdekking en de precisie van vergrendelingen, en de onvergrendelde rerankers stoppen.
  * $P \le 0{,}15$: de onvergrendelde views dragen minstens 0,235. Het plateau zit dan in onvergrendelde rangschikking of recall. Het vervolgwerk wordt recall-diagnostiek (welke poolbronnen de verborgen moleculen bereiken) en onvergrendelde rangschikking.
  * Daartussen tellen beide. Het werk wordt dan verdeeld naar de gemeten aandelen.

## 5. Uitslag

V39ab is op 7 december om 06:38 UTC ingediend (referentie 59479087, COMPLETE). De publieke score is **$P = 0{,}120$**. Die ligt binnen de band en dicht bij de prior van 0,135.

* **Ontleding, publiek.** $U = 0{,}385 - 0{,}120 = 0{,}265$. Van de publieke V39s-score komt **31,2%** uit vergrendelde views en 68,8% uit onvergrendelde views.
* **Ontleding, privé (toegevoegd 15 december 2026).** Dezelfde twee inzendingen zijn na de deadline opnieuw uitgelezen: V39s (59387036) scoort privé 0,328 en de LockOnly-probe (59479087) scoort privé 0,129.

  | Deel | Vergrendeld | Rest | Aandeel vergrendeld in de score |
  |---|---:|---:|---:|
  | Publiek | 0,120 | 0,265 | 31,2% |
  | Privé | 0,129 | 0,199 | 39,3% |

  De restbijdrage daalt met 0,066 en de vergrendelde bijdrage stijgt met 0,009; samen verklaart dat rekenkundig de totale daling van 0,057. Een aandeel zegt hoeveel punten uit die groep komen, niet hoe groot de groep is. De vergrendelde fractie $f_L$ en de MRR binnen elke groep blijven ook privé onbekend. Beide aandelen zijn afgeleid uit afgeronde scores en gelden daarom met een afrondingsmarge. De ontleding veronderstelt dat de behouden vergrendelde lijsten in beide inzendingen gelijk zijn en dat de vervanging elders nul oplevert; bij reproductie moet die gelijkheid eerst worden gecontroleerd.
* **Ondergrens voor het vergrendelde aandeel.** Een view draagt hoogstens $1/N$ bij. Het aandeel vergrendelde moleculen $f_L = |L|/N$ is dus minstens $P$. In het publieke deel is ten minste 12% van de moleculen vergrendeld.
* **Kwaliteit binnen beide groepen.** Die hangt af van $f_L$, en $f_L$ is niet gemeten:

  $$\mathrm{MRR}_L = P/f_L, \qquad \mathrm{MRR}_U = U/(1 - f_L).$$

  Ter illustratie, bij de ontwikkelsamenstelling $f_L = 0{,}195$ gelden $\mathrm{MRR}_L \approx 0{,}62$ en $\mathrm{MRR}_U \approx 0{,}33$. Bij een kleiner vergrendeld aandeel ligt $\mathrm{MRR}_L$ hoger; $f_L = 0{,}12$ zou betekenen dat elke vergrendelde lijst de juiste structuur op rang 1 heeft.
* **Wat FRESHDEV niet kon laten zien.** Op de verborgen test dragen vergrendelde lijsten 0,120. Daar staan in vergrendelde lijsten dus wel juiste structuren, als terechte vergrendeling op rang 1 of lager in de lijst. Oordelen over de vergrendelingsregel die alleen op FRESHDEV steunen, zoals het paar V39e/V39f in hoofdstuk 127, betroffen dus alleen valse vergrendelingen.

## 6. Wat de uitslag beslist

De vooraf vastgelegde tak $P \le 0{,}15$ is van toepassing. **Het grootste deel van de score van de eigen engine, en dus van de ruimte die de huidige indeling laat zien, ligt in de onvergrendelde views: in rangschikking zonder betrouwbare bibliotheekhit en in recall.** Dit is een beslisregel voor de volgorde van het werk, geen causaal bewijs tegen bibliotheekuitbreiding (zie hieronder).

> **Toets op het private deel (15 december 2026).** De tak blijft van toepassing, maar met minder marge dan publiek. Privé komt 39,3% van de score uit vergrendelde views tegen 31,2% publiek, zodat het onvergrendelde deel daalt van 68,8% naar 60,7%. De richting van de beslisregel verandert daarmee niet; de omvang van het verschil tussen beide delen wel. De vooraf vastgelegde band [0,04; 0,33] bevat beide uitkomsten, 0,120 publiek en 0,129 privé; de prior van 0,135 ligt dichter bij de private waarde dan bij de publieke.

* **Vervolgwerk eigen engine.** Eerst recall-diagnostiek: welke poolbronnen bereiken de verborgen moleculen. Daarna onvergrendelde rangschikking.
* **Lagere prioriteit.** Bibliotheekdekking, zoals de beleidsroute voor GNPS-NIST14-MATCHES, krijgt volgens de beslisregel geen voorrang meer.
* **Ruimte per groep, bij een vaste indeling en de ontwikkelsamenstelling** ($f_L = 0{,}195$, alleen ter illustratie):
  * vergrendelde lijsten kunnen hoogstens $f_L - P \approx 0{,}075$ winnen, en dat alleen als alle vergrendelde views de juiste structuur op rang 1 krijgen;
  * onvergrendelde lijsten hebben ruimte tot $(1 - f_L) - U \approx 0{,}54$.
* **Wat $P$ niet zegt (correctie na onafhankelijke review, AgentBus #1953).** $P$ is de *gerealiseerde* scorebijdrage van de huidige vergrendelingen. Het is geen vergrendelde molecuulfractie, geen vergrendelingsprecisie en geen aandeel van de resterende verbeterruimte. De ruimte hierboven geldt alleen bij een vaste verzameling $L$. Een nieuwe bibliotheek kan huidige onvergrendelde views juist vergrendelen; haar winst valt dan in $U$ en niet in $P$. Daarom volgt uit $P = 0{,}120$ niet dat bibliotheekdekking alleen de 31% kan verbeteren.
* **Aansluiting bij het openbare veld.** De uitkomst past bij de reviewbevinding dat onze kandidatenpool smaller is dan die van de openbare basis (D5). Een bredere pool en sterkere rangschikking werken juist op de onvergrendelde views.

## 7. Grenzen van de meting

* **Eén meting op het publieke deel.** Eén molecuul verschuift $P$ met $1/N$. De 31% is een schatting, geen exacte verhouding.
* **$f_L$ is op de verborgen test niet gemeten.** De commit-run van de probe vond 389 vergrendelde views op 400. Dat geldt voor de zichtbare kopie uit de trainingsdata, waar bijna elke structuur in de bibliotheek staat, en zegt niets over de verborgen test.
* **$P$ is niet de bijdrage van klasse 1.** $P$ telt ook juiste antwoorden onder een valse vergrendeling mee. Omgekeerd valt een klasse-1-molecuul met een zwakke E0-hit buiten $L$.
* **Dicht bij de prior is één niveaumeting.** Dat $P$ dicht bij de ontwikkelprior viel, laat niet zien dat verschillen tussen varianten wél overdragen. G1 blijft gelden.
* **Een gelabelde probe.** De inzending gebruikte een slot en is nooit een finalekandidaat.

## Herkomst

| Onderdeel | Bron |
|---|---|
| Pre-registratie (prior, band, beslisregel), 7 december 01:45 UTC | `experiments/joint_matrix_20261206/PREREG_P1_P3.md`, addendum "V39ab decomposition probe"; commit 58bd38f (PR #106) |
| Probe-stap en bouw | `experiments/arm_deploy_20261206/probe_step.py`, `build_v39ab_probe.py`; commit 58bd38f |
| G1-terugtoets | `experiments/lb_backtest_20261206/backtest.py`, `backtest_report.json`; PREREG-addendum 6 december 22:17 UTC |
| Uitslag en besluit | Kaggle-referentie 59479087 (COMPLETE); `docs/AUDIT_2026-12-07.rst`, AUDIT 632de06 (PR #106); AgentBus #1943; issue #61 |
| FRESHDEV kent alleen valse vergrendelingen | hoofdstuk 127, `experiments/v39e_knownness_20261203/v39e_strat.py` |
