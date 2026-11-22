# Gevestigde theorie: de Nobelprijzen achter het massaspectrum

Elk getal in een massaspectrum rust op natuurkunde en scheikunde die al een eeuw vaststaat. Veel ervan is met een Nobelprijs bekroond. Dit hoofdstuk loopt die theorie door in de volgorde waarin een molecuul haar in het instrument tegenkomt: ionisatie, scheiding op massa, isotopen, de chemische binding, de statistiek van het afbreken, en ten slotte de rekenmethoden en lerende systemen die er nu op voortbouwen. Elke paragraaf sluit af met wat de theorie zegt over een **gat in ons model** en welke **toets** dat gat zou dichten.

Zo wordt de bewijslast lichter. Een modelkeuze die volgt uit gevestigde theorie hoeft niet opnieuw empirisch te worden verdedigd. Ze moet alleen goed zijn afgeleid. Waar de theorie een voorspelling doet die ons model nog niet gebruikt, ligt een kans. Waar ons model iets doet dat de theorie verbiedt, ligt een fout.

## Lading, massa en het massadefect

### Thomson en Aston: de massa-over-ladingverhouding

J.J. Thomson (Nobelprijs voor de Natuurkunde 1906) bepaalde de verhouding van lading tot massa van het elektron door kathodestralen in elektrische en magnetische velden af te buigen [1]. In 1913 deed hij hetzelfde met positieve ionen, en vond twee parabolen voor neon: de eerste aanwijzing voor isotopen [2]. Zijn leerling Francis Aston (Nobelprijs voor de Scheikunde 1922) bouwde de eerste massaspectrograaf met focussering op snelheid. Hij liet zien dat vrijwel alle elementen mengsels van isotopen zijn [3].

De natuurkunde is de Lorentzkracht. Een ion met lading $q$ en snelheid $\mathbf{v}$ in een elektrisch veld $\mathbf{E}$ en magnetisch veld $\mathbf{B}$ ondervindt

$$
\mathbf{F} = q\left(\mathbf{E} + \mathbf{v}\times\mathbf{B}\right)
$$

In een zuiver magnetisch veld beschrijft het ion een cirkel waarvan de straal de massa verraadt. Na versnelling over een spanning $U$ is de kinetische energie $qU = \tfrac{1}{2}mv^2$, en dus

$$
r = \frac{mv}{qB} = \frac{1}{B}\sqrt{\frac{2mU}{q}} \quad\Longrightarrow\quad \frac{m}{q} = \frac{r^2B^2}{2U}
$$

Een massaspectrometer meet daarom nooit massa alleen, maar altijd $m/z$. Het getal $z$ is de lading in eenheden van de elementaire lading. Bij de ionisatie die in de wedstrijd wordt gebruikt, is dat bijna altijd 1. Toch is het "ladinggetal" geen detail. Een tweevoudig geladen ion verschijnt op de halve massa en kan voor een fragment worden aangezien. De precursormassa in ons model is $m_{\mathrm{prec}} = (M + m_{\mathrm{adduct}})/z$. Een fout in $z$ of in het adduct schuift de hele kandidatenlijst. Hoofdstuk 60 liet zien dat precies dat de oorzaak is van de 23 ontbrekende juiste structuren in het ontwikkeldeel: hun bronmassa lag gemiddeld 533 ppm buiten het venster.

### Einstein en het massadefect

Aston ontdekte ook dat atoommassa's niet precies gehele veelvouden zijn van de waterstofmassa. Einstein had in 1905 de verklaring al gegeven [4]: bindingsenergie heeft massa,

$$
E = mc^2 \quad\Longrightarrow\quad \Delta m = \frac{E_{\mathrm{binding}}}{c^2}, \qquad \Delta m = Z\,m_p + N\,m_n - M_{\mathrm{kern}}
$$

Elke kern heeft daardoor een eigen massadefect. Op de koolstofschaal is $^{12}\mathrm{C}$ per definitie precies 12 Da. Waterstof weegt 1,007825 Da, stikstof 14,003074 Da en zuurstof 15,994915 Da. Een fragment met veel waterstof heeft een positief massadefect, een fragment met veel zuurstof of chloor een negatief. Figuur 77.1 toont hoe chemische reeksen zo elk hun eigen lijn volgen.

![Figuur 77.1. Massadefect van chemische reeksen, berekend uit de exacte atoommassa's. Alkanen stijgen snel, suikers langzaam, en chloor trekt naar beneden. Bij een meetfout van enkele ppm zijn deze lijnen te scheiden.](figuren/th01_massadefect.png)

Kendrick maakte hier een rekenmethode van [5]. Herschaal alle massa's zodat $\mathrm{CH_2}$ precies 14 weegt:

$$
m_{\mathrm{K}} = m\cdot\frac{14{,}00000}{14{,}01565}, \qquad \mathrm{KMD} = \operatorname{round}(m_{\mathrm{K}}) - m_{\mathrm{K}}
$$

Leden van een homologe reeks, die alleen in het aantal $\mathrm{CH_2}$-groepen verschillen, krijgen dan hetzelfde Kendrick-massadefect.

**Gat in ons model.** Het vingerafdruknetwerk ziet het massadefect via de fijne Fouriercodering (hoofdstuk 74). De rangschikker gebruikt het niet expliciet. Een kenmerk "past het massadefect van elk sterk fragment bij een subformule van de kandidaat binnen 5 ppm?" is een harde fysische beperking. Ze sluit kandidaten uit zonder enige bibliotheek.

**Toets.** Fragmentformule-consistentie als kenmerk (hoofdstuk 72), op het verse panel, met de standaardbeslisregel.

## Ionen opsluiten en scheiden: Paul en de quadrupool

Wolfgang Paul en Hans Dehmelt (Nobelprijs voor de Natuurkunde 1989) vonden manieren om ionen met wisselende elektrische velden op te sluiten [6, 7]. De quadrupool-massafilter van Paul is het hart van veel tandeminstrumenten. Tussen vier staven staat een potentiaal

$$
\Phi(x,y,t) = \big(U + V\cos\Omega t\big)\,\frac{x^2 - y^2}{r_0^2}
$$

De bewegingsvergelijking in $x$ wordt, met $\xi = \Omega t/2$, de **Mathieu-vergelijking**:

$$
\frac{d^2x}{d\xi^2} + \big(a - 2q\cos 2\xi\big)\,x = 0, \qquad a = \frac{8eU}{m r_0^2\Omega^2}, \quad q = \frac{4eV}{m r_0^2\Omega^2}
$$

Of een ion stabiel door de staven vliegt, hangt alleen af van het paar $(a, q)$. Wiskundig is het de vraag of de oplossing begrensd blijft. Dat bepaal je met de **monodromiematrix** $\mathbf{M}$, die de toestand $(x, \dot{x})$ over één periode doorgeeft. De oplossing is stabiel als $|\operatorname{Tr}\mathbf{M}| < 2$, want de eigenwaarden van $\mathbf{M}$ liggen dan op de eenheidscirkel. Dit is dezelfde matrixalgebra als in hoofdstuk 74, nu toegepast op de tijd.

![Figuur 77.2. Het stabiliteitsdiagram van de quadrupool, numeriek berekend met de monodromiematrix. Alleen ionen binnen het blauwe gebied vliegen door. Een scan langs een rechte lijn a/q = 2U/V laat telkens één smalle massaband door.](figuren/th02_mathieu_stabiliteit.png)

Omdat $a$ en $q$ omgekeerd evenredig zijn met $m$, liggen alle massa's op één rechte lijn door de oorsprong. De helling hangt af van $U/V$. Door $U$ en $V$ samen op te voeren, schuift de lijn van massa's door de top van het stabiliteitsgebied, en komt telkens één massa door. De resolutie hangt af van hoe dicht de lijn bij de top komt. In een tandeminstrument (triple quadrupool of Q-TOF) selecteert de eerste quadrupool de precursor. Een botsingscel breekt hem, en een tweede analysator meet de fragmenten.

**Gat in ons model.** De isolatiebreedte van de eerste quadrupool is eindig, typisch 1 tot 4 Da. Een naburig ion, zoals een co-eluerende stof of een isotoop, gaat mee de botsingscel in. Het resultaat is een **chimerisch** spectrum met fragmenten van twee stoffen (hoofdstuk 65).

**Toets.** Een kenmerk voor het aandeel fragmenten dat met *geen* subformule van de kandidaat verklaarbaar is. Een hoog aandeel wijst op chimerie, en dan moet de bibliotheekgelijkenis minder zwaar wegen.

## Zachte ionisatie: Fenn en Tanaka

John Fenn en Koichi Tanaka (Nobelprijs voor de Scheikunde 2002) maakten het mogelijk om grote, kwetsbare moleculen heel te ioniseren. Fenn deed dat met elektrospray-ionisatie (ESI) [8], Tanaka met zachte laserdesorptie [9]. Bij ESI wordt een oplossing door een geladen capillair verneveld. Druppels verdampen tot de oppervlaktespanning de afstoting van de ladingen niet meer aankan: de **Rayleighlimiet**.

$$
q_{\mathrm{R}} = 8\pi\sqrt{\varepsilon_0\,\gamma\,r^3}
$$

Hier is $\gamma$ de oppervlaktespanning en $r$ de straal van de druppel. Boven die limiet splitst de druppel, tot uiteindelijk losse ionen overblijven. Welk ion ontstaat, hangt af van de **protonaffiniteit**: het proton gaat naar de meest basische plaats, $\mathrm{PA} = -\Delta H$ van $\mathrm{M} + \mathrm{H}^+ \to [\mathrm{M+H}]^+$. Natriumionen in het oplosmiddel geven $[\mathrm{M+Na}]^+$, ammonium geeft $[\mathrm{M+NH_4}]^+$.

**Gevolg voor de fragmentatie.** Bij $[\mathrm{M+H}]^+$ kan het proton door het molecuul "migreren" naar een plaats waar het een binding verzwakt: het *mobiele-protonmodel*. Bij $[\mathrm{M+Na}]^+$ zit de lading vast aan een zuurstof, en zijn er veel minder breuken (figuur 76.2). Het adduct is dus een latente variabele die de hele afbeelding van structuur naar spectrum verandert (hoofdstuk 73).

**Gat in ons model.** De rangschikker krijgt het adduct mee als categorie. Het fragmentmodel gebruikt echter één set breukregels voor alle adducten.

**Toets.** Breukregels per adduct, met minder breuken voor natriumadducten en ladingsbehoud op de zuurstof. Vergelijk de fragmentverklaring per adductgroep op het ontwikkeldeel.

## Isotopen: de binomiale vingerafdruk van de formule

Astons isotopen geven elk molecuul een vast patroon. Koolstof is voor 98,93% $^{12}\mathrm{C}$ en voor 1,07% $^{13}\mathrm{C}$. Een molecuul met $n$ koolstofatomen heeft $k$ zware atomen volgens de binomiale verdeling:

$$
P(k) = \binom{n}{k}\,p^{k}(1-p)^{n-k}, \qquad p = 0{,}0107, \qquad \frac{P(1)}{P(0)} = \frac{n\,p}{1-p} \approx 1{,}1\% \times n_{\mathrm{C}}
$$

Voor meer elementen tegelijk is het patroon een **convolutie** van de patronen per element. In de taal van hoofdstuk 74 is dat een product van polynomen: de genererende functie van het molecuul is $G(x) = \prod_{e}\big(\sum_{i} p_{e,i}\,x^{\Delta m_{e,i}}\big)^{n_e}$. Chloor ($^{35}\mathrm{Cl}{:}\,^{37}\mathrm{Cl} \approx 3{:}1$) en zwavel ($^{34}\mathrm{S}$, 4,25%) laten een opvallende M+2-piek achter.

![Figuur 77.3. Isotopenpatronen uit de binomiale verdeling. Een klein molecuul heeft een M+1 van ongeveer 11%, een groot natuurproduct van ruim 40%, en chloor en zwavel geven een sterke M+2.](figuren/th05_isotopen.png)

**Gat in ons model.** Filter E1b verwijderde isotooppieken als "ruis" (hoofdstuk 49). De theorie zegt het omgekeerde: de verhouding M+1/M bevat het aantal koolstofatomen, en M+2 verraadt Cl, Br of S. Dat is informatie over de formule die geen bibliotheek nodig heeft.

**Toets.** Een kenmerk voor de schatting van het aantal koolstofatomen, $\hat{n}_{\mathrm{C}} = (1-p)/p \cdot I_{M+1}/I_M$, per fragmentpiek waar de isotoop zichtbaar is. Vergelijk die met het aantal koolstofatomen in de subformule van de kandidaat.

## De chemische binding: van Schrödinger tot Pauling

### De golfvergelijking en de scheiding van kern en elektron

Erwin Schrödinger en Paul Dirac (Nobelprijs voor de Natuurkunde 1933) gaven de mechanica van elektronen in moleculen [10, 11]. De tijdonafhankelijke Schrödingervergelijking is een eigenwaardeprobleem:

$$
\hat{H}\,\Psi = E\,\Psi, \qquad \hat{H} = -\sum_i\frac{\hbar^2}{2m_e}\nabla_i^2 - \sum_A\frac{\hbar^2}{2M_A}\nabla_A^2 + \sum_{i<j}\frac{e^2}{4\pi\varepsilon_0 r_{ij}} - \sum_{i,A}\frac{Z_Ae^2}{4\pi\varepsilon_0 r_{iA}} + \sum_{A<B}\frac{Z_AZ_Be^2}{4\pi\varepsilon_0 R_{AB}}
$$

Max Born (Nobelprijs voor de Natuurkunde 1954) gaf de interpretatie: $|\Psi|^2$ is een kansdichtheid [12]. Dat is de regel van Born uit hoofdstuk 75. Born en Oppenheimer lieten zien dat de kernen zo veel zwaarder zijn dan de elektronen dat je ze kunt scheiden [13]. Eerst los je de elektronen op bij vaste kernposities. Dat geeft een **potentiaaloppervlak** $V(\mathbf{R})$, waarover de kernen bewegen. Fragmentatie is beweging over dat oppervlak, van een dal (het molecuul) over een bergpas (de overgangstoestand) naar een ander dal (de fragmenten).

### De Morsepotentiaal: een binding die kan breken

Voor één binding is de Morsepotentiaal de klassieke benadering [14]:

$$
V(r) = D_e\left(1 - e^{-a(r-r_e)}\right)^2, \qquad E_v = \hbar\omega\left(v+\tfrac{1}{2}\right) - \frac{\left[\hbar\omega\left(v+\tfrac{1}{2}\right)\right]^2}{4D_e}, \qquad \omega = a\sqrt{\frac{2D_e}{\mu}}
$$

Anders dan de harmonische oscillator kan de Morse-oscillator breken. Boven $D_e$ is er geen gebonden toestand meer. De trillingsniveaus liggen naar boven toe steeds dichter, en er zijn er eindig veel. De energie die nodig is om de binding te breken vanuit de grondtoestand, de **bindingsdissociatie-energie** $D_0 = D_e - \tfrac{1}{2}\hbar\omega + \ldots$, bepaalt welke binding in het spectrum het eerst breekt.

![Figuur 77.4. De Morsepotentiaal met trillingsniveaus. De bindingsenergie D₀ is de afstand van het laagste niveau tot de dissociatiegrens. Naar boven toe liggen de niveaus steeds dichter; boven Dₑ breekt de binding.](figuren/th03_morse.png)

### Pauling, Mulliken, Fukui en Hoffmann: waarom deze binding breekt

Linus Pauling (Nobelprijs voor de Scheikunde 1954) verklaarde de binding met hybridisatie en resonantie, en gaf de elektronegativiteit als maat voor ladingsverdeling [15]. Robert Mulliken (1966) ontwikkelde de moleculaire-orbitaaltheorie. Kenichi Fukui en Roald Hoffmann (1981) lieten zien dat reacties vooral worden bepaald door de **grensorbitalen**: de hoogste bezette (HOMO) en de laagste onbezette (LUMO) [16, 17].

Voor massaspectra betekent dat twee soorten breuk:

- **Ladingsgestuurd.** De positieve lading (het proton) verzwakt een naburige binding. Er volgt een heterolytische breuk met een neutraal verlies, zoals water bij een hydroxylgroep of $\mathrm{CO_2}$ bij een carbonzuur.
- **Ladingsonafhankelijk.** Bij hoge energie breken ook bindingen ver van de lading, vaak via herschikkingen met een cyclische overgangstoestand. Woodward en Hoffmann gaven de regels voor welke cyclische herschikkingen "toegestaan" zijn [17]. Een bekend voorbeeld in massaspectra is de McLafferty-herschikking.

**Gat in ons model.** Het fragmentmodel (hoofdstuk 52) telt breuken van 1 en 2 bindingen met een vaste weging. Het weet niets van bindingsenergie, lading of herschikkingsregels.

**Toets.** Weeg elke breuk met een geschatte $D_0$ uit een tabel van bindingstypen (Pauling-energieën) en met de afstand tot de geprotoneerde plaats. Vergelijk dat op het verse panel met de huidige ongewogen telling.

## Hoe snel breekt een ion: van Arrhenius naar RRKM

### Arrhenius en Eyring

Svante Arrhenius (Nobelprijs voor de Scheikunde 1903) vond dat reactiesnelheden exponentieel afhangen van de temperatuur [18]:

$$
k(T) = A\,e^{-E_a/k_BT}
$$

Eyring gaf er met de theorie van de overgangstoestand een statistische basis voor [19]. In massaspectrometrie is er echter geen temperatuur. Het ion vliegt geïsoleerd door vacuüm met een vaste hoeveelheid interne energie $E$. De vraag is dus niet "hoe snel bij temperatuur $T$", maar "hoe snel bij energie $E$".

### De quasi-evenwichtstheorie en RRKM

Rosenstock, Wallenstein, Wahrhaftig en Eyring beantwoordden die vraag in 1952 speciaal voor massaspectra, met de *quasi-evenwichtstheorie* [20]. Rudolph Marcus (Nobelprijs voor de Scheikunde 1992, voor zijn theorie van elektronenoverdracht) gaf in hetzelfde jaar de kwantumversie: de RRKM-theorie [21]. De snelheid waarmee een ion met energie $E$ via een kanaal met drempel $E_0$ uiteenvalt, is

$$
k(E) = \frac{\sigma\,N^{\ddagger}(E - E_0)}{h\,\rho(E)}
$$

Hier is $N^{\ddagger}$ het aantal toestanden van de overgangstoestand onder de beschikbare energie, $\rho(E)$ de toestandsdichtheid van het ion, $h$ de constante van Planck en $\sigma$ een symmetriegetal. In de klassieke benadering met $s$ oscillatoren wordt dat de RRK-formule:

$$
k(E) \approx \nu\left(1 - \frac{E_0}{E}\right)^{s-1}
$$

Twee eigenschappen volgen hieruit direct, en beide zijn in de wedstrijddata te zien.

1. **De kinetische verschuiving.** Een groot molecuul heeft veel oscillatoren ($s$ groot), en dan is $(1 - E_0/E)^{s-1}$ klein tenzij $E \gg E_0$. Het ion moet dus veel meer energie hebben dan de drempel om binnen de meettijd van microseconden te breken. Grote natuurproducten hebben daarom hogere botsingsenergieën nodig.
2. **Concurrentie tussen kanalen.** Een herschikking heeft vaak een lage drempel maar een "strakke" overgangstoestand (kleine $\nu$). Een directe breuk heeft een hogere drempel maar een "losse" overgangstoestand (grote $\nu$). De curves $k(E)$ kruisen elkaar. Bij lage energie wint de herschikking, bij hoge energie de directe breuk.

![Figuur 77.5. Links de RRK-snelheden van twee kanalen: de herschikking A met lage drempel en de directe breuk B met hoge drempel en losse overgangstoestand. Ze kruisen binnen het meetvenster. Rechts de afbraakcurve: bij lage botsingsenergie domineert fragment A, bij hoge B.](figuren/th04_rrkm_afbraak.png)

**Van labenergie naar interne energie.** Bij een botsing met een gasatoom van massa $m_g$ is alleen de energie in het zwaartepuntstelsel beschikbaar:

$$
E_{\mathrm{cm}} = E_{\mathrm{lab}}\cdot\frac{m_g}{m_g + m_{\mathrm{ion}}}
$$

Met stikstof ($m_g = 28$) op een ion van 300 Da komt maar 8,5% van de labenergie beschikbaar. Daarom worden energiereeksen per massa geschaald, en daarom lijken 20 eV op een klein ion en 60 eV op een groot ion soms op elkaar.

**Dit verklaart de energiereeksen in de test.** Figuur 58.1 liet zien dat de precursoroverleving daalt van 32% naar 0% bij stijgende energie. Bij verschillende energieën verschijnen andere fragmenten. Dat is geen ruis, maar de RRKM-concurrentie van figuur 77.5. Een spectrum bij één energie is één doorsnede van de afbraakcurve. Drie energieën geven drie punten op die curve, en daarmee informatie over de **drempels** $E_0$ van de kanalen: fysica van het molecuul zelf.

**Gat in ons model.** Geen enkel model gebruikt de afbraakcurve als geheel. Elk spectrum wordt los gescoord, of de spectra worden samengevoegd.

**Toets.** Dit is toets T4 (energiekenmerken) en T3 (experts per energie). De theorie levert concrete kenmerken:

- de energie waarbij de precursor voor de helft is afgebroken ($E_{1/2}$), een maat voor de laagste drempel;
- het verschijningsenergieprofiel per fragment;
- de vraag of het profiel van een fragment past bij een herschikking (vroeg, en daarna afnemend) of bij een directe breuk (laat, en daarna stijgend).

### Femtochemie en attoseconden

Ahmed Zewail (Nobelprijs voor de Scheikunde 1999) maakte met femtoseconde-lasers de beweging van atomen tijdens een reactie zichtbaar [22]. Een bindingstrilling duurt 10 tot 100 femtoseconden. Een ion in de botsingscel heeft microseconden, tien miljard keer zo lang. Dat bevestigt de aanname van RRKM: de energie verdeelt zich over alle trillingen (randomisatie) voordat de binding breekt. Pierre Agostini, Ferenc Krausz en Anne L'Huillier (Nobelprijs voor de Natuurkunde 2023) gingen naar attoseconden, de tijdschaal van elektronen. Voor ons is de les een hiërarchie van tijdschalen:

$$
\tau_{\mathrm{elektron}}\sim 10^{-16}\,\mathrm{s} \;\ll\; \tau_{\mathrm{trilling}}\sim 10^{-14}\,\mathrm{s} \;\ll\; \tau_{\mathrm{randomisatie}}\sim 10^{-12}\,\mathrm{s} \;\ll\; \tau_{\mathrm{meting}}\sim 10^{-5}\,\mathrm{s}
$$

Deze scheiding van tijdschalen rechtvaardigt de keten van modellen die we gebruiken. Eerst de elektronen (Born–Oppenheimer), dan de binding (Morse), dan de statistiek (RRKM), en ten slotte de meting.

## Rekenende chemie: Kohn, Pople en de multischaalmodellen

Walter Kohn en John Pople (Nobelprijs voor de Scheikunde 1998) maakten de Schrödingervergelijking rekenbaar voor echte moleculen. De **dichtheidsfunctionaaltheorie** (DFT) van Kohn steunt op twee stellingen van Hohenberg en Kohn [23]. De grondtoestand wordt volledig bepaald door de elektronendichtheid $n(\mathbf{r})$, en de energie is een functionaal van die dichtheid die bij de juiste dichtheid minimaal is. Kohn en Sham vervingen het veeldeeltjesprobleem door één-deeltjesvergelijkingen [24]:

$$
\left[-\frac{\hbar^2}{2m_e}\nabla^2 + v_{\mathrm{ext}}(\mathbf{r}) + \int\frac{e^2\,n(\mathbf{r}')}{4\pi\varepsilon_0|\mathbf{r}-\mathbf{r}'|}\,d\mathbf{r}' + v_{\mathrm{xc}}[n](\mathbf{r})\right]\phi_i(\mathbf{r}) = \varepsilon_i\,\phi_i(\mathbf{r}), \qquad n(\mathbf{r}) = \sum_i|\phi_i(\mathbf{r})|^2
$$

Alle onbekende veeldeeltjesfysica zit in de uitwisselings-correlatiepotentiaal $v_{\mathrm{xc}}$. Pople maakte er met gestandaardiseerde basissets en programma's een werktuig van voor elke chemicus.

Martin Karplus, Michael Levitt en Arieh Warshel (Nobelprijs voor de Scheikunde 2013) koppelden quantummechanica en klassieke mechanica in **multischaalmodellen** [25]. Het chemisch actieve deel wordt quantummechanisch berekend, de omgeving klassiek. Dat is precies de structuur die een fysisch voorwaarts spectrummodel nodig heeft. De binding die breekt en de lading vragen quantummechanica. Het grootste deel van het molecuul kan met een eenvoudiger model.

**Gat in ons model, en een concrete oplossing.** DFT kan voor elke kandidaat de bindingsdissociatie-energieën en de protonaffiniteit per plaats berekenen. Met RRKM geeft dat een voorspelde afbraakcurve per kandidaat, die je kunt vergelijken met de drie gemeten energieën. Dat is het meest fysische herkenningspad dat er is: **theorie in plaats van bibliotheek**, zoals de eigenaar vraagt.

Het rekenwerk is groot. Een DFT-berekening per kandidaat kost minuten tot uren, en een massavenster telt duizenden kandidaten. Daarom hoort dit pad bij de server (backlog G5), met drie versnellingen:

- **voorselectie** met de JEPA-inbedding (G7), zodat alleen de beste tientallen kandidaten worden doorgerekend;
- **semi-empirische methoden** in plaats van volledige DFT;
- **een geleerd surrogaat**: een netwerk dat DFT-energieën voorspelt, getraind op een kleine set doorgerekende moleculen.

Hoofdstuk 75 liet zien dat een quantumcomputer met VQE ditzelfde eigenwaardeprobleem op termijn exact kan oplossen.

## Scheiding vóór de meting: Martin en Synge

Archer Martin en Richard Synge (Nobelprijs voor de Scheikunde 1952) vonden de partitiechromatografie [26]. Ze introduceerden het begrip theoretische schotel: een kolom gedraagt zich als $N$ opeenvolgende evenwichtsstappen, en de piekbreedte schaalt als $\sigma_t = t_R/\sqrt{N}$. De retentietijd $t_R$ hangt af van de verdelingscoëfficiënt $K$ tussen de stationaire en de mobiele fase, en dus van polariteit en grootte van het molecuul.

**Wat dat voor de wedstrijd betekent.** De testdata bevatten geen retentietijd. Een hele bron van onafhankelijke informatie, die in de praktijk vaak isomeren scheidt, ontbreekt dus. Wel is de ionmobiliteit van timsTOF-instrumenten verwant: de botsingsdoorsnede $\Omega$ volgt uit de Mason-Schampvergelijking (hoofdstuk 69). Ook die ontbreekt in de wedstrijdinvoer. Zonder deze twee scheidingsdimensies moet alle onderscheid tussen isomeren uit de fragmentatie komen. Dat verklaart mede waarom klasse 2 zo moeilijk is.

## Informatie en entropie: Boltzmann, Gibbs en Shannon

Geen van drieën kreeg een Nobelprijs, maar hun theorie zit onder alles hierboven. Boltzmann verbond entropie met het aantal microtoestanden, $S = k_B\ln W$. Gibbs gaf de algemene vorm $S = -k_B\sum_i p_i\ln p_i$. Shannon toonde in 1948 dat dezelfde vorm de informatie-inhoud van een bericht meet [27]:

$$
H(X) = -\sum_x p(x)\log_2 p(x), \qquad I(X;Y) = H(X) - H(X\mid Y)
$$

De spectrale entropie van hoofdstuk 74 is letterlijk de Shannonentropie van het genormaliseerde spectrum. De toestandsdichtheid $\rho(E)$ in RRKM is Boltzmanns $W$ bij vaste energie.

**Een identificatiegrens.** Het verband geeft ook een grens. Stel dat een venster $N$ kandidaten bevat. Om de juiste uniek te benoemen, moet het spectrum minstens $\log_2 N$ bits wederzijdse informatie over de structuur bevatten:

$$
I(\text{spectrum};\,\text{structuur}) \ge \log_2 N \approx \log_2 10^4 \approx 13{,}3 \text{ bit}
$$

Twee isomeren die vrijwel hetzelfde spectrum geven (figuur 49.4, cosinus 0,94), delen het grootste deel van hun informatie. Dan is de voorwaardelijke entropie $H(\text{structuur}\mid\text{spectrum})$ niet nul, en is geen enkel model zeker. Hoofdstuk 59 werkt deze identificeerbaarheid verder uit. De praktische les is dat elke extra, *onafhankelijke* informatiebron, zoals een energiereeks, het isotopenpatroon of een prior, de grens verlaagt.

## Lerende systemen: Hopfield, Hinton en AlphaFold

John Hopfield en Geoffrey Hinton (Nobelprijs voor de Natuurkunde 2024) legden met natuurkundige ideeën de basis van neurale netwerken. Hopfield beschreef een netwerk als een fysisch systeem met een energiefunctie [28]:

$$
E(\mathbf{s}) = -\tfrac{1}{2}\sum_{i,j}w_{ij}\,s_i\,s_j - \sum_i\theta_i s_i = -\tfrac{1}{2}\,\mathbf{s}^\top\mathbf{W}\mathbf{s} - \boldsymbol{\theta}^\top\mathbf{s}
$$

Herinneringen zijn de minima van $E$. Een verstoorde invoer rolt naar het dichtstbijzijnde minimum: herstel uit een onvolledig signaal, precies wat een bibliotheekzoektocht doet. Hinton maakte er met Ackley en Sejnowski een stochastisch model van, de **Boltzmannmachine**, met $P(\mathbf{s})\propto e^{-E(\mathbf{s})/T}$ [29]. Met Rumelhart en Williams maakte hij de **terugpropagatie** van fouten populair, waarmee alle netwerken in dit project worden getraind [30]:

$$
\frac{\partial\mathcal{L}}{\partial\mathbf{W}^{(l)}} = \boldsymbol{\delta}^{(l)}\,\mathbf{h}^{(l-1)\top}, \qquad \boldsymbol{\delta}^{(l)} = \left(\mathbf{W}^{(l+1)\top}\boldsymbol{\delta}^{(l+1)}\right)\odot\phi'\!\left(\mathbf{z}^{(l)}\right)
$$

De gradiënt van een laag is een uitproduct van de fout van die laag met de activatie van de laag ervoor. De fout reist terug via de getransponeerde gewichtsmatrices. Dit is de matrixalgebra van hoofdstuk 74, omgekeerd doorlopen.

David Baker, Demis Hassabis en John Jumper (Nobelprijs voor de Scheikunde 2024) losten met AlphaFold en eiwitontwerp een omgekeerd probleem op dat lijkt op het onze: van een lineaire code (de aminozuurvolgorde) naar een driedimensionale structuur [31]. Drie lessen zijn overdraagbaar:

- **Co-evolutie als extra informatiebron.** AlphaFold haalt veel informatie uit verwante sequenties, het meervoudige alignment. Ons equivalent is de energiereeks en de biologische familie (hoofdstuk 66).
- **Fysische beperkingen in het netwerk.** Geometrische invariantie en afstandsbeperkingen zitten in de architectuur. Ons equivalent is formuleconsistentie en het massadefect als harde beperking.
- **Betrouwbaarheid per voorspelling.** AlphaFold geeft per residu een betrouwbaarheidsscore (pLDDT). Ons equivalent zijn de antwoordbanden per klasse (hoofdstuk 52 en 57).

## Verstrengeling bewezen, qubits gebouwd

Alain Aspect, John Clauser en Anton Zeilinger (Nobelprijs voor de Natuurkunde 2022) toonden experimenteel aan dat verstrengeling echt is [32, 33, 34]. De toets is de CHSH-ongelijkheid. Voor twee meetrichtingen per kant ($a, a'$ en $b, b'$) en correlaties $E$ geldt in elke lokaal-realistische theorie

$$
S = E(a,b) - E(a,b') + E(a',b) + E(a',b'), \qquad |S|_{\mathrm{klassiek}} \le 2, \qquad |S|_{\mathrm{quantum}} \le 2\sqrt{2}
$$

Voor de Belltoestand $|\Phi^+\rangle$ uit hoofdstuk 75 is de correlatie $E(\varphi) = -\cos\varphi$. Bij de juiste hoeken geeft dat $|S| = 2\sqrt{2}\approx 2{,}83$. De experimenten vonden waarden boven 2, en sloten zo elke verklaring met verborgen lokale variabelen uit.

![Figuur 77.6. Links Grovers zoekalgoritme voor 10⁴ kandidaten: na ongeveer 78 iteraties is de juiste kandidaat bijna zeker, tegen gemiddeld 5.000 klassieke controles. Rechts de quantumcorrelatie −cos φ tegen een lokaal-realistisch model; het verschil is wat de CHSH-toets meet.](figuren/th06_grover_chsh.png)

John Clarke, Michel Devoret en John Martinis (Nobelprijs voor de Natuurkunde 2025) lieten zien dat een elektrisch circuit met een Josephsonjunctie zich als één quantumobject gedraagt, met gekwantiseerde energieniveaus en tunneling [35]. Dat is de basis van de supergeleidende qubits waarmee quantumcomputers nu worden gebouwd. Serge Haroche en David Wineland (Nobelprijs voor de Natuurkunde 2012) deden hetzelfde met fotonen en ingevangen ionen. Die ionen worden opgesloten met de valtechniek van Paul uit het begin van dit hoofdstuk. Zo sluit de cirkel: de natuurkunde die ionen in een massaspectrometer stuurt, stuurt ook de qubits van een quantumcomputer.

## Eerlijk verdelen: Shapley en de attributie

Lloyd Shapley (Nobelprijs voor de Economie 2012, met Alvin Roth) gaf in 1953 de enige verdeling van een gezamenlijke winst die aan vier redelijke eisen voldoet [36]: efficiëntie, symmetrie, nulspeler en additiviteit.

$$
\phi_i(v) = \sum_{S\subseteq N\setminus\{i\}}\frac{|S|!\,(|N|-|S|-1)!}{|N|!}\Big(v(S\cup\{i\}) - v(S)\Big)
$$

Voor twee spelers wordt dit de formule uit hoofdstuk 49 en 74. Dat de attributie van V4 Shapley-waarden gebruikt, is dus geen willekeurige keuze. Het is de enige verdeling die de interactie (+0,280 in klasse 1) eerlijk over bibliotheek en vertrouwen verdeelt.

## Synthese: wat de gevestigde theorie over ons model zegt

| Theorie (Nobelprijs) | Kernformule | Relatie met de chemie | Gat in ons model | Toets die het dicht |
|---|---|---|---|---|
| Massaspectrograaf (Thomson 1906, Aston 1922) | $m/q = r^2B^2/2U$ | precursor = $(M+m_{\mathrm{add}})/z$ | adduct- en ladingsfouten verklaren de 23 missers | precursorintegriteit (H60), T10 |
| Massadefect (Einstein, Kendrick) | $\Delta m = E_b/c^2$, KMD | elementsamenstelling per fragment | rangschikker gebruikt het massadefect niet expliciet | formuleconsistentie als harde beperking (H72) |
| Quadrupool (Paul 1989) | Mathieu, $\lvert\operatorname{Tr}\mathbf{M}\rvert<2$ | isolatiebreedte → chimerische spectra | geen chimeriekenmerk | aandeel onverklaarde fragmenten (H65) |
| Elektrospray (Fenn, Tanaka 2002) | $q_R = 8\pi\sqrt{\varepsilon_0\gamma r^3}$, protonaffiniteit | adduct bepaalt de breuken | één set breukregels voor alle adducten | breukregels per adduct (H73) |
| Isotopen (Aston) | $P(k)=\binom{n}{k}p^k(1-p)^{n-k}$ | M+1 telt koolstof, M+2 verraadt Cl/S | E1b gooide isotopen weg | $\hat{n}_{\mathrm{C}}$-kenmerk per fragment |
| Binding (Schrödinger 1933, Born 1954, Pauling 1954, Fukui/Hoffmann 1981) | Morse, $D_0$, grensorbitalen | welke binding breekt, lading- of herschikkingsgestuurd | breuken ongewogen | weging met $D_0$ en afstand tot de lading |
| Snelheidstheorie (Arrhenius 1903, Marcus 1992; QET 1952) | $k(E)=\sigma N^{\ddagger}/h\rho$ | afbraakcurve, kinetische verschuiving, kanaalconcurrentie | energiereeks niet als curve gebruikt | T3/T4: $E_{1/2}$, verschijningsprofielen |
| Femtochemie (Zewail 1999, attoseconde 2023) | tijdschaalhiërarchie | rechtvaardigt de modelketen | – | – |
| DFT en multischaal (Kohn/Pople 1998, Karplus/Levitt/Warshel 2013) | Kohn-Sham | $D_0$ en protonaffiniteit per kandidaat | geen fysisch voorwaarts model | G5 met G7-voorselectie |
| Chromatografie (Martin/Synge 1952) | $\sigma_t = t_R/\sqrt{N}$ | scheidt isomeren vóór de meting | ontbreekt in de wedstrijdinvoer | – (gegeven) |
| Informatietheorie (Shannon) | $I \ge \log_2 N$ | identificeerbaarheidsgrens | – | onafhankelijke bronnen toevoegen |
| Neurale netwerken (Hopfield/Hinton 2024), AlphaFold (2024) | energiefunctie, terugpropagatie | herstel uit onvolledig signaal | betrouwbaarheid per voorspelling nog grof | antwoordbanden per klasse |
| Verstrengeling (Aspect/Clauser/Zeilinger 2022), qubits (2025) | CHSH, $2\sqrt{2}$ | – | – | VQE op termijn (H75) |
| Shapley (2012) | Shapley-waarde | eerlijke attributie | – | gebruikt in H49 |

Van boven naar beneden gelezen geeft de tabel een onderzoeksagenda die volledig uit gevestigde theorie volgt. Van de veertien regels wijzen er acht op een concreet kenmerk dat ons model mist. Vijf daarvan zijn met de bestaande data en zonder nieuwe bibliotheek te bouwen: massadefect- en formuleconsistentie, het isotopenkenmerk, breukregels per adduct, weging van breuken met bindingsenergie, en de afbraakcurve. Dat is de route die hoofdstuk 47 "theorie boven bibliotheek" noemde, nu met de natuurkunde erbij.

## Bronnen bij dit hoofdstuk

Bij elke bron staat, waar van toepassing, de Nobelprijs van de (eerste) auteur.

1. Thomson, J.J. (1897). Cathode rays. *Philosophical Magazine* 44, 293–316. (Natuurkunde 1906)
2. Thomson, J.J. (1913). Rays of positive electricity. *Proceedings of the Royal Society A* 89, 1–20. (Natuurkunde 1906)
3. Aston, F.W. (1919). A positive ray spectrograph. *Philosophical Magazine* 38, 707–714. (Scheikunde 1922)
4. Einstein, A. (1905). Ist die Trägheit eines Körpers von seinem Energieinhalt abhängig? *Annalen der Physik* 18, 639–641. (Natuurkunde 1921)
5. Kendrick, E. (1963). A mass scale based on CH₂ = 14.0000 for high resolution mass spectrometry of organic compounds. *Analytical Chemistry* 35, 2146–2154.
6. Paul, W. & Steinwedel, H. (1953). Ein neues Massenspektrometer ohne Magnetfeld. *Zeitschrift für Naturforschung A* 8, 448–450. (Natuurkunde 1989)
7. Paul, W. (1990). Electromagnetic traps for charged and neutral particles (Nobellezing). *Reviews of Modern Physics* 62, 531–540. (Natuurkunde 1989)
8. Fenn, J.B., Mann, M., Meng, C.K., Wong, S.F. & Whitehouse, C.M. (1989). Electrospray ionization for mass spectrometry of large biomolecules. *Science* 246, 64–71. (Scheikunde 2002)
9. Tanaka, K. et al. (1988). Protein and polymer analyses up to m/z 100 000 by laser ionization time-of-flight mass spectrometry. *Rapid Communications in Mass Spectrometry* 2, 151–153. (Scheikunde 2002)
10. Schrödinger, E. (1926). Quantisierung als Eigenwertproblem. *Annalen der Physik* 79, 361–376. (Natuurkunde 1933)
11. Dirac, P.A.M. (1939). A new notation for quantum mechanics. *Mathematical Proceedings of the Cambridge Philosophical Society* 35, 416–418. (Natuurkunde 1933)
12. Born, M. (1926). Zur Quantenmechanik der Stoßvorgänge. *Zeitschrift für Physik* 37, 863–867. (Natuurkunde 1954)
13. Born, M. & Oppenheimer, R. (1927). Zur Quantentheorie der Molekeln. *Annalen der Physik* 84, 457–484. (Born: Natuurkunde 1954)
14. Morse, P.M. (1929). Diatomic molecules according to the wave mechanics. II. Vibrational levels. *Physical Review* 34, 57–64.
15. Pauling, L. (1931). The nature of the chemical bond. *Journal of the American Chemical Society* 53, 1367–1400. (Scheikunde 1954)
16. Fukui, K., Yonezawa, T. & Shingu, H. (1952). A molecular orbital theory of reactivity in aromatic hydrocarbons. *Journal of Chemical Physics* 20, 722–725. (Scheikunde 1981)
17. Woodward, R.B. & Hoffmann, R. (1965). Stereochemistry of electrocyclic reactions. *Journal of the American Chemical Society* 87, 395–397. (Woodward: Scheikunde 1965; Hoffmann: Scheikunde 1981)
18. Arrhenius, S. (1889). Über die Reaktionsgeschwindigkeit bei der Inversion von Rohrzucker durch Säuren. *Zeitschrift für physikalische Chemie* 4, 226–248. (Scheikunde 1903)
19. Eyring, H. (1935). The activated complex in chemical reactions. *Journal of Chemical Physics* 3, 107–115.
20. Rosenstock, H.M., Wallenstein, M.B., Wahrhaftig, A.L. & Eyring, H. (1952). Absolute rate theory for isolated systems and the mass spectra of polyatomic molecules. *Proceedings of the National Academy of Sciences* 38, 667–678.
21. Marcus, R.A. (1952). Unimolecular dissociations and free radical recombination reactions. *Journal of Chemical Physics* 20, 359–364. (Scheikunde 1992)
22. Zewail, A.H. (2000). Femtochemistry: atomic-scale dynamics of the chemical bond. *Journal of Physical Chemistry A* 104, 5660–5694. (Scheikunde 1999)
23. Hohenberg, P. & Kohn, W. (1964). Inhomogeneous electron gas. *Physical Review* 136, B864–B871. (Kohn: Scheikunde 1998)
24. Kohn, W. & Sham, L.J. (1965). Self-consistent equations including exchange and correlation effects. *Physical Review* 140, A1133–A1138. (Kohn: Scheikunde 1998)
25. Warshel, A. & Levitt, M. (1976). Theoretical studies of enzymic reactions. *Journal of Molecular Biology* 103, 227–249. (Scheikunde 2013)
26. Martin, A.J.P. & Synge, R.L.M. (1941). A new form of chromatogram employing two liquid phases. *Biochemical Journal* 35, 1358–1368. (Scheikunde 1952)
27. Shannon, C.E. (1948). A mathematical theory of communication. *Bell System Technical Journal* 27, 379–423.
28. Hopfield, J.J. (1982). Neural networks and physical systems with emergent collective computational abilities. *Proceedings of the National Academy of Sciences* 79, 2554–2558. (Natuurkunde 2024)
29. Ackley, D.H., Hinton, G.E. & Sejnowski, T.J. (1985). A learning algorithm for Boltzmann machines. *Cognitive Science* 9, 147–169. (Hinton: Natuurkunde 2024)
30. Rumelhart, D.E., Hinton, G.E. & Williams, R.J. (1986). Learning representations by back-propagating errors. *Nature* 323, 533–536. (Hinton: Natuurkunde 2024)
31. Jumper, J. et al. (2021). Highly accurate protein structure prediction with AlphaFold. *Nature* 596, 583–589. (Scheikunde 2024)
32. Clauser, J.F., Horne, M.A., Shimony, A. & Holt, R.A. (1969). Proposed experiment to test local hidden-variable theories. *Physical Review Letters* 23, 880–884. (Clauser: Natuurkunde 2022)
33. Aspect, A., Dalibard, J. & Roger, G. (1982). Experimental test of Bell's inequalities using time-varying analyzers. *Physical Review Letters* 49, 1804–1807. (Natuurkunde 2022)
34. Bouwmeester, D. et al. (1997). Experimental quantum teleportation. *Nature* 390, 575–579. (Zeilinger: Natuurkunde 2022)
35. Martinis, J.M., Devoret, M.H. & Clarke, J. (1985). Energy-level quantization in the zero-voltage state of a current-biased Josephson junction. *Physical Review Letters* 55, 1543–1546. (Natuurkunde 2025)
36. Shapley, L.S. (1953). A value for n-person games. In: *Contributions to the Theory of Games II*, Annals of Mathematics Studies 28, 307–317. (Economie 2012)
