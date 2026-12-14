"""dj_slag v5 inference module: builds X90 (feat4) + X102 (head14 context) and scores head14 + xgb_pc + pc_distill."""
from pathlib import Path
import json
import numpy as np
import lightgbm as lgb
import xgboost as xgb
import feat4 as _F4

ALL_COLS_90 = [
    "z__e5", "gap__e5", "z__zP", "gap__zP", "z__zB", "gap__zB", "z__zS", "gap__zS",
    "z__zR4b", "gap__zR4b", "z__zR4s", "gap__zR4s", "z_pop_e1", "gap_pop_e1",
    "z_baseline", "gap_baseline", "z_fp_mlp", "gap_fp_mlp",
    "z_cut_intensity_coverage", "gap_cut_intensity_coverage",
    "z_cut_match_precision", "gap_cut_match_precision",
    "z_v2_int12w", "gap_v2_int12w", "z_v2_precision", "gap_v2_precision",
    "z_loss_intensity_coverage", "gap_loss_intensity_coverage",
    "z_cas9_bi", "gap_cas9_bi", "z_cas9_jepa", "gap_cas9_jepa",
    "z_f_mass_pen", "gap_f_mass_pen", "z_f_adduct_pen", "gap_f_adduct_pen",
    "z_f_loss_support", "gap_f_loss_support", "z_f_frag_cov", "gap_f_frag_cov",
    "z_f_bond_energy", "gap_f_bond_energy", "z_ums", "gap_ums",
    "z_mass_error_ppm", "gap_mass_error_ppm", "z_jev_model", "gap_jev_model",
    "z_jev_ion", "gap_jev_ion", "z_jev_loss", "gap_jev_loss",
    "z_jev_contrast", "gap_jev_contrast", "z_jev_for", "gap_jev_for",
    "z_jev_against", "gap_jev_against", "coconut", "analog", "z_isdb", "gap_isdb",
    "e5_rank", "libmax", "isdb_raw", "ext_direct", "isdb_cov", "isdb_best",
    "z_isdb_krimp", "gap_isdb_krimp", "z_isdb_ent", "gap_isdb_ent",
    "z_isdb_expl", "gap_isdb_expl", "z_isdb_top5", "gap_isdb_top5",
    "z_isdb_buur", "gap_isdb_buur", "buur_bi", "buur_jepa", "buur_ums",
    "tan_plaats1", "tan_top5", "som_isdb_jepa", "som_isdb_bi", "som_isdb_ums",
    "min_bi_jepa_ums", "rrf", "n_top1", "n_top5"
]

def build_x90(Xm, names, st, rank, libmax, isdb, hit, smiles, isdb_all_arr):
    assert list(names) == ALL_COLS_90[:62], f"Expected 62 v3 names, got {len(names)}"
    idx = {n: i for i, n in enumerate(names)}
    n_rows = Xm.shape[0]
    X90 = np.full((n_rows, 90), np.nan, dtype=np.float32)
    X90[:, :62] = Xm
    X90[:, 62] = rank.astype(np.float32)
    X90[:, 63] = libmax.astype(np.float32)
    X90[:, 64] = isdb.astype(np.float32)
    X90[:, 65] = hit.astype(np.float32)
    col_map = {n: i for i, n in enumerate(ALL_COLS_90)}
    for a, b in zip(st[:-1], st[1:]):
        T = _F4.tanimoto(smiles[a:b])
        z_dict = {c: Xm[a:b, idx[f"z_{c}"]] for c in _F4.CH}
        blocks = _F4.columns(isdb_all_arr[a:b], T, z_dict)
        for arm, arr in blocks.items():
            arm_names = _F4.NEW[arm][0]
            for j, cn in enumerate(arm_names):
                if cn == "isdb_raw":
                    continue
                X90[a:b, col_map[cn]] = arr[:, j]
    return X90

def context_x102(X90, st, rank, isdb, z5):
    prior = -np.log(rank.astype(np.float64))
    a = z5[:, :3].mean(axis=1)
    out = np.zeros((len(z5), 7), dtype=np.float64)
    raw = np.column_stack([a + prior, z5[:, 3] + prior, z5[:, 4]])
    for u, v in zip(st[:-1], st[1:]):
        if v - u < 3:
            continue
        block = raw[u + 1 : v]
        best = np.sort(block, axis=0)[-2:]
        out[u:v] = [
            *np.diff(best, axis=0)[0],
            len(set(block.argmax(0))),
            np.isfinite(isdb[u:v]).mean(),
            np.nanstd(X90[u:v, 16]),
            float(X90[u + 1, 1]),
        ]
    X102 = np.column_stack([X90, a, z5[:, :3].std(axis=1), z5[:, 3:], z5[:, 3] - a, out]).astype(np.float32)
    offset = (prior + a).astype(np.float64)
    return X102, offset

def zscore_per_mol(st, arr):
    out = np.zeros_like(arr, dtype=np.float64)
    for a, b in zip(st[:-1], st[1:]):
        v = arr[a:b]
        s = np.std(v)
        out[a:b] = (v - np.mean(v)) / (s if s > 1e-9 else 1.0)
    return out

def score_v5(model_dir, X90, st, rank, isdb, per_seed_v3, w_dist=0.15, w_xgb=0.15):
    md = Path(model_dir)
    r90_models = [lgb.Booster(model_file=str(md / f"lambdarank90_fold{k}.txt")) for k in range(5)]
    b90_models = [lgb.Booster(model_file=str(md / f"binary90_fold{k}.txt")) for k in range(5)]
    r90 = np.mean([m.predict(X90, raw_score=True) for m in r90_models], axis=0)
    b90 = np.mean([m.predict(X90, raw_score=True) for m in b90_models], axis=0)
    z5 = np.column_stack([per_seed_v3[0], per_seed_v3[1], per_seed_v3[2], r90, b90])
    X102, offset = context_x102(X90, st, rank, isdb, z5)
    dm = xgb.DMatrix(X102, base_margin=offset)
    h14_preds = []
    for k in range(5):
        b = xgb.Booster()
        b.load_model(str(md / f"head14_fold{k}.json"))
        h14_preds.append(b.predict(dm))
    h14 = np.mean(h14_preds, axis=0)

    xgb_preds = []
    for k in range(5):
        c = xgb.XGBClassifier()
        c.load_model(str(md / f"xgb_pc_fold{k}.json"))
        xgb_preds.append(c.predict_proba(X90)[:, 1])
    z_xgb = zscore_per_mol(st, np.mean(xgb_preds, axis=0))

    dist_preds = []
    for k in range(5):
        r = xgb.XGBRegressor()
        r.load_model(str(md / f"pc_distill_fold{k}.json"))
        dist_preds.append(r.predict(X90))
    z_dist = zscore_per_mol(st, np.mean(dist_preds, axis=0))

    return h14 + w_dist * z_dist + w_xgb * z_xgb, {"h14_mean": float(h14.mean()), "z_xgb_std": float(z_xgb.std()), "z_dist_std": float(z_dist.std())}
