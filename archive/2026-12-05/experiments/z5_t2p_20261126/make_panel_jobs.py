"""Generate the Z5 panel jobs (zcode, 26-11; AUDIT "Z5"): the T2u panels with a novel view that hides only the truth's own rows.

Built from the exact sources that produced the T2u panels: the 15 files embedded in the tracked notebooks
experiments/audit_20261119/kaggle/casmi26-t2u-panels-p0/p1 (checked against the run manifests). The only edit is a new
harness flag, --novel-hide truth, applied to the embedded harness_t9.py (two anchors, each asserted to occur once), plus the
argument itself, the project folder and the title. Default behaviour of the harness (sim) is unchanged.
Usage: python make_panel_jobs.py
"""
from pathlib import Path
import ast, hashlib, json, re, sys

BASE = Path(__file__).parent; ROOT = BASE.parents[1]
SRC = {p: ROOT/f'experiments/audit_20261119/kaggle/casmi26-t2u-panels-p{p}' for p in (0, 1)}
MANIFEST = {p: Path(f'/tmp/zc_kaggle/t2u_p{p}/out/source_manifest.json') for p in (0, 1)}
EMBED = re.compile(r"\(PROJECT/('(?:[^'\\]|\\.)*')\)\.write_text\(('(?:[^'\\]|\\.)*')\)\n")
ANCHOR_ARG = "    p.add_argument('--t2-two-step-top', type=int, default=20); p.add_argument('--t2-ppm', type=float, default=20.)\n"
ANCHOR_HIDE = "            hide = {'class2': truth_rows, 'class3': sim_rows}\n"
NEW_ARG = ANCHOR_ARG + "    p.add_argument('--novel-hide', choices=['sim', 'truth'], default='sim', help='Z5 (zcode 26-11): which library rows the novel view hides, as T2 sources and in the analog/library features: every analog with Tanimoto >= 0.7 to the truth (sim, T2u) or only the rows of the truth itself (truth, as in production)')\n"
NEW_HIDE = "            hide = {'class2': truth_rows, 'class3': truth_rows if a.novel_hide == 'truth' else sim_rows}   # Z5: production takes T2 analogs from the whole library\n"
ANCHOR_ARGS = "'--t2-k','80','--t2-two-step-top','20']\n"
NEW_ARGS = "'--t2-k','80','--t2-two-step-top','20','--novel-hide','truth']\n"


def once(text, old, new):
    assert text.count(old) == 1, f'expected exactly one occurrence: {old[:60]!r}'
    return text.replace(old, new)


def main():
    for part in (0, 1):
        slug = f'casmi26-t2p-panels-p{part}'
        raw = (SRC[part]/'notebook.ipynb').read_bytes()
        nb = json.loads(raw)
        assert len(nb['cells']) == 3
        setup = ''.join(nb['cells'][1]['source'])
        emb = [(m.group(0), eval(m.group(1)), eval(m.group(2))) for m in EMBED.finditer(setup)]
        assert len(emb) == 15 and {n for _, n, _ in emb} == set(json.loads(MANIFEST[part].read_text())), 'embedded set differs from the run manifest'
        man = json.loads(MANIFEST[part].read_text())
        assert all(hashlib.sha256(c.encode()).hexdigest() == man[n] for _, n, c in emb), 'an embedded source differs from the T2u run'
        # 1. the flag in the embedded harness, nothing else
        lit, name, content = next(e for e in emb if e[1] == 'harness_t9.py')
        patched = once(once(content, ANCHOR_ARG, NEW_ARG), ANCHOR_HIDE, NEW_HIDE)
        ast.parse(patched)
        setup = once(setup, lit, f"(PROJECT/{name!r}).write_text({patched!r})\n")
        # 2. the argument, the folder and the title
        setup = once(setup, ANCHOR_ARGS, NEW_ARGS)
        setup = once(setup, f"PROJECT=Path('/tmp/casmi26-t2u-panels-p{part}')", f"PROJECT=Path('/tmp/{slug}')")
        nb['cells'][1]['source'] = setup.splitlines(True)
        ast.parse(setup)
        title = f'# CASMI26 Z5 part {part}/2: the T2u NP DEV panels with a novel view that hides only the truth\'s own rows (--novel-hide truth; zcode, pre-registered 26-11)\n'
        nb['cells'][0]['source'] = title.splitlines(True)
        meta = json.loads((SRC[part]/'kernel-metadata.json').read_text())
        meta['id'] = 'develuse/'+slug; meta['title'] = slug.replace('-', ' ')
        folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
        (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
        (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
        print(slug, 'notebook sha256', hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(), '| harness_t9.py sha256', hashlib.sha256(patched.encode()).hexdigest()[:16], '(T2u run', man['harness_t9.py'][:16] + ')',
              '| gpu', meta.get('enable_gpu'), '| internet', meta.get('enable_internet'), '| sources', len(meta['kernel_sources']), '| datasets', meta.get('dataset_sources'))


if __name__ == '__main__':
    sys.exit(main())
