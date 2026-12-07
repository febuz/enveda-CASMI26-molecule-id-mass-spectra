# Biosynthetische kandidaatgeneratie voor de onbekende klasse: theorie, schatting en optimale inzet

**De kern voordat we gaan rekenen**

Stel dat we de juiste structuur voor ongeveer één op vier onbekende moleculen kunnen terugmaken uit een bekende ouderstructuur. Dat is nuttige dekking, maar nog geen goede voorspelling. Als de rangschikker zo'n teruggevonden antwoord meestal laag zet, blijft de gemiddelde score klein. Meer gegenereerde structuren kunnen beide effecten versterken: we vinden meer juiste antwoorden én voegen meer concurrenten toe.

Dit hoofdstuk houdt daarom twee getallen uit elkaar: de kans dat we het antwoord terugmaken en de kwaliteit van de plaats die het daarna krijgt. De menggewichten voor het vertalen naar de wedstrijd zijn scenarioaannamen. De verborgen testverdeling is niet rechtstreeks waargenomen. De herijkte foutkans in het verdunningsmodel is bovendien een samenvatting onder aannamen, geen afzonderlijk gemeten causaal effect van een catalogusvlag.

Dit hoofdstuk behandelt de route die *catalogusblinde* identiteiten bereikbaar kan maken (toets T9, hoofdstuk 49, stap 5). Dat is de strenge deelconditie van klasse 3 waarin de ware structuur niet in de bevroren kandidatenpool voorkomt. De scaffold-holdout die elders eveneens klasse 3 heet, sluit nabije analogen uit maar bewijst geen catalogusafwezigheid; hoofdstuk 136 scheidt die definities. In de gebruikte wedstrijdproxy krijgt klasse 3 een gewicht van 55 procent; dit is geen vastgestelde fractie van de verborgen test. Zonder kandidaatdekking draagt de catalogusblinde deelconditie nul bij. We formaliseren drie dingen:

1. de kandidaatgeneratie als bereikbaarheid in een transformatiegraaf;
2. de afruil tussen dekking en verdunning, met een gesloten uitdrukking;
3. de poort E1c als Bayesiaanse beslisregel.

Daarna schatten we de parameters op onze eigen gegevens. Daaruit volgt een robuustheidsuitspraak: hoe ver mag de werkelijkheid van de test afwijken voordat de route verlies oplevert?

## 1. Het identificeerbaarheidsprobleem

Een ranglijst kan een structuur alleen goed plaatsen als die structuur in de kandidatenverzameling $\mathcal{C}$ zit. Voor een query $x$ met juiste structuur $s^\ast$ geldt

$$
\mathbb{E}\big[\mathrm{RR}(x)\big] = \Pr(s^\ast\in\mathcal{C})\cdot\mathbb{E}\big[\mathrm{RR}(x)\mid s^\ast\in\mathcal{C}\big]
$$

Definieer $\mathcal{N}=\{x:s^\ast\notin\mathcal{C}_{\mathrm{cat}}\}$ voor een **bevroren** catalogusversie. Conditioneel op $x\in\mathcal{N}$ geldt $\Pr(s^\ast\in\mathcal{C}_{\mathrm{cat}}\mid x\in\mathcal{N})=0$ en kan herschikking binnen die catalogus de score niet verhogen. Dat is de formele inhoud van stelling 1 van deze monografie voor dit deelprobleem. Een harnasklasse-3-query waarvoor de waarheid toch in de catalogus staat, kan wel door een betere rangschikker verbeteren. Generatie probeert $\mathcal{N}$ bereikbaar te maken door $\mathcal{C}$ uit te breiden met geldige structuren die nog niet in de bevroren catalogus staan.

## 2. Chemische ruimte als transformatiegraaf

Laat $\mathcal{S}$ de verzameling bekende natuurproducten zijn (COCONUT, 479.361 ouders) en $\mathcal{R}$ een verzameling biochemische maatwerkreacties. Elke reactie is als SMARTS-herschrijfregel gecodeerd:

$$
\mathcal{R} = \{\text{O-methylering},\ \text{O-demethylering},\ \text{arom. hydroxylering},\ \text{O-glucosylering},\ \text{O-sulfatering},\ \text{O-acetylering}\}
$$

Elke $r\in\mathcal{R}$ beeldt een structuur af op een eindige verzameling producten $r(s)$. Dat definieert een gerichte graaf $G = (V, E)$ met $(s\to t)\in E \iff \exists r: t\in r(s)$. De expansie van orde $k$ is de verzameling knopen binnen $k$ stappen:

$$
\mathcal{E}_1(\mathcal{S}) = \bigcup_{s\in\mathcal{S}}\ \bigcup_{r\in\mathcal{R}} r(s)\setminus\mathcal{S}, \qquad \mathcal{E}_{k}(\mathcal{S}) = \mathcal{E}_1\big(\mathcal{S}\cup\mathcal{E}_{k-1}(\mathcal{S})\big)
$$

**Regeneratie is bereikbaarheid.** Een achtergehouden natuurproduct $x\notin\mathcal{S}$ wordt teruggevonden als er een ouder $s\in\mathcal{S}$ en een reactie $r$ bestaan met $x\in r(s)$. Dat gebeurt precies als $x$ een *biosynthetische buur* heeft in de bekende verzameling. De regeneratiekans is dan

$$
\rho_1 = \Pr\big(\exists\, s\in\mathcal{S}, r\in\mathcal{R}: x\in r(s)\big) = \Pr\big(\deg^{-}_{G}(x)\ \ge 1\ \text{binnen}\ \mathcal{S}\big)
$$

Dat is de kans dat $x$ minstens één binnenkomende kant heeft vanuit $\mathcal{S}$. Natuurproducten zijn in biosynthetische families georganiseerd. Methyleringsreeksen, glycosideseries en hydroxyleringsvarianten van één skelet komen veel voor. Daarom is de graaf sterk geclusterd en is $\rho_1$ voor "centrale" natuurproducten hoog.

**Schatting.** De 324 NP-ontwikkelidentiteiten werden uit $\mathcal{S}$ gehaald en uit de verzameling "al bekend, verwerp" (fase 1, AUDIT). Daarna werden er 79 teruggevonden. De Wilson-schatter geeft

$$
\hat{\rho}_1 = \frac{79}{324} = 0{,}244, \qquad \mathrm{CI}_{95\%}^{\mathrm{Wilson}} = \left[\frac{\hat\rho + \frac{z^2}{2n} \mp z\sqrt{\frac{\hat\rho(1-\hat\rho)}{n} + \frac{z^2}{4n^2}}}{1+\frac{z^2}{n}}\right] = [0{,}200;\ 0{,}293]
$$

Per reactie, waarbij één identiteit via meerdere reacties terug kan komen: O-demethylering 31, O-methylering 26, aromatische hydroxylering 19, O-acetylering 15, O-glucosylering 13. De volgorde past bij de biosynthese. Methyltransferasen en cytochroom-P450-hydroxylasen behoren tot de meest gebruikte maatwerkenzymen in de natuurproductchemie.

![Figuur 83.1. Links: regeneratie per reactie met Wilson-betrouwbaarheidsintervallen (n = 324). Rechts: het verdunningsmodel; de verwachte bijdrage van een teruggevonden waarheid daalt met het aantal concurrerende kandidaten N, voor verschillende waarden van q. Het gemeten punt bepaalt q̂ ≈ 0,0046.](figuren/phd81_regeneratie_verdunning.png)

## 3. Het verdunningsmodel

Expansie voegt ook **valse** kandidaten toe. Neem aan dat de waarheid in de lijst staat, en dat er $N$ concurrenten zijn die elk onafhankelijk met kans $q$ boven de waarheid uitkomen. De rang is dan $R = 1 + X$ met $X\sim\mathrm{Bin}(N, q)$. Zonder afkapping geldt de gesloten vorm

$$
\mathbb{E}\!\left[\frac{1}{R}\right] = \sum_{j=0}^{N}\binom{N}{j}\frac{q^{j}(1-q)^{N-j}}{j+1} = \frac{1}{(N+1)q}\sum_{j=0}^{N}\binom{N+1}{j+1}q^{j+1}(1-q)^{N-j} = \frac{1-(1-q)^{N+1}}{(N+1)\,q}
$$

De middelste stap gebruikt $\binom{N}{j}\frac{1}{j+1} = \frac{1}{N+1}\binom{N+1}{j+1}$, en de som is $1 - (1-q)^{N+1}$ (binomium zonder de term $j' = 0$).

Voor MRR@25 komt er een afkapping bij: $M(N, q) = \sum_{j=0}^{24}\binom{N}{j}q^j(1-q)^{N-j}/(j+1)$.

**Schatting van $q$.** In fase 2 was de gemiddelde reciproque rang van de *teruggevonden* waarheden ongeveer $0{,}128/0{,}237\approx 0{,}54$, bij ongeveer 300 concurrenten (catalogus en expansie samen). Los $M(300, q) = 0{,}54$ op:

$$
\hat{q}\approx 0{,}0046
$$

Een willekeurige extra kandidaat verslaat de waarheid dus in ongeveer één op de 216 gevallen. Dat is de maat voor de onderscheidingskracht van de rangschikker tussen de echte stof en biosynthetische familieleden, die vaak isomeren zijn.

*(Correctie 23-11, productietrouwe herijking: de waarde $0{,}128$ en daarmee $M_3 \approx 0{,}54$ en $\hat{q}\approx 0{,}0046$ kwamen uit het oorspronkelijke T9-paneel waarin een teruggevonden waarheid haar eigen catalogusdocumentatie en COCONUT-vlag behield; zie hoofdstuk 49 en 97. Onder de productietrouwe behandeling — gegenereerde kandidaten krijgen geen COCONUT-vlag en $\mathrm{pop}(\text{ouder})-1$ — is de klasse-3-MRR $0{,}037$ bij $\hat\rho_1 = 0{,}244$, dus $M_{3,\mathrm{corr}} \approx 0{,}152$ tot $0{,}17$. Oplossen van $M(300, q) = 0{,}152$ geeft $\hat{q}_{\mathrm{corr}} \approx 0{,}0219$ — ongeveer één op de 46 concurrenten verslaat de waarheid, bijna vijf keer zo vaak als in het ongecorrigeerde paneel. De verhouding $M(300, \hat{q}_{\mathrm{corr}})/M(1000, \hat{q}_{\mathrm{corr}}) \approx 0{,}152/0{,}036 \approx 4{,}2$ (met de afkapping op rang 25 uit de definitie van $M$) wordt daarmee nog ongunstiger voor een ongeleide tweede stap. Een eerdere versie gaf hier 3,3; dat is de verhouding van de vorm zonder afkapping, $\mathbb{E}[1/R]$, die bij $N = 1000$ en $\hat q_{\mathrm{corr}}$ het gewicht van rangen boven 25 meetelt (nagerekend 02-12).)*

*(Correctie 24-11: de kenmerken rk en fusion droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De conclusies blijven staan, maar het gaat om hergebruikte DEV-panelen zonder onafhankelijke bevestiging. Daarnaast geldt het voorbehoud van Codex (bus #257): de verhouding "bijna vijf keer" (≈ 4,7×) tussen $\hat q_{\mathrm{corr}}$ en $\hat q$ is een verschil tussen twee paneelbehandelingen, geen gemeten causaal effect van één kenmerk. Bovendien is $M(N,q)$ de onafgekapte verwachte reciproque rang, niet MRR@25. Bron: AUDIT, "HX-00 result"; bus #257 en #282.)*

**Gevolg voor een tweede expansiestap.** Een tweede stap vergroot de dekking: $\rho_2\ge\rho_1$. Ze vermenigvuldigt ook de kandidaten met de vertakkingsfactor $b\approx 5{,}8$ producten per ouder. Met $N\approx 1000$ geeft het model $M(1000, \hat q)\approx 0{,}21$, minder dan de helft van 0,54. Een tweede stap loont daarom alleen als

$$
\frac{\rho_2}{\rho_1} > \frac{M(N_1,\hat q)}{M(N_2,\hat q)} \approx \frac{0{,}54}{0{,}214}\approx 2{,}5
$$

De dekking moet dan bijna drievoudig worden. Dat is onwaarschijnlijk: de tweede stap voegt vooral verre familieleden toe. Daarom is een **geleide** tweede stap nodig, die alleen kandidaten met een hoge voorafkans toevoegt (paragraaf 7).

## 4. De afweging tussen dekking en verdunning

Neem de klassenaandelen $\alpha = (\alpha_1, \alpha_2, \alpha_3) = (0{,}25;\ 0{,}20;\ 0{,}55)$. Voegen we $K$ expansiekandidaten toe, dan is de verwachte verandering van de publieke score

$$
\Delta(K) = \underbrace{\alpha_3\,\rho(K)\,M(N_3 + K, q_3)}_{\text{winst in klasse 3}} \;-\; \sum_{c\in\{1,2\}}\alpha_c\Big[M(N_c, q_c) - M(N_c + K, q_c)\Big]
$$

De eerste term is de nieuwe dekking maal de kwaliteit van de rangschikking binnen die dekking. De tweede term is de verdunning van klassen die al bereikbaar waren. De optimale $K$ volgt uit $\partial\Delta/\partial K = 0$:

$$
\alpha_3\Big[\rho'(K)\,M + \rho(K)\,\partial_N M\Big] = \sum_{c}\alpha_c\,\big|\partial_N M(N_c+K, q_c)\big|
$$

Expansie is zinvol zolang de marginale dekking per toegevoegde kandidaat de marginale verdunning in de andere klassen overtreft.

**Gemeten waarden.** Met $K\approx 245$ per molecuul was de verdunning $\Delta m_1 = -0{,}014$ en $\Delta m_2 = -0{,}001$. De winst in klasse 3 was $\mathrm{MRR}_{\mathrm{nieuw}} = 0{,}128$. Klasse 2 lijdt nauwelijks: daar staat de waarheid al met een sterk rangschikkersignaal in de lijst, en $q_2$ is klein. Klasse 1 verliest iets meer, omdat een deel van de bibliotheektreffers een expansiefamilielid met een gelijkend spectrum naast zich krijgt.

## 5. De poort E1c als Bayesiaanse beslissing

Voor één query $x$ is de verwachte winst van expansie

$$
g(x) = P(c_3\mid x)\,\rho\,M_3 - P(c_1\mid x)\,\delta_1 - P(c_2\mid x)\,\delta_2
$$

Daarin is $\delta_c$ het verwachte verdunningsverlies voor een query van klasse $c$. Voeg de expansie toe als $g(x) > 0$. Omdat $\delta_2\approx 0$ en $P(c_3\mid x)\approx 1 - P(c_1\mid x) - P(c_2\mid x)$, is dat bij benadering

$$
P(c_1\mid x) < \tau^\ast = \frac{\rho M_3}{\rho M_3 + \delta_1}\cdot\big(1 - P(c_2\mid x)\big)
$$

Een sterke bibliotheektreffer is een monotone aanwijzing voor $P(c_1\mid x)$. Een drempel op $d_{\max}$ (E1c: 0,5) is daarom een benadering van deze optimale regel. De meting volgt de theorie: E1c (+0,068) is iets beter dan E1 (+0,066), omdat het verdunningsverlies in klasse 1 halveert (−0,007 tegen −0,014). Het verschil is klein, omdat $\delta_1$ al klein was.

## 6. Robuustheid: wanneer wordt de route nadelig?

De grootste onzekerheid is de **overdracht**. Is de nieuwe klasse van de test even dicht bij COCONUT als natuurproducten uit openbare bibliotheken? Die zijn naar bekende families scheefgetrokken. Noem de onbekende regeneratiekans op de test $\rho_{\mathrm{test}}$. Uit paragraaf 4 volgt

$$
\Delta\widehat{\mathrm{LB}}(\rho_{\mathrm{test}}) \approx 0{,}55\cdot\rho_{\mathrm{test}}\cdot 0{,}54 - \underbrace{(0{,}25\cdot 0{,}014 + 0{,}20\cdot 0{,}001)}_{0{,}0037}
$$

Het omslagpunt is

$$
\rho_{\mathrm{test}}^{\ast} = \frac{0{,}0037}{0{,}55\cdot 0{,}54}\approx 0{,}012
$$

**Onder de oorspronkelijke, ongecorrigeerde parameterisering is de expansie in dit model netto positief zolang op de test meer dan ongeveer 1,2% van de nieuwe moleculen terug te vinden is.** Op het ontwikkeldeel was dat 24,4%, twintig keer zoveel. Zelfs bij een tienvoudig slechtere overdracht ($\rho_{\mathrm{test}} = 0{,}024$) blijft er een kleine winst ($\approx +0{,}003$). Bij de helft ($\rho_{\mathrm{test}} = 0{,}12$) is de winst $\approx +0{,}032$. Dit is de wiskundige reden waarom T9 als inzending vooraf is vastgelegd, ondanks de onzekere overdracht. Deze risicoschatting geldt alleen onder de genoemde aannamen en gebruikt de oorspronkelijke parameterisering; de productietrouwe herijking hieronder verandert het omslagpunt.

### 6b. De toets op het klassement (V10, 22 november)

De expansie werd als V10 ingediend (T9-E1: expansie, ouderprior en eigen prior, zonder poort). Het **publieke klassement gaf 0,334**, tegen 0,313 voor dezelfde configuratie zonder expansie (V9). Het vooraf vastgelegde venster was $0{,}303 + 0{,}066 \pm 0{,}02 = [0{,}349;\ 0{,}389]$ en is aan de onderkant **gemist**. De openbare scoreverandering is positief. Zij identificeert de overdracht niet afzonderlijk: regeneratie, conditionele rangschikking en groepsmix zijn niet los waargenomen. Met de formule uit paragraaf 6 kunnen we onder de gekozen aannamen een geïmpliceerde regeneratiekans berekenen:

$$
\hat{\rho}_{\mathrm{test}} = \frac{\Delta\mathrm{LB} + 0{,}0037}{0{,}55\cdot 0{,}54} = \frac{0{,}021 + 0{,}0037}{0{,}297}\approx 0{,}083
$$

Onder de oorspronkelijke parameterisering is dit ongeveer een derde van $\hat\rho_{\mathrm{DEV}} = 0{,}244$ en groter dan het berekende omslagpunt van 0,012. Het is een **uit de totaalscore teruggerekende scenario-parameter**, geen gemeten regeneratiefractie op de verborgen test. De conclusie dat testnatuurproducten verder van COCONUT liggen, of dat één op twaalf een directe buur heeft, volgt hier niet zonder de aanvullende aannamen over conditionele rangschikking en klassengewichten. De productietrouwe herijking hieronder laat zien waarom dezelfde totaalscore ook bij een andere overdracht past.

*(Correctie 23-11, herijking met gecorrigeerd paneel: met het productietrouwe $M_{3,\mathrm{corr}} \approx 0{,}152$ uit paragraaf 3 verschuift het omslagpunt naar $\rho_{\mathrm{test,corr}}^\ast = 0{,}0037/(0{,}55\cdot 0{,}152)\approx 0{,}044$ (4,4%), en geeft terugrekenen uit $\Delta\mathrm{LB} = +0{,}021$ een geïmpliceerde $\hat{\rho}_{\mathrm{test,corr}} = (0{,}021+0{,}0037)/(0{,}55\cdot 0{,}152)\approx 0{,}296$ — binnen de klassementsruis verenigbaar met $\hat\rho_{\mathrm{DEV}} = 0{,}244$. De eerdere interpretatie als een factor drie minder overdracht is daarmee niet uniek. De productietrouwe herijking maakt een andere verklaring verenigbaar met dezelfde openbare score. De lage conditionele rangschikking verdient vervolgonderzoek. Deze terugrekening bewijst niet dat de catalogusvlag het volledige verlies veroorzaakt; daarvoor is een gecontroleerde gepaarde ingreep nodig.)*

*(Correctie 24-11: de kenmerken rk en fusion droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De conclusies blijven staan, maar het gaat om hergebruikte DEV-panelen zonder onafhankelijke bevestiging. Bron: bus #282.)*

**Wat dit voor de volgende stap betekent.** In het oorspronkelijke scenario is kandidaatdekking de gevoeligste parameter. Bij de *aangenomen* waarden $\rho_{\mathrm{test}} = 0{,}083$, klassegewicht 0,55 en conditionele rangkwaliteit 0,54 correspondeert elk procentpunt extra dekking rekenkundig met ongeveer $0{,}55\cdot 0{,}54\cdot 0{,}01\approx +0{,}003$. Dit is geen op de verborgen test gemeten marginale winst. Twee onderzoekslijnen proberen de dekking te vergroten:

- meer ouders, uit LOTUS en NPAtlas (zelf herbouwd);
- een geleide tweede stap.

Beide moeten de verdunning onder controle houden (paragraaf 3). Daarom staan ze vooraf vastgelegd als toets X8, met eerst een regeneratietoets op het ontwikkeldeel.

**Uitkomst van X8 (meer ouders).** We bouwden zelf 178.594 extra ouders uit LOTUS en NPAtlas. Daarna herhaalden we de regeneratietoets, met de 324 ontwikkelidentiteiten uit álle bronnen weggelaten. In dezelfde run werd ook de basislijn met alleen COCONUT gemeten.

| | alleen COCONUT | COCONUT + LOTUS/NPAtlas |
|---|---|---|
| teruggevonden identiteiten | 81/324 = 0,250 | 81/324 = 0,250 |
| mediane vensterdruk (±30 ppm) | 221,5 | 225 |

De vooraf vastgelegde regel vroeg om $\Delta\rho \ge +0{,}03$. De gemeten $\Delta\rho$ is precies 0 op het gebruikte ontwikkelpanel, dus **X8 is onder dit protocol verworpen**. Dit past bij de overlap tussen COCONUT en LOTUS. De meting toont niet hoe vaak extra ouders op één transformatieslag van een verborgen testnatuurproduct liggen; die identiteiten zijn onbekend.

Op dit ontwikkelpanel bleef ongeveer 75% van de achtergehouden identiteiten buiten bereik van één van de zes geteste stappen uit de beschikbare ouders. Meer LOTUS-ouders verbeterden dit panel niet. Vervolgonderzoek kan meer stappen of andere reactieregels toetsen; voor de verborgen test is uit deze uitslag geen dekking af te leiden.

Voor een tweede stap geeft het verdunningsmodel een harde ondergrens. Bij $N \approx 225$ en $\hat q = 0{,}0046$ geldt $E[1/R] \approx 0{,}62$. Verdubbelt $N$ zonder strafterm, dan zakt dat naar ongeveer $0{,}42$. De dekking moet dan met een factor van ongeveer $1{,}5$ stijgen om quitte te spelen. Een tweede stap komt daarom alleen in aanmerking met een eigen strafterm in de prior ($\mathrm{pop}-2\delta$). Bovendien moet hij op panelen getoetst worden en niet alleen op regeneratie.

## 7. Plaats in de literatuur en de volgende stap

Regelgebaseerde voorspelling van metabolieten en biotransformaties heeft een lange geschiedenis:

- BioTransformer voorspelt menselijke en microbiële metabolisme- en biotransformatieproducten met reactieregels en machine learning (Djoumbou-Feunang e.a., 2019).
- De MINE-databases breiden metabolische databases uit met producten van enzympromiscuïteit, uitdrukkelijk om onbekenden in ongerichte metabolomics te kunnen benoemen (Jeffryes e.a., 2015).
- De ouderverzamelingen komen uit open natuurproductdatabases: COCONUT (Sorokina e.a., 2021) en LOTUS (Rutz e.a., 2022).

Wat dit hoofdstuk toevoegt, zijn drie onderdelen voor deze toepassing:

1. een vooraf vastgelegde **regeneratietoets** met een echte "nieuwe" conditie, waarbij de waarheid uit de catalogus is gehaald;
2. een **gesloten verdunningsmodel** waarmee de parameter $q$ uit één meting te schatten is;
3. een **beslisregel** per query, met de bijbehorende robuustheidsgrens.

**Volgende stap: een geleide tweede stap met reactievoorafkansen.**

- Laat $P(r)$ de relatieve frequentie van reactie $r$ zijn onder de teruggevonden identiteiten. Geef elk product $t = r_2(r_1(s))$ een gewicht $P(r_1)P(r_2)\cdot\mathrm{pop}(s)$.
- Neem alleen de producten met de hoogste gewichten op, zodat $N$ beperkt blijft terwijl $\rho$ stijgt.
- Volgens paragraaf 3 is dat de enige manier waarop een tweede stap kan lonen. Dit is als vervolgtoets vastgelegd.

*Bronnen:*

- Djoumbou-Feunang, Y. et al. (2019). BioTransformer: a comprehensive computational tool for small molecule metabolism prediction and metabolite identification. *Journal of Cheminformatics* 11, 2.
- Jeffryes, J.G. et al. (2015). MINEs: open access databases of computationally predicted enzyme promiscuity products for untargeted metabolomics. *Journal of Cheminformatics* 7, 44.
- Sorokina, M. et al. (2021). COCONUT online: Collection of Open Natural Products database. *Journal of Cheminformatics* 13, 2.
- Rutz, A. et al. (2022). The LOTUS initiative for open knowledge management in natural products research. *eLife* 11, e70780.
- Wilson, E.B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association* 22, 209–212.
