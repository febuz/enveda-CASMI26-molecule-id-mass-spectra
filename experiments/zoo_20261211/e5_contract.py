"""E5 column contract for the zoo reranker (Stage 10c): lineage pins, invariants and restoration of the 69 b0 columns.

Claude 0440f7, 11 December 2026. No pandas: polars + numpy only. Used offline against the training frame (self-test) and
in the notebook against CTX.candidates / e5_dump.parquet before the reranker scores.

Lineage (docs/LINEAGE_E5_69_20261211.md):
training  finalist_replay_20261209/inputs/e5_dump.parquet <- prepare_inputs.py <- joint_matrix_20261206/e5full
          (prepare_e5_full.py = C1 prepare.py 95ac464d + R3 harness panels; production_panel_parity = false)
inference casmi_final.py --e5-dump (Safe Stage 5), the E5DUMP block in the h2b branch.

Training semantics that inference must follow:
* prod == baseline exactly (the frozen frame has no BIO5 M2/M3). In production prod = baseline + the M2/M3 delta, so
  restore() feeds baseline into the prod slot.
* _e5 = 0.40 _zP + 0.20 _zB + 0.15 _zS + 0.10 _zR4b + 0.15 _zR4s + 0.15 pop_e1.
* _z<k>, st_<c>_gap, st_<c>_z, st_abs_ppm: per molecule, as in the E5DUMP block (population std, + 1e-9, NaN -> 0, ppm NaN -> 99).
Molecules without dump rows (time budget exceeded, other branch) get no rerank: the caller keeps the E5 order for them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import polars as pl

KEY = 'molecule_id'
PANEL = ['analog', 'cut_applicable', 'cut_intensity_coverage', 'cut_log_hypotheses', 'cut_match_precision', 'cut_peak_coverage',
         'cut_spectrum_count', 'cut_top10_coverage', 'dmargin', 'dmax', 'emargin', 'emax', 'fp_density', 'fp_mlp', 'fp_mlp_gap', 'hba',
         'hbd', 'heavy', 'library', 'log_candidate_count', 'logp', 'loss_intensity_coverage', 'mass', 'mass_error_ppm', 'n_ehit05',
         'n_hit05', 'n_hit07', 'rings', 'rk', 'rotatable', 'sp3', 'top1cnt', 'tpsa', 'v2_int1', 'v2_int12w', 'v2_loghyp', 'v2_loss',
         'v2_parsimony', 'v2_peak12w', 'v2_precision', 'v2_top10w']
ST_BASE = ('analog', 'dmax', 'emax', 'fp_mlp', 'v2_int12w', 'v2_loghyp', 'v2_precision')
ST = ['st_abs_ppm'] + [f'st_{c}_{k}' for c in ST_BASE for k in ('gap', 'z')]
E5_W = {'P': 0.40, 'B': 0.20, 'S': 0.15, 'R4b': 0.10, 'R4s': 0.15}
W_POP = 0.15
SCORES = [f'_{a}{k}' for k in E5_W for a in ('s', 'z')]
# exact feature order of the zoo boosters (features.json 'b0'); the self-test asserts it
B0 = (PANEL[:31] + ST + PANEL[31:] + SCORES + ['_e5', 'baseline', 'prod'])
assert len(B0) == 69 and len(set(B0)) == 69
DERIVED = ST + [f'_z{k}' for k in E5_W] + ['_e5', 'prod']   # 22 columns that restore() rebuilds from the other columns
BASE_NEEDED = [c for c in B0 if c not in DERIVED] + ['pop_e1']   # 47 + pop_e1: must come from Stage 5 itself


def _zexpr(x: pl.Expr) -> pl.Expr:
    return (x - x.mean().over(KEY)) / (x.std(ddof=0).over(KEY) + 1e-9)


def _inputs(c: str) -> list[str]:
    """Columns a derived column is rebuilt from."""
    if c == 'st_abs_ppm':
        return ['mass_error_ppm']
    if c.startswith('st_'):
        return [c[3:].rsplit('_', 1)[0]]
    if c.startswith('_z'):
        return ['_s' + c[2:]]
    if c == '_e5':
        return [f'_s{k}' for k in E5_W] + ['pop_e1']
    return ['baseline']


def derived_exprs(w_pop: float = W_POP) -> dict[str, pl.Expr]:
    """Training/E5DUMP definitions of the derived columns, as polars expressions over the dump."""
    ex = {'st_abs_ppm': pl.col('mass_error_ppm').cast(pl.Float64).fill_nan(99.).fill_null(99.).abs().cast(pl.Float32)}
    for c in ST_BASE:
        v = pl.col(c).cast(pl.Float64).fill_nan(0.).fill_null(0.)
        ex[f'st_{c}_gap'] = (v - v.max().over(KEY)).cast(pl.Float32)
        ex[f'st_{c}_z'] = _zexpr(v).cast(pl.Float32)
    for k in E5_W:
        ex[f'_z{k}'] = _zexpr(pl.col(f'_s{k}').cast(pl.Float64))
    ex['_e5'] = sum(w * _zexpr(pl.col(f'_s{k}').cast(pl.Float64)) for k, w in E5_W.items()) + w_pop * pl.col('pop_e1').cast(pl.Float64)
    ex['prod'] = pl.col('baseline').cast(pl.Float64)
    return ex


def check(df: pl.DataFrame, test_ids=None, w_pop: float = W_POP, tol: float = 1e-4) -> dict:
    """Contract check on a dump: coverage, columns, keys, invariants, stored-vs-rebuilt differences, pool size. Read-only."""
    rep: dict = {'rows': df.height, 'molecules': df[KEY].n_unique() if KEY in df.columns else 0}
    if test_ids is not None:
        have = set(df[KEY].unique().to_list()) if KEY in df.columns else set()
        rep['molecules_without_rows'] = sorted(set(test_ids) - have)
    rep['missing_columns'] = [c for c in B0 + ['pop_e1', 'cand_key'] if c not in df.columns]
    present = [c for c in B0 if c in df.columns]
    nan_all = df.select([(pl.col(c).cast(pl.Float64).is_nan() | pl.col(c).is_null()).all().alias(c) for c in present]).row(0, named=True)
    rep['all_nan_columns'] = [c for c, v in nan_all.items() if v]
    if 'cand_key' in df.columns:
        rep['duplicate_keys'] = df.height - df.select(pl.struct(KEY, 'cand_key').n_unique()).item()
    sizes = df.group_by(KEY).len()['len'].to_numpy()
    rep['pool_rows_per_molecule'] = {q: float(np.quantile(sizes, p)) for q, p in (('p05', .05), ('p50', .5), ('p95', .95), ('max', 1.))} if len(sizes) else {}
    ex = derived_exprs(w_pop)
    can = [c for c in DERIVED if c != 'prod' and c in df.columns and all(x in df.columns for x in _inputs(c))]
    diffs = {}
    if can:
        d = df.select([(pl.col(c).cast(pl.Float64) - ex[c].cast(pl.Float64)).abs().max().alias(c) for c in can]).row(0, named=True)
        diffs = {c: (None if v is None else float(v)) for c, v in d.items()}
    rep['stored_vs_rebuilt_max_abs'] = diffs
    rep['rebuilt_mismatch'] = sorted(c for c, v in diffs.items() if v is not None and v > tol)
    if {'baseline', '_e5'} <= set(df.columns):
        m1 = (df['baseline'].cast(pl.Float64) - df['_e5'].cast(pl.Float64))
        rep['m1_term'] = {'share_nonzero': float((m1.abs() > 1e-12).mean()), 'min': float(m1.min()), 'max': float(m1.max())}
    if {'prod', 'baseline'} <= set(df.columns):
        rep['prod_minus_baseline_max_abs'] = float((df['prod'].cast(pl.Float64) - df['baseline'].cast(pl.Float64)).abs().max())
    rep['pass'] = not (rep['missing_columns'] or rep['all_nan_columns'] or rep.get('duplicate_keys') or rep['rebuilt_mismatch']
                       or rep.get('molecules_without_rows'))
    return rep


def restore(df: pl.DataFrame, w_pop: float = W_POP) -> tuple[pl.DataFrame, dict]:
    """Make a production dump follow the training semantics of the 69 columns. Returns (frame, log).

    * Derived columns that are present are kept: production computes st_*, _z*, _e5 over all records of the molecule, which is
      the population training used for st_* (before its post-filters). Missing ones are rebuilt here, before the dedup.
    * prod := baseline (training has no BIO5 M2/M3).
    * Duplicate (molecule_id, cand_key): keep the row with the highest baseline, the e5full rule (prepare_e5_full.py l.166).
    """
    miss = [c for c in BASE_NEEDED if c not in df.columns]
    if miss:
        raise KeyError(f'base columns missing, cannot restore: {miss}')
    ex = derived_exprs(w_pop)
    rebuilt = [c for c in DERIVED if c != 'prod' and c not in df.columns]
    prod_gap = float((df['prod'].cast(pl.Float64) - df['baseline'].cast(pl.Float64)).abs().max()) if 'prod' in df.columns else None
    out = df.with_columns([ex[c].alias(c) for c in rebuilt] + [ex['prod'].alias('prod')])
    n0 = out.height
    out = (out.sort([KEY, 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True)
           .unique(subset=[KEY, 'cand_key'], keep='first', maintain_order=True))
    return out, {'rebuilt': rebuilt, 'prod_minus_baseline_before': prod_gap, 'duplicate_rows_dropped': n0 - out.height}


def sha256(path: Path) -> str:
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify_pins(root: Path, pins: dict) -> dict:
    """pins: {label: {'name': file name, 'sha256': hex}}. A pin holds if any file with that name under root has that hash.
    The caller disables the reranker (E5 order kept) when any pin fails: fail-safe, never fail-hard."""
    cache: dict[str, list[str]] = {}
    out = {}
    for label, p in pins.items():
        if p['name'] not in cache:
            cache[p['name']] = [sha256(f) for f in Path(root).rglob(p['name'])]
        hs = cache[p['name']]
        out[label] = 'ok' if p['sha256'] in hs else ('mismatch' if hs else 'absent')
    return out


def _selftest(dump: Path, features: Path, out: Path) -> dict:
    feats = json.loads(features.read_text())['b0']
    assert feats == B0, ('b0 order differs', [c for c in feats if c not in B0], [c for c in B0 if c not in feats])
    df = pl.read_parquet(dump, columns=[KEY, 'cand_key', 'pop_e1', *B0])
    rep = {'b0_order_equal': True, 'check_training_frame': check(df)}
    stripped = df.drop([c for c in DERIVED])   # drop the 22 derived columns, then rebuild them
    # Expected: exact for st_abs_ppm, the _z*, _e5 and prod; st_* differ only in the 155 views where training removed
    # T2-with-parent rows after computing st_* (st_confirm.py: 0 deviating views without such rows, max 1.9e-6).
    rebuilt, log = restore(stripped)
    rep['restore_log'] = log
    j = rebuilt.select(KEY, 'cand_key', *DERIVED).join(df.select(KEY, 'cand_key', *[pl.col(c).alias(c + '__ref') for c in DERIVED]),
                                                       on=[KEY, 'cand_key'], how='inner')
    assert j.height == df.height == rebuilt.height, (j.height, df.height, rebuilt.height)
    cmp = {}
    for c in DERIVED:
        ref = j[c + '__ref']
        diff = (j[c].cast(pl.Float64) - ref.cast(pl.Float64)).abs()
        rel = diff / (ref.cast(pl.Float64).abs() + 1e-6)
        cmp[c] = {'max_abs': float(diff.max()), 'p99_abs': float(diff.quantile(.99)), 'max_rel': float(rel.max()),
                  'rows_over_1e-4': int((diff > 1e-4).sum())}
    rep['rebuild_vs_stored'] = cmp
    rep['rebuild_ok'] = sorted(c for c, v in cmp.items() if v['max_abs'] <= 1e-4)
    rep['rebuild_not_ok'] = sorted(c for c, v in cmp.items() if v['max_abs'] > 1e-4)
    out.write_text(json.dumps(rep, indent=1) + '\n')
    return rep


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--selftest', action='store_true'); ap.add_argument('--dump', type=Path); ap.add_argument('--features', type=Path)
    ap.add_argument('--out', type=Path, default=Path('e5_contract_selftest.json'))
    a = ap.parse_args()
    if a.selftest:
        r = _selftest(a.dump, a.features, a.out)
        print(json.dumps({'pass_training_frame': r['check_training_frame']['pass'], 'rebuilt_mismatch': r['check_training_frame']['rebuilt_mismatch'],
                          'rebuild_not_ok': r['rebuild_not_ok'], 'pool': r['check_training_frame']['pool_rows_per_molecule'],
                          'm1': r['check_training_frame'].get('m1_term'), 'prod_gap': r['check_training_frame'].get('prod_minus_baseline_max_abs')}, indent=1))
