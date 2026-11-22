# Wat de concurrentie doet, in theorie: zes toetsbare technieken

Op 22 november zijn de openbare profielen geanalyseerd van alle teams in de top 100 met meer dan honderd inzendingen. Een geautomatiseerde ronde over de top 2.000 volgde. De teams zelf zijn niet benoemd: per team staat er een token. Zie de privé-tracker.

Het beeld is helder:

- **De top 12 heeft geen massaspectrometrische of metabolomische achtergrond.** De voorsprong zit in ML-engineering: retrieval met herrangschikking, kNN-labeloverdracht over meerdere bronnen, rangschikkers op basis van beslisbomen en zware blends.
- **Plaats 30 tot 2.000 ligt dicht opeen tussen 0,477 en 0,507.** Daar zit de openbare forklijn met kleine afstemmingen. 103 van de 112 openbare notebooks die 0,46 of hoger scoren, leunen op één gedeelde assetset.
- **Twee teams bouwden de brede aanpak volledig na en kwamen niet verder dan de forklijn.** Het ene combineerde voorwaartse spectrummodellen, DreaMS, PubChem met een prior en LightGBM. Het andere maakte een netwerk dat offline 26,5% beter was, maar verloor alle zeven wissels op het klassement.

Dit hoofdstuk neemt elke techniek die de sterkste teams vermoedelijk gebruiken en zoekt de **gevestigde theorie** waar die techniek op rust. Uit die theorie volgt telkens een voorspelling: wanneer helpt de techniek, en wanneer niet? Daarop volgt een **vooraf vastgelegd experiment** dat die voorspelling op onze eigen data toetst. Zo wordt elke overgenomen gedachte eerst theoretisch verklaard en daarna empirisch getoetst, en nooit blind gekopieerd. Dat sluit aan bij de zero-trustregel.

## 1. Meerdere kNN-kanalen en gelijk gewogen middeling

**Waargenomen.** Het team met het sterkste track record werd vijfde in CAFA 6. Het voorspelde eiwitfuncties met zes onafhankelijke "buren"-kanalen: sequentie, structuur, interacties en embeddings. Daarop volgde een supervised ensemble, en het geheel werd vrijwel gelijk gemiddeld.

**Theorie: de ambiguïteitsdecompositie.** Krogh en Vedelsby lieten zien dat de kwadratische fout van een gewogen gemiddelde van $M$ voorspellers altijd kleiner of gelijk is aan de gemiddelde fout van de leden. Het verschil is precies de onderlinge spreiding, de *ambiguïteit*:

$$
E_{\mathrm{ens}} = \bar{E} - \bar{A}, \qquad \bar{E} = \sum_m w_m E_m, \qquad \bar{A} = \sum_m w_m\,\mathbb{E}\big[(f_m - f_{\mathrm{ens}})^2\big] \ge 0
$$

Voor $M$ kanalen met gelijke variantie $\sigma^2$ en paarsgewijze correlatie $\rho$ is de variantie van het gemiddelde

$$
\operatorname{Var}\!\left(\frac{1}{M}\sum_m f_m\right) = \sigma^2\left(\rho + \frac{1-\rho}{M}\right)
$$

Het gemiddelde wint dus alleen als de kanalen **onafhankelijke fouten** maken ($\rho$ klein). Meer modellen van hetzelfde soort, met $\rho\to 1$, helpen niet. Dat verklaart waarom de brede fusie van het tweede team strandde. Spectrale voorwaartse modellen, DreaMS en FPNet kijken allemaal naar hetzelfde spectrum, en hun fouten zijn sterk gecorreleerd.

**Voorspelling voor ons.** Kanalen met een andere informatiebron winnen het meest. Dat zijn de bibliotheek (een ander spectrum van dezelfde stof), de formule, de prior (documentatie, geen spectrum) en de expansie (biosynthese). Kanalen die opnieuw het queryspectrum lezen, winnen weinig.

**Experiment X4, vooraf vastgelegd.**

- Op de NP-ontwikkelpanelen meten we eerst de paarsgewijze correlaties $\rho$ tussen de kanaalscores. De kanalen zijn: $z$(R+fp), de bibliotheekcosinus, de entropiegelijkenis, de FPNet-Tanimoto, de analoogpropagatie en de prior.
- We vergelijken een gelijk gewogen $z$-gemiddelde van alle kanalen met een $z$-gemiddelde van alleen de kanalen waarvoor $\rho < 0{,}5$ met R+fp geldt. Beide worden afgezet tegen R+fp+prior (V9).
- Regel: winst ≥ 0,011 (de kleinste detecteerbare winst), geen klasse onder −0,01, en daarna bevestiging op het verse panel.

## 2. Rang 1 vastzetten en alleen 2 tot 25 herordenen

**Waargenomen.** Bijna alle openbare forks "vergrendelen" de eerste plaats en herordenen alleen de rest.

**Theorie: de asymmetrie van MRR.** De bijdrage van een juist antwoord op plaats $r$ is $1/r$. Twee plaatsen wisselen kost of levert

$$
\Delta_{1\leftrightarrow 2} = 1 - \tfrac{1}{2} = 0{,}5, \qquad \Delta_{2\leftrightarrow 3} = \tfrac{1}{2} - \tfrac{1}{3} \approx 0{,}17, \qquad \Delta_{r\leftrightarrow r+1} = \frac{1}{r(r+1)}
$$

Een fout op plaats 1 weegt drie keer zwaarder dan een fout op plaats 2, en dertig keer zwaarder dan een fout op plaats 9. Er volgt een beslisregel uit, als verwachte waarde. Stel dat de huidige nummer 1 met kans $p_1$ juist is, en dat een herordening een kandidaat met kans $p_2$ naar voren haalt. Wisselen is alleen gunstig als

$$
p_2\cdot 1 + p_1\cdot\tfrac{1}{2} > p_1\cdot 1 + p_2\cdot\tfrac{1}{2} \quad\Longleftrightarrow\quad p_2 > p_1
$$

Een zwak signaal (een prior, een herrangschikker met weinig bewijs) mag dus wel de staart herschikken, waar fouten goedkoop zijn. Het mag de nummer 1 alleen vervangen als het **sterker** is dan het signaal dat die nummer 1 koos. Dat is de theoretische reden voor het vergrendelen. Het verklaart ook waarom onze harde V4-poort schadelijk was: die liet een middelmatige bibliotheektreffer winnen van een sterkere rangschikker.

**Experiment X5.** Vergrendel de nummer 1 van R+fp alleen als de marge tussen plaats 1 en 2 hoog is ($z_1 - z_2 \ge \delta$, met $\delta$ vooraf gekozen op de TRAIN-panelen). Laat de prior en de expansie alleen plaats 2 tot 25 herordenen. Vergelijk met V9 en met T9-E1 op het ontwikkeldeel. De regel is dezelfde.

## 3. UNIQ: elke structuur hoort bij hoogstens één testmolecuul

**Waargenomen.** Een openbare stack gebruikt de regel dat een structuur maar voor één testmolecuul de nummer 1 mag zijn.

**Theorie: het toewijzingsprobleem.** Als de testmoleculen verschillende stoffen zijn, is de gezamenlijk meest waarschijnlijke toewijzing $s_1,\dots,s_n$ de oplossing van

$$
\max_{s_1,\dots,s_n}\ \sum_{i=1}^{n}\log p_i(s_i) \quad\text{onder}\quad s_i \neq s_j\ \ (i\neq j)
$$

Dat is een lineair toewijzingsprobleem. De Hongaarse methode van Kuhn (1955) lost het exact op in $O(n^3)$. Een gulzige benadering wijst eerst de zekerste toe.

Hoeveel het oplevert, hangt af van hoe vaak twee moleculen dezelfde nummer 1 kiezen. Gebeurt dat bij $k$ paren, en is bij elk paar hoogstens één antwoord juist, dan levert de herverdeling hoogstens $\sum (1 - \tfrac{1}{2})$ over die paren op. De winst kan dus alleen positief zijn als de tweede keus van het verliezende molecuul vaker juist is dan willekeurig.

**Voorwaarde.** De aanname "verschillende moleculen zijn verschillende stoffen" moet kloppen. Bij isomeren met dezelfde metrieksleutel na tautomeernormalisatie zou de regel juist schaden.

**Experiment X2.** Voeg op het ontwikkeldeel groepen samen tot pseudo-testsets van 400 verschillende identiteiten. Pas de exacte toewijzing toe op de bovenste 25 van R+fp+prior, en meet het effect. Regel: winst ≥ 0,011.

## 4. APRIOR: de adductkans als Bayesiaanse factor

**Waargenomen.** Een openbare laag schat per structuur hoe waarschijnlijk de waargenomen adducten zijn, getraind op 183.000 moleculen.

**Theorie: ionisatiepropensiteit in de regel van Bayes.** De a-posteriorikans van structuur $s$ gegeven spectrum $x$ en adductpatroon $A$ is

$$
P(s\mid x, A) \propto P(x\mid s, A)\,P(A\mid s)\,P(s)
$$

De term $P(A\mid s)$ is de ionisatiepropensiteit. Die volgt uit de natuurkunde van elektrospray (hoofdstuk 77):

- een basische stikstof geeft een hoge protonaffiniteit, dus $[\mathrm{M+H}]^+$;
- meerdere zuurstofatomen en een flexibel skelet geven een hoge natriumaffiniteit, dus $[\mathrm{M+Na}]^+$;
- een carbonzuur of fenol ioniseert negatief, dus $[\mathrm{M-H}]^-$.

Onze rangschikker kent het adduct van de query wel, maar gebruikt het niet als bewijs **per kandidaat**. Een kandidaat zonder basische groep die toch als $[\mathrm{M+H}]^+$ verschijnt, verdient een lagere score.

**Experiment X3.**

- Train een eenvoudig model voor $P(A\mid s)$ op de wedstrijdtraining: een logistische regressie of LightGBM op vingerafdrukken, met als doel welke adducten een stof laat zien.
- Voeg $\log P(A\mid s)$ toe aan de score, met een gewicht dat vooraf op de TRAIN-panelen is gekozen.
- Regel zoals hierboven. Theoretisch hoort de winst vooral in klasse 2 te zitten, waar het spectrum isomeren slecht scheidt.

## 5. De enveda-180-structuren buiten de training als kandidaatlaag

**Waargenomen.** De Zenodo-uitgave van de enveda-180-campagne bevat duizenden structuren die niet in train.parquet zitten: ongeveer 800 met standaardadducten en ongeveer 2.900 met fragmentatie in de bron. Een antwoord op het forum, waarschijnlijk van de organisator, noemt het gebruik toegestaan. Eén team bouwde er een tabel van.

**Theorie: steekproeftheorie.** Stel dat de verborgen test uit dezelfde campagne komt als die uitgave. Dan is de kans dat een testmolecuul in die verzameling zit ongeveer

$$
\pi \approx \frac{|\mathcal{T}\cap\mathcal{E}_{\neg\mathrm{train}}|}{|\mathcal{T}|}
$$

De verwachte winst in de klassen 2 en 3 is $0{,}55\cdot\pi\cdot\mathrm{MRR}_{\mathrm{cond}}$. Omdat zo'n kandidaat uit een kleine, relevante verzameling komt, is de verdunning gering. Elk van de ~3.700 structuren zit dicht bij de testcampagne, in tegenstelling tot de miljoenen van PubChem.

**Experiment X1.**

- De ontwikkelpanelen komen uit openbare bibliotheken, dus offline kunnen we niet toetsen of de laag de test raakt.
- Daarom vooraf vastgelegd: (a) een labelblinde dekkingsmaat, namelijk het aandeel testmoleculen met minstens één enveda-180-structuur in hun massavenster van 30 ppm; (b) daarna een inzending met een venster van V9 + 0,55 × π̂ × 0,3 ± 0,02.
- De structuren worden zelf uit Zenodo opgehaald. Geen dataset van derden.

## 6. Ruis op het klassement en de vloek van de winnaar

**Waargenomen.** De nummers 1, 4 en 7 zijn accounts zonder geschiedenis, met 275 tot 296 inzendingen. Er bestaat een forumdraad over een lek in de zichtbare test. Een analyse van de gegevens laat zien dat de 1.213 zichtbare testspectra vrijwel kopieën zijn van enveda-180-trainingsspectra (cosinus ≥ 0,999).

**Theorie: extreme-waardestatistiek.** Elke inzending krijgt een publieke score $S = \mu + \varepsilon$, met $\varepsilon\sim\mathcal{N}(0,\sigma^2)$ de ruis van het publieke deel van ongeveer 125 moleculen. Het maximum over $N$ onafhankelijke pogingen ligt gemiddeld boven het echte niveau $\mu$:

$$
\mathbb{E}\Big[\max_{k\le N} S_k\Big] - \mu \approx \sigma\sqrt{2\ln N}
$$

Voor $N = 300$ is $\sqrt{2\ln N}\approx 3{,}4$.

Wat is een realistische $\sigma$? Varianten van dezelfde pijplijn verschillen per molecuul maar op een deel van de lijst. De ruis tussen zulke inzendingen werd door een team gemeten op ±0,002 per herhaalde run. Tussen verschillende configuraties is die eerder 0,005 tot 0,01. Dat geeft een verwachte opwaartse vertekening van

$$
0{,}005\cdot 3{,}4 \approx 0{,}017 \quad\text{tot}\quad 0{,}01\cdot 3{,}4 \approx 0{,}034
$$

Een publieke score van 0,552 na bijna 300 pogingen kan dus een werkelijk niveau van ongeveer 0,52 tot 0,535 betekenen. Dat is dicht bij de teams met een sterk track record (0,53–0,54). Het private klassement trekt die vertekening weg: de bekende "schudding".

**Gevolg voor onze keuze van de twee finale inzendingen.** Kies niet de hoogste publieke score. Kies de inzendingen waarvan het **vooraf voorspelde** venster en de publieke score overeenkomen. Wij dienen weinig in (tien tot vandaag), zodat onze vertekening klein is ($\sqrt{2\ln 10}\approx 2{,}1$ bij een kleine $\sigma$). Daarnaast moet elke stap een eigen offline-bewijs hebben. Dat maakt onze publieke scores betrouwbaarder dan die van teams met honderden pogingen.

**Experiment X6, een analyse zonder inzending.** Schat $\sigma$ uit onze eigen paren van bijna identieke inzendingen (V5/V5b, V6/V7, V8/V9). Leg daarmee per kandidaat een betrouwbaarheidsinterval vast voor de keuze van de finale inzendingen.

## Wat de top 2.000 zegt: inzet verklaart de score, expertise niet

De geautomatiseerde ronde over de top 2.000 gebruikte openbare Meta Kaggle-gegevens: 2.399 van de 2.402 leden gevonden, 1.615 CASMI-notebooks en 277 eigen datasets. Daarmee is te toetsen wat met de publieke score samenhangt. De correlaties zijn Spearman-rangcorrelaties, met correcte behandeling van gelijke waarden:

| Kenmerk van het team | Rangcorrelatie met de score | p |
|---|---:|---:|
| aantal inzendingen | **+0,29** | $4\cdot10^{-39}$ |
| hoogste Kaggle-niveau van de leden | +0,10 | $3\cdot10^{-6}$ |
| aantal gouden medailles | +0,05 | 0,02 |
| ervaring in chemie-, biologie- of spectracompetities | +0,02 | 0,37 |
| eigen MS-componenten (DreaMS, MIST, voorwaartse modellen, generatie) | +0,04 | 0,10 |

**Interpretatie.** Binnen de top 2.000 hangt de publieke score het sterkst samen met het **aantal pogingen**. Kennis van het domein en eigen MS-modellen zeggen er nauwelijks iets over.

Dat is precies wat de extreme-waardetheorie van paragraaf 6 voorspelt. Wie vaker probeert, vindt door ruis een hogere publieke score: de verwachte opwaartse vertekening groeit met $\sqrt{2\ln N}$.

De achttien teams met eigen MS-componenten scoren mediaan 0,494, tegen 0,492 voor de rest (Mann-Whitney $p = 0{,}10$). Ook dat past bij paragraaf 1: modellen die opnieuw hetzelfde spectrum lezen, voegen weinig onafhankelijke informatie toe.

**Wat dit voor onze experimenten betekent.**

1. Het private klassement zal de teams met veel pogingen relatief laten zakken.
2. Een echte sprong vraagt een **nieuwe informatiebron**, geen fijnere afstemming. Voorbeelden: klasse-3-kandidaten (T9), de enveda-180-structuren buiten de training (X1) en de adductkans (X3).
3. Kanaalcombinaties moeten eerst op onafhankelijkheid worden getoetst (X4).

## Samenvatting: wat de theorie voorspelt

| Techniek | Theorie | Voorspelling voor ons | Experiment |
|---|---|---|---|
| Meerdere kNN-kanalen | ambiguïteitsdecompositie, $\sigma^2(\rho + (1-\rho)/M)$ | alleen kanalen met andere informatie (bibliotheek, formule, prior, expansie) helpen | X4 |
| Rang 1 vergrendelen | asymmetrie van MRR, $1/(r(r+1))$ | zwakke signalen alleen in de staart; sterk signaal mag rang 1 | X5 |
| UNIQ | toewijzingsprobleem (Kuhn 1955) | kleine winst, alleen bij gedeelde nummers 1 | X2 |
| APRIOR | regel van Bayes, ionisatiepropensiteit | winst vooral in klasse 2 | X3 |
| enveda-180 buiten training | steekproeftheorie | potentieel groot als de test uit dezelfde campagne komt | X1 |
| Veel inzendingen | extreme waarden, $\sigma\sqrt{2\ln N}$ | publieke top overschat met 0,02–0,03; private schudding | X6 |

*Bronnen:* Krogh, A. & Vedelsby, J. (1995). Neural network ensembles, cross validation, and active learning. *Advances in Neural Information Processing Systems* 7, 231–238. · Kuhn, H.W. (1955). The Hungarian method for the assignment problem. *Naval Research Logistics Quarterly* 2, 83–97. · Gumbel, E.J. (1958). *Statistics of Extremes*. Columbia University Press. · Fenn, J.B. et al. (1989), zie hoofdstuk 77.
