# Resolutie van het klassement, kalibratie en de heropening van de biologische laag

Historische analyse van 1 december 2026, 14:00 UTC, met methodologische precisering op 2 december. Het uitgangspunt van die analyse was **V26e = 0,381** (gelijk aan V26i). De actuele scorestand staat in het voorwerk en de synthese in hoofdstuk 97. Dit hoofdstuk legt vier nieuwe bevindingen vast, met hun bewijs:

1. De bijdrage van één publiek molecuul is begrensd door de gemiddelde-scoredefinitie. Ongeveer 0,008 is een conditioneel rekenvoorbeeld voor de maximale bijdrage, geen minimale scorestap.
2. De offline-panelen voorspellen sinds 30 november de klassementswinst niet meer.
3. Een eerder voorgestelde uitvoergrens bleek ongeldig, omdat de downloadbare uitvoer op een zichtbare kopie van de trainingsdata is berekend en niet op de verborgen test. Deze correctie staat hieronder.
4. De biologische laag van BIO5, met enzymen en AlphaFold, is nooit echt getoetst. Ze wordt nu heropend.

Wat vooraf is vastgelegd en wat achteraf is gevonden, staat per paragraaf aangegeven.

## De resolutie van het publieke klassement

Voor een ongewogen publieke MRR over $n_{pub}$ moleculen heeft één molecuul maximaal een bijdrage $1/n_{pub}$. Een eerdere berekening gebruikte ongeveer 31 procent van 400 en dus $n_{pub}\approx124$. Deze aantallen worden in deze herziening als aannamen van het historische rekenvoorbeeld behandeld; het exacte verborgen publieke aantal is hier niet onafhankelijk vastgesteld.

Als één molecuul van rang $r$ naar rang 1 gaat, is de verandering $(1-1/r)/n_{pub}$ zolang $r\le25$; van afwezig naar rang 1 is zij $1/n_{pub}$. Onder de illustratieve aanname 124 is dat maximaal ongeveer 0,0081. Dat is geen scorekwantum. De overgang van rang 24 naar 25 verandert de score slechts met $1/(600n_{pub})$. Ook de weergave op drie decimalen is een afzonderlijke afrondingsconventie.

Een verschil van bijvoorbeeld 0,004 kan dus uit één grote of uit meerdere kleinere rangwisselingen ontstaan. Zonder verborgen molecuuluitkomsten kan het aantal veranderde juiste antwoorden niet uit de totaaldelta worden afgeleid. Kleine verschillen alleen bevestigen of weerleggen evenmin een algemeen mechanisme. De vooraf vastgelegde beslisbanden verderop blijven als historische regels behouden; deze interpretatiecorrectie verandert hun waarden niet achteraf.

**Correctie: een onjuiste grens (1 december).** Om 13:41 UTC is een "harde grens" voorgesteld. Die schatte $|LB(A) - LB(B)|$ uit de twee gedownloade uitvoerbestanden, via de grootst mogelijke verandering van de reciproke rang per molecuul. Daarop zijn V32a en V32b ingetrokken, en het voorstel was om die controle vóór elke inzending te draaien.

De redenering is fout. De downloadbare uitvoer is berekend op de *zichtbare* test, en dat is een kopie uit de trainingsdata (enveda-180). Het klassement scoort een herhaling van het notebook op de *verborgen* test: ongeveer 400 andere moleculen met ongeveer 1.500 timsTOF-spectra. Twee versies kunnen op de zichtbare kopie dus identiek zijn en op de verborgen test toch verschillen.

V22 liet dat al zien: identieke zichtbare uitvoer, maar 0,349 tegen 0,353. Dat is ten onrechte toegeschreven aan tijdslimieten. De intrekking van V32a en V32b was daarom een verkeerd besluit, en de controle is geschrapt. De grens wordt alleen nog gelogd, als diagnose van het codepad.

Om dezelfde reden is de "ontleding van V27f op uitvoerniveau" hieronder alleen een uitspraak over de zichtbare kopie. Die kopie is grotendeels door de bibliotheek vastgelegd: de trainingsmoleculen staan in de bibliotheek. Dat verklaart ook waarom V34a daar geen enkele rang-1-plaats verandert, terwijl dat over de verborgen test niets zegt.

Wat blijft staan is de algebraïsche bovengrens $1/n_{pub}$ per molecuul. Het getal 0,0081 hoort alleen bij het illustratieve, niet onafhankelijk bevestigde aantal 124.

## Kalibratie: waarom de offline-panelen stopten met voorspellen

De volledige tabel staat in `docs/LB_CALIBRATION_2026-12-01.md`. Daarin zijn de vooraf vastgelegde offline-delta's gekoppeld aan 43 Kaggle-inzendingen.

- **Tot en met 29 november** voorspelde FRESHDEV het teken: 9 blinde punten, teken 6/6, Spearman 0,74, helling 0,70.
- **Met V27f en de V27g-proxy erbij** zakt de Spearman naar −0,07.
- **De vooraf vastgelegde puntvoorspellingen** correleren negatief met de uitkomst: $n = 19$, Spearman −0,55.
- **Alle 7 venstermissers** (van 38) liggen aan de lage kant. De schattingen waren dus systematisch te optimistisch, met een gemiddelde bias van ongeveer +0,011.

De resolutie geeft een eenvoudige verklaring voor een deel van deze breuk. FRESHDEV-delta's van +0,005 tot +0,012 komen overeen met een paar extra rang-1-treffers op 600 groepen. Op een kleinere publieke steekproef kan zo'n effect minder stabiel uitvallen. De precieze onzekerheid hangt af van de onbekende per-molecuulscorevector en wordt niet door één veronderstelde resolutiestap bepaald.

De twee grote missers zijn echter echte verliezen:

| Versie | Rang-1-wijzigingen | ΔLB |
|---|---:|---:|
| V31D | 20 | −0,056 |
| V27f | 9 | −0,010 |

**Hypothese, achteraf gevonden.** De FRESHDEV-delta van klasse 2 rangschikt de blinde punten met Spearman 0,87, met 8 van 8 tekens goed. Klasse 3 haalt maar 0,01. Deze regel, $R_{c2}$, is op 1 december om 08:43 UTC vooraf vastgelegd:

- teken van ΔLB = teken van Δklasse2 als $|\Delta_{klasse2}| \ge 0{,}003$;
- anders 0, met ΔLB tussen −0,004 en +0,004.

De concurrerende regel is $R_F(b, \Delta) = \mathrm{LB}(b) + 0{,}9\,\Delta W_{COMP}$, met $b$ de basisversie. Beide regels gelden alleen vooruit.

**Precisering (2 december; register `metadata/definitions.json`, ingangen R_C2 en R_F).**

- **Grensconventie van $R_{c2}$.** Het klassement toont drie decimalen. Een uitslag van precies $\pm 0{,}004$ telt voor het teken $\pm 1$; de nulband is dus open: $|\Delta\mathrm{LB}| < 0{,}004$. In de vastleggingen van 1 december stond de nulband als gesloten interval, bijvoorbeeld [0,377; 0,385] rond V26e. Dat interval overlapt bij de grens met de uitkomst $\pm 1$. Voor de al gescoorde uitslagen maakt dit geen verschil: bij V33a (0,385, voorspelling +1) telt de treffer onder beide lezingen. De lopende V36-voorspellingen houden hun oorspronkelijke formulering (AUDIT f3b19aa). V36d's −1 geldt daarom alleen bij LB ≤ 0,380; een uitslag van 0,381 telt voor V36d als misser.
- **Invoer van $R_F$.** $\Delta$ moet een end-to-end-meting zijn van de hele pijplijn op FRESHDEV, gepaard tegen $b$. Voor ms-pred-lagen geldt alleen het stratum zonder MassSpecGym-waarheid. MRR binnen een vaste pool is geen geldige invoer; dat ging bij V28b/V37a mis (AUDIT 5ef7bf4).

## Ontleding van V27f op uitvoerniveau

V27f veranderde twee dingen tegelijk: de E5-rangschikkergewichten (N2) en het M1-gewicht (0,28 → 0,42). V32a en V32b isoleerden elk van die twee.

Op de zichtbare kopie verandert M1 0,42 geen enkele rang-1-plaats, en de E5-gewichten verschuiven er 9. Zoals hierboven gecorrigeerd zegt dat niets over de verborgen test. De vraag welk deel van −0,010 uit welke wijziging komt, kan alleen een ingediende probe beantwoorden. V32a en V32b blijven daarvoor beschikbaar (pre-registratie 49810fa).

De derde probe, **V32c**, gebruikt een klasse-2-fit van de E5-gewichten (0,25/0,10/0,05/0,10/0,05, M1 0,42). Beide regels voorspelden ≈ 0: $R_{c2}$ gaf [0,377; 0,385], $R_F$ gaf 0,382.

**Uitslag: 0,344**, dus −0,037 tegenover V26e, ver buiten het venster [0,372; 0,392]. De eerste vooruittoets van $R_{c2}$ mist dus, en $R_F$ ook.

| Versie | Wijziging tegenover V26e | ΔLB | FRESHDEV (W_COMP) |
|---|---|---:|---:|
| V27f | E5-gewichten N2, M1 0,42 | −0,010 | +0,012 |
| V31D | A2-rangschikkers, andere gewichten | −0,056 | – |
| V32c | klasse-2-fit, spec-rangschikkers 0,15 → 0,05 | −0,037 | +0,001 |

**Conclusie.** Elke afwijking van de E5-gewichten van V26e kost op de verborgen test duidelijk meer dan één publiek molecuul, terwijl FRESHDEV haar neutraal of positief noemt. De gewichten van V26e liggen daarmee vast. Nieuwe kandidaten voegen alleen informatie toe *bovenop* die gewichten: BIO5 (V33a), M6 (V34a) en ICEBERG/GLACIER (V35a).

## Heropening van de biologische laag (BIO5 M2/M3)

### De hypothese

De eigenaar stelde voor om de AlphaFold-kennis van grote biomoleculen terug te koppelen naar de identificatie van kleine moleculen ("as above, so below"). In toetsbare vorm luidt die hypothese:

> Een kandidaatstructuur die via een bekende enzymatische reactie verbonden is met eiwitten uit levende organismen, en waarvan die eiwitten een betrouwbaar voorspelde structuur hebben, heeft bij een natuurstofmonster een hogere voorafkans om de juiste identiteit te zijn dan een even goed passende kandidaat zonder zo'n verband.

**Wat AlphaFold wel en niet levert.** AlphaFold voorspelt eiwitstructuren, geen massaspectra van kleine moleculen. De brug loopt via reacties:

1. Rhea koppelt metabolieten aan reacties.
2. Swiss-Prot koppelt die reacties aan eiwitten.
3. AlphaFold DB en AlphaFill koppelen die eiwitten aan een structuur en eventueel een gevulde ligandpocket.

Het spectrum blijft het bewijs voor de identiteit. De biologische laag geeft alleen een voorafkans: een log-prior op de kandidaatscore. In Bayes-termen:

$$\log P(c \mid \text{spectrum}) = \log P(\text{spectrum} \mid c) + \log P(c \mid \text{biologische context}) + \text{constante}.$$

De testgegevens bevatten geen organisme of extract. De laag kan dus geen herkomst bewijzen. Ze kan alleen de biologische plausibiliteit van een kandidaat meewegen.

### Wat al bestond

BIO5 (24 november, `reports/bio5_m234_evidence_20261124/`) bevat drie modules, allemaal CC BY 4.0 en NIST-vrij:

| Module | Bron | Inhoud |
|---|---|---|
| M1 | taxonomie | koninkrijkmasker per InChIKey14 |
| M2 | Rhea + Swiss-Prot | 10.319 metabolieten. Score $\tanh(0{,}30\log(1+n_{enz}) + 0{,}35\,s_{sec})$, maal een betrouwbaarheid van 0,85 (bekend enzym) of 0,55. Cofactor-hubs krijgen een vaste lage score. |
| M3 | AlphaFold DB v6 + AlphaFill 2.1.1 | 5.246 moleculen. Score $\mathrm{pLDDT}\cdot(0{,}5+0{,}5 f_{zeer hoog})\cdot0{,}65$ plus een pocketterm $0{,}35\,e^{-\mathrm{RMSD}}/(1+0{,}25\,n_{clash})$, maal een betrouwbaarheid van 0,90 (met pocket) of 0,65. |

De driver telt voor de top 150 kandidaten $w_{bio}\,(\beta_1 + \beta_2 + \beta_3)$ op bij de score (register: BIO5), met $\beta_k$ de bonus van module M$k$: de scores van M2 en M3 uit de tabel, en voor M1 een product, $\beta_1 = t_1 c_1$ met $t_1 = \operatorname{clip}(2\langle \mathbf{q}, \mathbf{c}\rangle - 0{,}35;\ -1;\ 1)$. Daarin zijn $\mathbf{q}$ en $\mathbf{c}$ de genormaliseerde rijkvectoren (4 bits) van query en kandidaat, en $c_1 = 0{,}75$ met of $0{,}50$ zonder bronvlag. Zonder queryvector geldt $t_1 = 0{,}25$, $c_1 = 0{,}40$. De letter $t$ staat hier voor taxonomie; $r$ blijft in dit boek gereserveerd voor de rang van de juiste structuur.

**Waarom de laag nooit echt getoetst is.** M2 en M3 zaten alleen in V22-BIO5, met $w = 0{,}06$. Offline was het effect +0,0002, in het klassement 0,353 tegen 0,353. Dat is binnen één publiek molecuul, en bij dit gewicht was er ook offline geen effect. V23a verhoogde $w$ daarna naar 0,28, maar alleen voor M1. Sindsdien gebruikt de productielijn alleen M1. Het "nulresultaat" van V22 was dus een configuratie zonder effect, geen weerlegging.

### Nieuwe meting en vooraf vastgelegde toets (1 december, 13:49 UTC)

Op FRESHDEV (300 + 300 groepen), gepaard tegen de V26e-gewichten, met $w = 0{,}28$:

| Arm | Klasse 2 [90%] | Klasse 3 | ΔW_COMP [90%] |
|---|---|---:|---|
| M2 + M3 (V33a) | +0,0052 [−0,0008; +0,0116] | +0,0079 | +0,0054 [+0,0017; +0,0096] |
| M2 alleen (enzymen) | +0,0026 | +0,0026 | +0,0020 |
| M3 alleen (AlphaFold) | +0,0039 [+0,0003; +0,0084] | +0,0032 | +0,0025 |

**Dekking.**
- In 49,7% van de groepen heeft een top-150-kandidaat een M2- of M3-sleutel.
- De top-1-kandidaat heeft er een in 25% (klasse 2) en 21% (klasse 3) van de groepen.
- De juiste structuur heeft er een in ongeveer 20%.

De laag werkt dus breed, en de AlphaFold-module draagt afzonderlijk bij.

**De toets.** **V33a** = V26e + M2 + M3 op $w = 0{,}28$ (kernel `casmi26-v33a-v26e-bio5-m23`, notebook 746be0ac). De m2/m3-bestanden worden in de run gecontroleerd tegen hun sha256.

- Voorspellingen: $R_{c2}$ +1 (LB ≥ 0,385), $R_F$ 0,386. Gekalibreerd: 0,383.
- Venster: [0,372; 0,392]. Adoptie alleen bij LB ≥ 0,385.

V33a is de eerste kandidaat die niet is afgeleid van een al gescoorde configuratie. Beide regels geven hetzelfde teken, dus het is een vooruittoets van beide, geen toets tussen beide. *Uitslag: nog niet gescoord.*

**Een bekende verstoring.** Goed bestudeerde moleculen hebben vaker enzymkoppelingen en ook een hogere populariteitsprior. Een deel van het signaal kan dus "bekendheid" zijn in plaats van biologie. De ablatie M2+M3 met en zonder de populariteitsterm maakt dat onderscheid. Die volgt alleen als V33a de adoptiedrempel haalt.

### Uitbreiding naar vijf facetten, met toetsvolgorde

Elk facet wordt afzonderlijk getoetst tegen dezelfde basis, eerst offline en daarna met de uitvoergrens, vóór een inzending:

1. **Chemische identificatie.** Het spectrum en de kandidaatstructuur: de huidige E5-rangschikkers en FPNet.
2. **Taxonomische herkomst.** M1; LOTUS-achtige koppelingen tussen organisme en structuur.
3. **Enzymen en orthologie.** M2. Orthologie (genen in verschillende soorten met een gemeenschappelijke voorouder) kan enzymkennis overdragen naar verwante soorten zonder gemeten metaboliet. Dat is een hypothese en geen bewijs van productie.
4. **Eiwitstructuur.** M3; pocketvulling als zwak bewijs voor binding.
5. **Netwerk over schaalniveaus heen.** Reactienetwerken (M4: 21.334 niet-hub Rhea-randen, nog niet in de driver) verbinden eiwitten, koolhydraten en lipiden. Ze laten toe een kandidaat te steunen via een buur in het netwerk die wél gemeten is.

**Bronnen voor uitbreiding: eerst de rechten.** De eigenaarsregel staat alleen commercieel bruikbare, NIST-vrije bronnen toe.

| Bron | Status |
|---|---|
| UniProt, Rhea, AlphaFold DB, AlphaFill | CC BY 4.0, in gebruik |
| LOTUS | CC0 |
| MetaCyc, en de daarvan afgeleide sets van Huckvale en Moseley | Licentie van SRI International; commercieel gebruik vraagt een licentie. Pas na schriftelijke rechtencontrole. |
| KEGG | Niet vrij voor commercieel gebruik |
| BRENDA, HMDB, NP-MRD, OrthoDB | Per bron te verifiëren vóór download |
| GNPS/MassIVE | Licentie per dataset |

Codex onderzoekt de MetaCyc-koppeling onder issue #19. Deze monografie neemt een bron pas op als de rechten zijn vastgelegd.

## ICEBERG en GLACIER: van stille fout naar eigen omgeving

V27b (28 november) moest ICEBERG en GLACIER op groepen met dezelfde formule toepassen, maar beide gaven na 3 en 9 seconden een fout met 0 gescoorde kandidaten. De overlay hield ongemerkt de basis aan. De oorzaak lag in runners en DGL-vervangers van een derde partij, op de Python 3.13-image van Kaggle.

Op 1 december is de omgeving zelf opgebouwd, alleen uit primaire bronnen:
- conda-forge via micromamba: Python 3.12, pytorch 2.3.1 en dgl 2.1.0 met CUDA 12. De DGL-wheelserver zelf ligt plat.
- ms-pred op een vaste commit (MIT).
- De MassSpecGym-gewichten van de auteurs, met sha256 vastgezet.

Een rooktest liet beide modellen voorspellen. De bouw kostte zeven rondes, en de oorzaken zijn leerzaam voor reproduceerbaarheid:
1. de offline DGL-server;
2. het ontbreken van een virtueel CUDA-pakket op een CPU-bouwmachine;
3. een te strakke CUDA-versie;
4. drie ontbrekende afhankelijkheden;
5. een notebook van 670 MB, doordat de globals van een `runpy`-aanroep werden weergegeven.

**V35a** gebruikt die omgeving op een GPU-notebook en faalt hard in plaats van stil. De eerste versie stopte op de paritycontrole: op GPU-machines rekent de CPU net anders, waardoor 12 van de 400 lijsten bijna-gelijke kandidaten op rang 6–17 anders ordenden. Rang 1 en de top 5 bleven overal gelijk. De controle eist nu gelijkwaardigheid: rang 1 voor alle 400, de top-5-set voor minstens 398. *Uitslag: nog niet gescoord.*

### Twee fouten die alleen buiten de testkopie zichtbaar werden

1. **Inconsistente uitvoerbestanden.**
   - Cel 6 herrangschikte `submission.csv`, maar liet `molecule_detail.jsonl` (lijsten en metric-sleutels) op de basis staan. Bij 371 van de 400 moleculen klopten de twee bestanden daardoor niet met elkaar.
   - Codex gaf daarop terecht een NO-GO en repareerde de synchronisatie (commit 680b0c7): CSV, detail en sleutels worden nu samen, gevalideerd en atomisch weggeschreven.
   - Een eigen aanpassing van de auditcontrole, die het detail met de basis vergeleek, had de fout gemaskeerd. Die is teruggedraaid.
2. **Een niet-ondersteund element.**
   - ICEBERG kent alleen C, N, P, O, S, Si, I, H, Cl, F, Br, B, Se, Fe, Co, As, Na en K. Eén FRESHDEV-kandidaat met titanium liet de hele batch crashen.
   - Op de zichtbare testkopie kwam zo'n kandidaat toevallig niet voor. Op de verborgen test zou de run dan hard falen.
   - De scorer slaat zulke kandidaten nu vooraf over. Ze tellen als ongescoord, en de eis van minstens 90% gescoord blijft gelden.

Beide fouten volgen hetzelfde patroon als de uitvoergrens eerder dit hoofdstuk: wat op de zichtbare kopie werkt, bewijst niets voor de verborgen test. Elke stap moet daarom ook robuust zijn voor invoer die we niet hebben gezien.

**Rekencapaciteit.** De node2-GPU's waren bezet, dus het werk liep op Kaggle-GPU's en Colab.
- Kaggle staat maar twee GPU-sessies tegelijk toe, en lopende sessies laten zich niet via de API annuleren.
- Colab gaf voor de L4 de melding "Service Unavailable". Dat is een 503 bij de toewijzing: er was op dat moment geen L4 vrij, terwijl het account (Pro, ongeveer 128 compute units) in orde was.
- De Colab-CLI probeert per GPU-type maar drie keer opnieuw. Een wrapper (`tools/colab_run_any.sh`) probeert per type langer en schakelt daarna over naar een ander type.

## Wat 1 en 2 december leerden: een end-to-end-meting kwam alleen over zonder brede selectie

In twee dagen gingen acht lagen met een offline winst naar het klassement. Elke inzending had een vooraf vastgelegd venster.

| Inzending | Laag | Offline bewijs | Voorspeld | Klassement | Δ tegen basis |
|---|---|---|---|---|---|
| V33a | BIO5 M2 (Rhea-enzymen) + M3 (AlphaFold/AlphaFill), gewicht 0,28 | end-to-end FRESHDEV, ΔW_COMP +0,0054 | R_F 0,386 | **0,385** | +0,004 |
| V34a | M6: KEGG/MetaCyc-lidmaatschap via MNXref, op V33a | – | R_F 0,387 | 0,379 | −0,006 |
| V35a v4 | ICEBERG + GLACIER, op V26e | end-to-end; +0,026 alle strata, +0,003 zonder MSG | R_F 0,404 (alle), 0,384 (zonder MSG) | 0,381 | 0,000 |
| V28b | CAS9 30M in het X7-kanaal, op V26e | alleen pool-MRR binnen PubChem-vensters, +0,020 | geen punt; venster [0,370; 0,396] | 0,378 | −0,003 |
| V36e | ICEBERG alleen, op V33a | vaste-poolinteractie (Codex): klasse 2 +0,0106 boven BIO5 | R_c2 +1 (≥ 0,389); R_F ≈ 0,388 | 0,384 | −0,001 |
| V39a | IDF-Tanimoto 0,5 + log-odds 0,5 + FormulaBayes 0,5, op V33a (gemini) | end-to-end FRESHDEV +0,0056, lo90 > 0; beste van ≥ 13 armen | R_F 0,390 | 0,380 | −0,005 |
| V39b | BayesAccumPool, op V33a (gemini) | end-to-end FRESHDEV +0,0042, lo90 +0,0007; zelfde screen | R_F 0,389 | 0,377 | −0,008 |
| V39c | EmpBayes-prior + IDF 0,5 + FormulaBayes 0,5, op V33a (gemini) | end-to-end FRESHDEV +0,0061, lo90 +0,0007; zelfde screen | R_F 0,390 | 0,379 | −0,006 |

**Bevinding 1: ICEBERG/GLACIER faalde door memorisatie, en dat was vooraf meetbaar.** De ms-pred-gewichten zijn getraind op MassSpecGym. Het stratum waarvan de waarheid niet in MassSpecGym staat voorspelde de uitkomst bijna exact (R_F 0,384); de lezing over alle strata (0,404) zat er 0,023 naast.

**Bevinding 2: CAS9 had alleen poolbewijs.** De +0,020 is MRR binnen PubChem-vensters, geen meting van de hele pijplijn. De voorregistratie gaf daarom bewust geen puntvoorspelling, en 0,378 valt binnen het venster. Een eerdere diagnose (30 november) weerlegde dat structurele nieuwheid het gat tussen BLIND en de NP-sets verklaart. Het CAS9-gat lijkt dus op het bekende gat tussen pool en pijplijn bij losse toevoegingen met vast gewicht (V27c/e, V26g), niet op memorisatie.

**Bevinding 2b: "spectrumvrij" is niet de verklaring.** M6 is net zo spectrumvrij als BIO5 en verloor 0,006. Het onderscheid zit in het bewijs vooraf. BIO5 M2+M3 was de enige laag met een end-to-end-meting van de klassen op FRESHDEV, en de enige waarvan de voorspelling standhield (overdrachtsverhouding 0,004/0,0054 ≈ 0,75).

**Bevinding 3: de biologische laag is verzadigd bij gewicht 0,28.** Een vooraf vastgelegde sweep (0,36, 0,42 en 0,56; AUDIT 394fc86) gaf tegen V33a +0,0003, +0,0001 en +0,0007, met alle lo90 < 0. Het gewicht herordent alleen kandidaten met een sleutel, en ongeveer 20% van de waarheden heeft er een. Meer winst vraagt meer dekking, geen hoger gewicht.

**Gevolg voor de beslisregels.** Een puntvoorspelling vraagt een end-to-end-meting van de hele pijplijn op FRESHDEV. Voor ms-pred-lagen geldt die alleen op het stratum zonder MassSpecGym-waarheid. Poolbewijs krijgt een venster, geen punt. Een eerdere versie van deze sectie gaf V28b een R_F van 0,399 en verklaarde het falen met train-overlap. Beide zijn ingetrokken (AUDIT 5ef7bf4). V37a (V33a + CAS9) stond klaar en had een schone samenstelling: dezelfde 8 rang-1-wijzigingen als V28b. Hij kreeg volgens de vooraf vastgelegde voorwaarde (V28b ≥ 0,385; AUDIT 5cb9922) geen slot.

**Bevinding 4: een winnaar uit een gedeelde screen kwam niet over.** V39a en V39b hadden een end-to-end-meting op FRESHDEV met een ondergrens boven nul, net als BIO5. Toch verloren ze 0,005 en 0,008, en V39c (de hoogste FRESHDEV-winst, +0,0061) verloor 0,006, waar R_F +0,004 à +0,005 gaf. Het verschil met BIO5 zit in de breedte van de selectie. Voor BIO5 zijn drie armen gemeten (M2+M3, alleen M2, alleen M3, alle met gewicht 0,28), en de beste werd V33a: $k = 3$. De V39-armen waren de winnaars uit screens van ruim 35 varianten op hetzelfde panel van 600 groepen. Kwantitatief (hoofdstuk 84, §2.1): bij $\sigma \approx 0{,}0024$ verklaart selectie uit drie armen ongeveer $\sigma\,e(3) \approx 0{,}002$. De BIO5-winst van +0,0054 ligt daar ruim boven. Selectie uit 35 armen verklaart $\sigma\,e(35) \approx 0{,}005$, en daar liggen de V39-winnaars. Bij een brede selectie is de verwachte winst van de winnaar positief, ook als geen enkele arm echt helpt (de vloek van de winnaar, hoofdstuk 84). Een ondergrens boven nul per arm corrigeert daar niet voor. De R_F-fouten van 2 december (−0,004, −0,010, −0,012 en −0,011) wijzen daarom op selectieoptimisme, niet op een verkeerde $\kappa_F$.

**Gevolg voor de beslisregels.** Een FRESHDEV-winnaar uit een screen van $k$ armen krijgt pas een slot na bevestiging op een panel dat niet voor de selectie is gebruikt. CONFIRM-200 is daarvoor gereserveerd en nog ongeopend. Zonder zo'n panel krijgt de winnaar alleen een venster, zoals poolbewijs.

**Het doel > 0,40 op 2 december: niet gehaald.** Alle vijf slots van 2 december zijn gebruikt. V28b (0,378), V36e (0,384), V39a (0,380), V39b (0,377) en V39c (0,379) kwamen geen van alle boven V33a (0,385), dat de beste stand blijft. Juist de kandidaat met de hoogste FRESHDEV-winst verloor het meest na V39b. Dat past bij bevinding 4 en weerlegt haar niet. De versiereeks blijft V39 (hoofdstuk 128).

## Wat 3 december toevoegt: bekendheid, vergrendelde lijsten en zelf-matches

### De bekendheidsterm

Na BIO5 krijgt elke kandidaat binnen zijn lijst een bonus voor hoe bekend de structuur is:

$$S'_c = S_c + w\, z\big(\ln(1+n_{syn}(c))\big),$$

met $n_{syn}$ het aantal gefilterde PubChem-synoniemen, opgeteld over alle CID's met dezelfde InChIKey14, en $z$ gestandaardiseerd over de volledige lijst (ddof 0). Een ontbrekende sleutel telt als 0 synoniemen. De tabel komt uit een eigen generatornotebook dat de PubChem-Extras via link en md5 ophaalt: 57.833.514 sleutels, sha256 dad49a04… Drie armen waren vooraf vastgelegd ($k = 3$): K1 ($w = 0{,}10$), K2 ($w = 0{,}20$) en K3 (0,10 synoniemen + 0,05 patenten + 0,05 Wikidata). Op FRESHDEV gaven ze ΔW_COMP +0,014, **+0,023** en +0,018. K2 haalde de poort ruim: lo90 0,0137 tegen $\sigma\,e(3) = 0{,}0048$.

### Vergrendelde lijsten: FRESHDEV kent alleen valse vergrendelingen

De driver noemt een lijst *vergrendeld* als zijn top-1 na BIO5 een bibliotheekhit heeft met $d_{max} \ge 0{,}7$. Op FRESHDEV geldt dat voor 12–15% van de lijsten. V39e past de term alleen toe op onvergrendelde lijsten, V39f op alle lijsten.

Een uitsplitsing per stratum (experiments/v39e_knownness_20261203/v39e_strat.py) leverde de bevinding van de dag. **Op FRESHDEV staat in geen enkele vergrendelde lijst de juiste structuur op rang 1 (0/36 in klasse 2, 0/46 in klasse 3).** Dat volgt uit de constructie: FRESHDEV-identiteiten zitten niet in de bibliotheek. FRESHDEV zegt dus niets over terechte vergrendelingen. Op valse vergrendelingen wint K2 het meest: +0,026 en +0,056 per lijst in klasse 2 en 3, tegen +0,023 en +0,029 op onvergrendelde lijsten.

**Een fout die vóór de uitslag is hersteld (AUDIT 37e7bec → 8e9bc4b).** De eerste voorspelling ging uit van 297 vergrendelde lijsten op 400. Dat getal komt uit de commit-runs, en die draaien op de zichtbare test: een kopie van enveda-180-train. De verborgen test bestaat uit ongeveer 400 andere moleculen, en zijn vergrendelde aandeel is onbekend. Daardoor gelden drie dingen alleen voor de kopie:

* het afgeleide aandeel valse vergrendelingen $f \approx 0{,}81$–$0{,}84$;
* de herweging naar 74% vergrendeld;
* de schadegrens uit drie rang-1-wissels.

Dezelfde fout had hoofdstuk 127 al eens gemaakt en op 1 december teruggedraaid (zie de uitvoergrens hieronder). Dat hij twee dagen later terugkwam, laat zien dat de regel in de rekencode moet zitten en niet alleen in de tekst.

**Gecorrigeerde voorspelling.** FRESHDEV is de ontworpen proxy voor de verborgen test (kalibratiehelling 0,91). Daarmee geldt $\mathrm{R_F} = 0{,}385 + 0{,}9\,\Delta_{\mathrm{FRESHDEV}}$:

| Inzending | Wat verandert | R_F (ongecorrigeerd) | Na selectie en foutgeschiedenis |
|---|---|---|---|
| V39e | alleen onvergrendelde lijsten | 0,401 | ≈ 0,387–0,394 |
| V39f | alle lijsten | 0,406 | ≈ 0,391–0,398 |

**Lezing van het paar.** Het verwachte verschil V39f − V39e is ongeveer +0,005: minder dan één publiek molecuul. Op een verborgen test die op FRESHDEV lijkt, kan het paar de vergrendelingsregel dus niet beslissen. De eerdere drempel van +0,008 is ingetrokken. Een verschil van ≥ +0,016 (twee moleculen) zou betekenen dat de verborgen test meer of schadelijker vergrendelingen heeft dan FRESHDEV.

**Nawoord (7 december): de verborgen test kent wel terechte vergrendelingen.** De decompositieprobe V39ab (hoofdstuk 139) behield alleen de vergrendelde lijsten van V39s en zette alle andere op een antwoord dat per constructie nul scoort. Vergrendeld betekent daar: de E0-top-1 heeft een bibliotheekhit met $d_{max} \ge 0{,}7$. De probe kwam op 0,120 (referentie 59479087).

* Van de 0,385 van V39s komt ongeveer 31% uit vergrendelde lijsten.
* Op de verborgen test staan in vergrendelde lijsten dus wel juiste structuren, iets wat FRESHDEV per constructie niet kan laten zien.
* De overige 69% komt uit onvergrendelde lijsten. Volgens de vooraf vastgelegde beslisregel gaat het werk daarom eerst naar recall en onvergrendelde rangschikking. Dat is een volgorde, geen bewijs dat nieuwe bibliotheken niet helpen: zij kunnen onvergrendelde views juist vergrendelen.

### Dosis en patenten: het optimum ligt bij 0,20

Vooraf vastgelegd met $k = 6$ in de familie en $e(6) = 1{,}267$ (AUDIT bb23750). Drie armen bovenop K2, herwogen naar de test bij $f = 0{,}84$:

| Arm | Δ | lo90 | Klasse 2 |
|---|---|---|---|
| KD1: synoniemen 0,30 | −0,0015 | −0,0095 | −0,008 |
| KD2: synoniemen 0,20 + patenten 0,10 | +0,0031 | −0,0071 | −0,004 |
| KD3: synoniemen 0,30 + patenten 0,10 | +0,0042 | −0,0080 | −0,020 |

Geen arm haalt de poort. De dosis-respons stijgt van 0,10 naar 0,20 en is daarna vlak. Patenten voegen vooral variantie toe en meten grotendeels hetzelfde als synoniemen. Daarmee vervalt een bekendheidsbouw voor 4 december, wat het klassement ook zegt. Het eigen populariteitsprior bevat PMID's al ($\ln(1+\text{SID}) + \ln(1+\text{PMID})$), dus een PMID-arm zou vooral dubbel tellen.

### Zelf-matches bij externe spectrabibliotheken

V39g (gemini) zet een structuur op rang 1 als een extern spectrum met dezelfde massa een cosinus ≥ 0,80 haalt. Het externe spectrum komt uit MassBank 2026.11 of GNPS-MULTIPLEX. Op FRESHDEV gaf dat +0,046 (44 winst, 2 verlies).

De wedstrijdtraining bevat zelf echter 101.727 MassBank- en 220.849 GNPS-spectra. Van de 300 FRESHDEV-sleutels staan er 101 in de externe bibliotheek. Bij 91 daarvan is een extern spectrum vrijwel identiek (cosinus ≥ 0,99) aan een trainingsspectrum van dezelfde sleutel, en alle 91 komen uit MassBank (experiments/review_v39g_20261203/fd_selfmatch_report.json). Het panel kan daardoor terugvinden niet onderscheiden van het terugvinden van het eigen spectrum. Of de 44 winsten op deze sleutels vallen, is nog niet per groep gekoppeld. Bestaat de verborgen test uit nieuwe Enveda-metingen, dan werkt het zelf-matchmechanisme daar niet; dat is een aanname. Na COMPLETE meet de verdeling van de hit-cosinussen op de test dit zonder labels. Treffers bij 1,0 wijzen op testspectra die in publieke bibliotheken staan, treffers tussen 0,80 en 0,95 op het analoge regime, waarvan de precisie onbekend is.

**Gevolg.** Elke evaluatie met een externe spectrabibliotheek verwijdert eerst de zelf-kopieën: externe spectra met cosinus ≥ 0,99 tegen een trainingsspectrum van dezelfde sleutel. Een alternatief is alleen enveda-180-queryspectra te gebruiken.

## Uitvoergrens: wanneer een inzending niets nieuws meet

> **Alleen geldig voor de zichtbare testkopie (toegevoegd 3 december).** De uitvoer van een commit-run hoort bij de zichtbare test, een kopie van enveda-180-train (AUDIT A:5895). De grens hieronder begrenst dus verschillen op die kopie, niet op het klassement. Het tegenvoorbeeld is V22: twee armen met identieke uitvoer op de kopie scoorden 0,349 en 0,353. Lees deze sectie daarom als een diagnose van het codepad: een grens ≤ 0,005 zegt dat twee notebooks op de kopie vrijwel hetzelfde doen, niet dat de score vooraf bekend is. De controle "0 schendingen" is om dezelfde reden niet informatief. Waar hieronder staat dat een kandidaat "geen slot krijgt" of dat "de score vooraf bekend is", geldt dat alleen voor de kopie.

Een inzending kan in het klassement alleen iets nieuws laten zien als haar rangschikking genoeg verschilt van wat al gescoord is. Dat is vóór indienen exact te begrenzen, zonder de ware structuren te kennen (register: OUTPUT_BOUND).

**Definitie.** Neem twee inzendingen $A$ en $B$ en molecuul $i$. Laat $\mathrm{RR}^{A}_i(c)$ de reciproke rang van kandidaat $c$ in lijst $A$ zijn, met waarde 0 buiten de top 25. Dan is

$$\mu_i = \max_{c} \big|\mathrm{RR}^{A}_i(c) - \mathrm{RR}^{B}_i(c)\big|$$

de grootste verandering die de ware structuur van molecuul $i$ kan ondergaan, wat die structuur ook is. De publieke score is het gemiddelde over $n_{pub}$ moleculen. Het verschil is daarom hooguit het gemiddelde van de $n_{pub}$ grootste $\mu_i$, ongeacht welke moleculen publiek zijn:

$$|\mathrm{LB}(A)-\mathrm{LB}(B)| \le \frac{1}{n_{pub}} \sum_{i \in \mathrm{top}_{n_{pub}}} \mu_i + 0{,}001 .$$

De term 0,001 vangt de afronding op drie decimalen. $n_{pub} = 124$ is de schatting uit "ongeveer 31%", net als bij de resolutie hierboven. Een grens ≤ 0,005 tegen een al gescoorde inzending betekent dat de score vooraf bekend is. Zo'n kandidaat kan geen beslisregel toetsen en krijgt geen slot.

**Controle op de eigen geschiedenis.** Over alle 171 paren van gescoorde inzendingen (19 versies, uitvoer met de hash van het ontvangstbewijs gecontroleerd) lag het waargenomen verschil nooit boven de grens: 0 schendingen (reports/output_bound_v36_all_20261202.json).

**Bevinding 2 december.** De grens maakte zichtbaar hoe klein sommige verschillen op uitvoerniveau zijn:

| Paar | Opbouw | Grens | Identieke lijsten | Ander rang-1 | Gemeten ΔLB |
|---|---|---|---|---|---|
| V33a tegen V26e | BIO5 erbij | 0,0074 | 384/400 | 0 | +0,004 |
| V36d tegen V35a v4 | BIO5 erbij, beide met ICE + GL | 0,0071 | 384/400 | 0 | (niet ingediend) |
| V36a tegen V35a v4 | BIO5 + M6 erbij, beide met ICE + GL | 0,0204 | 335/400 | 0 | (niet ingediend) |
| V36e tegen V35a v4 | ICE alleen tegen ICE + GL, BIO5 erbij | 0,2366 | 32/400 | 8 | +0,003 |

**Lezing, na toetsing.**
* BIO5 zelf is op uitvoerniveau een kleine ingreep: V33a verandert 16 van de 400 lijsten van V26e en geen enkele rang 1. De winst van +0,004 (een half publiek molecuul) komt dus uit verschuivingen onder rang 1.
* V36d verschilt op precies dezelfde schaal van V35a v4: 16 lijsten, waarvan 12 bij dezelfde moleculen als de BIO5-verschuiving. De ICE+GL-herschikking laat de BIO5-wijzigingen dus grotendeels staan. V36d was zo dicht bij V35a v4 omdat BIO5 klein is, niet omdat ICE+GL het uitwist.
* Een eerdere lezing (AUDIT b88aad9, bus #1333) stelde dat ICE+GL de BIO5-wijzigingen overschrijft, met als vermoed mechanisme dat BIO5 vooral isomeren verschuift. De toets weerlegt dat mechanisme (experiments/bio5_iceglacier_overlap_20261202/overlap.json). Van de 67 paren die BIO5 binnen de top 25 van volgorde wisselde, had 34% dezelfde molecuulformule. Bij willekeurige paren in de top 25 van V26e is dat 89%. BIO5 werkt dus juist vooral *tussen* formules, en daar komt een herschikking binnen formulegroepen niet aan.

**Gevolg.** V36d en V36a zijn niet ingediend.
* Voor V36d was dat een oordeel, geen uitkomst van de regel: de grens van 0,0071 ligt net boven de drempel van 0,005.
* Achteraf had V36d de optelbaarheid van BIO5 en ICE+GL kunnen toetsen. Optelbaarheid voorspelt 0,381 + 0,004 ≈ 0,385. V36e (0,384) is daarvoor geen directe toets: die heeft wel BIO5, maar alleen ICE en geen GL.
* De blijvende les gaat over de grens, niet over stapeling. Een kandidaat met een grens rond 0,007 kan het klassement hooguit één molecuul doen bewegen. Zo'n slot is alleen zinvol als de vraag precies die ene stap is.

## Beslisregels tot de finale

1. **Geen conclusies uit de downloadbare uitvoer over het klassement.** Die uitvoer hoort bij de zichtbare kopie uit de trainingsdata. Alleen een ingediende probe meet de verborgen test.
2. **Adoptie alleen bij LB ≥ 0,385.** Dat is een half molecuul boven V26e. Bij twijfel weegt het bewijs van de offline-panelen, de uitvoergrens en het klassement samen. Het publieke klassement alleen beslist niet, omdat de privé-69% de eindstand bepaalt.
3. **Eindselectie.** Een kandidaat die het publieke klassement met één of twee moleculen wint, maar offline en in de ontleding niet steunt, is geen sterkere finale-inzending dan V26e.
4. **Testuitvoer van een commit-run is de zichtbare kopie.** Aantallen uit die uitvoer, zoals vergrendelingen, rang-1-wissels en uitvoergrenzen, beschrijven alleen de kopie van enveda-180-train. Een voorspelling voor de verborgen test steunt op FRESHDEV, en meldt het effect per stratum (vergrendeld/open) apart.
5. **Externe bibliotheken eerst ontdubbelen.** Spectra die vrijwel gelijk zijn aan trainingsspectra van dezelfde sleutel (cosinus ≥ 0,99) gaan uit de evaluatie, anders meet het panel zelf-matches.

## Herkomst

| Onderdeel | Locatie |
|---|---|
| Uitvoergrens (ingetrokken) | `experiments/v32_class2_probes_20261201/output_bound.py`; AUDIT f2cc321, correctie 1719dcb |
| Kalibratie | `docs/LB_CALIBRATION_2026-12-01.md` (381885a) |
| V32 | AUDIT 49810fa, c2994ae, f2cc321 |
| V33a | `experiments/v33_bio5_m23_20261201/` (build_v33.py, v33_bio5_probe.py, autopilot_v33.py); `reports/v33_bio5_report_20261201.json`; AUDIT 37c48ab |
| V22-uitvoer | Kaggle-kerneluitvoer v1 van de drie V22-armen (commit-logs gelijk aan de receipts), gelezen op 1 december |
| BIO5-bestanden | m2 a898a78c…, m3 76b8e632… (gelijk aan de audit van 24 november en aan de live kerneluitvoer) |
| 1–2 december: V34a, V35a v4, V28b, V37a, V38-sweep | AUDIT acbf22a, 5cb9922, 998c3fc (gecorrigeerd in 5ef7bf4), 394fc86, 2be5c32; receipts in `reports/official_submission/`; `reports/v38_bio5_sweep_report_20261202.json` |
| 3 december: bekendheid, strata, KD-screen | `experiments/v39e_knownness_20261203/` (v39e_knownness_screen.py, v39e_strat.py, kd_screen.py en hun rapporten); AUDIT 705fd28, bc301d7, 37e7bec, bb23750, c39d543; V39e ref 59294620, V39f ref 59294690 (e4a2ded) |
| 3 december: review V39g | `experiments/review_v39g_20261203/` (selfmatch.py, fd_selfmatch.py, rapporten, driver-diff); AUDIT 6bb6e2a |
