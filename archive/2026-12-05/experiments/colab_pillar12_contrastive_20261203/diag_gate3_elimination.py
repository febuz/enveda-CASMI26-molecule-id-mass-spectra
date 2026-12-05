#!/usr/bin/env python3
"""Companion diagnostic to gemini's gate3_freshdev_screen.py (sha 45edc451), run on the same VM.

Question: does fusing P12 into the FRESHDEV top-60 proxy only reproduce an
'untrained candidate first' prior? Per arm, a candidate counts as trained if its ik14 is
a P12 training identity. That means it is in train.parquet, not in the FPNet-v7 manifest,
not in the 3% fpval hold-out, and, for arm B, not matched by the ingest_lib rule.
(Approximation: the >= 3 usable-peaks condition is ignored; 96% of rows qualify.)

Reports the share of trained candidates and the label's status. It also reports the same
uniform-RRF fusion (k=30, w in {0.25, 0.5, 1.0}) with an elimination ranking (untrained
first, ties by base score) in place of P12, paired against P1 with the identical metric
and bootstrap as gate3_freshdev_screen.py. Descriptive only; it changes no decision rule.
"""
import hashlib, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import polars as pl

W_COMP = {'class1': .25, 'class2': .20, 'class3': .55}; SEED = 20261124
DATA = Path('/content/p12/data'); PX = DATA / 'proxy_bio_ice'
h64 = lambda s: int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')
f = lambda n: next(PX.rglob(n))
d = pl.read_parquet(f('v35_base.parquet')).sort(['gid', 'rank'])
m2, m3 = {}, {}
for r_ in pl.read_parquet(f('m2_enzyme_orthology.parquet')).iter_rows(named=True):
    hub = bool(r_['is_hub_cofactor']); ne = int(r_['n_sprot_enzymes']); sec = 1.0 if r_['is_secondary_metab_ec'] else 0.0
    m2[r_['ik14']] = (math.tanh(0.30*math.log1p(ne) + 0.35*sec) if not hub else 0.10) * ((0.85 if ne > 0 else 0.55) if not hub else 0.15)
for r_ in pl.read_parquet(f('m3_molecule_alphafold.parquet')).iter_rows(named=True):
    sq = float(r_['max_global_plddt'])/100.0 * (0.5 + 0.5*float(r_['max_frac_plddt_very_high'])); pb = 0.0
    if r_['has_afill_pocket'] and r_['min_afill_local_rmsd'] is not None:
        pb = 0.35*math.exp(-max(float(r_['min_afill_local_rmsd']), 0.0))/(1.0 + 0.25*max(int(r_['min_afill_clash_count'] or 0), 0))
    m3[r_['ik14']] = min(max(sq*0.65 + pb, 0.0), 1.0) * (0.90 if r_['has_afill_pocket'] else 0.65)
gids, qk, cks, cls_ = d['gid'].to_list(), d['key'].to_list(), d['cand_key'].to_list(), d['cls'].to_list()
lab, sc = d['label'].to_numpy(), d['sc'].to_numpy().astype(np.float64)
by = defaultdict(list)
for i, g in enumerate(gids): by[g].append(i)
bio = np.zeros(len(sc))
for g, idx in by.items():
    for i in sorted(idx, key=lambda i: (-sc[i], cks[i]))[:150]: bio[i] = 0.28*(m2.get(cks[i], 0.0) + m3.get(cks[i], 0.0))
p1 = sc + bio
key_of = {g: (qk[idx[0]], cls_[idx[0]]) for g, idx in by.items()}

manifest = set(json.loads(Path('/content/p12/fpnet_excluded_identities.json').read_text()))
t = pl.read_parquet(DATA / 'train.parquet', columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'precursor_mz'])
t = t.filter(pl.col('inchikey14').is_not_null() & pl.col('normalized_smiles').is_not_null() & pl.col('precursor_mz').is_not_null())
train_ids = set(t['inchikey14'].unique().to_list()) - manifest
ingest = set(t.filter(pl.col('ingest_lib').is_in(['enveda-np-examples', 'enveda-180']))['inchikey14'].unique().to_list())
trained = {'arm_A': {k for k in train_ids if h64(k + 'fpval') % 100 >= 3}}
trained['arm_B'] = trained['arm_A'] - ingest


def rr_keys(s):
    per = defaultdict(list)
    for g, idx in by.items():
        order = sorted(idx, key=lambda i: (-s[i], cks[i])); r = 0.0
        for k, i in enumerate(order[:25]):
            if lab[i] == 1: r = 1.0/(k + 1); break
        per[key_of[g]].append(r)
    return {kc: float(np.mean(v)) for kc, v in per.items()}


def paired_boot(r_new, r_ref, boot=4000):
    rng = np.random.default_rng(SEED); byc = defaultdict(list)
    for kc in sorted(r_new): byc[kc[1]].append(r_new[kc] - r_ref[kc])
    pres = [c for c in W_COMP if byc.get(c)]; arr = {c: np.asarray(byc[c]) for c in pres}
    bt = np.asarray([sum(W_COMP[c]*rng.choice(arr[c], len(arr[c])).mean() for c in pres) for _ in range(boot)])
    return {'d_wcomp': round(sum(W_COMP[c]*float(arr[c].mean()) for c in pres), 5),
            'lo90': round(float(np.quantile(bt, .05)), 5), 'hi90': round(float(np.quantile(bt, .95)), 5)}


def uniform_rrf(base_s, alt_s, k=30.0, w=0.5):
    out = base_s.copy()
    for g, idx in by.items():
        rb = {i: r for r, i in enumerate(sorted(idx, key=lambda i: (-base_s[i], cks[i])))}
        rp = {i: r for r, i in enumerate(sorted(idx, key=lambda i: (-alt_s[i], cks[i])))}
        for i in idx: out[i] = 1.0/(k + rb[i]) + w/(k + rp[i])
    return out


r_p1 = rr_keys(p1); res = {'groups': len(by), 'rows': len(sc)}
for arm, tr in trained.items():
    is_tr = np.fromiter((c in tr for c in cks), bool, len(cks))
    lab_tr = int((is_tr & (lab == 1)).sum())
    elim = p1 / (np.abs(p1).max() + 1.0) + np.where(is_tr, 0.0, 10.0)   # untrained first, ties by P1
    out = {'share_candidates_trained': round(float(is_tr.mean()), 4), 'labels_trained': lab_tr,
           'labels_total': int((lab == 1).sum()), 'elim_alone_vs_P1': paired_boot(rr_keys(elim), r_p1)}
    for w in (0.25, 0.5, 1.0):
        out[f'elim_rrf_k30_w{int(round(w*100)):03d}_vs_P1'] = paired_boot(rr_keys(uniform_rrf(p1, elim, w=w)), r_p1)
    res[arm] = out
    print(json.dumps({arm: out}), flush=True)
Path('/content/p12/gate3_elimination_diag.json').write_text(json.dumps(res, indent=2))
