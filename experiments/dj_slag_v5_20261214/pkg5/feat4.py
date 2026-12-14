"""Extra features of dj_slag v4 (PREREG_DJ_SLAG_V4_20261214.md). Pure functions of one candidate list; used for training and inside the notebook."""
import numpy as np
TOL = 0.02
CH = ('cas' + '9_bi', 'cas' + '9_jepa', 'ums', 'isdb', 'fp_mlp', 'jev_model', 'f_bond_energy')
NEW = {'dekking': (['isdb_cov', 'isdb_best', 'isdb_raw'], [0, 0, 1]), 'krimp': (['z_isdb_krimp', 'gap_isdb_krimp'], [1, -1]), 'entropie': (['z_isdb_ent', 'gap_isdb_ent'], [1, -1]),
       'verklaard': (['z_isdb_expl', 'gap_isdb_expl', 'z_isdb_top5', 'gap_isdb_top5'], [1, -1, 1, -1]), 'buren': (['z_isdb_buur', 'gap_isdb_buur'], [1, -1]), 'burensteun': (['buur_bi', 'buur_jepa', 'buur_ums'], [0, 0, 0]),
       'eerste': (['tan_plaats1', 'tan_top5'], [0, 0]), 'samen': (['som_isdb_jepa', 'som_isdb_bi', 'som_isdb_ums', 'min_bi_jepa_ums'], [1, 1, 1, 1]), 'stemmen': (['rrf', 'n_top1', 'n_top5'], [1, 1, 1])}


def isdb_all(store, spectra, keys):
    """Columns: cosine (as v3), spectral entropy similarity, measured intensity explained, share of the five strongest predicted peaks found. nan without a predicted spectrum."""
    K = np.array([str(k)[:14].encode() for k in keys], 'S14'); num, den = np.zeros((len(K), 4)), np.zeros(len(K)); at = {}
    for mode, s in store.s.items():
        i = np.minimum(np.searchsorted(s['key'], K), len(s['key'])-1); c = np.flatnonzero(s['key'][i] == K); at[mode == 'pos'] = (c, s['start'][i[c]], s['start'][i[c]+1], s)
    for m, t, p, positive in spectra:
        m, t = np.asarray(m, float), np.asarray(t, float); k = np.isfinite(m) & np.isfinite(t) & (t > 0) & (m < p-1.5); m, t = m[k], t[k]; c, A, B, s = at[bool(positive)]
        if not len(m) or not len(c): continue
        o = np.argsort(m); m, t = m[o], t[o]; q = np.sqrt(t); q = q/np.linalg.norm(q); a = t/t.sum(); w = np.log1p(len(m))
        for j, x, y in zip(c, A, B):
            rm, rv = s['mz'][x:y].astype(float), s['v'][x:y].astype(float); e = np.searchsorted(m, rm); l, r = np.maximum(e-1, 0), np.minimum(e, len(m)-1); near = np.where(np.abs(m[l]-rm) <= np.abs(m[r]-rm), l, r); ok = np.abs(m[near]-rm) <= TOL
            best = np.zeros(len(m)); np.maximum.at(best, near[ok], rv[ok]); b = best**2/(rv**2).sum(); h = (a > 0) & (b > 0); f = lambda z: z*np.log2(z)
            num[j] += w*np.array([best@q/np.sqrt((rv*rv).sum()), .5*(f(a[h]+b[h])-f(a[h])-f(b[h])).sum(), a[best > 0].sum(), ok[np.argsort(-rv, kind='stable')[:5]].mean()]); den[j] += w
    return np.divide(num, den[:, None], out=np.full(num.shape, np.nan), where=den[:, None] > 0)


def zgap(v):
    """z and gap over the covered candidates; a candidate without a value gets the list mean."""
    k = np.isfinite(v); z, g = np.full(len(v), np.nan), np.full(len(v), np.nan)
    if k.any(): sd, mu, hi = v[k].std(), v[k].mean(), v[k].max(); z[:], g[:] = 0., hi-mu; z[k] = (v[k]-mu)/sd if sd > 1e-9 else 0.; g[k] = hi-v[k]
    return z, g


def tanimoto(smiles):
    from rdkit import Chem, RDLogger; from rdkit.Chem import rdFingerprintGenerator as G
    RDLogger.DisableLog('rdApp.*'); g = G.GetMorganGenerator(radius=2, fpSize=2048); F = np.zeros((len(smiles), 2048), np.float32)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None: F[i] = g.GetFingerprintAsNumPy(m)
    c = F@F.T; n = np.diag(c); return c/np.maximum(n[:, None]+n[None]-c, 1.)


def columns(I, T, z):
    """I = isdb_all, T = tanimoto, z = {channel: z column of djfeat} for one list in E5 order. Returns {arm: matrix}."""
    n = len(I); x = I[:, 0]; k = np.isfinite(x); o = {}; zi, gi = zgap(x); cov = k.mean(); nan = np.full(n, np.nan)
    o['dekking'] = np.c_[np.full(n, cov), np.full(n, x[k].max() if k.any() else np.nan), np.where(k, x, x[k].mean() if k.any() else np.nan)]
    o['krimp'] = np.c_[zi*cov, gi*cov]; o['entropie'] = np.c_[zgap(I[:, 1])]; o['verklaard'] = np.c_[(*zgap(I[:, 2]), *zgap(I[:, 3]))]
    W = T**4; W = W-np.diag(np.diag(W))
    if k.any(): fill = np.where(k, x, (W[:, k]@x[k]+.1*x[k].mean())/(W[:, k].sum(1)+.1)); o['buren'] = np.c_[zgap(fill)]
    else: o['buren'] = np.c_[nan, nan]
    o['burensteun'] = np.stack([W@np.nan_to_num(z[c])/(W.sum(1)+.1) for c in CH[:3]], 1)
    o['eerste'] = np.c_[T[:, 0], (T[:, :5].sum(1)-np.where(np.arange(n) < 5, np.diag(T), 0))/np.where(np.arange(n) < 5, max(min(n, 5)-1, 1), min(n, 5))]
    f = {c: np.nan_to_num(z[c]) for c in CH}; f['isdb'] = np.nan_to_num(zi); o['samen'] = np.c_[f['isdb']+f[CH[1]], f['isdb']+f[CH[0]], f['isdb']+f['ums'], np.minimum.reduce([f[CH[0]], f[CH[1]], f['ums']])]
    r, t1, t5 = np.zeros(n), np.zeros(n), np.zeros(n)
    for c in CH:
        if f[c].std() > 1e-9: q = (f[c][None] > f[c][:, None]+1e-12).sum(1); r += 1./(10+q); t1 += q == 0; t5 += q < 5
    o['stemmen'] = np.c_[r, t1, t5]; return {a: np.asarray(v, np.float32) for a, v in o.items()}
