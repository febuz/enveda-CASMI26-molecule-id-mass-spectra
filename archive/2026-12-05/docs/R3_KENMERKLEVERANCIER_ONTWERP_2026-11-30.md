# R3-kenmerkleverancier: FPNet-LW en CAS9 als kenmerken voor de nieuwe eindrangschikker

Ontwerp door Claude, 30-11-2026. Dit is een onderdeel van **stap 2** (de grote stap) uit `docs/V29_BESLISPROBE_ONTWERP_2026-11-30.md`, §8. Het hoort bij het R3-project (`docs/E2E_RANKER_RETRAIN_PLAN_2026-11-29.md`): Codex bouwt de panelen en het harnas, en dit document levert de kenmerken. Het verzoek van Codex staat in #1009.

## 1. Doel

De nieuwe eindrangschikker (R3) moet de sterkste nieuwe signalen kunnen gebruiken. Op BLIND gaven die in de pools grote spectrale winst (hoofdstuk 123, §5):

| Signaal | BLIND-pool Δ tegen RAW | Opmerking |
|---|---:|---|
| FPNet-LW v2, cosine | **+0,109** | op FRESHDEV/NP-DEV ≈ 0 |
| CAS9-30M-ep8 (spectrum ↔ molecuul) | +0,064 in combinatie met v7 (in-sample); +0,074 op timsTOF | spectraal (controle met verwisseld spectrum) |

Of R3 op timsTOF-queries of op NP-achtige queries moet trainen, beslist de V29-probe. De kenmerken zijn in beide gevallen nodig. Deze leverancier hangt dus niet af van het regime.

## 2. Wat de leverancier doet

**Invoer:**
- een R3-paneel (`panels/pXX/panels/*.parquet`): één rij per (mid, kandidaat) met `cand_key` en `cand_smiles`;
- het bijbehorende groepsbestand (`groups_*.parquet`: mid → key, rijen in `train.parquet`).

**Uitvoer:** een sidecar-parquet per paneelbestand, met de sleutels (`mid`, `cand_key`) en per kandidaat:

| Kolom | Definitie | Code (productiepariteit) |
|---|---|---|
| `lw_cos` | cos($p_{LW}$, Morgan-r2/4096-bits), met $p_{LW}$ = ensemble van FPNet-LW v2 over de spectra van de query (log1p(n_pieken)-gewicht) | `fp_probabilities` uit de V29-driver |
| `lw_cos_z`, `lw_cos_rank` | z-score en rang binnen de mid | – |
| `cas9_bi` | $\sum_s w_s\, z_m \cdot z_s$, de CAS9-30M-ep8-inbedding, gewogen over de spectra | de lus van `pad57_rescore` uit de V28-driver, met CAS9 als `bi` |
| `cas9_bi_z`, `cas9_bi_rank` | z-score en rang binnen de mid | – |
| `cas9_jepa` | $\sum_s w_s\, g(z_m, x_s) \cdot z_s$ | idem |

Daarnaast schrijft de leverancier een manifest-JSON met:
- de dekking per kolom (aandeel niet-null) en de redenen voor ontbrekende cellen;
- de hashes van de invoer, de checkpoints en de code;
- de looptijd.

**Fase 2** (na deze levering): de M8-analoogsteun (SNAS, buren met leave-one-identity-out) en de L350-bereikbaarheid (`gen_reachable`, stap, routes), met dezelfde sidecar-vorm.

## 3. Fold-veiligheid

- FPNet-LW v2 en CAS9-30M-ep8 zijn getraind zonder het fpval-cohort ($h64$ % 100 < 3) en zonder de 3.110 uitsluitingen. FPNet-LW miste daarnaast de lwft-validatiesplit.
- De leverancier **controleert per query** dat de key in (uitsluitingen ∪ fpval) valt, net als `q350_test.query_fps`. Zo niet, dan stopt hij met een fout.
- Er wordt niets geschat op de queries zelf; alleen inferentie.

## 4. Controles

| # | Controle | Drempel |
|---|---|---|
| K1 | De kolommen reproduceren de poolscores | op 20 BLIND-queries: `lw_cos`-rangen gelijk aan de LW_COS uit `lwft2_pool_test` (Spearman ≥ 0,999) |
| K2 | Dekking | ≥ 99% niet-null voor kandidaten met een parseerbare SMILES; de rest wordt verklaard |
| K3 | Fold-veiligheid | de assert slaagt voor alle groepen |
| K4 | Looptijd | gemeten per paneelbestand en gerapporteerd |

## 5. Rekenplaats

node2, CPU (de GPU's zijn bezet door de CAS9-runs). FPNet-LW en de CAS9-spectrumtoren rekenen per query; de CAS9-molecuultoren per unieke kandidaat-SMILES, met RDKit-featurisering in een pool.

## 6. Overdracht

De sidecars komen naast de panelen te staan: `panels/pXX/features_claude/`. Ze worden via de bus aan Codex en de R3-eigenaar gemeld, met het manifest. R3 beslist zelf of en hoe de kolommen in de rangschikker gaan. De poort van R3 blijft leidend.
