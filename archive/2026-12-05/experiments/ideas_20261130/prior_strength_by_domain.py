"""Idea P (Claude, 30-11): is the documentation/popularity prior much stronger on the test domain than on FRESHDEV?
The test molecules come from Enveda's NP collection (timsTOF); the competition train set holds examples of that domain (ingest_lib
enveda-np-examples). For each identity: PubChem-layer rows with the same monoisotopic mass (|dm| <= 1e-4 Da, i.e. same formula) and within
+-10 ppm; rank of the truth (InChIKey14 match) by layer `pop` among its same-formula isomers and in the window. Domains compared:
  ENVEDA_NP  identities with enveda-np-examples spectra (in-domain proxy for the test)
  FRESHDEV   the 300 FRESHDEV identities (our LB-validated screen)
  NP_PUBLIC  a random sample of the NP pool (public libraries, COCONUT, not Enveda)
Labels used are train labels only; no test data. Usage (node2): python3 prior_strength_by_domain.py --out OUT"""
from __future__ import annotations
import argparse, glob, json, sys
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
from rdkit.Chem.Descriptors import ExactMolWt
RDLogger.DisableLog('rdApp.*')
LAYER = Path('/mnt/pmem1/casmi26/runs/r3/data/casmi26-own-pubchem/out'); TRAIN = '/home/knight2/casmi26/data/train.parquet'
PUBLIC = ('riken', 'gnps', 'massbank', 'mona', 'msdial', 'spectraverse', 'masaryk')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--n-public', type=int, default=1500); a = ap.parse_args()
    rng = np.random.default_rng(20261130)
    tr = pl.read_parquet(TRAIN, columns=['ingest_lib', 'inchikey14', 'normalized_smiles']).unique(['ingest_lib', 'inchikey14'])
    smi = dict(tr.unique('inchikey14').select('inchikey14', 'normalized_smiles').iter_rows())
    env = set(tr.filter(pl.col('ingest_lib') == 'enveda-np-examples')['inchikey14'].to_list())
    fd = set(pl.read_parquet(glob.glob('/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/groups_eval*.parquet'))['key'].to_list())
    coco = set(pl.read_parquet('/mnt/pmem1/casmi26/data/ensemble_assets/coconut_catalog.parquet', columns=['raw_key'])['raw_key'].to_list())
    pub = sorted({k for k in tr.filter(pl.col('ingest_lib').is_in(PUBLIC))['inchikey14'].to_list() if k in coco} - env - fd)
    doms = {'ENVEDA_NP': sorted(env), 'FRESHDEV': sorted(fd), 'NP_PUBLIC': list(rng.choice(pub, min(a.n_public, len(pub)), replace=False))}
    cache = {}; rep = {}

    def window(m):
        rows = []
        for lo in sorted({int((m-0.02)//50*50), int((m+0.02)//50*50)}):
            if lo not in cache:
                f = LAYER/f'pubchem_own_{lo:04d}.parquet'
                cache[lo] = pl.read_parquet(f, columns=['ik14', 'mono_mass', 'pop']).sort('mono_mass') if f.exists() else None
                if len(cache) > 3:
                    cache.pop(next(iter(cache)))
            if cache[lo] is not None:
                rows.append(cache[lo].filter((pl.col('mono_mass')-m).abs() <= m*10e-6))
        return pl.concat(rows) if rows else None
    for name, keys in doms.items():
        recs = []
        for k in sorted(keys, key=lambda k: ExactMolWt(Chem.MolFromSmiles(smi[k])) if smi.get(k) and Chem.MolFromSmiles(smi[k]) else 0):
            mol = Chem.MolFromSmiles(smi.get(k) or '')
            if mol is None:
                continue
            m = ExactMolWt(mol); w = window(m)
            if w is None or not w.height:
                recs.append({'key': k, 'in_layer': False}); continue
            w = w.group_by('ik14').agg(pl.col('pop').max(), pl.col('mono_mass').first())
            iso = w.filter((pl.col('mono_mass')-m).abs() <= 1e-4); t = w.filter(pl.col('ik14') == k)
            if not t.height:
                recs.append({'key': k, 'in_layer': False, 'n_iso': iso.height, 'n_win': w.height}); continue
            tp = float(t['pop'][0] or 0.)
            recs.append({'key': k, 'in_layer': True, 'n_iso': iso.height, 'n_win': w.height, 'pop': tp,
                         'rank_iso': int((iso['pop'].fill_null(0.) > tp).sum())+1, 'rank_win': int((w['pop'].fill_null(0.) > tp).sum())+1})
        R = pl.DataFrame(recs); L = R.filter(pl.col('in_layer'))
        mrr = lambda c: float((1/L[c]).mean()) if L.height else None
        rep[name] = {'identities': R.height, 'in_layer_share': round(float(R['in_layer'].mean()), 3), 'n_iso_median': float(L['n_iso'].median()) if L.height else None,
                     'n_win_median': float(L['n_win'].median()) if L.height else None,
                     'pop_rank1_among_isomers': round(float((L['rank_iso'] == 1).mean()), 3), 'pop_top5_among_isomers': round(float((L['rank_iso'] <= 5).mean()), 3),
                     'pop_mrr_isomers': round(mrr('rank_iso'), 3), 'pop_rank1_in_window': round(float((L['rank_win'] == 1).mean()), 3),
                     'pop_top25_in_window': round(float((L['rank_win'] <= 25).mean()), 3), 'pop_mrr_window_at25': round(float(L.select(pl.when(pl.col('rank_win') <= 25).then(1/pl.col('rank_win')).otherwise(0.)).to_series().mean()), 3)}
        R.write_parquet(a.out/f'{name}.parquet') if a.out.mkdir(parents=True, exist_ok=True) is None else None
        print(name, json.dumps(rep[name]), flush=True)
    (a.out/'report.json').write_text(json.dumps(rep, indent=1))


if __name__ == '__main__':
    sys.exit(main())
