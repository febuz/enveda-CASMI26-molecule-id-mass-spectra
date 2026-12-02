# Uitzonderlijke technieken in het openbare veld: catalogus, mechanismen en bewijs

Onze pijplijn scoort 0,341 en bevat veel technieken die het openbare veld niet heeft: een eigen PubChem-laag, een eigen documentatieprior, biosynthetische expansie en een klassegemengde rangschikker. De eigenaar vermoedde daarom dat ook teams onder de publieke lijn (rang 2.000–3.000 en lager) innovaties bevatten waarvan wij kunnen leren. Dit hoofdstuk toetst dat vermoeden systematisch. Voor de hele verzameling openbare notebooks zoeken we de technieken die **wezenlijk anders** zijn dan wat de publieke lijn doet én dan wat wij doen. We beschrijven hun mechanisme en wegen het bewijs. Hoofdstuk 89 geeft de theoretische onderbouwing en de literatuur.

## 1. Werkwijze

**Populatie.** De populatie bestaat uit alle 2.046 openbare notebooks van de wedstrijd (momentopname 22 november). Via de auteur zijn ze gekoppeld aan het openbare klassement van 23 november (5.829 teams). Dat geeft drie lagen:

| laag | notebooks met tekst | auteurs | selectie |
|---|---|---|---|
| rang 2.001–3.000 (score 0,479–0,440) | 178 | 44 | per auteur de vier meest afwijkende notebooks: 98 |
| rang 3.001 en lager (≤ 0,440) | 202 | 88 | idem: 142 |
| rang 1–2.000 en auteurs buiten het klassement | 1.287 | – | de 96 meest afwijkende notebooks van 73 auteurs |

**Afwijkingsmaat.** Uit de notebooktekst halen we twee soorten kenmerken: de geïmporteerde modules en technische termen (CamelCase-namen en acroniemen; base64-blokken en gewone Engelse woorden zijn gefilterd). Elk kenmerk krijgt een zeldzaamheidsgewicht, de inverse documentfrequentie $\log(N/\mathrm{df})$ over alle notebooks. Imports die in hoogstens drie notebooks voorkomen, wegen dubbel. De afwijkingsscore van een notebook is de som van die gewichten. De maat vindt wat *zeldzaam* is, niet wat *goed* is. Ze is alleen een zeef, de beoordeling volgt in de volgende stap.

**Lezing.** Per laag las een onafhankelijke leesagent alle samenvattingen: titel, kopjes, de eerste 2.600 tekens proza, zeldzame imports en zeldzame termen. Elke agent opende daarna de veelbelovende notebooks volledig of gericht, in totaal ongeveer 95 notebooks. De agents hadden een vaste opdracht:

- elke aanpak classificeren (fork, afgestemde fork, fork met eigen laag, eigen pijplijn, alleen analyse);
- het mechanisme reconstrueren;
- het bewijs labelen als klassement, offline of claim;
- een zero-trust-herbouw en een vooraf vast te leggen toets voorstellen.

De notebookinhoud is behandeld als onbetrouwbare data. Er is geen code uitgevoerd en niets geïnstalleerd. Auteurs staan alleen als codes in de werkbestanden. In dit hoofdstuk verwijzen we naar notebooks met hun openbare Kaggle-id en titel.

**Bewijsschaal.** Het publieke klassement rust op ongeveer 132 moleculen ($\approx 33\%$ van 400). Eén molecuul van gemist naar rang 1 is $1/132\approx 0{,}0076$ waard, en één molecuul van rang 2 naar rang 1 ongeveer $0{,}004$. De standaardfout van een publieke score is ongeveer 0,03 (hoofdstuk 84). Elk verschil van 0,004 of minder is dus hooguit één molecuul. Bewijs in de vorm "LB +0,004" is anekdotisch. Herhaalde verliezen van 0,02–0,1 zijn daarentegen sterk bewijs.

## 2. Hoofdbevinding: het vermoeden klopt maar half

**Rang 2.001–3.000.** Ongeveer 30 van de 42 auteurs werken met (afgestemde) forks van de publieke lijn: oudere varianten rond 0,46–0,48. Geen eigen pijplijn in deze laag scoort aantoonbaar boven onze 0,341. De eigen pijplijnen scoren 0,297–0,299, 0,174, 0,156 en 0,211–0,237. Eén team meldt een "historische" eigen motor met 0,365, maar de herkomst daarvan is onduidelijk.

**Rang 3.001 en lager.** Ongeveer 35 van de 88 auteurs bouwen een eigen pijplijn. Dat zijn meestal bibliotheekzoekers met scores van 0,09–0,27. Slechts zes auteurs hebben mechanismen die wezenlijk anders en voor ons bruikbaar zijn. Geen van hen heeft een klassementswinst geïsoleerd.

**Top 2.000 en auteurs buiten het klassement.** Vijf technieken zijn echt anders dan de publieke lijn én dan wij, en drie zijn van lagere waarde maar bruikbaar. Twee van de interessantste komen van auteurs in de top 25 en de top 1.000, of van iemand zonder klassementsplaats.

**Het eerlijke antwoord.** Onze 0,341 met eigen bouwstenen is in de lagen onder 2.000 een **sterke** score voor een eigen pijplijn. Het gat met 0,49 is geen gat in vernieuwing. Het is een gat in openbaar gedeelde componenten die wij onder zero-trust niet overnemen (hoofdstukken 85 en 86). Wat we wél van het veld kunnen leren, is gericht. Het gaat om **isomeerscheiding**, **gerichte generatie**, **bescherming van rang 1** en **eerlijke validatie**. Dat zijn precies de vier punten waar onze pijplijn het zwakst is.

## 3. De catalogus

De tabel rangschikt de technieken naar hun verwachte waarde voor ons. Die waarde is het product van drie dingen: (i) hoe direct de techniek een bekende zwakte van ons raakt, (ii) de kwaliteit van het bewijs, en (iii) de kosten van een eigen herbouw.

| # | techniek | herkomst (Kaggle-id) | laag | bewijs | raakt bij ons |
|---|---|---|---|---|---|
| T1 | voorwaarts fragmentatiemodel met latente protonatieplaats, **generatief** getraind, plus enumerator van positie-isomeren | 143220803 | buiten klassement | offline: paarnauwkeurigheid 0,645 tegen 0,534 voor ICEBERG | isomeerscheiding; geen voorwaarts model |
| T2 | vraaggeconditioneerde derivatisering in twee richtingen, met klasse-3-simulatie | 135804874, 136349804 | 2.001–3.000 | offline: ≈ 39% van de verborgen NP's bereikbaar met ≈ 10 kandidaten | klasse 3; onze expansie is breed en eenrichtings |
| T3 | contrastieve spectrum–structuur-encoder met harde negatieven van gelijke massa, als voorfilter | 139585743, 140031825, 138634618, 144485465 | top 25 én ≥ 3.000 | offline +0,026 (één run); valkuil gemeten: 0,103 tegen kans 0,075 | rangschikdoel; FPNet is per bit getraind |
| T4 | herordening binnen een formuleblok die de posities van het blok behoudt, met bevriezing van de trainingsset | 142253554, 143217295 | 501–1.000 | geen geïsoleerd getal | isomeren; minimale ingreep |
| T5 | rang 1 afschermen bij het samenvoegen van kanalen | 142451110, 141999749, 140802014 | 2.001–3.000 | klassement: herhaalde verliezen −0,02 tot −0,11 als rang 1 vrij is | onze rangschikker zet de hele lijst tegelijk |
| T6 | rang 1-wissel met meerdere getuigen (fragmenten, stem per energie, neurale marge, tweede zoekmachine) | 140382204 | 2.001–3.000 | klassement +0,004 (één molecuul, overfitrisico) | geen veto op rang 1 |
| T7 | kansgecorrigeerde verklaring van formule en fragmenten met niet-fysische verschuivingen | 144485465 | ≥ 3.000 | alleen code | onze fragmentscore bevoordeelt grote kandidaten |
| T8 | zeldzaamheidsweging (IDF) van verklaarde fragmenten binnen de kandidatenlijst | 136438979, 142730795 | 2.001–3.000 | offline motivatie (16,7% → 6,7% bij tweebindingsbreuk) | idem |
| T9 | training zonder kortsluiting: 50% van de lokvogels zonder spectra, plafond voor familiegelijkenis, uitgeschakeld bibliotheekbewijs | 135791672, 144485465 | ≥ 3.000 | geen getal | herkomstkenmerken in onze rangschikker |
| T10 | de novo-gok op rang 2 (generator met vingerafdruk en formule als voorwaarde) | 137717342 | 1.001–2.000 | offline 43/149 (mogelijk lek); de plaatsingsrekensom | plaats voor onze expansiekandidaten |
| T11 | transductief moleculair netwerk binnen de test | 144899497 | 1.001–2.000 | claim; offline −0,0033 op een ongeschikt panel | nieuw idee: netwerkgeleide expansie |
| T12 | Bernoulli-logaritmische-kansverhouding als vingerafdrukscore | 141047799 | 2.001–3.000 | claim (AUROC 0,786) | wij gebruiken waarschijnlijkheids-Tanimoto |
| T13 | barcodes van gepaarde massaverschillen met ruisfilter via formuleverklaring | 142414373 | 501–1.000 | geen getal | tweede-ordesignaal in FPNet |
| T14 | herrangschikker op harde lokvogels met dezelfde formule (instemming/botsing van neutrale verliezen, centrering per groep) | 144983591 | 1.001–2.000 | opgenomen in de forks van 0,500 | kenmerken voor de rangschikker |
| T15 | training met uitgeschakelde kanalen (NaN-dropout) | 134700124 | 101–500 | ontwerp | robuustheid bij herhaalde runs |
| T16 | bewijs gematcht op instrument (analoog van hetzelfde instrument) | 135261759 | ≥ 3.000 | offline: klasse 2 0,524 → 0,541 | kenmerken voor bibliotheekgelijkenis |

Hieronder werken we T1–T11 uit. T12–T16 staan kort in paragraaf 4.

### T1. Een voorwaarts fragmentatiemodel dat isomeren scheidt

**Probleem.** Een auteur zonder klassementsplaats analyseerde de 20 bijna-treffers van de publieke pijplijn die geen lipide waren (notebook 143220803, "CASMI26 GS_egnn analysis"). Bij 17 daarvan was het antwoord het **verkeerde positie-isomeer**: juiste kern, juiste substituenten, verkeerde aanhechting.

- De openbare structuurgenerator bereikte 0 van de 20.
- Een kleine enumerator met twee bewerkingen bereikte 17 van de 20:
  - **verplaatsen:** een exocyclische substituent losmaken en op een ander ringatoom met waterstof van hetzelfde ringsysteem zetten;
  - **wisselen:** twee verschillende substituenten op hetzelfde ringsysteem verwisselen.

De conclusie is belangrijk: **genereren is niet het knelpunt, kiezen is het.**

**Mechanisme.** Voor een kandidaatstructuur $G$ zijn de kanalen alle samenhangende fragmenten $f$ na het breken van één of twee bindingen, elk met vijf waterstofverschuivingen $k\in\{-2,\dots,+2\}$ op

$$
m/z = M(f) + k\,m_{\mathrm H} + m_{\mathrm H^+} - m_e
$$

plus de intacte precursor. Een gerichte-randen-MPNN (vier lagen, breedte 64) houdt per gerichte binding een toestand $h(u\to v)$ bij. Die wordt bijgewerkt uit de randen die $u$ binnenkomen, behalve $v\to u$. Voor een gebroken binding vat $h(\text{in}\to\text{uit})$ samen wat blijft en $h(\text{uit}\to\text{in})$ wat vertrekt. De logit van een kanaal is

$$
\ell_s(f,k) = a(m_f) + b(f) + c_k(m_f) + \delta_s(f,k),\qquad b(f)=\sum_{e\in\mathrm{cut}(f)}\mathrm{MLP}\bigl(h_{\mathrm{in}\to\mathrm{uit}}(e)+h_{\mathrm{uit}\to\mathrm{in}}(e)+\mathrm{cond}\bigr)
$$

met instrument en botsingsenergie als voorwaardelijke tokens.

Het bijzondere is de **latente protonatieplaats** $s$. Er zijn tot vier basische atomen, gerangschikt op basiciteit:

1. amidine- of guanidinestikstof;
2. alifatisch amine;
3. pyridinestikstof;
4. anilinestikstof;
5. amidezuurstof;
6. carbonyl- of sulfonylzuurstof.

Elke plaats voegt een term $\delta_s$ toe die afhangt van of de plaats in het fragment ligt, en van de topologische afstand tot de breuk. De voorspelde verdeling is een mengsel:

$$
q(f,k)=\sum_s w_s\,\mathrm{softmax}_s(\ell_s)(f,k),\qquad w=\mathrm{softmax}(\text{prior(plaats, cond)})
$$

De score van $G$ voor een spectrum met piekgewichten $y_p$ (wortel van de intensiteit, genormaliseerd over de 50 sterkste pieken) is

$$
S(G\mid x)=\sum_p y_p\log(\tilde q_p+\varepsilon)
$$

Hierin is $\tilde q_p$ de voorspelde massa binnen 20 ppm van piek $p$.

De **training is generatief**: alleen $S$ van de *ware* structuur wordt gemaximaliseerd. De auteur verwierp uitdrukkelijk een kruisentropie over de ware structuur tegen opgesomde isomeren.

**Bewijs** (offline; vijf folds, geclusterd op ECFP4-Tanimoto ≥ 0,70; alleen [M+H]+). De maat is de nauwkeurigheid per echt paar: kiest het model tussen de waarheid en een echt isomeer dat nooit als antwoord voorkwam?

| ontwerp | paarnauwkeurigheid |
|---|---|
| alleen structuurprior | 0,487 |
| twee torens (spectrum × molecuul) | 0,540 (kiest in 87–93% een trainingsstructuur) |
| gehashte lokale bindingstokens | 0,511 |
| GNN-fragmentrepresentatie | 0,568 |
| gerichte-randen-GNN, groepskruisentropie | 0,598 ± 0,003 |
| idem, **generatief** | 0,640 ± 0,003 |
| + mengsel over protonatieplaatsen | **0,645** |
| ICEBERG 2.1 (gewichten van een derde partij), dezelfde groepen | 0,534 |

Er is geen klassementsbewijs. De opzet is toch overtuigend, om drie redenen:

- de folds zijn op structuur gescheiden;
- er is een wisseltoets: verwissel de twee spectra, dan moet de voorkeur omslaan;
- het model van een derde partij blijft in dezelfde toets bij toeval steken.

**Waarom het voor ons telt.** Onze expansie maakt precies deze isomeren. Onze FPNet (Morgan-bits) is vrijwel blind voor de positie van een substituent, en we hebben geen voorwaarts model. Het model is klein, de fragmenttabellen kunnen op de CPU worden gecachet, en het kan geheel op de trainingsset worden getraind. Daarmee past het binnen zero-trust.

**Toets T1** (vooraf vast te leggen):

- **Opzet:** vijf folds geclusterd op Tanimoto ≥ 0,70.
- **Aanvaarden als:**
  - de paarnauwkeurigheid op het toetsdeel ≥ 0,60 is;
  - de consistentie in de wisseltoets ≥ 0,60 is;
  - de marge boven onze eigen FPNet-log-likelihood ≥ 0,04 is.
- **Daarna:** het verschil $\Delta S$ ten opzichte van het gemiddelde van de formulegroep wordt een kenmerk van de rangschikker. Dat moet op lijsten met bibliotheekmaximum < 0,9 minstens +0,005 MRR opleveren.
- **Stoppen als:** de paarnauwkeurigheid < 0,56 is.

### T2. Gerichte derivatisering vanuit de spectrale buren

**Mechanisme** (notebooks 135804874 "CASMI26 Stage2 Class3 Sim" en 136349804, laag 2.001–3.000):

- **Bronnen:** de spectrale buren van het testmolecuul, $k\in\{1,5,20,80\}$.
- **Reacties:** ongeveer 40 transformaties, waar zinvol in **beide richtingen**:
  - ±OH (alifatisch en aromatisch);
  - O-, N- en C-(de)methylering;
  - (de)hydrogenering, keto-reductie, alcoholoxidatie, (de)hydratatie;
  - CH₂→C=O en CH₃→COOH;
  - ±sulfaat en ±prenyl;
  - ±hexose, deoxyhexose, pentose en glucuronide;
  - ±acetyl, malonyl, coumaroyl, caffeoyl, feruloyl en galloyl.
- **Massapoort:** een reactie wordt alleen toegepast als haar formuleverschil binnen 10 ppm gelijk is aan het massaverschil tussen de bron en het testmolecuul.
- **Kenmerken:** elk product krijgt een generatieblok met een vlag, de beste brongelijkenis, $1/(1+\text{bronrang})$ en het aantal bronnen.
- **Rangschikker:** wordt opnieuw getraind met gesimuleerde klasse-3-rijen. In die rijen is de waarheid met haar tautomere tweelingen uit pool en bronnen verwijderd.

**Bewijs** (offline, 250 moleculen, vijf folds per molecuul):

- Eén transformatie vanuit een van de 80 beste buren bereikt ongeveer 39% van de antwoorden.
- In de klasse-3-simulatie zit de waarheid voor 38,8% van de moleculen tussen de ongeveer 10 gegenereerde kandidaten.
- Op de test leveren 44,8% van de moleculen gegenereerde producten op. Die vullen 11,2% van de top-25-plaatsen en staan in 0,8% op rang 1.
- De auteur noemt 39% een bovengrens, omdat familieleden van het antwoord in de pool blijven.
- Tegenbewijs uit dezelfde laag: in de openbare generator het aantal analoge ouders verbreden van 6 naar 20 kostte één molecuul (0,464 → 0,456).
- Een onafhankelijke auteur in de top 2.000 claimt dat ongeveer 57% van de waarheden binnen één of twee gangbare biosynthetische stappen van hun beste analoog ligt (notebook 135691000).

**Waarom het anders is dan onze expansie.** Onze expansie (hoofdstuk 83) werkt anders:

- breed: alle 480.000 COCONUT-ouders;
- in één richting;
- met zes reacties;
- de mediane vensterdruk is ongeveer 225 kandidaten.

T2 draait dat om. De generatie is **vraaggeconditioneerd** en per molecuul **massagepoort**. Daardoor komen er maar ongeveer 10 extra kandidaten bij, tegen 225 bij ons.

In het verdunningsmodel van hoofdstuk 83, met $\hat q=0{,}0046$, betekent $N\approx 10$ dat een teruggevonden waarheid $E[1/R]\approx 0{,}98$ waard is, tegen 0,62 bij $N=225$. **Hetzelfde bereik is bij de gerichte variant dus ruim anderhalf keer zoveel waard.** Bovendien heeft T2 de reacties in omgekeerde richting (deglycosylering, deacylering) die wij missen.

Er is één voorbehoud. Producten van de spectrale buren lijken structureel op de waarheid. Hun kans $q$ om de waarheid te verslaan is daarom waarschijnlijk hoger dan het gemiddelde $\hat q$ van brede expansieproducten. Hoofdstuk 89 rekent dat door. X8 (hoofdstuk 83) liet zien dat meer ouders niets opleveren. T2 laat zien dat **betere ouders**, namelijk de spectrale buren van het testmolecuul, wel iets opleveren.

**Toets T2:**

- **Opzet:** het structuurgescheiden NP-panel, met de sleutels van de antwoorden verwijderd uit bibliotheek, pool, bronnen en elke frequentie- of massatabel.
- **Drie armen:**
  1. basis;
  2. basis met generatie en de oude rangschikker;
  3. generatie met een opnieuw getrainde rangschikker.
- **Aanvaarden als:**
  - de ondergrens van het 90%-bootstrapinterval van de voorspelde klassementswinst boven 0 ligt;
  - klasse 1 hooguit 0,005 verliest.

### T3. Contrastieve uitlijning van spectrum en structuur

**Mechanisme.** Een spectrumtoren geeft $e_s$ en een structuurtoren $e_m$, beide genormaliseerd. Getraind wordt met InfoNCE tegen harde negatieven, kandidaten met dezelfde massa of formule:

$$
\mathcal L=-\log\frac{\exp(e_s\cdot e_m^{+}/\tau)}{\exp(e_s\cdot e_m^{+}/\tau)+\sum_{j\in D}\exp(e_s\cdot e_{m,j}^{-}/\tau)}
$$

eventueel gecombineerd met de BCE-vingerafdrukverlies-term.

Er zijn drie onafhankelijke uitvoeringen:

- **Laag ≥ 3.000, auteur 1:** $K=7$ negatieven binnen ±15 ppm, een leerbare schaal, en dubbele sleutels in de batch gemaskeerd.
- **Laag ≥ 3.000, auteur 2:** $\tau=0{,}07$, 16 negatieven met dezelfde formule of massa, en een spectrumtoren geïnitialiseerd vanuit het BCE-model.
- **Een team uit de top 25** (notebooks 139585743 en 140031825): de uitlijning dient als **voorfilter**. Uit de pool worden de 800 beste kandidaten geselecteerd, een eerste LightGBM houdt er 200 over voor ICEBERG, en een tweede LightGBM is getraind op ongeveer 6.000 gesimuleerde vragen. Het resultaat gaat als derde lijst de fusie in, met gewicht 0,3, alleen voor moleculen zonder sterke bibliotheektreffer.

**Bewijs.** Er is één offline meting: 0,352 → 0,378 MRR@25, in één run op een gesloten, klassegebalanceerde validatieset. Belangrijker is het **gemeten valkuilresultaat** uit een verwant notebook (137687375). Een InfoNCE-isomeerkop werd getraind met 31 lokvogels van dezelfde formule, allemaal uit de trainingsbibliotheek. Op *echte* COCONUT- en PubChem-isomeren haalde hij maar een MRR van 0,103, tegen 0,075 bij toeval. De auteur trok de juiste conclusie:

- de verdeling van de lokvogels moet gelijk zijn aan de verdeling van de kandidaten bij inferentie;
- er hoort een controle met een leeg spectrum bij: zonder spectrum moet het model op kansniveau scoren.

Anders leert het netwerk **herkomst** ("komt deze structuur uit de trainingsbibliotheek?") in plaats van spectraal bewijs.

**Waarom het voor ons telt.** Onze FPNet is per bit getraind met BCE en gescoord met waarschijnlijkheids-Tanimoto. Dat is geen rangschikdoel. Een contrastief verlies optimaliseert juist "de waarheid eerst tussen kandidaten van gelijke massa", en daar verliezen we klasse-2- en klasse-3-punten. Onder zero-trust moeten beide torens van ons zijn: onze FPNet-transformer als spectrumtoren en een eigen GNN als structuurtoren. Voorgetrainde DreaMS- of ChemBERTa-checkpoints van derden gebruiken we niet.

**Toets T3:**

- **Aanvaarden als:**
  - de MRR tussen kandidaten van dezelfde formule uit *onze eigen inferentiepool* minstens 0,10 boven kansniveau ligt;
  - de controle met een leeg spectrum binnen ±0,01 van kansniveau blijft;
  - het voorfilter bij gelijk budget minstens even vaak de waarheid binnenhaalt als ons huidige FPNet-voorfilter.

### T4. Herordenen binnen een formuleblok, met behoud van de posities

**Mechanisme** (notebooks 142253554 en 143217295, team in de top 1.000):

- **Wat vastligt:** rang 1 wordt nooit verplaatst, en lijsten met een bibliotheektreffer ≥ 0,9 worden niet aangeraakt.
- **Wat wordt herschikt:** binnen elke groep kandidaten met dezelfde molecuulformule op rang ≥ 2. De leden worden opnieuw gesorteerd op
  $$
  \frac{1}{k+r_{\text{pijplijn}}}+\frac{w_{\mathrm{iso}}}{k+r_{\text{isomeermodel}}},\qquad k=3,\ w_{\mathrm{iso}}=0{,}5,
  $$
  maar **binnen de posities die de groep al had**.
- **Bevriezing:** kandidaten die in de trainingsset voorkomen, houden hun plaats.
- **Scoremodellen:**
  - een kruisencoder waarin atomen aandacht geven aan pieken (Fourier-kenmerken van m/z en neutraal verlies, massadefect);
  - een CLIP-model dat **alle spectra van een molecuul samen** als verzameling leest.

**Waarom het slim is.** Het is een herrangschikker met **minimale ingreep**:

- Massa, formule en documentatie bepalen welk formuleblok welke posities krijgt.
- Het isomeermodel mag alleen handelen waar het een comparatief voordeel heeft: binnen een blok. Zijn kalibratiefouten tussen formules kunnen de lijst niet in.
- De bevriezing van de trainingsset is het antwoord op de **familiariteitsbias** die bij T1 gemeten is: twee-torenmodellen kiezen in 87–93% een trainingsstructuur.

**Bewijs.** Geen geïsoleerd getal.

**Toets T4:**

- **Scorer:** eerst onze FPNet-log-likelihood, later $\Delta S$ uit T1.
- **Aanvaarden als:** de winst ≥ +0,003 MRR@25 is op lijsten met een bibliotheekmaximum < 0,9.
- **Bewaking:** rang 1 verandert per constructie niet; de toets controleert dat.
- **Stoppen als:** minder dan 15% van de waarheden in een formuleblok van grootte ≥ 2 binnen de top 25 zit.

### T5 en T6. Rang 1 beschermen, en rang 1 alleen met meerdere getuigen veranderen

**T5. Rang 1 afschermen.** De fusie gebruikt twee gewichten:

$$
s=\frac{1}{3+r_{\text{basis}}}+\frac{w}{3+r_{\text{nieuw}}}
$$

met $w_{\text{top}}$ voor de beslissing op rang 1 en $w_{\text{mid}}$ voor rang 2–25. Rang 1 blijft van de basis, tenzij een aparte strenge poort afgaat.

Het klassementsbewijs komt van meerdere accounts in laag 2.001–3.000. Op een basis van 0,468 leverde $w_{\text{mid}}=0{,}75$ een score van 0,472. Als het nieuwe neurale model rang 1 vrij mocht verschuiven, ging het mis:

| gewicht | klassement |
|---|---|
| neuraal gewicht 0,50 | 0,448 |
| neuraal gewicht 1,00 | 0,359 |
| uniform 0,35 | 0,447 |
| uniform 0,75 | 0,419 |

Dat zijn **herhaalde, grote verliezen** en dus het sterkste stuk bewijs in dit hoofdstuk.

**T6. Een rang 1-wissel met meerdere getuigen** (notebook 140382204). Een kandidaat met dezelfde formule op rang 2–5 vervangt de leider alleen als aan alle voorwaarden is voldaan:

1. de fragmentverklaring is ≥ 0,27;
2. de marge is ≥ 0,095 onder de nieuwe fragmentscore en ≥ 0,028 onder de oude;
3. de kandidaat wint in ≥ 70% van de energieblokken met meer dan 0,025;
4. de neurale marge is ≥ 0,23 standaardafwijking;
5. er is steun van een tweede zoekmachine.

Klassement: 0,468 → 0,472, dat is één molecuul. De drempels zijn op het klassement afgesteld, dus het risico op overfitting is hoog.

**Waarom het voor ons telt.** Onze LightGBM-rangschikker zet de hele lijst tegelijk. Een nieuw kanaal verschuift rang 1 even makkelijk als rang 20. T5 is het empirische argument voor de vooraf vastgelegde rang 1-vergrendeling (X5) en breidt die uit tot een regel met twee gewichten. T6 is de tegenhanger: rang 1 mag alleen veranderen als meerdere onafhankelijke getuigen het eens zijn. Hoofdstuk 89 geeft de beslistheoretische reden: de beloning $1/r$ maakt verwisselingen op rang 1 dominant.

### T7 en T8. Fragmentverklaring zonder grootte-bias

**Het probleem.** De ruwe verklaarde intensiteit groeit met de dichtheid van de verzameling mogelijke fragmenten. Grote kandidaten met veel atomen en bindingen "verklaren" daardoor meer pieken bij toeval. Voor ons is dat geen theorie: onze glycosiden van +162 Da zijn precies zulke grote kandidaten.

**T7: kanscorrectie met niet-fysische verschuivingen** (notebook 144485465, laag ≥ 3.000):

$$
\mathrm{fs}_{\mathrm{adj}}=\sum_i w_i\,\mathbb 1[m_i\in S(F)]-\sum_i w_i\,\frac{1}{|D|}\sum_{d\in D}\mathbb 1[m_i+d\in S(F)]
$$

- $S(F)$ is de verzameling van alle subformules van $F$, met hun haalbare waterstofbereik.
- $D=\{+0{,}1371;\ -0{,}2113;\ +0{,}2931;\ -0{,}3797\}$ Da zijn verschuivingen die geen enkel fysisch fragment kan hebben.
- De tweede som schat dus hoeveel een kandidaat bij toeval verklaart. Dat is een doel–lokvogelcorrectie *binnen* één kandidaat.

**T8: zeldzaamheidsweging (IDF)** (notebook 136438979). Een fragment dat door veel kandidaten in de lijst verklaard wordt, onderscheidt niet. Het gewicht is

$$
w_f=\log\frac{N_{\text{lijst}}}{1+n_f}
$$

Het offline motief is sterk. Bij grote vensters liet een tweebindingsbreuk de top-25-recall dalen van 16,7% naar 6,7%, omdat gedeelde fragmenten de informatieve overstemden.

**Toets T7/T8:** de gecorrigeerde kenmerken gaan als extra kenmerken in een ablatie van de rangschikker, op het panel en op de isomeren met dezelfde formule.

- **Aanvaarden als:** de ondergrens van het 90%-interval van de MRR-winst boven 0 ligt.
- **Diagnose:** onder de lokvogels moet de correlatie tussen verklaring en aantal zware atomen dalen.

### T9. Leren zonder kortsluiting

**Mechanisme** (notebooks 135791672 en 144485465):

- **Realistische lokvogels:** van een willekeurige 50% van de structuren worden de bibliotheekspectra verborgen. Anders verraadt "heeft geen spectra" de klasse-2-waarheid.
- **Familieplafond:** analogen met een Tanimoto boven een plafond $c$ tot de waarheid worden verwijderd.
- **Uitschakelen:** het bibliotheekbewijs van hele vensters wordt willekeurig weggelaten.

**Waarom het voor ons telt.** Onze rangschikker ziet herkomstkenmerken: gegenereerd of niet, in COCONUT of niet, het aantal literatuurvermeldingen. Stel dat in de training gesimuleerde klasse-3-waarheden altijd gegenereerd zijn en lokvogels nooit. Dan leert de rangschikker **herkomst in plaats van spectra**. Dat is hetzelfde kortsluitingsmechanisme als bij T3, maar nu in de boomrangschikker.

**Toets T9:**

- **Lokvogels:** expansieproducten van *andere* ouders worden toegevoegd als klasse-3-lokvogels.
- **Aanvaarden als:**
  - de MRR op een populatie met verwijderde families niet daalt;
  - het permutatiebelang van de herkomstkenmerken halveert.

### T10. Waar zet je één gok voor een nieuw molecuul?

**Mechanisme** (notebook 137717342, laag 1.001–2.000):

- Een generator met vingerafdruk en formule als voorwaarde (discrete diffusie) maakt per molecuul één structuur.
- Die komt op **rang 2**: [pool₁, generatie₁, pool₂ … pool₂₄].

**De plaatsingsrekensom.** Die is algemeen en onafhankelijk van de generator. Stel dat de gok bij een fractie $h$ van de moleculen die niet in de catalogus staan de waarheid is.

| plaats van de gok | opbrengst per catalogusloos molecuul | kosten |
|---|---|---|
| achteraan in de top 25 | $h/16{,}7$ | – |
| rang 2 | $h/2$ | hooguit $1/2-1/3$, alleen als de waarheid op poolrang 2 stond |
| rang 1 | $h$ | verlies van de hele treffer wanneer pool₁ juist was |

De auteur meldt $h\approx 0{,}22$ op 149 catalogusloze moleculen. Dat is een offline getal met mogelijke overlap met de trainingsdata van de generator, en ver boven wat de literatuur haalt. Hoofdstuk 89 leidt de omslagpunten af. De kern is dat **rang 2 een asymmetrische weddenschap is**: de winst is begrensd tot $h/2$, maar het verlies is begrensd tot een klein deel van de moleculen.

**Waarom het voor ons telt.** Onze expansie is onze bron van "de novo"-kandidaten. Haar beste catalogusloze kandidaat per molecuul is een natuurlijke gok op rang 2.

**Toets T10:** drie armen (geen invoeging, achteraan, rang 2) op het gemengde NP-panel.

- **Aanvaarden als:**
  - de winst ≥ +0,003 MRR@25 is;
  - rang 1 van de moleculen die wél in de catalogus staan onveranderd blijft (per constructie).

### T11. Collectieve inferentie: de testmoleculen als netwerk

**Mechanisme** (notebook 144899497):

- Bereken de gemodificeerde cosinus tussen alle paren *testmoleculen*. Een rand vereist een gelijkenis $w\ge 0{,}60$ en minstens 6 overeenkomende pieken.
- Een kandidaat $i$ van molecuul $m$ krijgt steun van de buren:
  $$
  N_i=\sum_{b\in\mathcal N(m)}w_{mb}^4\sum_{j\in\mathrm{top5}(b)}p_j\,\mathrm{Tanimoto}(i,j)
  $$
- De herordening is $z(-\log r)+0{,}20\,z(N)$, met rang 1 vergrendeld bij een sterke bibliotheektreffer.

**Bewijs.** Er is één offline negatief resultaat: −0,0033. Dat panel bevatte echter geen extracten met samen voorkomende familieleden en kan de hypothese dus niet toetsen.

**Waarom het telt.** Het is het enige collectieve idee in het hele veld. Elke andere pijplijn, ook de onze, behandelt de 400 testmoleculen als onafhankelijk. Als de verborgen test uit een paar plantenextracten komt, komen familieleden samen voor. Een zeker geïdentificeerde buur beperkt dan het skelet van een onbekend molecuul.

De sterkste variant voor ons is **netwerkgeleide expansie**:

- Als buur $b$ zeker geïdentificeerd is (bibliotheekvergrendeling) en het massaverschil tussen $a$ en $b$ gelijk is aan een van onze maatwerkreacties, passen we die reactie toe op de structuur van $b$.
- Het product wordt kandidaat voor $a$.

Zo wordt het netwerk een **bron van kandidaten** in plaats van een zwakke herweging.

**Toets T11:**

1. Meet eerst de connectiviteit op de zichtbare timsTOF-NP-data. Is minder dan 10% van de moleculen verbonden, dan is een offline toets onmogelijk.
2. Gebruik daarna precies één klassementsproef, met rang 1 vergrendeld.
3. Aanvaarden als de winst ≥ +0,008 is (één molecuul).

## 4. Kleinere technieken

- **T12. Bernoulli-logaritmische-kansverhouding** (notebook 141047799). De vingerafdruk wordt gescoord met
  $$
  \sum_b \Bigl[y_b\log\frac{p_b}{\pi_b}+(1-y_b)\log\frac{1-p_b}{1-\pi_b}\Bigr]
  $$
  met $\pi_b$ de basisfrequentie van bit $b$ in de pool. Overeenstemming op zeldzame bits wordt beloond, zekere afwezigheden worden bestraft. Alleen een claim (AUROC 0,786 binnen een lijst). Kost ons uren.
- **T13. Barcodes van gepaarde massaverschillen** (notebook 142414373). Massaverschillen tussen twee fragmenten zijn onafhankelijk van het adduct. Pieken die de beste formule niet verklaart, worden gefilterd. Het is een tweede-ordesignaal dat onze FPNet alleen impliciet ziet. Geen getal.
- **T14. Herrangschikker op harde lokvogels met dezelfde formule** (notebook 144983591). Kenmerken voor 13 neutrale verliezen: toont het spectrum het verlies, en heeft de kandidaat de groep? Elk kenmerk wordt **gecentreerd binnen de formulegroep**. Getraind tegen de acht meest gelijkende trainingsmoleculen met dezelfde formule. Inmiddels opgenomen in de forks van 0,500. Voor ons zijn de instemming/botsing van neutrale verliezen en de centrering per groep goedkope toevoegingen.
- **T15. Training met uitgeschakelde kanalen** (notebook 134700124). In 15% van de trainingsgroepen staat een kanaal op NaN. Faalt een kanaal bij de verborgen herhaalde run, dan valt het model terug op getraind gedrag in plaats van stilzwijgend te verschuiven. Dat is relevant voor onze runs op Kaggle.
- **T16. Bewijs gematcht op instrument** (notebook 135261759, offline). Een analoog van hetzelfde instrument verhoogde de MRR van de klasse-2-analogen van 0,524 naar 0,541; "elk TOF-instrument" haalde 0,531. Indexeren op formulemassa verhoogde klasse 1 van 0,921 naar 0,925.

## 5. Wat niet werkt: anti-lessen met bewijs

De negatieve resultaten van het veld zijn minstens zo waardevol als de positieve. Ze zijn bovendien vaak beter gemeten.

| anti-les | bewijs | type |
|---|---|---|
| een nieuw model rang 1 laten verschuiven | 0,472 → 0,448 / 0,359 / 0,447 / 0,419 | klassement, meerdere accounts |
| een offline beter model is geen beter klassementsmodel | eigen FPNet +26,5% Tanimoto verloor 7 van 7 wissels (0,418–0,443 tegen 0,456); neuraal model met offline MRR 0,484 → 0,718 gaf klassement 0,472 → 0,453 | klassement |
| een kanaal beoordelen op lijsten zonder de rest van het bewijs | fragmentherrangschikker +0,012 tot +0,014 op alleen neurale lijsten, +0,001 tot +0,004 met de eigen fragmentscore erbij, −0,001 op het klassement | offline en klassement |
| PubChem plat toevoegen | 0,329–0,335 → 0,205 op het klassement; pool van 815.000 naar 7,45 miljoen: 0,250 → 0,173 offline | klassement en offline |
| zwakke voorwaartse modellen | eigen NEIMS-achtig model −0,022; MetFrag-lite op alle moleculen 0,404 → 0,390; gewicht voorwaarts model 2,0: 0,386 → 0,352 | klassement en offline |
| optellen over analogen in plaats van het maximum | 0,241 → 0,168 offline: generieke kernskeletten stapelen bewijs | offline |
| isomeren genereren met dezelfde formule zonder spectrale geleiding | 1 waarheid van 60 | offline |
| regels afgesteld op een panel van bekende natuurproducten | +0,20 op het panel tegen +0,004 op het klassement | panel en klassement |
| een lekkend validatieuniversum | lokaal 0,400 → klassement 0,228; lokaal 0,924 → 0,139; publieke modellen herkennen 93% van de trainingsholdouts | offline en klassement |
| een vaste cosinuspoort van 0,70 op de bibliotheek | klasse 2 zakt van 0,25 naar ≈ 0,10, omdat een *verwante* referentie ook ≥ 0,70 haalt | offline |
| volgorde bij gelijke scores | op 250 vragen verschuift dezelfde rangschikker gemiddeld 0,029 (p95 0,049), alleen door de volgorde bij gelijke exacte massa | offline |
| tweebindingsbreuk in grote vensters | top-25-recall 16,7% → 6,7% | offline |

Drie van deze anti-lessen raken ons direct.

**De cosinuspoort.** Onze vooraf vastgelegde rang 1-vergrendeling en de oude V4-poort moeten worden getoetst op een klasse-2-stratum waarin de eigen referenties van de waarheid zijn verwijderd. De drempel moet afhangen van de structurele identiteit van kandidaat en referentie, niet van de cosinus alleen.

**Gelijke scores.** Elke component moet bij gelijke scores deterministisch en **structureel** beslissen, bijvoorbeeld eerst op de FPNet-log-likelihood en daarna op de InChIKey-tekst. Nooit op de bestandsvolgorde. Verschillen onder 0,03 op ongepaarde panels van 250 vragen behandelen we als ruis.

**Een offline beter model is niet beter.** Dat geldt ook voor ons. Intrinsieke maten zoals bit-Tanimoto en AUROC zijn geen aanvaardingscriterium. Alleen de MRR@25 van de volledige lijst telt, en die moet gepaard per molecuul gemeten zijn.

## 6. Analyses die beslissingen veranderen

Naast technieken leverde het veld analyses op die direct in onze werkwijze passen.

1. **Kalibreer het panel aan de eigen klassementsgeschiedenis** (notebook 144686840). Een panel mag pas over een wijziging oordelen als het twee poorten doorstaat:
   - de lagen van de pijplijn verbeteren er in dezelfde volgorde als in de eigen klassementsgeschiedenis;
   - een wijziging waarvan bekend is dat ze op het klassement nul opleverde, geeft er ook ≈ 0.

   Voor ons betekent dat: harnas v4 moet de volgorde 0,177 → 0,263 → 0,284 → 0,341 reproduceren.
2. **Prijs een nieuwe kandidaatbron vooraf** (notebook 135691000). Een bron helpt alleen als de MRR op de nieuw gedekte moleculen
   $$
   g>0{,}35\,\frac{\rho}{1-\rho}
   $$
   is, met $\rho$ de huidige recall van de pool. Dat is een vuistregel. Hoofdstuk 89 leidt een algemene vorm af uit het verdunningsmodel.
3. **Een subgroep van de trainingsdata zonder signaal** (notebook 137109942). De 125.936 RIKEN-rijen met instrumentlabel "QTOF" hebben:
   - een mediane cosinus van ongeveer 0 met hetzelfde molecuul in de timsTOF-NP-voorbeelden;
   - in 31% van de gevallen hooguit 2 pieken;
   - een mediane precursorfout van 6,1 ppm.

   Afwegen in bibliotheekkenmerken en in de steekproef voor FPNet is één knop om te toetsen.
4. **Sleutels canoniek maken** (notebook 135021875). 10,4% van de COCONUT-structuren krijgt onder de tautomeercanonisering van de maat een andere InChIKey14. Dat kost maar ongeveer 0,5%. Het bevestigt dat UNIQ (X2) op de identiteit van de maat moet sleutelen. Dat doen wij al.

## 7. Prioriteiten voor onze pijplijn

We combineren drie dingen:

- de verwachte waarde;
- de afstand tot onze zwakke punten (isomeren, klasse 3, rang 1, validatie);
- de kosten onder zero-trust.

Dat geeft deze volgorde van toetsen. Allemaal worden ze vooraf vastgelegd in de auditlog, met de beslisregels uit dit hoofdstuk.

| prioriteit | toets | kosten | waarom eerst |
|---|---|---|---|
| 1 | T5 + T4: rang 1 met twee gewichten afschermen, en herordenen binnen een formuleblok met FPNet-log-likelihood | uren | goedkoop; beschermt alles wat volgt; sterkste bewijs (T5). *Stand 23-11: getest als R1/T4. R1 +0,0008 en T4 −0,0002 op het natuurproductpaneel, regel niet gehaald; de staart-herordening van Codex was eveneens negatief. Verklaring in het dossier: onze uitbreidingskandidaten worden door dezelfde rangschikker gescoord, dus er is geen fusieconflict om tegen te beschermen (AUDIT, "R1/T4 result").* |
| 2 | gelijke scores structureel beslissen; panel kalibreren (§ 6) | uren | anders zijn alle volgende metingen ruis |
| 3 | T2: gerichte derivatisering in twee richtingen | ≈ 2 dagen | grootste hefboom op klasse 3; past op X8 |
| 4 | T7 + T8 + T14: fragmentverklaring zonder grootte-bias | ≈ 1 dag | onze glycosiden zijn het risico |
| 5 | T9: training zonder kortsluiting | 1–2 CPU-dagen | voorwaarde voor elke rangschikker met gegenereerde kandidaten. *Correctie 24-11: HX-00 vond een concrete kortsluiting van dit type. De kenmerken rk en fusion droegen nog de COCONUT-vlag van de waarheid. Volgens de herberekening in HX-00b is het effect klein: klasse 3 verandert hoogstens 0,003, de H2b/H2c-delta's hoogstens 0,002 (AUDIT, "HX-00 result"; bus #282).* |
| 6 | T1: generatief voorwaarts model met protonatieplaatsen | ≈ 1 week, plus een GPU | de enige echte isomeerscheider; ontbreekt bij ons. *Correctie 24-11: inmiddels zelf getraind als T1-v2 (Kaggle-GPU). Paarnauwkeurigheid 0,775 tegen 0,7575 voor FPNet (+0,0175) en wisselconsistentie 0,597; de vooraf vastgelegde regel (≥ 0,60 / ≥ 0,60 / marge ≥ 0,04) is niet gehaald. De +0,045 op de disjuncte deelverzameling is verkennend (bus #228, #238).* |
| 7 | T3: contrastieve encoder met lokvogels uit de eigen pool | 2–3 dagen, plus een GPU | rangschikdoel; de valkuil is bekend |
| 8 | T10 en T11: gok op rang 2, netwerkgeleide expansie | uren tot dagen | goedkoop, maar het bewijs is het zwakst |

De theoretische onderbouwing van deze rangorde volgt in hoofdstuk 89. Daar staat waarom generatieve training isomeren scheidt, waarom InfoNCE met de verkeerde lokvogels herkomst leert, waarom de beloning $1/r$ rang 1 zo kostbaar maakt, en waarom gerichte generatie de verdunning verslaat.
