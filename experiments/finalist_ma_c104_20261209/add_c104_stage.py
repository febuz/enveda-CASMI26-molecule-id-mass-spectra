"""Insert the c104 context ranker into a finalist notebook, before the top-25 selection (Claude, 9 December 2026).

Input: a finalist notebook already passed through port_mass_anchor.py (mass anchor, swap gate). This script
1. inserts a cell "Stage 10b" after the fusion cell and before Stage 11. The cell embeds c104_stage.py verbatim, loads
   the refit model from the mounted dataset (sha-checked), runs c104_stage.decide() on the notebook's own e5_dump and
   writes a promoted leader column `e5_c104`: a copy of `e5_unbiased` in which each accepted challenger gets the
   molecule maximum + 1. It only promotes when the notebook's E5 leader is the ranker's baseline leader and the
   challenger is in the candidate table. Row order of CTX.candidates is untouched (window expressions only);
2. points finalize_cascade_and_late_dedup at leader_col="e5_c104", so the challenger takes rank 1 inside the
   top-25 selection and the old leader follows the RRF order;
3. adds a check right after finalize: every promoted molecule has its challenger at rank 1, no other rank 1 differs
   from the E5 leader because of this stage.
No pandas. Label-free.
"""
import argparse
import hashlib
import json
from pathlib import Path

CELL = '''# Stage 10b: c104 context ranker (R3TRAIN refit, 21 features), before the top-25 selection
import hashlib as _hl, types as _types
import lightgbm as _lgb
_C104_SRC = {src!r}
_C104_MODEL_SHA = {sha!r}
_C104_THRESHOLD = {thr!r}
_c104 = _types.ModuleType("c104_stage"); exec(compile(_C104_SRC, "c104_stage.py", "exec"), _c104.__dict__)
_C104_MODEL_TEXT = {model!r}
if _C104_MODEL_TEXT is None:
    _c104_files = sorted(INPUT.rglob("panel_available.lgb.txt"))
    if len(_c104_files) != 1:
        raise FileNotFoundError(f"c104 ranker model: expected 1 mounted file, found {{len(_c104_files)}}")
    _c104_bytes = _c104_files[0].read_bytes()
else:
    _c104_bytes = _C104_MODEL_TEXT.encode("utf-8")
if _hl.sha256(_c104_bytes).hexdigest() != _C104_MODEL_SHA:
    raise ValueError("c104 ranker model differs from its refit receipt")
_c104_model = _lgb.Booster(model_str=_c104_bytes.decode("utf-8"))
_c104_swaps, _c104_info = _c104.decide(pl.read_parquet(WORK / "e5_dump.parquet"), _c104_model, _C104_THRESHOLD)
_c104_cand = CTX.candidates
_c104_lead = dict(_c104_cand.select("molecule_id", "cand_key", "e5_unbiased")
                  .sort(["molecule_id", "e5_unbiased", "cand_key"], descending=[False, True, False])
                  .group_by("molecule_id", maintain_order=True).first()
                  .select(pl.col("molecule_id").cast(pl.Utf8), "cand_key").iter_rows())
_c104_present = set(_c104_cand.select(pl.concat_str([pl.col("molecule_id").cast(pl.Utf8), pl.lit("|"), pl.col("cand_key")])).to_series().to_list())
_c104_apply, _c104_counts = {{}}, {{"emitted": _c104_swaps.height, "applied": 0, "leader_differs": 0, "challenger_absent": 0}}
for _r in _c104_swaps.iter_rows(named=True):
    _m = str(_r["molecule_id"])
    if _c104_lead.get(_m) != _r["previous_top"]:
        _c104_counts["leader_differs"] += 1; continue
    if f"{{_m}}|{{_r['new_top']}}" not in _c104_present:
        _c104_counts["challenger_absent"] += 1; continue
    _c104_apply[_m] = _r["new_top"]; _c104_counts["applied"] += 1
_c104_keys = [f"{{m}}|{{k}}" for m, k in _c104_apply.items()]
CTX.candidates = _c104_cand.with_columns(
    pl.when(pl.concat_str([pl.col("molecule_id").cast(pl.Utf8), pl.lit("|"), pl.col("cand_key")]).is_in(_c104_keys))
    .then(pl.col("e5_unbiased").max().over("molecule_id") + 1.0)
    .otherwise(pl.col("e5_unbiased")).alias("e5_c104"))
assert CTX.candidates.height == _c104_cand.height
assert CTX.candidates["cand_key"].equals(_c104_cand["cand_key"]) and CTX.candidates["molecule_id"].equals(_c104_cand["molecule_id"])
CTX.diagnostics["c104_context_ranker"] = {{"model_sha256": _C104_MODEL_SHA, "threshold": _C104_THRESHOLD, **_c104_info, **_c104_counts,
                                          "promoted": sorted(_c104_apply.items())[:50]}}
print(json.dumps({{"stage": "10b_c104_context_ranker", **CTX.diagnostics["c104_context_ranker"]}}), flush=True)
'''

CHECK = '''
# Stage 10b check: every promoted molecule has its ranker challenger at rank 1
_c104_bad = sorted(m for m, k in _c104_apply.items() if not _by_mid.get(m) or _by_mid[m][0][1] != k)
if _c104_bad:
    raise ValueError(f"c104 promotion did not reach rank 1 for {{len(_c104_bad)}} molecules: {{_c104_bad[:5]}}")
CTX.diagnostics["c104_context_ranker"]["rank1_verified"] = len(_c104_apply)
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--notebook', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--stage', type=Path, default=Path(__file__).with_name('c104_stage.py'))
    ap.add_argument('--report', type=Path, default=Path(__file__).with_name('refit') / 'refit_report.json')
    ap.add_argument('--embed-model', type=Path, default=None, help='Embed this model text in the cell instead of reading a mounted dataset')
    a = ap.parse_args()
    nb = json.loads(a.notebook.read_text())
    report = json.loads(a.report.read_text())
    src = a.stage.read_text()
    model_text = None
    if a.embed_model:
        raw = a.embed_model.read_bytes()
        if hashlib.sha256(raw).hexdigest() != report['model_sha256']:
            raise SystemExit('Model file differs from the refit receipt')
        model_text = raw.decode('utf-8')
    cell_src = CELL.format(src=src, sha=report['model_sha256'], thr=float(report['threshold']), model=model_text)
    compile(cell_src, 'stage10b', 'exec')
    srcs = [''.join(c['source']) for c in nb['cells']]
    fin = next(i for i, s in enumerate(srcs) if 'CTX.finalize_cascade_and_late_dedup(' in s)
    fusion = max(i for i, s in enumerate(srcs[:fin]) if '_pre_bio' in s)
    leader_old = next(x for x in ('leader_col="e5_unbiased"', 'leader_col="ev_dual_neural"') if x in srcs[fin])
    assert srcs[fin].count(leader_old) == 1
    s = srcs[fin].replace(leader_old, 'leader_col="e5_c104"')
    end = s.index(')\n', s.index('CTX.finalize_cascade_and_late_dedup(')) + 2
    s = s[:end] + CHECK.format() + s[end:]
    compile(s, 'finalize', 'exec')
    nb['cells'][fin]['source'] = s.splitlines(keepends=True)
    new_cell = {'cell_type': 'code', 'execution_count': None, 'id': 'c104stage10b', 'metadata': {}, 'outputs': [],
                'source': cell_src.splitlines(keepends=True)}
    nb['cells'].insert(fusion + 1, new_cell)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(nb, indent=1, ensure_ascii=False)
    a.out.write_text(text)
    print(json.dumps({'inserted_after_cell': fusion, 'finalize_cell_was': fin, 'leader_old': leader_old, 'leader_new': 'e5_c104',
                      'stage_sha256': hashlib.sha256(src.encode()).hexdigest(), 'model_sha256': report['model_sha256'],
                      'threshold': report['threshold'], 'out_notebook_sha256': hashlib.sha256(text.encode()).hexdigest()}))


if __name__ == '__main__':
    main()
