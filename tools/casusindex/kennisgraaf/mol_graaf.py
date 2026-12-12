#!/usr/bin/env python3
"""Tab "Moleculen" of the case index: for every released set-U case of the development part the E5 top 25 with its relations
(formula, ring skeleton, G27 category, nearest training spectra, known formula difference, Rhea edge, reachable from natural products, organism).
Reads the files of kennisgraaf_arm_20261212 (neighbours exclude U, V, R3DEV, FRESHDEV and NP-DEV). INTERNAL: contains answers from the training data.
Run on node2 with the CPU rules of draai.sh: python3 mol_graaf.py"""
import glob, hashlib, json, sys
from pathlib import Path
import numpy as np, polars as pl
O = Path('/media/knight2/claude-data/knight1/kennisgraaf_arm_20261212'); sys.path.insert(0, str(O)); B = O.parent
from kg_arm import chem_all, tani, delta
from multiprocessing import Pool
sys.path.insert(0, str(B/'element_v_20261212')); from uitsluiting import closed as gesloten
NB = 12
def extra(smis):
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Scaffolds import MurckoScaffold as M
    RDLogger.DisableLog('rdApp.*'); sys.path.insert(0, str(next((B/'kaggle_input_stage_20261211/casmi26-27cat').parent.rglob('categories_f766385f.py')).parent)); import categories_f766385f as G; o = []
    for s in smis:
        m = Chem.MolFromSmiles(s)
        if m is None: o.append(('', '')); continue
        Chem.RemoveStereochemistry(m); o.append((Chem.MolToSmiles(M.GetScaffoldForMol(m)), G.category_of_mol(m)))
    return o
def main():
    closed = lambda k: int.from_bytes(hashlib.sha256((k+'fpval').encode()).digest()[:8], 'big') % 100 in (1, 2)
    d = pl.read_parquet(O/'kandidaten_U0.parquet').sort('rij').with_columns(pl.int_range(pl.len()).over('molecule_id').alias('r')).filter(pl.col('r') < 25); ids = d['molecule_id'].unique(maintain_order=True).to_list()
    lab = {m: (k, r) for m, k, r in pl.scan_parquet(B/'testcases15k_20261212/U/U_labels.parquet').filter(pl.col('molecule_id').is_in(ids)).select('molecule_id', 'metric_key', 'inchikey14_raw').collect().iter_rows()}; assert not any(closed(r) for _, r in lab.values()) and len(lab) == len(ids)
    dicht = gesloten(); nb = pl.read_parquet(O/'buren_U0.parquet').filter(pl.col('plaats') <= NB).sort('molecule_id', 'plaats'); n0 = nb.height; nb = nb.filter(~pl.col('ik14').is_in(sorted(dicht))); print('buren uit gesloten sets weggelaten:', n0-nb.height); N = {k[0]: v for k, v in nb.partition_by('molecule_id', as_dict=True).items()}; rules = {r for r, _ in json.loads((O/'regels.json').read_text())['regels']}
    smi = sorted(set(d['cand_smiles'])|set(nb['smiles'])); q = chem_all(smi); parts = [smi[i:i+500] for i in range(0, len(smi), 500)]
    with Pool(8) as P: ex = dict(zip(smi, (x for p in P.imap(extra, parts) for x in p)))
    rc = {a: (s, r, list(x)) for a, s, r, x in pl.read_parquet(O/'bereik_U0.parquet').iter_rows()}
    E = pl.read_parquet('/mnt/pmem1/casmi26/submit_repo/reports/bio5_m234_evidence_20261124/out/m4_rhea_edges.parquet', columns=['substrate_ik14', 'product_ik14', 'rhea_id']); rh = {}
    for a, b, i in E.iter_rows(): rh.setdefault((a, b), i); rh.setdefault((b, a), i)
    lo = {k: (n, f or o or '', kd or '') for k, n, f, o, kd in pl.read_parquet('/mnt/pmem1/casmi26/submit_repo/reports/bio5_colab_scaled_20261124/rel1_casmi_lotus_taxonomy_full.parquet', columns=['inchikey14', 'lotus_occurrence_count', 'tax_06family', 'organism_name', 'lotus_kingdoms']).iter_rows()}
    T = {k: {} for k in ('formule', 'skelet', 'g27', 'smiles', 'delta', 'familie', 'reactie')}; t = lambda k, v: T[k].setdefault(v, len(T[k])); cases = []
    for m, g in d.partition_by('molecule_id', as_dict=True, maintain_order=True).items():
        m = m[0]; n = N.get(m); cs, ck = g['cand_smiles'].to_list(), g['cand_key'].to_list(); K, R = [], []
        for s, k in zip(cs, ck):
            b = rc.get(q[s][2]); l = lo.get(k); sk, cat = ex[s]
            K.append([k, t('smiles', s), t('formule', q[s][1] or '?'), t('skelet', sk) if sk else -1, t('g27', cat), int(k == lab[m][0]), [b[0], b[1], [t('reactie', x) for x in b[2][:3]]] if b else 0, [l[0], t('familie', l[1]+(f' ({l[2]})' if l[2] else ''))] if l else 0])
        B_ = []
        if n is not None:
            ns, nk, nf = n['smiles'].to_list(), n['ik14'].to_list(), n['formule'].to_list(); B_ = [[k, t('smiles', s), t('formule', f or '?'), round(100*x), t('g27', ex[s][1])] for k, s, f, x in zip(nk, ns, nf, n['gelijk'])]; X = tani(np.stack([q[s][0] for s in cs]), np.stack([q[s][0] for s in ns]))
            for i in range(len(cs)):
                for j in range(len(ns)):
                    dl = delta(q[cs[i]][1] or '', nf[j] or ''); e = rh.get((ck[i], nk[j]))
                    if X[i, j] >= .45 or e: R.append([i, j, round(100*float(X[i, j])), t('delta', dl) if dl in rules or dl == '0' else -1, e or 0])
        cases.append([m, K, B_, R])
    out = {'nb': NB, 'cases': cases, **{k: list(v) for k, v in T.items()}}; (O/'moleculen.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':'))); z = lambda f: sum(map(f, cases))
    print(json.dumps({'gevallen': len(cases), 'bytes': (O/'moleculen.json').stat().st_size, 'met buur': z(lambda c: bool(c[2])), 'verbanden met buur': z(lambda c: len(c[3])), 'met Rhea-verband': z(lambda c: any(r[4] for r in c[3])), 'met organisme': z(lambda c: any(k[7] for k in c[1])), 'met bereikbare kandidaat': z(lambda c: any(k[6] for k in c[1])), 'waarheid in top 25': z(lambda c: any(k[5] for k in c[1]))}))
if __name__ == '__main__': main()
