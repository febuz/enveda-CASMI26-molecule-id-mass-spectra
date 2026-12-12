#!/usr/bin/env python3
"""Arm K: evidence from relations between molecules, on the E5 order (PREREG_KENNISGRAAF_ARM_20261212.md). node2, CPU.
Steps:  buren   neighbours of the 1,162 released queries in the masked train library, plus the mined formula differences (reads no outcome)
        bereik  reachability of the candidates in the L350F generation output (reads no outcome)
        meet    arms B0, KB, L0, L1 and control C on set U; writes uitslag/K.json"""
import sys, json, glob, re, time, hashlib
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np, polars as pl, scipy.sparse as sp
B = Path('/media/knight2/claude-data/knight1'); EXP = B/'experimenten_20261212'; O = B/'kennisgraaf_arm_20261212'; SHM = '/dev/shm/testcases15k'; NF, NN, KNB = 3000, 1000, 20
sys.path.insert(0, str(EXP)); POP = np.array([bin(i).count('1') for i in range(256)], np.uint8); T0 = time.monotonic()
NB = ['nb_max', 'nb_w', 'nb_top1', 'nb_rule', 'nb_iso', 'nb_cnt07', 'nb_maxs']; RC = ['rc1', 'rc2', 'rc_n']; KG = NB+RC
def log(**k): print(json.dumps({'t': round(time.monotonic()-T0), **k}, default=float), flush=True)

def counts(f):
    c = Counter()
    for e, n in re.findall(r'([A-Z][a-z]?)(\d*)', f or ''): c[e] += int(n) if n else 1
    return c
def delta(a, b):
    a, b = counts(a), counts(b); return ' '.join(f'{e}{a[e]-b[e]:+d}' for e in sorted(set(a)|set(b)) if a[e] != b[e]) or '0'
def chem(smis):
    """Per SMILES: packed Morgan fingerprint, formula, canonical SMILES without stereochemistry."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors as D
    RDLogger.DisableLog('rdApp.*'); g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048); o = []
    for s in smis:
        m = Chem.MolFromSmiles(s) if s else None
        if m is None: o.append((np.zeros(256, np.uint8), None, None)); continue
        Chem.RemoveStereochemistry(m); b = np.zeros(2048, np.uint8); b[list(g.GetFingerprint(m).GetOnBits())] = 1; o.append((np.packbits(b), D.CalcMolFormula(m), Chem.MolToSmiles(m)))
    return o
def chem_all(smis, p=28):
    smis = list(smis)
    with Pool(p) as P: return dict(zip(smis, (x for part in P.imap(chem, [smis[i:i+1000] for i in range(0, len(smis), 1000)]) for x in part)))
def tani(A, C):
    i = POP[A[:, None]&C[None]].sum(-1, dtype=np.int32); u = POP[A].sum(-1, dtype=np.int32)[:, None]+POP[C].sum(-1, dtype=np.int32)[None]-i; return np.where(u > 0, i/np.maximum(u, 1), 0.).astype(np.float32)

def vectors(t, n):
    """Sum of sqrt-intensity fragment and neutral-loss bins per row id `iid`, L2-normalised; one matrix per polarity."""
    e = t.select('iid', 'pos', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities').explode('ms2_mzs', 'ms2_normalized_intensities').drop_nulls('ms2_mzs').with_columns(pl.col('ms2_normalized_intensities').clip(0, None).sqrt().alias('w'), (pl.col('ms2_mzs')*2).floor().cast(pl.Int32).alias('fb'), ((pl.col('precursor_mz')-pl.col('ms2_mzs'))*2).floor().cast(pl.Int32).alias('nl')); out = {}
    for pos in (True, False):
        p = e.filter(pl.col('pos') == pos); f = p.filter(pl.col('fb').is_between(0, NF-1)); q = p.filter(pl.col('nl').is_between(2, NN-1))
        M = sp.csr_matrix((np.r_[f['w'].to_numpy(), q['w'].to_numpy()].astype(np.float32), (np.r_[f['iid'].to_numpy(), q['iid'].to_numpy()], np.r_[f['fb'].to_numpy(), NF+q['nl'].to_numpy()])), shape=(n, NF+NN)); r = np.sqrt(np.asarray(M.multiply(M).sum(1)).ravel()); r[r == 0] = 1; out[pos] = (sp.diags(1/r)@M).tocsr()
    return out
def excluded():
    """metric keys and raw keys of every held-out identity; only key columns are read."""
    u = pl.read_parquet(B/'testcases15k_20261212/U/U_labels.parquet', columns=['metric_key', 'inchikey14_raw']); v = pl.read_parquet(B/'testcases15k_20261212/V/V_labels.parquet', columns=['metric_key', 'inchikey14_raw']); r = pl.read_parquet(B/'zoo_20261211/inputs_prodpool/views.parquet', columns=['key'])['key'].to_list(); h = json.loads(Path('/mnt/pmem1/casmi26/src/holdout_freshdev_npdev.json').read_text())
    return {x for d in (u, v) for c in d.columns for x in d[c].to_list() if x}|set(r)|{x[:14] for x in h}
def _blok(j):
    """Amendment 1: row-wise (C order) instead of column-wise; same cosine, same exclusions."""
    LT, ok, Q, k, self_ = G_; S = (Q[j]@LT).toarray().astype(np.float32); S[:, ~ok] = -1
    if self_: S[np.arange(len(j)), j] = -1
    i = np.argpartition(-S, k, axis=1)[:, :k]; s = np.take_along_axis(S, i, 1); o = np.argsort(-s, 1, kind='stable'); return np.take_along_axis(i, o, 1), np.take_along_axis(s, o, 1)
def top(L, ok, Q, rows, k, self_=False, size=250, procs=24):
    """k nearest rows of L for the rows `rows` of Q; self_: Q is L, leave the row itself out."""
    global G_
    G_ = (L.T.tocsr(), ok, Q, k, self_)
    with Pool(procs) as P: r = list(P.imap(_blok, [rows[i:i+size] for i in range(0, len(rows), size)]))
    return np.vstack([x[0] for x in r]), np.vstack([x[1] for x in r])

def buren(which='U0'):
    ex = excluded(); cv = pl.read_parquet(B/'trackb_20261207/cv5/cv5_folds.parquet', columns=['key', 'metric14']); al = set(cv.filter(pl.col('metric14').is_in(sorted(ex))|pl.col('key').is_in(sorted(ex)))['metric14'].to_list())|ex; drop = set(cv.filter(pl.col('metric14').is_in(sorted(al)))['key'].to_list())|ex
    t = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').select('inchikey14', 'molecular_formula', 'normalized_smiles', 'precursor_mz', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities').collect(); n0 = t['inchikey14'].n_unique(); t = t.filter(~pl.col('inchikey14').is_in(sorted(drop))).with_columns((pl.col('ionization_mode').str.to_lowercase() == 'positive').alias('pos'))
    idt = t.group_by('inchikey14', maintain_order=True).agg(pl.col('molecular_formula').first(), pl.col('normalized_smiles').first()).with_row_index('iid'); n = idt.height; t = t.join(idt.select('inchikey14', 'iid'), on='inchikey14'); L = vectors(t, n); del t; ok = {p: np.diff(L[p].indptr) > 0 for p in L}; smi = idt['normalized_smiles'].to_list(); form = idt['molecular_formula'].to_list(); log(stap='bibliotheek', identiteiten=n, weggelaten=n0-n)
    rng = np.random.default_rng(20261212); P = []
    for p in (True, False):
        c = np.flatnonzero(ok[p]); c = rng.choice(c, min(15000, len(c)), replace=False)
        a, s = top(L[p], ok[p], L[p], c, 5, True); P += [(int(x), int(y)) for x, r in zip(c, a) for y in r]
    q = chem_all({smi[i] for p in P for i in p}); F = np.stack([tani(q[smi[a]][0][None], q[smi[b]][0][None])[0, 0] for a, b in P]); D = Counter(delta(form[a], form[b]) for (a, b), f in zip(P, F) if f >= .4); rules = [d for d, _ in D.most_common(201) if d != '0'][:200]
    (O/'regels.json').write_text(json.dumps({'regels': [[d, D[d]] for d in rules], 'paren': int((F >= .4).sum()), 'uit': len(P)}, indent=1)); log(stap='regels', paren=len(P), verwant=int((F >= .4).sum()), top=rules[:8])
    if which == 'U0': ids = set(pl.read_parquet(O/'kandidaten_U0.parquet', columns=['molecule_id'])['molecule_id']); S = pl.concat([pl.read_parquet(f) for f in sorted(glob.glob(SHM+'/shardsU/shard_*/test.parquet'))]).filter(pl.col('molecule_id').is_in(sorted(ids)))
    else: S = pl.read_parquet(B/'zoo_20261211/inputs_prodpool/dev_test.parquet')
    ids = S['molecule_id'].unique().sort().to_list(); k = {m: i for i, m in enumerate(ids)}; S = S.with_columns(pl.col('molecule_id').replace_strict(k, return_dtype=pl.UInt32).alias('iid'), (pl.col('ionization_mode').str.to_lowercase() == 'positive').alias('pos')); Q = vectors(S, len(ids)); R = {}
    for p in (True, False):
        j = np.flatnonzero(np.diff(Q[p].indptr) > 0)
        a, s = top(L[p], ok[p], Q[p], j, KNB)
        for x, aa, ss in zip(j, a, s): R.setdefault(int(x), []).extend(zip(ss.tolist(), aa.tolist()))
    rows = []
    for x, v in R.items():
        seen = {}
        for s, a in sorted(v, reverse=True): seen.setdefault(a, s)
        rows += [{'molecule_id': ids[x], 'plaats': i+1, 'gelijk': float(s), 'ik14': idt['inchikey14'][a], 'smiles': smi[a], 'formule': form[a]} for i, (a, s) in enumerate(list(seen.items())[:KNB])]
    pl.DataFrame(rows).write_parquet(O/f'buren_{which}.parquet'); log(stap='buren', moleculen=len(R), rijen=len(rows))

def kandidaten():
    """E5 top 100 of the released molecules with SMILES; no label is written."""
    from run_exp import Set
    s = Set('U0'); ids = s.ids.tolist(); m = pl.concat([pl.scan_parquet(f'{SHM}/runs/V39cp_v2_U/shard_{i:02d}/work/e5_dump.parquet').filter(pl.col('molecule_id').is_in(ids)).select('molecule_id', 'cand_key', 'cand_smiles').collect() for i in range(35)]).unique(['molecule_id', 'cand_key'], keep='first')
    d = s.d.select('molecule_id', 'cand_key').with_row_index('rij').join(m, on=['molecule_id', 'cand_key'], how='left', maintain_order='left'); assert d.height == s.d.height and d['cand_smiles'].null_count() == 0; d.write_parquet(O/'kandidaten_U0.parquet'); log(stap='kandidaten', moleculen=len(ids), rijen=d.height)

def _deel(f):
    return pl.read_parquet(f, columns=['smiles', 'step', 'rxn']).join(WANT, on='smiles', how='semi')
def bereik(which='U0'):
    global WANT
    d = pl.read_parquet(O/f'kandidaten_{which}.parquet'); q = chem_all(d['cand_smiles'].unique().to_list()); c = {s: v[2] for s, v in q.items()}; WANT = pl.DataFrame({'smiles': sorted({x for x in c.values() if x})}); G = Path('/mnt/pmem1/casmi26/runs/L350F'); parts = sorted(glob.glob(str(G/'gen1/part_*.parquet')))+sorted(glob.glob(str(G/'gen2/part_*.parquet')))
    from concurrent.futures import ThreadPoolExecutor   # threads: polars does not survive a fork
    with ThreadPoolExecutor(8) as P: H = pl.concat([x for x in P.map(_deel, parts) if x.height])
    H = H.group_by('smiles').agg(pl.col('step').min(), pl.len().alias('routes'), pl.col('rxn').unique().sort().head(6)); H.write_parquet(O/f'bereik_{which}.parquet'); pl.DataFrame({'cand_smiles': list(c), 'smiles': list(c.values())}).write_parquet(O/f'canoniek_{which}.parquet'); log(stap='bereik', delen=len(parts), kandidaten=WANT.height, bereikbaar=H.height)

def kenmerken(which, ids=None, partner=None):
    """KG columns per candidate row; `partner` maps a molecule to the molecule whose neighbours are used (control)."""
    d = pl.read_parquet(O/f'kandidaten_{which}.parquet').sort('rij'); nb = pl.read_parquet(O/f'buren_{which}.parquet').sort('molecule_id', 'plaats'); rules = {r for r, _ in json.loads((O/'regels.json').read_text())['regels']}; N = {k[0]: v for k, v in nb.partition_by('molecule_id', as_dict=True).items()}; q = chem_all(set(d['cand_smiles'])|set(nb['smiles'])); X = np.full((d.height, len(KG)), np.nan); mid = d['molecule_id'].to_numpy(); cs = d['cand_smiles'].to_list(); st = np.r_[0, np.flatnonzero(mid[1:] != mid[:-1])+1, len(mid)]
    for a, b in zip(st[:-1], st[1:]):
        n = N.get(partner[mid[a]] if partner else mid[a])
        if n is None: continue
        s = np.clip(n['gelijk'].to_numpy(), 0, 1); T = tani(np.stack([q[x][0] for x in cs[a:b]]), np.stack([q[x][0] for x in n['smiles']])); fn = n['formule'].to_list(); D = {f: [delta(f, g) if f else '?' for g in fn] for f in {q[x][1] for x in cs[a:b]}}; dl = [D[q[x][1]] for x in cs[a:b]]; ru = np.array([[x in rules for x in r] for r in dl]); iso = np.array([[x == '0' for x in r] for r in dl]); w = s**2
        X[a:b, 0] = T.max(1); X[a:b, 1] = T@w/max(w.sum(), 1e-9); X[a:b, 2] = T[:, 0]; X[a:b, 3] = (T*s*ru).max(1); X[a:b, 4] = (T*iso).max(1); X[a:b, 5] = (T >= .7).sum(1); X[a:b, 6] = X[a:b, 0]*s[0]
    h = {a: (s, r) for a, s, r, _ in pl.read_parquet(O/f'bereik_{which}.parquet').iter_rows()}; z = [h.get(q[x][2]) for x in cs]; X[:, 7] = [bool(v) and v[0] == 1 for v in z]; X[:, 8] = [bool(v) for v in z]; X[:, 9] = [np.log1p(v[1]) if v else 0. for v in z]; return X, st, d

def clogit(Z, st, y, m, l2=10.):
    """Conditional logit over the first 25 candidates of the molecules in m (ridge, Newton)."""
    Q = [(Z[a:min(b, a+25)], int(np.flatnonzero(y[a:min(b, a+25)])[0])) for i, (a, b) in enumerate(zip(st[:-1], st[1:])) if m[i] and y[a:min(b, a+25)].any()]; w = np.zeros(Z.shape[1])
    for _ in range(60):
        g = -l2*w; H = l2*np.eye(len(w))
        for x, t in Q: v = x@w; p = np.exp(v-v.max()); p /= p.sum(); e = p@x; g += x[t]-e; H += (x*p[:, None]).T@x-np.outer(e, e)
        d = np.linalg.solve(H, g); w += d
        if np.abs(d).max() < 1e-8: break
    return w, len(Q)
def auc_iso(x, y, mass, st):
    """Share of same-formula decoys in the top 25 that score below the truth (ties count half), averaged over molecules."""
    o = []
    for a, b in zip(st[:-1], st[1:]):
        b = min(b, a+25); t = np.flatnonzero(y[a:b])
        if len(t): t = a+t[0]; j = [i for i in range(a, b) if i != t and abs(mass[i]-mass[t]) < 1e-3 and not y[i]]; o += [np.mean((x[j] < x[t])+.5*(x[j] == x[t]))] if j else []
    o = np.array(o); r = np.random.default_rng(1); m = o[r.integers(0, len(o), (4000, len(o)))].mean(1); return {'auc': round(float(o.mean()), 4), 'ci95': [round(float(v), 4) for v in np.percentile(m, [2.5, 97.5])], 'moleculen': len(o)}

def meet():
    import run_exp as RE, run_exp10 as R10
    from rerank_core import zs, reorder, swap, pair_x, pair_on, fit_pair, PAIR
    s = RE.Set('U0'); s.kn = R10.known(s); X, st, d = kenmerken('U0'); assert (st == s.st).all() and (d['cand_key'].to_numpy() == s.d['cand_key'].to_numpy()).all(); ms = np.array([s.mass[a] for a in s.st[:-1]]); o = np.argsort(ms); pn = {}
    for i, j in enumerate(o): k = [x for x in (i-1, i+1) if 0 <= x < len(o)]; pn[s.ids[j]] = s.ids[o[min(k, key=lambda x: abs(ms[o[x]]-ms[j]))]]
    XC, _, _ = kenmerken('U0', partner=pn); rng = np.random.default_rng(7)
    for a, b in zip(st[:-1], st[1:]): XC[a:b, 7:] = XC[a:b, 7:][rng.permutation(b-a)]
    z = lambda X: np.stack([zs(X[:, i], s.st) for i in range(X.shape[1])], 1); ZK, ZC = z(X), z(XC)
    def pairarm(Z):
        a = s.st[:-1]; x = pair_x(Z, s.st, 1); has = s.st[1:]-a > 1; u = s.y[a]&has; l = np.zeros(s.n, bool); l[has] = s.y[a[has]+1]; use = (u^l)&~s.kn; on = np.zeros(s.n, bool)
        for k in range(5): w = fit_pair(x[use&(s.fold != k)], l[use&(s.fold != k)].astype(float)); on[s.fold == k] = pair_on(x, w)[s.fold == k]
        return s.rr(swap(s.base, s.st, 1, on&~s.kn)), fit_pair(x[use], l[use].astype(float)), int(use.sum())
    def lijst(Z):
        r = np.zeros(s.n)
        for k in range(5): w, _ = clogit(Z, s.st, s.y, (s.fold != k)&~s.kn); p = np.where(np.repeat(s.kn, np.diff(s.st)), s.base, reorder(Z@w, s.st, 25)); r[s.fold == k] = s.rr(p)[s.fold == k]
        w, n = clogit(Z, s.st, s.y, ~s.kn); return r, w, n
    B0, wB, nB = pairarm(s.Z); ref = json.loads((EXP/'uitslag/10.json').read_text())['armen']['B']['mrr25']; assert abs(B0.mean()-ref) < 6e-5, ('arm B niet gereproduceerd', B0.mean(), ref)
    KB, wK, nK = pairarm(np.c_[s.Z, ZK]); C, _, _ = pairarm(np.c_[s.Z, ZC]); L0, w0, n0 = lijst(s.Z); L1, w1, n1 = lijst(np.c_[s.Z, ZK]); LC, _, _ = lijst(np.c_[s.Z, ZC]); arms = {'E': s.E, 'B0': B0, 'KB': KB, 'L0': L0, 'L1': L1, 'C paar': C, 'C lijst': LC}; best = max(('B0', 'L0'), key=lambda k: arms[k].mean()); h1, h2 = RE.vs(KB, B0), RE.vs(L1, arms[best])
    ps = sorted([h1['p'], h2['p']]); holm = lambda h: h['p'] <= (.025 if h['p'] == ps[0] else .05) and (h['p'] == ps[0] or ps[0] <= .025); ok = {'KB': h1['delta'] >= .003 and h1['ci95'][0] > 0 and holm(h1), 'L1': h2['delta'] >= .003 and h2['ci95'][0] > 0 and holm(h2)}
    res = {'experiment': 'K kennisgraafbewijs', 'primair': {'arm': 'KB', 'tegen': 'B0', **h1}, 'tweede': {'arm': 'L1', 'tegen': best, **h2}, 'poort_gehaald': ok, 'controle': {'C paar tegen B0': RE.vs(C, B0), 'C lijst tegen L0': RE.vs(LC, L0)}, 'armen': {k: RE.arm(s, v) for k, v in arms.items()}, 'poort_houdt_E5': int(s.kn.sum()), 'los_onderscheid_isomeren': {c: auc_iso(np.nan_to_num(X[:, i]), s.y, s.mass, s.st) for i, c in enumerate(KG)} | {c: auc_iso(np.nan_to_num(s.d[c].to_numpy().astype(float)), s.y, s.mass, s.st) for c in ('analog', 'emax', 'dmax', 'fp_mlp', '_e5')}, 'dekking': {c: round(float(np.isfinite(X[:, i]).mean()), 3) for i, c in enumerate(KG)} | {'rc2 aandeel kandidaten': round(float(X[:, 8].mean()), 4), 'rc2 aandeel waarheden': round(float(X[s.y, 8].mean()), 4)}, 'model': {'kenmerken': PAIR+KG, 'paar': wK.tolist(), 'lijst': w1.tolist(), 'n': [nB, nK, n0, n1]}, 'sha256': {f: hashlib.sha256((O/f).read_bytes()).hexdigest() for f in ('kg_arm.py', 'PREREG_KENNISGRAAF_ARM_20261212.md', 'regels.json', 'buren_U0.parquet', 'bereik_U0.parquet')}, 'utc': time.strftime('%FT%TZ', time.gmtime())}
    res['tellingen'] = tellingen(s); (O/'uitslag').mkdir(exist_ok=True); (O/'uitslag/K.json').write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float)); np.savez(O/'uitslag/K_rr.npz', ids=s.ids, **{k.replace(' ', '_'): v for k, v in arms.items()}); print(json.dumps({k: v for k, v in res.items() if k != 'model'}, indent=1, ensure_ascii=False, default=float))

def tellingen(s):
    """Two counts on released molecules: reachable missing truths (T2_x) and discriminating Rhea edges."""
    lab = dict(pl.scan_parquet(B/'testcases15k_20261212/U/U_labels.parquet').filter(pl.col('molecule_id').is_in(s.ids.tolist())).select('molecule_id', 'smiles_truth').collect().iter_rows()); inpool = set()
    for i in range(35): inpool |= set(pl.scan_parquet(f'{SHM}/runs/V39cp_v2_U/shard_{i:02d}/work/e5_dump.parquet').select('molecule_id', 'cand_key').join(pl.LazyFrame({'molecule_id': s.ids.tolist(), 'cand_key': s.key}), on=['molecule_id', 'cand_key'], how='semi').collect()['molecule_id'])
    mis = [m for m in s.ids if m not in inpool]; nb = pl.read_parquet(O/'buren_U0.parquet'); N = {k[0]: v for k, v in nb.partition_by('molecule_id', as_dict=True).items()}; rules = {r for r, _ in json.loads((O/'regels.json').read_text())['regels']}; q = chem_all({lab[m] for m in mis}|{x for m in mis if m in N for x in N[m]['smiles']}); r5 = iso = 0
    for m in mis:
        if m not in N: continue
        t = tani(q[lab[m]][0][None], np.stack([q[x][0] for x in N[m]['smiles']]))[0]; dl = [delta(q[lab[m]][1], f) for f in N[m]['formule']]; r5 += any(a >= .5 and x in rules for a, x in zip(t, dl)); iso += any(a >= .5 and x == '0' for a, x in zip(t, dl))
    E = pl.read_parquet('/mnt/pmem1/casmi26/submit_repo/reports/bio5_m234_evidence_20261124/out/m4_rhea_edges.parquet'); c = [x for x in E.columns if 'ik14' in x.lower()][:2]; ed = set(zip(E[c[0]].to_list(), E[c[1]].to_list())); ed |= {(b, a) for a, b in ed}; kk = s.d['cand_key'].to_numpy(); bad = dis = anyc = 0
    for i, (a, b) in enumerate(zip(s.st[:-1], s.st[1:])):
        y = np.flatnonzero(s.y[a:b]); nn = N.get(s.ids[i])
        if nn is None: continue
        f = lambda k: any((k, x) in ed for x in nn['ik14']); anyc += any(f(x) for x in kk[a:min(b, a+25)])
        if len(y) and y[0] > 0: bad += 1; dis += f(kk[a+y[0]]) and not f(kk[a])
    return {'waarheid niet in de pool': len(mis), 'daarvan met buur, bekend formuleverschil en Tanimoto >= 0,5': r5, 'daarvan met isomere buur en Tanimoto >= 0,5': iso, 'Rhea-kanten': len(ed)//2, 'moleculen met een Rhea-kant in de top 25': anyc, 'verkeerde eerste plaats met waarheid in top 100': bad, 'daarvan onderscheiden door een Rhea-kant': int(dis)}

if __name__ == '__main__':
    O.mkdir(exist_ok=True); a = sys.argv[1:]; {'kandidaten': kandidaten, 'buren': buren, 'bereik': bereik, 'meet': meet}[a[0]](*a[1:])
