#!/usr/bin/env python3
"""Build the own dataset casmi26-dj-slag: kept JEV rules, part classes, rule model, reranker, feature code and a receipt.
   pack_dj.py OUT [placeholder]   (placeholder: the 50 frozen r5 rules and throw-away models, only to time the stage)"""
import hashlib, json, shutil, sys
from pathlib import Path
import numpy as np, polars as pl
H = Path(__file__).resolve().parent; J = Path('/media/knight2/claude-data/knight1/jevsim_20261212'); D3 = J / 'dom3'; sys.path[:0] = [str(H), str(J)]
import djfeat as F, jevmod as JM
SEEDS = (17, 41, 83)


def classes():
    """Same order and filter as leer50k.klassen, as SMARTS text."""
    import leer50k as L; from klassen import TABEL; from rdkit import Chem; out = []; cx = J / 'klassen_codex.txt'
    for r in (TABEL.strip()+'\n'+L.EXTRA.strip()+('\n'+cx.read_text().strip() if cx.exists() else '')).splitlines():
        p = r.split('|')
        if len(p) < 3: continue
        los = ',' in p[2] and all(x.count('[') == x.count(']') and x.count('(') == x.count(')') for x in p[2].split(',')); q = p[2].split(',') if los else [p[2]]
        if all(Chem.MolFromSmarts(x) is not None for x in q): out.append([p[0], p[1], q])
    assert [(a, b) for a, b, _ in out] == [(a, b) for a, b, _ in L.klassen()]; return out


def main():
    out, ph = Path(sys.argv[1]), 'placeholder' in sys.argv; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    reg = pl.read_parquet(D3 / 'r5_regels.parquet'); voc = np.load(D3 / 'r5_vocab.npz')['voc']; z = np.load(D3 / 'r5_sig.npz'); deel = reg['deel'].to_numpy()
    kept = np.array([k for k in json.load(open(J / 'uit/r5/C1.json'))['gekozen'] if deel[k] < len(voc)]) if ph else np.load(H / 'kept_rules.npy')
    col = lambda c: reg[c].fill_null(-1).to_numpy().astype(np.int64)[kept]; a, b = col('deel'), col('deelB'); used = np.unique(np.r_[a, b[b >= 0]]); new = lambda x: np.where(x >= 0, np.searchsorted(used, x), -1)
    np.savez_compressed(out / 'jev_rules.npz', voc=voc[used], part_a=new(a), part_b=new(b), s1=col('sig'), s2=col('sig2'), w=np.load(D3 / 'r5_LW.npy')[kept], rid=kept, strong=.2, is_loss=np.array([str(s).startswith('verlies') for s in reg['soort'].to_numpy()[kept]]), is_contrast=b >= 0, **{f'c{k}': z[f'c{k}'] for k in range(4)})
    (out / 'jev_classes.json').write_text(json.dumps(classes(), ensure_ascii=False))
    for f in ('djfeat.py', 'djparts.py', 'jevmod.py'): shutil.copy(H / f, out / f)
    if ph:
        import lightgbm as lgb; g = np.random.default_rng(0); names = F.build(F.order(pl.read_parquet(H / 'frame250_U0.parquet').head(500)).with_columns([pl.lit(0.).alias(c) for c in F.JEV]))[1]
        mk = lambda k, leaves, nb: lgb.train(dict(objective='binary', verbosity=-1, num_leaves=leaves, min_data_in_leaf=5, num_threads=8), lgb.Dataset(g.normal(size=(4000, k)), label=g.integers(0, 2, 4000)), nb)
        for s in SEEDS: mk(len(kept), 31, 400).save_model(str(out / f'jev_model_seed{s}.txt')); mk(len(names), 15, 300).save_model(str(out / f'dj_slag_seed{s}.txt'))
        meta = {'features': names, 'beta': 1., 'seeds': SEEDS, 'trained_on': 'PLACEHOLDER'}
    else:
        rep = json.load(open(H / 'rerank_report.json')); assert rep['passed'] is True, 'the prereg test has not been passed'; import rerank as RR; names = RR.load('U0')['names']
        for s in SEEDS: [shutil.copy(H / f'{n}_seed{s}.txt', out / f'{n}_seed{s}.txt') for n in ('jev_model', 'dj_slag')]
        meta = {'features': names, 'beta': rep['chosen']['beta'], 'leaves': rep['chosen']['leaves'], 'seeds': SEEDS, 'trained_on': 'U0 (1,162 open molecules); rule model: domain part S', 'rules': len(kept), 'prereg_sha256': hashlib.sha256((H / 'PREREG_DJ_SLAG_20261213.md').read_bytes()).hexdigest()}
    (out / 'dj_slag_meta.json').write_text(json.dumps(meta, indent=1)); sha = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}; (out / 'dj_slag_receipt.json').write_text(json.dumps(sha, indent=1)); print('rules', len(kept), 'parts', len(used), 'receipt', hashlib.sha256((out / 'dj_slag_receipt.json').read_bytes()).hexdigest(), 'MB', round(sum(f.stat().st_size for f in out.iterdir())/1e6, 2))


if __name__ == '__main__': main()
