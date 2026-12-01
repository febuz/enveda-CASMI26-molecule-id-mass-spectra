#!/usr/bin/env python3
"""V33a (Claude, 01-12; owner: "pak de eerdere versies weer op", AlphaFold thread; issue #15). V26e (0.381, nb 62d3bbe7) with the V27f F1a fast path
and the BIO5 M2 (Rhea/Swiss-Prot enzyme evidence) + M3 (AlphaFold DB v6 / AlphaFill pockets) layer switched on at the production BIO5 weight 0.28.
History: M2+M3 were only ever tested in V22-BIO5 at bio5_w 0.06 (output identical to M1-only); V23a raised the weight to 0.28 for M1 alone.
Changes on V26e: cell 1 (F1a + --e5-weights flag, as V27f/V32), cell 3 (BIO5_M234 resolves to the own kernel output develuse/casmi26-bio5-m234-evidence,
files sha256-checked against reports/bio5_m234_evidence_20261124/out/bio5_m234_audit.json), cell 4 (in-run references include that source), cell 5
('--bio5-m234-dir'), labels; kernel metadata adds the kernel source. E5 weights and M1 weight stay V26e.
Usage: python3 build_v33.py [--push]"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument('--push', action='store_true')
ARGS = _ap.parse_args(); PARITY = False
M234 = 'develuse/casmi26-bio5-m234-evidence'
SHAS = {'m2_enzyme_orthology.parquet': 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c',
        'm3_molecule_alphafold.parquet': '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01'}
VARIANTS = {'a': ('casmi26-v33a-v26e-bio5-m23', 'V33a-V26e-BIO5-M23', 'CASMI26 V33a V26e BIO5 M23', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'BIO5 M2 (Rhea/Swiss-Prot enzymes) + M3 (AlphaFold/AlphaFill) switched on at the production BIO5 weight 0.28; E5 and M1 weights as V26e.')}
ARGS.variant = 'a'
SLUG, CAND, TITLE, W_NEW, M1_NEW, WHAT = VARIANTS[ARGS.variant]; assert W_NEW and M1_NEW and len(W_NEW.split(',')) == 5, 'variant c needs --e5 and --m1'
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
    for old, new, name in ((pci_old, pci_new, 'pci'), (cf_old, cf_new, 'casmi_final')):
        compile(new, name, 'exec'); c1 = sub1(c1, repr(old), repr(new), f'embedded {name}')
    nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    if not PARITY:
        c5 = sub1(c5, "'--bio5-w','0.28',", f"'--bio5-w','{M1_NEW}','--e5-weights','{W_NEW}','--bio5-m234-dir',str(BIO5_M234),", 'args')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    c5 = sub1(c5, f'"polars_catalogue_inference.py": "{sha(pci_old.encode())}"', f'"polars_catalogue_inference.py": "{sha(pci_new.encode())}"', 'manifest pci')
    nb['cells'][5]['source'] = c5.splitlines(True)
    c3 = ''.join(nb['cells'][3]['source'])
    c3 = sub1(c3, "BIO5_M234=None", "BIO5_M234=next(p.parent for p in INPUT.rglob('m3_molecule_alphafold.parquet') if 'bio5-m234' in str(p) or 'bio5_m234' in str(p))\n"
              f"for _n,_h in {SHAS!r}.items():\n    assert hashlib.file_digest((BIO5_M234/_n).open('rb'),'sha256').hexdigest()==_h,'BIO5 M2/M3 hash mismatch: '+_n", 'm234')
    nb['cells'][3]['source'] = c3.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source']); assert repr(M234) in c4, 'registry lacks M234'
    c4 = sub1(c4, "'develuse/casmi26-fpnet-v7-node2-a5000-20261128', 'competition:", f"'develuse/casmi26-fpnet-v7-node2-a5000-20261128', {M234!r}, 'competition:", 'in-run refs')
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
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=False, enable_internet=False); meta['kernel_sources'] = list(meta.get('kernel_sources', [])) + [M234]
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_bytes((BASE_DIR/'source_registry.json').read_bytes()); reg = json.loads((BASE_DIR/'source_registry.json').read_text())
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
           'e5_weights': None if PARITY else W_NEW, 'bio5_w': '0.28' if PARITY else M1_NEW, 'parity_kernel': PARITY, 'variant': ARGS.variant, 'bio5_m234': M234, 'bio5_m234_sha256': SHAS, 'baseline_delta_guard': 'passed (cells 6+ identical; official_key, E5 flag, BIO5_M234 path+hash check, in-run refs, args, labels)',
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
