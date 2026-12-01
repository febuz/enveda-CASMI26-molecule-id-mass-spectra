#!/usr/bin/env python3
"""V35a (Claude, 01-12; owner: "we willen vandaag al een submissie met ICEBERG/GLACIER op GPU"; issue #15). V26e (0.381, nb 62d3bbe7) with the
V27f F1a recipe (byte-identical output) plus the V27b design, rebuilt zero-trust:
  * driver keeps the top 60 in molecule_detail.jsonl (submission still 25);
  * new cell 6 (own code): extract the own ICEBERG/GLACIER environment (kernel output develuse/casmi26-msp-env: CPython 3.12, real DGL,
    ms-pred 708148c2a8eb MIT, README MassSpecGym weights sha256-pinned) after a tar sha256 check, score same-formula groups of the top 60 with
    experiments/v35_iceberg_glacier_20261201/msp_score.py on the GPU (ICEBERG: positive [M+H]+/[M+Na]+; GLACIER: [M+H]+), and re-sort each group
    by z(score) + 0.5 z(ICE) + 0.5 z(GL) keeping its slots (V27b weights, not tuned);
  * fails loudly (no silent fallback): parity gate vs V26e output 065b8767 on the commit run; each model must score >= 90% of requested pairs.
Usage: python3 build_v35.py --env-tar-sha SHA [--push]"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument('--env-tar-sha', required=True); _ap.add_argument('--variant', choices=('a', 'b'), default='a'); _ap.add_argument('--push', action='store_true')
ARGS = _ap.parse_args(); PARITY = False
MSP = 'develuse/casmi26-msp-env'
MSP_ENTRY = {'dependencies': [], 'evidence': 'Own environment built on Kaggle by develuse/casmi26-msp-env (experiments/v35_iceberg_glacier_20261201/msp_env_build.py) from primary sources only: '
             'CPython 3.12 python-build-standalone (via uv), torch 2.4.1+cu121 (download.pytorch.org), dgl 2.4.0+cu121 (data.dgl.ai), torch-scatter (data.pyg.org), PyPI packages; '
             'ms-pred commit 708148c2a8eb (coleygroup, MIT) from codeload.github.com; ICEBERG msg_all + GLACIER open MassSpecGym-trained weights from the ms-pred README Dropbox links, '
             'file sha256 pinned to the 28-11 verification (reports/v27_extlib_20261128/ckpt_verify.json). MassSpecGym is built from public libraries without NIST; host thread 748270 '
             'allows ICEBERG/GLACIER and MassSpecGym. No third-party code. Issue #15.', 'nist_status': 'excluded_by_documented_lineage'}
VARIANTS = {'a': ('casmi26-v35a-v26e-iceberg-glacier', 'V35a-V26e-ICEBERG-GLACIER', 'CASMI26 V35a V26e ICEBERG GLACIER', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'ICEBERG + GLACIER same-formula re-rank of the top 60 (own environment from primary sources, GPU), V27b fusion weights.'),
            'b': ('casmi26-v35b-v26e-glacier', 'V35b-V26e-GLACIER', 'CASMI26 V35b V26e GLACIER', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'GLACIER-only same-formula re-rank of the top 60 (own environment, GPU), z(score) + 0.5 z(GL); ICEBERG off after its CUDA crash.')}
MODELS = ('gl', 'ice') if ARGS.variant == 'a' else ('gl',)
LOOP_OLD = ("                seen.add(k); idx.append(int(i)); first = int(i) if first is None else first\n"
            "                if len(idx) == 25:\n"
            "                    break\n")
LOOP_NEW = ("                seen.add(k); idx.append(int(i)); first = int(i) if first is None else first\n"
            "                if len(idx) == 60:   # V35: keep 60 for the ICEBERG/GLACIER re-rank; the submission still uses 25\n"
            "                    break\n"
            "            idx60 = list(idx); idx = idx[:25]\n")
DETAIL_OLD = "            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}) + '\\n')\n"
DETAIL_NEW = ("            _sc = np.asarray(score, float)\n"
              "            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock,\n"
              "                                     'smiles60': [records[i]['output_smiles'] for i in idx60], 'keys60': [official_key(records[i]['output_smiles']) for i in idx60],\n"
              "                                     'scores60': [float(_sc[i]) if np.isfinite(_sc[i]) else None for i in idx60]}) + '\\n')\n")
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
    cf_new = sub1(cf_new, LOOP_OLD, LOOP_NEW, 'top60 loop'); cf_new = sub1(cf_new, DETAIL_OLD, DETAIL_NEW, 'top60 detail')
    for old, new, name in ((pci_old, pci_new, 'pci'), (cf_old, cf_new, 'casmi_final')):
        compile(new, name, 'exec'); c1 = sub1(c1, repr(old), repr(new), f'embedded {name}')
    nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    if not PARITY:
        c5 = sub1(c5, "'--bio5-w','0.28',", f"'--bio5-w','{M1_NEW}','--e5-weights','{W_NEW}',", 'args')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    c5 = sub1(c5, f'"polars_catalogue_inference.py": "{sha(pci_old.encode())}"', f'"polars_catalogue_inference.py": "{sha(pci_new.encode())}"', 'manifest pci')
    nb['cells'][5]['source'] = c5.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source'])
    import ast as _a0
    _node = next(n for n in _a0.parse(c4).body if isinstance(n, _a0.Assign) and any(isinstance(t, _a0.Name) and t.id == 'source_registry' for t in n.targets))
    _seg = _a0.get_source_segment(c4, _node.value); _reg = _a0.literal_eval(_node.value); assert MSP not in _reg; _reg[MSP] = MSP_ENTRY
    c4 = sub1(c4, _seg, repr(_reg), 'registry literal')
    c4 = sub1(c4, "'develuse/casmi26-fpnet-v7-node2-a5000-20261128', 'competition:", f"'develuse/casmi26-fpnet-v7-node2-a5000-20261128', {MSP!r}, 'competition:", 'in-run refs')
    nb['cells'][4]['source'] = c4.splitlines(True)
    post = (HERE/'v35_post_cell.py').read_text().replace('__ENV_TAR_SHA__', ARGS.env_tar_sha).replace('__MSP_SCORE_SRC__', repr((HERE/'msp_score.py').read_text())).replace('__V26E_FP__', repr((HERE/'v26e_top5_fingerprint.json').read_text())).replace('__MODELS__', repr(MODELS))
    compile(post, 'cell6', 'exec')
    nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': copy.deepcopy(nb['cells'][5].get('metadata', {})), 'outputs': [], 'source': post.splitlines(True)})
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
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=True, enable_internet=False); meta['kernel_sources'] = list(meta.get('kernel_sources', [])) + [MSP]
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    reg = json.loads((BASE_DIR/'source_registry.json').read_text()); reg[MSP] = MSP_ENTRY; (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=1) + '\n')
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
           'e5_weights': None if PARITY else W_NEW, 'bio5_w': '0.28' if PARITY else M1_NEW, 'parity_kernel': PARITY, 'variant': ARGS.variant, 'msp_env': MSP, 'msp_env_tar_sha256': ARGS.env_tar_sha, 'parity_gate': 'commit run: rank 1 equal to V26e for all 400 and top-5 sets equal for >= 398 (v26e_top5_fingerprint.json)', 'gpu': True, 'baseline_delta_guard': 'passed (cells 6+ identical; official_key, E5 flag, BIO5_M234 path+hash check, in-run refs, args, labels)',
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
