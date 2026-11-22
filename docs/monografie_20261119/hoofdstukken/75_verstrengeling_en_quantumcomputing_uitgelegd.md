# Verstrengeling en quantumcomputing, uitgelegd met matrixalgebra

Hoofdstuk 41 vergeleek het identificatieprobleem met het kraken van SHA-256 en schatte wanneer quantumrekenkracht helpt. Dit hoofdstuk legt de bouwstenen uit: de qubit, het tensorproduct, verstrengeling, quantumpoorten, meting, het zoekalgoritme van Grover en quantumfoutcorrectie. Alles staat in de matrixtaal van hoofdstuk 74. Een quantumcomputer is wiskundig niets anders dan een machine die **unitaire matrices op complexe vectoren** toepast, plus een meting die kansen uit die vector haalt.

## De qubit als vector

Een klassieke bit is 0 of 1. Een **qubit** is een eenheidsvector in de complexe vectorruimte $\mathbb{C}^2$. De twee basistoestanden heten, in de ket-notatie van Dirac:

$$
|0\rangle = \begin{pmatrix} 1 \\ 0 \end{pmatrix}, \qquad |1\rangle = \begin{pmatrix} 0 \\ 1 \end{pmatrix}
$$

Een algemene toestand is een **superpositie**:

$$
|\psi\rangle = \alpha|0\rangle + \beta|1\rangle = \begin{pmatrix} \alpha \\ \beta \end{pmatrix}, \qquad \alpha,\beta\in\mathbb{C}, \quad |\alpha|^2 + |\beta|^2 = 1
$$

De bra $\langle\psi|$ is de geconjugeerde getransponeerde, $\langle\psi| = (\bar{\alpha},\bar{\beta})$. Het inproduct $\langle\phi|\psi\rangle$ is dus het complexe inproduct uit hoofdstuk 74. Een superpositie is geen "onwetendheid over 0 of 1". De amplitudes $\alpha$ en $\beta$ zijn complexe getallen die kunnen *interfereren*: ze tellen op of doven uit. Daar komt de rekenkracht vandaan.

**Meting (de regel van Born).** Meten in de basis $\{|0\rangle,|1\rangle\}$ geeft 0 met kans $|\alpha|^2$ en 1 met kans $|\beta|^2$. Daarna is de toestand de gemeten basistoestand. In matrixtaal: de kans op uitkomst $k$ is $\langle\psi|\mathbf{P}_k|\psi\rangle$, met projector $\mathbf{P}_k = |k\rangle\langle k|$, een uitproduct.

## Quantumpoorten als unitaire matrices

Een berekening op qubits is een **unitaire** matrix $\mathbf{U}$, met $\mathbf{U}^\dagger\mathbf{U} = \mathbf{I}$. Unitair betekent lengtebehoudend: de totale kans blijft 1. Unitaire bewerkingen zijn ook altijd omkeerbaar, want $\mathbf{U}^{-1} = \mathbf{U}^\dagger$. Daarom moeten quantumcircuits omkeerbaar zijn. Hoofdstuk 41 gebruikte dat bij het stap-voor-stap terugrekenen van SHA-256. De belangrijkste poorten:

$$
\mathbf{X} = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}, \qquad
\mathbf{Z} = \begin{pmatrix} 1 & 0 \\ 0 & -1 \end{pmatrix}, \qquad
\mathbf{H} = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 & 1 \\ 1 & -1 \end{pmatrix}
$$

$\mathbf{X}$ is de quantum-NIET: $\mathbf{X}|0\rangle = |1\rangle$. $\mathbf{Z}$ draait het teken van $|1\rangle$ om, een fase. De **Hadamardpoort** $\mathbf{H}$ maakt superposities:

$$
\mathbf{H}|0\rangle = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 \\ 1 \end{pmatrix} = \frac{|0\rangle + |1\rangle}{\sqrt{2}} \equiv |+\rangle, \qquad \mathbf{H}|+\rangle = |0\rangle
$$

Die laatste gelijkheid is interferentie in het klein. Twee keer $\mathbf{H}$ geeft de oorspronkelijke toestand terug, omdat de bijdragen aan $|1\rangle$ elkaar uitdoven: $\tfrac{1}{2}(1 - 1) = 0$.

## Twee qubits: het tensorproduct

Twee qubits leven in $\mathbb{C}^2\otimes\mathbb{C}^2 = \mathbb{C}^4$, met basis $|00\rangle, |01\rangle, |10\rangle, |11\rangle$. Twee onafhankelijke qubits vormen samen het tensorproduct van hun vectoren:

$$
\begin{pmatrix} \alpha \\ \beta \end{pmatrix}\otimes\begin{pmatrix} \gamma \\ \delta \end{pmatrix} = \begin{pmatrix} \alpha\gamma \\ \alpha\delta \\ \beta\gamma \\ \beta\delta \end{pmatrix}
$$

$n$ qubits hebben een toestandsvector met $2^n$ complexe amplitudes. Bij 50 qubits zijn dat er $2^{50}\approx 10^{15}$. Dat is de reden waarom een klassieke computer een quantumcomputer niet efficiënt kan nabootsen.

De **CNOT-poort** werkt op twee qubits. Ze draait de tweede qubit om als de eerste 1 is:

$$
\mathbf{CNOT} = \begin{pmatrix} 1 & 0 & 0 & 0 \\ 0 & 1 & 0 & 0 \\ 0 & 0 & 0 & 1 \\ 0 & 0 & 1 & 0 \end{pmatrix}, \qquad \mathbf{CNOT}\,|10\rangle = |11\rangle
$$

## Verstrengeling

Pas $\mathbf{H}$ toe op de eerste qubit van $|00\rangle$, en daarna CNOT:

$$
\mathbf{CNOT}\,(\mathbf{H}\otimes\mathbf{I})\,|00\rangle = \mathbf{CNOT}\,\frac{|00\rangle + |10\rangle}{\sqrt{2}} = \frac{|00\rangle + |11\rangle}{\sqrt{2}} \equiv |\Phi^+\rangle = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 \\ 0 \\ 0 \\ 1 \end{pmatrix}
$$

Dit is een **Belltoestand**. Ze is *verstrengeld*: ze is niet te schrijven als tensorproduct van twee afzonderlijke qubits. Stel dat het wel kon. Dan moest gelden

$$
\begin{pmatrix} \alpha\gamma \\ \alpha\delta \\ \beta\gamma \\ \beta\delta \end{pmatrix} = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 \\ 0 \\ 0 \\ 1 \end{pmatrix}
\quad\Longrightarrow\quad \alpha\delta = 0 \;\text{ en }\; \beta\gamma = 0, \;\text{ maar }\; \alpha\gamma \neq 0 \;\text{ en }\; \beta\delta \neq 0
$$

Uit $\alpha\gamma\neq 0$ volgt $\alpha\neq 0$ en $\gamma\neq 0$. Uit $\beta\delta\neq 0$ volgt $\beta\neq 0$ en $\delta\neq 0$. Dan kan $\alpha\delta$ niet nul zijn: tegenspraak. Er is dus geen beschrijving per qubit. **De informatie zit alleen in het geheel.** Meet je de eerste qubit en vind je 0, dan is de tweede gegarandeerd 0, hoe ver ze ook van elkaar staan. Toch kan er geen signaal mee worden verstuurd: elke qubit afzonderlijk geeft een eerlijke munt.

### Verstrengeling gemeten met de singulierewaardenontbinding

Hier komt hoofdstuk 74 terug. Schrijf de amplitudes van een tweequbittoestand als een $2\times 2$-matrix $\mathbf{C}$, met $c_{ij}$ de amplitude van $|ij\rangle$. Een producttoestand heeft $\mathbf{C} = \mathbf{a}\mathbf{b}^\top$, een matrix van **rang 1**. De SVD $\mathbf{C} = \sum_k \sigma_k\mathbf{u}_k\mathbf{v}_k^\top$ heet in de quantummechanica de **Schmidtontbinding**:

$$
|\psi\rangle = \sum_{k} \sigma_k\, |u_k\rangle\otimes|v_k\rangle, \qquad \sum_k \sigma_k^2 = 1
$$

Het aantal niet-nul singuliere waarden, het Schmidtgetal, is 1 voor een producttoestand en groter dan 1 bij verstrengeling. Voor $|\Phi^+\rangle$ is $\mathbf{C} = \tfrac{1}{\sqrt{2}}\mathbf{I}$, met twee gelijke singuliere waarden $1/\sqrt{2}$: maximaal verstrengeld. De **verstrengelingsentropie** is de Shannonentropie van de kwadraten:

$$
E(|\psi\rangle) = -\sum_k \sigma_k^2\log_2\sigma_k^2, \qquad E(|\Phi^+\rangle) = -2\cdot\tfrac{1}{2}\log_2\tfrac{1}{2} = 1 \text{ bit}
$$

Het is dezelfde wiskunde als de spectrale entropie uit hoofdstuk 74, nu toegepast op de "spectra" van een matrix.

### Dichtheidsmatrix en partieel spoor

Wil je één deel van een verstrengeld systeem beschrijven, dan heb je de **dichtheidsmatrix** nodig: $\boldsymbol{\rho} = |\psi\rangle\langle\psi|$, het uitproduct van de toestand met zichzelf. Het deel van qubit A vind je met het **partieel spoor** over B:

$$
\boldsymbol{\rho}_A = \operatorname{Tr}_B\,\boldsymbol{\rho} = \mathbf{C}\mathbf{C}^\dagger, \qquad
\boldsymbol{\rho}_A(\Phi^+) = \frac{1}{2}\begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}
$$

Qubit A alleen is dus maximaal onzeker: half 0, half 1, zonder enige fase-informatie. De von Neumann-entropie $S(\boldsymbol{\rho}_A) = -\operatorname{Tr}(\boldsymbol{\rho}_A\log_2\boldsymbol{\rho}_A)$ is gelijk aan de verstrengelingsentropie van hierboven.

## Waarom verstrengeling rekenkracht geeft, en waarom niet zomaar

Een quantumcircuit van $n$ qubits werkt met één unitaire matrix van $2^n\times 2^n$ op alle $2^n$ amplitudes tegelijk. Dat heet quantumparallellisme. De meting geeft echter maar één uitkomst van $n$ bits. Een quantumalgoritme is dus pas nuttig als het de amplitudes zo laat **interfereren** dat het juiste antwoord een grote kans krijgt. Verstrengeling is daarvoor nodig, want zonder verstrengeling is een circuit efficiënt klassiek na te bootsen. Maar ze is niet voldoende.

### Het zoekalgoritme van Grover

Grover zoekt één gemarkeerd element in een ongeordende lijst van $N$. Klassiek kost dat gemiddeld $N/2$ controles, quantum ongeveer $\tfrac{\pi}{4}\sqrt{N}$. Begin met de gelijke superpositie $|s\rangle = \mathbf{H}^{\otimes n}|0\rangle^{\otimes n} = \tfrac{1}{\sqrt{N}}\sum_x|x\rangle$. Herhaal dan twee spiegelingen:

$$
\mathbf{O} = \mathbf{I} - 2|w\rangle\langle w|, \qquad \mathbf{D} = 2|s\rangle\langle s| - \mathbf{I}, \qquad |\psi_t\rangle = (\mathbf{D}\mathbf{O})^{t}|s\rangle
$$

Het orakel $\mathbf{O}$ keert het teken van het gezochte element $|w\rangle$ om. De diffusie $\mathbf{D}$ spiegelt alle amplitudes om hun gemiddelde. Samen draaien ze de toestand per stap over een vaste hoek $2\theta$ richting $|w\rangle$, met $\sin\theta = 1/\sqrt{N}$:

$$
|\psi_t\rangle = \sin\!\big((2t+1)\theta\big)\,|w\rangle + \cos\!\big((2t+1)\theta\big)\,|s^\perp\rangle, \qquad t^* \approx \frac{\pi}{4}\sqrt{N}
$$

**Toegepast op dit probleem.** Een massavenster in PubChem bevat mediaan $N\approx 10^4$ kandidaten (hoofdstuk 55). Grover zou de beste vinden met ongeveer $\tfrac{\pi}{4}\cdot 100\approx 79$ orakelaanroepen, tegen $10^4$ klassiek. Drie kanttekeningen maken die winst in de praktijk echter klein:

- **Het orakel moet de score kunnen berekenen.** Het moet "is dit de juiste structuur?" beantwoorden, dus het hele scoremodel als omkeerbaar quantumcircuit uitvoeren. Dat is vele ordes groter dan een klassieke scoreberekening.
- **De klassieke berekening is al parallel.** De klassieke score van alle kandidaten tegelijk is één matrix-vectorproduct $\mathbf{F}\boldsymbol{\lambda}$ (hoofdstuk 74). Op een GPU kost dat microseconden.
- **Het knelpunt is geen zoekprobleem.** Bij klasse 3 staat de juiste structuur niet in de lijst, en bij klasse 2 is het scoremodel niet scherp genoeg. Grover versnelt zoeken, maar verbetert geen onscherpe score en voegt geen ontbrekende kandidaten toe.

Voor SHA-256 (hoofdstuk 41) geldt hetzelfde principe op veel grotere schaal. Een voorbeeld vinden kost klassiek $2^{256}$ pogingen en met Grover $2^{128}$. Dat is nog steeds onhaalbaar.

### Waar quantumrekenen wél kan helpen: de fragmentatie-energie

De sterkste toepassing ligt bij het **voorwaartse** probleem: welke fragmenten ontstaan bij welke botsingsenergie? Dat vraagt de energie van moleculaire toestanden, de eigenwaarden van de elektronische Hamiltoniaan $\hat{H}$. Een variationele quantumberekening (VQE) minimaliseert

$$
E(\boldsymbol{\theta}) = \langle\psi(\boldsymbol{\theta})|\,\hat{H}\,|\psi(\boldsymbol{\theta})\rangle \;\ge\; E_0, \qquad \hat{H} = \sum_{k} c_k\, \mathbf{P}_k, \quad \mathbf{P}_k\in\{\mathbf{I},\mathbf{X},\mathbf{Y},\mathbf{Z}\}^{\otimes n}
$$

Het variationele principe garandeert dat elke geprobeerde toestand een energie boven de grondtoestand $E_0$ geeft. De Hamiltoniaan is geschreven als som van tensorproducten van Paulimatrices. Bindingsenergieën bepalen via de RRKM-theorie (hoofdstuk 58) welke breuken bij 20, 40 of 60 eV domineren. Met exacte bindingsenergieën zou een voorwaarts spectrummodel (backlog G5) fysisch gegronde voorspellingen kunnen doen. Dat is het **theoretische** herkenningspad dat de eigenaar boven bibliotheekherkenning stelt.

## Quantumfoutcorrectie en de link met QEC-1

Qubits zijn kwetsbaar: een bitflip $\mathbf{X}$ of faseflip $\mathbf{Z}$ door ruis verandert de berekening. De eenvoudigste bescherming is de **drie-qubit-bitflipcode**. Eén logische qubit wordt over drie fysieke qubits verdeeld:

$$
\alpha|0\rangle + \beta|1\rangle \;\longmapsto\; \alpha|000\rangle + \beta|111\rangle
$$

Meten mag niet, want dat vernietigt de superpositie. Daarom meet men alleen **pariteiten**: zijn qubit 1 en 2 gelijk, en zijn qubit 2 en 3 gelijk? Dat is het **syndroom**. Het wijst de omgeklapte qubit aan zonder $\alpha$ of $\beta$ te onthullen:

$$
\mathbf{Z}_1\mathbf{Z}_2,\;\mathbf{Z}_2\mathbf{Z}_3 \;\longrightarrow\; (+,+)\colon \text{geen fout}, \quad (-,+)\colon \text{qubit 1}, \quad (-,-)\colon \text{qubit 2}, \quad (+,-)\colon \text{qubit 3}
$$

Met een foutkans $p$ per qubit faalt de code alleen als twee of meer qubits omklappen:

$$
P_L = 3p^2(1-p) + p^3 \approx 3p^2 < p \quad\Longleftrightarrow\quad p < \tfrac{1}{2}
$$

Onder de drempel wint de code dus: een logische fout is zeldzamer dan een fysieke. **QEC-1 (hoofdstuk 58) is de klassieke analogie.** De spectra van één molecuul zijn de fysieke qubits, een echt fragment is de logische bit, en de steun over spectra is het syndroom. Hoofdstuk 74 rekende uit dat de code pas wint vanaf drie onafhankelijke kopieën. Met twee kopieën is er geen meerderheid, en een syndroom kan alleen *detecteren*, niet *corrigeren*. Zo verklaart dezelfde wiskunde de negatieve meting van 21 november.

Er is ook een tweede, subtiele overeenkomst. Quantumfoutcorrectie veronderstelt **onafhankelijke** fouten per qubit. Gecorreleerde fouten, zoals een storing die alle qubits tegelijk raakt, breken de code. Spectra van één molecuul hebben juist gecorreleerde fouten: dezelfde bron, hetzelfde instrument, dezelfde contaminant. Dat is de effectieve steekproefomvang $n_{\mathrm{eff}} = n/(1+(n-1)\rho)$ uit hoofdstuk 74. Een kruissyndroom over *verschillende* moleculen (QEC-2, toets T8) richt zich op precies die gecorreleerde contaminanten.

## Samenvatting voor de praktijk

| Begrip | Matrixvorm | Rol in dit project |
|---|---|---|
| Superpositie | eenheidsvector in $\mathbb{C}^{2^n}$ | analogie: kansverdeling over kandidaten |
| Poort | unitaire matrix $\mathbf{U}^\dagger\mathbf{U} = \mathbf{I}$ | omkeerbaarheid (SHA-256-vergelijking, hoofdstuk 41) |
| Verstrengeling | Schmidtgetal > 1 (SVD van de amplitudematrix) | dezelfde SVD als hoofdcomponenten van spectra |
| Meting | projector $\mathbf{P}_k = |k\rangle\langle k|$ | één uitkomst: interferentie moet het werk doen |
| Grover | rotatie $(\mathbf{D}\mathbf{O})^t$, $\sqrt{N}$ stappen | geen praktische winst: score en dekking zijn het knelpunt |
| VQE | $\min_{\boldsymbol{\theta}}\langle\psi|\hat{H}|\psi\rangle$ | bindingsenergieën voor een fysisch voorwaarts model |
| Bitflipcode | syndroom $\mathbf{Z}_i\mathbf{Z}_j$, $P_L\approx 3p^2$ | verklaart QEC-1: minstens drie onafhankelijke kopieën nodig |
