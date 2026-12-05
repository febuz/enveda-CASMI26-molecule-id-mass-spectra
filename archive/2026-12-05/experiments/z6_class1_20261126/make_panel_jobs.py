"""Generate the Z6 panel jobs (zcode, 26-11; AUDIT "B7", bullet Z6): the Z5 panels plus a class-1 view that also receives the
T2 products of the truth's own library rows, as in production.

Built from the Z5 notebooks (experiments/z5_t2p_20261126/kaggle/casmi26-t2p-panels-p0/p1): the exact T2u sources with the Z5
flag. The only edit is a second harness flag, --class1-t2-truth, applied to the embedded harness_t9.py (five anchors, each
asserted to occur once), plus the argument, the project folder and the title. With the flag off the harness behaves as Z5.
Usage: python make_panel_jobs.py
"""
from pathlib import Path
import ast, hashlib, json, re, sys

BASE = Path(__file__).parent; ROOT = BASE.parents[1]
SRC = {p: ROOT/f'experiments/z5_t2p_20261126/kaggle/casmi26-t2p-panels-p{p}' for p in (0, 1)}
EMBED = re.compile(r"\(PROJECT/('(?:[^'\\]|\\.)*')\)\.write_text\(('(?:[^'\\]|\\.)*')\)\n")
A1 = "    p.add_argument('--novel-hide', choices=['sim', 'truth'], default='sim', help='Z5 (zcode 26-11): which library rows the novel view hides, as T2 sources and in the analog/library features: every analog with Tanimoto >= 0.7 to the truth (sim, T2u) or only the rows of the truth itself (truth, as in production)')\n"
A2 = "                    for tag, mask in (('c2', hide['class2']), ('c3', hide['class3'])):\n"
A3 = "                        tg = 'both' if len(e['tags']) == 2 else next(iter(e['tags']))\n"
A4 = "                        if r['key'] == truth and tg in ('c3', 'both') and not exp_truth:\n"
A5 = ("                all_idx = np.asarray([i for i in range(nc) if t2tag[i] != 'c3'], int)\n"
      "                novel_idx = np.asarray([i for i, k in enumerate(keys) if (k != truth or exp_truth) and t2tag[i] != 'c2'], int)\n"
      "                T9PLAN = [('all', c, hide[c], all_idx) for c in ('class1', 'class2') if c in hide] + [('novel', 'class3', hide['class3'], novel_idx)]\n")
N1 = A1 + "    p.add_argument('--class1-t2-truth', action='store_true', help='Z6 (zcode 26-11): the class-1 view also receives the T2 products of the truth own library rows, as in production')\n"
N2 = "                    for tag, mask in (('c2', hide['class2']), ('c3', hide['class3'])) + ((('c1', ~truth_rows),) if a.class1_t2_truth and 'class1' in hide else ()):   # Z6: in production a class-1 query also has its own library rows among the analogs\n"
N3 = A3 + "                        if 'c1' in e['tags']:   # Z6: also a product of the truth's own rows; 'all' when other analogs give it too\n                            tg = 'all' if len(e['tags']) > 1 else 'c1'\n"
N4 = "                        if r['key'] == truth and tg in ('c3', 'both', 'all') and not exp_truth:\n"
N5 = ("                all_idx = np.asarray([i for i in range(nc) if t2tag[i] != 'c3'], int)\n"
      "                c1_idx, c2_idx = (np.asarray(range(nc), int), np.asarray([i for i in range(nc) if t2tag[i] not in ('c3', 'c1')], int)) if a.class1_t2_truth else (all_idx, all_idx)   # Z6: class 1 keeps every T2 row; class 2 and novel drop the products of the truth's own rows\n"
      "                novel_idx = np.asarray([i for i, k in enumerate(keys) if (k != truth or exp_truth) and t2tag[i] not in (('c2', 'c1') if a.class1_t2_truth else ('c2',))], int)\n"
      "                T9PLAN = [('all', c, hide[c], c1_idx if c == 'class1' else c2_idx) for c in ('class1', 'class2') if c in hide] + [('novel', 'class3', hide['class3'], novel_idx)]\n")
AARG = "'--novel-hide','truth']\n"
NARG = "'--novel-hide','truth','--class1-t2-truth']\n"


def once(text, old, new):
    assert text.count(old) == 1, f'expected exactly one occurrence: {old[:60]!r}'
    return text.replace(old, new)


def main():
    for part in (0, 1):
        slug = f'casmi26-t2c-panels-p{part}'
        nb = json.loads((SRC[part]/'notebook.ipynb').read_bytes())
        assert len(nb['cells']) == 3
        setup = ''.join(nb['cells'][1]['source'])
        emb = [(m.group(0), eval(m.group(1)), eval(m.group(2))) for m in EMBED.finditer(setup)]
        assert len(emb) == 15
        lit, name, content = next(e for e in emb if e[1] == 'harness_t9.py')
        patched = content
        for old, new in ((A1, N1), (A2, N2), (A3, N3), (A4, N4), (A5, N5)):
            patched = once(patched, old, new)
        ast.parse(patched)
        setup = once(setup, lit, f"(PROJECT/{name!r}).write_text({patched!r})\n")
        setup = once(setup, AARG, NARG)
        setup = once(setup, f"PROJECT=Path('/tmp/casmi26-t2p-panels-p{part}')", f"PROJECT=Path('/tmp/{slug}')")
        ast.parse(setup)
        nb['cells'][1]['source'] = setup.splitlines(True)
        title = "# CASMI26 Z6 part %d/2: the Z5 panels with a class-1 view that also receives the T2 products of the truth's own rows (--class1-t2-truth; zcode, 26-11, information only)\n" % part
        nb['cells'][0]['source'] = title.splitlines(True)
        meta = json.loads((SRC[part]/'kernel-metadata.json').read_text())
        meta['id'] = 'develuse/'+slug; meta['title'] = slug.replace('-', ' ')
        folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
        (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
        (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
        print(slug, 'notebook sha256', hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(), '| harness_t9.py', hashlib.sha256(patched.encode()).hexdigest()[:16], '(Z5', hashlib.sha256(content.encode()).hexdigest()[:16] + ')', '| sources', meta['kernel_sources'])


if __name__ == '__main__':
    sys.exit(main())
