#!/usr/bin/env python3
"""Leave-one-out notebooks for the 24-slot plan (slots 5-9), Claude lane1, 10-12-2026.

Source: kaggle_safe_v3/v39cf-safe-5mart-cat27zacht.ipynb (pushed, sha 7b8a2302). Two default-on switches are added by exact-once
edits, so that each variant differs from its parent by exactly one switch:
  v39ag_tail_on (tail_compose: when False, ranks 2+ keep the production order; `tail_arms` is a label that no code reads)
  ltims_on      (Stage 8b: when False, the ltims scorer is not run, and the hub sees no ltims_score parquet)
Variants (all Safe; parent of 5-8 = V39cd v2 behaviour = mixture filter off + cat27zacht off; parent of 9 = V39cf):
  V39ch  v39ag_tail_on False          -> V39ag tail       = V39cd - V39ch
  V39ci  catalog_k 0                  -> catalog-fp       = V39cd - V39ci
  V39cj  ltims_on False               -> ltims            = V39cd - V39cj
  V39ck  pubchem_k2 1000              -> K1500 vs K1000   = V39cd - V39ck
  V39cl  cat27zacht_on False (filter on) -> cat27zacht    = V39cf - V39cl ; mixture filter = V39cl - V39cd
Receipt: build_receipt_loo.json
"""
import hashlib, json, shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'kaggle_safe_v3' / 'v39cf-safe-5mart-cat27zacht.ipynb'
SRC_SHA = '7b8a2302e9c316eb1e225783703adea04e279ba30b982e56e5c737856fb255e0'
OLD_LABEL = 'V39cf-Safe-5mart-cat27zacht'
VARIANTS = {
    'v39ch-safe-loo-v39ag': dict(label='V39ch-Safe-LOO-V39ag', mixture=False, zacht=False, sets={"'v39ag_tail_on': True": "'v39ag_tail_on': False"}),
    'v39ci-safe-loo-catalogfp': dict(label='V39ci-Safe-LOO-catalogfp', mixture=False, zacht=False, sets={"'catalog_k': 1700,": "'catalog_k': 0,"}),
    'v39cj-safe-loo-ltims': dict(label='V39cj-Safe-LOO-ltims', mixture=False, zacht=False, sets={"'ltims_on': True": "'ltims_on': False"}),
    'v39ck-safe-loo-k1000': dict(label='V39ck-Safe-LOO-K1000', mixture=False, zacht=False, sets={"'pubchem_k2': 1500,": "'pubchem_k2': 1000,"}),
    'v39cl-safe-filter-only': dict(label='V39cl-Safe-FilterOnly', mixture=True, zacht=False, sets={}),
}


def once(s, old, new, what):
    n = s.count(old)
    assert n == 1, f'{what}: anchor found {n} times'
    return s.replace(old, new)


def csha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def main():
    assert hashlib.sha256(SRC.read_bytes()).hexdigest() == SRC_SHA, 'source notebook changed'
    receipt = {'builder': 'build_5mart_loo.py', 'source': str(SRC.relative_to(HERE)), 'source_sha256': SRC_SHA, 'variants': {}}
    for slug, v in VARIANTS.items():
        nb = json.loads(SRC.read_text()); cells = nb['cells']; src = [''.join(c['source']) for c in cells]; edits = []

        def setc(i, new, what):
            compile(new, f'cell{i}', 'exec'); edits.append({'cell': i, 'what': what, 'sha256_before': csha(src[i]), 'sha256_after': csha(new)})
            src[i] = new; cells[i]['source'] = new.splitlines(keepends=True)
            if cells[i].get('cell_type') == 'code':
                cells[i]['outputs'] = []; cells[i]['execution_count'] = None

        def find(anchor):
            hits = [i for i, s in enumerate(src) if anchor in s]
            assert len(hits) == 1, (anchor, hits)
            return hits[0]

        # switches (default on) in CFG, then per-variant values
        i = find(f"CFG = {{'candidate': '{OLD_LABEL}',")
        s = once(src[i], f"CFG = {{'candidate': '{OLD_LABEL}',", f"CFG = {{'candidate': '{v['label']}',", 'label')
        s = once(s, " 'mixture_filter_on': True,", f" 'mixture_filter_on': {v['mixture']!r},\n 'v39ag_tail_on': True,\n 'ltims_on': True,", 'switches')
        s = once(s, " 'cat27zacht_on': True,", f" 'cat27zacht_on': {v['zacht']!r},", 'cat27zacht switch')
        for old, new in v['sets'].items():
            s = once(s, old, new, f'set {new}')
        setc(i, s, 'CFG: label, switches, variant value')
        # v39ag_tail_on read in tail_compose
        i = find("        order = V39AG_ORDER.get(str(mid)) if V39AG_OK else None\n")
        s = once(src[i], "        order = V39AG_ORDER.get(str(mid)) if V39AG_OK else None\n",
                 "        order = V39AG_ORDER.get(str(mid)) if (V39AG_OK and CFG.get('v39ag_tail_on', True)) else None\n", 'v39ag_tail_on')
        setc(i, s, 'tail_compose reads v39ag_tail_on')
        # ltims_on read in Stage 8b
        i = find('    if _lt_hits:\n')
        s = once(src[i], '    if _lt_hits:\n', "    if _lt_hits and CFG.get('ltims_on', True):\n", 'ltims_on')
        setc(i, s, 'Stage 8b reads ltims_on')
        dst = HERE / 'kaggle_loo' / slug; dst.mkdir(parents=True, exist_ok=True)
        out = dst / f'{slug}.ipynb'; out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n')
        meta = json.loads((HERE / 'kaggle_safe_v3' / 'kernel-metadata.json').read_text())
        meta.update(id=f'develuse/{slug}', title=slug, code_file=out.name)
        assert meta['is_private'] is True and meta['enable_gpu'] is False
        (dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
        for c in cells:
            if c.get('cell_type') == 'code':
                compile(''.join(c['source']), 'cell', 'exec')
        receipt['variants'][slug] = {'label': v['label'], 'kernel_id': meta['id'], 'notebook_sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
                                     'mixture_filter_on': v['mixture'], 'cat27zacht_on': v['zacht'], 'variant_sets': v['sets'], 'edits': edits}
    (HERE / 'build_receipt_loo.json').write_text(json.dumps(receipt, indent=1) + '\n')
    for k, r in receipt['variants'].items():
        print(k, r['notebook_sha256'][:12], r['label'])


if __name__ == '__main__':
    main()
