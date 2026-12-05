#!/usr/bin/env python3
"""V39e / V39f (Claude, 03-12; issue #15; pre-registered AUDIT 705fd28 + bc301d7): V33a (public 0.385, nb 746be0ac) + knownness term
K2 = 0.20 * z(ln(1 + PubChem filtered synonyms per InChIKey14)) after BIO5 (make_driver_v39e.py). V39e: with library lock; V39f: without.
Knownness table: kernel output develuse/casmi26-knownness-syn-gen (own generator, PubChem by link + md5), pinned by sha256 in-run.
Usage: python3 build_v39ef.py --variant e|f --kn-sha <sha256 of knownness_syn_ik14.parquet> [--push]
Derived from build_v37.py (V37a, AUDIT 5cb9922), whose structure and guards are kept.
The five make_driver_v28b patches are applied verbatim to V33a's embedded driver (only the a0436cf7 base-sha assertion is swapped for V33a's 86e9fd54);
the CAS9 asset (develuse/casmi26-cas9-30m-ep8-20261201, ckpt 7687da0f) is added to metadata, registry, in-run refs and cell-5 args exactly as in build_v28b.
Everything else is V33a: BIO5 M2+M3 at 0.28, F1a fast path, V26e E5 weights. CPU, internet off.
Usage: python3 build_v37.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/v33_bio5_m23_20261201/kaggle/casmi26-v33a-v26e-bio5-m23'
import argparse
_ap = argparse.ArgumentParser(); _ap.add_argument('--variant', choices=('e', 'f'), required=True); _ap.add_argument('--kn-sha', required=True); _ap.add_argument('--push', action='store_true'); ARGS = _ap.parse_args()
KN = 'develuse/casmi26-knownness-syn-gen'
KN_ENTRY = {'dependencies': ['source:pubchem'], 'evidence': 'Own generator notebook experiments/v39e_knownness_20261203/kaggle/casmi26-knownness-syn-gen: NCBI PubChem Extras CID-Synonym-filtered + CID-InChI-Key downloaded by link and md5-verified against NCBI at run time; output knownness_syn_ik14.parquet = per InChIKey14 the number of filtered synonyms summed over CIDs (pinned sha256 ' + ARGS.kn_sha[:16] + '). Public domain, no NIST. Issue #15.', 'nist_status': 'excluded_by_documented_lineage'}
SLUG, CAND = {'e': ('v39e-v33a-knownness-k2-lock', 'V39e-V33a-Knownness-K2-Lock'), 'f': ('v39f-v33a-knownness-k2-nolock', 'V39f-V33a-Knownness-K2-NoLock')}[ARGS.variant]   # slug = Kaggle's title-derived slug (first push 03-12)
OLD_CAND = 'V33a-V26e-BIO5-M23'
OUT_DIR = HERE/'kaggle'/SLUG; POLICY_DIR = ROOT/'experiments/final_notebook'
V33A_DRV = '86e9fd548e7e9fa1d97feea3809eef43c82ba41e3358cf9bc7c4f69245a82541'
sha = lambda b: hashlib.sha256(b).hexdigest()


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def patch_driver(drv):
    """Run make_driver_v39e.py unchanged."""
    src = (HERE/'make_driver_v39e.py').read_text()
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); (td/'in.py').write_text(drv); (td/'mk.py').write_text(src)
        r = subprocess.run([sys.executable, '-I', str(td/'mk.py'), str(td/'in.py'), str(td/'out.py')], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-2000:]
        return (td/'out.py').read_text()


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('746be0ac'), 'V33a source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    # cell 1: embedded driver (V33a) -> + knownness patch
    c1 = ''.join(nb['cells'][1]['source']); seg = None
    for node in ast.walk(ast.parse(c1)):
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'write_text' and node.args and isinstance(node.args[0], ast.Constant):
            tgt = ast.get_source_segment(c1, node.func.value)
            if tgt and "'casmi_final.py'" in tgt:
                old_drv = node.args[0].value; assert sha(old_drv.encode()) == V33A_DRV, 'embedded V33a driver differs'; seg = ast.get_source_segment(c1, node)
    assert seg is not None
    drv = patch_driver(old_drv); drv_sha = sha(drv.encode()); compile(drv, 'casmi_final', 'exec')
    new_seg = seg.replace(repr(old_drv), repr(drv)); assert new_seg != seg
    nb['cells'][1]['source'] = once(c1, seg, new_seg, 'driver write').splitlines(True)
    # cell 4: registry + in-run refs (+ knownness generator kernel)
    c4 = ''.join(nb['cells'][4]['source']); t4 = ast.parse(c4)
    rn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets))
    reg = ast.literal_eval(rn.value); reg[KN] = KN_ENTRY
    pn = next(n for n in t4.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_policy_report' for x in n.targets))
    refs = sorted(set(ast.literal_eval(pn.value.args[0])) | {KN})
    lines = c4.splitlines(True)
    i0 = next(i for i, l in enumerate(lines) if l.startswith('source_registry = ')); lines[i0] = 'source_registry = ' + repr(reg) + '\n'
    i1 = next(i for i, l in enumerate(lines) if l.startswith('source_policy_report = sp.validate_sources(')); lines[i1] = 'source_policy_report = sp.validate_sources(' + repr(refs) + ', source_registry)\n'
    nb['cells'][4]['source'] = lines
    # cell 5: knownness table (pinned sha) + args + driver manifest hash
    c5 = ''.join(nb['cells'][5]['source'])
    c5 = once(c5, "t=time.time()\n",
              "KN_PQ=next(INPUT.rglob('knownness_syn_ik14.parquet'))   # V39e/V39f: own PubChem synonym table (generator kernel output)\n"
              f"assert hashlib.file_digest(KN_PQ.open('rb'),'sha256').hexdigest()=={ARGS.kn_sha!r},'knownness table hash mismatch'\n"
              "args+=['--knownness-syn',str(KN_PQ),'--knownness-w','0.20'" + (",'--knownness-lock'" if ARGS.variant == 'e' else '') + "]\n"
              "t=time.time()\n", 'knownness args')
    c5 = once(c5, f'"casmi_final.py": "{V33A_DRV}"', f'"casmi_final.py": "{drv_sha}"', 'source manifest')
    nb['cells'][5]['source'] = c5.splitlines(True)
    for k in (2, 3):
        s = ''.join(nb['cells'][k]['source']); assert s.count(OLD_CAND) >= 1, f'cell {k} label'
        nb['cells'][k]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V33a (public 0.385, nb 746be0ac: V26e + BIO5 M2/M3 at 0.28) with one change: after BIO5, + 0.20 * z(ln(1 + PubChem filtered synonyms per InChIKey14)) '
        'within each candidate list' + (', not applied when the top-1 is a strong library hit (dmax >= 0.7)' if ARGS.variant == 'e' else ', applied to every list') + '. Pre-registered AUDIT 705fd28 / bc301d7.\n']
    # baseline-delta guard against V33a
    assert len(base['cells']) == len(nb['cells']) and base.get('metadata') == nb.get('metadata')
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        assert {k: v for k, v in b.items() if k != 'source'} == {k: v for k, v in c.items() if k != 'source'}, i
        if i in (0, 1, 4, 5):
            continue
        assert ''.join(c['source']).replace(CAND, OLD_CAND) == ''.join(b['source']), f'unexpected change in cell {i}'
    assert ''.join(nb['cells'][1]['source']).replace(new_seg, seg) == ''.join(base['cells'][1]['source']), 'cell 1 guard'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title=CAND.replace('-', ' ')[:50], is_private=True, enable_gpu=False, enable_internet=False)
    meta['kernel_sources'] = list(dict.fromkeys([*meta.get('kernel_sources', []), KN]))
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs_all = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    assert set(refs_all) == set(refs), ('in-run refs differ from metadata', set(refs_all) ^ set(refs))
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs_all, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs_all, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    reg_path = OUT_DIR/'source_registry.json'
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha(p.read_bytes()), 'registry_path': str(reg_path.relative_to(ROOT)), 'registry_sha256': sha(reg_path.read_bytes()),
           'base': 'V33a nb 746be0ac (public 0.385, ref 59219019)', 'base_driver_sha256': V33A_DRV, 'driver_sha256': drv_sha, 'asset': KN, 'knownness_sha256': ARGS.kn_sha, 'variant': ARGS.variant,
           'baseline_delta_guard': 'passed (vs V33a: cells 0-5 only; cell 1 driver only; cells 2/3 label only)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'claude',
           'single_change': 'knownness K2 term after BIO5 (make_driver_v39e.py)' + (' with library lock' if ARGS.variant == 'e' else ' without lock'), 'prereg': 'AUDIT 705fd28 + bc301d7'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))
    if ARGS.push:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
