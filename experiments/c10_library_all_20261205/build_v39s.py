#!/usr/bin/env python3
"""V39s (Claude, 05-12; mission 0.45; issue #15): C10 hybrid library = direct matching on every train spectrum, analog and
CSI prior exactly as V33a.

Why: the class-1 screen (d682be3) showed a large direct-match gain from every train spectrum, but C10b (a19f8a8, pre-registered)
showed the all-spectra top-256 window weakens the analog neighbours for classes 2/3 (mean -0.007), so V39r (plain swap) fails
its gate. V39s keeps the gain where it was measured and restores V33a behaviour elsewhere:
  - direct `library`/`dmax`/hit counts/top-1 and the entropy rows: top-256 over ALL rows (develuse/casmi26-library-asset-all);
  - analog neighbours: a separate top-256 over the cap-3 rows only (mask = row_id in develuse/casmi26-library-asset), same
    first-8-distinct-identity rule as V33a;
  - CSI background prior: unique SMILES of the cap-3 rows, so the sample and prior vector equal V33a's.
Everything else is byte-identical to V33a (nb 746be0ac).
Usage: python3 build_v39s.py [--push]
"""
from __future__ import annotations
import argparse, ast, copy, hashlib, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23'; BASE_SHA = '746be0ac'; OLD_CAND = 'V33a-V26e-BIO5-M23'
CAP_SRC, ALL_SRC = 'develuse/casmi26-library-asset', 'develuse/casmi26-library-asset-all'
CAND, SLUG, TITLE = 'V39s-V33a-LibHybrid', 'casmi26-v39s-v33a-library-hybrid', 'CASMI26 V39s V33a Library Hybrid'
POLICY_DIR = ROOT/'experiments/final_notebook'
sha = lambda b: hashlib.sha256(b).hexdigest()
ap = argparse.ArgumentParser(); ap.add_argument('--push', action='store_true'); A = ap.parse_args()


def embedded(cell_src):
    out = {}
    for node in ast.walk(ast.parse(cell_src)):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text':
            t = node.func.value
            if isinstance(t, ast.BinOp) and isinstance(t.right, ast.Constant) and node.args and isinstance(node.args[0], ast.Constant):
                out[t.right.value] = node.args[0].value
    return out


def sub1(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old)); return s.replace(old, new)


def patch_query_features(qf):
    qf = sub1(qf, "def candidate_panel(ctx, ranker, records, cfp, spectra, mass, v1, v2, keep=None, raws=None, v3=None):",
              "def candidate_panel(ctx, ranker, records, cfp, spectra, mass, v1, v2, keep=None, raws=None, v3=None, nbmask=None):", 'sig')
    qf = sub1(qf, "            if len(nb) < 8:\n", "            if len(nb) < 8 and nbmask is None:\n", 'nb gate')
    qf = sub1(qf, "        tot = sum(w for _, w in nb)\n",
              "        if nbmask is not None:   # V39s: analog neighbours from the cap-3 rows only (V33a), direct/entropy from all rows\n"
              "            sc2 = np.where(nbmask, sc, 0.); idx2 = np.argpartition(sc2, -kk)[-kk:]; idx2 = idx2[np.argsort(-sc2[idx2], kind='stable')]; seen2 = set()\n"
              "            for j in idx2:\n"
              "                if sc2[j] <= 0 or len(nb) >= 8:\n"
              "                    break\n"
              "                ident = ctx.ref_key(int(j))\n"
              "                if not ident or ident[0] in seen2:\n"
              "                    continue\n"
              "                seen2.add(ident[0]); rep = ident[1] if Chem.MolFromSmiles(ident[1]) is not None else ctx.ref_smiles[j]\n"
              "                nb.append((rep, float(sc2[j])**3))\n"
              "        tot = sum(w for _, w in nb)\n", 'nb pass')
    return qf


def patch_casmi_final(cf):
    cf = sub1(cf, "    ap.add_argument('--ranker-dir', type=Path);", "    ap.add_argument('--library-cap', type=Path); ap.add_argument('--ranker-dir', type=Path);", 'arg')
    cf = sub1(cf, "    LT, ref_smiles, ref_pol, em, ev, eo = load_library(a.library); ctx = LibraryContext(LT, ref_smiles, ref_pol, em, ev, eo, identity)\n",
              "    LT, ref_smiles, ref_pol, em, ev, eo = load_library(a.library); ctx = LibraryContext(LT, ref_smiles, ref_pol, em, ev, eo, identity)\n"
              "    CAPMASK = None   # V39s: hybrid library (direct on all rows, analog + CSI prior on the cap-3 rows)\n"
              "    if a.library_cap is not None:\n"
              "        _ra = pl.read_parquet(a.library/'refs.parquet', columns=['row_id'])['row_id'].to_numpy(); _rc = pl.read_parquet(a.library_cap/'refs.parquet', columns=['row_id'])['row_id'].to_numpy()\n"
              "        CAPMASK = np.isin(_ra, _rc); assert int(CAPMASK.sum()) == len(_rc), 'cap-3 rows missing from the full library'\n"
              "        log(stage='library_hybrid', rows=int(len(_ra)), cap_rows=int(CAPMASK.sum()))\n", 'capmask')
    cf = sub1(cf, "        _uniq_ref = sorted({s for s in ref_smiles if isinstance(s, str) and s})\n",
              "        _uniq_ref = sorted({s for s, _m in zip(ref_smiles, CAPMASK if CAPMASK is not None else [True]*len(ref_smiles)) if _m and isinstance(s, str) and s})\n", 'csi')
    cf = sub1(cf, "panel, fusion, dmax = candidate_panel(ctx, engine.model, records, m['cfp'], spectra, m['mass'], v1, v2, raws=raws, v3=v3)",
              "panel, fusion, dmax = candidate_panel(ctx, engine.model, records, m['cfp'], spectra, m['mass'], v1, v2, raws=raws, v3=v3, nbmask=CAPMASK)", 'call')
    return cf


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith(BASE_SHA), 'base notebook changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    ks = list(meta['kernel_sources']); assert ks.count(CAP_SRC) == 1 and ALL_SRC not in ks
    meta['kernel_sources'] = ks + [ALL_SRC]
    c1 = ''.join(nb['cells'][1]['source']); files = embedded(c1)
    qf_old, cf_old = files['query_features.py'], files['casmi_final.py']; assert sha(cf_old.encode()).startswith('86e9fd54')
    qf_new, cf_new = patch_query_features(qf_old), patch_casmi_final(cf_old)
    compile(qf_new, 'query_features', 'exec'); compile(cf_new, 'casmi_final', 'exec')
    c1 = sub1(c1, repr(qf_old), repr(qf_new), 'emb qf'); c1 = sub1(c1, repr(cf_old), repr(cf_new), 'emb cf'); nb['cells'][1]['source'] = c1.splitlines(True)
    c3 = ''.join(nb['cells'][3]['source'])
    c3 = sub1(c3, "LIB=next(INPUT.rglob('library_manifest.json')).parent\n",
              "_LIBS=sorted(INPUT.rglob('library_manifest.json'))   # V39s: two library assets (all spectra + cap 3), chosen by their manifest rule\n"
              "LIB=next(p.parent for p in _LIBS if json.loads(p.read_text()).get('rule','').startswith('C10: every train spectrum'))\n"
              "LIBCAP=next(p.parent for p in _LIBS if json.loads(p.read_text()).get('rule','').startswith('production priority, <=3'))\n"
              "for _n,_it in json.loads((LIBCAP/'library_manifest.json').read_text())['files'].items():\n"
              "    assert hashlib.file_digest((LIBCAP/_n).open('rb'),'sha256').hexdigest()==_it['sha256'],'cap-3 library asset hash mismatch: '+_n\n", 'lib select')
    c3 = c3.replace(OLD_CAND, CAND); nb['cells'][3]['source'] = c3.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); assert CAP_SRC in reg
    reg[ALL_SRC] = {**reg[CAP_SRC], 'evidence': reg[CAP_SRC]['evidence'] + '; C10 variant with every train spectrum (build_library_asset.py --cap 0, experiments/c10_library_all_20261205)'}
    refs = list(meta['dataset_sources']) + list(meta['kernel_sources']) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources(')); lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    nb['cells'][4]['source'] = lines
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = sub1(c5, "'--library',str(LIB),", "'--library',str(LIB),'--library-cap',str(LIBCAP),", 'arg')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    c5 = sub1(c5, f'"query_features.py": "{sha(qf_old.encode())}"', f'"query_features.py": "{sha(qf_new.encode())}"', 'manifest qf')
    nb['cells'][5]['source'] = c5.splitlines(True)
    s2 = ''.join(nb['cells'][2]['source'])
    if OLD_CAND in s2: nb['cells'][2]['source'] = s2.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', f'{OLD_CAND} (nb {BASE_SHA}) with the C10 hybrid library: direct library matching and entropy over every '
                                'train spectrum (develuse/casmi26-library-asset-all); analog neighbours and the CSI background prior from the cap-3 rows exactly as V33a. '
                                'Replication: experiments/c10_library_all_20261205 (builders, screens C10 and C10b, kernel notebooks).\n']
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in (0, 1, 2, 3, 4, 5):
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    chk = embedded(''.join(nb['cells'][1]['source'])); assert chk['casmi_final.py'] == cf_new and chk['query_features.py'] == qf_new
    assert all(chk[n] == files[n] for n in files if n not in ('casmi_final.py', 'query_features.py')), 'other embedded file changed'
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_internet=False)
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True); p = out/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    rp = out/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_sha256': sha(rp.read_bytes()), 'base': f'{OLD_CAND} nb {BASE_SHA}',
           'casmi_final_sha256': sha(cf_new.encode()), 'query_features_sha256': sha(qf_new.encode()),
           'diff': 'kernel source + library-asset-all; driver: --library-cap, CAPMASK (row_id), CSI prior from cap-3 SMILES, analog nb from cap-3 top-256; cell 3 selects both assets by manifest rule and hash-checks both',
           'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if A.push:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(out)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
