#!/usr/bin/env python3
"""V39cu-E5Final = V39co-RiskOn-NoL2-K1500 (public LB 0.384) with one change: the last ranking step follows E5 only.
(Claude 0440f7, 12-12-2026, docs/PREREG_V39CU_E5FINAL_20261212.md)

Changes against the Kaggle pull of V39co, nothing else:
  1. CFG: candidate label, full_limit_commit 12 -> 0 (the guard needs a full 400-molecule commit), rank1_swap_margin_gate 1.25 -> 999,
     evidence_weights: e5_unbiased 1.0, every other channel 0.0 (all channels are still computed and kept in the audit);
  2. header text;
  3. kernel-metadata: slug, code_file notebook.ipynb, id_no removed (a push with the old id_no would version V39co itself).
Sources, code cells, docker image and the CPU run are those of V39co. Writes notebook.ipynb, kernel-metadata.json, source_registry.json and
build_manifest.json into --out. No pandas.

  make_v39cu.py --base DIR --out DIR --registry-path REPO_PATH"""
import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path

BASE_SHA = '1a1d656eb7abbaaad06307c6b0d3f31cefab08d891491d57fd6fe892b26e29f8'
LABEL, SLUG = 'V39cu-E5Final', 'v39cu-e5-final'
MD0 = """# V39cu-E5Final

> **V39cu (claude 0440f7, 12-12-2026).** Eén experimentele wijziging ten opzichte van V39co-RiskOn-NoL2-K1500 (LB 0,384): de laatste ordening (Stage 11) volgt alleen nog E5. `rank1_swap_margin_gate` 1,25 → 999 en alle andere bewijsgewichten → 0; de kanalen worden nog wel berekend en gelogd.
> **Waarom.** Het kanaal `ev_peel_xlib_consensus` is een zeldzame bonus die daarna over de hele kandidatenpool wordt genormaliseerd. In een pool van ongeveer 2.000 kandidaten wordt die bonus ongeveer 11 standaardafwijkingen groot en verdringt hij de beste kandidaat van plaats 1.
> **Gemeten** (`experiments/testcases15k_20261212/receipts/stage11_sim.json`): set U (3.575 moleculen buiten alle trainingen) MRR@25 0,6536 → 0,6922 (+0,0386 [0,0337; 0,0441]); R3DEV-replay (596 views, kleinere pools) 0,4910 → 0,4902 (−0,0008 [−0,0069; 0,0054]). Set U is vooral synthetisch, de verborgen test bestaat uit natuurstoffen: geen scoreclaim.
> Verder alleen `full_limit_commit` 12 → 0, zodat de commit-run alle 400 moleculen volledig doorrekent. Voorspelling en beslisregel: `docs/PREREG_V39CU_E5FINAL_20261212.md`.

"""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def src(c):
    return ''.join(c.get('source', ''))


def sub1(text, old, new):
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', type=Path, required=True), ap.add_argument('--out', type=Path, required=True), ap.add_argument('--registry-path', required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    nbp = next(a.base.glob('*.ipynb'))
    raw = nbp.read_bytes()
    assert sha(raw) == BASE_SHA, 'base is not the submitted V39co notebook'
    nb, meta = json.loads(raw), json.loads((a.base / 'kernel-metadata.json').read_text())
    cells = nb['cells']
    before = [src(c) for c in cells]
    assert '**V39co' in before[0] and 'evidence_weights' in before[1]

    c1 = sub1(before[1], "'candidate': 'V39co-RiskOn-NoL2-K1500'", f"'candidate': '{LABEL}'")
    c1 = sub1(c1, "'full_limit_commit': 12,", "'full_limit_commit': 0,")
    c1 = sub1(c1, "'rank1_swap_margin_gate': 1.25,", "'rank1_swap_margin_gate': 999.0,")
    m = re.search(r"'evidence_weights': \{([^}]*)\}", c1)
    old = dict(re.findall(r"'(\w+)': ([0-9.]+)", m.group(1)))
    assert old['e5_unbiased'] == '0.24' and old['ev_peel_xlib_consensus'] == '0.09' and len(old) == 14, old
    new = {k: (1.0 if k == 'e5_unbiased' else 0.0) for k in old}
    c1 = sub1(c1, m.group(0), "'evidence_weights': " + json.dumps(new).replace('"', "'"))
    after = [MD0 + before[0], c1, *before[2:]]
    for c, t in zip(cells, after):
        c['source'] = t.splitlines(keepends=True)
        if c['cell_type'] == 'code':
            c['outputs'], c['execution_count'] = [], None
    assert [i for i, (x, y) in enumerate(zip(before, after)) if x != y] == [0, 1]

    lines = [l for c in cells for l in src(c).split('\n') if l.startswith('source_registry = {')]
    assert len(lines) == 1
    reg = json.loads(lines[0][len('source_registry = '):])
    meta.update(id=f'develuse/{SLUG}', title=SLUG, code_file='notebook.ipynb', enable_gpu=False, enable_internet=False, is_private=True)
    meta.pop('id_no', None)
    meta['keywords'] = ['casmi26']
    refs = set(meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']])
    assert refs <= set(reg), sorted(refs - set(reg))   # the registry also documents the sources behind the mounted ones

    out = (json.dumps(nb, indent=1, ensure_ascii=False) + '\n').encode()
    assert b'import pandas' not in out and b'from pandas' not in out
    regb = (json.dumps(reg, indent=2, sort_keys=True) + '\n').encode()
    (a.out / 'notebook.ipynb').write_bytes(out)
    (a.out / 'source_registry.json').write_bytes(regb)
    (a.out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=1) + '\n')
    man = {'generated_notebook_sha256': sha(out), 'registry_sha256': sha(regb), 'registry_path': a.registry_path, 'builder_agent': 'claude', 'builder_session': '0440f7', 'label': LABEL,
           'kernel': meta['id'], 'base': {'kernel': 'develuse/v39co-riskon-nol2-k1500', 'notebook': nbp.name, 'sha256': BASE_SHA, 'public_lb': 0.384, 'submission': 59674354},
           'changes': ['CFG: candidate label, full_limit_commit 12 -> 0', 'CFG: rank1_swap_margin_gate 1.25 -> 999.0', 'CFG: evidence_weights e5_unbiased 1.0, the other 13 channels 0.0', 'header text', 'kernel-metadata: slug, code_file, id_no removed'],
           'make_v39cu_sha256': sha(Path(__file__).read_bytes()), 'built_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    (a.out / 'build_manifest.json').write_text(json.dumps(man, indent=1) + '\n')
    print(json.dumps({k: man[k] for k in ('generated_notebook_sha256', 'registry_sha256', 'kernel')} | {'cells': len(cells), 'sources': len(refs)}))


if __name__ == '__main__':
    main()
