# Notatie, definities en de koppeling theorie–code

Dit hoofdstuk legt de wiskunde van de resultaathoofdstukken vast op één plaats. Elke formule, constante en beslisregel staat één keer in het register `metadata/definitions.json`. De rest van de monografie verwijst ernaar. Een machine controleert of de hoofdstukken het register volgen. Dezelfde bron voedt de kennisgraaf in ChemField/LightRAG en de koppeling naar de code.

## Waarom één register

Op 2 december werd een poolmeting (MRR binnen PubChem-vensters) als end-to-end-delta opgeschreven, en daarop werd de regel $R_F$ toegepast. De voorspelling 0,399 voor V28b was daardoor in de verkeerde eenheid gesteld (AUDIT 5ef7bf4). Geen tekstuele controle had dat opgemerkt, want het getal zelf was juist; alleen het bereik waarin het gold, ontbrak.

Daarom heeft elke definitie in het register een verplicht **bereik** en een verplichte **eenheid**:

- **publiek klassement:** MRR@25 over het publieke deel van de verborgen test;
- **end-to-end FRESHDEV:** de hele pijplijn, gepaard per identiteit;
- **vaste pool:** herrangschikking binnen een gegeven kandidatenlijst;
- **offline stratum:** een benoemde deelverzameling;
- **beslisregel:** een vooraf vastgelegde afbeelding van offline bewijs naar een klassementsvoorspelling;
- **productiescore:** een score in de ingediende driver.

Een beslisregel noemt welk bereik zijn invoer moet hebben.

Drie preciseringen volgen uit het register:

1. **$R_F$ is een functie van basis en delta:** $R_F(b, \Delta) = \mathrm{LB}(b) + 0{,}9\,\Delta W_{COMP}$. De oudere schrijfwijze "0,381 + 0,9·ΔW_COMP" geldt alleen voor $b$ = V26e.
2. **De nulband van $R_{c2}$ is open:** $|\Delta\mathrm{LB}| < 0{,}004$. Een uitslag van precies $\pm 0{,}004$ telt voor het teken $\pm 1$. Zo zijn de drie uitkomsten disjunct.
3. **Er bestaan twee bootstrapschema's met dezelfde naam "lo90":**
   - het klasse-gestratificeerde schema van de eigen proeven (BOOT_STRAT);
   - het identiteit-gepaarde schema van de Codex-reviews (BOOT_ID).

   Een geciteerd interval moet zeggen welk schema het gebruikt. De twee geven bij ongelijke klassen verschillende breedtes.

Daarnaast bestaan er twee overdrachtscoëfficiënten:

- $\kappa_F = 0{,}9$, de vooraf vastgelegde regel;
- $\kappa_{BIO} = 0{,}004/0{,}00536 \approx 0{,}75$, één waarneming bij V33a.

Ze zijn bewust gescheiden. $\kappa_{BIO}$ is geen vervanging van $\kappa_F$, maar een gemeten punt met een onzekerheid van de orde 100%.

## Notatie en definities

<!-- DEFINITIONS:START registry -->
_Gegenereerd uit `metadata/definitions.json` (18 definities) en `metadata/lint_report.json` (git efc93b43db, 2026-12-02T22:03 UTC). Lint: 14 fouten, 0 waarschuwingen, 115 scoreclaims en 22 commitverwijzingen gecontroleerd._

### RR25: Reciproke rang op 25

$$\mathrm{RR}_{25}(m) = \begin{cases} 1/r_m & r_m \le 25 \\ 0 & \text{anders} \end{cases}$$

r_m is de rang (vanaf 1) van de ware structuur in de ingediende lijst van molecuul m. In het offline harnas worden gelijke scores op kandidaatsleutel gebroken (stabiele sortering).

- **Bereik:** publiek klassement. **Eenheid:** dimensieloos, in [0, 1].
- **Parameters:** cutoff = 25.
- **Gedefinieerd in:** H05. **Code:** `experiments/hybrid_campaign_20261123/hx00b_rk_leak.py:42`; `experiments/audit_20261119/harness.py:57`.

### MRR25: Gemiddelde reciproke rang op 25

$$\mathrm{MRR}_{25} = \frac{1}{n}\sum_{m=1}^{n} \mathrm{RR}_{25}(m)$$

Gemiddelde van RR@25 over n moleculen. Op het publieke klassement is n = n_pub. Offline wordt de FRESHDEV-waarde van een identiteit eerst gemiddeld over haar spectrumgroepen (gid) en daarna over de identiteiten.

- **Bereik:** publiek klassement. **Eenheid:** dimensieloos, in [0, 1]; het klassement toont 3 decimalen.
- **Parameters:** —.
- **Gedefinieerd in:** H05, H127 §‘De resolutie van het publieke klassement’. **Code:** `experiments/hybrid_campaign_20261123/hx00b_rk_leak.py:43`.

### LB_RES: Resolutie van het publieke klassement

$$\delta_{LB} = 1/n_{pub},\quad n_{pub} \approx 0{,}31 \cdot 400 \approx 124 \Rightarrow \delta_{LB} \approx 0{,}0081$$

Eén molecuul dat van rang 1 naar buiten de top 25 gaat, verandert de publieke score met delta_LB. Van rang 1 naar rang 2 is het delta_LB/2 ≈ 0,004. n_pub is een schatting (publiek aandeel ongeveer 31%), geen gepubliceerde constante.

- **Bereik:** publiek klassement. **Eenheid:** MRR@25-punten.
- **Parameters:** n_test = 400; public_share = 0,31; n_pub_estimate = 124; delta_lb = 0,0081; half_step = 0,004.
- **Gedefinieerd in:** H127 §‘De resolutie van het publieke klassement’. **Code:** — (geen code; zie externe bron).

### W_COMP: Samenstellingsgewichten van de offline klassen

$$\Delta W_{COMP} = \sum_{c=1}^{3} \alpha_c\, \overline{\Delta \mathrm{RR}}_c,\quad \boldsymbol{\alpha} = (0{,}25;\ 0{,}20;\ 0{,}55)\ \text{voor klasse } 1,2,3$$

Gewogen gemiddelde van de gepaarde RR-delta per klasse. Klasse 1: een openbaar spectrum van dezelfde identiteit blijft in de bibliotheek; klasse 2: de spectra van de ware identiteit zijn verwijderd; klasse 3: ook sterk gelijkende structuren zijn verwijderd. De gewichten tellen op tot 1.

- **Bereik:** end-to-end FRESHDEV. **Eenheid:** MRR@25-punten (offline).
- **Parameters:** class1 = 0,25; class2 = 0,2; class3 = 0,55. **Voorwaarden:** sum == 1.
- **Gedefinieerd in:** H06, H42. **Code:** `experiments/v35_iceberg_glacier_20261201/v35_eval.py:12`; `experiments/node2_20261127/s1_dump_eval.py:40`.

### W_C2: Klasse-2-zware gewichten (gevoeligheidslezing)

$$\boldsymbol{\alpha}^{C2} = (0{,}25;\ 0{,}55;\ 0{,}20),\quad \Delta W_{C2} = \sum_{c} \alpha^{C2}_c\, \overline{\Delta \mathrm{RR}}_c$$

Alternatieve weging met klasse 2 op 0,55. Wordt naast W_COMP gerapporteerd, nooit gebruikt voor een puntvoorspelling.

- **Bereik:** end-to-end FRESHDEV. **Eenheid:** MRR@25-punten (offline).
- **Parameters:** class1 = 0,25; class2 = 0,55; class3 = 0,2. **Voorwaarden:** sum == 1.
- **Gedefinieerd in:** H127. **Code:** `experiments/v35_iceberg_glacier_20261201/v35_eval.py:12`.

### W_MIX_V1: Historische mengformule van het harnas (v1, vóór W_COMP)

$$0{,}28\,K_1 + 0{,}20\,K_2 + 0{,}52\,K_3$$

De eerste vooraf vastgelegde klassenmenging van het harnas (hoofdstuk 42). Historisch; vervangen door W_COMP. Staat in het register zodat oude tekst niet als fout wordt gemeld.

- **Bereik:** end-to-end FRESHDEV. **Eenheid:** MRR@25-punten (offline). **Status:** historical.
- **Parameters:** class1 = 0,28; class2 = 0,2; class3 = 0,52. **Voorwaarden:** sum == 1.
- **Gedefinieerd in:** H42. **Code:** — (geen code; zie externe bron).

### BOOT_STRAT: Klasse-gestratificeerde bootstrap van ΔW_COMP (eigen proeven)

$$\Delta^{*}_b = \sum_c \alpha_c\, \overline{\mathrm{resample}_b(\Delta \mathrm{RR}_c)},\quad [\mathrm{lo}_{90}, \mathrm{hi}_{90}] = [q_{0{,}05}, q_{0{,}95}]$$

Per klasse worden de gepaarde delta per identiteit met teruglegging opnieuw getrokken; de klassengemiddelden worden met W_COMP gecombineerd. B = 4000 herhalingen, vaste seed. lo90/hi90 zijn de 5%- en 95%-kwantielen (een 90%-interval).

- **Bereik:** end-to-end FRESHDEV. **Eenheid:** MRR@25-punten (offline).
- **Parameters:** B = 4000; level = 0,9.
- **Gedefinieerd in:** H127. **Code:** `experiments/v33_bio5_m23_20261201/v33_bio5_probe.py:110`.

### BOOT_ID: Identiteit-gepaarde bootstrap (Codex-reviews)

$$\Delta^{*}_b = \overline{\mathrm{resample}_b(\Delta_{\text{identiteit}})}$$

Trekt identiteiten (met al hun groepen samen), zonder stratificatie naar klasse. Geeft bredere intervallen dan BOOT_STRAT als de klassen ongelijk zijn. Een geciteerd CI90 moet noemen welk van de twee schema’s het gebruikt.

- **Bereik:** end-to-end FRESHDEV. **Eenheid:** MRR@25-punten (offline).
- **Parameters:** level = 0,9.
- **Gedefinieerd in:** H127. **Code:** — (geen code; zie externe bron): `reports/submission_review_20261201/bio_ice_interaction.json (Codex, PR32)`.

### R_F: Puntvoorspellingsregel R_F

$$R_F(b, \Delta) = \mathrm{LB}(b) + \kappa_F\, \Delta W_{COMP},\quad \kappa_F = 0{,}9$$

Voorspelde publieke score van een kandidaat op basis b. Alleen geldig als Δ een end-to-end-ΔW_COMP is van de hele pijplijn op FRESHDEV, gepaard tegen b; voor ms-pred-lagen alleen het stratum zonder MassSpecGym-waarheid. MRR binnen een vaste pool is geen geldige invoer (AUDIT 5ef7bf4). Kalibratie: vóór 30-11 n = 9, helling 0,70 door de oorsprong, RMSE 0,0036; met de latere punten steeg de RMSE van de regel naar 0,022 (docs/LB_CALIBRATION_2026-12-01.md).

- **Bereik:** beslisregel. **Eenheid:** MRR@25-punten (publiek).
- **Parameters:** kappa_F = 0,9.
- **Gedefinieerd in:** H127 §‘Kalibratie: waarom de offline-panelen stopten met voorspellen’. **Code:** — (geen code; zie externe bron): `docs/LB_CALIBRATION_2026-12-01.md`.

### R_C2: Tekenregel R_c2

$$R_{c2} = \begin{cases} \operatorname{sign}(\Delta_2) & |\Delta_2| \ge \tau_2 \\ 0 & \text{anders} \end{cases},\quad \tau_2 = 0{,}003$$

Δ_2 is de gepaarde FRESHDEV-RR-delta van klasse 2 (volledige set voor vaste configuraties, kruisgevalideerd voor gefitte). Afbeelding naar het klassement (3 decimalen): +1 betekent ΔLB ≥ +ε, −1 betekent ΔLB ≤ −ε, 0 betekent |ΔLB| < ε, met ε = 0,004 (een half molecuul). Grensconventie: een waarde van precies ±ε telt voor het teken ±1, zodat de drie uitkomsten disjunct zijn. De tabellen van 1 december schreven de nulband als gesloten interval [basis − 0,004; basis + 0,004]; dat overlapt aan de grens en is door deze conventie vervangen.

- **Bereik:** beslisregel. **Eenheid:** teken in {−1, 0, +1}.
- **Parameters:** tau = 0,003; epsilon = 0,004.
- **Gedefinieerd in:** H127 §‘Kalibratie: waarom de offline-panelen stopten met voorspellen’. **Code:** `experiments/v33_bio5_m23_20261201/v33_bio5_probe.py:116`.

### KAPPA_BIO: Waargenomen overdrachtsverhouding van de BIO5-laag

$$\kappa_{BIO} = \frac{\Delta \mathrm{LB}}{\Delta W_{COMP}} = \frac{0{,}004}{0{,}00536} \approx 0{,}75$$

Eén waarneming (V33a): ΔW_COMP = 0,00536 (rapport), dus 0,746, afgerond 0,75 (hoofdstuk 127, V38-vastlegging). Alleen gebruikt in de V38-vastlegging; geen vervanging van κ_F. Met één punt en een resolutie van 0,004 per half molecuul is de onzekerheid van de orde 100%.

- **Bereik:** beslisregel. **Eenheid:** verhouding.
- **Parameters:** value = 0,746; n_points = 1.
- **Gedefinieerd in:** H127 §‘Wat 1 en 2 december leerden: een end-to-end-meting kwam alleen over zonder brede selectie’. **Code:** — (geen code; zie externe bron).

### E5: Productiescore E5 (V26e en later)

$$S = 0{,}40\,z(s_P) + 0{,}20\,z(s_b) + 0{,}15\,z(s_n) + 0{,}10\,z(s_{4b}) + 0{,}15\,z(s_{4s}) + w_{pop}\,\pi,\quad z(a) = \frac{a-\bar a}{\sigma_a + 10^{-9}}$$

z-normalisatie binnen de kandidatenlijst van één molecuul. s_P = score van de PROD-rangschikker, s_b/s_n = gebalanceerde/spectrale E-rangschikker, s_4b/s_4s = R4-rangschikkers (scores, geen rangen; r is in dit boek de rang van de juiste structuur), π = eigen populatieprior, w_pop = 0,15. De gewichten liggen vast sinds V27f/V31D/V32c: alle drie de herfits verloren op het klassement.

- **Bereik:** productiescore. **Eenheid:** score (zonder eenheid).
- **Parameters:** PROD = 0,4; E_bal = 0,2; E_spec = 0,15; R4_bal = 0,1; R4_spec = 0,15; w_pop = 0,15. **Voorwaarden:** PROD + E_bal + E_spec + R4_bal + R4_spec == 1.
- **Gedefinieerd in:** H127. **Code:** `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:455`.

### BIO5: BIO5-bonus (M1 taxonomie, M2 enzymen, M3 AlphaFold)

$$S' = S + w_{bio}\,(\beta_1 + \beta_2 + \beta_3)\ \text{voor de top 150 op } S,\quad \beta_1 = t_1 c_1,\ t_1 = \operatorname{clip}\big(2\langle \mathbf{q}, \mathbf{c}\rangle - 0{,}35;\ -1;\ 1\big),\quad w_{bio} = 0{,}28$$

Alleen de 150 beste kandidaten op de score vóór BIO5 krijgen de bonus. β_1 = t_1·c_1 is de M1-taxonomieterm: q en c zijn de genormaliseerde 4-bit rijkvectoren van query en kandidaat, c_1 = 0,75 met en 0,50 zonder bronvlag (zonder queryvector: t_1 = 0,25, c_1 = 0,40). β_2 = Rhea/Swiss-Prot-enzymbewijs, β_3 = AlphaFold DB v6/AlphaFill-pocketbewijs. Eén gewicht voor alle drie de termen (driververlag --bio5-w). De sweep 0,36/0,42/0,56 was vlak (AUDIT 2be5c32).

- **Bereik:** productiescore. **Eenheid:** score (zonder eenheid).
- **Parameters:** w_bio = 0,28; top_k = 150; t1_offset = 0,35; c1_flag = 0,75; c1_noflag = 0,5; t1_noquery = 0,25; c1_noquery = 0,4.
- **Gedefinieerd in:** H127 §‘Heropening van de biologische laag (BIO5 M2/M3)’. **Code:** `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:471`; `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:487`; `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:480`.

### MSP_COS: Wortel-intensiteitscosinus voor voorspelde spectra

$$\cos(o, p) = \frac{\sum_{(i,j) \in M} \sqrt{I^o_i}\sqrt{I^p_j}}{\lVert \sqrt{I^o} \rVert\, \lVert \sqrt{I^p} \rVert}$$

Gretige één-op-één-koppeling M van voorspelde aan waargenomen pieken binnen max(0,01 Da; 10 ppm), sterkste voorspelde pieken eerst.

- **Bereik:** productiescore. **Eenheid:** cosinus in [0, 1].
- **Parameters:** ppm = 10,0; abs_tol = 0,01.
- **Gedefinieerd in:** H127 §‘ICEBERG en GLACIER: van stille fout naar eigen omgeving’. **Code:** `experiments/v35_iceberg_glacier_20261201/msp_score.py:10`.

### ICEGL_FUSION: ICEBERG/GLACIER-fusie binnen dezelfde formule

$$f = z(S) + 0{,}5\, z(\mathrm{ICE}) + 0{,}5\, z(\mathrm{GL})\ \text{binnen elke formulegroep van de top 60}$$

Leden van een groep met dezelfde formule worden op f herordend en houden de plaatsen van de groep; een ontbrekende modelscore telt als het groepsgemiddelde (z = 0). Gewichten van V27b. Effect op het klassement op V26e: 0,000 (V35a v4).

- **Bereik:** productiescore. **Eenheid:** score (zonder eenheid).
- **Parameters:** w_ice = 0,5; w_gl = 0,5; top_k = 60.
- **Gedefinieerd in:** H127 §‘ICEBERG en GLACIER: van stille fout naar eigen omgeving’. **Code:** `experiments/v35_iceberg_glacier_20261201/v35_post_cell.py:158`; `experiments/v35_iceberg_glacier_20261201/v35_eval.py:38`.

### CAS9_X7: CAS9-fusie in het X7-PubChem-kanaal

$$S_{X7} = z\big(z(s_{v7}) + 1{,}0\, z(\mathrm{CAS9})\big) + w_{pop}\,\pi\ \text{voor de top 2000 op } H_1,\ \text{anders } -\infty$$

Het bewijs vóór de inzending was MRR binnen PubChem-vensters (+0,020 op FRESHDEV en NP-DEV), geen end-to-end-meting; daarom mocht er geen puntvoorspelling zijn. Effect op het klassement op V26e: −0,003 (V28b).

- **Bereik:** productiescore. **Eenheid:** score (zonder eenheid).
- **Parameters:** w_cas9 = 1,0; n_top = 2000.
- **Gedefinieerd in:** H127 §‘Wat 1 en 2 december leerden: een end-to-end-meting kwam alleen over zonder brede selectie’. **Code:** `experiments/v28b_cas9_x7_20261201/make_driver_v28b.py:38`.

### OUTPUT_BOUND: Uitvoergrens tussen twee inzendingen

$$|\mathrm{LB}(A)-\mathrm{LB}(B)| \le \frac{1}{n_{pub}} \sum_{i \in \mathrm{top}_{n_{pub}}} \mu_i + 0{,}001,\quad \mu_i = \max_{j} \big|\mathrm{RR}^{A}_i(j) - \mathrm{RR}^{B}_i(j)\big|$$

μ_i is de grootste verandering van de reciproke rang die een kandidaat j bij molecuul i kan ondergaan tussen inzending A en B (1/rang, 0 buiten de top 25). Wat de ware structuur en de publieke deelverzameling ook zijn, het verschil in publieke score is hooguit de som van de n_pub grootste μ_i gedeeld door n_pub, plus 0,001 voor de afronding op drie decimalen. n_pub = 124 is de schatting uit "ongeveer 31%". Een kandidaat met een grens ≤ 0,005 tegen een al gescoorde inzending meet niets nieuws.

- **Bereik:** publiek klassement. **Eenheid:** MRR@25-punten.
- **Parameters:** n_pub = 124; rounding = 0,001; min_informative = 0,005.
- **Gedefinieerd in:** H127 §‘Uitvoergrens: wanneer een inzending niets nieuws meet’. **Code:** `experiments/v32_class2_probes_20261201/output_bound.py:50`.

### VERSION_RULE: Versienummer als scoredrempel

$$\mathrm{V}(N{+}1)\ \text{toegestaan} \iff \exists\, x:\ \mathrm{LB}(\mathrm{V}N x) \ge N/100,\quad \text{status COMPLETE}$$

Eigenaarsregel 02-12 (18:45Z): VN mikt op een publieke score van minstens 0,N. Het volgende nummer mag pas na een officieel gescoorde (COMPLETE) inzending uit de VN-reeks met LB ≥ N/100; voorspellingen en ontwikkelscores tellen niet, nummers worden niet overgeslagen en namen niet hergebruikt. Tot dan krijgt elke kandidaat de volgende letter (V39a, V39b, …). Machineleesbaar beleid: experiments/registry/model_version_policy.json (Codex, PR #40).

- **Bereik:** beslisregel. **Eenheid:** versienaam.
- **Parameters:** family_at_adoption = 39; effective_utc = 2026-12-02T18:45:00Z.
- **Gedefinieerd in:** H128 §‘Versienummers als scoredrempel’. **Code:** `docs/monografie_20261119/paper_lint.py:200`.
<!-- DEFINITIONS:END registry -->

## Theorie ↔ code

Elke definitie verwijst naar de regel code die haar uitvoert. De tabel geeft de vindplaats op het moment van de laatste lint-run en de GitNexus-uid van het symbool. Met die uid opent `gitnexus context -u <uid> -r <alias>` de aanroepers, de aangeroepen functies en de uitvoeringsstromen.

**De alias.** Die volgt uit de map van de checkout: `casmi26-wt-v32` voor deze werkmap. De hoofdcheckout registreer je eenmalig met `gitnexus analyze --skip-agents-md --name casmi2026`.

**Zoeken in de code:**

- **op naam:** `gitnexus cypher "MATCH (n:Function) WHERE n.name CONTAINS 'rr_of' RETURN n.filePath, n.name, n.startLine" -r <alias>`;
- **op symbool:** `gitnexus context`.

Zoeken op begrip (`gitnexus query`) werkt op deze machine niet. De FTS-extensie van de onderliggende database is niet te downloaden (HTTP 404), en de index heeft geen embeddings. Voor begripsvragen over de theorie dient de LightRAG-opslag hieronder.

Code die als string in een notebook wordt geschreven, bijvoorbeeld de CAS9-patches in `make_driver_v28b.py`, heeft geen eigen uid. Die vindplaats wordt alleen op tekstpatroon gecontroleerd.

<!-- THEORY_CODE:START registry -->
| Definitie | Bereik | Code (bestand:regel) | GitNexus-uid | ChemField-theorie |
|---|---|---|---|---|
| RR25 | publiek klassement | `experiments/hybrid_campaign_20261123/hx00b_rk_leak.py:42` | — (in een notebookstring) | T-rank1-asymmetry |
|  |  | `experiments/audit_20261119/harness.py:57` | — (in een notebookstring) |  |
| MRR25 | publiek klassement | `experiments/hybrid_campaign_20261123/hx00b_rk_leak.py:43` | — (in een notebookstring) | T-bayes-rank, T-rank1-asymmetry |
| LB_RES | publiek klassement | — | — | T-winners-curse |
| W_COMP | end-to-end FRESHDEV | `experiments/v35_iceberg_glacier_20261201/v35_eval.py:12` | — (in een notebookstring) | T-coverage-factor |
|  |  | `experiments/node2_20261127/s1_dump_eval.py:40` | — (in een notebookstring) |  |
| W_C2 | end-to-end FRESHDEV | `experiments/v35_iceberg_glacier_20261201/v35_eval.py:12` | — (in een notebookstring) |  |
| W_MIX_V1 | end-to-end FRESHDEV | — | — | — |
| BOOT_STRAT | end-to-end FRESHDEV | `experiments/v33_bio5_m23_20261201/v33_bio5_probe.py:110` | — (in een notebookstring) | T-winners-curse |
| BOOT_ID | end-to-end FRESHDEV | — | — | — |
| R_F | beslisregel | — | — | — |
| R_C2 | beslisregel | `experiments/v33_bio5_m23_20261201/v33_bio5_probe.py:116` | — (in een notebookstring) |  |
| KAPPA_BIO | beslisregel | — | — | — |
| E5 | productiescore | `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:455` | — (in een notebookstring) | T-prior-factorization |
| BIO5 | productiescore | `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:471` | — (in een notebookstring) | T-prior-factorization |
|  |  | `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:487` | — (in een notebookstring) |  |
|  |  | `experiments/v28b_cas9_x7_20261201/casmi_final_v28b.py:480` | — (in een notebookstring) |  |
| MSP_COS | productiescore | `experiments/v35_iceberg_glacier_20261201/msp_score.py:10` | — (in een notebookstring) | T-generative-forward |
| ICEGL_FUSION | productiescore | `experiments/v35_iceberg_glacier_20261201/v35_post_cell.py:158` | — (in een notebookstring) | T-generative-forward |
|  |  | `experiments/v35_iceberg_glacier_20261201/v35_eval.py:38` | — (in een notebookstring) |  |
| CAS9_X7 | productiescore | `experiments/v28b_cas9_x7_20261201/make_driver_v28b.py:38` | — (in een notebookstring) | T-contrastive-infonce |
| OUTPUT_BOUND | publiek klassement | `experiments/v32_class2_probes_20261201/output_bound.py:50` | — (in een notebookstring) |  |
| VERSION_RULE | beslisregel | `docs/monografie_20261119/paper_lint.py:200` | — (in een notebookstring) |  |
<!-- THEORY_CODE:END registry -->

De kolom ChemField-theorie verbindt de operationele definitie met de theoretische records in [Knitweb/chemfield](https://github.com/Knitweb/chemfield/tree/main/ms-identification/casmi26) (hoofdstukken 87 en 96). Waar een theorieformule dezelfde constanten bevat, controleert de export of ze gelijk zijn. Een voorbeeld is T-coverage-factor met de gewichten 0,25/0,20/0,55. De uitkomst staat in `metadata/kg/theory_crosscheck.json`.

## De kennisgraaf: wat erin zit en hoe je hem bevraagt

`kg_export.py` bouwt de graaf zonder taalmodel. Alle knopen en kanten komen deterministisch uit het register, de officiële scores, de hoofdstukken en de ChemField-theorie.

| Knoopsoort | Bron | Voorbeeld |
|---|---|---|
| chapter | elk hoofdstukbestand, met sha256 | H127 Resolutie van het klassement… |
| definition | `definitions.json` | R_F, W_COMP, BIO5 |
| version | geauthenticeerde Kaggle-uitlezing | V33a (0,385, ref 59219019) |
| code_symbol | code-anker + GitNexus | `code:…/msp_score.py:10::cosine` |
| theory | ChemField casmi-theory | T-rank1-asymmetry |

| Kantsoort | Betekenis |
|---|---|
| defines | hoofdstuk definieert een grootheid |
| implementedBy | definitie → code |
| formalises | definitie is een operationele vorm van een theorie |
| mentions | hoofdstuk bespreekt een officiële versie |
| scored | versie → MRR@25 met de officiële waarde |
| citesTheory | hoofdstuk onderbouwt of gebruikt een theorie |

De hoofdstuksecties zijn de tekstchunks van LightRAG. `lightrag_ingest.py` laadt het geheel met `insert_custom_kg` in een lokale LightRAG-opslag. De embedder is een deterministische feature-hash, zonder netwerk of modeldownload; een echte embedder is in te pluggen zonder dat de graaf verandert. Bevragen kan op twee manieren:

- `--neighbours R_F` loopt door de graaf;
- `--query "…"` geeft de best passende hoofdstuksecties als context.

Er wordt geen taalmodel aangeroepen.

Daarnaast schrijft de export een ondertekende ChemField-fabric in hetzelfde schema als `theory-facts`:

- records ondertekend met `knitweb.fabric.attest`;
- CID-kanten;
- een Merkle-wortel;
- gehele milli-punten.

Die fabric staat in `metadata/kg/chemfield/theory-code/`. Publicatie naar de openbare ChemField-repository gebeurt pas na akkoord van de eigenaar. De wedstrijd loopt tot 14 december, en de resultaten na 23 november zijn nog niet openbaar.

## Bijwerken

Eén commando werkt alles bij, in vaste volgorde: `docs/monografie_20261119/refresh_paper_graph.sh`.

1. **`paper_lint.py --refresh-scores`.** Haalt de officiële scores op (geauthenticeerde Kaggle-uitlezing) en controleert:
   - het register zelf: gewichten tellen op tot 1, bereiken zijn bekend, en hoofdstukken, koppen en code-ankers bestaan bij HEAD;
   - elke scoreclaim in lopende tekst, in de vormen "V… = 0,xxx" en "V… (0,xxx)", en in tabellen met een klassementkolom;
   - de constanten van W_COMP, $R_F$, $R_{c2}$ en E5;
   - elke AUDIT- of commitverwijzing.

   Het script rapporteert alleen en herschrijft geen tekst.
2. **GitNexus-index van de werkmap verversen.** `gitnexus analyze --skip-agents-md`; AGENTS.md en CLAUDE.md blijven ongemoeid.
3. **`kg_export.py --gitnexus`.** Bouwt de LightRAG-graaf, de ChemField-fabric en de theoriecontrole.
4. **`render_definitions.py`.** Herschrijft alleen de twee beheerde blokken van dit hoofdstuk.
5. **`lightrag_ingest.py --rebuild`.** Herbouwt de lokale LightRAG-opslag.
6. **Optioneel: `--gither`.** Ververst de Gither-CodeGraph van hoofdstuk 93 (tree-sitter: definities, imports, aanroepen) naar een nieuwe, gedateerde map; de momentopname van 22 november blijft staan. Tree-sitter komt uit een tijdelijke uv-omgeving, zodat de venv van Gither ongemoeid blijft. Een proef op de V35–V38-scripts gaf 17 bestanden, 82 definities en 2.626 aanroepen.

Historische voorspellingen worden nooit achteraf herschreven. De linter meldt alleen zinnen die een uitslag als uitslag formuleren ("scoorde", "= 0,xxx", een klassementkolom), en vergelijkt die met de officiële waarde. Een getal dat verandert, verandert eerst in het register of in de receipt, daarna pas in de tekst.

**Een nieuwe definitie toevoegen:**

1. Voeg een ingang toe aan `definitions.json` met minstens een id, LaTeX, bereik, eenheid, parameters, de plaats waar ze gedefinieerd is en een code-anker met een letterlijk patroon.
2. Draai het commando.

De linter faalt als het anker niet resolveert of als de gewichten niet tot 1 optellen.

## Versienummers als scoredrempel

Vanaf 2 december 18:45Z is een versienummer geen volgnummer meer maar een drempel (register: VERSION_RULE). Versie V$N$ mikt op een publieke score van minstens $N/100$. Het nummer $N{+}1$ mag pas worden gebruikt na een officieel gescoorde inzending uit de V$N$-reeks met $\mathrm{LB} \ge N/100$:

$$\mathrm{V}(N{+}1)\ \text{toegestaan} \iff \exists\, x:\ \mathrm{LB}(\mathrm{V}N x) \ge N/100 .$$

Tot dan krijgt elke nieuwe kandidaat de volgende letter: V39a, V39b, V39c, enzovoort. Voorspellingen en ontwikkelscores tellen niet, nummers worden niet overgeslagen, en een naam wordt nooit opnieuw gebruikt. Een Kaggle-slug met een hoger nummer mag blijven, want hernoemen kost een nieuwe run. De officiële naam staat in het label van de inzending en in het register `experiments/registry/model_version_policy.json`, met de koppeling slug → naam. Daar staan bijvoorbeeld V39c (slug `v40a-…-empbayes-epistemic`) en V39d (slug `v40a-…-adaptidf-fb50-fastv2`).

`paper_lint.py` controleert de regel op de geauthenticeerde Kaggle-uitlezing (check version_rule). De ingangstijd en de reeks bij invoering leest hij uit hetzelfde beleidsbestand, zodat de regel maar één bron heeft. Namen van vóór de regel (tot en met V38, V36d/V36e en V37a) blijven historisch.

## Herkomst

| Onderdeel | Locatie |
|---|---|
| Register | `docs/monografie_20261119/metadata/definitions.json` |
| Linter en rapport | `paper_lint.py`; `metadata/lint_report.json`; `metadata/official_scores.json` |
| Kennisgraaf | `kg_export.py`; `lightrag_ingest.py`; `metadata/kg/` |
| Beheerde blokken | `render_definitions.py` |
| Eén commando | `refresh_paper_graph.sh` |
| Correcties waar dit uit volgde | AUDIT 5ef7bf4 (V28b/R_F), hoofdstuk 127 (grensconventie $R_{c2}$) |
