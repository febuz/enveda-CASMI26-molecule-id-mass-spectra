# Wiskundige grondslagen: matrixalgebra van spectrum tot rangschikking

Dit hoofdstuk legt de wiskunde onder de hele pijplijn vast in één notatie. Elke stap van het systeem is een bewerking op vectoren en matrices. Wie die bewerkingen kent, ziet ook waarom sommige stappen stapelen en andere niet. We bouwen de matrixalgebra op vanaf de definities, zodat het hoofdstuk zonder voorkennis te volgen is.

## Notatie en de basisbewerkingen

Een **vector** is een kolom van getallen. Een **matrix** is een rechthoekig schema van getallen met $m$ rijen en $n$ kolommen. Vectoren schrijven we vet en klein ($\mathbf{x}$), matrices vet en groot ($\mathbf{A}$):

$$
\mathbf{x} = \begin{pmatrix} x_1 \\ x_2 \\ \vdots \\ x_n \end{pmatrix} \in \mathbb{R}^{n}, \qquad
\mathbf{A} = \begin{pmatrix} a_{11} & a_{12} & \cdots & a_{1n} \\ a_{21} & a_{22} & \cdots & a_{2n} \\ \vdots & & \ddots & \vdots \\ a_{m1} & a_{m2} & \cdots & a_{mn} \end{pmatrix} \in \mathbb{R}^{m\times n}
$$

**Transponeren** verwisselt rijen en kolommen: $(\mathbf{A}^\top)_{ij} = a_{ji}$. Een kolomvector wordt zo een rijvector $\mathbf{x}^\top$.

**Het matrix-vectorproduct** $\mathbf{y} = \mathbf{A}\mathbf{x}$ is de kern van bijna alles hieronder. Elke uitkomst is een gewogen som van de invoer:

$$
y_i = \sum_{j=1}^{n} a_{ij}\, x_j, \qquad i = 1,\dots,m
$$

Je kunt $\mathbf{A}\mathbf{x}$ op twee manieren lezen. Per rij is $y_i$ het inproduct van rij $i$ met $\mathbf{x}$, een "detector" die meet hoeveel $\mathbf{x}$ op die rij lijkt. Per kolom is $\mathbf{y}$ een mengsel van de kolommen van $\mathbf{A}$, met de $x_j$ als mengverhoudingen.

**Het matrixproduct** $\mathbf{C} = \mathbf{A}\mathbf{B}$ voert twee lineaire stappen na elkaar uit: $c_{ik} = \sum_j a_{ij} b_{jk}$. De volgorde telt: in het algemeen is $\mathbf{A}\mathbf{B} \neq \mathbf{B}\mathbf{A}$. Dat is de eerste wiskundige reden waarom de volgorde van bewerkingen in een pijplijn ertoe doet (hoofdstuk 54).

**Het inproduct en de norm.** Het inproduct van twee vectoren is $\mathbf{x}^\top\mathbf{y} = \sum_j x_j y_j$. De lengte, of euclidische norm, is $\lVert\mathbf{x}\rVert_2 = \sqrt{\mathbf{x}^\top\mathbf{x}}$. De 1-norm is $\lVert\mathbf{x}\rVert_1 = \sum_j |x_j|$.

**Het uitproduct** $\mathbf{x}\mathbf{y}^\top$ is een matrix van rang 1 met elementen $x_i y_j$. Het verschijnt hieronder bij covariantie, bij aandacht in transformers en bij dichtheidsmatrices in de quantummechanica.

**Het Kronecker- of tensorproduct** $\mathbf{A}\otimes\mathbf{B}$ vervangt elk element $a_{ij}$ door het blok $a_{ij}\mathbf{B}$:

$$
\begin{pmatrix} a & b \\ c & d \end{pmatrix} \otimes \mathbf{B} = \begin{pmatrix} a\mathbf{B} & b\mathbf{B} \\ c\mathbf{B} & d\mathbf{B} \end{pmatrix}
$$

Het tensorproduct beschrijft samengestelde systemen. Twee energieniveaus naast elkaar, of twee qubits, leven in de tensorproductruimte. Hoofdstuk 75 bouwt verstrengeling hierop.

## Een spectrum als vector: de binmatrix

Een gemeten MS/MS-spectrum is een lijst van pieken $\{(m_k, I_k)\}_{k=1}^{K}$, met $m_k$ de massa-over-ladingverhouding in dalton en $I_k$ de intensiteit. Voor rekenwerk maken we er een vector van met vaste lengte. Kies een binbreedte $\Delta$ (de "zoom", hoofdstuk 58) en een bereik $[0, m_{\max})$. Er zijn dan $n = m_{\max}/\Delta$ bins, en de **binmatrix** $\mathbf{B}\in\{0,1\}^{n\times K}$ wijst elke piek toe aan één bin:

$$
B_{jk} = \begin{cases} 1 & \text{als } \lfloor m_k/\Delta \rfloor = j \\ 0 & \text{anders} \end{cases}
\qquad\Longrightarrow\qquad
\mathbf{x} = \mathbf{B}\,\mathbf{I}, \quad x_j = \sum_{k:\,\lfloor m_k/\Delta\rfloor = j} I_k
$$

Een klein voorbeeld met drie pieken op 91,05, 91,08 en 119,05 Da en $\Delta = 0{,}1$ Da laat zien wat binnen gebeurt. De eerste twee pieken vallen in dezelfde bin en worden opgeteld:

$$
\mathbf{B}\mathbf{I} = \begin{pmatrix} 1 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix}\begin{pmatrix} 0{,}6 \\ 0{,}3 \\ 1{,}0 \end{pmatrix} = \begin{pmatrix} 0{,}9 \\ 1{,}0 \end{pmatrix}
$$

Hier zit de afruil van de zoom. Een brede bin telt pieken op die chemisch verschillend zijn (verlies van resolutie). Een smalle bin splitst één piek over twee bins zodra de massafout groter is dan $\Delta/2$ (verlies van robuustheid). De matrix $\mathbf{B}$ heeft rang hoogstens $\min(n, K)$. Als twee pieken in één bin vallen, is $\mathbf{B}$ niet injectief: de oorspronkelijke pieken zijn niet terug te halen. Binnen is dus een projectie die informatie weggooit. Daarom werken de fijnste modellen (de transformer) direct op de piekenlijst met een continue massacodering, zie verderop.

![Figuur 74.1. De binmatrix B in de praktijk: vier binbreedtes op hetzelfde stuk spectrum.](figuren/spec08_zoom.png)

**Intensiteitstransformatie.** Vóór het vergelijken nemen we vaak een macht $x_j \mapsto x_j^{p}$ met $p\in(0,1]$, bijvoorbeeld $p = 0{,}5$. Dat drukt de basispiek in, zodat kleine, structuurrijke fragmenten meetellen. In matrixtaal is dat een elementgewijze, niet-lineaire bewerking. Die komt dus *buiten* de lineaire algebra en verandert de geometrie van de vectorruimte.

## Gelijkenis van spectra

### Cosinusgelijkenis als genormaliseerd inproduct

De klassieke gelijkenis tussen een queryspectrum $\mathbf{q}$ en een referentie $\mathbf{r}$ is de cosinus van de hoek ertussen:

$$
\cos\theta(\mathbf{q},\mathbf{r}) = \frac{\mathbf{q}^\top\mathbf{r}}{\lVert\mathbf{q}\rVert_2\,\lVert\mathbf{r}\rVert_2} = \hat{\mathbf{q}}^\top\hat{\mathbf{r}}, \qquad \hat{\mathbf{q}} = \frac{\mathbf{q}}{\lVert\mathbf{q}\rVert_2}
$$

Zet alle $N$ genormaliseerde bibliotheekspectra als rijen in een matrix $\hat{\mathbf{R}}\in\mathbb{R}^{N\times n}$. De gelijkenis met de hele bibliotheek is dan één matrix-vectorproduct:

$$
\mathbf{s} = \hat{\mathbf{R}}\,\hat{\mathbf{q}} \in \mathbb{R}^{N}, \qquad s_i = \cos\theta(\mathbf{q}, \mathbf{r}_i)
$$

Dit is precies wat de GPU-kernel voor de bibliotheek doet: 1,02 miljoen rijen tegelijk. De dichtste treffer is $d_{\max} = \max_i s_i$, en de regel voor sterke treffers uit V4 luidt $d_{\max}\ge\tau_{\mathrm{hit}}$ met $\tau_{\mathrm{hit}} = 0{,}7$.

### Spectrale entropie en entropiegelijkenis

Normaliseer een spectrum tot een kansverdeling, $p_j = x_j / \lVert\mathbf{x}\rVert_1$. De **spectrale entropie** is

$$
H(\mathbf{p}) = -\sum_{j} p_j \ln p_j
$$

Een spectrum met één dominante piek heeft lage entropie, een spectrum met veel even sterke pieken hoge. De **entropiegelijkenis** van twee spectra gebruikt het Jensen-Shannonidee: meng de twee verdelingen en meet hoeveel entropie het mengsel wint.

$$
S_{\mathrm{ent}}(\mathbf{p},\mathbf{q}) = 1 - \frac{2\,H\!\left(\tfrac{1}{2}(\mathbf{p}+\mathbf{q})\right) - H(\mathbf{p}) - H(\mathbf{q})}{\ln 4}
$$

Zijn de twee spectra gelijk, dan wint het mengsel niets en is $S_{\mathrm{ent}} = 1$. Delen ze geen enkele piek, dan wint het mengsel precies $\ln 2$ per spectrum en is $S_{\mathrm{ent}} = 0$. Anders dan de cosinus is deze maat niet lineair in $\mathbf{p}$. Daardoor weegt ze kleine, gedeelde pieken zwaarder, en is ze robuuster tegen één verstoorde basispiek.

![Figuur 74.2. Lage en hoge spectrale entropie H = −Σ p ln p bij twee trainingsspectra.](figuren/spec11_entropie.png)

## Ruis, verstoring en het foutmodel

De verstoring in de klassentoets is een stochastische afbeelding van het spectrum. Schrijf haar als

$$
\tilde{\mathbf{x}} = \mathbf{D}\,(\mathbf{x}\odot\boldsymbol{\eta}) + \boldsymbol{\epsilon}
$$

Daarin is $\mathbf{D} = \operatorname{diag}(d_1,\dots,d_n)$ met $d_j\sim\mathrm{Bernoulli}(1-\rho)$ het wegvallen van pieken met kans $\rho$. Verder is $\boldsymbol{\eta}$ een multiplicatieve intensiteitsfout met $\eta_j\sim\mathrm{LogNormaal}(0,\sigma^2)$, $\odot$ het elementgewijze product, en $\boldsymbol{\epsilon}$ additieve ruispieken.

![Figuur 74.3. De verstoringsafbeelding op één spectrum: weggevallen pieken (×), intensiteitsruis en valse pieken (rood).](figuren/spec05_verstoring.png)

**Waarom filters falen.** Een filter $F$ (zoals E1b: ontisotopen en top 6 per 50 Da) is een projectie $\mathbf{P}_F$ die bins op nul zet. Het verwachte informatieverlies is positief zodra $\mathbf{P}_F$ ook echte, zwakke fragmenten wegzet. Zolang het latere model die zwakke fragmenten gebruikt, geldt voor de verwachte rangkwaliteit $\mathbb{E}[Q(\mathbf{P}_F\tilde{\mathbf{x}})] \le \mathbb{E}[Q(\tilde{\mathbf{x}})]$. Dat is wat de metingen van 21 november lieten zien (hoofdstuk 49).

![Figuur 74.4. De projectie P_F van filter E1b: rood is wat op nul wordt gezet, inclusief echte zwakke fragmenten.](figuren/spec06_filter_e1b.png)

### De herhalingscode van QEC-1

Stel dat een molecuul $c$ onafhankelijke spectra heeft, en dat een echt fragment in elk spectrum met kans $1-\rho$ verschijnt. Een ruispiek verschijnt toevallig op dezelfde massa met kans $\varepsilon \ll 1$. De meerderheidsbeslissing houdt een piek als minstens $t$ van de $c$ kopieën hem hebben. De kans dat een echt fragment ten onrechte wordt verwijderd, is een binomiale staart:

$$
P_{\mathrm{fout,echt}} = \sum_{k=0}^{t-1}\binom{c}{k}(1-\rho)^{k}\rho^{\,c-k}
$$

Voor $c = 2$ en $t = 2$ is dat $1-(1-\rho)^2 \approx 2\rho$. De code *verdubbelt* zo het verlies van echte fragmenten. Pas vanaf $c\ge 3$ met $t = 2$ daalt de fout tot $P = \rho^3 + 3\rho^2(1-\rho) \approx 3\rho^2$, en dat is kleiner dan $\rho$ zodra $\rho < 1/3$. Dit is dezelfde drempel als bij de klassieke bitflipcode in quantumfoutcorrectie (hoofdstuk 75). Het verklaart waarom QEC-1 op de openbare panelen verloor: daar zijn meestal maar één of twee spectra per adduct.

## Moleculen als vectoren: vingerafdrukken en Tanimoto

Een moleculaire vingerafdruk is een bitvector $\mathbf{f}\in\{0,1\}^{d}$. Elk bit staat voor de aanwezigheid van een substructuur. De **Tanimotogelijkenis** van twee moleculen is de verhouding van gedeelde tot totale bits:

$$
T(\mathbf{f},\mathbf{g}) = \frac{\mathbf{f}^\top\mathbf{g}}{\mathbf{f}^\top\mathbf{f} + \mathbf{g}^\top\mathbf{g} - \mathbf{f}^\top\mathbf{g}} = \frac{|\mathbf{f}\wedge\mathbf{g}|}{|\mathbf{f}\vee\mathbf{g}|}
$$

De grens tussen de herkende en de onbekende groep (hoofdstuk 57) is $\max_{\mathbf{g}\in\text{training}} T(\mathbf{f},\mathbf{g}) < 0{,}7$.

## Het vingerafdruknetwerk als matrixketen

Het neurale netwerk voorspelt uit het spectrum $\mathbf{x}$ per bit een kans $\hat{p}_b = P(f_b = 1\mid\mathbf{x})$. Een meerlaags perceptron is een keten van matrixproducten met daartussen een niet-lineaire functie $\phi$:

$$
\mathbf{h}^{(1)} = \phi\!\left(\mathbf{W}^{(1)}\mathbf{x} + \mathbf{b}^{(1)}\right), \quad
\mathbf{h}^{(2)} = \phi\!\left(\mathbf{W}^{(2)}\mathbf{h}^{(1)} + \mathbf{b}^{(2)}\right), \quad
\hat{\mathbf{p}} = \sigma\!\left(\mathbf{W}^{(3)}\mathbf{h}^{(2)} + \mathbf{b}^{(3)}\right)
$$

Hier is $\sigma(z) = 1/(1+e^{-z})$ de logistische functie, elementgewijs toegepast. In productie is $\mathbf{W}^{(1)}\in\mathbb{R}^{2048\times n}$. Zonder de niet-lineariteit $\phi$ zou de hele keten samenvallen tot één matrix $\mathbf{W}^{(3)}\mathbf{W}^{(2)}\mathbf{W}^{(1)}$, en had diepte geen zin. **De niet-lineariteit maakt diepte nuttig.**

**Verlies en RMSE.** Het netwerk minimaliseert de binaire kruisentropie over alle bits:

$$
\mathcal{L}_{\mathrm{BCE}} = -\frac{1}{d}\sum_{b=1}^{d}\Big[f_b\ln\hat{p}_b + (1-f_b)\ln(1-\hat{p}_b)\Big]
$$

De RMSE en de Brierscore uit hoofdstuk 49 meten de kalibratie van dezelfde kansen:

$$
\mathrm{RMSE} = \sqrt{\frac{1}{d}\sum_{b}(\hat{p}_b - f_b)^2}, \qquad \mathrm{Brier} = \mathrm{RMSE}^2
$$

**Kandidaten scoren.** Voor een kandidaat met vingerafdruk $\mathbf{f}$ is de log-aannemelijkheid onder het netwerk

$$
\ell(\mathbf{f}\mid\mathbf{x}) = \sum_{b} f_b\ln\hat{p}_b + (1-f_b)\ln(1-\hat{p}_b) = \mathbf{f}^\top\boldsymbol{\lambda} + \text{const}, \qquad \lambda_b = \ln\frac{\hat{p}_b}{1-\hat{p}_b}
$$

De score is dus een **inproduct van de kandidaat-vingerafdruk met de log-oddsvector** $\boldsymbol{\lambda}$. Voor alle kandidaten tegelijk, met de vingerafdrukken als rijen van $\mathbf{F}$, is dat weer één matrix-vectorproduct: $\boldsymbol{\ell} = \mathbf{F}\boldsymbol{\lambda}$.

## Convolutie als Toeplitzmatrix: de spectrale CNN

Een eendimensionale convolutie met een kern $\mathbf{w} = (w_{-k},\dots,w_k)$ over het gebinde spectrum is ook een matrixproduct. De matrix heeft een vaste structuur: constant langs elke diagonaal, een **Toeplitzmatrix**.

$$
(\mathbf{w}*\mathbf{x})_j = \sum_{u=-k}^{k} w_u\, x_{j+u}
\quad\Longleftrightarrow\quad
\mathbf{w}*\mathbf{x} = \mathbf{T}_{\mathbf{w}}\mathbf{x}, \qquad
\mathbf{T}_{\mathbf{w}} = \begin{pmatrix} w_0 & w_1 & 0 & \cdots \\ w_{-1} & w_0 & w_1 & \cdots \\ 0 & w_{-1} & w_0 & \cdots \\ \vdots & & & \ddots \end{pmatrix}
$$

De CNN deelt dezelfde gewichten over alle massa's. Dat is de juiste aanname voor *verschuivingspatronen*: een verlies van $\mathrm{H_2O}$ (18,011 Da) ziet er bij elke precursormassa hetzelfde uit. Met kernbreedte 9 en binbreedte 0,1 Da ziet één laag een venster van 0,9 Da. Zes lagen stapelen dat tot ruim 5 Da. Dat is genoeg voor isotopenpatronen, maar niet voor grote neutrale verliezen. Die vangt de transformer.

## Aandacht als matrixproduct: de piekentransformer

De transformer krijgt de piekenlijst zelf, zonder binnen. Elke piek $k$ wordt een vector $\mathbf{e}_k\in\mathbb{R}^{d_{\mathrm{model}}}$. De massa wordt met Fouriercomponenten gecodeerd, zodat zowel grove als fijne massaverschillen zichtbaar worden:

$$
\gamma(m) = \Big(\sin(2\pi\omega_1 m), \cos(2\pi\omega_1 m), \dots, \sin(2\pi\omega_F m), \cos(2\pi\omega_F m)\Big), \qquad \omega_f = \omega_{\min}\Big(\frac{\omega_{\max}}{\omega_{\min}}\Big)^{\frac{f-1}{F-1}}
$$

Met $\omega_{\max} \approx 200$ cycli per dalton lost de codering massadefecten van enkele millidalton op. Daarmee scheidt het netwerk bijvoorbeeld $\mathrm{CO}$ (27,995 Da) van $\mathrm{C_2H_4}$ (28,031 Da). Zet de piekvectoren als rijen in $\mathbf{E}\in\mathbb{R}^{K\times d}$. Eén aandachtslaag berekent

![Figuur 74.5. Het massadefect van fragmenten: de fijne structuur die de Fouriercodering van de transformer kan oplossen.](figuren/spec12_massadefect.png)

$$
\mathbf{Q} = \mathbf{E}\mathbf{W}_Q,\quad \mathbf{K} = \mathbf{E}\mathbf{W}_K,\quad \mathbf{V} = \mathbf{E}\mathbf{W}_V, \qquad
\operatorname{Attn}(\mathbf{E}) = \operatorname{softmax}\!\left(\frac{\mathbf{Q}\mathbf{K}^\top}{\sqrt{d_k}}\right)\mathbf{V}
$$

De matrix $\mathbf{Q}\mathbf{K}^\top\in\mathbb{R}^{K\times K}$ bevat voor elk paar pieken een score: hoeveel piek $k$ moet "kijken" naar piek $l$. Voor massaspectra is dat chemisch zinvol. Twee pieken waarvan het verschil een bekende neutrale verliesmassa is, kunnen via $\mathbf{W}_Q$ en $\mathbf{W}_K$ een hoge score krijgen. Het netwerk leert zo **paren** te herkennen, en dat kan geen vaste binmatrix. De deling door $\sqrt{d_k}$ houdt de variantie van de scores rond 1, zodat de softmax niet verzadigt.

## Wereldmodel: voorspellen in de inbeddingsruimte

Het JEPA-wereldmodel (hoofdstuk 58) leert een inbedding $\mathbf{z} = g_\theta(\mathbf{x})$ van het spectrum. Een voorspeller $h_\psi$ moet die inbedding voorspellen uit de structuur $\mathbf{f}$ en de omstandigheden $\mathbf{c}$ (adduct, botsingsenergie). Het doel is

$$
\mathcal{L}_{\mathrm{JEPA}} = \left\lVert h_\psi(\mathbf{f},\mathbf{c}) - \operatorname{sg}\!\left[\bar{g}(\mathbf{x})\right]\right\rVert_2^2
+ \lambda\,\mathcal{L}_{\mathrm{InfoNCE}} + \mu\sum_{j}\max\!\left(0,\,1-\sqrt{\operatorname{Var}(z_j)+\epsilon}\right)
$$

Daarin is $\operatorname{sg}$ "stop gradient" en $\bar{g}$ een langzaam meelopende kopie van de encoder, met $\bar{\theta}\leftarrow 0{,}996\,\bar{\theta} + 0{,}004\,\theta$. De laatste term voorkomt dat alle inbeddingen op één punt instorten. De contrastieve term is

$$
\mathcal{L}_{\mathrm{InfoNCE}} = -\frac{1}{B}\sum_{i=1}^{B}\ln\frac{\exp(\mathbf{u}_i^\top\mathbf{z}_i/\tau)}{\sum_{j=1}^{B}\exp(\mathbf{u}_i^\top\mathbf{z}_j/\tau)}
$$

Dit is een softmax over de matrix $\mathbf{U}\mathbf{Z}^\top/\tau$. Het juiste paar $(i,i)$ op de diagonaal moet winnen van alle andere spectra in de batch.

Hetzelfde wereldmodel dient ook als **snelle voorselectie** (hoofdstuk 58, paragraaf 5b). De scores van alle kandidaten zijn één product $\hat{\mathbf{H}}\hat{\mathbf{z}}$, en alleen de top-$K$ krijgt de dure fragmentkenmerken. De versnelling is $v(K) = N c_{\mathrm{frag}}/(N c_{\mathrm{emb}} + K c_{\mathrm{frag}}) \approx N/K$. Het verlies aan MRR is hoogstens $1-R_K$, met $R_K$ de terugvinding bij $K$.

## Van scores naar een ranglijst

### De metriek

Voor molecuul $i$ met juiste structuur op plaats $r_i$ (en $r_i = \infty$ als die niet in de lijst van 25 staat) is

$$
\mathrm{MRR@25} = \frac{1}{N}\sum_{i=1}^{N}\frac{\mathbb{1}[r_i\le 25]}{r_i}
$$

### Standaardiseren, fusie en reciproque rangfusie

Scores van verschillende bronnen hebben verschillende schalen. Per molecuul $g$ standaardiseren we daarom over de kandidaten:

$$
z_i = \frac{s_i - \bar{s}_g}{\sigma_g + 10^{-9}}, \qquad \bar{s}_g = \frac{1}{|g|}\sum_{j\in g}s_j, \quad \sigma_g^2 = \frac{1}{|g|}\sum_{j\in g}(s_j-\bar{s}_g)^2
$$

De productiescore van V8 is dan, voor kandidaat $i$:

$$
S_i = z_i^{\mathrm{R+fp}} + 0{,}15\,\pi_i + 10\,\mathbb{1}\!\left[d_{\max,i}\ge 0{,}7\right]\,(1 + d_{\max,i}), \qquad \pi_i = \ln(1+n_{\mathrm{SID},i}) + \ln(1+n_{\mathrm{PMID},i})
$$

De laatste term is in feite een lexicografische ordening: een sterke bibliotheektreffer wint in de praktijk altijd, want $10(1+d_{\max}) \ge 17$. Een gestandaardiseerde score kan in een lijst van $n$ kandidaten hoogstens $\sqrt{n-1}$ zijn: één uitschieter tegen $n-1$ gelijke waarden, met de standaardafwijking zoals de driver die berekent (numpy, $\mathrm{ddof} = 0$). Die grens haalt 17 pas bij $n = 290$, en in werkelijke lijsten blijft $z$ ver daaronder. Strikt genomen is de ordening dus lexicografisch voor $n < 290$, en in de praktijk ook daarboven. De prior $\pi_i$ breekt bijna-gelijke standen. Haar gewicht 0,15 betekent dat een factor $e^{1/0{,}15}\approx 786$ in bekendheid opweegt tegen één standaardafwijking in de rangschikkerscore.

**Reciproque rangfusie** combineert lijsten op basis van rang in plaats van score, en is daardoor ongevoelig voor schaalverschillen:

$$
\mathrm{RRF}_i = \sum_{\ell}\frac{w_\ell}{k + r_{\ell,i}}
$$

### De geleerde rangschikker: LambdaRank

De rangschikker is een ensemble van beslisbomen $s(\mathbf{v}) = \sum_t f_t(\mathbf{v})$ op een kenmerkvector $\mathbf{v}$ per kandidaat. Hij wordt getraind met de LambdaRank-gradiënt. Voor elk paar kandidaten $(i,j)$ waarvan $i$ beter is, is de "kracht" op de scores

$$
\lambda_{ij} = \frac{-\sigma}{1+e^{\sigma(s_i - s_j)}}\;\big|\Delta\mathrm{NDCG}_{ij}\big|, \qquad \lambda_i = \sum_{j:\,i\succ j}\lambda_{ij} - \sum_{j:\,j\succ i}\lambda_{ji}
$$

De factor $|\Delta\mathrm{NDCG}_{ij}|$ is de verandering in de rangmaat als $i$ en $j$ van plaats wisselen. Zo concentreert de training zich op wisselingen bovenaan de lijst. Dat is precies waar MRR gevoelig voor is.

## Attributie: Shapley-waarden

Voor twee maatregelen $A$ (bibliotheek) en $B$ (vertrouwen), met scores $v(\varnothing), v(A), v(B), v(AB)$, is de Shapley-waarde van $A$ het gemiddelde van zijn bijdrage in beide volgordes:

$$
\phi_A = \tfrac{1}{2}\Big[\big(v(A)-v(\varnothing)\big) + \big(v(AB)-v(B)\big)\Big], \qquad \phi_A + \phi_B = v(AB) - v(\varnothing)
$$

De **interactie** is $v(AB) - v(A) - v(B) + v(\varnothing)$. In klasse 1 was die +0,280 van de totale +0,350 (hoofdstuk 49).

## De vertaling naar het klassement als lineaire afbeelding

Een historische scenariovertaling gebruikt een gewogen som van klassescores. Met de *aangenomen* gewichten $\boldsymbol{\alpha} = (0{,}25;\,0{,}20;\,0{,}55)^\top$ en de vector van MRR per klasse $\mathbf{m}$ luidt dat scenario

$$
\widehat{\mathrm{LB}} = \boldsymbol{\alpha}^\top\big(\mathbf{m}\odot\mathbf{e}\big), \qquad \mathbf{e} = (1;\,1;\,0)^\top
$$

Hier codeert $\mathbf{e}$ de **aanname** dat de ware structuur voor de catalogusblinde deelconditie niet in de toenmalige kandidatenpool staat. De klasse-3-holdout verwijdert nabije referentiestructuren maar bewijst deze aanname voor de verborgen test niet (hoofdstuk 136). De gewichten zijn evenmin gemeten klassenaandelen. Binnen dit scenario geldt door lineariteit $\Delta\widehat{\mathrm{LB}} = \boldsymbol{\alpha}^\top(\Delta\mathbf{m}\odot\mathbf{e})$. Met de holdoutverschillen van R+fp tegen V4 is dat $0{,}25\cdot 0{,}004 + 0{,}20\cdot 0{,}154 = 0{,}032$. De officiële totaaldelta was 0,035 (V6 tegen V4); de overeenkomst valideert geen unieke klasseverklaring.

## Onzekerheid: bootstrap en effectieve steekproefomvang

Het gepaarde bootstrapinterval trekt $B = 4000$ keer met teruglegging identiteiten, en berekent telkens het gemiddelde verschil $\bar{\delta}^{*(b)}$. Het 95%-interval is $[\bar{\delta}^{*}_{(0{,}025)},\,\bar{\delta}^{*}_{(0{,}975)}]$. De kleinste detecteerbare winst bij $n$ identiteiten en standaardafwijking $s_\delta$ van de verschillen is ongeveer

$$
\mathrm{MDE} \approx (z_{1-\alpha/2} + z_{1-\beta})\,\frac{s_\delta}{\sqrt{n}} \approx 2{,}8\,\frac{s_\delta}{\sqrt{n}}
$$

Met $n\approx 300$ en $s_\delta\approx 0{,}07$ komt dat op de 0,011 die als beslisgrens is gebruikt.

Spectra van één molecuul zijn niet onafhankelijk. Bij $n$ spectra met onderlinge correlatie $\rho$ is de **effectieve steekproefomvang**

$$
n_{\mathrm{eff}} = \frac{n}{1 + (n-1)\rho}
$$

Bij drie energieën met $\rho = 0{,}6$ is $n_{\mathrm{eff}} = 3/2{,}2 \approx 1{,}4$. Drie spectra zijn dan nauwelijks meer waard dan anderhalf onafhankelijk spectrum. Dit is de wiskundige reden waarom een product van experts per energie, dat onafhankelijkheid veronderstelt, het bewijs dubbel telt. De getemperde poort doet dat niet.

## Experts per energie en de poort

Voor molecuul $i$ met spectra bij energieën $e\in\{20, 40, 60\}$ geeft elke expert een scorevector $\mathbf{s}^{(e)}$ over de kandidaten. Drie combinaties zijn mogelijk:

$$
\underbrace{\bar{\mathbf{s}} = \tfrac{1}{3}\sum_{e}\mathbf{s}^{(e)}}_{\text{gemiddelde}}, \qquad
\underbrace{\mathbf{s}^{\mathrm{PoE}} = \sum_{e}\ln\operatorname{softmax}(\mathbf{s}^{(e)})}_{\text{product van experts}}, \qquad
\underbrace{\mathbf{s}^{\mathrm{poort}} = \sum_{e} g_e(\mathbf{x})\,\mathbf{s}^{(e)}, \;\; \mathbf{g} = \operatorname{softmax}(\mathbf{u}/T)}_{\text{getemperde poort}}
$$

De poort leert uit kenmerken van elk spectrum (aantal pieken, entropie, marge tussen de top-2) welke energie het meest informatief is. De temperatuur $T$ regelt hoe scherp de keuze is: $T\to 0$ kiest één expert, $T\to\infty$ geeft het gemiddelde.

## Hoofdcomponenten via de singulierewaardenontbinding

Voor de onbekende groep (hoofdstuk 57) zoeken we structuur in de spectra zelf. Zet de gecentreerde spectra als rijen in $\mathbf{X}\in\mathbb{R}^{N\times n}$. De **singulierewaardenontbinding** schrijft elke matrix als

$$
\mathbf{X} = \mathbf{U}\boldsymbol{\Sigma}\mathbf{V}^\top, \qquad \mathbf{U}^\top\mathbf{U} = \mathbf{I}, \quad \mathbf{V}^\top\mathbf{V} = \mathbf{I}, \quad \boldsymbol{\Sigma} = \operatorname{diag}(\sigma_1\ge\sigma_2\ge\dots\ge 0)
$$

De kolommen van $\mathbf{V}$ zijn de **hoofdcomponenten**, spectrale "basispatronen". De covariantiematrix is $\mathbf{C} = \tfrac{1}{N}\mathbf{X}^\top\mathbf{X} = \mathbf{V}\tfrac{\boldsymbol{\Sigma}^2}{N}\mathbf{V}^\top$, met eigenwaarden $\sigma_j^2/N$. De beste benadering van rang $r$ (Eckart–Young) is

$$
\mathbf{X}_r = \sum_{j=1}^{r}\sigma_j\,\mathbf{u}_j\mathbf{v}_j^\top, \qquad \lVert\mathbf{X}-\mathbf{X}_r\rVert_F^2 = \sum_{j>r}\sigma_j^2
$$

Ruis verspreidt zich over alle richtingen, terwijl chemische patronen zich in de eerste componenten concentreren. Projecteren op de eerste $r$ componenten is dus een ruisfilter dat, anders dan een piekfilter, *gecorreleerde* zwakke pieken behoudt.

## Waarom de volgorde telt: niet-commutativiteit

Een pijplijn is een samenstelling $Q = f_L\circ\cdots\circ f_2\circ f_1$. Voor lineaire stappen is dat het matrixproduct $\mathbf{A}_L\cdots\mathbf{A}_1$, en de volgorde doet ertoe omdat matrices in het algemeen niet commuteren. Twee voorbeelden uit dit project:

- **Binnen en filteren.** Eerst binnen en dan per bin een drempel toepassen geeft een ander resultaat dan eerst per piek filteren en dan binnen. De drempel is niet-lineair, en binnen telt pieken op.
- **Poort en prior.** De regel voor sterke treffers ($+10(1+d_{\max})$) is dominant. Een prior *erna* verandert alleen de volgorde onder de treffer. Een prior *ervoor*, in een score die tegen de drempel wordt getoetst, zou bepalen welke kandidaat de treffer krijgt. Daarom staat de prior in de som en de poort als lexicografische bovenlaag (hoofdstuk 54).
