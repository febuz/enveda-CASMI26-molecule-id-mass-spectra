# V29-beslisprobe: welke ontwikkelset voorspelt het klassement?

Ontwerp door Claude, 30-11-2026. Besluit van de eigenaar op 30-11: "wegbewegen van kleine incrementen, grotere stappen"; gekozen is **eerst de beslisprobe**.

Dit document wordt vastgelegd vóórdat er iets gebouwd wordt. Afwijkingen tijdens de bouw komen in §9 met datum en reden.

## 1. Waarom deze probe

Onze nieuwe modellen geven op de twee soorten ontwikkelsets een **tegengesteld beeld** (hoofdstuk 123, §5–6; AUDIT 29/30-11):

| Set | timsTOF | Wat FPNet-LW v2 en CAS9 daar doen |
|---|---:|---|
| BLIND (2.000 held-out identiteiten uit de trainingsbibliotheken, vooral enveda-180) | 67% | grote spectrale winst: FPNet-LW +0,07 tot +0,15; CAS9 +0,07 op timsTOF |
| FRESHDEV / NP-DEV (de sets die tot nu toe het LB voorspelden) | 0% / 0,3% | ≈ 0 of negatief |

De test is Bruker timsTOF. Zolang onbekend is welke set het LB voorspelt, kunnen we alleen kleine, veilige stappen zetten. Eén bewust grote ingreep, waarvoor beide sets een **verschillend teken** voorspellen, beslist dat. Deze probe is diagnostisch en **geen promotiekandidaat**.

## 2. De wijziging

**V29 = V26e (LB 0,381) met FPNet v7 overal vervangen door FPNet-LW v2.** Al het andere blijft identiek.

| | V26e | V29 |
|---|---|---|
| FPNet-checkpoint | `runs/fpnet_v7/out` (BCE) | `runs/fpnet_v7_lwft2/out`: listwise Fp-Cos, 127 PubChem-negatieven van gelijke massa met de hoogste documentatieprior, τ 1/256, LP-FT, α 1 |
| Architectuur, featurisering, configuratie | v7 | identiek (dezelfde `arch`, `adducts`, `meta_dim`) |
| Kaggle-asset | `develuse/casmi26-fpnet-v7-node2-a5000-20261128` | nieuw privé: `develuse/casmi26-fpnet-v7-lwft2-20261130` |
| Overige code, rangschikkers, gewichten, priors | – | ongewijzigd |

FPNet komt in V26e op drie plaatsen voor, en alle drie wisselen mee:
1. **De X7-toelating:** probability-Tanimoto van het ensemble, H1 = z(fp) + 0,3·pop, top-300.
2. **De panelkenmerken `fp_tf`, `fp_mlp` en hun gap** voor de LightGBM-rangschikkers.
3. **De CSI log-odds-blend** op `p_ens`.

Het bouwmechanisme is precies dat van de wissel v6 → v7 (`build_v26e.py`): het mountfilter, de registerregel, de validate_sources-referentie, de metadata en het label.

**Waarom v2 en niet v1.** In de pooltoetsen met probability-Tanimoto, het pad dat de productie gebruikt, voorspellen de sets bij v2 een tegengesteld teken: BLIND +0,073, FRESHDEV −0,047, NP-DEV −0,016. v1 bevatte bovendien een kandidaat-prior (willekeurige negatieven); een winst daarvan zou niet eenduidig over het spectrum gaan.

## 3. Bekend risico: verschuiving van de kenmerken

De rangschikkers in V26e zijn getraind op v7-achtige fp-kenmerken. Een contrastief getraind model is als bitwaarschijnlijkheid slechter gekalibreerd (Paretofront, arXiv 2602.16507). Daardoor kan de invoer van de rangschikkers verschuiven. Een daling op het LB kan dan twee oorzaken hebben:
- dat FRESHDEV de maat is;
- dat de rangschikkers schade oplopen door de verschuiving.

**Beperking van dat risico:** controle G2 hieronder meet de verschuiving vóór de bouw. Bij een grote verschuiving wordt de beslisregel voor een daling vooraf afgezwakt tot "onbeslist".

## 4. Voorspellingen en beslisregel (vooraf vastgelegd)

De ketenfactor $t$ = 0,4–0,6 (LB ten opzichte van de pool-Δ).

| Regime | Grondslag | Voorspelde ΔLB | LB |
|---|---|---:|---:|
| **B:** BLIND-timsTOF voorspelt het LB | $t$ × (+0,073) | +0,029 tot +0,044 | 0,410–0,425 |
| **F:** FRESHDEV/NP-DEV voorspellen het LB | $t$ × (−0,047 en −0,016, gemiddeld −0,03) | −0,012 tot −0,019 | 0,362–0,369 |

**Beslisregel:**
- **LB ≥ 0,396 (Δ ≥ +0,015): regime B.**
  - Stap 2 traint de nieuwe eindrangschikker in-domein, op timsTOF-queries uit enveda-180.
  - Modelwinst op BLIND-timsTOF telt voortaan als hoofdmaat.
  - FPNet-LW en CAS9 worden volwaardige kenmerken.
- **LB ≤ 0,371 (Δ ≤ −0,010): regime F**, tenzij G2 een grote verschuiving liet zien; dan is de uitkomst onbeslist.
  - FRESHDEV en NP-DEV blijven de maat.
  - Stap 2 traint op NP-achtige queries.
  - Het trainingsdoel van FPNet is dan geen LB-hefboom.
- **Daartussen: onbeslist.** De conclusie is dan dat het FPNet-trainingsdoel in geen van beide regimes een grote LB-hefboom is. Stap 2 gebruikt dan beide sets naast elkaar.

## 5. Controles vóór de bouw en vóór de inzending

| # | Controle | Drempel |
|---|---|---|
| G1 | **Asset.** Hashes van `fpnet_tf.pt`, `fpnet_mlp.pt` en `fpnet_config.json`. `arch`, `adducts` en `meta_dim` gelijk aan v7. `fpnet_excluded_identities.json` byte-gelijk aan v7. Training zonder fpval, zonder de 3.110 uitsluitingen en zonder de lwft-validatiesplit | alles gelijk, of exact verklaard |
| G2 | **Verschuiving van de kenmerken.** Op de queries van FRESHDEV en BLIND: verdeling van de probability-Tanimoto per kandidaat (gemiddelde, spreiding, waarheid), de som van `p_ens` en de rangcorrelatie met v7 | gerapporteerd; bij een verschuiving > 2× de spreiding van v7 wordt de beslisregel voor een daling "onbeslist" |
| G3 | **Bouw.** De notebook verschilt van V26e (sha `62d3bbe7…`) alleen in het mountfilter, de registerregel, de validate_sources-referentie, de metadata en het label. De source policy is groen en de code compileert | diff-assert in de builder |
| G4 | **Kaggle-run.** COMPLETE; 400 rijen, 25 kandidaten per rij, 0 gedegradeerd; CSV en detail gelijk; looptijd < 9 uur | uitvoeraudit |
| G5 | **Inzending.** Claim op de bus, 10 minuten wachten, review door Codex (reviewer ≠ bouwer), `submit_own.py --dry-run`, daarna de inzending | alle guards groen |

## 6. Herkomst

- **FPNet-LW v2:** zelf getraind op node2 (A5000, 30-11) vanuit de v7-checkpoint, op `train.parquet` (wedstrijddata, fold-veilig) en de eigen PubChem-index D1 (PubChem, public domain, gebouwd van NCBI-FTP). NIST-vrij.
- **Code:** `experiments/node2_20261127/fpnet_listwise_ft.py`.
- **Rapport:** `runs/fpnet_v7_lwft2/out/lwft_report.json`.
- Er komt een registerregel met afhankelijkheden van de wedstrijddata en `develuse/casmi26-fpnet-v7-node2-a5000-20261128`, en een regel in `docs/ASSET_PROVENANCE.md`.

## 7. Rollen en planning

- **Bouwer en indiener:** Claude (deze sessie). **Reviewer:** Codex.
- Volgorde:
  1. G1 en G2;
  2. dataset uploaden vanaf node2;
  3. `build_v29.py`, met G3;
  4. pushen;
  5. Kaggle-run (≈ 3,5 uur), met G4;
  6. review, claim, dry-run en inzending (G5).

## 8. Wat erna komt

**Stap 2 (grote stap):** een nieuwe eindrangschikker over alle sterke signalen: FPNet-LW, CAS9, v7, CSI, bibliotheek/M8, L350, pop, massa en adduct. Die vervangt de stapel met vaste z-gewichten. De trainingsdata (timsTOF-queries uit enveda-180, of NP-achtige queries) volgt uit de uitslag van deze probe. Afstemming met de R3-eigenaren loopt via de bus.

## 9. Afwijkingen tijdens de bouw

### 9.1 G1 groen, G2 rood, en daarom een nieuw ontwerp (30-11)

**G1 is gehaald.** De configuratie (`arch`, `adducts`, `meta_dim`, `nbits`, `npeak`, `morgan`, bins en pieken) is identiek. `fpnet_excluded_identities.json` is byte-gelijk (sha `0c1b5b28…`). De gewichten verschillen, zoals verwacht: `fpnet_tf.pt` `ae8dc334…` en `fpnet_mlp.pt` `09878a62…`.

**G2 laat een grote verschuiving zien** (`runs/fpnet_v7_lwft2/v29_g1_g2.json`):

| Set | Som p_ens v7 / LW2 | Prob-Tanimoto gem. v7 / LW2 | Waarheid v7 / LW2 | Verschuiving (in std van v7) | Mediane Spearman v7 ↔ LW2 |
|---|---:|---:|---:|---:|---:|
| FRESHDEV | 38,5 / 694 | 0,214 / 0,029 | 0,376 / 0,049 | 1,15 | 0,44 |
| BLIND | 44,8 / 599 | 0,207 / 0,026 | 0,292 / 0,043 | 2,29 | 0,39 |

Het contrastieve doel maakt de bitwaarschijnlijkheden ongekalibreerd. Cosine is schaalvrij, dus het model verspreidt de waarschijnlijkheid over honderden bits. Een directe wissel zou de V26e-rangschikkers waarden geven die ze nooit gezien hebben. Een daling zou dan onbeslist zijn, en daarmee verliest de probe zijn beslissende waarde. **Het ontwerp van §2 wordt daarom vervangen.**

### 9.2 Nieuw ontwerp: alleen de volgorde overplanten

V29 laadt **beide** modellen.

Voor elke kandidatenlijst waarop FPNet een score geeft, wordt de v7-scorevector $s_{v7}$ vervangen door
$$T(s_{v7}, s_{LW}) = \mathrm{sort}(s_{v7})ig[\mathrm{rang}(s_{LW})ig].$$
Dit zijn exact dezelfde waarden als bij v7, alleen toegekend in de volgorde van $s_{LW}$. $s_{LW}$ is de cosine tussen $p_{LW}$ en de kandidaatbits: de scoring waarvoor LW getraind is. Dat gebeurt op twee plaatsen:
1. in de **X7-toelating**: H1 = z(T) + 0,3·pop, top-300;
2. op elke **panelkenmerk `fp_*`** (na de tf/mlp-mix en de CSI-blend), met de gap opnieuw berekend.

De CSI log-odds-blend blijft gebaseerd op de v7-waarschijnlijkheden, die gekalibreerd zijn.

**Effect.** De rangschikkers zien per query exact de bekende v7-waardeverdeling. Alleen de volgorde komt van LW. Binnen een pool is de MRR van T daarom gelijk aan die van LW_COS.

### 9.3 Nieuwe voorspellingen en beslisregel (vervangt §4)

Pool-Δ van LW2-cosine tegenover RAW: BLIND **+0,109**, FRESHDEV +0,003, NP-DEV −0,004.

| Regime | Voorspelde ΔLB ($t$ = 0,4–0,6) | LB |
|---|---:|---:|
| **B:** BLIND-timsTOF voorspelt | +0,044 tot +0,065 | 0,425–0,446 |
| **F:** FRESHDEV/NP-DEV voorspellen | ≈ 0 (±0,005) | 0,376–0,386 |

**Regel:**
- **LB ≥ 0,396: regime B.**
- **LB ≤ 0,386: regime F.** Regime B is dan weerlegd; een verlies past ook bij F, omdat de volgorde van de fp-kenmerken van V26e dan slechter is.
- **Daartussen: onbeslist.**

Controle G2 geldt niet voor dit ontwerp, omdat de waardeverdeling per constructie identiek is. In plaats daarvan komt G2b: een eenheidstoets op 5 queries, met dezelfde multiset van waarden en een Spearman tussen T en $s_{LW}$ van 1.

### 9.3 Bouw en push (09:01Z)

- **G2b:** de eigenschapstoetsen van `order_transplant` zijn groen (multiset gelijk, monotoon, Spearman = 1).
- **G3:** de delta-guard tegen V26e, de source policy en de snapshot-guard zijn groen.
- **Asset:** `develuse/casmi26-fpnet-v7-lwft2-20261130` (privé, status ready) met `lwft2_asset_manifest.json`. De notebook controleert de hashes bij het laden.
- **Gepusht:** kernel `develuse/casmi26-v29-v26e-fpnet-lw-order` v1, notebook-sha `8306222787104b393096f16741de91114d7a806669bc61d61a091e15ac82325b`, driver-sha `f0fe1fe8…`.
- **G4 (aangevuld):** naast de standaardaudit moet de uitvoer `order_transplant_v29.lw_molecules == 400`, `panel ≥ 390` en `x7 ≥ 1` tonen. Anders is de overplanting niet toegepast en is de probe ongeldig.
