#!/usr/bin/env python3
"""5mart v3 (Claude, 10-12-2026): V39cf-Safe-5mart-cat27zacht and V39cg-RiskOn-5mart-cat27zacht from the v2 notebooks.

Owner 10-12: GO on the mixture filter, and "vanaf nu noemen we het zacht wegen cat27zacht, verwerk dat in de SAFE en RiskOn
notebooks". Exact-once edits on kaggle_{safe,riskon}_v2 (V39cd / V39ce), nothing else changes:
  CFG        candidate label; mixture_filter_on; cat27zacht_on / lambda / wmax / rules_sha256 / weights_sha256 / weights
  cell 25    (definitions, before tail_compose) G27 rules module embedded (sha256 f766385f...), cat27z_category, mixture_filter;
             inside tail_compose: cat27zacht re-sort of ranks 2+ by -ln(rank) + lambda * w(G27), audit counters
  Stage 11   mixture_filter on the production lists right before tail_compose (rank 1 may go only when it is a mixture,
             which can never score); stage JSON 11a_mixture_filter; totals land in _fin -> submission_audit['finalize']
Weights: cat27zacht_weights.json (cat27zacht_weights.py). Receipt: build_receipt_v3.json
"""
import base64, hashlib, json, shutil, sys, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = Path('/Users/develuse/Documents/Admin/Ondernemen/5mart/MS_Molecule/onderzoek/build_27cat/kaggle_27cat/testup/categories_f766385f.py')
RULES_SHA = 'f766385fd12645341876a2b3c609b24f9baa920b93ee789be1eae01bc036f3fc'
W = json.loads((HERE / 'cat27zacht_weights.json').read_text())
PROFILES = {
    'safe': dict(src=HERE / 'kaggle_safe_v2', nb='v39cd-safe-5mart.ipynb', old_label='V39cd-Safe-5mart',
                 dst=HERE / 'kaggle_safe_v3', slug='v39cf-safe-5mart-cat27zacht', label='V39cf-Safe-5mart-cat27zacht'),
    'riskon': dict(src=HERE / 'kaggle_riskon_v2', nb='v39ce-riskon-5mart.ipynb', old_label='V39ce-RiskOn-5mart',
                   dst=HERE / 'kaggle_riskon_v3', slug='v39cg-riskon-5mart-cat27zacht', label='V39cg-RiskOn-5mart-cat27zacht'),
}

DEFS = '''# V39cf/V39cg (5mart v3, owner 10-12): mixture filter + cat27zacht (soft G27 category weighting of ranks 2+)
import base64 as _b64, functools as _ft, importlib.util as _ilu, math as _math, zlib as _zlib
from rdkit import Chem as _C27
from rdkit.Chem.MolStandardize import rdMolStandardize as _RMS
_G27_SRC = _zlib.decompress(_b64.b64decode(@G27B64@))
assert hashlib.sha256(_G27_SRC).hexdigest() == CFG['cat27zacht_rules_sha256'], 'cat27zacht: G27 rules sha256 mismatch'
(PROJECT / 'categories_f766385f.py').write_bytes(_G27_SRC)
_g27_spec = _ilu.spec_from_file_location('categories_f766385f', PROJECT / 'categories_f766385f.py')
G27 = _ilu.module_from_spec(_g27_spec); _g27_spec.loader.exec_module(G27)
assert len(G27.CATEGORIES) == 27
_W27 = {str(k): float(v) for k, v in CFG['cat27zacht_weights'].items()}
assert hashlib.sha256(json.dumps(_W27, sort_keys=True, separators=(',', ':')).encode()).hexdigest() == CFG['cat27zacht_weights_sha256'], 'cat27zacht weights sha256 mismatch'
assert set(_W27) == set(G27.CATEGORIES) and max(abs(v) for v in _W27.values()) <= float(CFG['cat27zacht_wmax']) + 1e-9
CAT27Z_ON, CAT27Z_LAMBDA = bool(CFG.get('cat27zacht_on', False)), float(CFG['cat27zacht_lambda'])


@_ft.lru_cache(maxsize=300000)
def cat27z_category(smi):
    try:
        return G27.category_of_mol(_C27.MolFromSmiles(smi)) if smi else 'other'
    except Exception:
        return 'other'


def _mkey14(smi):
    m = _C27.MolFromSmiles(smi)
    if m is None:
        return None
    _C27.RemoveStereochemistry(m)
    m = _RMS.TautomerEnumerator().Canonicalize(m)
    return _C27.MolToInchiKey(m)[:14]


def mixture_filter(by_mid):
    """Provably-wrong candidates (owner GO 10-12). A multi-component SMILES ('.') cannot match a single-component label under the
    metric key (stereo strip, tautomer canonicalisation, InChIKey14; no largest-fragment step), and 0 of 234,412 training labels
    are multi-component: such rows are removed at every rank, rank 1 included. A charged single-component SMILES is neutralised
    only when its metric key is unchanged (output text only; the score cannot change). A list is never emptied."""
    st = dict(on=bool(CFG.get('mixture_filter_on', False)), molecules=0, molecules_changed=0, removed=0, removed_top25=0,
              top1_removed=0, kept_all_mixture_lists=0, neutralised=0, neutralise_key_changed=0, neutralise_failed=0)
    if not st['on']:
        return by_mid, st
    unc, out = _RMS.Uncharger(), {}
    for mid, lst in by_mid.items():
        st['molecules'] += 1
        keep = [(s, k) for s, k in lst if not (s and '.' in s)]
        nrem = len(lst) - len(keep)
        if not keep:
            st['kept_all_mixture_lists'] += 1; out[mid] = lst; continue
        st['removed'] += nrem; st['molecules_changed'] += int(nrem > 0)
        st['removed_top25'] += sum(1 for s, _ in lst[:25] if s and '.' in s)
        st['top1_removed'] += int(bool(lst[0][0]) and '.' in lst[0][0])
        new = []
        for s, k in keep:
            m = _C27.MolFromSmiles(s) if s else None
            if m is not None and any(a.GetFormalCharge() for a in m.GetAtoms()):
                try:
                    n = unc.uncharge(_C27.Mol(m))
                    if sum(a.GetFormalCharge() for a in n.GetAtoms()) == 0:
                        s2 = _C27.MolToSmiles(n)
                        if s2 != s and _mkey14(s2) == _mkey14(s):
                            st['neutralised'] += 1; s = s2
                        elif s2 != s:
                            st['neutralise_key_changed'] += 1
                except Exception:
                    st['neutralise_failed'] += 1
            new.append((s, k))
        out[mid] = new
    # the V39ag window (V39AG_ORDER, (key, smiles) per molecule) feeds ranks 2+ in tail_compose: same rule there. A mixture key
    # is the InChIKey14 of the whole mixture, so it never equals a single-component key and cannot hide a valid candidate.
    st['window_removed'] = 0
    for mid in list(V39AG_ORDER):
        w = V39AG_ORDER[mid] or []
        keep = [(k, s) for k, s in w if not (s and '.' in s)]
        st['window_removed'] += len(w) - len(keep)
        V39AG_ORDER[mid] = keep
    return out, st


'''

CAT27_IN_TAIL = '''        used27, n27_in = False, 0
        if CAT27Z_ON and len(base) > 1:   # cat27zacht: ranks 2+ by -ln(rank) + lambda * w(G27); rank 1 untouched
            _c27 = [cat27z_category(s) for s, _, _ in base]
            _sc = [-_math.log(2.0 + i) + CAT27Z_LAMBDA * _W27.get(c, 0.0) for i, c in enumerate(_c27)]
            _o = sorted(range(len(base)), key=lambda i: (-_sc[i], i))
            if _o != list(range(len(base))):
                _pre = {k for _, k, _ in base[:24]}
                base = [base[i] for i in _o]; used27 = True
                n27_in = len({k for _, k, _ in base[:24]} - _pre)
'''


def once(src, old, new, what):
    n = src.count(old)
    assert n == 1, f'{what}: anchor found {n} times'
    return src.replace(old, new)


def csha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def build(p):
    nb = json.loads((p['src'] / p['nb']).read_text())
    cells = nb['cells']
    src = [''.join(c['source']) for c in cells]
    rec = {'profile_src_notebook_sha256': hashlib.sha256((p['src'] / p['nb']).read_bytes()).hexdigest(), 'edits': []}

    def find(anchor):
        hits = [i for i, s in enumerate(src) if anchor in s]
        assert len(hits) == 1, f'anchor {anchor!r} in cells {hits}'
        return hits[0]

    def setc(i, new, what):
        rec['edits'].append({'cell': i, 'what': what, 'sha256_before': csha(src[i]), 'sha256_after': csha(new)})
        compile(new, f'cell{i}', 'exec')
        src[i] = new
        cells[i]['source'] = new.splitlines(keepends=True)
        if cells[i].get('cell_type') == 'code':
            cells[i]['outputs'] = []; cells[i]['execution_count'] = None

    # 1. CFG
    i = find(f"CFG = {{'candidate': '{p['old_label']}',")
    s = once(src[i], f"CFG = {{'candidate': '{p['old_label']}',", f"CFG = {{'candidate': '{p['label']}',", 'CFG label')
    extra = (f"'grok28_glob': '*grok28*score*.parquet',\n 'mixture_filter_on': True,\n 'cat27zacht_on': True,\n"
             f" 'cat27zacht_lambda': {W['lambda']!r},\n 'cat27zacht_wmax': {W['wmax']!r},\n 'cat27zacht_rules_sha256': {RULES_SHA!r},\n"
             f" 'cat27zacht_weights_sha256': {W['weights_sha256']!r},\n 'cat27zacht_weights': {W['weights']!r},")
    s = once(s, "'grok28_glob': '*grok28*score*.parquet',", extra, 'CFG mixture/cat27zacht keys')
    setc(i, s, 'CFG label + mixture_filter_on + cat27zacht_*')

    # 2. definitions + tail_compose edits (cell holding def tail_compose)
    rules = RULES.read_bytes()
    assert hashlib.sha256(rules).hexdigest() == RULES_SHA
    b64 = base64.b64encode(zlib.compress(rules, 9)).decode()
    i = find('def tail_compose(by_mid):')
    s = once(src[i], 'def tail_compose(by_mid):', DEFS.replace('@G27B64@', repr(b64)) + 'def tail_compose(by_mid):', 'defs before tail_compose')
    s = once(s, "grok28_on=bool(CFG.get('grok28_on', False)), grok28_molecules=0)\n",
             "grok28_on=bool(CFG.get('grok28_on', False)), grok28_molecules=0,\n"
             "              cat27zacht_on=CAT27Z_ON, cat27zacht_lambda=CAT27Z_LAMBDA, cat27zacht_weights_sha256=CFG['cat27zacht_weights_sha256'],\n"
             "              cat27zacht_molecules=0, cat27zacht_entered_top25=0, cat27zacht_shadow_molecules=0, cat27zacht_shadow_entered_top25=0)\n",
             'tail_compose stats init')
    s = once(s, "        fused = [prod[0]] + [(s, k) for s, k, _ in base[:24]]\n",
             CAT27_IN_TAIL + "        fused = [prod[0]] + [(s, k) for s, k, _ in base[:24]]\n", 'cat27zacht re-sort of ranks 2+')
    s = once(s, "            st['n_shielded'] += 1; st['shield_blocked_lists'] += int(changed); st['shield_blocked_n_reordered_2_25_sum'] += n_re\n",
             "            st['n_shielded'] += 1; st['shield_blocked_lists'] += int(changed); st['shield_blocked_n_reordered_2_25_sum'] += n_re\n"
             "            st['cat27zacht_shadow_molecules'] += int(used27); st['cat27zacht_shadow_entered_top25'] += n27_in\n",
             'cat27zacht shadow counters')
    s = once(s, "            st['filled_from_production'] += filled;",
             "            st['cat27zacht_molecules'] += int(used27); st['cat27zacht_entered_top25'] += n27_in\n"
             "            st['filled_from_production'] += filled;", 'cat27zacht counters')
    s = once(s, "'grok28': used28,", "'grok28': used28, 'cat27zacht': used27, 'cat27zacht_entered_top25': n27_in,", 'per-molecule log')
    setc(i, s, 'G27 module + cat27z_category + mixture_filter; cat27zacht inside tail_compose')

    # 3. Stage 11: mixture filter before tail_compose
    i = find('_by_mid_production = _by_mid\n')
    s = once(src[i], '_by_mid_production = _by_mid\n',
             'try:\n    _by_mid, _fin["mixture_filter"] = mixture_filter(_by_mid)\nexcept Exception as _e_mix:\n    if not IS_RERUN:\n        raise\n'
             '    _fin["mixture_filter"] = {"error": f"{type(_e_mix).__name__}: {str(_e_mix)[:300]}"}\n'
             'print(json.dumps({"stage": "11a_mixture_filter", **_fin["mixture_filter"]}))\n_by_mid_production = _by_mid\n', 'stage 11 mixture filter')
    setc(i, s, 'Stage 11: mixture_filter before tail_compose')

    p['dst'].mkdir(exist_ok=True)
    out_nb = p['dst'] / f"{p['slug']}.ipynb"
    out_nb.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n')
    meta = json.loads((p['src'] / 'kernel-metadata.json').read_text())
    meta.update(id=f"develuse/{p['slug']}", title=p['slug'], code_file=out_nb.name)
    assert meta['is_private'] is True and meta['enable_gpu'] is False
    (p['dst'] / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    for f in ('source_registry.json',):
        if (p['src'] / f).exists():
            shutil.copy2(p['src'] / f, p['dst'] / f)
    rec.update(notebook=str(out_nb.relative_to(HERE)), notebook_sha256=hashlib.sha256(out_nb.read_bytes()).hexdigest(),
               kernel_metadata_sha256=hashlib.sha256((p['dst'] / 'kernel-metadata.json').read_bytes()).hexdigest(), kernel_id=meta['id'],
               label=p['label'], code_cells_compiled=sum(1 for c in cells if c.get('cell_type') == 'code'))
    for c in cells:   # every code cell must still compile
        if c.get('cell_type') == 'code':
            compile(''.join(c['source']), 'cell', 'exec')
    return rec


def main():
    receipt = {'builder': 'build_5mart_v3.py', 'rules_sha256': RULES_SHA, 'weights_sha256': W['weights_sha256'], 'lambda': W['lambda'],
               'wmax': W['wmax'], 'weights_file_sha256': hashlib.sha256((HERE / 'cat27zacht_weights.json').read_bytes()).hexdigest()}
    for name, p in PROFILES.items():
        receipt[name] = build(p)
    (HERE / 'build_receipt_v3.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk != 'edits'}) for k, v in receipt.items()}, indent=1))


if __name__ == '__main__':
    sys.exit(main())
