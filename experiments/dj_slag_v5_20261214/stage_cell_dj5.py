# Stage 10d — dj_slag v3: the reranker after the E5 inclusions (PREREG_DJ_SLAG_V3_20261213.md).
# New in v3: a learning set with natural products and, if CFG names the store, the cosine with the predicted ISDB spectrum of each candidate
# (CFM-ID 4.4.7). If ISDB fails the v2 models are used, if UltraMS fails the v1 models.
# New: the UltraMS score of every candidate (own head on frozen UltraMS-Unsupervised) and open external spectra (develuse/casmi26-extlib-v3)
# as a fixed rule: a hit >= 0.80 on the same molecule and precursor mass goes to place 2. If UltraMS fails or runs out of time, the v1 models are used.
# E5 top 250 per molecule; score = -beta * ln(E5 rank) + LightGBM over all individual models and six JEV summaries.
# E5 place 1 is never changed; a library hit >= 0.70 in the list keeps the E5 order. Inference only: every model and rule comes from the
# own dataset casmi26-dj-slag-v3 (hash-checked). All predictions and features are written to /kaggle/working/dj_slag_predictions.parquet.
def _apply_dj_slag():
    import multiprocessing
    import shutil
    from concurrent.futures import ProcessPoolExecutor
    import lightgbm as lgb
    import scipy.sparse as sp
    import torch

    _t0 = time.monotonic()
    _cfg = CFG["dj_slag"]

    _budget = [float(_cfg["budget_s"])]

    def _check_budget():
        if time.monotonic() - _t0 > _budget[0]:
            raise TimeoutError("dj_slag stage exceeded its budget")

    def _asset(marker, receipt_sha):
        root = next(p.parent for p in INPUT.rglob(marker))
        rec = next(root.glob("*receipt.json")).read_bytes()
        assert hashlib.sha256(rec).hexdigest() == receipt_sha, f"unexpected receipt: {marker}"
        for fn, h in json.loads(rec).items():
            assert hashlib.file_digest((root / fn).open("rb"), "sha256").hexdigest() == h, f"asset hash mismatch: {fn}"
        sys.path.insert(0, str(root))
        os.environ["PYTHONPATH"] = str(root) + os.pathsep + os.environ.get("PYTHONPATH", "")
        return root

    _a10 = _asset("stage10d.py", _cfg["stage10d_receipt_sha256"])
    _adj = _asset("djfeat.py", _cfg["dj_slag_receipt_sha256"])
    _av5 = _asset("v5mod.py", _cfg["dj_slag_v5_receipt_sha256"])
    import feat4 as _F4
    import v5mod as _V5
    import cas9_overlay as _CO
    import djfeat as _F
    import djparts as _DP
    import extmod as _XT
    import isdbmod as _IS
    import umsmod as _UM
    import jevmod as _JM
    import stage10d as _s10
    _meta = json.loads((_adj / "dj_slag_meta.json").read_text())
    _boosters = [lgb.Booster(model_file=str(_adj / f"dj_slag_seed{s}.txt")) for s in _meta["seeds"]]
    _jev_models = [lgb.Booster(model_file=str(_adj / f"jev_model_seed{s}.txt")) for s in _meta["seeds"]]
    _z = np.load(_adj / "jev_rules.npz")
    _s10.TOP = _F.TOP

    _cand = CTX.candidates
    _d = _s10.top(_cand)
    _mids = _d["molecule_id"].to_numpy()
    _st = _F.starts(_mids)
    _ids = _mids[_st[:-1]]
    _budget[0] = max(_budget[0], float(_cfg["budget_s_per_molecule"]) * len(_ids))
    _t = _test_df.filter(pl.col("molecule_id").is_in(_ids.tolist()))
    _workers = max(1, min(int(os.cpu_count() or 4), 8))
    _dev = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    _smiles = _d["cand_smiles"].to_list()
    _ctx = multiprocessing.get_context("spawn")

    # --- 1. JEV rule families, now over the whole list
    _S = {}
    for _r in _t.iter_rows(named=True):
        _S.setdefault(_r["molecule_id"], []).append({
            "spectrum_id": str(_r["spectrum_id"]), "precursor_mz": float(_r["precursor_mz"]), "adduct": _r["adduct"],
            "ionization_mode": _r["ionization_mode"] or "", "mzs": list(_r["ms2_mzs"] or []),
            "ints": list(_r["ms2_normalized_intensities"] or [])})
    _J = np.full((_d.height, len(_s10.JF)), np.nan)
    _at = [(m, a, min(b, a + 50)) for m, s, e in zip(_ids, _st[:-1], _st[1:]) for a, b in [(q, e) for q in range(s, e, 50)]]
    with ProcessPoolExecutor(_workers, mp_context=_ctx) as _ex:
        for (_m, _a, _b), _res in zip(_at, _ex.map(_s10.jevjob, [(_S[m], _smiles[a:b]) for m, a, b in _at], chunksize=4)):
            _J[_a:_b] = _res
            _check_budget()
    _d = _d.with_columns([pl.Series(n, _J[:, i]).fill_nan(None) for i, n in enumerate(_s10.JF)])
    _fam_s = round(time.monotonic() - _t0, 1)

    # --- 2. the kept JEV rules: structure parts of every candidate x signal states of every molecule, then the pruned rule model
    _sm = _d["cand_smiles"].unique().sort().to_list()
    _pos = {x: i for i, x in enumerate(_sm)}
    _ix = np.array([_pos[x] for x in _smiles], dtype=np.int64)
    with ProcessPoolExecutor(_workers, mp_context=_ctx) as _ex:
        _parts = [p for b in _ex.map(_DP.parts, [_sm[i:i + 500] for i in range(0, len(_sm), 500)]) for p in b]
        _check_budget()
        _Fm = [np.concatenate(x) for x in zip(*_ex.map(_s10.molfeat, [_sm[i:i + 1000] for i in range(0, len(_sm), 1000)]))]
    _P = sp.csr_matrix((np.ones(sum(map(len, _parts)), np.float32), np.concatenate(_parts), np.r_[0, np.cumsum([len(p) for p in _parts])]),
                       shape=(len(_sm), len(_z["voc"])))
    _mol = np.repeat(np.arange(len(_ids)), np.diff(_st))
    _states = _JM.states(_t, _ids.tolist(), [_z[f"c{b}"] for b in range(4)], float(_z["strong"]))
    _R = _JM.Rules(_z["part_a"], _z["part_b"], _z["s1"], _z["s2"], _z["w"], len(_z["voc"]))
    _Z, _fired = np.zeros((_d.height, len(_JM.SUMMARY))), np.zeros(_d.height, dtype=np.int32)
    for _i in range(0, len(_ids), 25):   # blocks of 25 molecules keep the rule matrix small
        _check_budget()
        _k = min(_i + 25, len(_ids))
        _a, _b = int(_st[_i]), int(_st[_k])
        _JX = _R.matrix(_P[_ix[_a:_b]], _mol[_a:_b] - _i, _states[_i:_k])
        _Z[_a:_b] = _JM.summary(_JX, _z["is_loss"], _z["is_contrast"], np.mean([b.predict(_JX) for b in _jev_models], axis=0))
        _fired[_a:_b] = np.diff(_JX.indptr)
    _d = _d.with_columns([pl.Series(n, _Z[:, i]) for i, n in enumerate(_JM.SUMMARY)] + [pl.Series("jev_rules_fired", _fired)])
    _rule_s = round(time.monotonic() - _t0 - _fam_s, 1)
    _check_budget()

    # --- 3. dual encoder (bi) and predictor head (jepa), over the whole list (skip in commit-only fast_commit mode; full in IS_RERUN LIVE)
    _fast_commit = (not IS_RERUN) and bool(_cfg.get("fast_commit_skip_slow", False))
    if _fast_commit:
        _bi, _je = np.zeros(_d.height, dtype=np.float32), np.zeros(_d.height, dtype=np.float32)
        _d = _d.with_columns(pl.Series("cas9_bi", _bi), pl.Series("cas9_jepa", _je))
        _cas_s = 0.0
        _cas_status = "SKIPPED_COMMIT"
    else:
        _cas_status = "OK"
    torch.backends.mha.set_fastpath_enabled(False)
    if not _fast_commit:
        torch.set_num_threads(int(os.cpu_count() or 4))
        _model = _CO.CAS9(17, _CO.CAS9_CFG["100M"])
        _cas_pt = _a10 / "cas9.pt"
        if _cfg.get("cas9_ext_sha256"):
            _cas_ext_p = next(INPUT.rglob("cas9_ext_manifest.json"), None)
            if _cas_ext_p and (_cas_ext_p.parent / "cas9.pt").exists():
                _cand_pt = _cas_ext_p.parent / "cas9.pt"
                assert hashlib.file_digest(_cand_pt.open("rb"), "sha256").hexdigest() == _cfg["cas9_ext_sha256"], "cas9_ext sha mismatch"
                _cas_pt = _cand_pt
        _sd = torch.load(_cas_pt, map_location="cpu", weights_only=True)
        _model.load_state_dict({k: v.float() for k, v in _sd.items()}, strict=True)
        _model.to(_dev).eval()
        _M, _V, _Pm, _X = _s10.spectra(_t, json.loads((_a10 / "adducts.json").read_text()))
    
        def _run(fn, arrays):
            args = [torch.from_numpy(x).to(_dev) for x in arrays]
            if _dev.type == "cuda":
                with torch.amp.autocast("cuda", dtype=torch.float16):
                    out = fn(*args)
            else:
                out = fn(*args)
            return out.float().cpu().numpy()
    
        with torch.inference_mode():
            _E = []
            for _i in range(0, len(_sm), 1024):
                _check_budget()
                _part = [np.unpackbits(_Fm[0][_i:_i + 1024], axis=1), np.unpackbits(_Fm[1][_i:_i + 1024], axis=1),
                         np.unpackbits(_Fm[2][_i:_i + 1024], axis=1)[:, :167], _Fm[3][_i:_i + 1024]]
                _E.append(_run(_model.encode_mol, [np.concatenate(_part, 1).astype(np.float32)]))
            _E = np.concatenate(_E)
            _Q = np.concatenate([_run(_model.encode_spec, [q[_i:_i + 256] for q in (_M, _V, _X, _Pm)]) for _i in range(0, len(_M), 256)])
            _by = {}
            for _i, _m in enumerate(_t["molecule_id"].to_list()):
                _by.setdefault(_m, []).append(_i)
            _bi, _je = np.zeros(_d.height), np.zeros(_d.height)
            for _mi, (_a, _b) in enumerate(zip(_st[:-1], _st[1:])):
                _check_budget()
                _zc, _rows = _E[_ix[_a:_b]], _by.get(_ids[_mi], [])
                for _j in _rows:
                    _bi[_a:_b] += _zc @ _Q[_j] / len(_rows)
                    _je[_a:_b] += _run(_model.predict_jepa, [_zc, np.repeat(_X[_j:_j + 1], _b - _a, axis=0)]) @ _Q[_j] / len(_rows)
        del _model
        if _dev.type == "cuda":
            torch.cuda.empty_cache()
        _d = _d.with_columns(pl.Series("cas9_bi", _bi), pl.Series("cas9_jepa", _je))
        _cas_s = round(time.monotonic() - _t0 - _fam_s - _rule_s, 1)

    # --- 3b. UltraMS score of every candidate; own time limit, v1 models as fallback
    _ums_t, _ums_status, _ums_n = time.monotonic(), "OK", 0
    _ums_limit = max(float(_cfg["ums_budget_s"]), float(_cfg["ums_budget_s_per_molecule"]) * len(_ids))

    def _check_ums():
        if time.monotonic() - _ums_t > _ums_limit:
            raise TimeoutError("UltraMS exceeded its budget")

    try:
        if _fast_commit:
            _ums_status = "SKIPPED_COMMIT"
            _d = _d.with_columns(pl.Series("ums", np.zeros(_d.height, dtype=np.float32)))
        else:
            _ums, _ums_n = _UM.score(_t, _ids, _st, _ix, _Fm, next(p.parent for p in INPUT.rglob("ultrams-*.whl")), next(p.parent for p in INPUT.rglob("uhead.pt")), _check_ums)
            _d = _d.with_columns(pl.Series("ums", _ums))
    except Exception as _eu:
        if not IS_RERUN:
            raise
        _ums_status = f"FALLBACK_V1 {type(_eu).__name__}: {str(_eu)[:200]}"
        _F.SIGNALS.pop("ums")
        _boosters = [lgb.Booster(model_file=str(_adj / f"dj_slag_v1_seed{s}.txt")) for s in _meta["seeds"]]
        _meta["features"], _meta["beta"] = _meta["features_v1"], 1.0
    _ums_s = round(time.monotonic() - _ums_t, 1)

    # --- 3c. open external spectra: best cosine with the same molecule at the same precursor mass
    _ext_t, _ext_status, _hit, _outside = time.monotonic(), "OK", np.zeros(_d.height), 0
    try:
        from numeric_contract import spectral_matrix as _sm_fn
        _xdir = next(p.parent for p in INPUT.rglob("ext_LT.npz"))
        for _fn, _h in _cfg["extlib_sha256"].items():
            assert hashlib.file_digest((_xdir / _fn).open("rb"), "sha256").hexdigest() == _h, f"asset hash mismatch: {_fn}"
        _ext = _XT.Ext(_xdir, _sm_fn)
        _keys = _d["cand_key"].to_list()
        for _mi, (_a, _b) in enumerate(zip(_st[:-1], _st[1:])):
            if time.monotonic() - _ext_t > float(_cfg["ext_budget_s"]):
                raise TimeoutError("external spectra exceeded their budget")
            _sp = [(x["mzs"], x["ints"], x["precursor_mz"], x["ionization_mode"].lower().startswith("pos")) for x in _S[_ids[_mi]]]
            _hit[_a:_b], _o = _ext.direct(_sp, _keys[_a:_b])
            _outside += int(_o >= 0.80)
        del _ext
    except Exception as _ex2:
        if not IS_RERUN:
            raise
        _ext_status, _hit = f"OFF {type(_ex2).__name__}: {str(_ex2)[:200]}", np.zeros(_d.height)
    _ext_s = round(time.monotonic() - _ext_t, 1)

    # --- 3d. ISDB: cosine with the predicted spectrum of the candidate; a candidate without one gets the list mean, so "is in ISDB" is no evidence
    _isdb_t, _isdb_status, _isdb = time.monotonic(), "OK", np.full(_d.height, np.nan)
    _Xm, _names, _, _st2, _rank, _libmax = _F.build(_d)
    if _ums_status in ("OK", "SKIPPED_COMMIT") and "isdb_sha256" in _cfg:
        try:
            _idir = next(p.parent for p in INPUT.rglob("isdb_pos.npz"))
            for _fn, _h in _cfg["isdb_sha256"].items():
                assert hashlib.file_digest((_idir / _fn).open("rb"), "sha256").hexdigest() == _h, f"asset hash mismatch: {_fn}"
            _store, _ikeys = _IS.Isdb(_idir), _d["cand_key"].to_list()
            _isdb_all_arr = np.full((_d.height, 4), np.nan)
            for _mi, (_a, _b) in enumerate(zip(_st[:-1], _st[1:])):
                if time.monotonic() - _isdb_t > float(_cfg["isdb_budget_s"]):
                    raise TimeoutError("ISDB exceeded its budget")
                _sp_is = [(x["mzs"], x["ints"], x["precursor_mz"], x["ionization_mode"].lower().startswith("pos")) for x in _S[_ids[_mi]]]
                _isdb_all_arr[_a:_b] = _F4.isdb_all(_store, _sp_is, _ikeys[_a:_b])
                _isdb[_a:_b] = _isdb_all_arr[_a:_b, 0]
            del _store
            _Xm, _names = np.c_[_Xm, _IS.columns(_st, _isdb)].astype(np.float32), _names + ["z_isdb", "gap_isdb"]
        except Exception as _ei:
            if not IS_RERUN:
                raise
            _isdb_status = f"FALLBACK_V2 {type(_ei).__name__}: {str(_ei)[:200]}"
            _boosters = [lgb.Booster(model_file=str(_adj / f"dj_slag_v2_seed{s}.txt")) for s in _meta["seeds"]]
            _meta["features"], _meta["beta"] = _meta["features_v2"], 1.0
    else:
        _isdb_status = "OFF"
    _isdb_s = round(time.monotonic() - _isdb_t, 1)

    # --- 4. the reranker: prior on the E5 rank plus the boosted trees
    assert _names == _meta["features"], "dj_slag: feature order differs from training"
    assert np.array_equal(_st2, _st)
    _per_seed = [b.predict(_Xm) for b in _boosters]
    _v3_score = _F.prior(_rank, _meta["beta"]) + np.mean(_per_seed, axis=0)
    _v5_status, _v5_info = "OFF", {}
    _v5_mode = _cfg.get("v5_mode", "SAFE")
    if _isdb_status == "OK" and _ums_status in ("OK", "SKIPPED_COMMIT"):
        try:
            _X90 = _V5.build_x90(_Xm, _names, _st, _rank, _libmax, _isdb, _hit, _smiles, _isdb_all_arr)
            _score, _v5_info = _V5.score_v5(_av5, _X90, _st, _rank, _isdb, _per_seed, w_dist=0.15, w_xgb=0.15)
            _v5_status = "OK"
        except Exception as _ev5:
            if not IS_RERUN:
                raise
            _v5_status = f"FALLBACK_V3 {type(_ev5).__name__}: {str(_ev5)[:200]}"
            _score = _v3_score
    else:
        _score = _v3_score
    _base_orders = _F.final_order(_st, _score, _libmax, _F.SHIELD)
    _w_t, _w_status, _swap, _swap_blocked = time.monotonic(), "OFF", np.full(len(_ids), -1), 0
    if _v5_mode == "RiskOn":
        _orders = _F.direct(_base_orders, _st, _hit, _libmax, _F.SHIELD)
        _ext_moved = int(sum((x != y).any() for x, y in zip(_base_orders, _orders)))
        try:
            assert _ums_status in ("OK", "SKIPPED_COMMIT") and _isdb_status == "OK" and _names == _meta["features"], "v3 path not complete: swap model off"
            import wisselmod as _WM
            _wb = [lgb.Booster(model_file=str(_adj / f"wissel_final_seed{s}.txt")) for s in (7, 8, 9)]
            _smi = np.array(_smiles, dtype=object)
            _spec = [[(np.asarray(x["mzs"], float), np.asarray(x["ints"], float), float(x["precursor_mz"])) for x in _S.get(m, [])] for m in _ids]
            _EV = _WM.evidence(_st, _v3_score, _smi, _spec)
            _WR, _WMm = _WM.build(_st, _Xm, _names, _v3_score, _libmax, _EV)
            assert _WR.shape[1] == _wb[0].num_feature(), f"swap model expects {_wb[0].num_feature()} columns, got {_WR.shape[1]}"
            _WP = np.mean([b.predict(_WR) for b in _wb], axis=0)
            _shield_tmp = _libmax[_st[:-1]] >= _F.SHIELD
            _swap_blocked = int(((_WM.choose(_st, _WP, _WMm, np.zeros(len(_ids), dtype=bool)) >= 0) & _shield_tmp).sum())
            _swap = _WM.choose(_st, _WP, _WMm, _shield_tmp)
            _orders = [([int(_swap[_i])] + [int(x) for x in o if int(x) != int(_swap[_i])]) if _swap[_i] >= 0 else o for _i, o in enumerate(_orders)]
            _w_status = "OK"
        except Exception as _ew:
            if not IS_RERUN:
                raise
            _w_status, _swap = f"OFF {type(_ew).__name__}: {str(_ew)[:200]}", np.full(len(_ids), -1)
    else:
        _orders = _base_orders
        _ext_moved = 0
    _w_s = round(time.monotonic() - _w_t, 1)
    _shield = _libmax[_st[:-1]] >= _F.SHIELD

    # --- write the new order back: the same e5_unbiased values, assigned in the new order
    _v = _d["e5_unbiased"].to_numpy().astype(np.float64)
    _new, _applied, _final_rank = _v.copy(), np.zeros(len(_ids), dtype=bool), _rank.copy()
    for _i, (_a, _b) in enumerate(zip(_st[:-1], _st[1:])):
        _p = np.asarray(_orders[_i])
        if _shield[_i] or _b - _a <= 2 or np.array_equal(_p, np.arange(_a, _b)):
            continue
        if _v[_a] < _v[_a:_b].max():
            continue   # E5 place 1 is not the exported place 1 (inserted candidate): leave the molecule as it is
        _q = np.sort(_v[_a:_b])[::-1]
        _new[_p] = np.minimum.accumulate(_q - 1e-7 * np.arange(_b - _a))
        _final_rank[_p] = np.arange(1, _b - _a + 1)
        _applied[_i] = True
        assert int(_p[0]) == int(_a) or (_v5_mode == "RiskOn" and int(_p[0]) == int(_swap[_i])), "place 1 is neither E5 nor chosen challenger"
    _out = (
        _cand.with_row_index("_i")
        .join(_d.select("molecule_id", "cand_key").with_columns(pl.Series("_n", _new)), on=["molecule_id", "cand_key"], how="left")
        .sort("_i").with_columns(pl.coalesce("_n", "e5_unbiased").alias("e5_unbiased")).drop("_i", "_n")
    )
    assert _out.height == _cand.height and _out.columns == _cand.columns and _out["e5_unbiased"].null_count() == 0

    # --- one file with every individual prediction, the JEV summaries, the model matrix (x_*) and the result
    _keep = [c for c in list(_F.SIGNALS) + ["mass_error_ppm", "library", "emax", "dmax"] + _F.JEV + ["jev_rules_fired"] + _F.FLAGS]
    _pred = _d.select(["molecule_id", "cand_key", "cand_smiles"] + _keep + ["e5_unbiased"]).with_columns(
        [pl.Series("ext_direct", _hit), pl.Series("isdb", _isdb)] + [pl.Series(f"dj_slag_seed{s}", p) for s, p in zip(_meta["seeds"], _per_seed)]
        + [pl.Series("dj_slag_score", _score), pl.Series("e5_rank", _rank), pl.Series("final_rank", _final_rank),
           pl.Series("shielded", _shield[_mol]), pl.Series("reordered", _applied[_mol])])
    _pred = _pred.hstack(pl.DataFrame(_Xm, schema=[f"x_{n}" for n in _names], orient="row"))
    _pred.write_parquet(WORK / "dj_slag_predictions.parquet", compression="zstd", compression_level=9)
    for _pc in list(WORK.rglob("__pycache__")):
        shutil.rmtree(_pc, ignore_errors=True)
    CTX.candidates = _out
    _rep = {
        "stage": f"10d_dj_slag_v5_{_v5_mode.lower()}", "status": "OK", "v5_status": _v5_status, "v5_mode": _v5_mode, "ultrams": _ums_status, "cas9": _cas_status, "ultrams_spectra": _ums_n, "ultrams_seconds": _ums_s,
        "isdb": _isdb_status, "isdb_covered": round(float(np.isfinite(_isdb).mean()), 4), "isdb_seconds": _isdb_s, "external_spectra": _ext_status, "external_hits_moved_to_place_2": _ext_moved, "external_hits_outside_list": _outside, "external_seconds": _ext_s, "device": str(_dev), "molecules": int(len(_ids)), "rows": int(_d.height), "list_length": int(_F.TOP),
        "features": len(_names), "jev_rules": int(_R.n), "beta": _meta["beta"], "shield": _F.SHIELD, "seeds": _meta["seeds"], "trained_on": _meta["trained_on"],
        "dj_slag_receipt_sha256": _cfg["dj_slag_receipt_sha256"], "shielded_molecules": int(_shield.sum()), "reordered_molecules": int(_applied.sum()),
        "first_place_changed": int(((_swap >= 0) & _applied).sum()), "swaps_chosen": int((_swap >= 0).sum()), "swap_model": _w_status, "swap_seconds": _w_s, "swaps_blocked_by_shield": _swap_blocked, "jev_family_seconds": _fam_s, "jev_rule_seconds": _rule_s, "cas9_seconds": _cas_s, "seconds": round(time.monotonic() - _t0, 1), "budget_s": round(_budget[0], 1),
    }
    CTX.stage_timings["10d_dj_slag"] = _rep["seconds"]
    CTX.diagnostics["dj_slag"] = _rep
    return _rep


try:
    DJ_SLAG = _apply_dj_slag()
except Exception as _e10d:
    if not IS_RERUN:
        raise
    DJ_SLAG = {"stage": "10d_dj_slag", "status": "FALLBACK_E5", "error": f"{type(_e10d).__name__}: {str(_e10d)[:350]}"}
    CTX.diagnostics["dj_slag"] = DJ_SLAG
print(json.dumps(DJ_SLAG))
