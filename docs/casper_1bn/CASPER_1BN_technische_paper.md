# CASPER 1BN — technische paper

*Formeel model, canoniek datamodel, statistiek van de evaluatie en architectuur.*
*Status: 15 december 2026, ontwerpversie. Aanvulling op `00_OPZET.md` (verhalend deel,
bronvermelding per team); dit deel is het formele fundament.*

**Herkomst van elke bewering.** Elke alinea draagt een tag. **[M]** gemeten door dit team,
met vindplaats. **[A]** afgeleid: wiskundig of rekenkundig volgt het uit [M] en uit de
genoemde aannames; alle getallen staan in `repro/technische_getallen.py`. **[B]** bron:
bewering van een ander team of auteur, met naam en topic-id (*ere wie ere toekomt*).
**[V]** voorstel: ontwerpkeuze of hypothese zonder meting. Een [V] is geen resultaat.

---

## 0. Notatie

| Symbool | Betekenis |
|---|---|
| $\Omega$ | ruimte van stoffen (kandidaat-identiteiten) |
| $\mathcal{Y}$ | ruimte van metingen |
| $y\in\mathcal Y$ | een query: de verzameling spectra $\{s_j\}$ van één molecuul met metadata |
| $\kappa:\Omega\to\mathcal K$ | identiteitsfunctie (canonieke sleutel) |
| $c\sim c' \iff \kappa(c)=\kappa(c')$ | gelijkwaardigheid onder $\kappa$ |
| $k^{*}=\kappa(c^{*})$ | verborgen waarheid, als sleutel |
| $\mathcal C(y)\subset\Omega$ | kandidatenpool van query $y$ |
| $\ell=(k_1,\dots,k_K)$ | geordende lijst van $K$ verschillende sleutels, $K=25$ |
| $r(\ell,k^{*})$ | positie van $k^{*}$ in $\ell$, of $\infty$ als afwezig |
| $\rho(\ell,k^{*})=1/r$ | reciproke rang; $0$ als $r=\infty$ |
| $\mathrm{MRR}@K=\mathbb E[\rho]$ | de wedstrijdmaat, gemiddeld over moleculen |
| $H_n=\sum_{k=1}^n 1/k$ | harmonisch getal |

---

## 1. Probleemstelling

### 1.1 Het inverse probleem met eindige kandidaatruimte  [A]

Een query $y$ is een meting van een onbekende stof $c^{*}\in\Omega$ via een voorwaarts
proces $y=F(c^{*})+\varepsilon$. Omdat $F$ niet inverteerbaar is (verschillende stoffen
geven vrijwel dezelfde meting) wordt de inversie een **rangschikking** van een eindige
pool. De pool volgt uit de massabeperking (§3.4):
$$\mathcal C(y)=\{c\in\Omega:\ \exists h\in H(y),\ |m(c)-M_h(y)|\le \tau\,M_h(y)\},$$
met $H(y)$ de adducthypothesen en $\tau$ een ppm-tolerantie. Gegeven een prior $\pi$ op
$\Omega$ en een aannemelijkheid $L(y\mid c)$ is de posterior op sleutelniveau
$$p(k\mid y)\ \propto \sum_{c\in\mathcal C(y):\,\kappa(c)=k}\pi(c)\,L(y\mid c).$$

### 1.2 De maat werkt op het quotiënt  [A]

De wedstrijd scoort op $\kappa_{\text{met}}$ (§2), niet op structuren. De ruimte waarop
gerangschikt wordt is dus het quotiënt $\Omega/{\sim}$; twee stereo-isomeren of tautomeren
van dezelfde stof zijn **hetzelfde antwoord** en nemen maar één plek in $\ell$ in. Dit is
geen detail: het bepaalt de grootte van de rangschikkingsruimte (§2.4) en daarmee de
nulverwachting (§5.1).

### 1.3 Stelling 1: de MRR-optimale volgorde  [A]

*Zij $w_1\ge w_2\ge\dots\ge w_K\ge0$ een niet-stijgend gewicht (voor MRR: $w_r=1/r$). Voor
elke posterior $p$ wordt de verwachte reward $\sum_r w_r\,p(k_r)$ gemaximaliseerd door de
sleutels naar dalende $p$ te ordenen.*

*Bewijs.* De som is het inproduct van twee rijen, $w$ (niet-stijgend) en $(p(k_r))_r$. Dit
is maximaal wanneer beide rijen gelijk geordend zijn (herschikkingsongelijkheid van
Hardy–Littlewood–Pólya). $\square$

**Gevolg.** Een MRR-optimale rangschikker is een *posterior-sorteerder*. Elke verbetering
is een betere schatting $\hat p$ van $p$. Een truc die de volgorde wijzigt zonder $\hat p$
te verbeteren is een gok op de miskalibratie van $\hat p$; §6 werkt dat uit.

---

## 2. Het canonieke datamodel `casmi-dm/1`  [M]

De specificatie staat in `docs/DATAMODEL_V1_2026-12-07.md` (Claude, 7 december 2026,
bouwend op Codex' fabriek, issue #120 en PR #121, en op `identities.py`). Hier wordt zij
formeel gemaakt. **Dit is ons eigen canonieke model**; de overige hoofdstukken verwijzen
ernaar.

### 2.1 Sleutelfuncties

Voor een structuur $x$ (moleculaire graaf, eventueel met stereo) zijn vier sleutels
gedefinieerd, alle berekend met RDKit 2026.03.3 in één functie:

| Sleutel | Definitie | Type |
|---|---|---|
| $\kappa_{\text{rep}}(x)$ | $\mathrm{sha256}$ van de canonieke isomerische SMILES | String(64) |
| $\kappa_{\text{str}}(x)$ | volledige standaard-InChIKey (met stereoblok) | String(27) |
| $\kappa_{14}(x)$ | $\kappa_{\text{str}}(x)[0{:}14]$, "ik14_std" | String(14) |
| $\kappa_{\text{met}}(x)$ | $\mathrm{IK}(\mathrm{Taut}(\mathrm{Strip}(x)))[0{:}14]$ | String(14) |

met $\mathrm{Strip}$ = `RemoveStereochemistry` en $\mathrm{Taut}$ = canonieke tautomeer
(`TautomerEnumerator.Canonicalize`). **$\kappa_{\text{met}}$ is de eenheid van
rangschikking, deduplicatie, labels en inzending.**

### 2.2 Een rooster van gelijkwaardigheden  [A]

Elke sleutel induceert een partitie van $\Omega$. De bedoelde verfijningsketen is
$$\sim_{\text{rep}}\ \subseteq\ \sim_{\text{str}}\ \subseteq\ \sim_{14}\ \subseteq\ \sim_{\text{met}},$$
waarbij de laatste twee inclusies **strikt** zijn (het model schrijft dit zo voor):

| Relatie tussen twee structuren | Herkenbaar aan | Telt in de maat? |
|---|---|---|
| constitutioneel isomeer | zelfde formule, andere $\kappa_{\text{met}}$ | **ja** |
| tautomeer | zelfde $\kappa_{\text{met}}$, andere $\kappa_{14}$ | nee |
| stereo-isomeer | zelfde $\kappa_{14}$, andere $\kappa_{\text{str}}$ | nee |

**Join-regel (formeel).** Omdat $\sim_{14}\subsetneq\sim_{\text{met}}$ geldt in het
algemeen $\kappa_{14}\ne\kappa_{\text{met}}$. Een join tussen twee tabellen op
verschillend sleutelniveau loopt daarom altijd via de structuurregistry als brug; nooit
$\kappa_{14}=\kappa_{\text{met}}$ aannemen.

**Gemeten gevolg.** De sleutelaudit D1 vond dat priors op $\kappa_{14}$ waren gebouwd maar
met $\kappa_{\text{met}}$ werden opgezocht; aliaskandidaten kregen daardoor prior 0, met
een aliasaandeel van **4,93 %** [M: `ASSET_PROVENANCE.md`, rij D1; de noemer staat in die
audit en is hier niet herberekend].

### 2.3 Wat "canoniek" hier wél en niet betekent  [A]

$\kappa_{\text{met}}$ is een **operationele** gelijkwaardigheid: zij hangt af van het
algoritme en de versie (`Taut` kapt het aantal tautomeren af en kent regels). Het is
geen chemische waarheid. Drie eisen maken haar bruikbaar:

1. **Determinisme en versiepin:** zelfde invoer en versie geeft dezelfde sleutel.
2. **Idempotentie:** $\kappa(\mathrm{Taut}(\mathrm{Strip}(x)))=\kappa(x)$. Dit is een
   [V]: te toetsen met een eigenschapstest op willekeurige SMILES-schrijfwijzen.
3. **Representatie-invariantie:** $\kappa(x)$ hangt niet af van hoe $x$ is opgeschreven.

Eis 1 is gemeten voor één onafhankelijke bron: alle 680 antwoordsleutels uit
tanakaai24's set zijn met RDKit 2026.03.3 bit-exact te reproduceren [M: eigen run op
node2, 15-12; set en sleutels van tanakaai24, topic 768115].

### 2.4 Isomeerdruk  [A]

Voor een hypothese $h$ met formule $f$ zij
$$n_{\text{iso}}(h)=\bigl|\{\kappa_{\text{met}}(c):c\in\mathcal C(h),\ \mathrm{formula}(c)=f\}\bigr|,$$
het aantal concurrerende constitutionele isomeren. Het model definieert dit als afgeleide
view `isomer_pressure`. $n_{\text{iso}}$ is de moeilijkheidsmaat waarmee de
nulverwachting (§5.1) en het plafond worden geijkt.

### 2.5 Waarom de peel een filtratie is  [A]

De inverse peel (L0–L7 in het datamodel) levert een dalende keten van poolen
$\mathcal C_0\supseteq\mathcal C_1\supseteq\cdots\supseteq\mathcal C_5$. Met de recall per
laag $r_i=\Pr(k^{*}\in\mathcal C_i\mid k^{*}\in\mathcal C_{i-1})$ geldt
$$\mathrm{MRR}@K\ \le\ \mathrm{hit}@K\ \le\ \Pr(k^{*}\in\mathcal C_5)=\prod_i r_i,$$
omdat $\rho\le1$ en laag L6 alleen de top-$K$ herordent. Het datamodel schrijft per laag
een recallmeting voor (L3 moet exact $r=1$ geven, als controle op het samenvallen). Die
tabel is **nog niet** gemeten voor de eindpijplijnen.

---

## 3. Logisch datamodel

### 3.1 Entiteiten en sleutels  [M]

Zeven relaties, elk met een vermelde sleutel (`key_level`) in het manifest:

| Relatie | Primaire sleutel | Inhoud |
|---|---|---|
| T1 `structures` | (`source_id`,`source_sha256`,`source_row_id`) | structuurregistry; uniek op $\kappa_{\text{rep}}$ in de afgeleide index |
| T2 `spectra` | `spectrum_row_id` | queryzijde: spectrum, adduct, precursor, instrument, collision energy |
| T3 `query_hypotheses` | `hypothesis_id` = sha256(`query_id`,`adduct`,`precursor_mz`) | adducthypothese, neutrale massa |
| T4 `query_candidates` | (`hypothesis_id`,$\kappa_{\text{met}}$) | kandidaatmatrix; kenmerken en scores |
| T5 `labels` | `query_id` | alleen train en dev |
| T6 `predictions` | `rankings`: (`run_id`,`query_id`,`rank`) | uitvoer van een run |
| T7 `manifest` | (`dataset_ref`,`version`,`table`) | herkomst, hashes, softwareversies |

```mermaid
erDiagram
    STRUCTURES ||--o{ QUERY_CANDIDATES : "metric_key"
    SPECTRA }o--|| QUERY_HYPOTHESES : "query_id"
    QUERY_HYPOTHESES ||--o{ QUERY_CANDIDATES : "hypothesis_id"
    QUERY_CANDIDATES ||--o{ RANKINGS : "metric_key"
    LABELS }o--|| SPECTRA : "query_id"
    MANIFEST ||--o{ STRUCTURES : "describes"
```

### 3.2 Functionele afhankelijkheden  [A]

Uit de definities volgt, voor één structuurrij:
$$\kappa_{\text{rep}}\ \to\ \kappa_{\text{str}}\ \to\ \kappa_{14},\qquad \kappa_{\text{rep}}\ \to\ \kappa_{\text{met}},\qquad \kappa_{\text{rep}}\to(\text{formula},\,m),$$
en **niet** omgekeerd: $\kappa_{\text{met}}\not\to\kappa_{\text{rep}}$ (één metriekidentiteit heeft vele
representaties). Dat verklaart de kolom `representation_keys` (lijst) in T4. De
afhankelijkheid $\kappa_{14}\to\kappa_{\text{met}}$ geldt **niet**, en dat is precies de
bron van de aliasfout uit §2.2.

### 3.3 Integriteitsvoorwaarden  [M]

Het datamodel dwingt deze af; hier als formele zinnen.

| # | Voorwaarde |
|---|---|
| C1 | $\forall q:\ 1\le|\ell_q|\le25\ \wedge\ \kappa_{\text{met}}$ verschillend binnen $\ell_q$ (K07 `well_formed`) |
| C2 | Geen pad in de inferentie-afhankelijkheidsgraaf bereikt T5 (labels nooit in inferentie) |
| C3 | DEV en TRAIN zijn disjunct per compound- en aliasgroep |
| C4 | Elke join over twee sleutelniveaus gaat via T1 |
| C5 | Elk adduct staat in de adducttabel, anders een **fout**, nooit een ±proton-terugval |
| C6 | Lineage is monotoon: $\mathrm{tags}(\text{afgeleid})=\bigcup\mathrm{tags}(\text{invoer})$; een finale bevat hoogstens één `B` en één `S`; `R` nooit |
| C7 | Twee machines met dezelfde invoer en code leveren per shard dezelfde sha256 |
| C8 | Massavenster: $|m(c)-M_h|\le\tau M_h$ |

C5 is uit een meting gekomen: twee van de tien test-adducten vielen terug op een
±proton-aanname in de externe bibliotheek, en dat is gecorrigeerd [M: datamodel §3, T3].

**Voorgesteld, nog niet in `casmi-dm/1` [V]:** C9 (licentiemonotonie) en C10 (geen
licentieconflict), uitgewerkt in §4.5.

### 3.4 Hypotheselaag L0  [M]

Met lading $z$ en adductverschuiving $\delta$ geldt
$$M_h=|z|\cdot \mathrm{mz}_{\text{prec}}-\delta(\text{adduct}),$$
met één adducttabel voor de hele pijplijn (tien wedstrijdspellingen):
$\delta([M{+}H]^+)=+1{,}007276$, $[M{+}NH_4]^+$ $+18{,}033823$, $[M{-}H_2O{+}H]^+$ $-17{,}003289$,
$[M{-}2H_2O{+}H]^+$ $-35{,}013854$, $[M{+}Na]^+$ $+22{,}989218$, $[M{+}K]^+$ $+38{,}963158$,
$[M{-}H]^-$ $-1{,}007276$, $[M{-}H_2O{-}H]^-$ $-19{,}017841$, $[M{+}CH_2O_2{-}H]^-$ $+44{,}998201$,
$[M{+}Cl]^-$ $+34{,}969402$ (in Da). De waarden wijken minder dan $3\cdot10^{-6}$ Da af van
herberekening uit atoommassa's.

---

## 4. Fysiek datamodel

### 4.1 De drie gemeten tabellen  [M]

Schema's uitgelezen met pyarrow op node2, 15-12-2026.

| Tabel | Rijen | Kolommen | Rijgroepen | Compressie | Grootte |
|---|---:|---:|---:|---|---:|
| `train.parquet` | 2.539.608 | 18 | 21 | ZSTD | 3.033 MB |
| `test.parquet` (zichtbaar) | 1.213 | 12 | 1 | Snappy | 4,8 MB |
| `extlib_v3.parquet` (eigen) | 294.257 | 19 | 2 | ZSTD | 100,5 MB |

`train` en `test` delen tien kolommen (`ms2_mzs`, `ms2_normalized_intensities`,
`base_peak_intensity`, `adduct`, `ionization_mode`, `instrument_type`, `precursor_mz`,
`collision_energy_ev`, `collision_energy_orig`, `collision_energy_orig_units`). `test`
voegt de twee handles `molecule_id` en `spectrum_id` toe (12 in totaal); `train` heeft die
niet en voegt acht kolommen toe (18 in totaal): `ingest_lib`, `normalized_smiles`,
`inchikey`, `inchikey14`, `molecular_formula`, `adduct_orig`, `precursor_error_ppm`,
`num_peaks`. Types: piekarrays als `list<double>`; in `extlib_v3` als `large_list<float>`
(float32).

### 4.2 Statistiek van `train.parquet`  [M]

| Grootheid | Waarde |
|---|---:|
| spectra | 2.539.608 |
| unieke $\kappa_{14}$ | 275.810 |
| spectra per $\kappa_{14}$ | gemiddeld 9,21; mediaan 6; p90 14; max 1.468 |
| moleculen met één spectrum | 6,2 % |
| pieken per spectrum | gemiddeld 158,2; mediaan 42; p95 628; max 73.318 |
| totaal aantal pieken | $4{,}018\cdot10^{8}$ |
| som van $\min(\text{pieken},100)$ | $1{,}326\cdot10^{8}$ (33,0 % van de piekrecords) |
| instrument | timsTOF 1.154.969 (45,5 %), Orbitrap 745.562, QTOF 125.936, LC-ESI-QTOF 104.482, ESI-QFT 77.342 |
| polariteit | positief 1.899.640 (74,8 %), negatief 639.968 |
| gecomprimeerd | 7,55 B per piek (ruw 16 B als twee float64) |

**Waarnemingen.**

- De piekverdeling is zwaar-staartig (gemiddelde 158 tegen mediaan 42): een harde afkap
  op een vast aantal pieken is een modelkeuze met een kostprijs, geen formaliteit. Een
  afkap op 100 behoudt een derde van de piekrecords; het intensiteitsaandeel dat dat
  vertegenwoordigt is **niet** gemeten.
- De tabel is gedenormaliseerd: structuurkolommen staan op elke spectrumrij, gemiddeld
  9,21 keer per structuur. `casmi-dm/1` splitst dat in T1 (per structuur) en T2 (per
  spectrum).
- **Instrumentvocabulaire is niet gecontroleerd**: `QTOF` naast `LC-ESI-QTOF` in train;
  `unknown` (406) naast `Unknown` (10) in tanakaai24's set [M: eigen uitlezing]. Zonder
  gecontroleerde klassen is "instrument" geen betrouwbare kenmerk.
- Het patroon **genormaliseerd naast origineel** komt al voor (`adduct`/`adduct_orig`,
  `collision_energy_ev`/`collision_energy_orig`/`_units`). Dit wordt een regel (§7.4).

### 4.3 Precisie van de piekpositie  [A]

float32 heeft een relatieve precisie van $2^{-24}\approx0{,}060$ ppm (afrondingsfout
hoogstens de helft: $0{,}030$ ppm). Bij massatoleranties van 5–10 ppm is dat verwaarloosbaar:
de float32-opslag in `extlib_v3` verliest geen informatie die de maat gebruikt.

### 4.4 Indexgrootte en venster  [A]

Voor een kandidaatindex van $N=90{,}4\cdot10^{6}$ structuren (de schaal van Ali en Elias,
104e plaats [B: aliozanmemetoglu, topic 768094]):

| Onderdeel | Grootte |
|---|---:|
| sleutels (14 B $\kappa_{\text{met}}$ + 8 B massa + 32 B $\kappa_{\text{rep}}$) | 4,9 GB |
| structuurembeddings fp16, $d=256$ | 46,3 GB |
| idem, $d=512$ | 92,6 GB |
| idem, $d=1024$ | 185,1 GB |

Het vooraf berekenen van embeddings voor de héle index (laag L4) is dus bij $d\ge256$
groter dan de beschikbare schijf op node2 (12 GB vrij op 15-12). Het is alleen
haalbaar voor een voorgeselecteerd massavenster. Een binaire zoekactie op de gesorteerde
massakolom kost $\log_2 N=26{,}4$ vergelijkingen. Bij **aanname van een uniforme
massadichtheid** over 140–1300 Da bevat een venster van $\pm10$ ppm rond 350 Da
ongeveer 546 kandidaten (273 bij $\pm5$ ppm; 1.247 rond 800 Da bij $\pm10$ ppm). De
werkelijke dichtheid is niet uniform; dit is een grootteorde, geen meting.

### 4.5 Herkomst en licentie als eerste-klas gegevens  [M/B/V]

**De bepalende vondst [M, primaire bron].** De wedstrijddata zijn niet vrij
commercieel te gebruiken. De Kaggle-datapagina vermeldt voor de drie bestanden (3,04 GB)
*"Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)"*, en de regels (§4a) zeggen
dat de data alleen mogen worden gebruikt *"for non-commercial purposes only, including for
participating in the Competition and on Kaggle.com forums, and for academic research and
education"*. §4b (Data Security) verbiedt doorgeven aan niet-deelnemers. Beide pagina's
zijn op 15-12 uitgelezen. japanopendatalab (119e) komt onafhankelijk tot dezelfde lezing
[B: topic 768230].

**Gevolg onder de voorzichtige lezing [A].** Trainen is een vorm van gebruik. Een model
dat op `train.parquet` is getraind valt dan onder de niet-commerciële beperking, ongeacht
de licentie die op de gewichten of de code wordt gezet. Dit is een lezing van de tekst,
**geen juridisch advies**; of getrainde gewichten als afgeleid werk gelden is hier niet
beoordeeld. Wel is zichtbaar dat de regels voor winnaars (§5) een open-sourcelicentie op
*code en modellen die daarvan afhangen* eisen, en dat die eis de data-beperking van §4a
niet opheft.

**Een licentievector [V].** Voor de Creative-Commons-familie volstaat
$v=(\mathrm{sa},\mathrm{nc})\in\{0,1\}^2$ (alle licenties behalve CC0 en publiek domein eisen
bronvermelding, dus die as is constant). Voor een bewerking $A$ uit invoeren $I$:
$$v(A)=\bigvee_{i\in I}v(i)\quad(\text{componentsgewijs}),\qquad
\text{conflict}\iff\exists\,i,j\in I:\ \mathrm{sa}(i)=1\ \wedge\ \mathrm{nc}(j)=1.$$
Commercieel gebruik is alleen mogelijk als $\mathrm{nc}(A)=0$ en er geen conflict is
(BY-SA vraagt dezelfde licentie voor bewerkingen en staat commercieel gebruik toe; BY-NC
verbiedt dat; beide tegelijk zijn dus niet te vervullen). Dit is een vereenvoudiging:
versiecompatibiliteit en het verschil tussen *verzamelwerk* en *bewerking* zijn weggelaten.
Zij vormt wel de basis voor C9 ($\mathrm{nc}$ en $\mathrm{sa}$ zijn monotoon over de
afhankelijkheidsgraaf) en C10 (geen conflict binnen één bewerkt artefact).

| Bron | Licentie | $(\mathrm{sa},\mathrm{nc})$ | Commercieel |
|---|---|---|---|
| Wedstrijddata (train, test) | CC BY-NC 4.0 + Data Security | $(0,1)$ | **nee**, en niet doorgeven |
| wuliaokaola, modelassets (4 gecontroleerd) | CC BY-NC 4.0 | $(0,1)$ | **nee** |
| MassBank 2026.11 | CC BY, CC BY-SA of CC0 per record | $(0\text{ of }1,\,0)$ | ja; SA bij bewerking |
| GNPS multiplex; MSnLib | CC0; CC BY 4.0 | $(0,0)$ | ja |
| kadirov0, gewichten | CC0-1.0 **verklaard** | $(0,0)$ verklaard | **onbekend** |

De laatste rij is een waarschuwing: een verklaarde CC0 op gewichten zegt niets over de
licentie van de data waarmee ze zijn afgestemd. Het label zegt *domain-adapted* op
timsTOF-spectra; de enige bron daarvoor die wij kennen is de wedstrijddata. Dit is niet
gecontroleerd.

**Wat ontbrak bij ons [M].** `source_registry.json` (49 bronnen) kent per bron
`dependencies`, `evidence` en `nist_status`, maar **geen gestructureerd licentieveld**;
licenties staan alleen in vrije tekst. T1 van `casmi-dm/1` heeft `source_id` en
`source_sha256` maar geen licentiekolom. Een licentiepoort laat zich zo niet
machinaal afdwingen.

**Wat japanopendatalab doet [B].** Licentie per rij (SPDX), mechanische poorten en een
`THIRD_PARTY_NOTICES.md`. Hun audit liep van 9.572.454 ruwe records naar 6.346.194; 112.767
niet-commerciële en 2.916.946 uitgesloten corpusrecords zijn in quarantaine gezet. De
vermelde posten tellen op tot 9.375.907; **196.547 records (2,05 %) worden in de post niet
gespecificeerd**. Zij publiceerden twee datasets (Hugging Face, tag `cc-by-4.0`):

| Laag | Inhoud | Schaal | Licenties |
|---|---|---|---|
| 1, chemische catalogus | structuren | 4.160.142 structuren; 4.686.070 herkomstrijen uit 9 bronnen | CC BY 4.0: 2.774.835; publiek domein: 1.867.341; CC0: 43.894 |
| 2, witte MS/MS-spectra | MSnLib, GNPS, MassBank 2026.11 | 811.943 spectra; 139.194 sleutels (volgens hen) | CC BY 4.0: 444.127; CC0: 367.816 |

**Wat ik heb geverifieerd [M].** Via de datasets-server van Hugging Face (geen download):
4.686.070 herkomstrijen, 4.160.142 structuren en 811.943 spectra kloppen exact; de licentietag
is `cc-by-4.0`; `SHA256SUMS.txt` en `THIRD_PARTY_NOTICES.md` bestaan. **Niet
geverifieerd:** het aantal sleutels (139.194) en formules (653.788), de tellingen per
licentie, de uitgesloten ShareAlike-rijen en de poortwaarden. Hun laag 2 laat de
CC BY-SA-records van MassBank bewust weg; onze `extlib_v3` behoudt ze (CC BY-SA 4.0), met
ShareAlike-verplichtingen bij bewerking als gevolg ($\mathrm{sa}=1$).

**Voorstel P5 voor `casmi-dm/2` [V].** Kolommen `licence_spdx`, `nc` en `sa` op T1 en T2;
in het manifest een `licence_closure` ($=\bigvee$ over de invoeren); en een poort
$G(A)=\neg(\mathrm{nc}(A)\wedge\text{commercieel doel})\wedge\neg\text{conflict}$ als
automatische manifesttoets.

**Drie routes naar een commerciële CASPER [A].** (R1) Toestemming van de sponsor voor de
wedstrijddata. (R2) Alleen trainen op CC0- en CC BY-bronnen: de witte spectra van
japanopendatalab zijn 32,0 % van het aantal spectra in `train.parquet` (811.943 tegen
2.539.608). (R3) CASPER onderzoeksmatig houden. Deze keuze is aan de eigenaar en aan een
jurist; de paper beveelt er geen aan.

---

### 4.6 Numerieke representatie van massa: float64 alleen waar het telt  [M/A/V]

**Randvoorwaarde [M, code].** De canonieke encoder van knitweb weigert floats
(`knitweb/core/canonical.py`, `CanonicalError: floats are forbidden in canonical encoding`),
en het ChemField-schema schrijft voor dat massa's als geheel getal of vaste komma worden opgeslagen.
"float64 in een ondertekend record" bestaat dus niet. De canonieke vorm is een geheel getal;
float64 is een **rekentype**, afgeleid op het moment van gebruik.

**Raster [M, rekenwerk].** Met pico-Da ($10^{-12}$ Da) als eenheid is 1159 Da gelijk aan
$1{,}159\cdot10^{15} < 2^{53}$ (7,8× marge), dus elke rasterwaarde is ook exact als float64; nano-Da heeft 7771×
marge. Het onbewerkte AME2020-bestand geeft atoommassa's in micro-u met 5 of 6 decimalen (dus
tot $10^{-12}$ u), zodat pico-Da de tabel zonder verlies bewaart; nano-Da rondt per atoom
tot $5\cdot10^{-10}$ Da af (bij H $1{,}0\cdot10^{-10}$ Da). **De versie telt**: dat bestand geeft
H-1 als 1,007825031898 u, terwijl de oudere waarde die ik uit mijn hoofd kende
(1,00782503223 u) $3{,}3\cdot10^{-10}$ u afwijkt; een tabel zonder vastgepinde sha256 is dus niet
reproduceerbaar op het niveau dat de gehele-getalsbank belooft. De bank is gebouwd in
`ChemField/mbank` (privé), met de bronsha256 en 36 tests [M]. **Gehele som is associatief**:
de formulemassa $M=\sum_e n_e\,m_e$ is dan onafhankelijk van de sommatievolgorde, wat
bij float64 niet geldt (verschillen in de laatste bits, dus verschillende "ties").

**Wat float32 niet kan [M, rekenwerk; `repro/massgrid_check.py`].**
Halve ulp: 0,049 / 0,030 / 0,053 ppm bij 157 / 500 / 1159 Da. In één bin van 1 Da bij 500 Da
liggen 86.669 verschillende CHNOPS-combinaties (**bovengrens**: geen valentie- of ringregel,
tellingen begrensd op C≤41, N≤12, O≤16, P≤4, S≤5). **93,4 %** van de aangrenzende paren ligt
dichter bij elkaar dan één float32-ulp (0,061 ppm); de kleinste gap is 0,0012 ppm. Float32
kan buurformules dus niet betrouwbaar ordenen; float64 of een geheel raster wel.

**Wat het voor de voorspelling betekent [A, nog niet gemeten].** Een venster van $\pm10$ ppm
bevat in die bin $\approx$ 870 ongefilterde formules; de meetruis van het instrument is groter dan 0,06 ppm
(**te meten**: de SD van `precursor_error_ppm` in `train.parquet`). Daarmee onderscheidt massa
alleen nooit twee buurformules, ongeacht float32 of float64. Isomeren (88,8 % van het gemeten
tekort op de U-moleculen, zelfde formule) hebben dezelfde massa en vallen buiten bereik. Float64
levert daarom **determinisme van tiebreaks en foutloze accumulatie** (neutrale massa uit m/z,
adductcorrecties, massadefect, sommen over fragmenten), geen extra onderscheidend vermogen.
Dit sluit aan bij de vbank-meting (float32 gaf 0 andere top-25 lijsten, [M]).

**Poort [V].** float64 of het gehele raster wordt alleen ingezet waar een meting laat zien dat
het een top-25 lijst of een tiebreak verandert. Voorstel voor die meting op echte kandidaatlijsten
(node2, nog niet uitgevoerd): (i) aantal kandidaatparen met verschillende formule en
$|\Delta\mathrm{ppm}|$ onder de float32-resolutie; (ii) aantal lijsten waarvan de top-25 verandert
als de tiebreak van float32 naar het gehele raster gaat; (iii) de SD van de precursorfout.
Tot dan is de float64-eis een **voorstel [V]**.

## 5. Statistiek van de evaluatie

### 5.1 Nulverwachting  [A]

Rangschikt men de $n$ sleutels van een pool uniform willekeurig en is de waarheid aanwezig,
dan is
$$\mathbb E[\rho]=\frac1n\sum_{r=1}^{n}\frac1r=\frac{H_n}{n}.$$
Dit is de MRR van de *nulrangschikker* en geen universele drempel:

| $n$ | 10 | 25 | 50 | 250 |
|---|---:|---:|---:|---:|
| $H_n/n$ | 0,2929 | 0,1526 | 0,0900 | 0,0244 |

Algemener: is de posterior uniform over $n_{\text{eff}}=\exp H(p(\cdot\mid y))$ sleutels,
dan is de verwachte MRR $H_{n_{\text{eff}}}/n_{\text{eff}}$. Een vaste drempel van 0,100 is
dus alleen juist voor $n\approx43$ ($H_{43}/43=0{,}1012$, $H_{44}/44=0{,}0994$).

### 5.2 Eindige waarden  [A]

$\rho\in\{1,\tfrac12,\tfrac13,\dots,\tfrac1{25},0\}$. Per molecuul is de waarde dus
*discreet* en er bestaat **geen** molecuul met $\rho\in(\tfrac12,1)$: elke $\rho>\tfrac12$
is gelijk aan 1. Een histogramklasse over $(0{,}5;\,1)$ moet structureel leeg zijn; dat
is een gratis sluitingscontrole op een tabel.

### 5.3 Schatter en standaardfout  [M/A]

Met $s$ de standaardafwijking van $\rho$ over moleculen is $\mathrm{SE}(\widehat{\mathrm{MRR}})=s/\sqrt n$.
Uit tanakaai24's 790 moleculen en 16 varianten volgt $s\in[0{,}407;\,0{,}437]$,
gemiddeld $0{,}424$ [M: eigen berekening uit hun `ranks.csv`; niet-timsTOF, dus een
benadering voor de test].

| $n$ | 124 (publiek) | 276 (privé) | 400 | 680 | 790 |
|---|---:|---:|---:|---:|---:|
| $\mathrm{SE}$ | 0,0381 | 0,0255 | 0,0212 | 0,0163 | 0,0151 |

Dit sluit aan bij de schatting van chronoscop (18e) van ongeveer 0,04 op 124 moleculen
[B: chronoscop, topic 768144], onafhankelijk verkregen.

De splitsing zelf is bevestigd door een derde: 400 testmoleculen met 1.213 spectra, ongeveer
31 % publiek en 69 % privé [B: japanopendatalab, topic 768230]. Dat komt overeen met 124 en
276 moleculen en met het zichtbare `test.parquet` (1.213 spectra, 400 moleculen) [M].

### 5.4 Gepaarde verschillen en kleinste detecteerbare effect  [M/A]

Twee varianten op dezelfde moleculen zijn gecorreleerd; het verschil heeft een kleinere
spreiding. Uit hun zeven gedocumenteerde stappen is gemiddeld $\mathrm{SD}_d=0{,}111$
(bereik $0{,}072$–$0{,}144$). Het kleinste verschil dat met 80 % kracht en tweezijdig
$\alpha=0{,}05$ detecteerbaar is:
$$\mathrm{MDD}=(1{,}96+0{,}84)\,\frac{\mathrm{SD}_d}{\sqrt n}.$$

| $n$ | 124 | 276 | 680 | 790 |
|---|---:|---:|---:|---:|
| MDD | 0,0280 | 0,0188 | 0,0120 | 0,0111 |

**Gevolg voor ons, onder een aanname.** Onze vijf dj_slag-eindinzendingen hebben
privé-scores van 0,329 tot 0,340: een spreiding van 0,011, kleiner dan de MDD van 0,0188
op 276 privé-moleculen. Dat geldt **alleen als** de gepaarde spreiding van onze paren
vergelijkbaar is met de 0,111 van tanakaai24's stappen. Dat is niet gemeten: de
rangen per privé-molecuul van onze inzendingen zijn niet beschikbaar. Voor bijna
identieke varianten, die maar op enkele moleculen verschillen, kan $\mathrm{SD}_d$ veel
kleiner zijn en de MDD ook. Wat vaststaat: de spreiding van 0,011 is niet groter dan
tweemaal de ruis van één score ($2\times0{,}0255$), dus de volgorde is **niet zonder
gepaarde gegevens te beoordelen**.

### 5.5 Selectie op de publieke ranglijst: de vloek van de winnaar  [A]

Zij $\hat\theta_k=\theta_k+\varepsilon_k$, $\varepsilon_k\sim\mathcal N(0,\sigma_p^2)$, de publieke
score van inzending $k$ met werkelijke kwaliteit $\theta_k$. Wie de beste van $K$ kiest,
krijgt een verwachte opwaartse bias
$$B(K)=\sigma_p\,\mathbb E[Z_{(K)}],\qquad Z_{(K)}=\max_{k\le K}Z_k,\ Z_k\sim\mathcal N(0,1).$$
Numerieke integratie met $\sigma_p=0{,}0381$:

| $K$ | 7 | 16 | 101 | 1.000 | 262.000 |
|---|---:|---:|---:|---:|---:|
| $\mathbb E[Z_{(K)}]$ | 1,352 | 1,766 | 2,511 | 3,241 | 4,590 |
| $B(K)$ | +0,052 | +0,067 | +0,096 | +0,124 | +0,175 |

**Lezing, met voorbehoud.** Onze eigen 101 inzendingen kunnen, bij gelijke kwaliteit en
onafhankelijke ruis, ongeveer $+0{,}10$ winst door selectie vertonen; correlatie tussen
inzendingen verkleint dat, dus het is een bovengrens onder die aanname. Voor
een stack die door een hele gemeenschap op de publieke ranglijst is bijgeslepen is de
relevante $K$ van de orde van het totaal aantal inzendingen (meer dan 262.000 volgens
wuliaokaola [B: topic 768161]). De bias $+0{,}175$ ligt dichtbij het waargenomen verschil
van **0,167** tussen publiek 0,531 en privé 0,364 voor onze reproductie van die stack
[M: Kaggle-uitlezing 15-12]. Dit is een **overeenstemming in grootteorde, geen toets**: de
aanname van onafhankelijke, even goede inzendingen is onhoudbaar, en het privé-verschil
bevat ook verdelingsverschuiving. Het laat wel zien dat de waargenomen val wiskundig
niet verbazingwekkend is.

**Vier onafhankelijke teams, dezelfde val.** Inzendingen die zijn afgeleid van de publieke
0,53-stack:

| Bron | Publiek | Privé | Gap |
|---|---:|---:|---:|
| japanopendatalab, 119e [B: 768230] | 0,535 | 0,399 | 0,136 |
| wuliaokaola, beste fusie [B: 768161] | 0,569 | 0,427 | 0,142 |
| tanakaai24, variant J en A [M: `methods.csv`] | 0,540 | 0,386 en 0,394 | 0,154 en 0,146 |
| dit team, TB531 [M] | 0,531 | 0,364 | 0,167 |

Gemiddeld 0,149 over de vier teams (bereik 0,136–0,167), binnen het modelbereik
$+0{,}124$ ($K=1.000$) tot $+0{,}175$ ($K=262.000$). Voorbehouden: de gaps bevatten ook
niet-selectieve verschuiving; de vier inzendingen delen één stack en zijn dus geen
onafhankelijke trekkingen; en de modelinput $\sigma_p$ komt uit een niet-timsTOF set.
De overeenstemming is dus een consistentiecontrole, geen bevestiging van het model.
japanopendatalab meldt bovendien, zonder getallen, dat een strikt herkomstgefilterde
variant hun hoogste-publieke gemengde variant privé versloeg [B: 768230]; dat is een vijfde
waarneming van hetzelfde patroon, maar niet gekwantificeerd.

**Een team met eigen validatie: een kleinere en gelijkmatigere val.** Het 4e-plaatsteam
publiceert negen volledige configuraties met publiek en privé [B: writeup
`casmi-2026-4th-place-solution`, tabel in hun §7]. Hun gaps (publiek min privé) liggen tussen
0,040 en 0,061 (gemiddeld 0,049), tegen 0,136–0,167 voor de vier inzendingen uit de
publieke 0,53-stack hierboven. Hun gekozen configuratie ging van 0,526 naar 0,465 (privé
vierde van negen), hun conservatieve blend van 0,524 naar 0,476. Over alle negen is
$\rho_s=0.72$ (exacte permutatietoets, $p=0.034$), maar die waarde komt uit de twee
grof mislukte configuraties (publiek ≈ 0,44, privé ≈ 0,40). Over de zeven overige is
$\rho_s=0.40$ ($p=0.38$, n=7 vraagt $\rho_s\ge0{,}786$): **binnen de dichte top
voorspelt de publieke score de privé-volgorde niet**, wat de eerdere bevinding van tanakaai24
bevestigt maar niet versterkt (zelfde soort gegevens, kleine $n$). chronoscop (18e) laat hetzelfde zien: final A 0,438 → 0,409 (gap 0,029) en final B 0,443 → 0,438
(gap 0,005) [B: writeup 18e plaats, §8]. Beide teams selecteerden op een eigen,
vooraf vastgelegde lokale CV en gebruikten de publieke score alleen als veto (zie §9.3). Het verschil in gap
tussen deze teams en de stack-inzendingen is een **waarneming, geen bewijs**: de
scoreniveaus en de pijplijnen verschillen en $n$ is klein. Het past wel bij de hypothese dat
selectie op de publieke 0,53-stack winst koopt die niet overdraagt. [Gaps en exacte
permutatietoets: `repro/technische_getallen.py`, onderdeel (13); invoer is de tabel uit hun §7.]

### 5.6 Rangcorrelatie tussen lokaal, publiek en privé  [A]

De exacte permutatieverdeling van Spearman's $\rho$ (geen gelijke rangen) geeft de
kritieke waarden voor tweezijdig $\alpha=0{,}05$:

| $n$ | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|
| $\lvert\rho\rvert\ge$ | 1,000 | 0,886 | 0,786 | 0,738 |
| exacte $p$ | 0,0167 | 0,0333 | 0,0480 | 0,0458 |

Met vijf varianten is alleen een perfecte rangschikking significant. De twee
kwantitatieve waarnemingen:

| Bron | $n$ | lokaal↔privé | publiek↔privé | Statistiek en status |
|---|---:|---:|---:|---|
| tanakaai24 (63e) | 16 | $+0{,}962$ | $-0{,}572$ | Spearman; [M] nagerekend uit hun tabellen; lokaal↔publiek $-0{,}494$ |
| dit team, set V | 5 | $+0{,}944$ | $-0{,}36$ | **Pearson** $r$; [M] eigen; zie hieronder |

Voor Pearson met $n=5$ (df $=3$) is $|r|\ge0{,}878$ de kritieke waarde en geeft
$r=0{,}944$ een tweezijdige $p\approx0{,}016$. Dat is een andere statistiek dan Spearman
hierboven; de twee rijen zijn dus niet direct vergelijkbaar. De vijf punten zijn
varianten van één lijn, dus de $p$-waarde veronderstelt onafhankelijkheid die er niet
is. Hetzelfde geldt voor tanakaai24's zestien: een naïeve $p$-waarde is te optimistisch.

---

## 6. Rangschikkingstheorie: vergrendelingen en marges

### 6.1 Stelling 2: gevoeligheid per positie  [A]

*Staan de sleutels $a$ en $b$ op de buurposities $r$ en $r+1$, dan is het verschil in
verwachte reward tussen de ordening $(a,b)$ en $(b,a)$ gelijk aan*
$$\Delta_r=\frac{p_a-p_b}{r(r+1)}.$$

*Bewijs.* $(p_a/r+p_b/(r+1))-(p_b/r+p_a/(r+1))=(p_a-p_b)\bigl(\tfrac1r-\tfrac1{r+1}\bigr)$. $\square$

Het gewicht $1/(r(r+1))$ is $0{,}5$ op $r=1$, $0{,}167$ op $r=2$, $0{,}033$ op $r=5$ en
$0{,}0017$ op $r=24$. **Een verwisseling aan de top (rang 1 en 2) weegt dus drie keer zoveel als
op rang 2 en 3, en vijftien keer zoveel als op rang 5 en 6.** Dat verklaart waarom
"swap"- en "lock"-technieken zich op rang 1 richten, en waarom zij zo gevoelig zijn voor
ruis in $\hat p$.

Voor de publieke maat: één molecuul dat van mis naar rang 1 gaat verandert de score met
$1/124=0{,}00806$; van rang 2 naar 1 met $0{,}00403$.

### 6.2 Stelling 3: een marge is krimp (empirische Bayes)  [A]

Zij $a$ de zittende op rang 1 en $b$ een uitdager. Zij $d=p_b-p_a$ het werkelijke
voordeel van de uitdager, geschat door $\hat d=d+\eta$, $\eta\sim\mathcal N(0,\sigma^2)$, met
prior $d\sim\mathcal N(\mu,\tau^2)$ en $\mu<0$ (de zittende is gemiddeld beter). Een regel
*"wissel als $\hat d>\delta$"* heeft verwachte winst
$$G(\delta)=\tfrac12\,\mathbb E\!\bigl[d\cdot\mathbf 1\{\hat d>\delta\}\bigr].$$
Omdat $\mathbb E[d\mid\hat d]=\mu+\lambda(\hat d-\mu)$ met $\lambda=\tau^2/(\tau^2+\sigma^2)$, is
$G'(\delta)\propto-\mathbb E[d\mid\hat d=\delta]\,f(\delta)$, dus $G$ is maximaal bij
$$\delta^{*}=|\mu|\,\frac{\sigma^2}{\tau^2}.$$

**Betekenis.** (i) Een vaste marge $\delta>0$ is *rationeel* wanneer de zittende gemiddeld
beter is en de schatter ruis bevat: de optimale marge groeit met de ruis $\sigma^2$ en
krimpt met de spreiding $\tau^2$ van de werkelijke voordelen. (ii) Een volledige
vergrendeling ($\delta=\infty$) is optimaal alleen als $\lambda\to0$. (iii) De marge is
een **geschatte** grootheid: $\mu,\tau^2,\sigma^2$ moeten uit data komen. Afstellen op
124 publieke moleculen (SE 0,038 tegenover effecten van 0,003–0,01) kan dat niet, en wie
veel marges probeert, betaalt de vloek van §5.5.

**Een correctie op ons eigen verhaal.** In `00_OPZET.md` stond dat de zes technieken
die de winnaar wegliet "publieke score kopen door de trainingsverdeling te exploiteren".
Dat is **onze interpretatie**, niet wat de winnaar schrijft. Hij noemt de technieken als
weggelaten en beschrijft het stapelen van honderden marginale wijzigingen, geselecteerd
op publieke score, als zijn vermoeden over de concurrentie [B: MarvinTMB, topic 768119]. De
wiskunde hierboven onderbouwt een *voorzichtiger* uitspraak: vergrendelingen en marges zijn
niet fout, maar hun parameters zijn niet te schatten uit een publieke set van 124
moleculen.

### 6.3 De placebotoets  [B/A]

chronoscop (18e) gebruikt *shuffled-spectra placebos* als vast onderdeel van de
validatie [B: topic 768144]. Formeel: onder $H_0$ (spectra willekeurig aan moleculen
toegewezen) is $\mathbb E[\rho]=\overline{H_n/n}$ gemiddeld over de poolgroottes. Een
model met $\widehat{\mathrm{MRR}}-\mu_0\gg\mathrm{SE}_0$ heeft echt signaal. Een model dat
na permutatie nog ver boven $\mu_0$ scoort, leest iets anders dan de spectra (prior,
populariteit, bibliotheeklidmaatschap).

---

### 6.4 Gepoorte rangschikking en variantiebehoudende herweging  [B/A]

Het 4e-plaatsteam rangschikt twee soorten kandidaten samen: databasekandidaten (D) en alleen
gegenereerde (G) [B: writeup 4e plaats, §3 en §5]. Elke ranker heeft twee koppen met kansen
$p_D$ en $p_G$ en een poort $g\in(0,1)$ die uit de oorspronkelijke lijst wordt geleerd:
$$s(c)=g\,p_D(c)+(1-g)\,p_G(c).$$
Een alleen-gegenereerde kandidaat krijgt $p_D=0$ en dus alleen de term $(1-g)p_G$. Een hoge $g$
beschermt een sterke databasetreffer tegen verdunning.

**Herweging.** Zij $x=\log p$ de logits van de bijgewerkte kandidaten, $z$ de geklemde
standaardscore van de herranker en $a=w\,\mathrm{clip}(\mathrm{sd}(x),1,4)$:
$$u=x+a\,z,\qquad v=\bar x+(u-\bar u)\,\frac{\mathrm{sd}(x)}{\mathrm{sd}(u)},\qquad
p'=P\cdot\mathrm{softmax}(v),\quad P=\sum p.$$

**Lemma [A].** (i) $\bar v=\bar x$ en $\mathrm{sd}(v)=\mathrm{sd}(x)$; (ii) $v$ is een stijgende
affiene functie van $u$, dus de volgorde binnen de kop is die van $x+az$; (iii) $\sum p'=P$.
*Bewijs.* (i) en (iii) volgen uit de constructie; (ii) uit $\mathrm{sd}(x)/\mathrm{sd}(u)>0$. $\square$
De herranker bepaalt dus **wie leidt binnen een kop**; hoe scherp die kop is (spreiding van de
logits) en hoeveel massa hij heeft, blijven zoals Stage 1 ze gaf, zodat $g$ zijn betekenis houdt.
Entropie blijft niet exact behouden (die hangt van de vorm af): alleen gemiddelde, SD en
totaalmassa.

**Hun rekenvoorbeeld, herrekend [M, rekenwerk].** Kop D met $p_A=0{,}6$, $p_B=0{,}4$, kop G met
$p_C=1$, $g=0{,}60$: $s=(0{,}360;\,0{,}240;\,0{,}400)$. SD van de D-logits is $0{,}2027$ ($\ln 1{,}5/2$). Een
herranker die $z=(-1,+1)$ geeft met $a\approx0{,}79$ brengt SD op $0{,}997$, $p_B=0{,}880$ en
$s_B=0{,}528>s_C$. Na herstel is $p_B=0{,}6$, $s_B=0{,}360<s_C=0{,}400$: B voorbij A, niet voorbij C. Dat
$a\approx0{,}79$ volgt uit hun getal $0{,}997$ en past bij geen van hun genoemde gewichten (0,15; 1,20; 2,00):
het voorbeeld is dus illustratief.

**Veiligheidsmarge op rang 1 [B/A].** Leidt een niet-databasekandidaat, dan verdubbelen zij de
database-odds in elke poort ($g=0{,}60\to0{,}75$, een verschuiving van $\ln2$) en promoveren de
databasekandidaat als die dan leidt. Stelling 2 geeft de reden: een ruil op rang 1–2 weegt
$1/2$, op rang 2–3 slechts $1/6$, dus **drie keer zo zwaar**; een marge hoort waar de kosten het
grootst zijn. Stelling 3 zegt ook dat de grootte van die marge geschat hoort te worden
($\delta^*=|\mu|\sigma^2/\tau^2$); $\ln 2$ is hier een vaste keuze, geen schatting.

**De les over gesimuleerde nieuwheid [A].** Bij twee bronnen is
$$\mathrm{MRR}=a_D\,E_D+a_G\,E_G,$$
met $a_D$ ($a_G$) het aandeel moleculen dat alleen via D (G) wordt gevonden en $E$ de
voorwaardelijke gemiddelde reciproke rang. Een verschuiving van de poort naar G verhoogt
$E_G$ en verlaagt $E_D$. Hun test hield alleen moleculen over waarvoor de generator het
antwoord had gevonden en haalde de databasecredit weg, dus $a_D=0$ en
$\Delta\mathrm{MRR}=a_G\Delta E_G>0$ **voor elke verschuiving naar G**: de test kan niet anders
dan die verschuivingen belonen. Zo kwam shift 30 lokaal op 0,670 en privé op 0,397, terwijl de
50 % rangmix lokaal 0,127 en privé 0,464 haalde [B: hun §7]. Voorschrift voor ons: poortwijzigingen
beoordelen op de **volledige** replaylijst en per bron $a_D$, $a_G$, $E_D$ en $E_G$ rapporteren.

### 6.5 Wat 0,80 vraagt: ontleding van de MRR  [A]

Laat $R$ de recall@25 zijn en $\bar E=\mathbb E[1/r\mid\text{gevonden}]$. Dan is
$\mathrm{MRR@25}=R\cdot\bar E$ en voor 0,80 geldt $R\ge0{,}80$ (want $\bar E\le1$) en $\bar E\ge0{,}80/R$.

| $R$ | 0,85 | 0,90 | 0,95 | 1,00 |
|---|---:|---:|---:|---:|
| vereist $\bar E$ | 0,941 | 0,889 | 0,842 | 0,800 |
| minimaal aandeel op rang 1, als de rest op rang 2 zit ($p_1\ge2\bar E-1$) | 0,882 | 0,778 | 0,684 | 0,600 |

De onderste rij is een **ondergrens** (best case: alles buiten rang 1 staat op rang 2); realistisch
ligt $p_1$ hoger. Ter vergelijking: de winnaar haalde privé 0,509 en het 4e-plaatsteam 0,465–0,476
[B]; 0,80 is $+0{,}29$ (57 % relatief) boven de winnaar. **Dit document beweert niet dat 0,80
haalbaar is.** De privé-recall per klasse is alleen bij de organisator bekend, dus we kunnen niet
zeggen of $R$ of $\bar E$ de beperking is. Op de U-moleculen mat ons team dat 88,8 % van het
tekort isomeren met dezelfde formule zijn [M, intern], wat naar $\bar E$ wijst; of dat op de
private set ook geldt is niet gemeten.

**De bouwstenen uit de bekende oplossingen, geordend naar waar ze in $R\cdot\bar E$ ingrijpen [B/V]:**

| Bouwsteen | Bron | Grijpt in op |
|---|---|---|
| meerdere kandidaatbronnen (database, bibliotheken, generator) in één lijst | 4e plaats | $R$ |
| leren hoeveel elke bron gewicht krijgt (poort) | 4e plaats; ianchute | $R$ en $\bar E$ |
| herrangschikken van isomeren in twee richtingen (P2S en S2P) | 4e plaats; chronoscop | $\bar E$ |
| variantiebehoudende herweging, marge op rang 1 | 4e plaats | $\bar E$, zonder poortverlies |
| balans over klassen in de CV, lekvrije folds | 4e plaats; tanakaai24; bamps53 | selectie (vermindert de val) |
| zes technieken weglaten die publiek lijken te helpen | 1e plaats | selectie |
| licentiepoort per rij | japanopendatalab | voorwaarde voor commercieel gebruik |

Wat ontbreekt is een meting van hoeveel elke bouwsteen oplevert **in dezelfde pijplijn**; de
bronnen leveren dat alleen als verschillen tussen volledige configuraties (hun §7: $\pm0{,}01$,
binnen de ruis van §5.4). De route naar 0,80 is daarom eerst een **ablatieprogramma** (één
verandering tegelijk, gepaarde verschillen, MDD 0,0188 op 276 privémoleculen), niet een stapeling.

## 7. Multi-evidentie en generalisatie naar andere technieken

### 7.1 Eén formeel kader  [A]

Voor techniek $\tau$ zij $F_\tau:\Omega_\tau\to\mathcal Y_\tau$ het voorwaartse model en
$L_\tau(y_\tau\mid c)$ de aannemelijkheid. Onder **voorwaardelijke onafhankelijkheid van de
technieken gegeven de stof** is de posterior van de combinatie
$$\log p(c\mid y_1,\dots,y_M)=\log\pi(c)+\sum_{m=1}^{M}\log L_m(y_m\mid c)+\text{const}.$$
De informatiewinst van een extra techniek is, door de kettingregel,
$$I(C;Y_1,Y_2)=I(C;Y_1)+I(C;Y_2\mid Y_1)\ \ge\ I(C;Y_1),$$
met gelijkheid precies als $Y_2$ niets toevoegt gegeven $Y_1$. De onafhankelijkheidsaanname
is **onjuist** wanneer technieken dezelfde matrix of monstervoorbereiding
delen (matrixeffecten gaan in beide mee). Dan moet de fusie een geleerde afhankelijkheid
bevatten, bijvoorbeeld een koppelfunctie, en de som boven is een bovengrens op de
winst.

### 7.2 Per techniek  [A]

| Techniek | Meetmodel | Kandidaatruimte | Identiteitssleutel (voorstel [V]) |
|---|---|---|---|
| **MS/MS** (basis) | pieklijst $\{(m_i,I_i)\}$; $L\propto\exp(\beta\,\mathrm{sim}(y,F(c)))$ | structuren in een massavenster | $\kappa_{\text{met}}$ |
| **XRF** | lijnintensiteiten $I_j$ per element; $w\in\Delta^{J}$ (massafracties) | samenstellingen en fasen | $\kappa_{\text{comp}}$: hash van (elementenverzameling, $w$ op resolutie $\delta$) |
| **ICP-OES** | $c_j=(I_j-b_j)/a_j$; $\mathrm{LOD}=3\sigma_b/a$, $\mathrm{LOQ}=10\sigma_b/a$ | concentratievectoren | $\kappa_{\text{comp}}$ plus massabalans |
| **UV-VIS / VIS** | $A(\lambda)=l\sum_k\varepsilon_k(\lambda)c_k+e(\lambda)$ (Lambert–Beer) | soorten met bekende $\varepsilon_k$ | $\kappa_{\text{spec}}$: (formule, lading, oxidatietoestand) |
| **IR / Raman** | $A(\nu)=\sum_b h_b\,\mathcal L(\nu;\nu_b,\gamma_b)$ | substructuren, dan structuren | $\kappa_{\text{met}}$ via substructuurfilter |
| **pH / potentiometrie** | speciatiefracties $\alpha_i(\mathrm{pH})$ | protonatietoestanden | $\kappa_{\text{spec}}$ met protonatietelling |

**Uitwerking per techniek.**

*UV-VIS.* Met $E=[\varepsilon_k(\lambda_i)]$ is de schatting van de concentraties
$\hat c=\arg\min_{c\ge0}\lVert A-lEc\rVert_2^2$ (niet-negatieve kleinste kwadraten); de
identificeerbaarheid wordt begrensd door de rang en het conditiegetal van $E$. Zijn twee
soorten spectraal bijna dezelfde kolommen, dan is het conditiegetal groot en is de
schatting onbepaald, precies zoals twee constitutionele isomeren met gelijke
fragmentatie.

*pH.* Voor een tweewaardig zuur $\mathrm{H_2A}$ met $[\mathrm H^+]=h$ en
$D=h^2+K_1h+K_1K_2$ zijn de fracties
$\alpha_0=h^2/D,\ \alpha_1=K_1h/D,\ \alpha_2=K_1K_2/D$, met $\sum\alpha_i=1$. Een soort met
$\alpha_i(\mathrm{pH})<\epsilon$ valt als kandidaat af; dat is een harde
randvoorwaarde in de prior, geen kenmerk dat geleerd hoeft te worden.

*XRF en ICP-OES.* Beide leveren elementen, geen bindingen. De sterkste randvoorwaarde is
**massabalans**: voor een volledig geanalyseerd monster geldt
$\sum_j w_j=1\pm\delta$ (als oxiden voor slak), en elke kandidaatfase moet daar binnen
passen. Dit is het analogon van het massavenster in laag L1.

*IR.* Bandposities leveren *substructuren*; dat is dezelfde rol als de fragmenten bij
MS/MS. De stap van substructuur naar structuur is een filter op de kandidaatpool.

### 7.3 Het MS/MS-ankerpunt blijft het enige gemeten punt  [M]

Alles in §7.1–7.2 is een **[V]** behalve het MS/MS-geval. Er is geen enkele meting van
CASPER op XRF, ICP-OES, UV-VIS, IR of pH. De formeel zuivere stap is bewezen
(Stelling 1 geldt voor elk quotiënt); de empirische bewering dat de architectuur
overdraagt, niet.

*Twee instrumentfeiten.* De Bruker Impact II is een UHR-QTOF-massaspectrometer en
geen ICP-OES; voor ICP-OES gaat het om een Agilent 5800, PerkinElmer Avio of Thermo iCAP.
De Hitachi X-MET8000 van dit team is een XRF-instrument en daarmee de eerste techniek
waarop §7.2 met eigen metingen te toetsen is.

### 7.4 Voorstel: `casmi-dm/2`, een techniekonafhankelijk canoniek model  [V]

Kernidee: **scheid wat de meting is van wat de kandidaat is**, en geef elk een eigen
identiteitsfunctie.

| Entiteit | Velden (kern) |
|---|---|
| `Sample` | `sample_id`, matrix, voorbereiding, herkomst |
| `Acquisition` | `acq_id`, `sample_id`, techniek $\tau$, `instrument_id`, parameters |
| `Signal` | `sig_id`, `acq_id`, assen (naam, eenheid, array), waarden, **onzekerheid** |
| `Hypothesis` | `hyp_id`, `acq_id`, context (adduct, lading, pH, oxidatietoestand) |
| `Candidate` | `cand_id`, type $\in\{$molecuul, samenstelling, fase, soort$\}$, representatie, sleutels |
| `Ranking` | `run_id`, `hyp_id`, rang, sleutel, score, `claim_level` |
| `Manifest` | zoals in `casmi-dm/1` |

Vier regels, afgeleid van wat in `casmi-dm/1` werkte of ontbrak:

- **P1 Genormaliseerd naast origineel.** Elk genormaliseerd veld heeft een `_orig`-schaduw
  (zoals `adduct`/`adduct_orig` al bestaat), zodat normalisatie omkeerbaar en toetsbaar is.
- **P2 Gecontroleerd vocabulaire.** `instrument_type` wordt een klasse uit een vaste lijst
  met alias-tabel; de waargenomen `QTOF`/`LC-ESI-QTOF` en `unknown`/`Unknown`
  verdwijnen dan als bron van ruis (§4.2).
- **P3 Eenheden in SI met onzekerheid.** Elke $\mathrm{Signal}$-as draagt eenheid en
  onzekerheid; piekposities in ppm-eenheid zijn dan een afgeleide.
- **P4 Eén identiteitsfunctie per kandidaattype**, met dezelfde drie eisen als §2.3
  (determinisme, idempotentie, representatie-invariantie) en een versiepin.
- **P5 Licentie per rij** (§4.5): `licence_spdx`, `nc`, `sa`, met afleiding over de
  afhankelijkheidsgraaf en een mechanische poort.

`claim_level` generaliseert van $\{\kappa_{\text{met}},\text{formule},\text{klasse}\}$ naar
een geordend verband per type, bijvoorbeeld voor XRF
$\{\text{fase}\prec\text{samenstelling}\prec\text{elementenverzameling}\}$.

---

## 8. Architectuur van CASPER 1BN  [V]

Alles in dit hoofdstuk is een ontwerpvoorstel met rekenkundige consequenties. Er is geen
model van deze grootte getraind.

### 8.1 Parameterbudget  [A]

Een transformerlaag met feed-forwardfactor 4 heeft $4d^2$ (aandacht) $+\,8d^2$ (MLP)
$=12d^2$ parameters, dus $P\approx12\,L\,d^2$. Een voorstel dat optelt tot ongeveer één miljard:

| Onderdeel | $L$ | $d$ | Parameters |
|---|---:|---:|---:|
| spectrumtoren $E_s$ (pieken als verzameling) | 12 | 1280 | 235,9 M |
| kandidaattoren $E_c$ (structuur en formule) | 12 | 1280 | 235,9 M |
| lijstranker $R$ (aandacht over kandidaten) | 16 | 1536 | 453,0 M |
| embeddings en koppen (aanname) | | | 75,0 M |
| **totaal** | | | **1,000 B** |

De drieledige opzet is niet nieuw: de spectrum- en structuurtoren volgen de round-trip
encoder van Kamil Machalica (6e) [B: topic 768179], en de lijstranker met aandacht tussen
kandidaten volgt de paarsgewijze structuurgelijkenis van bamps53 (3e) [B: topic
768212]. Nieuw is alleen de schaal en de keuze van het canonieke datamodel eronder.

### 8.2 Doelfuncties  [A/B]

*Contrastief (spectrum-structuur).* Met $s(x,y)$ de cosinus van de embeddings en
temperatuur $\tau$:
$$\mathcal L_{\text{NCE}}=-\log\frac{\exp(s(x,y^+)/\tau)}{\sum_{y\in\mathcal N\cup\{y^+\}}\exp(s(x,y)/\tau)}.$$
Machalica kiest per positief voorbeeld 16 nabije isomeren, 8 structuren met dezelfde
formule en 8 massatreffers binnen 10 ppm [B: topic 768179]. In de taal van §2 zijn dat
precies negatieven met hoge isomeerdruk $n_{\text{iso}}$.

*Lijst (ranker).* Omdat MRR niet differentieerbaar is, een zachte rang
$\tilde r(c^{*})=1+\sum_{c\ne c^{*}}\sigma\bigl((s_c-s_{c^{*}})/T\bigr)$ en verlies $\mathcal L=\log\tilde r$ of,
eenvoudiger, de listwise softmax-kruisentropie $-\log\mathrm{softmax}(s)_{c^{*}}$, die een
eigenlijke scoringsregel is (de log-score): haar optimum is de ware posterior. Stelling 1
zegt dat sorteren op die posterior MRR-optimaal is.

### 8.3 Gegevensbehoefte  [A]

De rekenoptimale vuistregel $D\approx20P$ tokens (Hoffmann et al., 2022; **niet
gevalideerd voor dit domein**) vraagt $2{,}0\cdot10^{10}$ tokens voor $P=1\,\mathrm B$.

| Gegevensbron (tokens = pieken) | Aantal | Tekort |
|---|---:|---:|
| `train.parquet`, alle pieken | $4{,}02\cdot10^{8}$ | 49,8× |
| idem, hoogstens 100 pieken | $1{,}33\cdot10^{8}$ | 150,8× |
| 2,54 M spectra × 100 (Machalica) | $2{,}54\cdot10^{8}$ | 78,7× |
| witte open spectra (japanopendatalab), 811.943 × 158,2 pieken (**aanname**) | $1{,}28\cdot10^{8}$ | 156× |

**Gevolg.** Een model van deze grootte is, op de huidige gegevens, 50 tot 150 keer
gegevensarm. Twee uitwegen, beide [V]: (a) **gesimuleerde spectra** uit een voorwaarts
model, zoals wuliaokaola (2e) deed met GLACIER hertraind op echte spectra [B: topic
768161] en Machalica met synthetische spectra [B: topic 768179]; (b) **voorafgaand
trainen over meerdere technieken**, wat precies de reden is dat §7.4 een gedeeld model
nodig heeft. Er is geen meting die zegt dat het werkt.

**De commerciële beperking is hier bindend [A].** Volgens §4.5 valt `train.parquet` onder
CC BY-NC. Een commerciële CASPER kan dan niet op de 2,54 M spectra rekenen maar op de
schone open corpora, ruwweg 0,81 M spectra. Het tekort ten opzichte van de vuistregel is
dan van de orde 150×, onder de aanname dat de witte spectra gemiddeld net zoveel pieken
hebben als train. Simulatie (a) is dan niet een optie maar een voorwaarde, en het
voorwaartse model dat spectra simuleert moet zelf op schone data zijn getraind.

### 8.4 Rekenkosten  [A]

Zonder vooraf berekende embeddings kost één query bij 250 kandidaten van ongeveer 50
tokens en $2P_c=2\cdot235{,}9\cdot10^6$ FLOP per token ruwweg
$250\cdot50\cdot4{,}72\cdot10^{8}\approx5{,}9$ TFLOP. Dat is binnen bereik van een enkele GPU
voor 400 queries, maar niet voor de 90 M-index zonder voorselectie (§4.4).

### 8.5 Ontwerpbeperkingen  [V]

Uit §5 en §6 volgt wat het ontwerp moet afdwingen, niet per regel maar structureel:

1. **Geen kenmerk dat een functie is van lidmaatschap van de trainingsverzameling** in
   het rangschikkingspad. Toets: de placebotoets van §6.3.
2. **Marges en vergrendelingen alleen met geleerde parameters** op een holdout die geen
   scorer heeft gezien, zoals ianchute (79e) deed [B: topic 768083].
3. **Eén selectiecriterium:** de lekvrije lokale CV; de publieke score alleen als veto
   [B: chronoscop, topic 768144].

---

## 9. Validatieprotocol en de lopende kruistoets

### 9.1 Lekvrije CV  [B]

bamps53 (3e) beschrijft strikte 2D-structuurisolatie (elke overlappende InChIKey14 en
tautomeer uit alle bovenstroomse modellen verwijderd), een driedelige samengestelde CV,
vooraf vastgelegde poorten en een feature-shuffle-controle binnen het molecuul, onder
100-voudige geneste scaffold-CV [B: topic 768212]. In termen van §2 is dat: groepeer op
$\kappa_{\text{met}}$ en scaffold, nooit op spectrum.

### 9.2 Onze kruistoets  [M, lopend]

Vraag: rangschikt tanakaai24's lokale set onze eigen eindinzendingen zoals de privé-uitslag?
Opzet vastgelegd vóór enige run (15:01Z, `PREREG_KRUISTOETS_20261215.md`): zeven
inzendingen, 680 schone moleculen (108 verwijderd wegens overlap met onze eigen bibliotheek,
2 zonder ondersteund adduct), beslisregel $\rho\ge0{,}786$.

**Lekkaart [M].** Overlap tussen hun 790 antwoorden en `train.parquet`: 0. Met onze
`extlib-v3` (MassBank 2026.11, GNPS-multiplex, MSnLib): **108 van 790 (13,7 %)**, waarvan
107 van de 114 MassBank-moleculen. Dit is een ondergrens (alleen exacte sleutelgelijkheid;
tautomeerverschillen kunnen overlap missen).

**Vermogen [A].** Met zeven varianten is $|\rho|\ge0{,}786$ vereist (§5.6). Vijf van onze
zeven liggen binnen 0,011 van elkaar (0,329–0,340). Of dat onder de detecteerbaarheidsgrens
valt hangt af van een niet gemeten gepaarde spreiding (§5.4). **De toets heeft daarom
waarschijnlijk beperkt onderscheidend vermogen, en de uitkomst kan vooral iets zeggen via
de twee uitschieters** (V39cz 0,318 en de externe reproductie TB531 0,364). Dit is vooraf
opgeschreven in de preregistratie.

**Status.** Vijf kernels draaien; er is geen enkel resultaat. Alle uitkomsten, ook
tegenvallers, worden gerapporteerd.

---

### 9.3 Folds als componenten: chronoscop (18e) en onze AlphaFill-opzet  [B/A/V]

**Wat chronoscop doet [B: writeup §2; repository `chronoscop/Enveda-CASMI-2026`, MIT].**
Vijf folds, gegroepeerd met union-find over de officiële sleutel, de aangeleverde InChIKey14
en bekende conflict- en bijna-kopierijen. Het protocol heet `fivefold_balanced_components_shared_representatives_v1`;
de kandidaatcatalogus wordt **vóór** de foldtoewijzing bevroren; er is een controle dat
`official_key`, `component_id` en `spectrum_hash` nooit tussen train en held-out voorkomen en dat elke fold niet leeg is
(`src/casmi/pipelines/fivefold.py`). Twee lijsten uit hun audit van `train.parquet` voeden de
koppelingen: 44 rijen (22 groepen) met identieke spectra maar verschillende structuren, en 20
gecontroleerde bijna-kopieparen plus één controlelink (`data_contracts/`). Elke CV-kenmerk komt van fold-modellen met een
fold-beperkte bibliotheek, en bronvlaggen zijn als kenmerk verboden. Verder: weergaven (A, A\_np, A\_x, B, B\_pc, C\_gen, E) die elk één
testsituatie nabootsen, externe sets, vooraf gehashte metingen, een placebo met geschudde spectra en een
onafhankelijke herimplementatie die 718 getallen reproduceerde.

**Formeel [A].** Zij $\sim_k$ de gelijkwaardigheid op sleutelniveau $k$ (representatie, structuur, IK14, metric-key,
spectrumhash) en $E$ de verzameling extra kanten (conflicten, bijna-kopieën). De component van een
rij is de verbonden component van de graaf op $\bigcup_k\!\sim_k\;\cup\;E$. Een foldfunctie $f$ is **lekvrij**
dan en slechts dan als $f$ constant is op elke component: dan deelt geen train- met een held-outrij
enige gekoppelde identiteit. Hasht men op één sleutel (zoals onze `sha256(key|zout)`), dan is $f$ constant
op die sleutel, maar niet op een component die meerdere sleutels overspant: een bijna-kopie met een andere
sleutel kan dan in een andere fold vallen. Component-niveau is dus strikt veiliger dan sleutelniveau, en het
rooster van §2.2 geeft de volgorde waarin de gelijkwaardigheden worden toegevoegd.

**Koppeling met AlphaFill [A/V].** Onze AlphaFill-opzet bouwt kandidaten uit een anker met hooguit twee bewerkingen
(M7-`RULES` plus HPO3, Gly-, Tau- en Cys-amide, N-acetyl en CH2) en meet de constructieplafond en de
reconstructie@1/5/25 per klasse, met een bibliotheekablatie waarin elk anker met dezelfde `metric_key` als de waarheid
wordt uitgesloten [M: `PREREG_case1000_alphafill.md`, 10-12]. Dat is een **sleutelniveau-regel**. De hierboven
afgeleide eis is dat de ablatie op **componentniveau** gebeurt: elk anker uit dezelfde component als de waarheid
(dus ook een bijna-kopie met een andere sleutel) wordt uitgesloten, en de ankers komen alleen uit de trainingsfolds
van de case. Pas dan meet de constructieplafond echt klasse 3 (waarheid in geen enkele bron). Dit is een
**voorstel [V]**; ik heb niet nagegaan of onze implementatie al componenten gebruikte. Het sluit aan op wat
het 4e-plaatsteam vond: lokale regio-isomeren (verplaatsen van substituenten) gaven 0,454 tegenover 0,472 voor Stage 1 alleen,
en gesimuleerde nieuwheid beloont elke verschuiving naar generatie (§6.4). De constructieplafond is dus een
bovengrens op wat generatie kan oogsten, geen voorspelling van de MRR.

**De lessen van chronoscop die elders in dit paper terugkomen [B].** (i) Onderparametrisatie: een geërfd 8-epochrecept
verborg winst van trainen tot 24 epochs (+0,0033 voor de rankers); relevant voor §8 en Addendum A. (ii) Een sleutelruimtefout in één
join (populariteit op standaard-IK14, bevraagd met de tautomeer-sleutel) zette een prior stilzwijgend op nul en kostte
0,0088: dat is precies het risico van de sleutelhiërarchie van §2.1. (iii) 94 % van de in-lijst klasse-2-verliezen
zijn isomeren met dezelfde formule, en gemeten spectra scheiden 62–68 % van die foutparen; antwoorden die ontbreken in
de lijst zijn zeldzaam (2,6 % bij PubChem-only CV, 8,2 % bij externe natuurproducten). Buiten klasse 3 ligt de grens dus bij de
bewijsmodellen, niet bij de recall. (iv) Instrumentinvoer liet een herranker timsTOF herkennen (AUC 0,994) en kostte
0,0079 op de timsTOF-natuurproducten: bronidentificerende invoer hoort niet in geleerde lagen boven voorwaartse
bewijzen (past bij §8.5, punt 1).

## 10. Wat gemeten, afgeleid, bron en voorstel is

| Hoofdstuk | Hoofdzakelijk | Opmerking |
|---|---|---|
| 1 Probleemstelling | [A] | Stelling 1 is bewezen; $\mathcal C(y)$ is een definitie |
| 2 `casmi-dm/1` | [M] | bestaand ontwerp (7-12); idempotentie en 4,93 % zijn open of niet herberekend |
| 3 Logisch model | [M]/[A] | constraints staan in het ontwerp; afhankelijkheden afgeleid |
| 4 Fysiek model en licentie | [M]/[B]/[V] | schema's en tellingen gemeten; indexgrootte afgeleid (uniforme dichtheid aangenomen); licentieregel uit de primaire bron gelezen; derden-cijfers deels geverifieerd (§4.5) |
| 5 Statistiek | [A] met [M]-invoer | $s$ uit hun niet-timsTOF set; $K$-onafhankelijkheid onhoudbaar |
| 6 Rangschikking | [A] | Stellingen 2–3 bewezen; de correctie op `00_OPZET.md` is een eigen herziening |
| 7 Multi-evidentie | [V] | alleen het MS/MS-geval is gemeten |
| 8 Architectuur | [V] | geen model getraind; parameters en tekorten rekenkundig |
| 9 Validatie | [B]/[M] | kruistoets loopt, geen resultaat |

**Beperkingen die in elk geval blijven.**

1. $s=0{,}424$ komt uit een niet-timsTOF set; de echte spreiding op de wedstrijdtest kan
   afwijken. De orde van grootte wordt bevestigd door chronoscops onafhankelijke 0,04.
2. De vloek-van-de-winnaarcijfers veronderstellen onafhankelijke, even goede inzendingen.
   Beide aannames zijn onjuist; de getallen zijn bovengrenzen en grootteordes.
3. Het aliasaandeel 4,93 % is overgenomen, niet herberekend.
4. De recalltabel per peellaag (§2.5) is nog niet gemeten voor de eindpijplijnen, dus het
   plafond op de MRR is onbekend.
5. Er is geen enkele meting van CASPER op een andere techniek dan MS/MS.
6. Idempotentie van $\kappa_{\text{met}}$ (§2.3) is een open eigenschapstest.
7. De licentie-uitleg in §4.5 is een lezing van de regeltekst en geen juridisch advies; of
   getrainde gewichten als afgeleid werk gelden is niet beoordeeld. De vereenvoudiging tot
   $(\mathrm{sa},\mathrm{nc})$ laat versiecompatibiliteit en het onderscheid tussen
   verzamelwerk en bewerking weg.

**Reproductie van alle getallen:**
`python3 -I docs/casper_1bn/repro/technische_getallen.py <map met tanakaai24's dataset>`

---

## 11. Conclusie: het plan richting 0,80 MRR@25

Het doel van het miljardparametermodel is een score van 0,80 op een wedstrijd als CASMI26. Dit hoofdstuk
zegt wat dat doel vraagt, wat de bekende oplossingen samen laten zien en welke stappen het plan bevat, met
voor elke stap een falsifieerbare poort. **Niets in dit paper toont dat 0,80 haalbaar is; er is geen model van deze
grootte getraind.**

### 11.1 Wat 0,80 per klasse vraagt  [A, met invoer [B]]

De hosts onderscheiden drie klassen: referentiespectra in een openbare bibliotheek (1), structuur in PubChem of COCONUT
zonder spectra (2) en in geen van beide (3). Het planningsaandeel van klasse 1 en 2 samen is $f_{12}\approx0{,}6$–$0{,}7$
[B: chronoscop §1]; het privé-aandeel is niet bekend. Met $m_{12}$ de gemiddelde MRR over klasse 1 en 2 geldt
$\mathrm{MRR}=f_{12}\,m_{12}+(1-f_{12})\,m_3$, dus de vereiste MRR in klasse 3 voor 0,80 is
$m_3=(0{,}80-f_{12}m_{12})/(1-f_{12})$:

| $f_{12}$ | $m_{12}=0{,}80$ | $m_{12}=0{,}90$ | $m_{12}=1{,}00$ |
|---|---:|---:|---:|
| 0,60 | 0,800 | 0,650 | 0,500 |
| 0,65 | 0,800 | 0,614 | 0,429 |
| 0,70 | 0,800 | 0,567 | 0,333 |

Chronoscop mat op zijn CV ongeveer 0,93 voor klasse-1-natuurproducten, 0,72–0,74 voor klasse 2 en ongeveer 0,27 voor
klasse 3 die door generatie bereikbaar is [B: §1]. Zelfs bij een foutloze klasse 1 en 2 ($m_{12}=1$) vraagt 0,80
een klasse-3-MRR van 0,33–0,50, en bij realistische $m_{12}\approx0{,}9$ ongeveer 0,57–0,65: een verdubbeling tot
verdrievoudiging van de gemeten 0,27. De recall van generatie is daarbij het knelpunt: de off-the-shelf
fingerprint-naar-SMILES-decoder van chronoscop haalde top-100 in 62 % van de gevallen vanuit ware bits en 0,2 % vanuit
voorspelde bits [B: §9]. De drie configuraties van het 4e-plaatsteam met een poortverschuiving naar generatie scoorden
privé lager dan Stage 1 alleen (0,464; 0,400; 0,397 tegen 0,472), al veranderden er telkens meer instellingen tegelijk (§6.4). **Het miljardmodel moet dus vooral klasse 3 en de isomeervolgorde in klasse 2 verbeteren; schaal op zichzelf
is daarvoor geen bewijs.**

### 11.2 Wat de bekende oplossingen samen laten zien  [B/M]

1. De publieke score is een veto, geen liniaal; teams met eigen lekvrije CV en vooraf vastgelegde metingen hebben een
   kleine publiek-privé-val (4e: 0,040–0,061; 18e: 0,005–0,029) tegen 0,136–0,167 bij inzendingen uit de publieke stack (§5.5).
2. Buiten klasse 3 is recall zelden het probleem; de winst zit in de volgorde van isomeren met dezelfde formule (§9.3, iii).
3. Een poort tussen databasebewijs en generatiebewijs (§6.4) en een marge alleen op rang 1 bewaren wat de database weet.
4. Alle gemeten stappen zijn klein (orde 0,01) en vragen gepaarde metingen op duizenden moleculen (§5.4, Addendum A.6).
5. Data zijn de grens, niet rekenkracht: de beschikbare tokens dragen ruwweg 6–20 M parameters volgens de
   rekenoptimale vuistregel (Addendum A.3), en de commerciële licentieregel halveert de bruikbare data (§4.5).

### 11.3 Het plan in vijf stappen met poorten  [V]

| Stap | Inhoud | Poort (falsifieerbaar) | Rekenkosten |
|---|---|---|---|
| M0 | reproductie van de sterkste openbare oplossingen en onze kruistoets (§9.2, `docs/casper_1bn/repro/`) | reproductie binnen ±0,01 van de gemelde privé-score, of een gedocumenteerde reden | CPU/T4, klein |
| M1 | datafundament: componentfolds (§9.3), licentie per rij en twee manifesten, onderzoeks- en commerciële lijn (§4.5), `mbank` voor massa's (§4.6) | alle leakage-controles groen; licentiepoort $G(A)$ van §4.5 bestaat en is getest | CPU |
| M2 | schaalladder 20 M → 60 M → 236 M op identieke data en folds | $L(P)=E+A\,P^{-\alpha}$ gepast; **ga naar 1 B alleen als de voorspelde winst van 236 M naar 1 B groter is dan het MDD** (A.6) | 6–27 uur |
| M3 | gegevensuitbreiding: schone open corpora en gesimuleerde spectra | per toegevoegde bron een gepaard verschil op held-out componenten | afhankelijk van de simulator |
| M4 | gefaseerde training van E\_s, E\_c en R, daarna optioneel gezamenlijke 1 B-fine-tuning | gevalideerd op klasse-gewogen CV met placebo; het 0,80-doel wordt getoetst op klasse 3 volgens de tabel van §11.1 | 3–12 dagen totaal (A.4) |

De ablatievolgorde is van boven naar onder; geen stap start voordat de vorige zijn poort haalt.

### 11.4 Wat dit plan niet is

Het is geen voorspelling dat 0,80 wordt gehaald, geen bewijs dat meer parameters helpen (de data dragen 50–156× minder) en
geen juridisch advies over de wedstrijddata (§4.5). De klassemix van de private test is onbekend en de tabel van §11.1
hangt van die aanname af. Alle hardwaregetallen in Addendum A zijn [A] en moeten op de machine zelf worden gemeten.

---

## Addendum A. Trainingsstrategie en -plan (4 × RTX 4000 Ada, AMD EPYC 9254)

Alles hier is [A] of [V]. Er is niets getraind. De rekenscripts staan in `repro/compute_4x4000ada.py` (uitvoer in
`compute_4x4000ada.out.txt`).

### A.1 Machine en aannames

| Onderdeel | Waarde | Bron en voorbehoud |
|---|---|---|
| GPU | 4 × RTX 4000 Ada, 20 GB GDDR6 met ECC, 360 GB/s, FP32 26,7 TFLOPS, 130 W, PCIe 4.0 x16 | NVIDIA-datasheet [B]; geen NVLink vermeld (afleiding, niet bevestigd) |
| tensorpiek | 327,6 of 427,6 TFLOPS in twee bronnen | **conflicterend**; waarschijnlijk FP8 met sparsity (niet bevestigd) |
| CPU | AMD EPYC 9254: 24 kernen, 48 threads, 2,9 GHz basis, PCIe 5.0 met 128 banen | AMD/WikiChip/technical.city [B]; L3 en kanaalaantal niet bevestigd |
| geheugenbandbreedte host | 460,8 GB/s | technical.city (consistent met 12 × DDR5-4800) |
| werkelijk BF16-dicht per GPU | 41 of 82 TFLOPS (laag/hoog) | aanname: 327,6/4 = 81,9 als FP8-sparse; **meten met een matmul-benchmark** |
| MFU | 0,25 of 0,40 | aanname voor PCIe-gekoppelde kaarten; meten |
| PCIe-doorvoer GPU-GPU | 20 GB/s per richting | aanname; meten met `nccl-tests` en `p2pBandwidthLatencyTest` |

Gevolg: de effectieve doorvoer is 10,2 / 16,4 / 20,5 / 32,8 TFLOPS per GPU in de vier combinaties.

### A.2 Waarom gefaseerd trainen

Met AdamW in gemengde precisie kost een parameter 16 byte (bf16 gewicht en gradiënt 2+2, fp32 master 4, momenten 8):

| Model | Toestanden | Past DDP in 20 GB? | FSDP over 4 GPU |
|---|---:|---|---:|
| E\_s of E\_c (236 M) | 3,77 GB | ja | 0,94 GB |
| E\_s + E\_c (472 M) | 7,55 GB | ja | 1,89 GB |
| R (453 M) | 7,25 GB | ja | 1,81 GB |
| alles (1,0 B) | 16,0 GB | **nee** (laat te weinig voor activaties) | 4,00 GB |

**Conclusie [A]:** elke toren en de ranker passen afzonderlijk met gewone data-parallellie; FSDP is alleen nodig voor de optionele
gezamenlijke 1 B-fase. Gefaseerd trainen vermijdt dus de duurste communicatievorm en past bij de out-of-fold-eis (A.5).
Met FlashAttention en volledige activatiecheckpointing is de maximale micro-batch per GPU ongeveer 2.990 sequenties van 64 tokens
(E\_s en E\_c) en 424 lijsten van 250 kandidaten (R), als bovengrens (logits en werkruimte niet afgetrokken).

### A.3 Gegevens bepalen de grootte, niet rekenkracht  [A]

Rekenoptimaal ($D\approx20P$) dragen de beschikbare tokens slechts: alle pieken $4{,}0\cdot10^8$ tokens $\to$ **20,1 M**
parameters; hoogstens 100 pieken $1{,}3\cdot10^8\to$ 6,6 M; witte open spectra (aanname) $1{,}3\cdot10^8\to$ 6,4 M. Een
model van 1 B is 50 tot 156× te groot voor die data. De vuistregel is **niet gevalideerd voor dit domein**; precies daarom bestaat
stap M2. Herhaling van data (meerdere epochs) vergroot het effectieve aantal tokens, maar met afnemende opbrengst, en dat effect
is hier niet gemeten.

### A.4 Rekenbudget  [A]

Trainings-FLOP $=6PD$, plus een derde extra bij activatiecheckpointing ($8PD$). Doorvoer van de 236 M-toren voor vier GPU's:
28.963 tot 92.683 tokens/s, ofwel 453 tot 1.448 spectra/s bij 64 tokens (voor de EPYC 9254 is dat 19 tot 60 spectra/s per kern,
met voorgetokeniseerde invoer). De hele trainingsset in RAM kost 2,41 GB (alle pieken, f32+f16) of 0,80 GB (cap 100).

| Fase | FLOP | Tijd (beste .. slechtste) |
|---|---:|---:|
| F1 schaalladder 20/60/236 M, 4 epochs, één run elk | $3{,}0\cdot10^{18}$ | 6,4 .. 27,1 u |
| F2 E\_s en E\_c elk 5-voudig out-of-fold ($\times4$) | $1{,}8\cdot10^{19}$ | 38,5 .. 164 u |
| F3 ranker R, 275.810 lijsten × 250 kandidaten, 10 epochs | $1{,}9\cdot10^{18}$ | 4,0 .. 16,9 u |
| F4 gezamenlijke 1 B (FSDP), 4 epochs alle pieken | $9{,}6\cdot10^{18}$ | 20,4 .. 87,1 u |
| F4 idem, 10 epochs | $2{,}4\cdot10^{19}$ | 51,0 .. 218 u |
| **F1–F4 samen (F4 met 4 epochs)** | $3{,}3\cdot10^{19}$ | **2,9 .. 12,3 dagen** |
| ter vergelijking: 1 B volgens $D=20P$ (2,0·10¹⁰ tokens) | $1{,}2\cdot10^{20}$ | 10,6 .. 33,9 dagen |

De factor 4 in F2 komt uit vijf folds die elk op 80 % trainen. **De rekentijd is niet het knelpunt; de data zijn dat.**
Communicatie bij FSDP is 4,5 GB per GPU per stap (0,23 s bij 20 GB/s) tegen 12–38 s rekentijd per stap van 262.144 tokens, dus
onder 10 % mits de P2P-doorvoer werkt (te meten).

### A.5 Strategie per fase  [V]

**F0, data.** Twee manifesten met licentievelden (§4.5): een onderzoekslijn (`train.parquet` en alles) en een commerciële
kandidaatlijn (alleen CC0 en CC BY). Folds op componentniveau (§9.3), de catalogus eerst bevroren. De massa's worden gehele
getallen via `mbank` (§4.6). Elke bron wordt één keer binnengehaald; de tabel hieronder is de
verzamel­lijst.

| Bron | Licentie | Omvang | Status |
|---|---|---|---|
| `train.parquet` (wedstrijd) | CC BY-NC 4.0 + data-security | 3.033 MB, 2.539.608 spectra | op node2; alleen onderzoekslijn |
| `extlib_v3` (eigen) | gemengd, o.a. CC BY-SA | 100,5 MB, 294.257 spectra | op node2; ShareAlike-risico |
| japanopendatalab laag 1 (structuren) | CC BY 4.0 | 259 MB, 4.160.142 structuren | alleen metadata gelezen; **niet gedownload** |
| japanopendatalab laag 2 (spectra) | CC BY 4.0 | 295 MB, 811.943 spectra | alleen metadata gelezen; **niet gedownload** |
| COCONUT, PubChem | CC0 / publiek domein | niet bepaald | niet binnengehaald |
| gesimuleerde spectra | n.v.t. | af te leiden | voorwaarde voor de commerciële lijn (§8.3) |

**F1, schaalladder (M2).** Drie groottes, dezelfde data en folds, dezelfde evaluatie; pas $L(P)=E+AP^{-\alpha}$; keuze 1 B alleen
volgens de poort in §11.3.

**F2, torens.** E\_s (spectrum, pieken als verzameling met precursor, adduct en CE-tokens, hoogstens 100 pieken) en E\_c (structuur
en formule) met contrastief verlies (§8.2). Negatieven: 16 isomeren, 8 zelfde formule, 8 massatreffers binnen 10 ppm [B: Machalica]. Een
naïeve implementatie kost 33 kandidaatcodes per voorbeeld; **deel een negatievenbank per batch** in plaats van die 33 per
voorbeeld, anders domineert de kandidaattoren de rekentijd. Voor elke fold een eigen model.

**F3, ranker.** R traint op de out-of-fold-kenmerken van F2 (listwise softmax-kruisentropie, §8.2) met pinning van
trainingsbibliotheekstructuren zoals chronoscop doet. Geen kenmerk dat lidmaatschap van de trainingsverzameling verraadt (§8.5).

**F4, gezamenlijke fine-tuning, optioneel.** FSDP over vier GPU's; alleen na poort M2.

**Optimalisatie [V, startwaarden te tuinen op de ladder].** AdamW ($\beta=(0{,}9;0{,}95)$, gewichtsverval 0,05–0,1, clip 1,0),
cosine-schema met warm-up, bf16, activatiecheckpointing, EMA 0,999 zoals chronoscop en het 4e-plaatsteam. De leersnelheid van
hun kleine herrankers (4·10⁻⁴) draagt niet over op 236 M–1 B; die wordt op de ladder gepast.

### A.6 Validatie en selectie  [A/B]

Selectie op lekvrije CV met klassegewichten die vóór de selectie zijn vastgelegd (het 4e-plaatsteam: een derde per klasse), op
duizenden moleculen. Het MDD (80 % power, tweezijdig $\alpha=0{,}05$, $2{,}80\,\mathrm{SD}_d/\sqrt n$ met $\mathrm{SD}_d=0{,}111$) is
**0,0187 bij 276 moleculen, 0,0046 bij 4.499 en 0,0022 bij 20.000**: de stappen van orde 0,01 uit de write-ups zijn alleen op de
CV meetbaar, niet op de privé-set. Vaste onderdelen: placebo met geschudde spectra, een gewogen ondergrens $>0$ op CV en
externe sets, een veto op bronidentificerende invoer en vooraf gehashte metingen die één keer worden gelezen.

### A.7 Betrouwbaarheid en meten vóór de eerste run  [V]

1. `nccl-tests all_reduce_perf` en `p2pBandwidthLatencyTest` (P2P over PCIe zonder NVLink is niet gegarandeerd).
2. Een matmul-benchmark in BF16 en FP8 om de piek van A.1 te bepalen, in plaats van uit een datasheetcijfer te rekenen.
3. Vier enkelslots-kaarten van 130 W in één chassis: temperatuur en kloksnelheid onder aanhoudende belasting; elke 15–30 min een checkpoint.
4. RAM en NVMe op de machine nog te bepalen; de EPYC 9254 levert ruim voldoende PCIe-banen.
5. Eén verificatie van rekenbudget en doorvoer met de 20 M-run vóór de ladder, zodat een afwijking van meer dan 30 % het schema herziet.

### A.8 Wat ik van de eigenaar nodig heb

Toegang tot de machine, de hoeveelheid RAM en schijfruimte, en het akkoord om de japanopendatalab-sets (één download per bron, 259 en 295 MB) en
COCONUT/PubChem binnen te halen voor de commerciële lijn.

