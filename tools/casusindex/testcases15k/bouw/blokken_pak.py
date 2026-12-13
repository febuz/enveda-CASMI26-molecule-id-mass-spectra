"""Second half of blokken_node2.py (`pack`): turns the saved scores into the files that the composer in 00_index.html loads. Claude 0440f7, 12-12-2026.

Per case only the candidates that can matter are kept: the strongest ones of every score and every network, the truth, and all candidates of the
saved final lists. Of the other rows a random sample is kept with a weight, so a rank in the full pool can still be counted. Means and covariances
of all columns are over the FULL pool, so the z-normalisation in the page is exact.

<SET>.js      window.BLOKKEN("<SET>", <base64 gzip json>)          pools, keys, columns of the running version, JEV features, ranks to check against
<SET>_<V>.js  window.BLOKKEN("<SET>_<V>", ...)                     the five rankers with another fingerprint network
Every column is int16; value = int / scale."""
import base64
import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np

import blokken_node2 as B

EV = ['ev_c104_lib_t2_guard', 'ev_peel_xlib_consensus', 'ev_bruker_timstof_cal', 'ev_bit_loglik', 'ev_neighbor_net', 'ev_formula_docs', 'ev_aprior_adduct', 'ev_vt0_parent', 'ev_stability_peel', 'ev_bio5_feedback']
EVW = {'ev_c104_lib_t2_guard': 0.06, 'ev_peel_xlib_consensus': 0.09, 'ev_bruker_timstof_cal': 0.07, 'ev_bit_loglik': 0.05, 'ev_neighbor_net': 0.07, 'ev_formula_docs': 0.08, 'ev_aprior_adduct': 0.03, 'ev_vt0_parent': 0.02,
       'ev_stability_peel': 0.01, 'ev_bio5_feedback': 0.02}
W5 = np.array([.40, .20, .15, .10, .15])       # P, B, S, R4b, R4s; popularity 0.15 comes on top, unnormalised
TOP = {'mix': 110, 'variant': 45, 'one': 25, 'ev': 12}
STRATA = ((300, 36), (1000, 20), (10 ** 9, 14))      # rows that are not kept: how many are sampled per band of their best rank in the two orders of the last step
WORST = []


def zn(v):
    s = v.std()
    return (v - v.mean()) / s if s > 1e-12 else np.zeros_like(v)


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def write(path, name, obj):
    raw = gzip.compress(json.dumps(obj, separators=(',', ':')).encode(), 6, mtime=0)
    path.write_text(f'window.BLOKKEN("{name}","{base64.b64encode(raw).decode()}");\n')
    return round(path.stat().st_size / 1e6, 1)


def top(v, n):
    return np.argpartition(-v, min(n, len(v)) - 1)[:n] if len(v) > n else np.arange(len(v))


def pools(which, basis=False):
    """One dict per case with full-pool columns: Z[variant, 5, n], pop, l2, zoo, zr, ev, J, key, y and the facts of the case."""
    import polars as pl
    V = list(B.VAR)
    if which == 'U':
        ids, meta_p = B.open_cases(), B.Z4
        by = {}
        for m, s in ids.items():
            by.setdefault(s, []).append(m)
        tables = [(s, B.RUN / s / 'work/ctx_candidates_stage10.parquet', B.TMP / 'U' / f'{s}.npz', meta_p / f'{s}') for s in sorted(by)]
    else:
        tables = [('r3dev', B.R3 / 'e5_dump.parquet', None, B.Z4 / 'r3dev')]
    for name, table, scored, z4 in tables:
        t0 = time.time()
        if basis:
            scored = None
        elif scored is not None and not scored.exists():
            print(json.dumps({'overgeslagen': name, 'reden': 'nog geen netwerkscores'}), flush=True)
            continue
        mids = by[name] if which == 'U' else None
        c = pl.scan_parquet(table).with_columns(pl.col('molecule_id').cast(pl.Utf8))
        meta = pl.scan_parquet(f'{z4}_meta.parquet').with_row_index('_i')
        if mids is None:
            mids = meta.select('molecule_id').unique(maintain_order=True).collect()['molecule_id'].to_list()
        c, meta = c.filter(pl.col('molecule_id').is_in(mids)).collect(), meta.filter(pl.col('molecule_id').is_in(mids)).collect()
        L2, J = np.load(f'{z4}_L2.npy', mmap_mode='r'), np.load(f'{z4}_J.npy', mmap_mode='r')
        sc = {}
        for f in ([scored] if scored else [] if basis else sorted((B.TMP / 'R').glob('deel_*.npz'))):
            if f.exists():
                d = np.load(f)
                Zs, FP, cut = d['Z'], d['FP'], d['cut']
                for i, m in enumerate(d['ids']):
                    sc[str(m)] = (Zs[:, :, cut[i]:cut[i + 1]], FP[:, cut[i]:cut[i + 1]])
        zoo = {}
        if which == 'U':
            for (m,), g in pl.read_parquet(B.RUN / name / 'work/zoo/zoo_scores.parquet').with_columns(pl.col('molecule_id').cast(pl.Utf8)).filter(pl.col('molecule_id').is_in(mids)).group_by('molecule_id'):
                zoo[m] = {k: (s, r) for k, s, r in g.select('cand_key', 'zoo_score', 'zoo_rank').iter_rows()}
        else:
            o = np.load(B.TMP / 'r3dev_z3_oof.npy')
        M = {m: g for (m,), g in meta.group_by('molecule_id', maintain_order=True)}
        L2, J, O4 = np.asarray(L2), np.asarray(J), np.load(B.TMP / f'z4oof/{name}.npy')
        for (m,), g in c.group_by('molecule_id', maintain_order=True):
            n, mm = g.height, M[m]
            key, smi = g['cand_key'].fill_null('').to_list(), g['cand_smiles'].fill_null('').to_list()
            at = {}
            for i, k, s in zip(mm['_i'].to_list(), mm['cand_key'].to_list(), mm['cand_smiles'].to_list()):
                at.setdefault((k, s), i)
                at.setdefault(k, i)
            ix = np.array([at.get((k, s), at.get(k, -1)) for k, s in zip(key, smi)])
            assert (ix >= 0).all(), (m, 'kandidaat zonder rij in de Z4-tabel')
            l2 = L2[ix]
            base = np.stack([g['_z' + r].to_numpy() for r in B.RK]).astype(np.float64)
            if m in sc:
                Z, FP = sc[m][0].astype(np.float64), sc[m][1]
                e = float(np.abs(Z[0] - base).max()) if Z.shape[2] == n else np.inf
                assert np.isfinite(e), (m, 'andere rijen dan het notebook')
                WORST.append((e, m))         # equal intensities are sorted differently on another processor, so a few molecules get another 64th peak
                Z = Z - (Z[0] - base)        # so every network is compared with v7 on the same machine, and v7 itself is the notebook's own score
            else:
                Z, FP = base[None], None
            y = set(mm.filter(pl.col('label') > 0)['cand_key'].to_list())
            r = {'id': m, 'key': key, 'y': y, 'n': n, 'Z': np.concatenate([base[None], Z[1:]]), 'FP': FP, 'pop': g['pop_e1'].to_numpy().astype(np.float64), 'l2': zn((l2[:, 0] / 0.1 + 2.0 * l2[:, 1]).astype(np.float64)),
                 'J': np.nan_to_num(J[ix]), 'cls': mm['cls'][0], 'metric': mm['metric_key'][0], 'smi': [bool(s) for s in (g['canonical_isomeric_smiles'] if 'canonical_isomeric_smiles' in g.columns else g['output_smiles'] if 'output_smiles' in g.columns else g['cand_smiles']).fill_null('').to_list()]}
            if which == 'U':
                r['ev'] = np.stack([np.nan_to_num(g[e].to_numpy().astype(np.float64)) if e in g.columns else np.zeros(n) for e in EV])
                q = [zoo.get(m, {}).get(k) for k in key]
                r['zoo'], r['zr'] = np.array([x[0] if x else np.nan for x in q], float), np.array([x[1] if x else 0 for x in q])
                r['e5'] = g['e5_unbiased'].to_numpy().astype(np.float64)
            else:
                r['ev'] = np.zeros((0, n))
                s = o[ix]
                # rank per key as the ranker uses it: score, then E5 rank
                rk = mm['rank_e5'].to_numpy()
                ordr = np.lexsort((rk, -o[mm['_i'].to_numpy()]))
                pos, seen = {}, 0
                for j in ordr:
                    k = mm['cand_key'][int(j)]
                    if k not in pos:
                        seen += 1
                        pos[k] = seen
                r['zoo'], r['zr'] = s.astype(float), np.array([pos[k] for k in key])
                r['e5'] = g['_e5'].to_numpy().astype(np.float64)
            o4, pos = O4[mm['_i'].to_numpy()], {}                              # Z4, out of fold: the same tie rule
            assert np.isfinite(o4).all(), (m, 'geen Z4-score')
            for j in np.lexsort((mm['rank_e5'].to_numpy(), -o4)):
                pos.setdefault(mm['cand_key'][int(j)], len(pos) + 1)
            r['zoo4'], r['zr4'] = O4[ix].astype(float), np.array([pos[k] for k in key])
            yield r
        print(json.dumps({'ingelezen': name, 'seconden': round(time.time() - t0, 1)}), flush=True)


def choose(r, lists, rng):
    """Indices of the rows to keep (pool order) and the weight of every kept row for counting ranks."""
    n = r['n']
    pop = .15 * r['pop']
    mix = [zn(W5 @ z + pop) for z in r['Z']]
    w, keep = np.array([EVW[e] for e in EV]), []
    keep += [top(mix[0], TOP['mix'])] + [top(x, TOP['variant']) for x in mix[1:]] + [top(z, TOP['one']) for z in r['Z'][0]] + [top(r['pop'], 12), top(r['l2'], 40), top(.5 * mix[0] + .5 * r['l2'], 45)]
    if len(r['ev']):
        ev = .24 * mix[0] + w @ r['ev']
        keep += [top(ev, TOP['mix']), top(ev - .09 * r['ev'][1], TOP['variant'])] + [top(e, TOP['ev']) for e in r['ev'] if np.ptp(e) > 0]
    z = np.nan_to_num(r['zoo'], nan=-1e9)
    keep += [np.flatnonzero((r['zr'] > 0) & (r['zr'] <= 45)), top(zn(np.nan_to_num(r['zoo'], nan=np.nanmin(r['zoo']) if np.isfinite(r['zoo']).any() else 0.)) + mix[0], 40)]
    keep += [np.flatnonzero(r['zr4'] <= 45), top(zn(r['zoo4']) + mix[0], 40), top(.7 * mix[0] + .3 * zn(r['zoo4']), 40)]
    need = r['y'] | lists
    keep.append(np.array([i for i, k in enumerate(r['key']) if k in need], int))
    k = np.unique(np.concatenate(keep)).astype(int)
    # The last step uses the place of a row in the whole pool. The other rows are therefore sampled evenly along their rank, denser near the top
    best = np.argsort(np.argsort(-mix[0], kind='stable'), kind='stable')
    if len(r['ev']):
        best = np.minimum(best, np.argsort(np.argsort(-ev, kind='stable'), kind='stable'))
    wt = np.zeros(n)
    wt[k] = 1.
    rest, lo = np.setdiff1d(np.arange(n), k), 0
    rest = rest[np.argsort(best[rest], kind='stable')]
    for hi, m in STRATA:
        q = rest[(best[rest] >= lo) & (best[rest] < hi)]
        lo = hi
        if len(q) <= m:
            wt[q] = 1.
        else:
            step = len(q) / m
            wt[q[(np.arange(m) * step + rng.random() * step).astype(int)]] = step
    ix = np.flatnonzero(wt)
    return ix, wt[ix]


def jev_weights():
    """Weights per version and fold, fitted on the open cases without the own fold (jev_voorlopig.sh)."""
    d = B.TMP.parent / 'jev_V39cp_v2_U'
    out = {}
    for v in ('V39cp', 'V39cq', 'V39cu'):
        j = json.loads((d / f'jev_ranker_{v}.json').read_text())
        out[v] = [j['folds'][str(f)] for f in range(5)]
        out['namen'] = j['features']
    return out


def main(a):
    sys.path.insert(0, str(B.N))
    from jev.ranker import SIGN, fold_of
    out, rng, V = Path(a.out), np.random.default_rng(20261212), list(B.VAR)
    out.mkdir(parents=True, exist_ok=True)
    truth, lists, recs = {}, {}, {}
    if a.set == 'U':
        import export_node2 as E
        for v, f in E.FILES.items():
            for p in sorted(B.RUN.glob('shard_*/work/' + f)):
                for m, (s, k) in E.read_lists(p).items():
                    lists.setdefault(m, {})[v] = list(k)
        for v in ('V39cp', 'V39cq', 'V39cu'):           # JEV features of candidates beyond the top 200 of E5 that a final list pulled in
            for line in open(B.TMP.parent / f'jev_V39cp_v2_U/case_records_{v}.jsonl', encoding='utf-8'):
                r = json.loads(line)
                for x in r['candidates']:
                    recs.setdefault(r['case_id'], {})[x['key']] = [x['jev_features'].get(f, 0.0) or 0.0 for f in ('f_hc_out', 'f_hetero_viol', 'f_elem_rare', 'f_loss_support', 'f_ion_support', 'f_mass_pen', 'f_frag_cov', 'f_bond_energy', 'f_adduct_pen')] + [float(x['demote'])]
    NP = set(json.loads(Path('/media/knight2/claude-data/knight1/kaggle_input_stage_20261211/casmi26-fpnet-v7-node2-a5000-20261128/fpnet_excluded_identities.json').read_text()))      # natural products kept out of every network
    z4c = json.loads((B.TMP / 'z4oof/controle.json').read_text())
    P, cols, variants, miss = [], {k: [] for k in ('w', 'pop', 'l2', 'zoo', 'zr', 'zoo4', 'zr4', 'kid', 'pid', 'y', 'J', 'rl', 're')}, {}, 0
    place = lambda v: np.argsort(np.argsort(-v, kind='stable'), kind='stable')      # exact place in the full pool, for the two orders that were run
    Z0, EVc, mom = [], [], []
    nv = None
    for r in pools(a.set, a.basis):
        nv = len(r['Z'])
        ll = lists.get(r['id'], {})
        ix, wt = choose(r, set().union(*map(set, ll.values())) if ll else set(), rng)
        kid, pid, ks, ps = {}, {}, [], []
        for i in ix:
            k = r['key'][i] if r['smi'][i] else ''
            ks.append(kid.setdefault(k, len(kid)) if k else 65535)
            ps.append(pid.setdefault(k[:8], len(pid)))
        zz = r['zoo'].copy()
        zz = zn(np.where(np.isfinite(zz), zz, np.nanmin(zz) if np.isfinite(zz).any() else 0.))
        J = r['J'][ix].copy()
        for j, i in enumerate(ix):
            x = recs.get(r['id'], {}).get(r['key'][i])
            if x is not None:
                miss += int(np.abs(J[j] - np.array(x)).max() > 1e-3)
                J[j] = x
        z4 = zn(r['zoo4'])
        FULL = np.vstack([r['pop'], r['l2'], zz, z4, r['ev']])                   # columns that do not depend on the network
        m0 = FULL.mean(1)
        C0 = np.cov(FULL, bias=True) if r['n'] > 1 else np.zeros((len(FULL),) * 2)
        mom.append(np.r_[m0, C0[np.triu_indices(len(FULL))]])
        for v in range(nv):
            z = r['Z'][v]
            if r['n'] > 1:
                cz = np.cov(np.vstack([z, FULL]), bias=True)[:5]
            else:
                cz = np.zeros((5, 5 + len(FULL)))
            variants.setdefault(v, {'z': [], 'm': [], 'solo': []})
            variants[v]['z'].append(z[:, ix])
            variants[v]['m'].append(cz.ravel())
            if r['FP'] is not None:                                           # the network as the only ranker: rank of the truth, best row per key
                s = r['FP'][v]
                best = {}
                for k, q in zip(r['key'], s):
                    if k and (k not in best or q > best[k]):
                        best[k] = float(q)
                t = max((best[k] for k in r['y'] if k in best), default=None)
                variants[v]['solo'].append(0 if t is None else 1 + sum(q > t for q in best.values()))
        e = .24 * r['e5'] + np.array([EVW[q] for q in EV]) @ r['ev'] if len(r['ev']) else r['e5']
        for c, v in (('rl', place(r['e5'])[ix]), ('re', place(e)[ix]), ('w', wt), ('pop', r['pop'][ix]), ('l2', r['l2'][ix]), ('zoo', zz[ix]), ('zr', r['zr'][ix]), ('zoo4', z4[ix]), ('zr4', r['zr4'][ix]), ('kid', ks), ('pid', ps), ('y', [r['key'][i] in r['y'] for i in ix]), ('J', J)):
            cols[c].append(np.asarray(v))
        EVc.append(r['ev'][:, ix])
        P.append({'id': r['id'], 'n': r['n'], 'k': len(ix), 'cls': r['cls'], 'metric': r['metric'], 'fold': fold_of(r['metric']), 'np': int(r['metric'] in NP)})
    cat = {k: np.concatenate(v) for k, v in cols.items()}
    size, scale = {}, {}

    def i16(x, name):
        s = 32000 / max(1e-9, float(np.abs(x).max()))
        scale[name] = s
        return b64(np.rint(x * s).astype(np.int16))
    Z = {v: np.concatenate(d['z'], 1) for v, d in variants.items()}
    obj = {'set': a.set, 'cases': P, 'rankers': list(B.RK), 'ev': EV if a.set == 'U' else [], 'evw': EVW, 'w5': W5.tolist(), 'scale': scale, 'varianten': V[:nv],
           'z': b64(Z[0].astype(np.float32)), 'pop': b64(cat['pop'].astype(np.float32)), 'l2': i16(cat['l2'], 'l2'), 'zoo': i16(cat['zoo'], 'zoo'), 'zr': b64(np.minimum(cat['zr'], 65535).astype(np.uint16)), 'zoo4': i16(cat['zoo4'], 'zoo4'), 'zr4': b64(np.minimum(cat['zr4'], 65535).astype(np.uint16)), 'z4': z4c['arm'],
           'z4controle': {'standen': z4c['standen'], 'rang': z4c[a.set]}, 'w': b64(cat['w'].astype(np.float32)), 'rl': b64(np.minimum(cat['rl'], 65535).astype(np.uint16)), 're': b64(np.minimum(cat['re'], 65535).astype(np.uint16)),
           'kid': b64(cat['kid'].astype(np.uint16)), 'pid': b64(cat['pid'].astype(np.uint16)), 'y': b64(cat['y'].astype(np.uint8)), 'evz': b64(np.concatenate(EVc, 1).astype(np.float32)) if a.set == 'U' else '',
           'J': b64(cat['J'].astype(np.float32)), 'jev': {**jev_weights(), 'teken': [float(x) for x in SIGN]}, 'mom': b64(np.stack(mom).astype(np.float32)), 'momz': b64(np.stack(variants[0]['m']).astype(np.float32)),
           'solo': {V[v]: d['solo'] for v, d in variants.items() if d['solo'] and V[v] != 'uit'}}      # without a network all candidates tie: no rank
    for f in ('U', 'R'):
        p = B.TMP / f'score_{f}.json'
        if p.exists() and f == a.set:
            s = json.loads(p.read_text())
            obj['meting'] = {k: s[k] for k in ('grootste_verschil_met_notebook', 'net_seconden', 'spectra', 'molecules')}
    size['basis'] = write(out / f'blokken_{a.set}.js', a.set, obj)
    for v in range(1, nv):
        s = {}
        d = Z[v] - Z[0]
        q = 32000 / max(1e-9, float(np.abs(d).max()))
        size[V[v]] = write(out / f'blokken_{a.set}_{V[v]}.js', f'{a.set}_{V[v]}', {'schaal': q, 'dz': b64(np.rint(d * q).astype(np.int16)), 'momz': b64(np.stack(variants[v]['m']).astype(np.float32))})
    rec = {'set': a.set, 'cases': len(P), 'rijen_vol': sum(p['n'] for p in P), 'rijen_bewaard': len(cat['w']), 'per_case': round(len(cat['w']) / len(P), 1), 'varianten': V[:nv], 'mb': size, 'jev_kenmerk_anders_dan_record': miss,
           'v7_nagerekend': {'cases': len(WORST), 'afwijkend': sum(e > 1e-5 for e, _ in WORST), 'meer_dan_0,05': sum(e > .05 for e, _ in WORST), 'grootste_z_verschil': max((e for e, _ in WORST), default=None)}}
    (B.TMP / f'pak_{a.set}.json').write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec))
