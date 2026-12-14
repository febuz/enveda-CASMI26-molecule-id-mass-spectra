#!/usr/bin/env python3
"""Finalist-1-Safe-MaxCat: Safe-Max + catalog-fp-20261207 as a candidate channel (Claude, 10-12; owner: "integreer dit").

catalog-fp-20261207 (zcode, develuse/*): 9,021,886 mass-relevant single-step derivatives of train+COCONUT+LOTUS pool
structures, a deterministic mass-stratified subset of the allowlisted ishankarnick/casmi26-vt0 tier (owner 03-12).
Channel (embedded casmi_final.py, after the PubChem channel, before T2): catalogue rows within ±catalog_ppm of the query
neutral mass; Morgan r2/4096 computed at runtime with the same PCGEN as the PubChem channel (no packed-fp bit-order risk);
FPNet probability-Tanimoto; top --catalog-k enter engine.candidates flagged catalog_vt=True with expansion=False (like PubChem rows; expansion=True
would inherit the R3 novel-hide artefact, see FEATURES_500.md); parent_pop 0. Done report: catalog_k,
catalog_median_per_molecule. Notebook: CATVT resolved from INPUT (catalog_subset.parquet, sha256 asserted), CFG catalog_k,
allow_precomputed_vt0 True (the catalogue is vt0-derived), stage-5 args. Exact-once edits; fails on any anchor mismatch.

Usage: catalog_on_max.py --notebook MAX.ipynb --out OUT.ipynb --catalog-sha256 SHA [--k 100] [--label Finalist-1-Safe-MaxCat]
"""
import argparse, ast, hashlib, json
from pathlib import Path

from remove_limits import module_dicts, once, rewrite_dict, sha

MAX_SHA = 'd4296d3afc3b8f95'
CF = [
    ('args', "ap.add_argument('--pubchem-k2', type=int, default=0)",
     "ap.add_argument('--pubchem-k2', type=int, default=0)\n"
     "    ap.add_argument('--catalog-vt', type=Path, default=None, help='catalog-fp-20261207 dir (catalog_subset.parquet: smiles, exact_mass, n_par, pc_flag)')\n"
     "    ap.add_argument('--catalog-k', type=int, default=100); ap.add_argument('--catalog-ppm', type=float, default=10.)"),
    ('load', "    PCL = {}   # X7: own PubChem layer, 50-Da shards loaded lazily (LRU of 2)",
     "    PCL = {}   # X7: own PubChem layer, 50-Da shards loaded lazily (LRU of 2)\n"
     "    CAT = pl.read_parquet(next(a.catalog_vt.rglob('catalog_subset.parquet')), columns=['smiles', 'exact_mass']).sort('exact_mass') if a.catalog_vt is not None else None   # MaxCat\n"
     "    CATM = CAT['exact_mass'].to_numpy() if CAT is not None else None"),
    ('lists', "nexp = []; npc = []; nt2 = []; pcw = []; pc_noprob = []", "nexp = []; npc = []; nt2 = []; pcw = []; pc_noprob = []; ncat = []"),
    ('channel', "            if a.t2_k:   # T2:",
     "            if CAT is not None and mid in probs:   # MaxCat: catalog-fp (vt0-derived single-step derivatives), FPNet prob-Tanimoto top K, catalog_vt (not expansion)\n"
     "                _tol = max(.003, abs(mass)*a.catalog_ppm*1e-6); _i0, _i1 = int(np.searchsorted(CATM, mass-_tol)), int(np.searchsorted(CATM, mass+_tol, side='right'))\n"
     "                if _i1 > _i0:\n"
     "                    _cw = CAT.slice(_i0, _i1-_i0); _pr = next(iter(probs[mid].values())) if 'ens' not in probs[mid] else probs[mid]['ens']; _ps = float(_pr.sum())\n"
     "                    _sc = np.full(_cw.height, -1.0)\n"
     "                    for _i, _s in enumerate(_cw['smiles'].to_list()):\n"
     "                        _m = Chem.MolFromSmiles(_s)\n"
     "                        if _m is not None:\n"
     "                            _on = list(PCGEN.GetFingerprint(_m).GetOnBits()); _in = float(_pr[_on].sum()); _sc[_i] = _in/(_ps+len(_on)-_in+1e-6)\n"
     "                    _top = np.argsort(-_sc, kind='stable')[:a.catalog_k]\n"
     "                    _sel = _cw[_top.tolist()].select('smiles', pl.col('exact_mass').alias('mass'), pl.lit(False).alias('coconut')).sort('mass')\n"
     "                    try:\n"
     "                        _extra = engine.candidates(_sel, mass)\n"
     "                    except ValueError:\n"
     "                        _extra = []\n"
     "                    _have = {(r['key'], r.get('output_smiles') or r.get('smiles', '')) for r in records}\n"
     "                    for r in _extra:\n"
     "                        _iso_k = (r['key'], r.get('output_smiles') or r.get('smiles', ''))\n"
     "                        if _iso_k not in _have:\n"
     "                            r['expansion'] = False; r['catalog_vt'] = True; r['parent_pop'] = 0.; records.append(r); _have.add(_iso_k)\n"
     "                ncat.append(sum(1 for r in records if r.get('catalog_vt')))\n"
     "            if a.t2_k:   # T2:"),
    ('report', "'pubchem_k2': a.pubchem_k2, 'csi_max': a.csi_max,",
     "'pubchem_k2': a.pubchem_k2, 'csi_max': a.csi_max, 'catalog_k': a.catalog_k, 'catalog_median_per_molecule': float(np.median(ncat)) if ncat else 0.,"),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--notebook', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--catalog-sha256', required=True); ap.add_argument('--k', type=int, default=100); ap.add_argument('--label', default='Finalist-1-Safe-MaxCat')
    a = ap.parse_args()
    raw = a.notebook.read_bytes(); src_sha = hashlib.sha256(raw).hexdigest(); assert src_sha.startswith(MAX_SHA), src_sha[:16]
    nb = json.loads(raw.decode('utf-8')); base_nb = json.loads(raw.decode('utf-8'))
    src_of = lambda i: ''.join(nb['cells'][i]['source']); set_src = lambda i, s: nb['cells'][i].__setitem__('source', s.splitlines(keepends=True))
    rec = {'source_notebook_sha256': src_sha, 'label': a.label, 'catalog_k': a.k, 'catalog_sha256': a.catalog_sha256}
    idx = next(i for i, c in enumerate(nb['cells']) if '_BASE_MODULES = {' in ''.join(c['source']))
    src = src_of(idx); dicts = module_dicts(src); base = ast.literal_eval(dicts['_BASE_MODULES'].value); cf0 = base['casmi_final.py']; cf = cf0
    for what, old, new in CF:
        cf = once(cf, old, new, what)
    compile(cf, 'casmi_final.py', 'exec'); base['casmi_final.py'] = cf
    src = rewrite_dict(src, dicts['_BASE_MODULES'], '_BASE_MODULES', base); compile(src, 'modules', 'exec')
    for n, d in module_dicts(src).items():
        if n != '_BASE_MODULES':
            assert ast.literal_eval(d.value) == ast.literal_eval(dicts[n].value), n
    set_src(idx, src); rec['casmi_final'] = [sha(cf0), sha(cf)]
    icfg = next(i for i, c in enumerate(nb['cells']) if "'pubchem_popw':" in ''.join(c['source']) and 'CFG = {' in ''.join(c['source']))
    s = src_of(icfg)
    s = once(s, "'pubchem_k2': 300,", f"'pubchem_k2': 300,\n 'catalog_k': {a.k},", 'CFG catalog_k')
    s = once(s, "'allow_precomputed_vt0': False,", "'allow_precomputed_vt0': True,", 'CFG vt0 policy')
    s = once(s, "CFG = {'candidate': 'Finalist-1-Safe-Max'", f"CFG = {{'candidate': {a.label!r}", 'CFG label')
    compile(s, 'cfg', 'exec'); set_src(icfg, s)
    i5 = next(i for i, c in enumerate(nb['cells']) if '_cf_args = [' in ''.join(c['source']))
    s5 = once(src_of(i5), '_cf_args = [',
              f"CATVT = next(p.parent for p in INPUT.rglob('catalog_subset.parquet'))\n"
              f"assert hashlib.file_digest((CATVT / 'catalog_subset.parquet').open('rb'), 'sha256').hexdigest() == {a.catalog_sha256!r}, 'catalog_subset sha256'\n"
              "_cf_args = [\n    \"--catalog-vt\", str(CATVT), \"--catalog-k\", str(CFG['catalog_k']),", 'stage-5 catalog args')
    compile(s5, 'stage5', 'exec'); set_src(i5, s5)
    changed = [i for i, (c0, c1) in enumerate(zip(base_nb['cells'], nb['cells'])) if c0 != c1]
    assert changed == sorted({idx, icfg, i5}), changed
    rec['changed_cells'] = changed
    a.out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); rec['out_notebook_sha256'] = hashlib.sha256(a.out.read_bytes()).hexdigest()
    print(json.dumps(rec, indent=1))


if __name__ == '__main__':
    main()
