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

(nog geen)
