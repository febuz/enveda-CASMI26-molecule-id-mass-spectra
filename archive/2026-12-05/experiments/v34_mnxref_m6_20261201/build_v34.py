#!/usr/bin/env python3
"""V34 (Claude, 01-12; owner: "doe zo snel mogelijk een notebook submissie met MetaCyc en KEGG erbij"; issue #15/#19).
KEGG and MetaCyc themselves need commercial licences and fail competition rule 2.6, so M6 uses MetaNetX MNXref 4.5 (CC BY 4.0) only:
per-InChIKey14 KEGG/MetaCyc membership flags from MNXref cross-references + MNXref reaction degree (experiments/v34_mnxref_m6_20261201/mnxref_m6.py),
produced on Kaggle by the generator kernel develuse/casmi26-mnxref-m6 (url + sha256).
  a = V34a: V33a (V26e + BIO5 M2+M3) + M6          b = V34b: V26e + M6 only
Driver patch (cell 1, on top of the V27f recipe): --bio5-m6 PATH; the M6 score enters the BIO5 bonus exactly like M2/M3 (bio5_w * m6, top 150).
Cell 3 resolves and sha256-checks the M6 parquet (and M2/M3 for a); cell 4 registry + in-run refs; cell 5 args; kernel sources.
Usage: python3 build_v34.py --variant a|b --m6-sha SHA256 [--push]"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument('--variant', choices=('a', 'b'), required=True); _ap.add_argument('--m6-sha', required=True); _ap.add_argument('--push', action='store_true')
ARGS = _ap.parse_args(); PARITY = False
M234 = 'develuse/casmi26-bio5-m234-evidence'
SHAS = {'m2_enzyme_orthology.parquet': 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c',
        'm3_molecule_alphafold.parquet': '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01'}
M6K = 'develuse/casmi26-mnxref-m6'
M6_ENTRY = {'dependencies': [], 'evidence': 'Own derived asset built on Kaggle by develuse/casmi26-mnxref-m6 from MetaNetX MNXref 4.5 (CC BY 4.0, metanetx.org/mnxdoc/mnxref.html) '
            'downloaded by url + sha256 (chem_prop 8463f8ee, chem_xref ba2451ff, reac_prop 8582cc18): per-InChIKey14 KEGG/MetaCyc membership flags from MNXref '
            'cross-references and MNXref reaction degree only; no KEGG or MetaCyc content; code experiments/v34_mnxref_m6_20261201/mnxref_m6.py; issue #15/#19; no NIST.',
            'nist_status': 'excluded_by_documented_lineage'}
VARIANTS = {'a': ('casmi26-v34a-v33a-mnxref-m6', 'V34a-V33a-MNXref-M6', 'CASMI26 V34a V33a MNXref M6', True,
                  'V33a (BIO5 M2 enzymes + M3 AlphaFold at 0.28) plus M6: KEGG/MetaCyc membership and reaction degree via MetaNetX MNXref (CC BY 4.0).'),
            'b': ('casmi26-v34b-v26e-mnxref-m6', 'V34b-V26e-MNXref-M6', 'CASMI26 V34b V26e MNXref M6', False,
                  'V26e plus M6 only: KEGG/MetaCyc membership and reaction degree via MetaNetX MNXref (CC BY 4.0); no M2/M3.')}
SLUG, CAND, TITLE, USE_M234, WHAT = VARIANTS[ARGS.variant]; W_NEW, M1_NEW = '0.40,0.20,0.15,0.10,0.15', '0.28'
OUT_DIR = HERE/'kaggle'/SLUG
OLD_CAND = 'V26e-V26a-CSIBayesLogOdds50-FPNetV7-Node2-A5000'; POLICY_DIR = ROOT/'experiments/final_notebook'
sha = lambda b: hashlib.sha256(b).hexdigest()


def embedded(cell_src):
    ns = {}; tmp = HERE/'_extract'; tmp.mkdir(exist_ok=True)
    exec(compile(cell_src.replace("PROJECT=Path('/tmp/casmi_final')", f"PROJECT=Path({str(tmp)!r})"), 'cell1', 'exec'), ns)
    return {p.name: p.read_text() for p in tmp.iterdir() if p.is_file()}


def sub1(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old)); return s.replace(old, new)


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('62d3bbe7'), 'V26e source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    c1 = ''.join(nb['cells'][1]['source']); files = embedded(c1)
    assert sha(files['casmi_final.py'].encode()).startswith('a0436cf7')
    pci_old = files['polars_catalogue_inference.py']; cf_old = files['casmi_final.py']
    pci_new = sub1(pci_old, "def official_key(smiles):\n    molecule = Chem.MolFromSmiles(smiles)",
                   "def official_key(smiles):\n    hit = KNOWN_IDENTITIES.get(smiles)   # V27f F1a: checksummed structure cache first (same value by construction)\n"
                   "    if hit is not None:\n        return hit[0]\n    molecule = Chem.MolFromSmiles(smiles)", 'official_key')
    cf_new = sub1(cf_old, "    ap.add_argument('--h2e-ranker-dir',",
                  "    ap.add_argument('--e5-weights', default='0.40,0.20,0.15,0.10,0.15', help='V27f: E5_specR4 weights PROD,E_bal,E_spec,R4_bal,R4_spec (default = V23b)')\n"
                  "    ap.add_argument('--h2e-ranker-dir',", 'e5 flag')
    cf_new = sub1(cf_new, "score = 0.40 * _zn(rank) + 0.20 * _zn(_rb) + 0.15 * _zn(_rn) + 0.10 * _zn(_r4b) + 0.15 * _zn(_r4s) + float(cfg.get('w_pop', 0.)) * pop",
                  "_w5 = [float(x) for x in a.e5_weights.split(',')]; assert len(_w5) == 5\n"
                  "                            score = _w5[0] * _zn(rank) + _w5[1] * _zn(_rb) + _w5[2] * _zn(_rn) + _w5[3] * _zn(_r4b) + _w5[4] * _zn(_r4s) + float(cfg.get('w_pop', 0.)) * pop", 'e5 weights')
    cf_new = sub1(cf_new, "    ap.add_argument('--bio5-w', type=float, default=0.06,",
                  "    ap.add_argument('--bio5-m6', type=Path, default=None, help='V34: M6 parquet (MNXref KEGG/MetaCyc membership + reaction degree, ik14 -> m6)')\n"
                  "    ap.add_argument('--bio5-w', type=float, default=0.06,", 'm6 flag')
    cf_new = sub1(cf_new, "    bio5_m1_km, bio5_m2_sc, bio5_m3_sc = {}, {}, {}",
                  "    bio5_m1_km, bio5_m2_sc, bio5_m3_sc = {}, {}, {}\n"
                  "    bio5_m6_sc = dict(pl.read_parquet(a.bio5_m6, columns=['ik14', 'm6']).iter_rows()) if a.bio5_m6 is not None else {}", 'm6 load')
    cf_new = sub1(cf_new, "    if bio5_m1_km or bio5_m2_sc or bio5_m3_sc:\n        log(stage='bio5_11100_loaded', m1_keys=len(bio5_m1_km), m2_keys=len(bio5_m2_sc), m3_keys=len(bio5_m3_sc), w=a.bio5_w)",
                  "    if bio5_m1_km or bio5_m2_sc or bio5_m3_sc or bio5_m6_sc:\n        log(stage='bio5_11100_loaded', m1_keys=len(bio5_m1_km), m2_keys=len(bio5_m2_sc), m3_keys=len(bio5_m3_sc), m6_keys=len(bio5_m6_sc), w=a.bio5_w)", 'm6 log')
    cf_new = sub1(cf_new, "if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc):", "if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc or bio5_m6_sc):", 'm6 gate')
    _i = ' ' * 32
    cf_new = sub1(cf_new, f"{_i}_v3 = bio5_m3_sc.get(_ck)\n{_i}if _v3 is not None:\n{_i}    _d_tot += a.bio5_w * _v3\n",
                  f"{_i}_v3 = bio5_m3_sc.get(_ck)\n{_i}if _v3 is not None:\n{_i}    _d_tot += a.bio5_w * _v3\n{_i}_v6 = bio5_m6_sc.get(_ck)\n{_i}if _v6 is not None:\n{_i}    _d_tot += a.bio5_w * _v6\n", 'm6 term')
    cf_new = sub1(cf_new, "'bio5_w': float(a.bio5_w),", "'bio5_w': float(a.bio5_w), 'bio5_m6_keys': len(bio5_m6_sc),", 'm6 report')
    for old, new, name in ((pci_old, pci_new, 'pci'), (cf_old, cf_new, 'casmi_final')):
        compile(new, name, 'exec'); c1 = sub1(c1, repr(old), repr(new), f'embedded {name}')
    nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    if not PARITY:
        c5 = sub1(c5, "'--bio5-w','0.28',", f"'--bio5-w','{M1_NEW}','--e5-weights','{W_NEW}'," + ("'--bio5-m234-dir',str(BIO5_M234)," if USE_M234 else '') + "'--bio5-m6',str(BIO5_M6),", 'args')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    c5 = sub1(c5, f'"polars_catalogue_inference.py": "{sha(pci_old.encode())}"', f'"polars_catalogue_inference.py": "{sha(pci_new.encode())}"', 'manifest pci')
    nb['cells'][5]['source'] = c5.splitlines(True)
    c3 = ''.join(nb['cells'][3]['source'])
    m6_line = ("BIO5_M6=next(p for p in INPUT.rglob('m6_mnxref.parquet') if 'mnxref' in str(p))\n"
               f"assert hashlib.file_digest(BIO5_M6.open('rb'),'sha256').hexdigest()=={ARGS.m6_sha!r},'M6 MNXref hash mismatch'")
    if USE_M234:
        c3 = sub1(c3, "BIO5_M234=None", "BIO5_M234=next(p.parent for p in INPUT.rglob('m3_molecule_alphafold.parquet') if 'bio5-m234' in str(p) or 'bio5_m234' in str(p))\n"
                  f"for _n,_h in {SHAS!r}.items():\n    assert hashlib.file_digest((BIO5_M234/_n).open('rb'),'sha256').hexdigest()==_h,'BIO5 M2/M3 hash mismatch: '+_n\n" + m6_line, 'm234')
    else:
        c3 = sub1(c3, "BIO5_M234=None", "BIO5_M234=None\n" + m6_line, 'm6 only')
    nb['cells'][3]['source'] = c3.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source']); assert repr(M234) in c4, 'registry lacks M234'
    import ast as _a0
    _node = next(n for n in _a0.parse(c4).body if isinstance(n, _a0.Assign) and any(isinstance(t, _a0.Name) and t.id == 'source_registry' for t in n.targets))
    _seg = _a0.get_source_segment(c4, _node.value); _reg = _a0.literal_eval(_node.value); assert M6K not in _reg; _reg[M6K] = M6_ENTRY
    c4 = sub1(c4, _seg, repr(_reg), 'registry literal')
    _new = (f"{M234!r}, " if USE_M234 else '') + f"{M6K!r}, "
    c4 = sub1(c4, "'develuse/casmi26-fpnet-v7-node2-a5000-20261128', 'competition:", f"'develuse/casmi26-fpnet-v7-node2-a5000-20261128', {_new}'competition:", 'in-run refs')
    nb['cells'][4]['source'] = c4.splitlines(True)
    for k in (0, 2, 3):
        s = ''.join(nb['cells'][k]['source'])
        if OLD_CAND in s:
            nb['cells'][k]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n', f'V26e (public 0.381, nb 62d3bbe7) with the V27f F1a fast path (byte-identical output). {WHAT} Candidate pools unchanged.\n']
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in (0, 1, 2, 3, 4, 5):
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    chk = embedded(''.join(nb['cells'][1]['source'])); assert chk['polars_catalogue_inference.py'] == pci_new and chk['casmi_final.py'] == cf_new
    assert all(chk[n] == files[n] for n in files if n not in ('polars_catalogue_inference.py', 'casmi_final.py')), 'other embedded file changed'
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=False, enable_internet=False); meta['kernel_sources'] = list(meta.get('kernel_sources', [])) + ([M234] if USE_M234 else []) + [M6K]
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    reg = json.loads((BASE_DIR/'source_registry.json').read_text()); reg[M6K] = M6_ENTRY; (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=1) + '\n')
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    import ast as _ast
    _call = next(n for n in _ast.walk(_ast.parse(c4)) if isinstance(n, _ast.Call) and getattr(n.func, 'attr', '') == 'validate_sources')
    assert set(_ast.literal_eval(_call.args[0])) == set(refs), 'in-run references differ from kernel metadata'
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    rp = OUT_DIR/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(rp.relative_to(ROOT)), 'registry_sha256': sha(rp.read_bytes()),
           'base': 'V26e nb 62d3bbe7 (public 0.381, ref 59042373)', 'casmi_final_sha256': sha(cf_new.encode()), 'polars_catalogue_inference_sha256': sha(pci_new.encode()),
           'e5_weights': None if PARITY else W_NEW, 'bio5_w': '0.28' if PARITY else M1_NEW, 'parity_kernel': PARITY, 'variant': ARGS.variant, 'bio5_m234': M234 if USE_M234 else None, 'bio5_m234_sha256': SHAS if USE_M234 else None, 'm6': M6K, 'm6_sha256': ARGS.m6_sha, 'baseline_delta_guard': 'passed (cells 6+ identical; official_key, E5 flag, BIO5_M234 path+hash check, in-run refs, args, labels)',
           'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if ARGS.push:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
