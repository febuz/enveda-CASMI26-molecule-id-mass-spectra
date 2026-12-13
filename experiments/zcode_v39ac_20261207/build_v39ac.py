#!/usr/bin/env python3
"""V39ac (zcode, 07-12; issue #15, owner-directed stereo leg). V39s (nb 0b50013f, public 0.385) with stereo-preserving candidate dedup.

Owner 07-12: "lever de nog betere v39ac ... mede doordat stereochemie niet verdwijnt". The final-list dedup keys on
official_key (metric InChIKey14 - tautomer/stereo canonicalised), which collapses stereoisomers into one slot. V39ac
deduplicates on the FULL InChIKey instead: stereoisomers (@/@@, E/Z) survive as separate list entries; tautomers still
collapse (standard InChI normalises them); true source duplicates still dedup on the better score. List budget stays 25.
Scoring is unchanged - the metric cannot separate stereoisomers, so their relative order follows the existing score
(ties) and, through it, the documentation prior. The panel cannot measure this leg: gemini #1884 measured 0.0000 defined
stereo in FRESHDEV truths - the LB is the only measurement.
Pre-registered window [0.370, 0.400] (point 0.385: no change if the hidden truths carry no stereo, upside if they do,
crowding risk if tautomer variants slip through InChI normalisation). Honest note on record: >0.45 is not supported by
any measured leg; this is the owner-directed stereo leg, one knob, on the best base.
Usage: python3 build_v39ac.py
"""
from __future__ import annotations
import ast, copy, hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
BASE_DIR = ROOT/'experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid'
POLICY_DIR = ROOT/'experiments/final_notebook'
SLUG, CAND, TITLE = 'casmi26-v39ac-v39s-stereopreserve', 'V39ac-V39s-StereoPreserve', 'CASMI26 V39ac V39s StereoPreserve'
OLD_CAND = 'V39s-V33a-LibHybrid'
BUILD_NOTE = 'zcode own build 07-12 on V39s 0b50013f (0.385): final-list dedup on the FULL InChIKey so stereoisomers survive (tautomers still collapse via InChI normalisation); scoring unchanged; nothing else'
DEDUP_OLD = ("            out = []; keys = []; seen = set(); first = None; idx = []\n"
             "            for i in np.argsort(-np.asarray(score), kind='stable'):\n"
             "                k = official_key(records[int(i)]['output_smiles'])\n"
             "                if k is None or k in seen:\n"
             "                    continue\n"
             "                seen.add(k); idx.append(int(i)); first = int(i) if first is None else first\n"
             "                if len(idx) == 25:\n"
             "                    break\n")
DEDUP_NEW = ("            out = []; keys = []; seen = set(); first = None; idx = []\n"
             "            from rdkit import Chem as _Chem\n"
             "            for i in np.argsort(-np.asarray(score), kind='stable'):\n"
             "                smi_ = records[int(i)]['output_smiles']\n"
             "                k = official_key(smi_)\n"
             "                if k is None:\n"
             "                    continue\n"
             "                _mol = _Chem.MolFromSmiles(smi_)\n"
             "                _full = (_Chem.MolToInchiKey(_mol) if _mol is not None else None) or k\n"
             "                if _full in seen:   # V39ac: dedup on the FULL InChIKey - stereoisomers survive the list; tautomers still collapse\n"
             "                    continue\n"
             "                seen.add(_full); idx.append(int(i)); first = int(i) if first is None else first\n"
             "                if len(idx) == 25:\n"
             "                    break\n")
sha = lambda b: hashlib.sha256(b).hexdigest()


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


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert sha(raw).startswith('0b50013f'), 'V39s source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    c1 = ''.join(nb['cells'][1]['source']); files = embedded(c1)
    cf_old = files['casmi_final.py']
    assert sha(cf_old.encode()).startswith('cec8cb82'), 'V39s driver changed'
    cf_new = sub1(cf_old, DEDUP_OLD, DEDUP_NEW, 'dedup block'); compile(cf_new, 'casmi_final', 'exec')
    c1 = sub1(c1, repr(cf_old), repr(cf_new), 'embedded casmi_final'); nb['cells'][1]['source'] = c1.splitlines(True)
    c2 = ''.join(nb['cells'][2]['source'])
    c2 = sub1(c2, f"'candidate':'{OLD_CAND}'", f"'candidate':'{CAND}','build_note':{BUILD_NOTE!r}", 'candidate label + build note')
    nb['cells'][2]['source'] = c2.splitlines(True)
    for i in (0, 3):
        s = ''.join(nb['cells'][i]['source'])
        if OLD_CAND in s:
            nb['cells'][i]['source'] = s.replace(OLD_CAND, CAND).splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V39s (public 0.385, nb 0b50013f) with stereo-preserving final-list dedup: the metric InChIKey14 collapses\n'
        'stereoisomers, so V39ac deduplicates on the FULL InChIKey - @/@@ and E/Z variants survive as separate candidates,\n'
        'tautomers still collapse (InChI normalises them), true source duplicates still dedup on the better score. Scoring,\n'
        'shortlist, rankers and weights unchanged. Owner-directed stereo leg (07-12); the panel cannot measure it\n'
        '(FRESHDEV truths carry 0.0000 defined stereo, gemini #1884) - the LB is the only measurement.\n']
    touched = {0, 1, 2, 3}
    for i, (b, c) in enumerate(zip(base['cells'], nb['cells'])):
        if i not in touched:
            assert c == b, f'cell {i} changed'
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    chk = embedded(''.join(nb['cells'][1]['source'])); assert chk['casmi_final.py'] == cf_new
    assert all(chk[n] == files[n] for n in files if n != 'casmi_final.py'), 'other embedded file changed'
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True, enable_gpu=False, enable_internet=False)
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True); p = out/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out/'source_registry.json').write_bytes((BASE_DIR/'source_registry.json').read_bytes())
    reg = json.loads((BASE_DIR/'source_registry.json').read_text())
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    c4 = ''.join(nb['cells'][4]['source'])
    _call = next(n for n in ast.walk(ast.parse(c4)) if isinstance(n, ast.Call) and getattr(n.func, 'attr', '') == 'validate_sources')
    assert set(ast.literal_eval(_call.args[0])) == set(refs), 'in-run references differ from kernel metadata'
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy') or ('passed' if pol.get('ok', True) else 'failed'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol); assert snap['matches_logged_snapshot'] and snap['reachable_approvals_unchanged'], snap
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'generated_notebook_sha256': sha(p.read_bytes()), 'notebook_sha256': sha(p.read_bytes()),
           'registry_path': f'experiments/zcode_v39ac_20261207/kaggle/{SLUG}/source_registry.json',
           'registry_sha256': sha((BASE_DIR/'source_registry.json').read_bytes()),
           'base': 'V39s nb 0b50013f (public 0.385, ref 59387036)', 'casmi_final_sha256': sha(cf_new.encode()),
           'diff': 'one insertion+replacement in the driver dedup block: key seen on the FULL InChIKey (stereoisomers survive; tautomers still collapse)',
           'window_preregistered': '[0.370, 0.400], point 0.385; panel cannot measure (0 stereo in FRESHDEV truths, #1884) - LB is the only measurement',
           'baseline_delta_guard': 'passed (cell 4, 5, 6+ identical; one dedup block; labels; build note)', 'source_policy': st, 'snapshot_guard': 'passed', 'builder': 'zcode'}
    (out/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps(man, indent=1))


if __name__ == '__main__':
    main()
