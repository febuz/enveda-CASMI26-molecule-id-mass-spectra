# Voorwaarts model: voorwaarden voor bewijs van werking

Dit hoofdstuk werkt een vraag van de eigenaar uit (24-11): wat is een voorwaarts model dat wél werkt, en hoe bouwen we het zelf? Het verbindt de theorie uit hoofdstuk 89 (§ 2) met de voorbeelden uit het openbare veld (hoofdstukken 86, 88 en de top-3000-analyse), met onze eigen proef T1-v2 en met het ontwerp van T1-v3. De experimenten zijn vooraf vastgelegd in de auditlog; de uitkomsten worden hier bijgewerkt zodra ze binnen zijn.

## 1. Waarom een voorwaarts model

Een **invers** model, zoals onze FPNet, gaat van spectrum naar een voorspelde vingerafdruk en vergelijkt die met de kandidaten. Een **voorwaarts** model gaat de andere kant op: van kandidaatstructuur $G$ naar een voorspeld spectrum, en vergelijkt dat met het gemeten spectrum $x$. Het schat daarmee de likelihood $p(x\mid G)$. Volgens de regel van Bayes (hoofdstuk 89, § 2.1) is

$$
\log p(G\mid x)=\log p(x\mid G)+\log p(G)-\log p(x).
$$

De eerste term is het spectrale bewijs, de tweede de prior: documentatie, ouder in een biosynthetische expansie, natuurproductgelijkenis. Onze pijplijn is sterk in de prior en zwak in de eerste term waar het om **isomeren** gaat. Drie metingen laten dat zien:

- FPNet haalt op de identiteitsgescheiden validatieset een isomeer-MRR@25 van 0,535 (v5-MLP) tot 0,551 (productietransformer), tegen 0,25 bij toeval (auditlog, gap-audit 24-11). Ongeveer de helft van de isomeerbeslissingen gaat dus mis.
- Gegenereerde kandidaten (expansie, T2) hebben geen documentatie. De rangschikker vindt een gevonden gegenereerde waarheid terug met een MRR van ongeveer 0,17 (T2u, 23-11).
- Biologische annotatie als rangschiksignaal herhaalt vooral documentatie: de beste combinatie van de vijf biologische modules gaf +0,0006 (hoofdstuk 113, BIO5 v1/v2).

Een voorwaarts model beoordeelt elke kandidaat op de fysica van zijn fragmentatie. Het werkt dus ook voor een structuur die nooit gemeten of beschreven is. Daarmee is het de natuurlijke partner van elke route die **dekking** toevoegt: biosynthetische expansie, reactieregels uit Rhea, of kandidaten uit de taxonomische en enzymnetwerken van hoofdstuk 113. Die routes leveren nieuwe structuren; het voorwaartse model maakt ze rangschikbaar zonder te leunen op hoe bekend een molecuul is.

Dat past bij het patroon dat zcode in de overdracht van ontwikkelwinst naar het klassement vond (bus 342): stappen die kandidaten toevoegen voor een klasse die eerst nul scoorde, komen vrijwel volledig terug; stappen die alleen anders rangschikken op hergebruikte natuurproductpanelen houden 12–45% over.

## 2. Wat "werken" betekent

Een voorwaarts model werkt voor ons als het aan vier eisen voldoet.

1. **Isomeerscheiding boven het inverse model**, vooral op structuren die niet op de trainingsset lijken (Tanimoto tot de dichtstbijzijnde trainingsstructuur onder 0,70). Daar is FPNet het zwakst en zit klasse 3.
2. **Andere fouten dan FPNet.** Alleen een signaal dat niet al in de vingerafdruk zit, voegt in een combinatie iets toe. We meten de correlatie van de fouten.
3. **Een gekalibreerde score.** Bij twee isomeren $A$ en $B$ met elk een eigen spectrum moet het model onder $x_A$ voor $A$ kiezen en onder $x_B$ voor $B$ (de wisseltoets uit hoofdstuk 88). Een score die één kandidaat onder elk spectrum voortrekt, faalt die toets.
4. **Winst in de rangschikker, niet ernaast.** Het voorwaartse model is een kenmerk dat de rangschikker leert te wegen, binnen groepen kandidaten met dezelfde formule. Het krijgt geen vast gewicht en mag rang 1 niet vrij verschuiven.

Daarbij geldt de rapportageregel van 24-11: elke versie rapporteert paarnauwkeurigheid (accuratie), de MRR in de rangschikker en de RMSE van het voorspelde spectrum op trainings- én validatiegegevens, met het relatieve verschil in procenten. Een groeiend verschil wijst op memoriseren; een verschil rond nul of negatief wijst op lekkage of op niet-vergelijkbare sets.

## 3. Wat in het veld en in de literatuur werkte

### 3.1 Het veld (top-3000-analyse)

**Een eigen voorwaarts model buiten het klassement** (notebook 143220803, hoofdstuk 88, T1). De auteur bouwde een gerichte-randen-GNN over de kandidaatstructuur, met fragmenten na het breken van één of twee bindingen, waterstofverschuivingen en een latente protonatieplaats. Op structuurgescheiden folds en echte isomeerparen:

| ontwerp | paarnauwkeurigheid |
|---|---|
| alleen structuurprior | 0,487 |
| groepskruisentropie (discriminatief) | 0,598 |
| generatief | 0,640 |
| generatief + mengsel over protonatieplaatsen | **0,645** |
| ICEBERG 2.1 (gewichten van een derde partij), dezelfde groepen | 0,534 |

Twee lessen: generatieve training wint van discriminatieve (hoofdstuk 89, § 2.1 verklaart waarom), en een klein eigen model kan een groot extern model verslaan op de vraag die ertoe doet.

**Klassementsbewijs uit de publieke lijn** (notebook "CASMI26 0.495: what moved the board, 60 arms", 170 gescoorde inzendingen; tabel "the climb"). Elke rij is één inzending die het eigen record verbeterde:

| stap | klassement | verschil |
|---|---|---|
| fusie van twee lijsten plus de ICEBERG/GLACIER-uniestap | 0,395 | +0,010 |
| idem, GLACIER scoort alleen [M+H]+-spectra | 0,403 | +0,008 |
| "ICEBERG where GLACIER is blind" | 0,438 | +0,003 |
| fragmentscore ook op moleculen die alleen ICEBERG kent | 0,440 | −0,001 |

Elke stap afzonderlijk is kleiner dan de ruis van het klassement (±0,02). Samen zijn ze consistent positief, en ze tonen twee ontwerpregels. Ten eerste: een voorwaarts model alleen laten spreken over de adducten waarop het getraind is (+0,008). Ten tweede: het model gebruiken als **getuige**. In dezelfde pijplijn mag een isomeer van de leider (zelfde formule, rang 2–6) alleen rang 1 overnemen als het duidelijk meer fragmentintensiteit verklaart, hoger scoort bij het neurale model, én steun krijgt van de eigen top-5 van de zoekmachines of van de voorwaartse modellen GLACIER en ICEBERG.

**Hoe vaak het veld voorwaartse modellen noemt** (hoofdstukken 86 en 87). ICEBERG (1.160 notebooks), GLACIER (1.142) en FIORA (405) worden veel genoemd. FIORA staat 1,26× vaker in de notebooks van rang 11–500 dan gemiddeld; de mediane *geclaimde* score van notebooks die FIORA noemen is 0,487. Een vermelding is geen aangetoond gebruik, en een geclaimde notebookscore is geen eigenschap van FIORA. Deze getallen tonen dus alleen dat de sterkere notebooks voorwaartse modellen inzetten.

**Wat misging** (hoofdstuk 88, anti-lessen). Een eigen NEIMS-achtig model kostte −0,022 op het klassement. MetFrag-lite op alle moleculen ging van 0,404 naar 0,390 (offline). Een vast gewicht 2,0 voor een voorwaarts model zakte van 0,386 naar 0,352. Een zwak of onbeheerst ingezet voorwaarts model schaadt dus. De les is niet "geen voorwaarts model", maar: alleen binnen dezelfde formule, alleen waar het getraind is, en met een geleerd gewicht.

### 3.2 De literatuur

- **CFM-ID** modelleert fragmentatie als een stochastisch proces met geleerde breukkansen; versie 4.0 verbeterde de voorspelling van ESI-MS/MS-spectra en de identificatie [1].
- **ICEBERG** (Goldman, Li en Coley) combineert een generator die substructuurfragmenten opsomt met een module die hun intensiteit schat. Op NPLIB1 verhoogt het de cosinusgelijkenis van voorspelde spectra met 10% (0,63 tegen 0,57) ten opzichte van een recente referentiemethode; volgens de auteurs is het voordeel groter op een moeilijkere scaffold-split van NIST20 [2].
- **FIORA** (Nowatzky e.a.) is een grafisch neuraal netwerk dat per binding uit de lokale moleculaire omgeving leert welke fragmentionen ontstaan. De auteurs rapporteren betere voorspellingen dan ICEBERG en CFM-ID; het model voorspelt ook retentietijd en botsingsdoorsnede [3].

Onze T1 hoort bij dezelfde familie als FIORA: de bijdrage van een fragment is een som over de gebroken bindingen van een functie van de toestanden van die binding in een gerichte-randen-GNN. Het verschil zit in de latente protonatieplaats en in de generatieve score.

Zero-trust staat gebruik van externe code of gewichten niet toe. Wat wel mag, en wat T1 doet, is een gepubliceerde methode zelf bouwen uit de primaire bron en zelf trainen op de wedstrijddata.

## 4. Theorie: waarom de score gekalibreerd moet zijn

### 4.1 De score van T1

Voor een kandidaat $G$ voorspelt T1 een verdeling $q(f,k)$ over kanalen: fragmenten $f$ na één of twee bindingsbreuken, met waterstofverschuiving $k$. De score voor een spectrum met piekgewichten $y_p$ is

$$
S(G\mid x)=\sum_p y_p\log\bigl(\tilde q_p+\varepsilon\bigr),
$$

met $\tilde q_p$ de voorspelde massa binnen 20 ppm van piek $p$.

### 4.2 Een vooroordeel per kandidaat

Schrijf de score als een echte likelihoodterm plus een term die alleen van de kandidaat afhangt:

$$
S(G\mid x)=L(G\mid x)+\beta_G .
$$

$\beta_G$ ontstaat bijvoorbeeld doordat een kandidaat met meer kanalen bij toeval meer pieken raakt (hoofdstuk 88, T7: onze fragmentscore bevoordeelt grote kandidaten). Neem twee isomeren $A$ en $B$ met hun spectra $x_A$ en $x_B$. De wisseltoets slaagt als

$$
L(A\mid x_A)-L(B\mid x_A)+(\beta_A-\beta_B)>0
\quad\text{en}\quad
L(B\mid x_B)-L(A\mid x_B)+(\beta_B-\beta_A)>0 .
$$

Het verschil $\beta_A-\beta_B$ helpt de ene ongelijkheid en schaadt de andere. Zodra $|\beta_A-\beta_B|$ groter is dan de spectrale marge, faalt de wisseltoets, hoe goed $L$ ook is (eigen afleiding). T1-v2 haalde 0,597 (201 paren).

*Correctie 24-11, na de T1-cc-toets:* een lage wisselconsistentie is niet vanzelf het symptoom van zo'n vooroordeel. Ook zonder vooroordeel moeten beide richtingen goed zijn. Bij onafhankelijke fouten is de wisselconsistentie ongeveer het product van de twee richtingsnauwkeurigheden: bij $p\approx0{,}81$ is dat $p^2\approx0{,}66$. Alleen een tekort ten opzichte van $p^2$ wijst op een vooroordeel. De gemeten 0,60–0,62 ligt daar maar weinig onder.

### 4.3 De kanscorrectie

Trek van elke kandidaat zijn gemiddelde score af onder spectra van *andere* moleculen met dezelfde formule (dezelfde precursormassa, dus hetzelfde massabereik):

$$
S_{cc}(G\mid x)=S(G\mid x)-\frac{1}{|N|}\sum_{x'\in N}S(G\mid x')
= L(G\mid x)-\overline{L}(G\mid N).
$$

$\beta_G$ valt weg. Wat overblijft is een likelihoodverhouding: hoeveel beter verklaart $G$ dit spectrum dan een willekeurig spectrum van zijn eigen formule. Dat is dezelfde gedachte als de kanscorrectie voor fragmentverklaring (hoofdstuk 88, T7), nu toegepast op een geleerd model. Het is ook het spiegelbeeld van de E-waarde van COSMIC (hoofdstuk 89, § 4.2): COSMIC ijkt de score van één spectrum tegen lokvogel*kandidaten* uit PubChem, $S_{cc}$ ijkt de score van één kandidaat tegen lokvogel*spectra* van dezelfde formule.

Deze correctie is vooraf vastgelegd en getoetst op het bewaarde T1-v2-model (T1-cc, auditlog 24-11). Regel: wisselconsistentie met $S_{cc}$ ten minste 0,60 én ten minste 0,03 hoger dan met $S$, zonder dat de paarnauwkeurigheid meer dan 0,01 daalt. Slaagt de toets, dan gebruikt T1-v3 $S_{cc}$.

**Uitkomst T1-cc** (528 identiteiten, 2.634 paren, 189 wisselparen):

| maat | $S$ | $S_{cc}$ | FPNet v4 |
|---|---|---|---|
| paarnauwkeurigheid, alle paren | 0,810 | 0,821 | 0,793 |
| structuurvreemd (250 identiteiten) | 0,803 | 0,822 | 0,727 |
| wisselconsistentie | 0,603 | 0,619 | |

De correctie helpt, maar te weinig: de wisselconsistentie stijgt met +0,016 in plaats van de vereiste +0,03. Volgens de regel blijft T1-v3 bij $S$. Het vooroordeel per kandidaat verklaart de wisselconsistentie dus maar voor een klein deel; het grootste deel volgt uit de richtingsnauwkeurigheid zelf (zie de correctie hierboven). Buiten de beslisregel valt op dat het oude T1-v2 op structuurvreemde moleculen 0,08 tot 0,09 boven FPNet v4 uitkomt.

### 4.4 Generatief blijft de standaard

Een discriminatief verlies over de waarheid en opgesomde isomeren leert, op een constante na, $\log p(x\mid G)+\log\pi_{\mathcal E}(G)$: het spectrale bewijs plus een "lijkt-echt"-prior over de opgesomde verzameling (hoofdstuk 89, § 2.1). Die prior telt dubbel met onze eigen documentatie- en ouderprior en past niet bij de kandidaatbronnen bij inferentie. Het veldvoorbeeld bevestigt dat: 0,640 generatief tegen 0,598 discriminatief op echte paren. T1-v3 traint daarom generatief. Een discriminatieve term komt alleen in een vooraf vastgelegde ablatie, en dan tegen *echte* isomeren uit de trainingsset, niet tegen opgesomde.

## 5. Onze eigen proef: T1-v2

| T1-v2 (23-11, Kaggle T4, 3.572 s) | T1 | FPNet (v4, foldveilig) | verschil |
|---|---|---|---|
| alle isomeerparen (3.075 paren, 723 identiteiten) | 0,775 | 0,758 | +0,018 |
| structuurvreemd, Tanimoto < 0,70 (546 identiteiten) | 0,782 | 0,737 | +0,045 |
| wisselconsistentie (201 paren) | 0,597 | | regel ≥ 0,60 |

De vooraf vastgelegde regel vroeg ≥ 0,60 paarnauwkeurigheid, ≥ 0,60 wisselconsistentie en ≥ +0,04 marge op de hele populatie. Die regel is niet gehaald. Op de structuurvreemde deelpopulatie is het verschil wel +0,045. Die deelpopulatie stond als "apart rapporteren" vastgelegd en is inmiddels gezien; ze telt daarom als verkennend signaal, niet als bewijs.

Bij de nacontrole (24-11) kwamen vier beperkingen boven:

- **Ondertraind:** 40.000 structuren × hoogstens 3 spectra × 2 epochs, ongeveer 4% van de data, alleen [M+H]+.
- **Niet herhaalbare steekproef:** de trainingssleutels zijn niet bewaard en de selectie gebruikte een niet-geordende `unique()`. Naar verwachting zit ongeveer 15% van de 1.200 verse identiteiten in de training. T1-v2 wordt daarom niet op DEV-1000 of CONFIRM-200 gebruikt.
- **Instrumenttoken per proces anders:** de instrumentnaam werd met Pythons `hash()` op een rij afgebeeld, zonder vaste `PYTHONHASHSEED`. Binnen het trainingsproces was dat consistent; een herscoring in een nieuw proces niet.
- **Wisselconsistentie onder 0,60:** het symptoom van § 4.2.

## 6. Ontwerp van T1-v3

T1-v3 houdt de architectuur van T1 (gerichte-randen-GNN, fragmentkanalen, latente protonatieplaats, generatieve score) en verandert wat de nacontrole aanwees.

| onderdeel | T1-v2 | T1-v3 |
|---|---|---|
| trainingsdata | 40.000 structuren, ≤ 3 spectra, 2 epochs | alle trainingsidentiteiten buiten de 3.110 uitsluitingen, ≤ 5 spectra, 6–8 epochs |
| adducten | [M+H]+ | [M+H]+; [M−H]− als aparte arm met zure plaatsen |
| botsingsenergie en instrument | tokens, instrument via `hash()` | tokens via een vaste SHA-256-afbeelding |
| score | $S$ | $S$ (T1-cc haalde de regel niet; $S_{cc}$ wordt ook gerapporteerd) |
| folds | geen | twee identiteitsgeclusterde folds (OOF-scores voor de rangschikker) plus één model op de v5-uitsluitingen voor DEV |
| doorvoer | één spectrum per stap | meerdere moleculen per stap (pakketten met indexverschuiving) |
| rapportage | paarnauwkeurigheid | ook wisselconsistentie, foutcorrelatie met FPNet, en het verschil tussen trainings- en validatiegegevens |
| bewaard | model | model, trainingssleutels, foldtoewijzing, bronhashes |

**Waarom folds.** Om T1 als kenmerk in de rangschikker te gebruiken, traint de rangschikker op TRAIN-panelen. Als T1 zelf op die identiteiten getraind is, zijn zijn scores daar te mooi, en leert de rangschikker het kenmerk te sterk te vertrouwen. Dat is precies het verschil tussen trainings- en validatiegedrag waarvoor de rapportageregel waarschuwt. Daarom krijgt elke TRAIN-identiteit een score van een model dat haar niet zag (out-of-fold).

**Geregistreerde beslisregels.** T1-cc legt $S$ vast als beslisscore; $S_{cc}$ blijft secundair. De structuurvreemde DEV-subgroep is gekozen na inzage in T1-v2 en de lokkandidaten zijn aan de trainingsprocedure blootgesteld. Dit is dus een ontwikkelpopulatie, geen onafhankelijke bevestiging; een gunstige uitkomst vraagt een nieuwe, vooraf vastgelegde toets.

1. *Model.* De ontwikkelregel vergelijkt paarnauwkeurigheid met foldveilige v5-FPNet op identieke paren: minstens +0,04 op de structuurvreemde deelpopulatie; wisselconsistentie minstens 0,65 op de v4-uitgesloten identiteiten, waar T1-v3 foldveilig is, met minstens 30 wisselparen (wissels op verse DEV worden apart gerapporteerd); en op alle paren niet slechter dan FPNet min 0,01. Stop als de structuurvreemde paarnauwkeurigheid onder FPNet ligt. Dit is een ontwikkelgate, geen onafhankelijke bevestiging.
2. *Rangschikker.* De rangschikker opnieuw trainen met het OOF-kenmerk van T1, binnen groepen met dezelfde formule. Op DEV-1000, klasse 3 inclusief gegenereerde kandidaten: ten minste +0,005 op de klassementsweging, ondergrens van het 90%-interval boven nul, en klasse 1 en 2 elk niet lager dan −0,005.
3. CONFIRM-200 blijft verzegeld voor de eindfinalist en wordt niet voor T1 alleen gebruikt.

### 6.1 Onafhankelijke code-review en uitvoeringsgate

**24 november: HOLD.** Zcode vond geen CONFIRM-lekkage; de foldveilige v5-MLP gebruikt dezelfde paren. De run blijft **HOLD**: de smoke vond nul wisselparen in de eerste 60 verse DEV-identiteiten. Tel en bevries daarom eerst de cohorten; meet wissels ook op de v4-uitgesloten populatie, waar T1-v3 foldveilig is, en rapporteer verse-DEV-wissels apart. De `raw`-route eist nu ten onrechte voldoende nullspectra en sluit geldige paren met dezelfde-formule-lokkandidaten uit. Neem al die paren op voor `raw`; rapporteer $S_{cc}$ alleen op de eligible subset. Checkpoint-hash en Colab-budget zijn afgedekt. Geen GPU-run vóór de amendementen en CPU-planning; er is geen T1-v3-uitkomst of winstclaim.

**25 november: PASS.** De amendementen van 24-11 (zcode #350/#352, vastgelegd vóór enige T1-v3-uitkomst) zitten in `train_t1v3.py`:

- **A:** de wisselregel beslist op de 1.910 v4-uitgesloten identiteiten; wissels op verse DEV worden gerapporteerd.
- **B:** onder de `raw`-score heeft een waarheid geen $S_{cc}$-pool meer nodig, zodat alle paren met lokkandidaten van dezelfde formule meetellen.
- **D:** `--plan-only` telt de cohorten vooraf.
- **E:** de bootstrap is per identiteit en per formulegroep.

Zcode controleerde code, dossier en commits (sha `8912d4f3…`, commits `67b7206` en `8b2456f`) en gaf PASS op het protocol (bus #392). De oude Colab-uitvoer telt niet als beslissende evaluatie.

**26 november: de run loopt.** Na expliciet akkoord van de eigenaar is de Kaggle-GPU-job `develuse/casmi26-t1v3-train` v1 gestart:

- notebook `fa0fd890…`;
- beslisscore `raw`;
- 150.000 structuren, 6 epochs, tijdslimiet 30.000 s.

Bij de uitslag worden eerst de checkpoint-hash, de sleutels en de foldtoewijzing gecontroleerd. Pas daarna wordt de regel gelezen, met train/val-gap. Een uitkomst staat hier pas wanneer die er is; tot dan bestaat er geen T1-v3-resultaat of winstclaim.

### 6.2 Uitslag van T1-v3 (26 november)

**De controles slagen.**

- 150.000 trainingsstructuren, gelijk aan de foldtoewijzing.
- Zes epochs per fold zonder budgetstop, in 2.792 s GPU-tijd.
- Checkpoints vastgelegd (fold 0 `96fecbb0…`, fold 1 `29b4aa7c…`).

**De regel op de vooraf vastgelegde score $S$ (raw) haalt het niet:** *proceed* is onwaar, *stop* ook. Twee criteria slagen, één niet:

| Criterium | T1 | FPNet-v5 | Verschil | 90%-interval | Drempel |
|---|---:|---:|---:|---|---|
| Structuurvreemde paren | 0,726 | 0,674 | +0,052 | [+0,003, +0,099] | ≥ +0,04: gehaald |
| Alle paren | 0,731 | 0,693 | +0,038 | [+0,004, +0,071] | ≥ −0,01: gehaald |
| Wisselconsistentie (201 v4-paren) | 0,622 | — | — | [0,551, 0,689] | ≥ 0,65: **niet gehaald** |

**De secundaire score $S_{cc}$ zou wél slagen.** Op de subset met een pool van minstens twee referentiespectra:

- structuurvreemde paren +0,181 (0,855 tegen 0,674);
- alle paren +0,113;
- wisselconsistentie 0,658.

Omdat $S$ vooraf vastlag, telt dat niet als bewijs. Het is een nieuwe hypothese die een eigen, vooraf vastgelegde toets nodig heeft (§ 6.3).

**Train- en validatiegedrag.** De paarnauwkeurigheid in de eigen fold ligt op 0,95–0,97 en op DEV op 0,73–0,75: een kloof van ongeveer 22%. De DEV-waarde steeg tot de laatste epoch, dus er is geen teken van late overfitting.

**Correlatie met FPNet.** De foutmarges van T1 en FPNet correleren 0,29 ($S$) en 0,23 ($S_{cc}$). De twee modellen maken grotendeels verschillende fouten.

### 6.3 B5 end-to-end: theorie, verwachte winst en proefopzet

**Waarom de combinatie meer belooft dan elk model apart.**

*Het model.* Neem voor een paar (waarheid, lokkandidaat met dezelfde formule) de scoremarge van model $i$ als normaal verdeeld, met gemiddelde $\mu_i$ en eenheidsvariantie. De paarnauwkeurigheid is dan $p_i=\Phi(d_i)$ met $d_i=\mu_i$. Twee modellen met margecorrelatie $\rho$, optimaal lineair gecombineerd, halen

$$
d^{*}=\sqrt{\frac{d_1^{2}+d_2^{2}-2\rho\, d_1 d_2}{1-\rho^{2}}},\qquad p^{*}=\Phi(d^{*}).
$$

*De gemeten waarden ingevuld:*

| Combinatie | $d_{\text{FPNet}}$ | $d_{\text{T1}}$ | $\rho$ | $p^{*}$ | Alleen FPNet |
|---|---:|---:|---:|---:|---:|
| $S$, alle paren | 0,504 | 0,615 | 0,29 | 0,759 | 0,693 |
| $S_{cc}$, subset met pool | 0,656 | 1,066 | 0,23 | 0,874 | 0,744 |

Dit is een bovengrens voor een combinatie *met FPNet alleen*. De productierangschikker H2e weegt FPNet al samen met bibliotheek-, documentatie- en fragmentbewijs. De extra bijdrage van T1 is daarom kleiner dan dit verschil.

**Van paarnauwkeurigheid naar MRR.** Model de rang van een aanwezige waarheid als $R=1+X$, met $X$ Poisson-verdeeld met parameter $\lambda$ (het verwachte aantal kandidaten erboven). Dan geldt

$$
\mathrm{MRR}\mid\text{aanwezig}=\frac{1-e^{-\lambda}}{\lambda}.
$$

*Kalibratie* op de Z5-diagnose (H2e met T2), met MRR bij aanwezigheid en recall vóór het rangschikken:

| Klasse | MRR bij aanwezigheid | Recall | $\lambda$ |
|---|---:|---:|---:|
| 1 | 0,835 | 0,853 | ≈ 0,37 |
| 2 | 0,648 | 0,923 | ≈ 0,95 |
| 3 | 0,306 | 0,360 | ≈ 3,1 |

*Effect.* Verlaagt T1 het aantal hogere lokkandidaten met een factor $f$, dan wordt $\lambda$ gelijk aan $f\lambda$. De verwachte ontwikkelwinst (gewichten 0,25 / 0,20 / 0,55):

| $f$ | Klasse 1 | Klasse 2 | Klasse 3 | ΔLB (DEV) |
|---:|---:|---:|---:|---:|
| 0,95 | +0,006 | +0,012 | +0,005 | **+0,007** |
| 0,90 | +0,013 | +0,025 | +0,010 | **+0,014** |
| 0,85 | +0,019 | +0,037 | +0,016 | **+0,021** |

*Waarom $f$ waarschijnlijk tussen 0,85 en 0,95 ligt.* Met FPNet alleen reduceert $S_{cc}$ de foutkans van 0,256 naar 0,126, een factor 0,49. Drie redenen maken de factor naast H2e veel kleiner:

- H2e corrigeert al een deel van die fouten;
- alleen de top-50 per query krijgt een T1-score;
- $S_{cc}$ bestaat alleen voor kandidaten met minstens twee referentiespectra van dezelfde formule. In T1-v3 was dat 40% van de DEV-identiteiten.

**Wat dat op het klassement betekent.** Met de overdracht $\tau\in[0{,}3;\,1]$ uit hoofdstuk 84 (§ 6) is dat +0,002 tot +0,021 op het klassement. Boven op V24 (verwacht ≈ 0,376) zou de kans op meer dan 0,38 stijgen van ongeveer 35% naar 45–80%. Dit is een modelberekening, geen meting. De proef hieronder meet het echte $f$.

**Proefopzet** (vooraf vastgelegd in de auditlog, 26 november):

1. *Panelen.* Productiegetrouwe T9-panelen, met PubChem PCP300, T2 k80 en een nieuwe-view die alleen de eigen rijen van de waarheid verbergt. Ze worden gebouwd voor de NP-DEV-split (screening) en voor de nooit voor selectie gebruikte HOLDOUT-split (beslissing).

   De harness krijgt twee kolommen erbij:
   - de SMILES van elke kandidaat, zodat T1 ook gegenereerde kandidaten scoort;
   - de spectrumrijen per query.
2. *Scoring.* Per query worden de 50 hoogste kandidaten op de labelvrije FPNet-score gescoord. Voor elke kandidaat:
   - $S$: het gemiddelde over beide foldmodellen en over de positieve [M+H]+-spectra van de query;
   - $S_{cc}$: $S$ min het gemiddelde over maximaal vier referentiespectra met dezelfde formule van andere identiteiten.

   Een assert controleert dat geen panelidentiteit in de T1-v3-training zat.
3. *Combinatie.* De basis is V24x: H2e + 0,15·pop + M1 (w 0,28), met T2_x. Daarbij komt $w\cdot z_q(S_{cc})$, met $z_q$ binnen de query; ongescoorde kandidaten blijven ongewijzigd. $w\in\{0{,}05;\,0{,}1;\,0{,}2;\,0{,}3;\,0{,}5\}$ wordt gekozen met een cross-fit over de DEV-helften.
4. *Beslisregel op HOLDOUT.* ΔLB ≥ +0,005; ondergrens van het 90%-interval boven nul; klasse 1 en 2 elk ≥ −0,005. Het gat tussen DEV en HOLDOUT wordt erbij gerapporteerd.
5. *Rekentijd.* De scoringsjob meet seconden per kandidaat. De projectie voor 400 testmoleculen moet samen met V24 (±17.200 s) binnen 30.000 s blijven.

**Twee valkuilen die de opzet uitsluit:**

- *Labellek.* In de T9- en Z5-panelen staat een nieuwe waarheid nooit als gegenereerd gemarkeerd, terwijl ze in productie een gegenereerde rij is (auditlog, 26 november). De combinatie hierboven gebruikt die vlag niet. Ze voegt een score toe die voor elke kandidaat op dezelfde manier wordt berekend, uit spectrum en structuur.
- *Blootstelling.* T1-v3 zag geen enkele DEV-, HOLDOUT- of CONFIRM-identiteit: alle 3.110 v5-uitsluitingen zitten buiten de 150.000 trainingsstructuren, en dat wordt per job gecontroleerd. Wel zag T1 veel lokkandidaten als trainingsstructuur. Dat geldt in productie ook en is dus geen vertekening ten opzichte van de test.

## 7. Integratie bij succes

Slaagt T1-v3 op beide regels, dan wordt het volledig ingebouwd:

- **Kenmerken:** $S_{cc}$ en de marge tot de beste kandidaat met dezelfde formule, alleen voor kandidaten in een groep met dezelfde formule; daarbuiten ontbrekend (geen nul).
- **Getuigeregel:** een isomeer mag rang 1 alleen overnemen als T1 en ten minste één ander bewijs (fragmentverklaring of FPNet) hem steunen, naar het voorbeeld van de 0,495-pijplijn.
- **Bereik:** alleen de adducten waarop T1 getraind is.
- **Rekentijd:** fragmenttabellen worden op de CPU gecachet; T1 scoort alleen de bovenste kandidaten per formulegroep, binnen het tijdbudget van de driver.
- **Toetsing:** een nieuwe kandidaatversie met eigen bevriezing, ontwikkeltoets, onafhankelijke beoordeling en indienbewijs, zoals elke andere versie.

## 8. Samenhang met dekking via de bionetwerken

De biologische netwerken van hoofdstuk 113 (taxonomie, enzymen, AlphaFold-structuur, metabole reacties) zijn het sterkst als **bron van kandidaten**: reactieregels op bekende natuurproducten leveren structuren die in geen catalogus staan. Als **rangschiksignaal** blijven ze tot nu toe dicht bij documentatie. Het voorwaartse model vult precies dat gat: het beoordeelt een gegenereerde kandidaat op zijn spectrum, niet op zijn bekendheid. De twee routes horen daarom samen te worden getoetst: de netwerken voor dekking (spoor G), T1-v3 voor de rangschikking binnen die dekking.

## Bronnen

1. Wang F, Liigand J, Tian S, Arndt D, Greiner R, Wishart DS (2021). CFM-ID 4.0: More Accurate ESI-MS/MS Spectral Prediction and Compound Identification. *Analytical Chemistry* 93(34):11692–11700.
2. Goldman S, Li J, Coley CW (2024). Generating Molecular Fragmentation Graphs with Autoregressive Neural Networks. *Analytical Chemistry* 96(8):3419–3428. arXiv:2304.13136.
3. Nowatzky Y, Russo FF, Lisec J, Kister A, Reinert K, Muth T, Benner P (2025). FIORA: Local neighborhood-based prediction of compound mass spectra from single fragmentation events. *Nature Communications* 16. doi:10.1038/s41467-025-57422-4.
4. Openbaar notebook "CASMI26 0.495: what moved the board, 60 arms" (Kaggle, november 2026), tabel "the climb"; gelezen als onderzoeksbron, niet als code gebruikt.
5. Openbaar notebook 143220803 "CASMI26 GS_egnn analysis" (Kaggle), via hoofdstuk 88.
