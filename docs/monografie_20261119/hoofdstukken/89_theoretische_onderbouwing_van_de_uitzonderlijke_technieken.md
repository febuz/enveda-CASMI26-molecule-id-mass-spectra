# Theoretische onderbouwing van de uitzonderlijke technieken

**Zo leest u de technische afleidingen**

Elke techniek probeert één concreet probleem op te lossen. Een voorwaarts model vraagt of een structuur het gemeten spectrum kan verklaren. Een contrastief model leert welke spectra en structuren bij elkaar horen. Een kandidaatgenerator zoekt mogelijke antwoorden die nog niet in de lijst staan. Een validatieproef onderzoekt of een verbetering ook op andere moleculen standhoudt.

De volgende formules beschrijven deze taken precies. Zij maken ook zichtbaar waar een methode kan falen. Een model dat oefenlokvogels herkent aan hun herkomst kan bijvoorbeeld goed scoren zonder de moeilijke verschillen tussen echte moleculen te leren. Daarom koppelen we iedere afleiding aan de benodigde controle.

Hoofdstuk 88 catalogiseerde zestien technieken uit het openbare veld die wezenlijk anders zijn dan wat de publieke lijn doet en dan wat wij doen. Dit hoofdstuk geeft hun theoretische onderbouwing. Per techniek beantwoorden we drie vragen:

- **Werking:** waarom zou dit werken, en onder welke aannames?
- **Literatuur:** wat zegt de primaire literatuur erover?
- **Falen:** waar gaat het mis?

Verwijzingen tussen vierkante haken, zoals [7], wijzen naar de bronnenlijst aan het eind van het hoofdstuk. Van elke bron is daar vastgelegd hoe ze geverifieerd is. Waar een argument niet uit de literatuur komt maar uit standaard kansrekening, staat **"(eigen afleiding)"**. Wat we niet in een primaire bron konden bevestigen, staat als zodanig gemarkeerd.

## 1. Het gemeenschappelijke kader

**Wat de maat als identiteit telt.** De maat vergelijkt het eerste blok van de InChIKey (14 tekens). Volgens de InChI-specificatie codeert dat blok de constitutie: formule, connectiviteit, waterstofposities en lading. Stereochemie, isotopen en tautomere toestand staan in het tweede blok [70]. **Stereo-isomeren zijn voor de maat dus hetzelfde antwoord.** Dat heeft gevolgen voor elke techniek die negatieven of lokvogels gebruikt (paragraaf 3): een stereo-isomeer van de waarheid is geen negatief.

**Bayesiaans rangschikken.** Voor een testspectrum $x$ en een kandidatenlijst $C(x)$ is de posterior

$$
p(c\mid x)=\frac{p(x\mid c)\,p(c)}{\sum_{c'\in C(x)}p(x\mid c')\,p(c')} .
$$

De verwachte wederkerige rang van een volgorde $\omega$ is

$$
\mathbb E[\mathrm{RR}]=\sum_{k\le 25}\frac{p_{\omega(k)}}{k}.
$$

Dat is lineair in $p$, met gewichten $1/k$ die dalen in $k$. Volgens de herschikkingsongelijkheid is **sorteren op de posterior Bayes-optimaal** (eigen afleiding; de maat zelf komt uit TREC-8 [57]).

Elke techniek in hoofdstuk 88 is in dit kader te plaatsen. Ze verbetert ofwel de **likelihood** $p(x\mid c)$ (T1, T3, T7, T8, T12–T14), ofwel de **prior** $p(c)$ en de **lijst** $C(x)$ (T2, T10, T11). Of ze verbetert de **beslissing** onder een onzekere posterior (T4–T6), of de **meting** van al het voorgaande (T9 en de analyses).

**Het verdunningsmodel** van hoofdstuk 83 vatten we hier nog even samen, omdat het in drie paragrafen terugkomt. Een teruggevonden waarheid concurreert met $N$ andere kandidaten, die haar elk met kans $q$ verslaan. Dan is

$$
R=1+\mathrm{Bin}(N,q),\qquad \mathbb E[1/R]=\frac{1-(1-q)^{N+1}}{(N+1)\,q}
$$

met $\hat q\approx 0{,}0046$ voor het ongecorrigeerde T9-paneel (en $\hat q_{\mathrm{corr}}\approx 0{,}0219$ onder de productietrouwe herijking zonder COCONUT-vlag; zie de correctienoot in hoofdstuk 83, § 3).

*(Correctie 24-11: drie voorbehouden gelden voor alle verdere toepassingen van dit model in dit hoofdstuk. Ten eerste is $\mathbb E[1/R]$ hier de onafgekapte verwachte reciproque rang; MRR@25 telt een waarheid buiten rang 25 als nul, dus beide maten vallen alleen samen als $R\le 25$ vrijwel zeker is (voorbehoud Codex, bus #257). Ten tweede is de verhouding $\hat q_{\mathrm{corr}}/\hat q\approx 4{,}7$ geen causaal kenmerkeffect. Ten derde droegen de kenmerken rk en fusion nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de H2b/H2c-delta's met hoogstens 0,002. De conclusies blijven staan, maar het gaat om hergebruikte DEV-panelen zonder onafhankelijke bevestiging. Bron: AUDIT, "HX-00 result"; bus #257 en #282.)*

## 2. Generatieve tegenover discriminatieve training van een voorwaarts model (T1)

### 2.1 De ontbinding

Een voorwaarts model voorspelt het spectrum uit de structuur. Daarmee schat het de likelihood $p(x\mid G)$. Onder de regel van Bayes is de log-posterior van een kandidaat

$$
\log p(G\mid x)=\log p(x\mid G)+\log p(G)-\log p(x).
$$

Er zijn twee manieren om het model te trainen.

**Generatief** maximaliseert het $\log p(x\mid G^{\ast})$ voor de *ware* structuur $G^{\ast}$. Dat is precies de keuze in notebook 143220803. Het model leert dan alleen de spectrale term. Priors (documentatie, ouder, natuurproduct) kunnen er expliciet en afzonderlijk bij worden opgeteld.

**Discriminatief** traint het een softmax over de waarheid en een verzameling opgesomde isomeren $\mathcal E(G^{\ast})$:

$$
\mathcal L_{\mathrm{disc}}=-\log\frac{\exp s(x,G^{\ast})}{\sum_{G\in\{G^{\ast}\}\cup\mathcal E(G^{\ast})}\exp s(x,G)} .
$$

De optimale score van dit verlies is, op een constante na (eigen afleiding),

$$
s^{\ast}(x,G)=\log p(x\mid G)+\log\pi_{\mathcal E}(G)
$$

Hier is $\pi_{\mathcal E}(G)$ de kans dat $G$ de waarheid is *binnen de opgesomde verzameling*. Opgesomde isomeren zijn grotendeels onnatuurlijk: substituenten op posities waar enzymen ze zelden zetten. Dan is $\log\pi_{\mathcal E}(G)$ in wezen een **"lijkt-echt"-prior**. Het netwerk kan zijn verlies verlagen zonder het spectrum te gebruiken, door te leren welke structuren er echt uitzien.

Precies dat zag de auteur. Na de overstap naar generatieve training daalde de top-1 tussen *alle* opgesomde kandidaten van 0,46 naar 0,26. Tegelijk steeg de nauwkeurigheid tussen *echte* paren van 0,598 naar 0,640. De eerste maat beloont de echtheidsprior, de tweede alleen spectraal bewijs.

**Waarom de echtheidsprior bij ons misplaatst is.** In onze pijplijn komen de kandidaten uit drie bronnen: PubChem, COCONUT en biosynthetische expansie. Bij ontwerp zijn dat allemaal "echte" of biosynthetisch plausibele structuren. Een prior die geleerd is op de verdeling van de opsomming $\pi_{\mathcal E}$, past dus niet op de verdeling bij inferentie. Hij zou bovendien dubbel tellen met onze eigen documentatie- en ouderprior. Generatieve training houdt de termen gescheiden. Dat is in feite de bekende scheiding tussen **likelihood en prior** die ook de fragmentatiebomen van SIRIUS formaliseren als MAP-schatting, $T^{\ast}=\arg\max_T P(T)\,P(\mathcal D\mid T)$ [29].

### 2.2 Waarom positie-isomeren moeilijk zijn, en waarom de protonatieplaats helpt

Twee positie-isomeren hebben dezelfde formule en vaak dezelfde verzameling fragmentmassa's. Een methoxygroep op C-6 of op C-7 van een flavon geeft dezelfde neutrale verliezen. Het verschil zit in de **verdeling van de intensiteit** over die gedeelde massa's. Die verdeling hangt ervan af welke kant van een breuk de lading houdt.

Combinatorische fragmenteerders zoals MetFrag en MAGMa [22–24] tellen verklaarde pieken en zijn per constructie bijna blind voor die verdeling. CFM-ID modelleert de fragmentatie als stochastisch proces met geleerde breukkansen [26, 27]. Dat is al een generatief model, maar de ladingsplaats zit er niet als latente variabele in.

Het mengsel over protonatieplaatsen in T1,

$$
q(f,k)=\sum_s w_s\,\mathrm{softmax}(\ell_s)(f,k),
$$

is de minimale manier om de ladingsplaats als latente variabele te behandelen. De basiciteitsvolgorde van de kandidaatplaatsen (guanidine > amine > pyridine > aniline > amide-O > carbonyl-O) is chemisch gemotiveerd. De gewichten $w_s$ worden geleerd.

**Vingerafdrukken en positie-isomeren.** Morgan- of ECFP-bits van straal 2 coderen lokale omgevingen. Twee positie-isomeren verschillen in hoogstens enkele bits. Zo'n bit wordt bovendien door een per-bit-voorspeller onbetrouwbaar voorspeld, omdat hij in de training zelden het onderscheid maakt. Daarom stagneert een vingerafdrukmodel op isomeren. Een voorwaarts model gebruikt juist het intensiteitspatroon. Dat verklaart het gemeten verschil in paarnauwkeurigheid: 0,645 tegen ongeveer 0,54 voor modellen met twee torens of ICEBERG in dezelfde toets (hoofdstuk 88, T1).

### 2.3 Grenzen

- **Intrinsieke ambiguïteit.** COSMIC toont verkeerd geannoteerde paren met een spectrale cosinus van 0,85–1,00 [17]. Voor zulke paren is de posterior echt vlak, en geen enkel model kan ze scheiden.
- **Herschikkingsfragmenten.** Combinatorische breuken van één of twee bindingen dekken herschikkingen niet of maar beperkt [30]. T1 erft die beperking.
- **Botsingsenergie en instrument.** De voorwaardelijke tokens vangen alleen grove verschuivingen op. De overdracht van [M+H]+ naar [M−H]− is ongetoetst.

## 3. Contrastieve uitlijning van spectrum en structuur (T3), en waarom de verkeerde lokvogels herkomst leren

### 3.1 InfoNCE en zijn optimum

Neem een spectrumencoder $f$ en een structuurencoder $g$, met $s_{ij}=\mathrm{sim}(f(x_i),g(m_j))$. InfoNCE is

$$
\mathcal L_{\mathrm{NCE}}=-\frac1N\sum_i\log\frac{\exp(s_{ii}/\tau)}{\sum_j\exp(s_{ij}/\tau)} .
$$

Het is een categorische kruisentropie over de vraag welke van de $N$ kandidaten de echte partner is. De optimale criticus is evenredig met de dichtheidsverhouding $p(m\mid x)/p(m)$. Het verlies geeft ook de ondergrens voor de wederzijdse informatie $I(x;m)\ge\log N-\mathcal L_{\mathrm{NCE}}$ [1]. CLIP maakt het verlies symmetrisch over rijen en kolommen en leert $\tau$ [2]. CMC behandelt twee "aanzichten" van één object [3]. JESTR past precies dat toe: een spectrum en zijn molecuul zijn twee aanzichten van dezelfde entiteit [7].

**Temperatuur en hardheid.** De gradiënt naar een negatieve logit is

$$
\frac{\partial\mathcal L}{\partial s_{ij}}=\frac1\tau\,\frac{e^{s_{ij}/\tau}}{\sum_k e^{s_{ik}/\tau}} .
$$

Elk negatief wordt dus bestraft naar zijn softmaxgewicht. Een kleine $\tau$ concentreert de gradiënt op de moeilijkste negatieven. Dat geeft een **dilemma tussen uniformiteit en tolerantie**: de inbeddingen worden uniformer, maar het model verdraagt semantisch gelijke voorbeelden minder goed [6]. Harde negatieven kunnen ook expliciet worden getrokken met $q^-_\beta(m)\propto e^{\beta f(x)^\top g(m)}p^-(m)$ [4]. Daarnaast bestaat een correctie voor "negatieven" die eigenlijk positief zijn [5].

### 3.2 Waarom negatieven met dezelfde massa of formule

Bij inferentie rangschikt het model een lijst isobare of isomere structuren. Het trainingsanalogon van die softmax is InfoNCE met moleculen van dezelfde massa of formule in de noemer. Willekeurige negatieven in de batch verschillen meestal in precursormassa. Een encoder die de massa ziet, kan ze dan afwijzen zonder iets over substructuren te leren (eigen afleiding).

**De literatuur.**

- **JESTR** voegt in de laatste 3% van de epochs een regularisatieterm toe. Die duwt elk spectrum weg van 32 PubChem-kandidaten met dezelfde formule, geordend op Tanimoto-gelijkenis met de waarheid. De auteurs melden +11,4% op rang 1 [7]. Op de MCES-gescheiden opsplitsing van MassSpecGym gaf dezelfde regularisatie volgens de auteurs echter "weinig of inconsistent voordeel" [7].
- **MIST** traint in zijn openbare code een contrastieve kop met isomeren als harde negatieven, geordend op Tanimoto-hardheid. Dat staat in de code, niet in het artikel [9].
- **MassSpecGym** laat zien wat een formulebeperking doet [11]:

| kandidatenlijst | willekeurige hit@1 | MIST hit@1 |
|---|---|---|
| dezelfde massa | 0,37% | 14,64% |
| dezelfde formule | 3,06% | 9,57% |

De lijst wordt kleiner, maar de overgebleven negatieven zijn isomeren en dus moeilijker. **Een formulebeperking verkleint de lijst én verhardt de negatieven** [11]. Contrastieve training met negatieven van dezelfde formule traint precies op dat harde deel.

### 3.3 Een nieuwe afleiding: de lokvogelverdeling bepaalt wat het model leert

De sterkste bevinding uit het veld was een negatief resultaat (hoofdstuk 88, T3). Een InfoNCE-isomeerkop werd getraind met lokvogels uit de trainingsbibliotheek. Op echte COCONUT- en PubChem-isomeren scoorde hij maar 0,103, tegen 0,075 bij kansniveau. Waarom?

Laat de negatieven getrokken worden uit een verdeling $q(m)$ en de positieven uit $p_{\mathrm{train}}(m)$. De optimale criticus van InfoNCE is dan (eigen afleiding, naar [1])

$$
s^{\ast}(x,m)=\log\frac{p(m\mid x)}{q(m)}+c(x)=\log p(x\mid m)+\log p_{\mathrm{train}}(m)-\log q(m)+c'(x).
$$

Er zijn twee gevallen.

**$q=p_{\mathrm{train}}$** (negatieven uit dezelfde verdeling als de positieven). De twee priortermen vallen weg en $s^{\ast}=\log p(x\mid m)$. Het model leert dan de zuivere likelihood. Dat is de gewenste situatie.

**$q\ne p_{\mathrm{train}}$.** Dan bevat de score de term $\log p_{\mathrm{train}}(m)-\log q(m)$. Dat is een **herkomstterm**: hij beloont structuren die vaak als waarheid en zelden als lokvogel voorkomen.

In het notebook was $q$ geconcentreerd op de bibliotheek. Bij inferentie liggen de kandidaten uit COCONUT en PubChem buiten de drager van $q$. Voor al die kandidaten is $-\log q(m)$ een extrapolatie van het netwerk: hoe bibliotheekachtig is deze structuur? Het rangschikken tussen poolkandidaten wordt dan gedomineerd door een herkomstsignaal dat voor alle kandidaten ongeveer gelijk is. Het resultaat ligt dus vlak boven kansniveau.

De oplossing van de auteur volgt direct uit deze afleiding:

- trek negatieven uit **de verdeling van de kandidaten bij inferentie** (de pool), zodat $q\approx r$ (de poolverdeling). Dit kan de mismatch verkleinen, maar maakt de herkomstterm niet vanzelf constant. Daarvoor is aanvullend nodig dat de verhouding van de positieve trainingsprior tot de negatieve samplingprior binnen die lijst constant is;
- controleer met een **leeg spectrum**: als $f(x)$ geen informatie draagt, moet $s^{\ast}$ alleen nog de herkomstterm meten, en die moet binnen de pool vlak zijn.

**De algemene les.** Dezelfde mechaniek geldt voor elke discriminatief getrainde rangschikker, ook voor onze boomrangschikker (T9, paragraaf 9). Elk kenmerk dat met de herkomst van de waarheid correleert, wordt geleerd als die herkomst in de training anders verdeeld is dan bij inferentie.

### 3.4 Valse negatieven onder de maat

Stereo-isomeren delen hun InChIKey14 [70]. Komen ze als negatief in de noemer, dan leert het model structuren te scheiden die de maat als identiek telt. Dat is het probleem van de valse negatieven uit [5] (eigen afleiding). Duplicaten op InChIKey14 moeten daarom worden samengevoegd voordat lokvogels worden getrokken.

### 3.5 Grenzen

- De ondergrens voor de wederzijdse informatie verzadigt bij $\log N$ [1].
- Een kleine $\tau$ bestraft isomeren die niet te onderscheiden zijn te hard [6].
- Een retrievalmodel kan een juiste structuur die niet in de lijst staat niet scoren.
- Zelfgesuperviseerde voortraining op spectra, zoals DreaMS [10], erft de instrument- en energieverdeling van de voortrainingsdata. Onder zero-trust gebruiken we geen voorgetrainde checkpoints van derden, dus de spectrumtoren moet van ons zijn (paragraaf 10).

## 4. Vingerafdrukscores, basisfrequenties en betrouwbaarheid (T12, T6)

### 4.1 Van Platt naar een kansverhouding met basisfrequenties

CSI:FingerID voorspelt per bit van een vingerafdruk een kans en vergelijkt die met de deterministische vingerafdruk van elke kandidaat [13]. Voor het vertalen van classificatorscores naar kansen gebruikt het Platt-schaling, $p_i=(1+e^{A_if_i+B_i})^{-1}$ [14]. Ludwig et al. [15] vatten de voorgestelde scores samen:

- **eenheidsscore:** telt de bits waar voorspelling en kandidaat het oneens zijn;
- **Platt-score (MAP onder onafhankelijkheid):** $\prod_i p_i^{x_i}(1-p_i)^{1-x_i}$. Dat levert ongeveer 3,5 procentpunt meer juiste identificaties op dan de eenheidsscore;
- **gemodificeerde Platt-score:** gebruikt de gevoeligheid en specificiteit per bit. Ze is "bij trial and error" gevonden, heeft "geen statistische interpretatie", en wint nog ongeveer 1,5 procentpunt;
- **Bayesiaanse boomscore:** modelleert afhankelijkheden tussen bits met een boomvormig Bayesiaans netwerk volgens Chow en Liu [16]. Dat levert +2,85 procentpunt op [15].

Een score onder de naam "maximum likelihood" in [13] konden we niet bevestigen. De volgende afleiding is van ons en geen gepubliceerde CSI:FingerID-score.

**Afleiding van de basisfrequentiecorrectie (T12).** De Platt-score is de posterior van een vingerafdruk in de ruimte van alle vingerafdrukken. Voor een eindige lijst $C$ is de relevante posterior

$$
P(c\mid\mathcal D)\propto P(\mathcal D\mid x_c)\,P(c),\qquad P(\mathcal D\mid x)=\frac{P(x\mid\mathcal D)\,P(\mathcal D)}{P(x)} .
$$

Neem aan dat de bits onafhankelijk zijn, zowel in de posterior van de voorspeller als in de trainingsprior met basisfrequenties $\pi_i=P(x_i=1)$. Dan is

$$
\log P(c\mid\mathcal D)=\mathrm{const}+\log P(c)+\sum_i\Bigl[x_{c,i}\log\frac{p_i}{\pi_i}+(1-x_{c,i})\log\frac{1-p_i}{1-\pi_i}\Bigr].
$$

Dat is een **Bernoulli-logaritmische-kansverhouding**. Een bit draagt alleen bij voor zover de voorspelling afwijkt van zijn basisfrequentie. De ongecorrigeerde Platt-score gebruikt impliciet de prior $P(c)\propto P(x_c)$. Hij bevoordeelt dus vingerafdrukken die vooraf waarschijnlijk zijn: veelvoorkomende bits aan en zeldzame bits uit.

Voor ons heeft dat drie gevolgen:

- natuurproducten met zeldzame substructuren worden door Platt-achtige scores **systematisch benadeeld**;
- de basisfrequentiecorrectie heft dat op;
- de correctie heeft dezelfde vorm als IDF-weging (paragraaf 5.3).

Onze huidige waarschijnlijkheids-Tanimoto is geen kansverhouding. T12 is daarom een theoretisch beter gefundeerd kenmerk.

**Grenzen.** De bits zijn hiërarchisch genest: een purine impliceert een pyrimidine [15]. Onafhankelijkheid is dus onwaar, en zowel Platt als de kansverhouding tellen gecorreleerd bewijs dubbel. Onder de verschuiving naar nieuwe natuurproductklassen verschuiven ook $p_i$ en $\pi_i$. Kleine kalibratiefouten bij $p_i$ dicht bij 0 of 1 worden door de logaritme versterkt (eigen afleiding).

### 4.2 Betrouwbaarheid van rang 1: COSMIC

COSMIC [17] rangschikt niet opnieuw. Het hangt een betrouwbaarheid aan de toptreffer, in drie stappen:

1. De CSI:FingerID-score wordt een E-waarde, gekalibreerd met PubChem-kandidaten als "proxy-lokvogels".
2. Een lineaire SVM met afgedwongen richting per kenmerk beslist of de treffer juist is. Twee van de belangrijkste kenmerken zijn **het verschil met de nummer twee** en **het aantal kandidaten**.
3. Platt-schaling van de SVM-uitvoer.

Op CASMI 2016 scheidden de ruwe topscores van MetFrag, MAGMa+, CFM-ID en CSI:FingerID juiste van onjuiste treffers met een ROC-AUC van 0,40–0,55. COSMIC haalde 0,82.

Voor T6 (de rang 1-wissel met meerdere getuigen) is dat de juiste theoretische referentie. De vraag "mag rang 1 veranderen?" is een betrouwbaarheidsvraag. De sterkste signalen daarvoor zijn de marge tot de nummer twee en de grootte van de lijst, niet de absolute score.

De literatuur waarschuwt ook. COSMIC-betrouwbaarheden zijn "een score, geen kans", omdat "de aanname dat onjuiste treffers willekeurig zijn fundamenteel geschonden is" [17]. Drempels die op het klassement zijn afgesteld, erven bovendien de adaptieve overfitting van paragraaf 9.

## 5. Fragmentverklaring: grootte-bias, lokvogelcorrectie en zeldzaamheid (T7, T8, T14)

### 5.1 Waarom verklaarde pieken grote kandidaten bevoordelen

**Primair bewijs.** In MetFrag 2010 verslechterde een grotere boomdiepte de mediane rang van 31,5 naar 39, omdat "hoe meer (kleinere) fragmenten er worden gegenereerd, hoe meer pieken er kunnen worden gematcht, wat tot meer fout-positieve treffers leidt". De positief voorspellende waarde daalde van 0,028 naar 0,017 [22]. Hufsky et al. beschrijven hetzelfde mechanisme [30]. CFM-ID werd juist gemotiveerd door de waarneming dat combinatorische methoden "een zeer goede recall maar een slechte precisie hebben en veel meer pieken voorspellen dan er worden waargenomen" [26].

Een gekwantificeerde bias naar molecuulmassa in de rangschikking van kandidaten vonden we in de literatuur niet. Als literatuurclaim is die ongeverifieerd. Het mechanisme volgt wel uit een eenvoudige kansberekening (eigen afleiding).

**Kansberekening.** Stel dat een kandidaat $K_c$ verschillende fragmentmassa's genereert over een bereik $R$, met tolerantie $\delta$. Dan matcht een ruispiek bij toeval met kans

$$
P(\text{toevalsmatch})=1-\Bigl(1-\frac{2\delta}{R}\Bigr)^{K_c}\approx\frac{2\delta K_c}{R}.
$$

Een rekenvoorbeeld: $\delta=0{,}003$ Da (10 ppm bij $m/z$ 300), $R=500$ Da, en $K_c=1.500$ (één- en tweebindingsbreuken maal vijf waterstofverschuivingen). Dan matcht elke ruispiek met ongeveer 1,8% kans. Een glycoside van +162 Da heeft ruwweg 40% meer bindingen en dus meer fragmenten. Zijn verwachte verklaarde intensiteit **onder de nulhypothese** ligt evenredig hoger.

Een score die monotoon stijgt in gematchte pieken en geen straf geeft voor voorspelde maar afwezige fragmenten, stijgt dus met de grootte van de kandidaat, ook bij gelijk bewijs. De MetFrag-2.2-score

$$
S^{\mathrm{Frag}}=\sum_{p}\frac{\mathrm{RelMass}_p^{1{,}84}\,\mathrm{RelInt}_p^{0{,}59}}{(\sum_b\mathrm{BDE}_b)^{0{,}47}}
$$

heeft die eigenschap [23]. Ze wordt daarna per lijst genormaliseerd, zodat de beste kandidaat 1 scoort.

### 5.2 De correctie met niet-fysische verschuivingen als lokvogelschatting (T7)

T7 schat de toevalsterm *per kandidaat*. Het verschuift de waargenomen pieken met afstanden $d\in D$ waarop geen enkel fysisch fragment kan liggen, en meet hoeveel daarvan toch "verklaard" wordt:

$$
\mathrm{fs}_{\mathrm{adj}}=\underbrace{\sum_i w_i\,\mathbb 1[m_i\in S(F)]}_{\text{doel}}-\underbrace{\sum_i w_i\,\frac1{|D|}\sum_d\mathbb 1[m_i+d\in S(F)]}_{\text{lokvogelschatting van de toevalsmatch}} .
$$

Dit is de doel-lokvogellogica van de proteomica [31] toegepast *binnen* één kandidaat in plaats van over een database. Dezelfde logica zit in de lokvogelspectrabibliotheken van *passatutto*, waarvan de methode met opnieuw gewortelde fragmentatiebomen in GNPS is opgenomen [32]. METASPACE gebruikt onwaarschijnlijke adducten als lokvogels [33].

De literatuur voegt een waarschuwing toe die ook voor T7 geldt. Alle lokvogelmethoden van *passatutto* "overschatten de significantie", omdat structureel gelijke isomeren met gelijke spectra hoog scorende foute doeltreffers opleveren [32]. Bij ons is het doel bescheidener dan een foutontdekkingskans: alleen de groottebias verwijderen. Daarvoor is de correctie voldoende zolang de verschuivingen $D$ geen echte massaverschillen raken. De verschuivingen van ongeveer 0,14–0,38 Da vormen een empirische nulcontrole. Ze garanderen niet dat iedere verschoven piek buiten alle mogelijke fragmentmatches valt. Toets daarom toevallige treffers en de gevoeligheid voor verschillende verschuivingen.

**Formulebomen zijn specifieker.** De fragmentatiebomen van SIRIUS werken met formules in plaats van substructuren. Bij hoge massanauwkeurigheid kan "vrijwel elke theoretische molecuulformule hoogstens één piek verklaren" [29]. Verklaringen op formuleniveau zijn dus veel specifieker dan op substructuurniveau. Dat is een argument om T7 eerst op formuleniveau toe te passen (D4) en daarna op bindingsbreuken (D5).

### 5.3 Zeldzaamheid binnen de lijst (T8) als relevantiegewicht

Spärck Jones introduceerde $\mathrm{idf}(t)=\log(N/n_t)$ [34]. Robertson leidt het af uit het probabilistische relevantiegewicht

$$
w_t=\log\frac{p_t(1-q_t)}{q_t(1-p_t)}
$$

dat zonder relevantie-informatie reduceert tot $\log\frac{N-n_t}{n_t}$ [35].

**Toepassing op MS** (eigen afleiding). Laat een "term" een pieksverklaring zijn (fragmentformule of neutraal verlies), en $n_t$ het aantal kandidaten in de lijst dat haar kan voortbrengen. Een verklaring die alle kandidaten delen, draagt **nul onderscheidende informatie**. Dat is het analogon binnen de lijst van de basisfrequentiecorrectie in paragraaf 4.1, en beide zijn kansverhoudingen ten opzichte van een referentieverdeling.

**Wat het betekent voor T14.** Het centreren van kenmerken binnen de formulegroep in T14 is dezelfde gedachte in lineaire vorm. Het kenmerk van een kandidaat telt alleen voor zover het afwijkt van zijn concurrenten met dezelfde formule.

**Grens.** IDF veronderstelt onafhankelijke termen. De fragmentverklaringen van één kandidaat zijn echter sterk gecorreleerd, omdat het geneste substructuren zijn.

## 6. Gerichte generatie en redeneren met massaverschuivingen (T2, T11)

### 6.1 Van analoog naar kandidaat

Laat een testmolecuul met precursormassa $M_q$ een spectraal analoog hebben met bekende structuur en massa $M_r$. Het verschil $\Delta=M_q-M_r$ wordt binnen tolerantie $\epsilon$ vergeleken met een woordenboek $\mathcal T$ van transformatiemassa's. De belangrijkste natuurproductstappen, met monoisotope massa's:

| maatwerkstap | formuleverandering | $\Delta$ (Da) |
|---|---|---|
| methylering | +CH₂ | 14,0157 |
| hydroxylering | +O | 15,9949 |
| acetylering | +C₂H₂O | 42,0106 |
| prenylering | +C₅H₈ | 68,0626 |
| sulfatering | +SO₃ | 79,9568 |
| malonylering | +C₃H₂O₃ | 86,0004 |
| pentosylering | +C₅H₈O₄ | 132,0423 |
| deoxyhexosylering | +C₆H₁₀O₄ | 146,0579 |
| hexosylering | +C₆H₁₀O₅ | 162,0528 |
| glucuronidering | +C₆H₈O₆ | 176,0321 |

Walsh beschrijft de algemene logica. Niet-oxidatieve maatwerkenzymen dragen vooral acyl-, alkyl- en glycosylgroepen over vanuit geactiveerde kernmetabolieten [45]. Glycosylering en suikerdiversificatie worden besproken in [46], de bredere biosynthetische logica in [47]. Een Bayesiaanse prior $P(\Delta\mid\text{NP-klasse})$ is de natuurlijke formalisering (eigen afleiding). CANOPUS levert uit MS/MS een voorspelling van de stofklasse [21], en dus de klassevariabele in die prior.

**Gemodificeerde cosinus.** Moleculaire netwerken lijnen twee spectra uit. Elk piekpaar mag dan matchen op gelijke $m/z$ óf verschoven met het precursorverschil $\Delta$ [40, 41]:

$$
\cos_{\mathrm{mod}}(A,B)=\max_{\mathcal M}\frac{\sum_{(a,b)\in\mathcal M}I_aI_b}{\lVert I_A\rVert\,\lVert I_B\rVert},\qquad |m_a-m_b|\le\epsilon\ \text{of}\ |m_a+\Delta-m_b|\le\epsilon .
$$

**Bestaande methoden.**

- **ModiFinder** zet de verschoven en niet-verschoven pieken om in een likelihood over de atomen van de bekende verbinding. Daarmee lokaliseert het de modificatieplaats [43].
- **MS2Query** zoekt analogen in twee stappen: eerst de 2.000 beste bibliotheekspectra op MS2Deepscore, dan een random forest over vijf kenmerken dat de Tanimoto tussen vraag en bibliotheekstructuur voorspelt [42].
- **Netwerken van kandidaat-paren substraat–product** koppelen LC–MS-kenmerken waarvan massa- en retentieverschil bij bekende enzymatische omzettingen passen. Zo konden ongeveer 60% van de geprofileerde verbindingen in *Arabidopsis*-bladeren structureel worden gekarakteriseerd [44].
- **BioTransformer** [37] en **MINE** [39] passen reactieregels toe op bekende metabolieten. Met $k$ regels per stap en $n$ stappen groeit de verzameling als $O(k^n)$ vóór ontdubbeling (eigen afleiding).

**De theoretische vernieuwing van T2.** T2 combineert deze ingrediënten:

- de bron is het **spectrale analoog** (zoals bij MS2Query);
- de stap is **door $\Delta$ gepoort** (zoals bij moleculaire netwerken en substraat–productparen);
- de reacties komen uit **biosynthetische maatwerkchemie** (Walsh), in beide richtingen.

Het resultaat is generatie die per testmolecuul de chemische ruimte doorzoekt in de richting die het spectrum aanwijst. Ze zoekt niet blind in alle richtingen vanuit alle bekende natuurproducten, zoals onze brede expansie, BioTransformer of MINE doen.

### 6.2 Waarom gerichte generatie de verdunning verslaat: een omslagpunt

**Breed tegenover gericht.** De brede expansie geeft rond de waarheid ongeveer $N\approx 225$ concurrenten per venster van ±30 ppm, met $\hat q\approx 0{,}0046$. Dan is $\mathbb E[1/R]\approx 0{,}62$. Gerichte generatie geeft $N\approx 10$. Maar de producten zijn familie van de waarheid en dus moeilijkere concurrenten: hun $q'$ is hoger dan $\hat q$.

**De vraag is hoeveel hoger $q'$ mag zijn** voordat de gerichte variant per teruggevonden waarheid minder oplevert dan de brede. Los op voor $N=10$ (eigen afleiding):

$$
\frac{1-(1-q')^{11}}{11\,q'}=0{,}62\ \Longrightarrow\ 11q'\approx 1{,}04\ \Longrightarrow\ q'\approx 0{,}095\approx 20\,\hat q .
$$

**Gerichte generatie wint dus per teruggevonden waarheid zolang een gericht product de waarheid minder dan ongeveer twintig keer zo vaak verslaat als een breed product.** Bij $q'=5\hat q$ is $\mathbb E[1/R]\approx 0{,}89$, bij $q'=10\hat q$ ongeveer 0,80. *(Opmerking 23-11: bij de productietrouwe herijking $\hat q_{\mathrm{corr}}\approx 0{,}0219$ en $M_{3,\mathrm{corr}}\approx 0{,}152$ uit hoofdstuk 83 is het omslagpunt bij $N=10$ nog ruimer: $q'\approx 0{,}50\approx 23\,\hat q_{\mathrm{corr}}$.)* *(Correctie 24-11: zie de noot van 24-11 in § 1. Met dezelfde formule geeft $N\approx 225$ en $\hat q_{\mathrm{corr}}=0{,}0219$ een $\mathbb E[1/R]\approx 0{,}20$ en daarmee $q'\approx 0{,}45\approx 21\,\hat q_{\mathrm{corr}}$; met $M_{3,\mathrm{corr}}=0{,}152$ als doel wordt het $q'\approx 0{,}60$. De kwalitatieve conclusie verandert niet.)*

**Bereik.** Gerichte generatie bereikt offline 16,7% van de ontwikkelidentiteiten in één stap en 22,2% binnen twee stappen; verenigd met de brede expansie komt dat op 34% en 38%. De brede COCONUT-expansie bereikt 24,4% van onze ontwikkelidentiteiten (hoofdstuk 83). *(Correctie 23-11, zcode: hier stond "ongeveer 39%" voor gerichte generatie alleen. Dat getal is de verkennende unie met de brede expansie, van ná de meting. De vooraf vastgelegde regel voor T2 als eigen route, 0,30 of 0,40, is niet gehaald; zie het AUDIT-dossier, "T2 result, run 2".)* De populaties verschillen, dus de vergelijking is indicatief, maar ze wijzen dezelfde kant op. Een onafhankelijke claim zegt dat ongeveer 57% van de waarheden binnen één of twee gangbare stappen van hun beste analoog ligt (hoofdstuk 88, § 6). Dat is consistent met een plafond boven de ongeveer 38% van de unie bij twee stappen.

**Waarom méér ouders bij ons niets opleverden (X8, hoofdstuk 83) en betere ouders wel iets zouden opleveren.** X8 voegde ouders toe die COCONUT al bevatte, in de brede zin. T2 kiest ouders die *dicht bij deze specifieke vraag* liggen. Formeel: X8 vergroot de verzameling bronnen zonder de kans te vergroten dat de waarheid één stap van een bron ligt. T2 conditioneert de bronnen op het spectrum, en die kans stijgt precies door die conditionering.

### 6.3 Collectieve inferentie over de test (T11)

Moleculaire netwerken zijn ontwikkeld voor extracten waarin familieleden samen voorkomen [40, 41]. Of de verborgen test zulke familieleden bevat, is onbekend. Daarom vraagt de toets in hoofdstuk 88 eerst om een meting van de connectiviteit.

ZODIAC is een theoretische verwant. Het rangschikt formulekandidaten van alle verbindingen in een dataset *samen*, met Gibbs-sampling op een netwerk van gedeelde fragmenten en verliezen. Het meldt tot 16,5 keer betere resultaten dan andere methoden [77]. Het werkt alleen als er context op het niveau van de dataset is. Op losse spectra wint het weinig (eigen afleiding).

**Netwerkgeleide expansie** (hoofdstuk 88, T11) combineert ZODIAC-achtige collectieve inferentie met de door $\Delta$ gepoorte generatie van T2. Een zeker geïdentificeerde buur wordt de bron. Het massaverschil met het onbekende molecuul kiest de maatwerkstap.

### 6.4 Grenzen

- **"Wat", niet "waar".** $\Delta$ zegt welke modificatie er is, niet waar ze zit. Regio-isomere glycosiden en methylethers hebben dezelfde $\Delta$. Lokaliseren vraagt informatieve verschoven fragmenten [43]. Gerichte generatie levert dus vaak een **groep positie-isomeren**, en dat brengt ons terug bij T1 en T4.
- **Ambiguïteit van $\Delta$.** +C₃H₆ (42,0470) en +C₂H₂O (42,0106) verschillen maar 0,036 Da (eigen berekening). Bij ketens van modificaties vermenigvuldigen de hypothesen zich.
- **Vertekende regelbibliotheken.** BioTransformer is grotendeels gericht op xenobiotica en menselijk metabolisme [37, 38]. Voor natuurproducten moet de regelset uit maatwerkchemie komen [45–47].
- **Afhankelijkheid van de bibliotheek.** Analogen zoeken werkt slechter naarmate het skelet nieuwer is. MS2Query gebruikt daarom een drempel op zijn score [42].

## 7. De novo-generatie en de plaatsing van één gok (T10)

### 7.1 Wat de literatuur haalt

| methode | resultaat |
|---|---|
| MSNovelist (formule en vingerafdruk van SIRIUS, generatie van SMILES) [48] | 25% juist op rang 1 op 3.863 GNPS-spectra; 26% op CASMI 2016 |
| MassGenie [50] | 49 van 93 spectra precies (moleculen ≤ 500 Da) |
| DiffMS, MassSpecGym, ware formule [51] | top-1 2,30%, top-10 4,25% |
| DiffMS, NPLIB1, ware formule [51] | top-1 8,34%, top-10 15,44% |
| DiffMS, MassSpecGym, voorspelde formule [51] | top-1 1,86% |
| MADGEN, voorspeld skelet [52] | top-1 1,31% |
| MADGEN, orakelskelet [52] | top-1 10,5% |
| willekeurige generatie en SMILES-transformers in MassSpecGym [11] | 0,00% |

De vroege koppen ([48], [50]) zijn niet gemeten op structuurgescheiden opsplitsingen. NPLIB1 is "minder uitdagend", omdat veel testmoleculen bijna identiek zijn aan trainingsmoleculen [51].

### 7.2 Waarom de novo onder deze maat bijna nul haalt

Onder MRR@25 op InChIKey14 levert een gegenereerde structuur alleen iets op als haar constitutie *exact* gelijk is aan die van de waarheid. Met $a_k$ de kans dat de exacte structuur op rang $k$ van de gegenereerde lijst staat, geldt (eigen afleiding)

$$
\mathbb E[\mathrm{RR}]=\sum_{k\le 25}\frac{a_k}{k}\le P(\text{exact in top 25}).
$$

Op de MCES-gescheiden benchmark is de beste gepubliceerde top-10 ongeveer 4%, zelfs met de ware formule [51]. Een de novo-bijdrage aan de MRR is dus begrensd tot hooguit enkele honderdsten, en dat nog vóór de verschuiving naar nieuwe natuurproducten.

Het notebook met $h\approx 0{,}22$ (hoofdstuk 88, T10) ligt een orde boven de literatuur. Dat wijst vrijwel zeker op overlap tussen zijn evaluatiemoleculen en de trainingsdata van de generator. Die interpretatie strookt met de waarschuwingen in de literatuur over makkelijke benchmarkverdelingen [51].

### 7.3 De plaatsingsrekensom, algemeen

Ongeacht de bron van de gok kunnen we afleiden waar één extra kandidaat het meest oplevert (eigen afleiding). Laat:

- $f$ het aandeel moleculen waarvan de waarheid niet in de lijst staat;
- $h$ de kans dat de gok bij zo'n molecuul de waarheid is;
- $P_k$ de kans dat bij een molecuul *met* waarheid in de lijst die waarheid op rang $k$ staat;
- $a=P_1$.

**Invoegen op rang $j$** duwt de rangen $j..25$ één plaats op. De verwachte winst minus het verwachte verlies is

$$
\Delta_j=f\,\frac{h}{j}-(1-f)\Bigl[\sum_{k=j}^{24}P_k\Bigl(\frac1k-\frac1{k+1}\Bigr)+\frac{P_{25}}{25}\Bigr].
$$

**Rang 1 vervangen** (de gok op 1, de oude leider valt weg) kost $(1-f)\,a$ volledig. Het omslagpunt is dan

$$
f\,h>(1-f)\,a\ \Longleftrightarrow\ f>\frac{a}{a+h}.
$$

Bij $a\approx 0{,}7$ en $h\approx 0{,}22$ is dat $f>0{,}76$, het getal uit het notebook. Bij invoegen op rang 1 met doorschuiven (de oude leider naar rang 2) is het verlies $(1-f)\,a/2+\dots$, en ligt het omslagpunt lager.

**Rang 2** heeft het gunstigste profiel. De winst is $fh/2$. Het verlies is begrensd tot $(1-f)\sum_{k\ge2}P_k/(k(k+1))$. De grootste term daarin is $P_2/6$.

**Een illustratie voor onze pijplijn.** De aannames zijn ruw:

- $f\approx 0{,}55$ (het aandeel klasse 3);
- $h\approx 0{,}04$: zowel onder de oorspronkelijke (ongecorrigeerde) schatting $\hat\rho_{\mathrm{test}}\approx 0{,}083$ met $50\%$ top-1 als onder de productietrouwe herijking $\hat\rho_{\mathrm{test,corr}}\approx 0{,}24\text{--}0{,}30$ met $M_{3,\mathrm{corr}}\approx 0{,}15\text{--}0{,}17$ (hoofdstuk 83, § 6b) ligt het product $\rho\cdot M_3$ rond $0{,}04$ *(correctie 24-11: het rk/fusion-lek verandert deze waarden volgens HX-00b hoogstens 0,003; het zijn wel ongevalideerde DEV-waarden, zie de noot van 24-11 in § 1)*;
- $P_2\approx 0{,}10$ en $P_3\approx 0{,}05$.

Dan:

$$
\Delta_2\approx 0{,}55\cdot 0{,}02-0{,}45\,(0{,}10/6+0{,}05/12+\dots)\approx 0{,}011-0{,}011\approx 0 .
$$

**Bij onze huidige expansiekwaliteit is de gok op rang 2 ongeveer neutraal.** Hij wordt pas positief als $h$ stijgt. Dat is precies wat T1, T2 en T3 beogen. De toets in hoofdstuk 88 moet dus uitwijzen of $h$ hoog genoeg is. Aannemen mag niet.

## 8. Rang 1 beschermen en wisselen met poorten (T4, T5, T6)

### 8.1 De economie van verwisselingen onder MRR

Met één relevant item op rang $r_+$ verandert een verwisseling met een item op rang $r$ de wederkerige rang met $|1/r_+-1/r|$. Verwisselingen zonder het relevante item veranderen niets.

Voor posities $a<b$ en posteriors $p$ verandert de verwachte wederkerige rang met

$$
\bigl(p_{\omega(b)}-p_{\omega(a)}\bigr)\Bigl(\frac1a-\frac1b\Bigr).
$$

Het gewicht is $1/2$ voor een verwisseling 1↔2, $1/6$ voor 2↔3 en $1/12$ voor 3↔4 (eigen afleiding). **Beslissingen op rang 1 domineren.** Een fout op rang 1 kost drie keer zoveel als dezelfde fout op 2↔3.

LambdaRank weegt de paargradiënt met precies deze verandering in de doelmaat [54]:

$$
\lambda_{ij}=\frac{-\sigma}{1+e^{\sigma(s_i-s_j)}}\bigl|\Delta Z_{ij}\bigr| .
$$

LambdaMART past gradiënt-geboostte bomen toe op deze $\lambda$'s [55]. De oorspronkelijke auteurs schrijven dat de aanpak "kan worden uitgebreid naar elke niet-gladde en multivariate kostenfunctie" [54]. Een expliciete implementatie met $Z=\mathrm{MRR@25}$ zou de ranggewichten op die maat richten. Onze huidige LightGBM-configuratie gebruikt echter `objective=lambdarank` en `metric=ndcg`. De afleiding motiveert een toekomstige proef; de huidige scorer is hiermee niet bewezen rechtstreeks op MRR getraind.

Twee grenzen gelden:

- de $\lambda$'s zijn gedefinieerde gradiënten van geen enkele expliciete verliesfunctie [54, 55];
- paren die geheel voorbij rang 25 liggen, dragen niets bij.

### 8.2 Waarom een nieuw kanaal rang 1 niet vrij mag verschuiven (T5)

Stel dat de basisrangschikker posteriors $\hat p$ heeft en een nieuw kanaal een andere schatting $\tilde p$. Een fusie die rang 1 vrij laat, verwisselt de leider $L$ met een uitdager $C$ zodra $\tilde p_C>\tilde p_L$. Maar $C$ is gekozen als het maximum van een *ruizige* score over veel kandidaten. Zijn geschatte voorsprong is daardoor systematisch te hoog. Dat is de **vloek van de optimalisator**: selectie op ruizige schattingen geeft na de beslissing systematisch teleurstelling [60].

Hoe meer kandidaten het kanaal beoordeelt, en hoe ruiziger het is, hoe groter die vertekening. Dat verklaart het patroon in het veld (hoofdstuk 88, T5): **kleine winst als rang 1 beschermd is, grote en herhaalde verliezen als hij vrij is.**

### 8.3 De poort als selectieve classificator (T6)

**De optimale beslisregel.** Laat de uitdager $C$ op rang $r$ naar rang 1 gaan, en schuif de leider en de rangen $2..r-1$ één plaats op. Dat is de moeite waard als en slechts als (eigen afleiding)

$$
p_C\Bigl(1-\frac1r\Bigr)>\frac12\,p_L+\sum_{k=2}^{r-1}p_{(k)}\Bigl(\frac1k-\frac1{k+1}\Bigr).
$$

Met exacte posteriors reduceert dit tot "sorteer op $p$". Met ruizige $\hat p$ is een marge $\hat p_C-\hat p_L>\theta$, of krimp van $\hat p$, de beslistheoretische correctie op de vloek van de optimalisator [60].

**Een poort met meerdere getuigen.** T6 eist dat fragmenten, stemmen per energie, de neurale marge en een tweede zoekmachine het allemaal eens zijn. Dat is een **conjunctie van onafhankelijke getuigen**. Als de getuigen voorwaardelijk onafhankelijk zijn, daalt de kans op een valse wissel multiplicatief, terwijl de kans op een terechte wissel maar matig daalt (eigen afleiding). De poort ruilt dus dekking (minder wissels) in voor precisie.

**De selectieve classificator.** Formeel is dit een selectieve classificator $(f,g)$ met dekking $\phi(g)=\mathbb E[g(x)]$ en selectief risico $R(f,g)=\mathbb E[\ell(f(x),y)\,g(x)]/\phi(g)$ [59]. Hierin is "wisselen" de voorspelling en "de basis houden" de weigering. Chow gaf de optimale afweging tussen fout en weigering voor bekende posteriors [58]. Geifman en El-Yaniv geven een algoritme dat een drempel kiest die $R\le r^{\ast}$ met kans $1-\delta$ garandeert [59].

Hun garanties gelden echter alleen voor i.i.d.-validatiedata. Ze zijn **ongeldig** onder de verschuiving van training naar nieuwe natuurproducten, en drempels die op het klassement zijn afgesteld, zijn zelf onderhevig aan adaptieve overfitting (paragraaf 9). Daarom eist onze toets voor T6 dat de drempels **alleen op het panel** worden vastgelegd.

### 8.4 Herordenen binnen een formuleblok als ingreep met begrensd risico (T4)

T4 permuteert alleen binnen formuleblokken en houdt de posities van elk blok vast. Laat een blok $B$ de posities $P_B$ bezetten. Een permutatie binnen $B$ verandert alleen de wederkerige rang van moleculen waarvan de waarheid in $B$ zit. De verandering is begrensd tot

$$
\max_{k,k'\in P_B}\Bigl|\frac1k-\frac1{k'}\Bigr|.
$$

Omdat rang 1 is uitgesloten, is dat hoogstens $1/2-1/25$, en meestal veel minder (eigen afleiding). Kalibratiefouten van het isomeermodel tussen formules kunnen de lijst niet bereiken, want de volgorde van de blokken blijft van de basis.

Dat maakt T4 de **ingreep met het laagste risico** om een sterk maar slecht gekalibreerd isomeermodel (T1, T3) in te zetten. De bevriezing van de trainingsset voegt daar een tweede garantie aan toe. Een model dat structuren uit zijn training herkent (de familiariteitsbias), kan die structuren niet bevoordelen of benadelen.

Wat T4 kan opleveren, hangt af van het aandeel waarheden in een blok van grootte ≥ 2 binnen de top 25. Een concurrentanalyse claimt dat ongeveer 72% van de kandidaten in een venster de ware formule deelt, en dat perfecte scheiding binnen dezelfde formule 95% van het resterende gat zou dichten (hoofdstuk 88, § 5, D1). Dat bovengrensargument maakt isomeerscheiding theoretisch de grootste hefboom.

## 9. Lekken, kortsluiting en eerlijke validatie (T9 en de analyses)

### 9.1 Lekken en kortsluiting

Kapoor en Narayanan onderscheiden acht soorten lekken. Ze vonden lekken in minstens 294 artikelen uit 17 vakgebieden [61]. Kaufman et al. formaliseren lekken en stellen een scheiding tussen leren en voorspellen voor [62]. **Kortsluitingen** zijn "beslisregels die op standaardbenchmarks goed presteren maar niet overdragen naar moeilijkere testcondities" [63].

In MS-retrieval zijn drie plausibele kortsluitingen:

- precursormassa, adduct, instrument of botsingsenergie als vervanging voor de klasse;
- artefacten van de manier waarop kandidatenlijsten gebouwd zijn;
- populariteitspriors. MetFrag 2.2 waarschuwt dat referentietellingen "een bias naar bekende verbindingen introduceren" [23]. Voor nieuwe natuurproducten is die bias tegeninformatief (eigen afleiding).

**Waarom T9 werkt.** T9 is de toepassing van paragraaf 3.3 op de boomrangschikker. Als gesimuleerde klasse-3-waarheden altijd "gegenereerd" zijn en lokvogels nooit, is "gegenereerd" in de training een perfecte voorspeller. Bij inferentie is hij dat niet, want daar zijn ook de lokvogels gegenereerd. De drie ingrepen van T9 maken de herkomst in de training **onafhankelijk van het label**:

- gegenereerde lokvogels van andere ouders;
- verborgen spectra;
- een plafond voor familiegelijkenis.

Wat de rangschikker dan nog kan leren, is het spectrale bewijs.

### 9.2 Structuurgescheiden validatie

Scaffold-opsplitsingen gebruiken Bemis–Murcko-raamwerken [68] en zijn geïmplementeerd in MoleculeNet [69]. MassSpecGym gaat verder met een clusteropsplitsing op MCES ≥ 10 [11]. Het verwerpt opsplitsingen op InChIKey, omdat kleine modificaties dan bijna-duplicaten laten lekken (paren met Tanimoto > 0,85).

Kretschmer et al. tonen dat gangbare trainingsdatasets de biomoleculaire structuurruimte niet uniform bedekken [67]. Omdat InChIKey14 stereochemie negeert, moeten stereo-isomeren met hetzelfde eerste blok bij het ontdubbelen over folds als één structuur gelden [70].

Voor een verborgen test die voor de meerderheid nieuw is, voorspelt dus **alleen validatie die op structuur gescheiden is** de private score. Dat is consistent met de anti-lessen in hoofdstuk 88:

| lokale score | klassement |
|---|---|
| 0,400 | 0,228 |
| 0,924 | 0,139 |

### 9.3 Adaptieve overfitting en de ruisvloer

**De ladder** [64] geeft een nieuwe klassementsscore alleen vrij als een inzending de beste tot dan toe met meer dan $\eta$ verbetert. Dat begrenst de fout van het klassement tot $O(\log^{1/3}(kn)/n^{1/3})$. Tegen het standaardmechanisme van Kaggle haalt een adaptieve aanval een fout van $\tfrac12-\Omega(\sqrt{k/n})$ zonder iets te leren [64]. De herbruikbare holdout beantwoordt vragen via een differentieel privaat mechanisme [65]. Over 120 Kaggle-wedstrijden vonden Roelofs et al. "weinig bewijs van substantiële overfitting", maar vooral bij classificatietaken met grote testsets [66]. Die geruststelling hoeft niet over te dragen naar een kleine, verschoven test.

**De ruisvloer.** Met $n$ publieke vragen is de standaardfout van de MRR $\mathrm{sd}(\mathrm{RR})/\sqrt n$. Bij $\mathrm{sd}\approx 0{,}45$ en $n\approx 132$ is dat ongeveer 0,039 (eigen berekening). Verschillen onder twee standaardfouten zijn niet van ruis te onderscheiden. Dat sluit aan bij hoofdstuk 84.

**Volgorde bij gelijke scores als variantiebron** (eigen afleiding, bij analyse D1 in hoofdstuk 88). Stel dat de waarheid in een blok van $b$ kandidaten met identieke score zit, beginnend op rang 1. Bij een willekeurige volgorde is

$$
\mathbb E[\mathrm{RR}]=\frac{H_b}{b},\qquad \mathrm{Var}[\mathrm{RR}]=\frac1b\sum_{k=1}^b\frac1{k^2}-\Bigl(\frac{H_b}{b}\Bigr)^2 .
$$

Voor $b=20$ is $\mathbb E\approx 0{,}18$ en $\mathrm{sd}\approx 0{,}22$ per molecuul. Zit de helft van 250 vragen in zulke blokken, dan is de standaardafwijking van de panelscore alleen al door de volgorde ongeveer $0{,}22\sqrt{0{,}5/250}\approx 0{,}010$. Het verwachte bereik over vijf willekeurige volgordes is ongeveer 2,3 standaardafwijkingen, dus ongeveer 0,023. Dat is dezelfde orde als de gemeten 0,029; de rest komt van grotere blokken (mediaan 20, p90 183).

**De volgorde bij gelijke scores is dus een echte bron van meetruis.** Ze moet deterministisch en structureel worden vastgelegd.

**Kalibratie van het panel.** De twee poorten uit het veld (hoofdstuk 88, § 6) zijn een praktische vorm van wat de literatuur leert:

- het panel moet de eigen klassementsgeschiedenis in de juiste volgorde reproduceren;
- een wijziging die bekend nul oplevert, moet ook nul geven.

Het panel wordt dan als instrument gevalideerd voordat het als rechter optreedt.

## 10. Representaties die in notebooks opdoken: JEPA, EGNN en spectrumtransformers

**JEPA en I-JEPA.** LeCuns positiepaper stelt voorspellende architecturen met gezamenlijke inbedding voor [71]. Die voorspellen de *representatie* van een doel vanuit de representatie van een context, in plaats van het doel zelf te reconstrueren. I-JEPA werkt dat uit voor beelden [72]. Een contextencoder ziet één blok, en een voorspeller regresseert de inbeddingen van gemaskeerde doelblokken. Het verlies is

$$
\frac1M\sum_i\sum_{j\in B_i}\lVert\hat s_y(j)-s_y(j)\rVert^2 .
$$

De doelencoder is een exponentieel voortschrijdend gemiddelde van de contextencoder.

Voor spectra is dat een aantrekkelijke voortraining voor een **eigen** spectrumtoren onder zero-trust: gemaskeerde pieken, voorspeld in representatieruimte, op onze 2,5 miljoen trainingsspectra. De risico's zijn instorting van de representatie en een sterke afhankelijkheid van de maskeerstrategie [72]. De positiepaper is een voorstel, geen empirisch resultaat [71]. Geen notebook in het veld liet een werkende JEPA-encoder met bewijs zien (hoofdstuk 88).

**E(n)-equivariante GNN's** [73] werken kenmerken en coördinaten van knopen bij:

$$
m_{ij}=\phi_e(h_i,h_j,\lVert x_i-x_j\rVert^2,a_{ij}),\quad x_i'=x_i+C\sum_{j\ne i}(x_i-x_j)\phi_x(m_{ij}),\quad h_i'=\phi_h\Bigl(h_i,\sum_j m_{ij}\Bigr)
$$

Daarmee zijn ze equivariant onder rotatie, translatie, spiegeling en permutatie.

**Theoretisch past dit slecht bij onze maat.** Equivariantie op 3D-conformeren draagt informatie die MS/MS nauwelijks vastlegt. Conformeergeneratie is stochastisch, en InChIKey14 negeert stereochemie. Een 3D-GNN voegt dus invoerruis toe, tenzij over conformeren wordt gemiddeld. Volledig verbonden EGNN-lagen zijn bovendien $O(N^2)$ in het aantal atomen (eigen afleiding, naar [73]). Het notebook met "EGNN" in de titel bleek bij lezing een tweedimensionale gerichte-randen-GNN te gebruiken (T1). Dat is de juiste keuze.

**Spectrumtransformers.** Een spectrum is een verzameling pieken van variabele grootte. Zelfaandacht zonder positiecodering is permutatie-equivariant en past dus bij verzamelingen, mits $m/z$ met voldoende resolutie wordt ingebed. Voorbeelden zijn de Fourier-kenmerken van T4 en de formuletokens van MIST [9]. DreaMS traint voor op gemaskeerde pieken en de volgorde van retentietijden [10]. De verzamelingsencoder van T4 leest alle spectra van een molecuul samen en is daarmee een geleerd alternatief voor maximum- of gemiddelde-aggregatie over energieën.

## 11. Formulebepaling en het verkleinen van kandidatenlijsten

Formulebepaling somt elementvectoren op met $|\sum_e n_em_e-M_q|\le\epsilon$, en filtert en rangschikt die daarna.

**Massanauwkeurigheid is niet genoeg.** Kind en Fiehn toonden dat er zelfs onder 1 ppm voor hogere massa's veel formules mogelijk blijven. Isotoopverhoudingen verwijderen meer dan 95% van de foute kandidaten [75]. Hun "zeven gouden regels" verkleinen de formuleruimte tot 2.000 Da van ongeveer 8 miljard naar 623 miljoen [76].

**Scoremethoden.**

- **SIRIUS** scoort isotooppatronen [74] en fragmentatiebomen [28, 29].
- **ZODIAC** rangschikt formules collectief [77].
- **BUDDY** stelt formules van onderaf voor, uit fragmenten en verliezen [78].
- **MIST-CF** leert een energie over paren (formule, adduct), met een softmax tegen tot 32 harde lokvogelformules [79]:

$$
\mathcal L=-\log\frac{e^{G_\theta(F^{\ast},A^{\ast},S)}}{e^{G_\theta(F^{\ast},A^{\ast},S)}+\sum_{k=1}^{K}e^{G_\theta(F^{(k)},A^{(k)},S)}} .
$$

Dat is opnieuw InfoNCE, nu in de formuleruimte. Het evenaart de winnende SIRIUS-inzending op CASMI 2022 en verslaat SIRIUS zonder afstelling met 18% [79].

**Een harde formulefilter is riskant.** Hij zet $\mathrm{RR}=0$ zodra de formule fout is. De hedge is marginaliseren over de beste formulehypothesen (eigen afleiding):

$$
P(m\mid S)=\sum_F P(m\mid S,F)\,P(F\mid S).
$$

**Twee gevolgen voor ons.**

- **De formuleblokken van T4** zijn per constructie zachte formulehypothesen. Ze sluiten niets uit, maar ordenen alleen binnen een blok. Dat is de veilige manier om formule-informatie te gebruiken.
- **De 72% van de kandidaten die de ware formule delen** (D1) betekent dat de formule bij ons al grotendeels vastligt. De resterende moeilijkheid is isomeerscheiding, precies de toestand van MIST in de formulevariant van MassSpecGym: een kleinere lijst met hardere negatieven.

## 12. Synthese: wat de theorie voorspelt

Uit de theorie volgen zes voorspellingen. Elk ervan is toetsbaar met de vooraf vastgelegde toetsen van hoofdstuk 88.

1. **Isomeerscheiding is de grootste hefboom, en vraagt een generatief voorwaarts model** (§ 2, § 8.4, § 11). De formule ligt grotendeels vast, en vingerafdrukken zijn bijna blind voor positie. Alleen een model van de intensiteitsverdeling met de ladingsplaats als latente variabele kan positie-isomeren scheiden. Het moet generatief getraind zijn, zodat de likelihood zuiver blijft.
2. **Contrastieve training helpt alleen met lokvogels uit de eigen inferentiepool** (§ 3.3). Anders bevat het optimum een herkomstterm $\log p_{\mathrm{train}}-\log q$. Een controle met een leeg spectrum is daarvoor de directe meting.
3. **Gerichte generatie verslaat brede expansie** zolang een gericht product de waarheid minder dan ongeveer twintig keer zo vaak verslaat als een breed product (§ 6.2). Het bereik ligt bovendien hoger.
4. **Rang 1 moet beschermd worden.** Wisselen mag alleen met een marge of via een conjunctie van onafhankelijke getuigen, met drempels die vastliggen buiten het klassement (§ 8). De vloek van de optimalisator en de gewichten $1/r$ maken vrije fusie op rang 1 structureel verliesgevend.
5. **Kanscorrectie en zeldzaamheidsweging verwijderen een groottebias** (§ 5). Die bias benadeelt onze grote glycosidekandidaten. Zonder correctie beloont fragmentverklaring combinatorische rijkdom in plaats van juistheid.
6. **Meet eerst eerlijk** (§ 9). Dat betekent een structuurgescheiden panel, gekalibreerd aan de eigen klassementsgeschiedenis, en deterministische beslissingen bij gelijke scores. Gepaarde verschillen onder de ruisvloer behandelen we als ties.

Deze rangorde valt samen met de prioriteitentabel in hoofdstuk 88, § 7. Dat is geen toeval: die tabel is na deze analyse opgesteld. De toetsen moeten uitwijzen of de theorie in onze pijplijn standhoudt.

## Bronnen bij de hoofdstukken 88 en 89

De verificatiecodes geven aan hoe elke bron is gecontroleerd:

- **CR:** metadata bevestigd via de Crossref-API;
- **FT:** de volledige primaire tekst of de pdf van de uitgever is gelezen;
- **AX:** het arXiv-record of de pdf is gelezen;
- **PR:** de vermelding in de proceedings is via zoeken gevonden;
- **RL:** alleen bevestigd uit de referentielijst van een ander artikel.

Details die niet in een primaire bron bevestigd konden worden, zijn bij de bron vermeld. Afleidingen die in de tekst als "eigen afleiding" gemarkeerd zijn, komen niet uit de geciteerde bronnen.

1. van den Oord A, Li Y, Vinyals O (2018). Representation Learning with Contrastive Predictive Coding. arXiv:1807.03748. [AX]
2. Radford A, Kim JW, Hallacy C, Ramesh A, Goh G, Agarwal S, Sastry G, Askell A, Mishkin P, Clark J, Krueger G, Sutskever I (2021). Learning Transferable Visual Models From Natural Language Supervision. Proc. 38th ICML, PMLR 139:8748–8763. arXiv:2103.00020. [AX, PR]
3. Tian Y, Krishnan D, Isola P (2020). Contrastive Multiview Coding. In: Computer Vision – ECCV 2020, LNCS 12356, pp. 776–794. DOI 10.1007/978-3-030-58621-8_45. arXiv:1906.05849. [CR, AX; the ECCV venue is inferred from the LNCS volume]
4. Robinson J, Chuang C-Y, Sra S, Jegelka S (2021). Contrastive Learning with Hard Negative Samples. ICLR 2021. arXiv:2010.04592. [AX, PR]
5. Chuang C-Y, Robinson J, Lin Y-C, Torralba A, Jegelka S (2020). Debiased Contrastive Learning. Advances in Neural Information Processing Systems 33 (NeurIPS 2020). arXiv:2007.00224. [AX, PR]
6. Wang F, Liu H (2021). Understanding the Behaviour of Contrastive Loss. Proc. IEEE/CVF CVPR 2021, pp. 2495–2504. DOI 10.1109/CVPR46437.2021.00252. [CR]
7. Kalia A, Zhou Chen Y, Krishnan D, Hassoun S (2025). JESTR: Joint Embedding Space Technique for Ranking candidate molecules for the annotation of untargeted metabolomics data. *Bioinformatics* 41(7): btaf354. DOI 10.1093/bioinformatics/btaf354. Preprint arXiv:2411.14464. [CR, AX full HTML v3]
8. Xie T, Zhang H, Yang Q, Sun J, Wang Y, Long J, Zhang Z, Lu H (2025). CSU-MS²: A Contrastive Learning Framework for Cross-Modal Compound Identification from MS/MS Spectra to Molecular Structures. *Analytical Chemistry* 97(25): 13350–13360. DOI 10.1021/acs.analchem.5c01594. [CR; method details UNVERIFIED]
9. Goldman S, Wohlwend J, Stražar M, Haroush G, Xavier RJ, Coley CW (2023). Annotating metabolite mass spectra with domain-inspired chemical formula transformers. *Nature Machine Intelligence* 5(9): 965–979. DOI 10.1038/s42256-023-00708-3. [CR; contrastive settings taken from the official repository README and code, github.com/samgoldman97/mist]
10. Bushuiev R, Bushuiev A, Samusevich R, Brungs C, Sivic J, Pluskal T (2025, online). Self-supervised learning of molecular representations from millions of tandem mass spectra using DreaMS. *Nature Biotechnology* 44(4): 630–640. DOI 10.1038/s41587-025-02663-3. [CR; print volume and year per Crossref]
11. Bushuiev R, Bushuiev A, de Jonge NF, Young A, Kretschmer F, … Stravs MA, Böcker S, Sivic J, Pluskal T (30 authors) (2024). MassSpecGym: A benchmark for the discovery and identification of molecules. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2410.23326. [AX full HTML v3, PR]
12. Heinonen M, Shen H, Zamboni N, Rousu J (2012). Metabolite identification and molecular fingerprint prediction through machine learning. *Bioinformatics* 28(18): 2333–2341. DOI 10.1093/bioinformatics/bts437. [CR]
13. Dührkop K, Shen H, Meusel M, Rousu J, Böcker S (2015). Searching molecular structure databases with tandem mass spectra using CSI:FingerID. *PNAS* 112(41): 12580–12585. DOI 10.1073/pnas.1509788112. [CR; the score definitions are taken from their restatement in [15]]
14. Platt JC (2000). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. In: Smola AJ, Bartlett P, Schölkopf B, Schuurmans D (eds), *Advances in Large Margin Classifiers*. MIT Press. [RL from [17]; chapter title, editors and pages UNVERIFIED]
15. Ludwig M, Dührkop K, Böcker S (2018). Bayesian networks for mass spectrometric metabolite identification via molecular fingerprints. *Bioinformatics* 34(13): i333–i340. DOI 10.1093/bioinformatics/bty245. [CR, FT; formulas transcribed from the rendered pages]
16. Chow CK, Liu CN (1968). Approximating discrete probability distributions with dependence trees. *IEEE Transactions on Information Theory* 14(3): 462–467. DOI 10.1109/TIT.1968.1054142. [CR]
17. Hoffmann MA, Nothias L-F, Ludwig M, Fleischauer M, Gentry EC, Witting M, Dorrestein PC, Dührkop K, Böcker S (2022; online 2021). High-confidence structural annotation of metabolites absent from spectral libraries. *Nature Biotechnology* 40(3): 411–421. DOI 10.1038/s41587-021-01045-9. [CR, FT]
18. Dührkop K, Fleischauer M, Ludwig M, Aksenov AA, Melnik AV, Meusel M, Dorrestein PC, Rousu J, Böcker S (2019). SIRIUS 4: a rapid tool for turning tandem mass spectra into metabolite structure information. *Nature Methods* 16(4): 299–302. DOI 10.1038/s41592-019-0344-8. [CR]
19. Brouard C, Shen H, Dührkop K, d'Alché-Buc F, Böcker S, Rousu J (2016). Fast metabolite identification with Input Output Kernel Regression. *Bioinformatics* 32(12): i28–i36. DOI 10.1093/bioinformatics/btw246. [CR]
20. Keich U, Noble WS (2015). On the importance of well-calibrated scores for identifying shotgun proteomics spectra. *Journal of Proteome Research* 14(2): 1147–1160. DOI 10.1021/pr5010983. [CR]
21. Dührkop K, Nothias L-F, Fleischauer M, Reher R, Ludwig M, Hoffmann MA, Petras D, Gerwick WH, Rousu J, Dorrestein PC, Böcker S (2021). Systematic classification of unknown metabolites using high-resolution fragmentation mass spectra. *Nature Biotechnology* 39(4): 462–471. DOI 10.1038/s41587-020-0740-8. [CR]
22. Wolf S, Schmidt S, Müller-Hannemann M, Neumann S (2010). In silico fragmentation for computer assisted identification of metabolite mass spectra. *BMC Bioinformatics* 11: 148. DOI 10.1186/1471-2105-11-148. [CR, FT]
23. Ruttkies C, Schymanski EL, Wolf S, Hollender J, Neumann S (2016). MetFrag relaunched: incorporating strategies beyond in silico fragmentation. *Journal of Cheminformatics* 8: 3. DOI 10.1186/s13321-016-0115-9. [CR, FT]
24. Ridder L, van der Hooft JJJ, Verhoeven S, de Vos RCH, van Schaik R, Vervoort J (2012). Substructure-based annotation of high-resolution multistage MSⁿ spectral trees. *Rapid Communications in Mass Spectrometry* 26(20): 2461–2471. DOI 10.1002/rcm.6364. [CR]
25. Verdegem D, Lambrechts D, Carmeliet P, Ghesquière B (2016). Improved metabolite identification with MIDAS and MAGMa through MS/MS spectral dataset-driven parameter optimization. *Metabolomics* 12(6): 98. DOI 10.1007/s11306-016-1036-3. [CR]
26. Allen F, Greiner R, Wishart D (2015; online 2014). Competitive fragmentation modeling of ESI-MS/MS spectra for putative metabolite identification. *Metabolomics* 11(1): 98–110. DOI 10.1007/s11306-014-0676-4. Preprint arXiv:1312.0264. [CR, AX]
27. Wang F, Liigand J, Tian S, Arndt D, Greiner R, Wishart DS (2021). CFM-ID 4.0: More Accurate ESI-MS/MS Spectral Prediction and Compound Identification. *Analytical Chemistry* 93(34): 11692–11700. DOI 10.1021/acs.analchem.1c01465. [CR]
28. Böcker S, Rasche F (2008). Towards de novo identification of metabolites by analyzing tandem mass spectra. *Bioinformatics* 24(16): i49–i55. DOI 10.1093/bioinformatics/btn270. [CR]
29. Böcker S, Dührkop K (2016). Fragmentation trees reloaded. *Journal of Cheminformatics* 8: 5. DOI 10.1186/s13321-016-0116-8. Preprint arXiv:1412.1929. [CR, AX]
30. Hufsky F, Scheubert K, Böcker S (2014). Computational mass spectrometry for small-molecule fragmentation. *TrAC Trends in Analytical Chemistry* 53: 41–48. DOI 10.1016/j.trac.2013.09.008. [CR, FT of the author preprint]
31. Elias JE, Gygi SP (2007). Target-decoy search strategy for increased confidence in large-scale protein identifications by mass spectrometry. *Nature Methods* 4(3): 207–214. DOI 10.1038/nmeth1019. [CR; the 2D/(T+D) form is the common restatement and was not read in the paper]
32. Scheubert K, Hufsky F, Petras D, Wang M, Nothias L-F, Dührkop K, Bandeira N, Dorrestein PC, Böcker S (2017). Significance estimation for large scale metabolomics annotations by spectral matching. *Nature Communications* 8: 1494. DOI 10.1038/s41467-017-01318-5. [CR, FT]
33. Palmer A, Phapale P, Chernyavsky I, Lavigne R, Fay D, Tarasov A, Kovalev V, Fuchser J, Nikolenko S, Pineau C, Becker M, Alexandrov T (2017; online 2016). FDR-controlled metabolite annotation for high-resolution imaging mass spectrometry. *Nature Methods* 14(1): 57–60. DOI 10.1038/nmeth.4072. [CR; the decoy-adduct detail is from my knowledge and was not read in the paper]
34. Spärck Jones K (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation* 28(1): 11–21. DOI 10.1108/eb026526. [CR]
35. Robertson S (2004). Understanding inverse document frequency: on theoretical arguments for IDF. *Journal of Documentation* 60(5): 503–520. DOI 10.1108/00220410410560582. [CR]
36. Schymanski EL, Ruttkies C, Krauss M, Brouard C, Kind T, Dührkop K, Allen F, Vaniya A, Verdegem D, Böcker S, Rousu J, Shen H, Tsugawa H, Sajed T, et al. (2017). Critical Assessment of Small Molecule Identification 2016: automated methods. *Journal of Cheminformatics* 9: 22. DOI 10.1186/s13321-017-0207-1. [CR; 17 authors]
37. Djoumbou-Feunang Y, Fiamoncini J, Gil-de-la-Fuente A, Greiner R, Manach C, Wishart DS (2019). BioTransformer: a comprehensive computational tool for small molecule metabolism prediction and metabolite identification. *Journal of Cheminformatics* 11: 2. DOI 10.1186/s13321-018-0324-5. [CR]
38. de Bruyn Kops C, Šícho M, Mazzolari A, Kirchmair J (2021; online 2020). GLORYx: Prediction of the Metabolites Resulting from Phase 1 and Phase 2 Biotransformations of Xenobiotics. *Chemical Research in Toxicology* 34(2): 286–299. DOI 10.1021/acs.chemrestox.0c00224. [CR; the "BioTransformer outputs unranked" point comes from a search summary, not a reading of the paper]
39. Jeffryes JG, Colastani RL, Elbadawi-Sidhu M, Kind T, Niehaus TD, Broadbelt LJ, Hanson AD, Fiehn O, Tyo KEJ, Henry CS (2015). MINEs: open access databases of computationally predicted enzyme promiscuity products for untargeted metabolomics. *Journal of Cheminformatics* 7: 44. DOI 10.1186/s13321-015-0087-1. [CR]
40. Watrous J, Roach P, Alexandrov T, Heath BS, Yang JY, Kersten RD, van der Voort M, Pogliano K, Gross H, Raaijmakers JM, Moore BS, Laskin J, Bandeira N, Dorrestein PC (2012). Mass spectral molecular networking of living microbial colonies. *PNAS* 109(26): E1743–E1752. DOI 10.1073/pnas.1203689109. [CR; pages from the PubMed-derived record]
41. Wang M, Carver JJ, Phelan VV, Sanchez LM, Garg N, Peng Y, Nguyen DD, Watrous J, Kapono CA, Luzzatto-Knaan T, et al. (>120 authors) (2016). Sharing and community curation of mass spectrometry data with Global Natural Products Social Molecular Networking. *Nature Biotechnology* 34(8): 828–837. DOI 10.1038/nbt.3597. [CR]
42. de Jonge NF, Louwen JJR, Chekmeneva E, Camuzeaux S, Vermeir FJ, Jansen RS, Huber F, van der Hooft JJJ (2023). MS2Query: reliable and scalable MS2 mass spectra-based analogue search. *Nature Communications* 14: 1752. DOI 10.1038/s41467-023-37446-4. [CR, FT]
43. Zare Shahneh MR, Strobel M, Vitale GA, Geibel C, El Abiead Y, Garg N, Wagner B, Forchhammer K, Aron A, Phelan VV, Petras D, Wang M (2024). ModiFinder: Tandem Mass Spectral Alignment Enables Structural Modification Site Localization. *Journal of the American Society for Mass Spectrometry* 35(11): 2564–2578. DOI 10.1021/jasms.4c00061. [CR]
44. Morreel K, Saeys Y, Dima O, Lu F, Van de Peer Y, Vanholme R, Ralph J, Vanholme B, Boerjan W (2014). Systematic structural characterization of metabolites in *Arabidopsis* via candidate substrate-product pair networks. *The Plant Cell* 26(3): 929–945. DOI 10.1105/tpc.113.122242. [CR]
45. Walsh CT (2023). Tailoring enzyme strategies and functional groups in biosynthetic pathways. *Natural Product Reports* 40(2): 326–386. DOI 10.1039/d2np00048b. [CR]
46. Thibodeaux CJ, Melançon CE, Liu H-w (2007). Unusual sugar biosynthesis and natural product glycodiversification. *Nature* 446(7139): 1008–1016. DOI 10.1038/nature05814. [CR]
47. Walsh CT, Tang Y (2017). *Natural Product Biosynthesis: Chemical Logic and Enzymatic Machinery*. Royal Society of Chemistry, London. ISBN 978-1-78801-076-4 (print). [library and bookseller records; a 2nd edition was later published]
48. Stravs MA, Dührkop K, Böcker S, Zamboni N (2022). MSNovelist: de novo structure generation from mass spectra. *Nature Methods* 19(7): 865–870. DOI 10.1038/s41592-022-01486-3. [CR]
49. Litsa EE, Chenthamarakshan V, Das P, Kavraki LE (2023). An end-to-end deep learning framework for translating mass spectra to de-novo molecules. *Communications Chemistry* 6: 132. DOI 10.1038/s42004-023-00932-3. [CR]
50. Shrivastava AD, Swainston N, Samanta S, Roberts I, Wright Muelas M, Kell DB (2021). MassGenie: A Transformer-Based Deep Learning Method for Identifying Small Molecules from Their Mass Spectra. *Biomolecules* 11(12): 1793. DOI 10.3390/biom11121793. [CR]
51. Bohde M, Manjrekar M, Wang R, Ji S, Coley CW (2025). DiffMS: Diffusion Generation of Molecules Conditioned on Mass Spectra. Proc. ICML 2025 (PMLR vol. 267). arXiv:2502.09571. [AX full HTML v2, PR; full given names not checked]
52. Wang Y, Chen X, Liu L, Hassoun S (2025). MADGEN: Mass-Spec attends to De Novo Molecular generation. ICLR 2025. arXiv:2501.01950. [AX full HTML v4, PR]
53. Burges C, Shaked T, Renshaw E, Lazier A, Deeds M, Hamilton N, Hullender G (2005). Learning to rank using gradient descent. Proc. 22nd ICML, pp. 89–96. DOI 10.1145/1102351.1102363. [CR]
54. Burges CJC, Ragno R, Le QV (2007). Learning to Rank with Nonsmooth Cost Functions. In: *Advances in Neural Information Processing Systems 19* (NIPS 2006), pp. 193–200. [PR]
55. Burges CJC (2010). From RankNet to LambdaRank to LambdaMART: An Overview. Microsoft Research Technical Report MSR-TR-2010-82. [MSR listing; full text not opened; that it treats MRR explicitly is UNVERIFIED]
56. Järvelin K, Kekäläinen J (2002). Cumulated gain-based evaluation of IR techniques. *ACM Transactions on Information Systems* 20(4): 422–446. DOI 10.1145/582415.582418. [CR]
57. Voorhees EM (1999/2000). The TREC-8 Question Answering Track Report. In: *Proc. TREC-8*, NIST Special Publication 500-246, pp. 77–82. [NIST listing; NIST dates it 2000, and pages are per a secondary source]
58. Chow CK (1970). On optimum recognition error and reject tradeoff. *IEEE Transactions on Information Theory* 16(1): 41–46. DOI 10.1109/TIT.1970.1054406. [CR]
59. Geifman Y, El-Yaniv R (2017). Selective Classification for Deep Neural Networks. *Advances in Neural Information Processing Systems 30* (NeurIPS 2017). arXiv:1705.08500. [AX, PR]
60. Smith JE, Winkler RL (2006). The Optimizer's Curse: Skepticism and Postdecision Surprise in Decision Analysis. *Management Science* 52(3): 311–322. DOI 10.1287/mnsc.1050.0451. [CR; a 2007 author correction of Fig. 3 exists]
61. Kapoor S, Narayanan A (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns* 4(9): 100804. DOI 10.1016/j.patter.2023.100804. [CR, AX full text]
62. Kaufman S, Rosset S, Perlich C, Stitelman O (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data* 6(4): Article 15, 1–21. DOI 10.1145/2382577.2382579. [CR]
63. Geirhos R, Jacobsen J-H, Michaelis C, Zemel R, Brendel W, Bethge M, Wichmann FA (2020). Shortcut learning in deep neural networks. *Nature Machine Intelligence* 2(11): 665–673. DOI 10.1038/s42256-020-00257-z. [CR]
64. Blum A, Hardt M (2015). The Ladder: A Reliable Leaderboard for Machine Learning Competitions. Proc. 32nd ICML, PMLR 37: 1006–1014. arXiv:1502.04585. [AX full text, PR]
65. Dwork C, Feldman V, Hardt M, Pitassi T, Reingold O, Roth A (2015). The reusable holdout: Preserving validity in adaptive data analysis. *Science* 349(6248): 636–638. DOI 10.1126/science.aaa9375. [CR]
66. Roelofs R, Shankar V, Recht B, Fridovich-Keil S, Hardt M, Miller J, Schmidt L (2019). A Meta-Analysis of Overfitting in Machine Learning. *Advances in Neural Information Processing Systems 32* (NeurIPS 2019). [PR; author order UNVERIFIED because listings disagree]
67. Kretschmer F, Seipp J, Ludwig M, Klau GW, Böcker S (2025). Coverage bias in small molecule machine learning. *Nature Communications* 16: 554. DOI 10.1038/s41467-024-55462-w. [CR]
68. Bemis GW, Murcko MA (1996). The Properties of Known Drugs. 1. Molecular Frameworks. *Journal of Medicinal Chemistry* 39(15): 2887–2893. DOI 10.1021/jm9602928. [CR]
69. Wu Z, Ramsundar B, Feinberg EN, Gomes J, Geniesse C, Pappu AS, Leswing K, Pande V (2018). MoleculeNet: a benchmark for molecular machine learning. *Chemical Science* 9(2): 513–530. DOI 10.1039/C7SC02664A. [CR]
70. Heller SR, McNaught A, Pletnev I, Stein S, Tchekhovskoi D (2015). InChI, the IUPAC International Chemical Identifier. *Journal of Cheminformatics* 7: 23. DOI 10.1186/s13321-015-0068-4. [CR, FT]
71. LeCun Y (2022). A Path Towards Autonomous Machine Intelligence. Version 0.9.2, 27 June 2022. OpenReview (id BZ5a1r-kVsf). [secondary sources only; primary PDF not opened]
72. Assran M, Duval Q, Misra I, Bojanowski P, Vincent P, Rabbat M, LeCun Y, Ballas N (2023). Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture. Proc. IEEE/CVF CVPR 2023, pp. 15619–15629. DOI 10.1109/CVPR52729.2023.01499. arXiv:2301.08243. [CR, AX]
73. Satorras VG, Hoogeboom E, Welling M (2021). E(n) Equivariant Graph Neural Networks. Proc. 38th ICML, PMLR 139: 9323–9332. arXiv:2102.09844. [AX, PR]
74. Böcker S, Letzel MC, Lipták Z, Pervukhin A (2009; online 2008). SIRIUS: decomposing isotope patterns for metabolite identification. *Bioinformatics* 25(2): 218–224. DOI 10.1093/bioinformatics/btn603. [CR author order; one repository lists a different order]
75. Kind T, Fiehn O (2006). Metabolomic database annotations via query of elemental compositions: Mass accuracy is insufficient even at less than 1 ppm. *BMC Bioinformatics* 7: 234. DOI 10.1186/1471-2105-7-234. [CR]
76. Kind T, Fiehn O (2007). Seven Golden Rules for heuristic filtering of molecular formulas obtained by accurate mass spectrometry. *BMC Bioinformatics* 8: 105. DOI 10.1186/1471-2105-8-105. [CR]
77. Ludwig M, Nothias L-F, Dührkop K, Koester I, Fleischauer M, Hoffmann MA, Petras D, Vargas F, Morsy M, Aluwihare L, Dorrestein PC, Böcker S (2020). Database-independent molecular formula annotation using Gibbs sampling through ZODIAC. *Nature Machine Intelligence* 2(10): 629–641. DOI 10.1038/s42256-020-00234-6. [CR]
78. Xing S, Shen S, Xu B, Li X, Huan T (2023). BUDDY: molecular formula discovery via bottom-up MS/MS interrogation. *Nature Methods* 20(6): 881–890. DOI 10.1038/s41592-023-01850-x. [CR]
79. Goldman S, Xin J, Provenzano J, Coley CW (2024; online 2023). MIST-CF: Chemical Formula Inference from Tandem Mass Spectra. *Journal of Chemical Information and Modeling* 64(7): 2421–2431. DOI 10.1021/acs.jcim.3c01082. Preprint arXiv:2307.08240. [CR, AX full text]
