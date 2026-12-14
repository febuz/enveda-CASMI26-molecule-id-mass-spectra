# `dj_slag v5` Finale Dossier (`SAFE` & `RiskOn`) — 14-12-2026

## 1. Samenvatting & Samenvoeging (`head14` + `PyCaret pc150` + `H2O dj_slag_v4_automl`)

| Component | Status (14-12 13:35 CET) | Rol in `dj_slag v5` | Belangrijkste uitkomst (`U0+R3DEV`, `n=1.873`) |
|---|---|---|---|
| **`dj_slag-v3`** (`e089bde0`) | Basis (`59857408` op Kaggle) | Levert 62 features + 3 LightGBM-seeds + ISDB + UltraMS + ExtLib | `0.63032` (`+0.01738` vs `E5_lock1=0.61295`) |
| **`head14`** (`XGBoost rank:ndcg`) | Gereed (`gpu0..4.json`) | 102 context-features (`90` uit `feat4` + `headbase14` `rank90`/`binary90` + context) | `0.63320` / `0.63373` (`+0.02025`–`+0.02078` vs `E5`) |
| **`PyCaret pc150`** | **Afgerond** (`461.893/461.893` rijen) | `pc150` zelf gebruikt `CatBoost` (`pandas`); daarom gesplitst in: (1) zero-pandas 5-fold `XGBClassifier` refit (`xgb_pc`) en (2) zero-pandas 5-fold `XGBRegressor` distillatie (`pc_distill`) | `pc150 + head14`: `0.63510`; **zero-pandas `head14 + 0.15*z_dist + 0.15*z_xgbpc`: `0.63469`** (`+0.02175` vs `E5`, `+0.00437` vs `v3`, `c1=+0.00087`, `c2=+0.00314`, `c3=+0.01268` vs `v3`) |
| **`H2O dj_slag_v4_automl`** | **Draait op `node2` A5000** (`PID 1427582/1436084`, `A` 45m ~28m bezig, daarna `B` 3u) | Nog niet afgerond (`fsU.parquet` / `fsV.parquet` klaar). Als `B` zijn prereg haalt (`Δ ≥ +0.005`), kan een extra `+ w_h2o * z_h2o` in een `v5.1 RiskOn`-patch | In afwachting (`~13:55` CET voor `A`, `~16:55` CET voor `B`) |

---

## 2. OOF-Evaluatie (`U0+R3DEV`, `n=1.873`) & Zero-Pandas Ablaties

- **Zero-pandas guard (`BlockPandas`):** `catboost` faalt hard op `ImportError: Blocked pandas`, terwijl `polars`, `xgboost` en `lightgbm` volledig zonder `pandas` draaien.
- **No-ISDB ablatie (`ablation_noisdb.py`, 60 features):** zonder `z_isdb` en `gap_isdb` zakt `head14` van `0.63320` naar `0.62889` (`c1=-0.00908`, `c2=-0.00373`, en ook `ans_no_isdb` lager: `+0.01445` vs `+0.01652`). De `62+28=90` features blijven dus ook in `v5-SAFE` behouden.
- **Definitieve zero-pandas mix (`wd=0.15, wx=0.15`):**
  - **vs `E5_lock1` (`0.61295`):** `mrr=0.63469` (`+0.02175`, `c1=+0.00174`, `c2=+0.00666`, `c3=+0.05824`, `keep=True`).
  - **vs `dj_slag-v3` (`0.63032`):** `mrr=0.63469` (`+0.00437`, `c1=+0.00087`, `c2=+0.00314`, `c3=+0.01268`, `keep=True`).

---

## 3. Gebouwde Artefacten & Hashes (`node2`)

- **Kaggle Dataset:** `develuse/casmi26-dj-slag-v5` (`ready`, `27` bestanden, `dj_slag_v5_receipt_sha256: 036c5d01001fb674c85b575b213793292406d661be5a4d404dcb3fb65ff3d9ae`).
  - Bevat `feat4.py`, `v5mod.py`, `lambdarank90_fold0..4.txt`, `binary90_fold0..4.txt`, `head14_fold0..4.json`, `xgb_pc_fold0..4.json`, `pc_distill_fold0..4.json`.
- **Stage-cel end-to-end test (`test_stage_dj5.py` op 40 open `U0`-moleculen, `node2` CPU, zero-pandas guard actief):**
  - `stage="10d_dj_slag_v5_safe"`, `status="OK"`, `v5_status="OK"`, `ultrams="OK"`, `isdb="OK"`, `external_spectra="OK"`, `first_place_changed=0`.
  - Totale tijd: `93.8s` (`2.34 s/mol`), waarvan `v5` extra inference slechts `~5.2s` (`~52s` per 400 moleculen op CPU).
- **Kaggle Notebooks (gepusht voor 400-moleculen commit run):**
  1. **`v5-SAFE`** (`develuse/dj-slag-v5-safe`, `version 1`): `notebook_sha256: 220ded18015458099f9076f3453e534c525be88f72d2c6d2cc25c871845ba6c1` (`393.445 bytes`), strikt rank-1 locked, zonder `R2.direct`-override.
  2. **`v5-RiskOn`** (`develuse/dj-slag-v5-riskon`, `version 1`): `notebook_sha256: 3c78956db09606c87e95e9c4b16835f17e6efc9fe940402fa87c0155bd9df782` (`393.468 bytes`), met `R2.direct` (`ext_direct >= 0.80` naar plaats 2).
