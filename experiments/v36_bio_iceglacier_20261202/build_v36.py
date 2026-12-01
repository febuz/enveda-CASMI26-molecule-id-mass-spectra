#!/usr/bin/env python3
"""V36 (Claude, 01-12 for 02-12; owner goal: LB > 0.40 on 02-12; issue #15). Stacks the two strongest added layers on the fixed V26e weights:
V34a's biology layer (BIO5 M2 Rhea enzymes + M3 AlphaFold/AlphaFill + M6 KEGG/MetaCyc membership via MNXref, all at bio5_w 0.28) and the
V35a ICEBERG + GLACIER same-formula re-rank (own GPU environment; fixed V27b fusion weights). Built from build_v35.py plus the V34 driver patches.
  a = V36a: V34a + ICE + GL        c = V36c: V34a + ICE only
Parity gate: rank 1 equal to V34a's CPU commit output for all 400 and top-5 sets for >= 398 (v34a_top5_fingerprint.json).
Usage: python3 build_v36.py --variant a|c --env-tar-sha SHA --m6-sha SHA [--push]"""
from __future__ import annotations
import copy, hashlib, json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; V35 = HERE.parent/'v35_iceberg_glacier_20261201'
BASE_DIR = ROOT/'experiments/v26e_v26a_fpnetv7_20261128/kaggle/casmi26-v26e-v26a-fpnet-v7'
import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument('--env-tar-sha', required=True); _ap.add_argument('--variant', choices=('a', 'c', 'd', 'e'), default='a'); _ap.add_argument('--m6-sha', default=''); _ap.add_argument('--push', action='store_true')
ARGS = _ap.parse_args(); PARITY = False
MSP = 'develuse/casmi26-msp-env'
MSP_ENTRY = {'dependencies': [], 'evidence': 'Own environment built on Kaggle by develuse/casmi26-msp-env (experiments/v35_iceberg_glacier_20261201/msp_env_build.py) from primary sources only: '
             'CPython 3.12 python-build-standalone (via uv), torch 2.4.1+cu121 (download.pytorch.org), dgl 2.4.0+cu121 (data.dgl.ai), torch-scatter (data.pyg.org), PyPI packages; '
             'ms-pred commit 708148c2a8eb (coleygroup, MIT) from codeload.github.com; ICEBERG msg_all + GLACIER open MassSpecGym-trained weights from the ms-pred README Dropbox links, '
             'file sha256 pinned to the 28-11 verification (reports/v27_extlib_20261128/ckpt_verify.json). MassSpecGym is built from public libraries without NIST; host thread 748270 '
             'allows ICEBERG/GLACIER and MassSpecGym. No third-party code. Issue #15.', 'nist_status': 'excluded_by_documented_lineage'}
VARIANTS = {'a': ('casmi26-v36a-v34a-iceberg-glacier', 'V36a-V34a-ICEBERG-GLACIER', 'CASMI26 V36a V34a ICEBERG GLACIER', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'V34a (BIO5 M2/M3 + M6 MNXref at 0.28) plus the ICEBERG + GLACIER same-formula re-rank of the top 60 (own GPU environment), V27b fusion weights.'),
            'c': ('casmi26-v36c-v34a-iceberg', 'V36c-V34a-ICEBERG', 'CASMI26 V36c V34a ICEBERG', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'V34a (BIO5 M2/M3 + M6 MNXref at 0.28) plus the ICEBERG-only same-formula re-rank of the top 60 (own GPU environment), z + 0.5 z(ICE).'),
            'd': ('casmi26-v36d-v33a-iceberg-glacier', 'V36d-V33a-ICEBERG-GLACIER', 'CASMI26 V36d V33a ICEBERG GLACIER', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'V33a (0.385; BIO5 M2/M3 at 0.28, no M6) plus the ICEBERG + GLACIER same-formula re-rank of the top 60 (own GPU environment), V27b fusion weights.'),
            'e': ('casmi26-v36e-v33a-iceberg', 'V36e-V33a-ICEBERG', 'CASMI26 V36e V33a ICEBERG', '0.40,0.20,0.15,0.10,0.15', '0.28',
                  'V33a (0.385; BIO5 M2/M3 at 0.28, no M6) plus the ICEBERG-only same-formula re-rank of the top 60 (own GPU environment), z + 0.5 z(ICE).')}
USE_M6 = ARGS.variant in ('a', 'c'); assert ARGS.m6_sha or not USE_M6, '--m6-sha required for a/c'
SHAS = {'m2_enzyme_orthology.parquet': 'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c',
        'm3_molecule_alphafold.parquet': '76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01'}
M234 = 'develuse/casmi26-bio5-m234-evidence'
M6K = 'develuse/casmi26-mnxref-m6'
M6_ENTRY = {'dependencies': [], 'evidence': 'Own derived asset built on Kaggle by develuse/casmi26-mnxref-m6 from MetaNetX MNXref 4.5 (CC BY 4.0, metanetx.org/mnxdoc/mnxref.html) '
            'downloaded by url + sha256 (chem_prop 8463f8ee, chem_xref ba2451ff, reac_prop 8582cc18): per-InChIKey14 KEGG/MetaCyc membership flags from MNXref '
            'cross-references and MNXref reaction degree only; no KEGG or MetaCyc content; code experiments/v34_mnxref_m6_20261201/mnxref_m6.py; issue #15/#19; no NIST.',
            'nist_status': 'excluded_by_documented_lineage'}
MODELS = ('gl', 'ice') if ARGS.variant in ('a', 'd') else ('ice',)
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
    if USE_M6:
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
    cf_new = sub1(cf_new, LOOP_OLD, LOOP_NEW, 'top60 loop'); cf_new = sub1(cf_new, DETAIL_OLD, DETAIL_NEW, 'top60 detail')
    for old, new, name in ((pci_old, pci_new, 'pci'), (cf_old, cf_new, 'casmi_final')):
        compile(new, name, 'exec'); c1 = sub1(c1, repr(old), repr(new), f'embedded {name}')
    nb['cells'][1]['source'] = c1.splitlines(True)
    c5 = ''.join(nb['cells'][5]['source'])
    if not PARITY:
        c5 = sub1(c5, "'--bio5-w','0.28',", f"'--bio5-w','{M1_NEW}','--e5-weights','{W_NEW}','--bio5-m234-dir',str(BIO5_M234)," + ("'--bio5-m6',str(BIO5_M6)," if USE_M6 else ''), 'args')
    c5 = sub1(c5, f'"casmi_final.py": "{sha(cf_old.encode())}"', f'"casmi_final.py": "{sha(cf_new.encode())}"', 'manifest cf')
    c5 = sub1(c5, f'"polars_catalogue_inference.py": "{sha(pci_old.encode())}"', f'"polars_catalogue_inference.py": "{sha(pci_new.encode())}"', 'manifest pci')
    nb['cells'][5]['source'] = c5.splitlines(True)
    c3 = ''.join(nb['cells'][3]['source'])
    c3 = sub1(c3, "BIO5_M234=None", "BIO5_M234=next(p.parent for p in INPUT.rglob('m3_molecule_alphafold.parquet') if 'bio5-m234' in str(p) or 'bio5_m234' in str(p))\n"
              f"for _n,_h in {SHAS!r}.items():\n    assert hashlib.file_digest((BIO5_M234/_n).open('rb'),'sha256').hexdigest()==_h,'BIO5 M2/M3 hash mismatch: '+_n"
              + ("\nBIO5_M6=next(p for p in INPUT.rglob('m6_mnxref.parquet') if 'mnxref' in str(p))\n"
                 f"assert hashlib.file_digest(BIO5_M6.open('rb'),'sha256').hexdigest()=={ARGS.m6_sha!r},'M6 MNXref hash mismatch'" if USE_M6 else ''), 'bio5 paths')
    nb['cells'][3]['source'] = c3.splitlines(True)
    c4 = ''.join(nb['cells'][4]['source'])
    import ast as _a0
    _node = next(n for n in _a0.parse(c4).body if isinstance(n, _a0.Assign) and any(isinstance(t, _a0.Name) and t.id == 'source_registry' for t in n.targets))
    _seg = _a0.get_source_segment(c4, _node.value); _reg = _a0.literal_eval(_node.value); assert MSP not in _reg and M6K not in _reg and M234 in _reg; _reg[MSP] = MSP_ENTRY
    if USE_M6:
        _reg[M6K] = M6_ENTRY
    c4 = sub1(c4, _seg, repr(_reg), 'registry literal')
    c4 = sub1(c4, "'develuse/casmi26-fpnet-v7-node2-a5000-20261128', 'competition:", "'develuse/casmi26-fpnet-v7-node2-a5000-20261128', " + f"{M234!r}, " + (f"{M6K!r}, " if USE_M6 else '') + f"{MSP!r}, 'competition:", 'in-run refs')
    nb['cells'][4]['source'] = c4.splitlines(True)
    post = (V35/'v35_post_cell.py').read_text().replace('__ENV_TAR_SHA__', ARGS.env_tar_sha).replace('__MSP_SCORE_SRC__', repr((V35/'msp_score.py').read_text())).replace('__V26E_FP__', repr((HERE/('v34a_top5_fingerprint.json' if USE_M6 else 'v33a_top5_fingerprint.json')).read_text())).replace("'065b87673e28c6c49fd560a829dc476d2bb98deab4127d6bcc1efa1b66c65e21'   # V26e commit output (ref 59042373)", ("'8eb20db9e72741fcb0376204158ef2d8e499df24a57059958a1629c932cb97f9'   # V34a CPU commit output (ref 59218818)" if USE_M6 else "'251c145eb2d151407e157cf7409c41751c3bc08e145b6cab453ac43ca5d52496'   # V33a CPU commit output (ref 59219019)")).replace('__MODELS__', repr(MODELS))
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
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=True, enable_internet=False); meta['kernel_sources'] = list(meta.get('kernel_sources', [])) + ([M234, M6K, MSP] if USE_M6 else [M234, MSP])
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    reg = json.loads((BASE_DIR/'source_registry.json').read_text()); reg[MSP] = MSP_ENTRY
    if USE_M6:
        reg[M6K] = M6_ENTRY
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=1) + '\n')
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
