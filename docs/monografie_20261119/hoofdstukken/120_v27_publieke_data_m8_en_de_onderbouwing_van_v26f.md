# V27, de publieke data en M8, met de onderbouwing van V26f

Dit hoofdstuk legt het werk van de middag en avond van 28 november 2026 vast. Het behandelt vier onderwerpen:

1. **V27**, met drie varianten:
   - **V27a:** een overlay met externe bibliotheken;
   - **V27b:** herrangschikking met ICEBERG/GLACIER binnen dezelfde formule;
   - **V27c:** een molecuulnetwerk binnen de testset.
2. **Wat publieke datasets wel en niet toevoegen.** Dat omvat de primaire herbouw, de nieuwheid ten opzichte van train, v7ext en de dekking in PubChem.
3. **M8**, de lijn die daaruit volgt: analoog-steun via spectrale buren in de train-bibliotheek.
4. **De onderbouwing van V26f**, Pad57 TriModal op V26e: waarom deze inzending een scoreverbetering laat verwachten.

Alle beslisregels zijn vooraf vastgelegd in `docs/AUDIT_2026-11-19.rst`. De eerlijke uitslag staat er telkens naast, ook als die negatief is.

## 1. V27: drie manieren om meer uit dezelfde kandidaten te halen

### 1.1 V27a: overlay met externe bibliotheken

V27a voegde aan V26a (0,377) een overlay toe met als regel: *"een sterke match in een externe bibliotheek promoveert naar rang 1"*. De bronnen waren MassBank en GNPS, via een positieve allowlist:
- MULTIPLEX-SYNTHESIS, `gnps2:`, `massbank:`;
- zonder GNPS-NIST14-MATCHES.

De Kaggle-compatibiliteitsrun (11.414 s CPU) laadde 307.719 records, maar **veranderde geen enkele lijst** op de uitvoersteekproef van 400 ID's.

Twee redenen hielden V27a tegen:
- **Filterlekken.** Een bronreview vond gaten in het laadfilter. MassBank eiste bijvoorbeeld geen expliciete licentie per record.
- **Het eigenaarbesluit van 28-11, 14:40 UTC.** Publieke sets zijn alleen toegestaan als ze per record commercieel bruikbaar en NIST-vrij zijn. De twee gebruikte Kaggle-compilaties zijn zelf CC BY-NC-SA, en vallen daar dus buiten.

V27a is niet gepromoveerd.

### 1.2 V27b: ICEBERG/GLACIER binnen dezelfde formule

De openbare notebooks gebruiken bijna allemaal voorwaartse spectrumsimulatie (§3). V27b neemt die techniek over met eigen code, en herrangschikt binnen dezelfde formule:

$$
s' = z(s_{V26a}) + 0{,}5\,z(\mathrm{ICE}) + 0{,}5\,z(\mathrm{GL})
$$

Alleen de MassSpecGym-checkpoints van de ms-pred-auteurs zijn toegestaan; die zijn NIST-vrij. De host staat GLACIER, ICEBERG en MassSpecGym toe (thread 748270). V27b staat bij het schrijven van dit hoofdstuk als compatibiliteitsrun op Kaggle. Het onderwerp krijgt een eigen afronding zodra er een uitslag is.

### 1.3 V27c: een molecuulnetwerk binnen de testset

V27c gebruikt de **andere testspectra** als bewijs. Twee testmoleculen met gelijkende spectra (gemodificeerde cosinus $\geq \tau = 0{,}6$, met minstens 6 gedeelde pieken) hebben waarschijnlijk verwante structuren.

Voor een kandidaat $c$ op rang $i$ van molecuul $m$ wordt de netwerksteun:

$$
N_i = \sum_{b \in E(m)} w_b^4 \sum_{j \le 5} p_j\, T\!\left(c_i, L_b[j]\right)
$$

met:
- $w_b$: de spectrale gelijkenis met buur $b$;
- $L_b[j]$: de top-5 van die buur;
- $p_j \propto 1/j$: de gewichten per rang;
- $T$: de Tanimoto-gelijkenis op Morgan-fingerprints.

De nieuwe ordening van de rangen 2–25 volgt uit $z(-\log i) + 0{,}35\, z(N_i)$. **Rang 1 blijft vast.**

Op de uitvoersteekproef veranderde v2 114 van de 400 lijsten. Daarvan hadden er 86 een sterke bibliotheekhit op rang 1 (`library_lock`); die rang 1 bleef staan. De release-audit van Codex vond één defect: de volgorde in `molecule_detail.jsonl` volgde de nieuwe CSV niet.

v3 lost dat op met een transactionele schrijver:
1. CSV en detail klaarzetten, teruglezen en valideren;
2. dan `os.replace`;
3. bij elke fout alle drie de bestanden exact herstellen.

De onafhankelijke review (Claude, bus #890) gaf GO. Het vooraf vastgelegde venster is $[-0{,}005;\,+0{,}010]$ ten opzichte van V26a.

**Les uit V27.** Overlays die alleen in zeldzame gevallen afgaan (V27a) leveren niets op. Het werkende principe is *bewijs van verwante spectra*. V27c gebruikt het binnen de testset; §4 zet het om naar de veel grotere train-bibliotheek.

## 2. Wat publieke data wel en niet toevoegt

### 2.1 Primaire herbouw volgens het eigenaarbesluit

De schone set is herbouwd uit de primaire bronnen, met per record de licentie, de herkomst en SHA-256:
- de MassBank-data-release 2026.11, waarbij de JSON-metadata (licentie per accessie) wordt gekoppeld aan de MSP-pieken;
- GNPS MULTIPLEX-SYNTHESIS (CC0).

| Bron | Licentie | Spectra | Identiteiten |
|---|---|---:|---:|
| GNPS MULTIPLEX | CC0 | 492.373 | 144.424 |
| MassBank | CC BY / CC BY-SA / CC0 | 96.830 | 10.338 |
| **Totaal** | | **589.203** | **152.847** |

Uitgesloten:
- 41.908 NC-records;
- 149 records zonder licentie;
- 184 records waarin NIST voorkomt;
- 5.320 records die geen MS2 zijn.

Een voorstel om NIST-data zo te mengen dat de herkomst onherleidbaar wordt, is geweigerd en niet gebouwd.

### 2.2 De train-set bevat de publieke bibliotheken al

`train.parquet` bevat zelf al:

| `ingest_lib` | Identiteiten |
|---|---:|
| `pluskal_ms2` (= MSnLib) | 46.821 |
| `gnps` | 45.750 |
| `massbank` | 9.180 |

Daarnaast zitten er `riken`, `mona`, `msdial` en `spectraverse` in.

Wat de schone set nieuw toevoegt:
- **MassBank:** maar 394 nieuwe identiteiten (4,5%);
- **MULTIPLEX:** 141.096 nieuwe identiteiten (97,7%). Dat zijn echter synthetische combinatieproducten, waarvan de annotatie uit het syntheseontwerp komt.

### 2.3 v7ext: publieke spectra in FPNet

Het v7-recept, met dezelfde seed en 12 epochs, plus de schone spectra. Gepaarde isomeer-MRR@25 op 7.396 achtergehouden identiteiten:

| Variant | Δ t.o.v. v7 | 90%-interval |
|---|---:|---|
| mb (MassBank, 81k) | −0,0026 | $[-0{,}006;\,+0{,}001]$ |
| all (+ MULTIPLEX, 554k) | **−0,0134** | $[-0{,}017;\,-0{,}010]$ |

MassBank is overbodig naast train. MULTIPLEX schaadt aantoonbaar. Hefboom H2 is gesloten.

### 2.4 Dekking: het gat zit in de rangschikking, niet in de kandidaten

| Testachtige set | In PubChem | Alleen gegenereerd |
|---|---:|---:|
| enveda-np-examples (250) | **97,6%** | 0,8% |
| enveda-180 (steekproef van 3.000) | 95,8% | 0,0% |
| NP-DEV, 324 (achtergehouden uit de generatie) | 91,0% | 0,6% |

Op NP-DEV verdringen de gegenereerde rijen de juiste PubChem-kandidaten: de MRR@25 van het voorfilter daalt van $\geq 0{,}287$ naar $0{,}227$, dus $-0{,}060$. Daarmee is ook de "47,7 miljoen virtuele natuurstoffen" uit een openbare fork (LB 0,509) geplaatst. Generatie kan hooguit 2–4% dekking toevoegen. **De score wordt bepaald door de rangschikking binnen vensters van gelijke massa**, met een mediaan van ongeveer 11.000 kandidaten.

### 2.5 M6: de 3D/thermodynamische hypothese, modelvrij weerlegd

Bewering: *"energetisch kan maar één isomeer de juiste 3D-vorm hebben"*. De toets: 20 conformeren met MMFF94s, Boltzmann-statistiek, Coulomb-eigenspectrum en RDF/MoRSE/WHIM, plus een 2D-controle.

| Toets | Uitslag |
|---|---|
| Energiepercentiel van de waarheid binnen haar isomeren | **0,495** (n = 187; willekeurig = 0,5) |
| Hard filter bij het 75e percentiel | waarheid behouden 0,705, pool 0,758 |
| (2D+3D) − 2D | −0,040 |

De data bevat geen ionmobiliteit of CCS. 3D-kenmerken zijn daardoor pure structuur-voorkennis, en die blijkt niet discriminerend. M6 is gesloten.

## 3. Wat de openbare top doet

Het publieke klassement telt 6.209 teams. Van de 1.564 openbare notebooks in de wedstrijd zijn de top-80 gelezen, alleen om van te leren; er is niets van overgenomen. De beste notebooks melden een LB van ongeveer 0,509–0,512. Titels met 0,65 betreffen eigen kruisvalidatie, niet het klassement.

Wat steeds terugkomt:
- ICEBERG/GLACIER (71 van de 80);
- een PubChem-populariteitsprior;
- NP-taxonomie (LOTUS, NPAtlas, COCONUT);
- LightGBM/LambdaRank;
- RRF;
- "virtuele natuurstoffen".

Codex' bovengrensanalyse (bus #925) laat zien dat een perfecte aan/uit-keuze voor een bibliotheekbonus op het FRESHDEV-panel hooguit $+0{,}024$ tot $+0{,}033$ oplevert. Meer winst vraagt een nieuwe rangschikker of nieuw bewijs per kandidaat.

## 4. M8: analoog-steun via spectrale buren in de train-bibliotheek

### 4.1 Principe

Het principe komt uit molecular networking. Moleculen met verwante structuren delen fragmenten en neutrale verliezen, en het massaverschil tussen buren is meestal een biotransformatie.

V27c gebruikte dat **binnen de testset**, met hooguit enkele honderden spectra. M8 gebruikt de **2,4 miljoen trainingsspectra**:

- **Vector per identiteit $v$:** een $\sqrt{I}$-gewogen fragmentbin (0,5 Da, tot 1500) en een bin voor het neutrale verlies (0,5 Da, tot 500), L2-genormaliseerd en per polariteit.
- **Buren $\mathcal{N}_k(q)$:** de top-$k$ op cosinus, waarbij de query-identiteit nooit zijn eigen buur is.
- **Regels:** formuleverschillen tussen verwante burenparen ($T \geq 0{,}4$), gemined uit 19.440 paren. Na de isomeren (Δ0) zijn de meest voorkomende verschillen herkenbare biotransformaties: ±CH₂, ±C₂H₄, ±H₂, ±O en N↔CH.

### 4.2 Haalbaarheid

Is er onder de top-20 buren een buur met een verwante structuur én een gevonden regel?

| | NP-DEV | FRESHDEV |
|---|---:|---:|
| $T \geq 0{,}5$ plus regel | **48,2%** | 36,3% |
| $T \geq 0{,}7$ | 42,0% | 30,0% |

### 4.3 Kenmerken en toets

Per kandidaat $c$, met $s_n$ de spectrale gelijkenis van buur $n$:

$$
\mathrm{snas}_w(c) = \frac{\sum_{n} s_n^2\, T(c,n)}{\sum_n s_n^2}, \qquad
\mathrm{snas}_{max}(c) = \max_n T(c,n), \qquad
\mathrm{snas}_{rule}(c) = \max_n s_n\, T(c,n)\,\mathbf{1}\!\left[\Delta(c,n)\in R\right]
$$

Gemiddelde $\mathrm{snas}_{max}$: waarheid **0,66**, lokvogels 0,32 (NP-DEV).

Na het herstel van een binning-fout (v2: score-z en -rang per query, en de ruwe score als expliciete basis):

| Set | Ruwe score | + M8 | Δ | 90%-interval |
|---|---:|---:|---:|---|
| FRESHDEV (297) | 0,308 | **0,345** | **+0,036** | $[+0{,}014;\,+0{,}058]$ |
| NP-DEV (324) | 0,287 | 0,305 | +0,018 | $[-0{,}005;\,+0{,}041]$ |

De vooraf vastgelegde poort (NP-DEV lo90 > 0) is nipt niet gehaald. Een bevestigingstoets op 2.000 blinde fpval-identiteiten, met leave-one-out-bibliotheek en de integratiearm LIN_FIXED (vaste gewichten 0,5 / 0,25 / 0,5), loopt.

**Belang:** M8 is de eerste hefboom die het gemeten knelpunt aanpakt, de rangschikking binnen massavensters. Hij gebruikt een bron die al in de wedstrijddata zit, dus zonder licentierisico.

## 5. Onderbouwing van V26f: waarom Pad57 op V26e een scoreverbetering laat verwachten

### 5.1 Wat V26f doet

V26f neemt de bevroren V26e-lijsten (0,381) en herordent **alleen binnen de bestaande 25 kandidaten**:

$$
s'(c) = z\!\left(-\log r_{V26e}(c)\right) + 0{,}6\, z\!\left(\cos_{\mathrm{BiEnc}}\right) + 0{,}3\, z\!\left(\cos_{\mathrm{JEPA}}\right) + 0{,}4\, z\!\left(\cos_{\mathrm{Fwd}}\right)
$$

De scores van meerdere spectra worden gemiddeld met gewichten $\log(1+n_{\text{pieken}})$. De gewichten zijn vastgezet op `dev_sel`, vóór de blinde screen.

### 5.2 Mechanisme: drie kijkrichtingen met verschillende foutmodi

1. **FPNet (in V26e)** voorspelt per bit een marginale kans, van spectrum naar fingerprint. Bits zijn onafhankelijk getraind. Juist het onderscheid tussen isomeren, met dezelfde atomen in een andere schikking, zit in **combinaties** van bits die de marginale voorspelling uitsmeert.
2. **BiEnc (contrastief)** leert een gezamenlijke ruimte voor spectrum en molecuul, met **moeilijke negatieven met dezelfde formule**. Het trainingsdoel is daarmee precies het moeilijkste deel van de taak: isomeren uit elkaar houden. **JEPA** voegt latente voorspellende consistentie toe, wat de robuustheid verhoogt.
3. **ForwardMS2** werkt in de **omgekeerde richting**. Uit de kandidaatstructuur voorspelt het een spectrum, en vergelijkt dat met de meting. Dat is een generatieve toets: *verklaart deze structuur de gemeten pieken?* Zo'n toets is gevoelig voor de positie van substituenten, die fragmentpieken verschuift.

Omdat de drie richtingen verschillend fout gaan, versterkt de combinatie zich. In de blinde screen voegde de volledige TriModal **+0,019** toe bovenop BiEnc+JEPA (90% $[+0{,}015;\,+0{,}023]$).

### 5.3 Bewijs

| Meting | Waarde |
|---|---|
| Blinde isomeer-screen, 4.947 identiteiten, gescheiden van de training, $K \leq 3$ spectra | TriModal **0,808** tegen V6 0,715: **+0,093**, 90% $[+0{,}086;\,+0{,}099]$ |
| Winst/verlies per identiteit | **1.315 gewonnen, 292 verloren** (4,5 : 1) |
| Top-1-winst | +0,110 |
| Echte Kaggle-run V26f v1 (400 ID's, CPU) | 400 van 400 lijsten herordend; **maar 9 van 400 rang-1-posities gewijzigd**; geen terugval; overlay 67 s |

### 5.4 Van screen naar klassement: de schatketen

De screen vergeleek met V6. Ten opzichte van v7 (isomeer 0,735) is de winst ongeveer $+0{,}073$. Met de gekalibreerde factoren:
- isomeer → FRESHDEV: 0,16–0,29;
- FRESHDEV → klassement: $t_{score}$, met 0,38 als prior en 0,62 gemeten bij V26e.

$$
\Delta LB \approx 0{,}073 \times [0{,}16;\,0{,}29] \times [0{,}38;\,0{,}62] \approx [+0{,}004;\,+0{,}013]
$$

De puntschatting is $+0{,}008$, dus **0,389**, met het vooraf vastgelegde venster $[0{,}380;\,0{,}399]$.

### 5.5 Waarom de winst niet groter (en niet negatief) zal zijn

- **Overlap.** V26e bevat al v7 en de CSI-log-odds. Een deel van wat Pad57 weet, zit er dus al in. Daarom liggen de ketenfactoren ruim onder 1.
- **Weinig neerwaarts risico.** Rang 1 verandert maar bij ongeveer 2% van de moleculen (9/400). De meeste beweging zit op de rangen 2–25: daar verschuift de waarheid omhoog, bijvoorbeeld van rang 5 (0,2) naar rang 2 (0,5). En de V26e-volgorde blijft via $z(-\log r)$ het zwaarste anker.
- **Domeinverschil.** De screen is gemeten op train-achtige spectra, de verborgen test is 100% Bruker timsTOF. Pad57 is niet specifiek op timsTOF-ruis getraind. Dat drukt het ondereinde van het venster.
- **Bereik.** Het is herrangschikking binnen de 25 kandidaten. Moleculen waarvan de waarheid niet in de lijst staat, ongeveer de helft van klasse 3, kan V26f niet redden.
- **Uitvoering.** v2 valt bij een fout op de verborgen test terug op de exacte V26e-uitvoer (hash-gecontroleerd). Een technische fout kost dus geen score.

**Verwachting:** de inzending is een gekalibreerde toets van de keten isomeer → klassement. Elke uitslag binnen $[0{,}380;\,0{,}399]$ bevestigt de schatmethode. Een uitslag boven 0,389 betekent dat Pad57 sterker overdraagt dan v7, waarvoor 0,62 al hoger lag dan de prior.

## 6. Samenvatting

| Spoor | Uitslag | Status |
|---|---|---|
| V27a overlay met externe bibliotheek | 0 lijsten veranderd; bronnen NC-SA | niet gepromoveerd |
| V27b ICEBERG/GLACIER (NIST-vrij) | – | compatibiliteitsrun |
| V27c netwerk binnen de testset | 114/400 lijsten, rang 1 vast; v3 transactioneel | GO, wacht op indiening |
| Publieke spectra in FPNet (v7ext) | −0,003 / −0,013 | gesloten |
| Generatie (L350, VNP) op NP-DEV | 0,6% alleen gegenereerd; −0,060 | gesloten |
| M6 3D/MMFF | modelvrij weerlegd | gesloten |
| **M8 analoog-steun** | **+0,036** (FRESHDEV), +0,018 (NP-DEV) | **bevestiging loopt** |
| **V26f Pad57 op V26e** | screen +0,093; verwacht LB **0,389** | **ingediend: LB 0,367 (−0,014), onder het venster; zie §6** |

## 6. Uitkomst: V26f scoorde 0,367, en wat dat betekent

**Uitslag.** V26f werd op 29 november 2026 ingediend (Kaggle-ref 59107329) en scoorde **0,367**. Dat is −0,014 tegenover V26e (0,381) en ligt onder het vooraf vastgelegde venster $[0{,}380;\,0{,}399]$. De onderbouwing van §5 is daarmee **weerlegd**. De Pad57-fusie in de X7-voorselectie verloor eerder op dezelfde manier: V26g scoorde −0,009.

**Wat níet de oorzaak was.** Een voor de hand liggende verklaring is dat de blinde isomeertoets werd opgeblazen door priors aan de molecuulkant. Die is getoetst met de controle met verwisseld spectrum (hoofdstuk 123, §2.6 en §5.1). Daarin zakken zowel Pad57 als CAS9 naar ongeveer 0,17, en het verschil tussen de modellen verdwijnt. De isomeerwinst is dus echt spectraal.

**Wat wel meespeelt.** Twee punten uit §5.5 bleken zwaarder te wegen dan gedacht:
1. **De kandidaatverdeling.** De isomeertoets rangschikt catalogusisomeren met dezelfde formule. De productie rangschikt PubChem-vensters van ±10 ppm, met een documentatieprior. Een winst in de eerste verdeling hoeft niet over te gaan naar de tweede.
2. **De ketenfactoren.** Die waren geschat voor wijzigingen die vooral de chemie raken. Hoofdstuk 123, §6.2 laat zien dat FRESHDEV en NP-DEV vrijwel geen timsTOF bevatten. Een instrumentverschil in de ontwikkelsets zou een timsTOF-specifieke winst echter *onderschatten*, niet verklaren waarom een overschat model verliest.

**V26f blijft daarmee onverklaard.** De blinde isomeerset bestond voor ongeveer 72% uit timsTOF-identiteiten, en ook daar won Pad57 ruim. De overgebleven kandidaat-oorzaken zijn:
- het verschil in kandidaatverdeling;
- de fusie met de bestaande volgorde;
- bibliotheekspecifieke eigenschappen: held-out identiteiten uit enveda-180 tegenover een verborgen testselectie.

**Gevolg voor de methode.** Een blinde isomeerwinst is sindsdien alleen een *eerste* trede. Elk model doorloopt de toetsladder van hoofdstuk 123, §4:
1. de controle met verwisseld spectrum;
2. de PubChem-pools;
3. de overdracht van BLIND naar de NP-sets;
4. de weging van meervoudig toetsen;
5. pas daarna een gelabelde probe op het leaderboard.

De keten van §5.4 blijft als werkwijze bruikbaar, maar met een expliciete kanttekening dat $t$ voor instrumentwijzigingen niet gekalibreerd is.

