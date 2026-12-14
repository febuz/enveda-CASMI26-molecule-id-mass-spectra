"""dj_slag v4-wissel stage 10d = the v3 stage cell + the place-1 swap model, arm A (PREREG_DJ_SLAG_WISSEL_20261214.md). Writes stage_cell_v4w.py."""
from pathlib import Path
import ast
H = Path(__file__).resolve().parent; s = (H.parent/"v3/stage_cell_dj.py").read_text()
def once(s, a, b): assert s.count(a) == 1, (s.count(a), a[:80]); return s.replace(a, b)
s = once(s, "# Stage 10d — dj_slag v3: the reranker after the E5 inclusions (PREREG_DJ_SLAG_V3_20261213.md).\n",
 "# Stage 10d — dj_slag v4-wissel: the v3 reranker plus a place-1 swap model (arm A of PREREG_DJ_SLAG_WISSEL_20261214.md).\n"
 "# New in v4-wissel: after the v3 order, a LightGBM model with three classes (place 1 right / challenger right / neither) looks at the v3 top 5\n"
 "# challengers with evidence per candidate (neutral losses and diagnostic ions that are in the spectrum AND match a group of the candidate).\n"
 "# A challenger goes to place 1 when p_c*(1-1/r_c) > 0.5*p_a. Never under the shield. If anything fails, the v3 order stays.\n")
s = once(s, "# E5 place 1 is never changed; a library hit", "# v3: E5 place 1 was never changed; a library hit")
s = once(s, "    import jevmod as _JM\n", "    import jevmod as _JM\n    import wisselmod as _WM\n")
s = once(s, "    _shield = _libmax[_st[:-1]] >= _F.SHIELD\n", """    _shield = _libmax[_st[:-1]] >= _F.SHIELD

    # --- 4b. v4-wissel: the place-1 swap model (arm A: never under the shield). Computed for every molecule, applied only outside the shield.
    _w_t, _w_status, _swap, _swap_blocked = time.monotonic(), "OK", np.full(len(_ids), -1), 0
    try:
        assert _ums_status == "OK" and _isdb_status == "OK" and _names == _meta["features"], "v3 path not complete: swap model off"
        _wb = [lgb.Booster(model_file=str(_adj / f"wissel_final_seed{s}.txt")) for s in (7, 8, 9)]
        _smi = np.array(_smiles, dtype=object)
        _spec = [[(np.asarray(x["mzs"], float), np.asarray(x["ints"], float), float(x["precursor_mz"])) for x in _S.get(m, [])] for m in _ids]
        _EV = _WM.evidence(_st, _score, _smi, _spec)
        _WR, _WMm = _WM.build(_st, _Xm, _names, _score, _libmax, _EV)
        assert _WR.shape[1] == _wb[0].num_feature(), f"swap model expects {_wb[0].num_feature()} columns, got {_WR.shape[1]}"
        _WP = np.mean([b.predict(_WR) for b in _wb], axis=0)
        _swap_blocked = int(((_WM.choose(_st, _WP, _WMm, np.zeros(len(_ids), dtype=bool)) >= 0) & _shield).sum())
        _swap = _WM.choose(_st, _WP, _WMm, _shield)
        _orders = [([int(_swap[_i])] + [int(x) for x in o if int(x) != int(_swap[_i])]) if _swap[_i] >= 0 else o for _i, o in enumerate(_orders)]
    except Exception as _ew:
        if not IS_RERUN:
            raise
        _w_status, _swap = f"OFF {type(_ew).__name__}: {str(_ew)[:200]}", np.full(len(_ids), -1)
    _w_s = round(time.monotonic() - _w_t, 1)
""")
s = once(s, "        assert int(_p[0]) == int(_a), \"rank-1 lock violated\"", "        assert int(_p[0]) == int(_a) or int(_p[0]) == int(_swap[_i]), \"place 1 is neither E5 nor the chosen challenger\"")
s = once(s, "pl.Series(\"shielded\", _shield[_mol]), pl.Series(\"reordered\", _applied[_mol])])", "pl.Series(\"shielded\", _shield[_mol]), pl.Series(\"reordered\", _applied[_mol]), pl.Series(\"swapped_to_place_1\", np.isin(np.arange(_d.height), _swap[(_swap >= 0) & _applied]))])")
s = once(s, "\"stage\": \"10d_dj_slag_v3\"", "\"stage\": \"10d_dj_slag_v4_wissel\"")
s = once(s, "\"first_place_changed\": 0,", "\"first_place_changed\": int(((_swap >= 0) & _applied).sum()), \"swaps_chosen\": int((_swap >= 0).sum()), \"swap_model\": _w_status, \"swap_seconds\": _w_s, \"swaps_blocked_by_shield\": _swap_blocked,")
ast.parse(s); assert not any(t in s for t in (".fit(", "lgb.train", ".backward(")); (H/"stage_cell_v4w.py").write_text(s); print("cell ok", len(s.splitlines()))
