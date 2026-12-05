"""Off-node2 FRESHDEV screening harness on Kaggle CPU (Claude 03-12; AUDIT e135104). Parity arms only:
P0 = sc (V26e base), P1 = P0 + 0.28*(m2+m3) (BIO5, driver formulas, top-150 by sc), P2 = P1 + 0.20*z(ln(1+syn)) (K2; z over the group's top-60).
Metric as the node2 harness: RR@25 per group (ties by cand_key), mean per (key, cls), W_COMP sum over present classes; paired bootstrap per class."""
import hashlib, json, math, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np
import polars as pl

t0 = time.time(); INP = Path('/kaggle/input'); OUT = Path('/kaggle/working'); SEED = 20261124
W_COMP = {'class1': .25, 'class2': .20, 'class3': .55}
f = lambda name: next(INP.rglob(name))
base_p, m2_p, m3_p, kn_p = f('v35_base.parquet'), f('m2_enzyme_orthology.parquet'), f('m3_molecule_alphafold.parquet'), f('knownness_syn_ik14.parquet')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
SH = {'v35_base.parquet': 'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba', 'm2_enzyme_orthology.parquet': 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c',
      'm3_molecule_alphafold.parquet': '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01', 'knownness_syn_ik14.parquet': 'dad49a04bd2a52022865cd18ee94d8c723fb3e0202262e3789fc3fef919f8b9c'}
for p in (base_p, m2_p, m3_p, kn_p):
    assert sha(p) == SH[p.name], (p.name, sha(p))
d = pl.read_parquet(base_p).sort(['gid', 'rank'])
m2, m3 = {}, {}
for r_ in pl.read_parquet(m2_p).iter_rows(named=True):   # driver formula (v39e_diag.py)
    hub = bool(r_['is_hub_cofactor']); ne = int(r_['n_sprot_enzymes']); sec = 1.0 if r_['is_secondary_metab_ec'] else 0.0
    m2[r_['ik14']] = (math.tanh(0.30*math.log1p(ne) + 0.35*sec) if not hub else 0.10) * ((0.85 if ne > 0 else 0.55) if not hub else 0.15)
for r_ in pl.read_parquet(m3_p).iter_rows(named=True):
    sq = float(r_['max_global_plddt'])/100.0 * (0.5 + 0.5*float(r_['max_frac_plddt_very_high'])); pb = 0.0
    if r_['has_afill_pocket'] and r_['min_afill_local_rmsd'] is not None:
        pb = 0.35*math.exp(-max(float(r_['min_afill_local_rmsd']), 0.0))/(1.0 + 0.25*max(int(r_['min_afill_clash_count'] or 0), 0))
    m3[r_['ik14']] = min(max(sq*0.65 + pb, 0.0), 1.0) * (0.90 if r_['has_afill_pocket'] else 0.65)
keys = d['cand_key'].unique().to_list()
kn = dict(pl.scan_parquet(kn_p).select('ik14', 'syn').filter(pl.col('ik14').is_in(keys)).collect().iter_rows())
gids, cks, cls_, lab, sc = d['gid'].to_list(), d['cand_key'].to_list(), d['cls'].to_list(), d['label'].to_numpy(), d['sc'].to_numpy().astype(np.float64)
by = defaultdict(list)
for i, g in enumerate(gids):
    by[g].append(i)
bio = np.zeros(len(sc)); zk = np.zeros(len(sc))
for g, idx in by.items():
    for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]:
        bio[i] = 0.28*(m2.get(cks[i], 0.0) + m3.get(cks[i], 0.0))
    fv = np.log1p(np.asarray([float(kn.get(cks[i], 0)) for i in idx]))
    zk[idx] = (fv - fv.mean())/(fv.std() + 1e-9)
ARMS = {'P0': sc, 'P1': sc + bio, 'P2': sc + bio + 0.20*zk}
key_of = {g: (d['key'][idx[0]], cls_[idx[0]]) for g, idx in by.items()}

def rr_keys(s):
    per = defaultdict(list)
    for g, idx in by.items():
        order = sorted(idx, key=lambda i: (-s[i], cks[i])); r = 0.0
        for k, i in enumerate(order[:25]):
            if lab[i] == 1:
                r = 1.0/(k+1); break
        per[key_of[g]].append(r)
    return {kc: float(np.mean(v)) for kc, v in per.items()}

R = {a: rr_keys(s) for a, s in ARMS.items()}
rng = np.random.default_rng(SEED)

def paired(a, b, boot=4000):
    ks = sorted(R[a]); byc = defaultdict(list)
    for kc in ks:
        byc[kc[1]].append(R[a][kc] - R[b][kc])
    pres = [c for c in W_COMP if byc.get(c)]; arr = {c: np.asarray(byc[c]) for c in pres}
    bt = np.asarray([sum(W_COMP[c]*rng.choice(arr[c], len(arr[c])).mean() for c in pres) for _ in range(boot)])
    return {'d_wcomp': round(sum(W_COMP[c]*float(arr[c].mean()) for c in pres), 5), 'lo90': round(float(np.quantile(bt, .05)), 5), 'hi90': round(float(np.quantile(bt, .95)), 5),
            'd_class': {c: round(float(arr[c].mean()), 5) for c in pres}, 'n': {c: len(arr[c]) for c in pres}}

rep = {'what': 'Kaggle top-60 FRESHDEV proxy parity (AUDIT e135104)', 'inputs_sha256': SH, 'groups': len(by), 'knownness_keys_found': len(kn), 'candidates': len(keys),
       'bio5_nonzero_share': round(float((bio > 0).mean()), 4),
       'wcomp_level': {a: round(sum(W_COMP[c]*float(np.mean([v for kc, v in R[a].items() if kc[1] == c])) for c in ('class2', 'class3')), 5) for a in ARMS},
       'P1_vs_P0': paired('P1', 'P0'), 'P2_vs_P1': paired('P2', 'P1'), 'P2_vs_P0': paired('P2', 'P0')}
rep['gate'] = {'bio5_target': 0.0054, 'k2_target': 0.0236, 'tol': 0.004,
               'bio5_ok': abs(rep['P1_vs_P0']['d_wcomp'] - 0.0054) <= 0.004, 'k2_ok': abs(rep['P2_vs_P1']['d_wcomp'] - 0.0236) <= 0.004}
rep['gate']['usable_for_selection'] = rep['gate']['bio5_ok'] and rep['gate']['k2_ok']
rep['seconds'] = round(time.time() - t0, 1); rep['pandas_imported'] = 'pandas' in sys.modules
(OUT/'proxy_parity_report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
