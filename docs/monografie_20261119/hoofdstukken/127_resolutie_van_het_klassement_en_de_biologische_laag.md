# Resolutie van het klassement, kalibratie en de heropening van de biologische laag

Stand van 1 december 2026, 14:00 UTC. Het uitgangspunt blijft **V26e = 0,381** (gelijk aan V26i). Dit hoofdstuk legt vier nieuwe bevindingen vast, met hun bewijs:

1. Het publieke klassement heeft een grove resolutie. Eén molecuul is ongeveer 0,008 waard.
2. De offline-panelen voorspellen sinds 30 november de klassementswinst niet meer.
3. De verliezen van V27f en V31D zijn op uitvoerniveau te ontleden.
4. De biologische laag van BIO5, met enzymen en AlphaFold, is nooit echt getoetst. Ze wordt nu heropend.

Wat vooraf is vastgelegd en wat achteraf is gevonden, staat per paragraaf aangegeven.

## De resolutie van het publieke klassement

De klassementspagina van de wedstrijd vermeldt dat het publieke klassement wordt berekend op *ongeveer 31% van de testdata*. Van de 400 testmoleculen zijn dat er ongeveer $n_{pub} = 124$. De overige 69%, ongeveer 276 moleculen, bepalen de eindstand.

MRR@25 middelt per molecuul de reciproke rang van de juiste structuur. Als één publiek molecuul van rang $r$ naar rang 1 gaat, verandert de publieke score met $(1 - 1/r)/124$, dus met hoogstens $0{,}008$.

**Een harde grens uit twee uitvoerbestanden.** Neem twee inzendingen $A$ en $B$. Definieer per molecuul $i$ de grootst mogelijke verandering van de reciproke rang van een willekeurige kandidaat $c$:

$$m_i = \max_c \left| \frac{1}{\mathrm{rang}_A(c)} - \frac{1}{\mathrm{rang}_B(c)} \right|,$$

met $1/\mathrm{rang} = 0$ buiten de top 25. Welke kandidaat ook juist is en welke moleculen ook publiek zijn, er geldt

$$|LB(A) - LB(B)| \le \frac{1}{124} \sum_{i \in \text{top-124}} m_i^{\downarrow} + 0{,}001.$$

Hierin is $m^{\downarrow}$ de aflopend gesorteerde reeks. De term 0,001 dekt de afronding op drie decimalen.

De grens geldt alleen als de verborgen herhaling op Kaggle dezelfde uitvoer geeft als de commit-run. Daarvoor moet de run deterministisch zijn en mag geen molecuul op een tijdslimiet terugvallen (degraded 0). Alle versies vanaf V26e voldoen daaraan.

V22 laat zien wat er anders gebeurt. In de commit-runs van V22 vielen 376 van de 400 moleculen terug op alleen bibliotheekscores. De commit-uitvoer van V22-noBIO5 en V22-M1 is daar op 397 lijsten gelijk, met een grens van 0,0013. Toch scoorden ze 0,349 en 0,353.

Over de 91 paren van de 14 lokaal bewaarde gescoorde uitvoerbestanden (V23a tot en met V31D) wordt de grens nergens geschonden (`reports/output_bound_20261201.json`).

**Gevolg voor de interpretatie (achteraf).** Alle gescoorde veranderingen sinds V26a verschillen van V26e op hoogstens ongeveer 30 rang-1-plaatsen. Dat zijn verwacht ongeveer 9 publieke moleculen.

| Paar | Rang 1 anders | ΔLB |
|---|---:|---:|
| V26e tegen V27f | 9 | −0,010 |
| V26e tegen V26f | 9 | −0,014 |
| V26c tegen V26e | 7 | +0,004 |

Verschillen van ±0,004 tot ±0,010 tussen zulke versies zijn één of twee publieke moleculen. Op zichzelf weerleggen of bevestigen ze een methode niet.

**Standaardcontrole (vastgelegd op 1 december, 13:41 UTC).** Vóór elke push of inzending berekenen we de grens tegen *alle* gescoorde uitvoer. Een kandidaat met een grens van hoogstens 0,005 tegen een gescoorde versie meet niets nieuws en gaat niet in.

Zo zijn **V32a** en **V32b** ingetrokken voordat ze waren ingediend:

| Probe | Vergelijkbare versie | Identieke lijsten | Rang 1 anders | Grens | Interval |
|---|---|---:|---:|---:|---|
| V32a | V26e | 382/400 | 0 | 0,0044 | [0,377; 0,385] |
| V32b | V27f | 379/400 | 0 | 0,0077 | [0,363; 0,379] |

Om dezelfde reden is V27g ingetrokken: de uitvoer valt samen met V31D (0,325), met één andere rang-1-plaats.

## Kalibratie: waarom de offline-panelen stopten met voorspellen

De volledige tabel staat in `docs/LB_CALIBRATION_2026-12-01.md`. Daarin zijn de vooraf vastgelegde offline-delta's gekoppeld aan 43 Kaggle-inzendingen.

- **Tot en met 29 november** voorspelde FRESHDEV het teken: 9 blinde punten, teken 6/6, Spearman 0,74, helling 0,70.
- **Met V27f en de V27g-proxy erbij** zakt de Spearman naar −0,07.
- **De vooraf vastgelegde puntvoorspellingen** correleren negatief met de uitkomst: $n = 19$, Spearman −0,55.
- **Alle 7 venstermissers** (van 38) liggen aan de lage kant. De schattingen waren dus systematisch te optimistisch, met een gemiddelde bias van ongeveer +0,011.

De resolutie geeft een eenvoudige verklaring voor een deel van deze breuk. FRESHDEV-delta's van +0,005 tot +0,012 komen overeen met een paar extra rang-1-treffers op 600 groepen. Op 124 publieke moleculen kan zo'n effect makkelijk binnen één molecuul ruis verdwijnen of van teken wisselen.

De twee grote missers zijn echter echte verliezen:

| Versie | Rang-1-wijzigingen | ΔLB |
|---|---:|---:|
| V31D | 20 | −0,056 |
| V27f | 9 | −0,010 |

**Hypothese, achteraf gevonden.** De FRESHDEV-delta van klasse 2 rangschikt de blinde punten met Spearman 0,87, met 8 van 8 tekens goed. Klasse 3 haalt maar 0,01. Deze regel, $R_{c2}$, is op 1 december om 08:43 UTC vooraf vastgelegd:

- teken van ΔLB = teken van Δklasse2 als $|\Delta_{klasse2}| \ge 0{,}003$;
- anders 0, met ΔLB tussen −0,004 en +0,004.

De concurrerende regel $R_F$ is 0,9·ΔW_COMP. Beide regels gelden alleen vooruit.

## Ontleding van V27f op uitvoerniveau

V27f veranderde twee dingen tegelijk: de E5-rangschikkergewichten (N2) en het M1-gewicht (0,28 → 0,42). V32a en V32b isoleerden elk van die twee. Hun uitvoer maakt de ontleding al zonder inzending:

- **M1 0,42** verandert op V26e geen enkele rang-1-plaats (V32a).
- **M1 0,42** verandert ook op de N2-basis niets op rang 1 (V32b tegen V27f).
- **De E5-gewichten** verschuiven 9 rang-1-plaatsen (V32b tegen V26e).

Het verlies van −0,010 komt dus uit de E5-gewichten.

De derde probe, **V32c**, gebruikt een klasse-2-fit van de E5-gewichten. Hij wijzigt 30 rang-1-plaatsen ten opzichte van V26e (grens 0,43) en kan dus wel iets meten. Beide regels voorspellen ≈ 0. Hij wacht op een reviewer-GO. *Uitslag: nog niet gescoord.*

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

De driver telt voor de top 150 kandidaten $w\cdot(m_1 + m_2 + m_3)$ op bij de score.

**Waarom de laag nooit echt getoetst is.** M2 en M3 zaten alleen in V22-BIO5, met $w = 0{,}06$. Daar is de commit-uitvoer byte-gelijk aan die van M1 alleen. Offline was het effect +0,0002, in het klassement 0,353 tegen 0,353. V23a verhoogde $w$ daarna naar 0,28, maar alleen voor M1. Sindsdien gebruikt de productielijn alleen M1. Het "nulresultaat" van V22 was dus een configuratie zonder effect, geen weerlegging.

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

## Beslisregels tot de finale

1. **Uitvoergrens vóór elke inzending.** Een probe waarvan de uitslag al vastligt, kost een slot zonder informatie.
2. **Adoptie alleen bij LB ≥ 0,385.** Dat is een half molecuul boven V26e. Bij twijfel weegt het bewijs van de offline-panelen, de uitvoergrens en het klassement samen. Het publieke klassement alleen beslist niet, omdat de privé-69% de eindstand bepaalt.
3. **Eindselectie.** Een kandidaat die het publieke klassement met één of twee moleculen wint, maar offline en in de ontleding niet steunt, is geen sterkere finale-inzending dan V26e.

## Herkomst

| Onderdeel | Locatie |
|---|---|
| Uitvoergrens | `experiments/v32_class2_probes_20261201/output_bound.py`; `reports/output_bound_20261201.json` (AUDIT f2cc321) |
| Kalibratie | `docs/LB_CALIBRATION_2026-12-01.md` (381885a) |
| V32 | AUDIT 49810fa, c2994ae, f2cc321 |
| V33a | `experiments/v33_bio5_m23_20261201/` (build_v33.py, v33_bio5_probe.py, autopilot_v33.py); `reports/v33_bio5_report_20261201.json`; AUDIT 37c48ab |
| V22-uitvoer | Kaggle-kerneluitvoer v1 van de drie V22-armen (commit-logs gelijk aan de receipts), gelezen op 1 december |
| BIO5-bestanden | m2 a898a78c…, m3 76b8e632… (gelijk aan de audit van 24 november en aan de live kerneluitvoer) |
