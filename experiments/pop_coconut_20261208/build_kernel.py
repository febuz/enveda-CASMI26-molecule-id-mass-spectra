"""Build the Kaggle CPU kernel for PREREG.md (pop damping in isomer groups, spec weighting without library evidence).

Claude, 8 December 2026. Issues #148 and #61; bus #2190, #2192 and #2196. No pandas, CPU only, internet off.
Usage: python3 build_kernel.py  ->  kaggle/casmi26-pop-coconut-test/{notebook.ipynb, kernel-metadata.json}
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLUG = 'casmi26-pop-coconut-test'


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n')}


def code(s):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s.strip('\n')}


CELLS = [
    md('''
# CASMI26: pop damping within isomer groups (#14) and spec weighting without library evidence (N1)
This notebook implements `experiments/pop_coconut_20261208/PREREG.md` (commit bfaf1e27). The prereg was registered
before any number of these variants was read.
* **Selection:** R3TRAIN.
* **Read:** R3DEV, once.
* **Secondary read:** FRESHDEV.

Labels only score a ranking; they never enter a score. CPU only, no pandas.
'''),
    code('''
import glob, hashlib, json, math, os, time
from pathlib import Path
import numpy as np
import polars as pl
T0 = time.monotonic()
R3 = sorted(glob.glob('/kaggle/input/**/r3_p0?.parquet', recursive=True))
FD = sorted(glob.glob('/kaggle/input/**/FRESHDEV_panels_FRESHDEV_p?.parquet', recursive=True))
META = [m for m in sorted(glob.glob('/kaggle/input/**/meta.parquet', recursive=True))
        if os.path.exists(os.path.join(os.path.dirname(m), 'kingdom_mask.npy'))]
assert len(R3) == 8 and len(FD) == 2 and len(META) == 1, (R3, FD, META)
OUT = Path('/kaggle/working')
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
INPUTS = {os.path.basename(p): sha(p) for p in R3 + FD + META + [os.path.join(os.path.dirname(META[0]), 'kingdom_mask.npy')]}
print(json.dumps({'polars': pl.__version__, 'inputs': {k: v[:16] for k, v in INPUTS.items()}}))
'''),
    md('''
## 1. Kingdom bits and panels
The kingdom map is loaded exactly as in `prepare_e5_full.py:93-95`: keys with at least one of the bits plant, fungus,
bacterium or animal.
'''),
    code('''
mask = np.load(os.path.join(os.path.dirname(META[0]), 'kingdom_mask.npy')).astype(np.uint8)
KM = {k: int(v) for k, v in zip(pl.read_parquet(META[0], columns=['ik14'])['ik14'], mask) if int(v) & 15}
COLS = ['_group', 'cohort', 'cond', 'cls', 'key', 'cand_key', 'label', '_zP', '_zB', '_zS', '_zR4b', '_zR4s',
        'pop_e1', '_e5', 'baseline', 'mass', 'grp_dmax_max', 'dmax']
def scan(files):
    lz = pl.scan_parquet(files)
    miss = [c for c in COLS if c not in lz.collect_schema().names()]
    assert not miss, miss
    return lz
LR, LF = scan(R3), scan(FD)
print(len(KM), 'keys with kingdom bits')
print(LR.group_by(['cohort', 'cond']).len().sort(['cohort', 'cond']).collect())
print(LF.group_by(['cohort', 'cond']).len().sort(['cohort', 'cond']).collect())
'''),
    code('''
def frame(lz, cohorts):
    return (lz.filter(pl.col('cohort').is_in(cohorts) & (pl.col('cond') == 'clean')).select(COLS)
              .sort(['_group', 'cand_key']).collect())
fd_cohorts = [c for c in LF.select('cohort').unique().collect()['cohort'].to_list() if c and c.upper().startswith('FRESH')]
DATA = {'R3TRAIN': frame(LR, ['R3TRAIN']), 'R3DEV': frame(LR, ['R3DEV']), 'FRESHDEV': frame(LF, fd_cohorts)}
def groups(df):
    if df.height == 0:
        return []
    g = df['_group'].to_list(); starts = [0] + [i for i in range(1, len(g)) if g[i] != g[i - 1]] + [len(g)]
    cols = {c: df[c].to_numpy() for c in ('label', '_zP', '_zB', '_zS', '_zR4b', '_zR4s', 'pop_e1', '_e5', 'baseline', 'mass',
                                          'grp_dmax_max', 'dmax')}
    cks, cls, key = df['cand_key'].to_list(), df['cls'].to_list(), df['key'].to_list()
    out = []
    for a, b in zip(starts[:-1], starts[1:]):
        x = {'gid': g[a], 'cls': cls[a], 'key': key[a], 'cks': cks[a:b], **{c: v[a:b].astype(np.float64) for c, v in cols.items()}}
        x['iso'] = [ix for m in np.unique(x['mass']) if len(ix := np.flatnonzero(x['mass'] == m)) > 1]
        out.append(x)
    return out
G = {k: groups(v) for k, v in DATA.items()}
assert G['R3TRAIN'] and G['R3DEV'], {k: len(v) for k, v in G.items()}
for k, v in G.items():
    gm = max(abs(float(x['grp_dmax_max'][0]) - float(np.max(x['dmax']))) for x in v)
    print(k, len(v), 'views; per class', {c: sum(1 for x in v if x['cls'] == c) for c in ('class1', 'class2', 'class3')},
          '| max |grp_dmax_max - max dmax|', round(gm, 9), '| views with grp_dmax_max < 0.5:', sum(1 for x in v if x['grp_dmax_max'][0] < .5))
'''),
    md('''
## 2. Scoring functions
* **E5:** the weighted sum of the stored per-view z-scores plus the prior term.
* **E0:** the exact M1-BIO replay (`score_v24_holdout.py:28-52`), applied to one view.
* **Reference rank:** the 1-based position of the labelled identity after sorting by score, descending, with ties
  broken by `cand_key`. RR@25 = 1/rank for ranks up to 25 and 0 otherwise. A view whose truth is absent counts as 0.
'''),
    code('''
W0 = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15}
WS = {'P': 0., 'B': 0., 'S': .5, 'R4b': 0., 'R4s': .5}
def e5(x, w=W0, pop=None):
    return sum(w[k] * x['_z' + k] for k in w) + .15 * (x['pop_e1'] if pop is None else pop)
def add_m1(sc, cks, w=.28):
    order = sorted(range(len(sc)), key=lambda i: (-sc[i], cks[i])); q = np.zeros(4)
    for rk, i in enumerate(order[:15], 1):
        m = KM.get(cks[i], 0) & 15
        if m:
            for b in range(4):
                if m & (1 << b):
                    q[b] += 1 / math.log2(rk + 1)
    if q.sum() > 0:
        q /= q.sum()
    out = np.array(sc, dtype=np.float64)
    for i in order[:150]:
        m = KM.get(cks[i], 0); k4 = m & 15
        if k4:
            cv = np.array([1. if k4 & (1 << b) else 0. for b in range(4)]); cv /= max(cv.sum(), 1.)
            r1, c1 = (float(np.clip(2 * float(q @ cv) - .35, -1, 1)), (.75 if m & (32 | 64) else .50)) if q.sum() > 0 else (.25, .40)
            out[i] += w * r1 * c1
    return out
def ref_rank(score, x):
    order = sorted(range(len(score)), key=lambda i: (-score[i], x['cks'][i]))
    return next((p for p, i in enumerate(order, 1) if x['label'][i] == 1), None)
def iso_pop(x, lam):
    pop = x['pop_e1']; out = pop.copy()
    for idx in x['iso']:
        mu = pop[idx].mean(); out[idx] = mu + lam * (pop[idx] - mu)
    return out
def e5_variant(x, lam=None, alpha=None):
    # exact shift on the stored _e5, so V0 is bit-identical to the stored input of add_m1
    s = x['_e5'].copy()
    if lam is not None:
        s = s + .15 * (iso_pop(x, lam) - x['pop_e1'])
    if alpha is not None and x['grp_dmax_max'][0] < .5:
        s = s + sum((alpha * (WS[k] - W0[k])) * x['_z' + k] for k in W0)
    return s
def variant(x, lam=None, alpha=None):
    return add_m1(e5_variant(x, lam, alpha), x['cks'])
'''),
    md('''
## 3. Parity: V0 must reproduce the stored E5 and E0
Per the prereg, nothing else is read if V0 does not match the stored `baseline` within 1e-6 on every cohort.
'''),
    code('''
PARITY = {}
for k, v in G.items():
    if not v:
        continue
    d5 = max(float(np.max(np.abs(e5(x) - x['_e5']))) for x in v)
    d0 = max(float(np.max(np.abs(variant(x) - x['baseline']))) for x in v)
    PARITY[k] = {'max_abs_e5': d5, 'max_abs_e0': d0}
print(json.dumps(PARITY))
assert all(p['max_abs_e5'] < 1e-6 and p['max_abs_e0'] < 1e-6 for p in PARITY.values()), 'parity not met: stop here'
sizes = [int((x['mass'] == m).sum()) for x in G['R3DEV'] for m in np.unique(x['mass'])]
print('R3DEV isomer groups (same float32 mass):', len(sizes), '| size > 1:', sum(s > 1 for s in sizes), '| median size', float(np.median(sizes)))
'''),
    md('''
## 4. Metrics and the selection on R3TRAIN
* **Selection score:** the mean over the three classes of MRR@25.
* **Rule:** λ* and α* are each the highest-scoring grid point with no class more than 0.005 below V0 on R3TRAIN.
'''),
    code('''
CLASSES = ('class1', 'class2', 'class3')
def ranks(v, **kw):
    return {x['gid']: ref_rank(variant(x, **kw), x) for x in v}
def rr(r):
    return 1 / r if r and r <= 25 else 0.
def metrics(v, rk):
    per = {c: [rr(rk[x['gid']]) for x in v if x['cls'] == c] for c in CLASSES}
    mrr = {c: float(np.mean(per[c])) for c in CLASSES if per[c]}
    top1 = float(np.mean([rk[x['gid']] == 1 for x in v]))
    return {'mrr': mrr, 'class_mean': float(np.mean(list(mrr.values()))), 'top1': top1,
            'n': {c: len(per[c]) for c in CLASSES}}
LAMS, ALPHAS = (.75, .5, .25, 0.), (.25, .5, .75, 1.)
TR = G['R3TRAIN']; RK_TR = {'V0': ranks(TR)}
for l in LAMS:
    RK_TR[f'A({l})'] = ranks(TR, lam=l)
for a in ALPHAS:
    RK_TR[f'B({a})'] = ranks(TR, alpha=a)
M_TR = {k: metrics(TR, v) for k, v in RK_TR.items()}
def ok(m):
    return all(m['mrr'][c] >= M_TR['V0']['mrr'][c] - .005 for c in M_TR['V0']['mrr'])
def pick(names):
    cand = [n for n in names if ok(M_TR[n])]
    return max(cand, key=lambda n: M_TR[n]['class_mean']) if cand else None
LSTAR = pick([f'A({l})' for l in LAMS]); ASTAR = pick([f'B({a})' for a in ALPHAS])
for k, m in M_TR.items():
    print(f"R3TRAIN {k:<9} class-mean {m['class_mean']:.4f} | " + ' '.join(f"{c} {m['mrr'][c]:.4f}" for c in m['mrr']) + f" | top1 {m['top1']:.4f} | allowed {ok(m)}")
print('selected:', LSTAR, ASTAR, '| seconds', round(time.monotonic() - T0, 1))
'''),
    md('''
## 5. Read on R3DEV (once) and the secondary read on FRESHDEV
* **Variants:** V0, A(λ*), B(α*) and AB (when both exist).
* **Bootstrap:** 2,000 resamples over identities `key`, seed 20261208.
* **Transparency:** every grid point is listed; the decision uses only the preselected variants.
'''),
    code('''
def kw_of(name):
    if name == 'V0':
        return {}
    if name.startswith('A('):
        return {'lam': float(name[2:-1])}
    if name.startswith('B('):
        return {'alpha': float(name[2:-1])}
    raise ValueError(name)
READ = ['V0'] + [n for n in (LSTAR, ASTAR) if n]
AB = {**kw_of(LSTAR), **kw_of(ASTAR)} if LSTAR and ASTAR else None
def read(v, names, ab):
    rk = {n: ranks(v, **kw_of(n)) for n in names}
    if ab:
        rk['AB'] = ranks(v, **ab)
    return rk
def boot(v, rk_a, rk_b, n=2000, seed=20261208):
    keys = sorted({x['key'] for x in v}); by = {k: [] for k in keys}
    for x in v:
        by[x['key']].append(x)
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        pick_ = rng.integers(0, len(keys), len(keys)); per = {c: ([], []) for c in CLASSES}
        for j in pick_:
            for x in by[keys[j]]:
                per[x['cls']][0].append(rr(rk_a[x['gid']])); per[x['cls']][1].append(rr(rk_b[x['gid']]))
        out.append(np.mean([np.mean(per[c][1]) - np.mean(per[c][0]) for c in CLASSES if per[c][0]]))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]
FIVE = {'C1-04': 'NP_RPWKGRUCXRZSSG_0|clean|class1', 'C1-10': 'NP_ZFHSKBJBODQVBX_0|clean|class1',
        'C1-01': 'NP_MQJKPEGWNLWLTK_0|clean|class1', 'C2-08': 'NP_JGHZJRVDZXSNKQ_0|clean|class2',
        'C3-04': 'NP_DKDIPDJHNARQPL_0|clean|class3'}
RESULT = {'prereg_commit': 'bfaf1e27', 'parity': PARITY, 'selected': {'lambda': LSTAR, 'alpha': ASTAR},
          'r3train': M_TR, 'inputs_sha256': INPUTS}
for cohort in ('R3DEV', 'FRESHDEV'):
    v = G[cohort]
    if not v:
        print(cohort, 'has no clean views; skipped'); continue
    rk = read(v, READ, AB); m = {n: metrics(v, r) for n, r in rk.items()}; rows = {}
    for n in rk:
        if n == 'V0':
            continue
        up = sum(1 for x in v if rk[n][x['gid']] and rk['V0'][x['gid']] and rk[n][x['gid']] < rk['V0'][x['gid']])
        dn = sum(1 for x in v if rk[n][x['gid']] and rk['V0'][x['gid']] and rk[n][x['gid']] > rk['V0'][x['gid']])
        ci = boot(v, rk['V0'], rk[n])
        d = {c: m[n]['mrr'][c] - m['V0']['mrr'][c] for c in m['V0']['mrr']}; dm = m[n]['class_mean'] - m['V0']['class_mean']
        rows[n] = {'delta_class_mean': dm, 'delta_per_class': d, 'ci95': ci, 'truth_up': up, 'truth_down': dn,
                   'recommended': bool(cohort == 'R3DEV' and dm >= .005 and ci[0] > 0 and all(val >= -.005 for val in d.values()))}
    grid = {n: metrics(v, ranks(v, **kw_of(n)))['class_mean'] for n in [f'A({l})' for l in LAMS] + [f'B({a})' for a in ALPHAS]}
    five = {c: {n: rk[n].get(g) for n in rk} for c, g in FIVE.items() if g in rk['V0']}
    RESULT[cohort] = {'metrics': m, 'vs_V0': rows, 'grid_class_mean': grid, 'five_cases': five}
    print(f'=== {cohort} ===')
    for n, mm in m.items():
        print(f"{n:<9} class-mean {mm['class_mean']:.4f} | " + ' '.join(f"{c} {mm['mrr'][c]:.4f}" for c in mm['mrr']) + f" | top1 {mm['top1']:.4f}")
    for n, r in rows.items():
        print(f"{n:<9} delta {r['delta_class_mean']:+.4f} CI95 [{r['ci95'][0]:+.4f}, {r['ci95'][1]:+.4f}] up {r['truth_up']} down {r['truth_down']} | recommended {r['recommended']}")
    print('grid (class-mean):', {k: round(val, 4) for k, val in grid.items()})
    print('five cases:', five)
'''),
    code('''
(OUT / 'pop_coconut_result.json').write_text(json.dumps(RESULT, indent=1, default=str))
print(json.dumps({'result_sha256': sha(OUT / 'pop_coconut_result.json'), 'seconds': round(time.monotonic() - T0, 1)}))
'''),
]


def main():
    nb = {'cells': CELLS, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                       'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    for i, c in enumerate(nb['cells']):
        c['id'] = f'c{i:03d}'
        if c['cell_type'] == 'code':
            compile(c['source'], f'cell{i}', 'exec')
    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(nb, indent=1) + '\n').encode(); (out / 'notebook.ipynb').write_bytes(b)
    meta = dict(id=f'develuse/{SLUG}', title='CASMI26 Pop Coconut Test', code_file='notebook.ipynb', language='python',
                kernel_type='notebook', is_private=True, enable_gpu=False, enable_tpu=False, enable_internet=False,
                dataset_sources=['develuse/casmi26-e5full-foldsafe'], competition_sources=[],
                kernel_sources=['develuse/casmi26-quantized-np-library'], model_sources=[])
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps({'status': 'BUILT', 'cells': len(nb['cells']), 'sha256': hashlib.sha256(b).hexdigest()}))


if __name__ == '__main__':
    main()
