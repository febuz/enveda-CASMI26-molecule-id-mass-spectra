# Statistiek van het klassement: de vloek van de winnaar, adaptieve overfitting en de keuze van de finale inzendingen

Het publieke klassement is een meetinstrument met ruis. Het wordt bovendien gebruikt door duizenden deelnemers die er hun keuzes op afstemmen. Dit hoofdstuk modelleert beide effecten formeel. We toetsen dat model aan de top 2.000 en aan onze eigen kalibratiepunten. Daaruit leiden we een beslisregel af voor de twee inzendingen die op het private klassement tellen.

## 1. Het meetmodel

Neem een inzending $i$ met werkelijk vermogen $\mu_i$: de verwachte MRR@25 op de volledige verborgen test. Haar publieke score is een gemiddelde over $n\approx 125$ moleculen:

$$
S_i = \frac{1}{n}\sum_{m=1}^{n}\mathrm{rr}_{i,m} = \mu_i + \varepsilon_i, \qquad \operatorname{Var}(\varepsilon_i) = \frac{\sigma_{\mathrm{rr}}^2}{n}
$$

De reciproque rang van één molecuul is 0, 1 of een breuk daartussen. Met een standaardafwijking van $\sigma_{\mathrm{rr}}\approx 0{,}4$ is de absolute meetfout

$$
\mathrm{SE}(S_i)\approx\frac{0{,}4}{\sqrt{125}}\approx 0{,}036
$$

Dat is groot. Voor het **verschil** tussen twee verwante inzendingen is de fout veel kleiner, omdat de meeste moleculen hetzelfde antwoord krijgen:

$$
\operatorname{Var}(S_a - S_b) = \frac{1}{n}\operatorname{Var}(\mathrm{rr}_a - \mathrm{rr}_b) = \frac{f\,\overline{\Delta^2}}{n}
$$

Hier is $f$ het aandeel moleculen waarop de lijsten verschillen, en $\overline{\Delta^2}$ het gemiddelde kwadratische verschil daar. Twee configuraties die op 20% van de moleculen verschillen, met $|\Delta\mathrm{rr}|\approx 0{,}3$, hebben

$$
\mathrm{SE}(\Delta)\approx\sqrt{0{,}2\cdot 0{,}09/125}\approx 0{,}012
$$

**Empirische controle.** Onze zes vooraf vastgelegde voorspellingen (productie, V4, V6, V7, V8, V9) wijken gemiddeld $-0{,}001$ af van de publieke score, met standaardafwijking $0{,}011$. Dat komt overeen met $\mathrm{SE}(\Delta)$ hierboven. Onze vertaling van de toetsopzet naar het klassement is dus zuiver, en de spreiding wordt gedomineerd door ruis op het klassement.

![Figuur 84.1. Links: de verwachte opwaartse vertekening van de beste van N pogingen, in eenheden van σ, met de exacte integraal en de asymptotiek √(2 ln N). Midden: in de top 2.000 stijgen het gemiddelde en vooral het 90e percentiel van de publieke score met het aantal inzendingen. Rechts: onze vooraf vastgelegde voorspellingen tegen de publieke score (grijs: ±0,02).](figuren/phd82_klassement_statistiek.png)

## 2. De vloek van de winnaar

Een team dat $N$ varianten probeert en de beste houdt, rapporteert $\max_k S_k$. Ook als alle varianten even goed zijn ($\mu_k = \mu$), ligt dat maximum boven $\mu$. Voor onafhankelijke normale fouten is de verwachte vertekening

$$
\mathbb{E}\Big[\max_{k\le N}S_k\Big] - \mu = \sigma\, e(N), \qquad e(N) = \int_{-\infty}^{\infty} x\,N\,\varphi(x)\,\Phi(x)^{N-1}\,dx
$$

met de asymptotiek van Fisher, Tippett en Gumbel: $e(N)\sim\sqrt{2\ln N}$. Exact geldt $e(10)\approx 1{,}54$, $e(100)\approx 2{,}51$ en $e(300)\approx 2{,}87$.

Varianten van dezelfde pijplijn zijn niet onafhankelijk. De relevante $\sigma$ is dan de fout op het *verschil* tussen varianten: $0{,}005$ tot $0{,}012$ volgens paragraaf 1. Voor de nummer 1 van het klassement (≈ 300 inzendingen) is de verwachte vertekening dus

$$
\sigma\,e(300)\in[0{,}005\cdot 2{,}87;\ 0{,}012\cdot 2{,}87] = [0{,}014;\ 0{,}034]
$$

Een publieke 0,552 komt dan overeen met een werkelijk niveau van ongeveer 0,52 tot 0,54.

Thaler beschreef dit verschijnsel voor veilingen als *the winner's curse* (1988). Het werd al eerder herkend bij het bieden op olievelden (Capen, Clapp en Campbell, 1971). Het is dezelfde wiskunde: het maximum van ruisende schattingen is een opwaarts vertekende schatter.

## 3. Adaptieve overfitting

De vloek van de winnaar gaat uit van een vaste set varianten. In werkelijkheid kiezen teams hun **volgende** variant op basis van de vorige publieke score. Daarmee wordt het publieke deel van de test een adaptief gebruikte validatieset. Dwork en collega's (2015) lieten zien dat de geldigheid van zo'n *holdout* afneemt met het aantal adaptieve vragen. Elke keuze die op de publieke score is gebaseerd, lekt informatie over juist die ~125 moleculen. Blum en Hardt (2015) stelden voor klassementen het *Ladder*-mechanisme voor. Dat meldt alleen een nieuwe score als die een vaste drempel boven de vorige beste uitkomt, en begrenst zo het lek.

**Bewijs uit de top 2.000.** Twee observaties zijn precies wat dit model voorspelt.

| Inzendingen per team | Teams | Gemiddelde score | 90e percentiel |
|---|---:|---:|---:|
| 1–4 | 231 | 0,488 | 0,495 |
| 5–19 | 541 | 0,489 | 0,495 |
| 20–49 | 568 | 0,490 | 0,495 |
| 50–99 | 372 | 0,492 | 0,498 |
| 100–199 | 242 | 0,495 | 0,502 |
| 200–399 | 46 | 0,500 | 0,517 |

1. De score stijgt monotoon met het aantal pogingen (Spearman +0,29). Vakkennis (+0,02) en eigen MS-componenten (+0,04) dragen niet significant bij (hoofdstuk 80).
2. Het 90e percentiel stijgt veel sterker dan het gemiddelde: +0,022 tegen +0,012. Dat is de signatuur van een maximum over pogingen, niet van systematisch betere methoden.

## 4. Krimpschatting voor het werkelijke niveau

Hoe goed is een team werkelijk, gegeven publieke score $S_i$ na $N_i$ pogingen? Combineer de selectiecorrectie met empirische Bayes (Robbins, 1956; James en Stein, 1961; Efron en Morris, 1975):

$$
\hat{\mu}_i = \bar{m} + (1-B)\,\big(S_i - \sigma\,e(N_i) - \bar{m}\big), \qquad B = \frac{\sigma^2}{\sigma^2 + \tau^2}
$$

Hier is $\bar{m}$ het populatiegemiddelde en $\tau^2$ de werkelijke spreiding tussen teams. Hoe meer pogingen en hoe groter de ruis ten opzichte van de echte spreiding, hoe sterker de publieke score terug moet naar het gemiddelde.

**Wat dit voor ons betekent.** Onze inzendingen zijn **vooraf vastgelegd**. De variant lag vast vóór de publieke score bekend was, dus er is geen selectie over pogingen: $e(N_i)$ vervalt. Onze publieke scores zijn daardoor zuivere schatters van ons werkelijke niveau. Bij teams met honderden pogingen moet je er 0,01 à 0,03 van aftrekken. De vooraf vastgelegde werkwijze is dus niet alleen wetenschappelijk eerlijker. Ze is ook een **voordeel bij de verschuiving** van publiek naar privé.

## 5. De keuze van de twee finale inzendingen

Kaggle telt van de twee gekozen inzendingen de beste **private** score. We maximaliseren dus $\mathbb{E}[\max(P_1, P_2)]$. Voor bivariaat normale $P_1, P_2$ met verwachtingen $\mu_1,\mu_2$, standaardafwijkingen $\sigma_1,\sigma_2$ en correlatie $r$ gaf Clark (1961) de exacte uitdrukking:

$$
\mathbb{E}[\max(P_1,P_2)] = \mu_1\,\Phi\!\left(\frac{\delta}{\theta}\right) + \mu_2\,\Phi\!\left(-\frac{\delta}{\theta}\right) + \theta\,\varphi\!\left(\frac{\delta}{\theta}\right), \qquad \delta = \mu_1-\mu_2,\quad \theta = \sqrt{\sigma_1^2+\sigma_2^2-2r\sigma_1\sigma_2}
$$

De laatste term, $\theta\,\varphi(\delta/\theta)$, is de **winst van diversificatie**. Die is maximaal als de twee inzendingen weinig gecorreleerd zijn ($r$ klein) en een vergelijkbaar verwacht niveau hebben ($\delta$ klein). Twee bijna identieke inzendingen ($r\to 1$) leveren niets extra op.

**Rekenvoorbeeld.** Een expansie-inzending met $\mu_1 = 0{,}34$ en een onzekere overdracht ($\sigma_1 = 0{,}03$), naast V9 met $\mu_2 = 0{,}313$ en $\sigma_2 = 0{,}01$, bij $r = 0{,}6$:

$$
\theta = 0{,}0253,\quad \frac{\delta}{\theta} = 1{,}07 \;\Rightarrow\; \mathbb{E}[\max] = 0{,}34\cdot 0{,}857 + 0{,}313\cdot 0{,}143 + 0{,}0253\cdot 0{,}226 \approx 0{,}342
$$

Dat is 0,002 boven $\mu_1$. Het is klein, maar positief, en het beschermt tegen het scenario waarin de overdracht tegenvalt.

**Beslisregel, vooraf vastgelegd voor het einde van de competitie.**

1. Rangschik de kandidaten op $\hat\mu$: de vooraf vastgelegde voorspelling, verfijnd met de publieke score via empirische Bayes, zonder selectiecorrectie voor onze eigen vooraf vastgelegde inzendingen.
2. Kies als eerste de hoogste $\hat\mu$.
3. Kies als tweede de kandidaat die $\mathbb{E}[\max]$ maximaliseert. Dat is meestal de beste **structureel andere** kandidaat, bijvoorbeeld met en zonder expansie, of met en zonder PubChem-kanaal.

*Bronnen:*

- Blum, A. & Hardt, M. (2015). The Ladder: a reliable leaderboard for machine learning competitions. *Proceedings of the 32nd International Conference on Machine Learning*.
- Capen, E.C., Clapp, R.V. & Campbell, W.M. (1971). Competitive bidding in high-risk situations. *Journal of Petroleum Technology* 23, 641–653.
- Clark, C.E. (1961). The greatest of a finite set of random variables. *Operations Research* 9, 145–162.
- Dwork, C. et al. (2015). The reusable holdout: preserving validity in adaptive data analysis. *Science* 349, 636–638.
- Efron, B. & Morris, C. (1975). Data analysis using Stein's estimator and its generalizations. *Journal of the American Statistical Association* 70, 311–319.
- Fisher, R.A. & Tippett, L.H.C. (1928). Limiting forms of the frequency distribution of the largest or smallest member of a sample. *Mathematical Proceedings of the Cambridge Philosophical Society* 24, 180–190.
- James, W. & Stein, C. (1961). Estimation with quadratic loss. *Proceedings of the Fourth Berkeley Symposium on Mathematical Statistics and Probability* 1, 361–379.
- Robbins, H. (1956). An empirical Bayes approach to statistics. *Proceedings of the Third Berkeley Symposium on Mathematical Statistics and Probability* 1, 157–163.
- Thaler, R.H. (1988). Anomalies: the winner's curse. *Journal of Economic Perspectives* 2(1), 191–202. (Thaler: Nobelprijs Economie 2017.)
