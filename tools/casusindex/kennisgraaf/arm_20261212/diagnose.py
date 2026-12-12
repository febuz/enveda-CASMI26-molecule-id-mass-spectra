"""After the outcome of kg_arm.py meet (12-12-2026 15:44Z). Not part of the frozen arm: explains three odd numbers (L1 -0.26, 0 reachable truths, 0 Rhea edges)."""
import glob, json, sys
import numpy as np, polars as pl
from kg_arm import O, B, KG, kenmerken, clogit, EXP
import run_exp as RE, run_exp10 as R10
from rerank_core import zs, reorder
def data(Z, st, y, m): return [(Z[a:min(b, a+25)], int(np.flatnonzero(y[a:min(b, a+25)])[0])) for i, (a, b) in enumerate(zip(st[:-1], st[1:])) if m[i] and y[a:min(b, a+25)].any()]
def obj(Q, w, l2): return sum((v := x@w)[t]-v.max()-np.log(np.exp(v-v.max()).sum()) for x, t in Q)-l2/2*w@w
def demp(Z, st, y, m, l2=10.):
    """Same objective as kg_arm.clogit (conditional logit, ridge 10), Newton with step halving."""
    Q = data(Z, st, y, m); w = np.zeros(Z.shape[1]); f = obj(Q, w, l2)
    for it in range(200):
        g = -l2*w; H = l2*np.eye(len(w))
        for x, t in Q: v = x@w; p = np.exp(v-v.max()); p /= p.sum(); e = p@x; g += x[t]-e; H += (x*p[:, None]).T@x-np.outer(e, e)
        d = np.linalg.solve(H, g); a = 1.
        while a > 1e-9 and (fn := obj(Q, w+a*d, l2)) < f: a /= 2
        w = w+a*d; f = fn
        if np.abs(g).max() < 1e-4: break
    return w, f, float(np.abs(g).max()), it
def main():
    s = RE.Set('U0'); s.kn = R10.known(s); X, st, d = kenmerken('U0'); z = lambda X: np.stack([zs(X[:, i], s.st) for i in range(X.shape[1])], 1); ZK = z(X); out = {}
    ids = s.ids; ms = np.array([s.mass[a] for a in s.st[:-1]]); o = np.argsort(ms); pn = {}
    for i, j in enumerate(o): k = [x for x in (i-1, i+1) if 0 <= x < len(o)]; pn[ids[j]] = ids[o[min(k, key=lambda x: abs(ms[o[x]]-ms[j]))]]
    XC, _, _ = kenmerken('U0', partner=pn); rng = np.random.default_rng(7)
    for a, b in zip(st[:-1], st[1:]): XC[a:b, 7:] = XC[a:b, 7:][rng.permutation(b-a)]
    R = {}
    for n, Z in (('L0', s.Z), ('L1', np.c_[s.Z, ZK]), ('LC', np.c_[s.Z, z(XC)]), ('L1 alleen buren', np.c_[s.Z, ZK[:, :7]]), ('L1 alleen bereik', np.c_[s.Z, ZK[:, 7:]])):
        r = np.zeros(s.n); info = []
        for k in range(5):
            m = (s.fold != k)&~s.kn; w0, _ = clogit(Z, s.st, s.y, m); Q = data(Z, s.st, s.y, m); w, f, g, it = demp(Z, s.st, s.y, m); info.append({'doel_oud': round(float(obj(Q, w0, 10.)), 2), 'doel_gedempt': round(float(f), 2), 'gradient': g, 'stappen': it, 'grootste_gewicht_oud': round(float(np.abs(w0).max()), 2)})
            p = np.where(np.repeat(s.kn, np.diff(s.st)), s.base, reorder(Z@w, s.st, 25)); r[s.fold == k] = s.rr(p)[s.fold == k]
        R[n] = r; out[n] = {'mrr25': round(float(r.mean()), 4), 'per_fold': info}
    for n in ('L1', 'LC', 'L1 alleen buren', 'L1 alleen bereik'): out[n]['tegen L0'] = RE.vs(R[n], R['L0'])
    B0 = np.load(O/'uitslag/K_rr.npz')['B0']; out['L0']['tegen B0'] = RE.vs(R['L0'], B0); np.savez(O/'uitslag/K_diagnose_rr.npz', ids=ids, **{k.replace(' ', '_'): v for k, v in R.items()})
    # reach: is a truth from train ever in L350F, or is that excluded by construction?
    can = dict(pl.read_parquet(O/'canoniek_U0.parquet').iter_rows()); t = pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').select('inchikey14', 'normalized_smiles').unique('inchikey14', keep='any').collect().sample(20000, seed=3)
    from kg_arm import chem_all
    c = chem_all(t['normalized_smiles'].to_list(), p=6); W = pl.DataFrame({'smiles': sorted({v[2] for v in c.values() if v[2]})}); h = 0; parts = sorted(glob.glob('/mnt/pmem1/casmi26/runs/L350F/gen1/part_*.parquet'))+sorted(glob.glob('/mnt/pmem1/casmi26/runs/L350F/gen2/part_*.parquet')); seen = set()
    for f in parts: seen |= set(pl.read_parquet(f, columns=['smiles']).join(W, on='smiles', how='semi')['smiles'])
    out['bereik'] = {'steekproef train-moleculen': W.height, 'daarvan in L350F': len(seen), 'kandidaten in L350F': pl.read_parquet(O/'bereik_U0.parquet').height, 'kandidaten': len(set(can.values()))}
    E = pl.read_parquet('/mnt/pmem1/casmi26/submit_repo/reports/bio5_m234_evidence_20261124/out/m4_rhea_edges.parquet'); kn = set(E['substrate_ik14'])|set(E['product_ik14']); nb = pl.read_parquet(O/'buren_U0.parquet'); ck = set(d['cand_key'].to_list()); tk = set(t['inchikey14'])
    out['rhea'] = {'stoffen': len(kn), 'voorbeeld sleutel kandidaat': next(iter(ck)), 'kandidaatsleutels': len(ck), 'kandidaten die in Rhea staan': len(ck&kn), 'buren': nb['ik14'].n_unique(), 'buren die in Rhea staan': len(set(nb['ik14'])&kn), 'steekproef train in Rhea': len(tk&kn)}
    (O/'uitslag/K_diagnose.json').write_text(json.dumps(out, indent=1, default=float)); print(json.dumps(out, indent=1, default=float))
if __name__ == '__main__': main()
