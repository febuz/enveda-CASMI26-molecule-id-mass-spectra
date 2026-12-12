#!/usr/bin/env python3
"""testcases15k (12-12-2026, Claude 0440f7): inputs for running V39cp/V39cq over the fixed test set H on node2.

The test set is GOAL040's own hidden timsTOF set H (5,000 molecules, 14,590 spectra), regenerated with
build_H_regen.py in testcases15k_20261212/H. Its sha256 values equal those of the 11-12 receipt.

Subcommands
  mask    masked copies of every V39cp input that knows the identities of H (PREREG_GOAL040 §11, amendment 3)
  shards  H as competition-schema shards: test.parquet + sample_submission.csv per shard
  tree    the /kaggle/input tree of one shard (real directories, file symlinks, masked files swapped in)

Masking rule. An identity of H is masked by its InChIKey14 and by its metric key. Each train InChIKey14 whose metric
key (cv5_folds.metric14) equals a metric key of H is masked too, so tautomer and stereo variants are caught.
  * Spectral libraries (cap-3 'library' and 'library_all'): the rows of masked identities leave LT.npz, entropy.npz
    and refs.parquet. library_manifest.json is rewritten with the new rows, nnz and sha256. The rule string stays,
    because the notebook selects each library by it.
  * Reference catalogue (casmi26-ensemble-assets: references.parquet + reference_spectra.npz): the same rows leave.
  * Priors (own_pool_popularity.{parquet,csv} in own-prior-fast and own-pubchem): train_struct becomes false for masked
    identities. The popularity itself comes from external PubChem literature and patent counts. It stays, because on
    the hidden test the truth also carries its PubChem popularity. In the CSV only that one field changes; every
    other byte is copied.
  * Not masked, by design: the PubChem layer, the NP expansion, the structure cache and all model weights. Their
    exposure is reported per case (JEV provenance).
Originals are only read. Masked files and trees go to /dev/shm (rebuildable in minutes). Receipts go to claude-data.
"""
import argparse
import csv
import hashlib
import io
import json
import os
import time
from pathlib import Path

import numpy as np
import polars as pl
from scipy import sparse

BASE = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
H = BASE / 'H'
SHM = Path('/dev/shm/testcases15k')
MASKED = SHM / 'masked'
RT = Path('/mnt/pmem1/casmi26/runs/rt/input')
KO = Path('/media/knight2/claude-data/knight1/zoo_20261211/kernel_outputs')
ST = Path('/media/knight2/claude-data/knight1/kaggle_input_stage_20261211')
ZOO_V3 = Path('/media/knight2/claude-data/knight1/zoo_20261211/v39cp/dataset_v3')
CV5 = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5/cv5_folds.parquet')
TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'

SET = 'H'
MAP = SHM / 'masked_map.json'


def select_set(name):
    """H: the GOAL040 set. U: the molecules no active model was trained on (build_unseen_set.py). The first mask round of H (12-12
    08:00Z, masked/ and masked_map.json) missed the training catalogue; its files stay for the record, round 2 writes next to them."""
    global SET, H, MASKED, MAP
    SET, H = name, BASE / name
    MASKED, MAP = SHM / f'masked_{name}_r2', SHM / f'masked_map_{name}_r2.json'


# The V39cp kernel-metadata sources (identical for V39cq).
DATASETS = ['casmi26-ensemble-assets', 'casmi26-e5full-foldsafe', 'casmi26-fpnet-v7-node2-a5000-20261128',
            'casmi26-ultrams-head-20261206', 'casmi26-v40a-panel-weights', 'casmi26-tb-scorer-l2tims',
            'casmi26-zoo-z3a2-20261211']
KERNELS = ['casmi26-fragment-ablation-and-audit', 'casmi26-canonical-structure-cache', 'casmi26-library-asset',
           'casmi26-audit-v4-analysis', 'casmi26-own-pubchem', 'casmi26-own-prior-fast', 'casmi26-np-expansion-full',
           'casmi26-quantized-np-library', 'casmi26-h2e-rkfix', 'casmi26-bio5-m234-evidence', 'casmi26-h2g-regularized-ranker',
           'casmi26-library-asset-all', 'casmi26-atlas-fetch-20261205', 'casmi26-ultrams-unsup-fetch']


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest()


def source_roots():
    """slug -> (kind, root). Datasets: the 11-12 staging (zoo: dataset_v3 = Kaggle v3). Kernels: rt/input mirror, else
    the 11-12 download, else the staging. Missing roots are returned separately; the notebook run shows whether they matter."""
    roots, missing = {}, []
    for d in DATASETS:
        r = ZOO_V3 if d == 'casmi26-zoo-z3a2-20261211' else ST / d
        (roots.__setitem__(d, ('datasets', r)) if r.is_dir() else missing.append(d))
    for k in KERNELS:
        r = next((b / k for b in (RT, KO, ST) if (b / k).is_dir()), None)
        (roots.__setitem__(k, ('notebooks', r)) if r else missing.append(k))
    return roots, missing


def mask_keys():
    lab = pl.read_parquet(H / f'{SET}_labels.parquet', columns=['inchikey14_raw', 'metric_key'])
    h_ik = set(lab['inchikey14_raw'].drop_nulls().to_list())
    h_mk = set(lab['metric_key'].drop_nulls().to_list())
    cv = pl.read_parquet(CV5, columns=['key', 'metric14'])
    assert cv['key'].str.len_chars().max() == 14, 'cv5 key is not an InChIKey14'
    via_mk = set(cv.filter(pl.col('metric14').is_in(sorted(h_mk)))['key'].to_list())
    return h_ik, h_mk, h_ik | via_mk


def keep_of(series, ik_mask):
    return ~(series.is_in(sorted(ik_mask)).fill_null(False).to_numpy())


def mask_library(src, dst, ik_mask):
    dst.mkdir(parents=True, exist_ok=True)
    extra = sorted(p.name for p in src.iterdir() if p.name not in ('LT.npz', 'entropy.npz', 'refs.parquet', 'library_manifest.json')
                   and p.suffix not in ('.py', '.log', '.md', '.txt'))   # build sources and logs carry no rows
    assert not extra, f'library dir has files the mask does not handle: {extra}'
    refs = pl.read_parquet(src / 'refs.parquet')
    keep = keep_of(refs['inchikey14'], ik_mask)
    kidx = np.flatnonzero(keep)
    LT = sparse.load_npz(src / 'LT.npz')
    assert LT.shape[1] == refs.height, (LT.shape, refs.height)
    fmt = LT.format
    LTm = LT.tocsc()[:, kidx].asformat(fmt)
    del LT
    sparse.save_npz(dst / 'LT.npz', LTm, compressed=False)
    e = np.load(src / 'entropy.npz')
    m, v, off = e['m'], e['v'], e['off']
    assert len(off) == refs.height + 1 and set(e.files) == {'m', 'v', 'off'}
    lens = np.diff(off)[kidx].astype(np.int64)
    starts = off[:-1][kidx].astype(np.int64)
    new_off = np.zeros(len(kidx) + 1, dtype=off.dtype)
    np.cumsum(lens, out=new_off[1:])
    gather = np.arange(int(new_off[-1]), dtype=np.int64) - np.repeat(new_off[:-1].astype(np.int64), lens) + np.repeat(starts, lens)
    np.savez(dst / 'entropy.npz', m=m[gather], v=v[gather], off=new_off)
    refs.filter(pl.Series(keep)).write_parquet(dst / 'refs.parquet')
    man = json.loads((src / 'library_manifest.json').read_text())
    removed = refs.filter(pl.Series(~keep))
    man['rows'] = int(keep.sum())
    man['nnz'] = int(LTm.nnz)
    man['excluded_identities'] = int(man.get('excluded_identities', 0)) + int(removed['inchikey14'].n_unique())
    for n in ('LT.npz', 'entropy.npz', 'refs.parquet'):
        man['files'][n] = {**man['files'].get(n, {}), 'bytes': (dst / n).stat().st_size, 'sha256': sha256_file(dst / n)}
    man['masked_testcases15k'] = {'rule': 'PREREG_GOAL040 §11 amendment 3; IK14 + metric key of H', 'rows_removed': int((~keep).sum()),
                                  'identities_removed': int(removed['inchikey14'].n_unique())}
    (dst / 'library_manifest.json').write_text(json.dumps(man, indent=1) + '\n')
    return {'rows_before': refs.height, 'rows_after': int(keep.sum()), 'identities_removed': int(removed['inchikey14'].n_unique()),
            'nnz_after': int(LTm.nnz)}


def mask_references(src_dir, dst_dir, ik_mask):
    dst_dir.mkdir(parents=True, exist_ok=True)
    refs = pl.read_parquet(src_dir / 'references.parquet')
    keep = keep_of(refs['inchikey14'], ik_mask)
    R = sparse.load_npz(src_dir / 'reference_spectra.npz')
    assert R.shape[0] == refs.height, (R.shape, refs.height)
    sparse.save_npz(dst_dir / 'reference_spectra.npz', R.tocsr()[np.flatnonzero(keep)].asformat(R.format), compressed=True)
    refs.filter(pl.Series(keep)).write_parquet(dst_dir / 'references.parquet')
    return {'rows_before': refs.height, 'rows_after': int(keep.sum()),
            'identities_removed': int(refs.filter(pl.Series(~keep))['inchikey14'].n_unique())}


def mask_catalogue(src_dir, dst_dir, ik_mask):
    """training_candidate_catalog.parquet feeds candidate block 1 (engine.catalogue). For the real test no test molecule is in it."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    df = pl.read_parquet(src_dir / 'training_candidate_catalog.parquet')
    keep = ~(df['raw_key'].str.slice(0, 14).is_in(sorted(ik_mask)).fill_null(False))
    out = df.filter(keep)
    out.write_parquet(dst_dir / 'training_candidate_catalog.parquet')
    return {'rows_before': df.height, 'rows_after': out.height, 'identities_removed': int(df.filter(~keep)['raw_key'].str.slice(0, 14).n_unique())}


def prior_hit(df, ik_mask, h_mk):
    e = pl.lit(False)
    for c in ('inchikey14', 'std_ik14'):
        if c in df.columns:
            e = e | pl.col(c).is_in(sorted(ik_mask)).fill_null(False)
    if 'metric_key' in df.columns:
        e = e | pl.col('metric_key').is_in(sorted(h_mk)).fill_null(False)
    return e


def mask_prior(src_dir, dst_dir, ik_mask, h_mk):
    dst_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    df = pl.read_parquet(src_dir / 'own_pool_popularity.parquet')
    hit = df.select(prior_hit(df, ik_mask, h_mk).alias('h'))['h']
    df2 = df.with_columns(pl.when(hit).then(False).otherwise(pl.col('train_struct')).alias('train_struct'))
    df2.write_parquet(dst_dir / 'own_pool_popularity.parquet')
    out['parquet'] = {'rows': df.height, 'rows_hit': int(hit.sum()), 'train_struct_cleared': int((hit & df['train_struct']).sum())}
    # CSV: change only the train_struct field of hit rows, copy every other line byte for byte
    src_csv, dst_csv = src_dir / 'own_pool_popularity.csv', dst_dir / 'own_pool_popularity.csv'
    with open(src_csv, newline='', encoding='utf-8') as fin:
        head = next(csv.reader([fin.readline()]))
    if 'train_struct' not in head:   # own-pubchem's CSV has no train flag (inchikey14, pop, np): nothing to mask, original stays
        out['csv'] = {'unchanged': True, 'columns': head}
        return out
    with open(src_csv, newline='', encoding='utf-8') as fin, open(dst_csv, 'w', newline='', encoding='utf-8') as fout:
        header_line = fin.readline()
        fout.write(header_line)
        ix = {c: head.index(c) for c in ('train_struct', 'inchikey14', 'std_ik14', 'metric_key') if c in head}
        changed = rows = 0
        for line in fin:
            rows += 1
            f = next(csv.reader([line]))
            h = any(f[ix[c]] in ik_mask for c in ('inchikey14', 'std_ik14') if c in ix) or ('metric_key' in ix and f[ix['metric_key']] in h_mk)
            if h and f[ix['train_struct']] not in ('false', 'False', '0', ''):
                f[ix['train_struct']] = 'False' if f[ix['train_struct']] == 'True' else ('0' if f[ix['train_struct']] == '1' else 'false')
                buf = io.StringIO()
                csv.writer(buf, lineterminator='\r\n' if line.endswith('\r\n') else '\n').writerow(f)
                fout.write(buf.getvalue())
                changed += 1
            else:
                fout.write(line)
    out['csv'] = {'rows': rows, 'train_struct_cleared': changed}
    return out


def patch_manifests(root, shamap, dst_root):
    """Every JSON under root that names a masked file's original sha256 gets a copy with the new sha256 (and bytes)."""
    hits = []
    for p in sorted(root.rglob('*.json')):
        try:
            txt = p.read_text()
        except Exception:
            continue
        if not any(o in txt for o in shamap):
            continue
        obj = json.loads(txt)

        def walk(x):
            if isinstance(x, dict):
                s = x.get('sha256')
                if isinstance(s, str) and s in shamap:
                    x['sha256'] = shamap[s][0]
                    if 'bytes' in x:
                        x['bytes'] = shamap[s][1]
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(obj)
        new = json.dumps(obj, indent=1) + '\n'
        for o, (n, _) in shamap.items():   # sha256 values that are not under a 'sha256' key
            new = new.replace(o, n)
        dst = dst_root / p.relative_to(root)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(new)
        hits.append(str(p.relative_to(root)))
    return hits


def cmd_mask(_a):
    t0 = time.time()
    roots, missing = source_roots()
    h_ik, h_mk, ik_mask = mask_keys()
    assert not MASKED.exists(), f'{MASKED} exists'
    rec = {'what': f'testcases15k masked V39cp inputs, round 2 (training catalogue included), set {SET}', 'set': SET, 'h_inchikey14': len(h_ik), 'h_metric_keys': len(h_mk),
           'mask_inchikey14_total': len(ik_mask), 'mask_via_metric_key_only': len(ik_mask - h_ik), 'roots': {k: str(v[1]) for k, v in roots.items()},
           'missing_roots': missing, 'files': {}, 'manifests_patched': {}}
    swap = {}   # original absolute path -> masked absolute path

    def add(slug, rel_src, masked_dir):
        kind, root = roots[slug]
        for p in masked_dir.rglob('*'):
            if p.is_file():
                rel = p.relative_to(masked_dir)
                orig = root / rel_src / rel
                assert orig.is_file() or p.name == 'library_manifest.json', f'masked file without original: {orig}'
                swap[str(orig)] = str(p)

    lib_cap = roots['casmi26-library-asset'][1] / 'library'
    rec['files']['library_cap3'] = mask_library(lib_cap, MASKED / 'casmi26-library-asset' / 'library', ik_mask)
    add('casmi26-library-asset', 'library', MASKED / 'casmi26-library-asset' / 'library')
    lib_all = roots['casmi26-library-asset-all'][1] / 'library_all'
    rec['files']['library_all'] = mask_library(lib_all, MASKED / 'casmi26-library-asset-all' / 'library_all', ik_mask)
    add('casmi26-library-asset-all', 'library_all', MASKED / 'casmi26-library-asset-all' / 'library_all')
    ea = roots['casmi26-ensemble-assets'][1]
    rec['files']['references'] = mask_references(ea, MASKED / 'casmi26-ensemble-assets', ik_mask)
    rec['files']['training_catalogue'] = mask_catalogue(ea, MASKED / 'casmi26-ensemble-assets', ik_mask)
    add('casmi26-ensemble-assets', '.', MASKED / 'casmi26-ensemble-assets')
    for slug in ('casmi26-own-prior-fast', 'casmi26-own-pubchem'):
        src = next(p.parent for p in roots[slug][1].rglob('own_pool_popularity.parquet'))
        rel = src.relative_to(roots[slug][1])
        rec['files'][slug] = mask_prior(src, MASKED / slug / rel, ik_mask, h_mk)
        add(slug, str(rel), MASKED / slug / rel)
    # manifests that pin the sha256 of a masked file
    shamap = {}
    for orig, new in swap.items():
        if Path(new).name != 'library_manifest.json':
            shamap[sha256_file(orig)] = (sha256_file(new), Path(new).stat().st_size)
    for slug in ('casmi26-ensemble-assets', 'casmi26-own-prior-fast', 'casmi26-own-pubchem', 'casmi26-library-asset', 'casmi26-library-asset-all'):
        root = roots[slug][1]
        dst_root = MASKED / '_manifests' / slug
        hits = patch_manifests(root, shamap, dst_root)
        rec['manifests_patched'][slug] = hits
        for h in hits:
            if str(root / h) not in swap:
                swap[str(root / h)] = str(dst_root / h)
    rec['swap'] = swap
    rec['sha256_masked'] = {v: sha256_file(v) for v in swap.values()}
    rec['seconds'] = round(time.time() - t0, 1)
    MAP.write_text(json.dumps(rec, indent=1) + '\n')
    (BASE / 'receipts').mkdir(exist_ok=True)
    (BASE / 'receipts' / f'mask_receipt_{SET}_r2.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps({k: rec[k] for k in ('h_inchikey14', 'h_metric_keys', 'mask_inchikey14_total', 'mask_via_metric_key_only',
                                          'missing_roots', 'files', 'manifests_patched', 'seconds')}, indent=1))


def cmd_shards(a):
    t = pl.read_parquet(H / f'{SET}_test.parquet')
    comp = pl.read_parquet_schema(RT / 'comp' / 'test.parquet')
    if SET == 'H':
        # train.parquet has no spectrum_id: build_H_regen.py named each spectrum S{rowgroup}_{j}, j = position among the rows of
        # that row group whose inchikey14 is in H and whose instrument is timsTOF. Rebuild that index to fetch the collision-energy
        # fields in the competition's types; the precursor m/z of every mapped row must equal H's value exactly.
        import pyarrow.parquet as pq
        h_ik = set(pl.read_parquet(H / 'H_labels.parquet', columns=['inchikey14_raw'])['inchikey14_raw'].to_list())
        pf = pq.ParquetFile(str(TRAIN))
        want = [c for c in ('collision_energy_orig', 'collision_energy_ev', 'collision_energy_orig_units') if c in pf.schema_arrow.names]
        parts = []
        gj = t.select('spectrum_id', pl.col('spectrum_id').str.extract(r'^S(\d+)_(\d+)$', 1).cast(pl.Int64).alias('g'),
                      pl.col('spectrum_id').str.extract(r'^S(\d+)_(\d+)$', 2).cast(pl.Int64).alias('j'), 'precursor_mz')
        assert gj['g'].null_count() == 0, 'H spectrum ids are not S{g}_{j}'
        for (g,), sub in gj.group_by(['g'], maintain_order=True):
            kt = pf.read_row_group(int(g), columns=['inchikey14', 'instrument_type'])
            keep = [i for i, (k, it) in enumerate(zip(kt.column('inchikey14').to_pylist(), kt.column('instrument_type').to_pylist()))
                    if k in h_ik and it == 'timsTOF']
            idx = [keep[int(j)] for j in sub['j'].to_list()]
            rg = pl.from_arrow(pf.read_row_group(int(g), columns=['precursor_mz', *want]).take(idx))
            assert rg['precursor_mz'].to_list() == sub['precursor_mz'].to_list(), f'row group {g}: precursor mismatch'
            parts.append(rg.drop('precursor_mz').with_columns(pl.Series('spectrum_id', sub['spectrum_id'].to_list())))
        ce = pl.concat(parts, how='vertical')
        assert ce.height == t.height and ce['spectrum_id'].n_unique() == t.height
        t = t.drop('collision_energy_ev').join(ce, on='spectrum_id', how='left')
        for c, dt in comp.items():
            if c not in t.columns:
                t = t.with_columns(pl.lit(None, dtype=dt).alias(c))
    t = t.select([pl.col(c).cast(dt) for c, dt in comp.items()])
    assert dict(t.schema) == dict(comp), (t.schema, comp)
    mids = sorted(t['molecule_id'].unique().to_list())
    first = a.first
    groups = [mids[:first]] + [list(x) for x in np.array_split(np.array(mids[first:], dtype=object), a.n)]
    out = Path(a.outdir)
    rec = {'schema': {c: str(d) for c, d in comp.items()}, 'molecules': len(mids), 'spectra': t.height, 'shards': {}}
    for i, g in enumerate(groups):
        d = out / f'shard_{i:02d}'
        d.mkdir(parents=True, exist_ok=True)
        s = t.filter(pl.col('molecule_id').is_in(list(g)))
        s.write_parquet(d / 'test.parquet')
        with open(d / 'sample_submission.csv', 'w', encoding='utf-8') as fh:
            fh.write('molecule_id,smiles\n')
            for m in g:
                fh.write(f'{m},CCO\n')
        rec['shards'][d.name] = {'molecules': len(g), 'spectra': s.height, 'first': g[0], 'last': g[-1],
                                 'test_sha256': sha256_file(d / 'test.parquet')}
    (BASE / 'receipts').mkdir(exist_ok=True)
    (BASE / 'receipts' / f'shards_receipt_{SET}_{Path(a.outdir).name}.json').write_text(json.dumps(rec, indent=1) + '\n')
    print(json.dumps({'molecules': rec['molecules'], 'spectra': rec['spectra'],
                      'shards': {k: v['molecules'] for k, v in rec['shards'].items()}}))


def cmd_tree(a):
    roots, missing = source_roots()
    if a.zoo_dir:   # a notebook with another ranker dataset: exactly one zoo dataset is mounted, as on Kaggle
        roots.pop('casmi26-zoo-z3a2-20261211', None)
        roots[a.zoo_slug] = ('datasets', Path(a.zoo_dir))
    mm = json.loads(MAP.read_text())
    swap = mm['swap']
    shard = Path(a.shards_dir) / f'shard_{a.shard:02d}'
    dst = Path(a.dst)
    assert not dst.exists(), f'tree exists: {dst}'
    # Real directories throughout: pathlib's rglob on node2 (python 3.12) does not descend into directory symlinks. Files on the
    # tree's own filesystem are hard links, so loaders that check path.resolve() against root.resolve() (the structure cache)
    # see one location; files elsewhere (claude-data, the masked copies in /dev/shm) are symlinks.
    dst.mkdir(parents=True)
    dev = os.stat(dst).st_dev
    n_link = n_swap = n_hard = 0
    for slug, (kind, root) in sorted(roots.items()):
        base = dst / kind / 'develuse' / slug
        for dp, dns, fns in os.walk(root, followlinks=True):
            rel = Path(dp).relative_to(root)
            (base / rel).mkdir(parents=True, exist_ok=True)
            for fn in fns:
                src = str(Path(dp) / fn)
                tgt = swap.get(src, src)
                n_swap += int(tgt != src)
                real = os.path.realpath(tgt)
                if tgt == src and os.stat(real).st_dev == dev:
                    os.link(real, base / rel / fn)
                    n_hard += 1
                else:
                    os.symlink(tgt, base / rel / fn)
                n_link += 1
        # masked files that have no original (none expected) are not added
    cdir = dst / 'competitions' / COMP
    cdir.mkdir(parents=True)
    os.symlink(shard / 'test.parquet', cdir / 'test.parquet')
    os.symlink(shard / 'sample_submission.csv', cdir / 'sample_submission.csv')
    tests = sorted(str(p) for p in dst.rglob('test.parquet'))
    subs = sorted(str(p) for p in dst.rglob('sample_submission.csv'))
    zs = sorted(str(p) for p in dst.rglob('zoo_spec.json'))
    assert len(tests) == 1 and len(subs) == 1 and len(zs) == 1, (tests, subs, zs)
    assert n_swap == len([k for k in swap if Path(k).exists()]), (n_swap, len(swap))
    print(json.dumps({'tree': str(dst), 'links': n_link, 'hard_links': n_hard, 'masked_swapped': n_swap, 'missing_roots': missing,
                      'test': tests[0]}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', default='U', choices=['H', 'U', 'V'])
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('mask')
    s = sp.add_parser('shards')
    s.add_argument('--first', type=int, default=40)
    s.add_argument('--n', type=int, default=13)
    s.add_argument('--outdir', default=str(SHM / 'shards'))
    s = sp.add_parser('tree')
    s.add_argument('--shard', type=int, required=True)
    s.add_argument('--dst', required=True)
    s.add_argument('--zoo-slug', default=None, help='Kaggle slug of the ranker dataset that replaces casmi26-zoo-z3a2-20261211')
    s.add_argument('--zoo-dir', default=None, help='local copy of that dataset')
    s.add_argument('--shards-dir', default=str(SHM / 'shards'))
    a = ap.parse_args()
    select_set(a.set)
    {'mask': cmd_mask, 'shards': cmd_shards, 'tree': cmd_tree}[a.cmd](a)
