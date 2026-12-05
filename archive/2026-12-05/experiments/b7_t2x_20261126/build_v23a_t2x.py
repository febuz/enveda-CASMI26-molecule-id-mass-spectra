"""B7 build (zcode, 26-11; AUDIT "B7"): "V23a + T2_x" = the Z4 build plus one filter in the T2 block of the driver.

Base: the frozen V23a notebook (SHA 4ba2330c...). As in Z4: t2_regen.py embedded and '--t2-k','80' added. B7 adds one
variable: argparse flag --t2-skip-exact-mass, and in the T2 block an analog is skipped when its exact mass equals the query
mass within the T2 tolerance. Such an analog has no one-step product; its two-step products are pairs that cancel in mass,
i.e. positional isomers of the analog (for a class-1 query: of the truth itself).
Also builds the six-molecule smoke variant (never submitted). The candidate label is replaced in every cell.
Usage: python build_v23a_t2x.py
"""
from pathlib import Path
import ast, hashlib, json, re, sys

BASE = Path(__file__).parent; ROOT = BASE.parents[1]
SRC = ROOT/'experiments/taxonomy_strategy_20261124/kaggle/casmi26-v23a-h2espec-pcp300-m1-w28'
Z4 = ROOT/'experiments/z4_t2_h2e_20261126/kaggle'
SRC_SHA = '4ba2330cc0316ec6cff93325408acd05f850537da201bf21a42cc91af535f50f'
T2 = ROOT/'experiments/candidate_expansion/t2_regen.py'
OLD_LABEL = "'V23a-H2eSpec-PCP300-M1-w28'"
LABEL = 'V23a-T2x-H2eSpec-PCP300-M1-w28-t2k80-xm'
BUILD_NOTE = 'zcode own build 26-11 on frozen V23a 4ba2330c: Z4 build + --t2-skip-exact-mass (B7); nothing else changed'
DRIVER_LIT = re.compile(r"(\(PROJECT/'casmi_final\.py'\)\.write_text\()('(?:[^'\\]|\\.)*')(\)\n)")
ANCHOR_ARG = "    ap.add_argument('--t2-two-step-top', type=int, default=20); ap.add_argument('--t2-ppm', type=float, default=20.)\n"
NEW_ARG = ANCHOR_ARG + "    ap.add_argument('--t2-skip-exact-mass', action='store_true', help='B7 (zcode 26-11): skip analogs whose exact mass equals the query mass within the T2 tolerance; they only yield positional isomers')\n"
ANCHOR_LOOP = "                for rank, (_, smi_) in enumerate(sorted(best.values(), reverse=True)[:a.t2_k]):\n"
NEW_LOOP = ANCHOR_LOOP + ("                    if a.t2_skip_exact_mass and (m_ := t2_mass(smi_)) is not None and abs(m_-mass) <= max(.003, a.t2_ppm*1e-6*mass):   # B7: an analog with the query's own mass only yields its positional isomers\n"
                          "                        continue\n")


def once(text, old, new):
    assert text.count(old) == 1, f'expected exactly one occurrence: {old[:70]!r}'
    return text.replace(old, new)


def load():
    data = (SRC/'notebook.ipynb').read_bytes()
    assert hashlib.sha256(data).hexdigest() == SRC_SHA, 'base notebook is not the frozen V23a'
    return json.loads(data)


def build(slug, smoke=False):
    nb = load(); cells = nb['cells']

    def get(i):
        s = cells[i]['source']
        return s if isinstance(s, str) else ''.join(s)

    def put(i, text):
        cells[i]['source'] = text.splitlines(True)

    # 1. sources cell: the driver with the filter, then t2_regen.py (as in Z4)
    t2 = T2.read_text(); ast.parse(t2)
    c1 = get(1); assert 't2_regen.py' not in c1 and 't2_skip_exact_mass' not in c1
    m = DRIVER_LIT.search(c1); assert m
    drv = eval(m.group(2)); assert hashlib.sha256(drv.encode()).hexdigest() == 'ababf122b347c0b69206cdece4db99e7c1defef3fe4e95acdc4b886ec283a2ef', 'embedded driver is not the V23a driver'
    drv = once(once(drv, ANCHOR_ARG, NEW_ARG), ANCHOR_LOOP, NEW_LOOP); ast.parse(drv)
    c1 = c1[:m.start(2)] + repr(drv) + c1[m.end(2):]
    c1 += f"(PROJECT/'t2_regen.py').write_text({t2!r})\n"; put(1, c1)
    # 2. block 0: candidate label (in every cell), and for the smoke the full-chain limit
    n_lab = sum(get(i).count(OLD_LABEL) for i in range(len(cells))); assert n_lab == 2, n_lab
    for i in range(len(cells)):
        if OLD_LABEL in get(i):
            put(i, get(i).replace(OLD_LABEL, repr(LABEL)))
    c2 = get(2)
    c2 = once(c2, "print(json.dumps({'candidate':%r," % LABEL, "print(json.dumps({'candidate':%r,'build':%r," % (LABEL, BUILD_NOTE))
    if smoke:
        c2 = once(c2, 'FULL_LIMIT_COMMIT=24', 'FULL_LIMIT_COMMIT=6')
    put(2, c2)
    # 3. run cell: the T2 flags (and, for the smoke, a six-molecule test file)
    c5 = get(5); old = "'--pubchem-popw','0.3','--pubchem-k2','300']"
    c5 = once(c5, old, "'--pubchem-popw','0.3','--pubchem-k2','300','--t2-k','80','--t2-skip-exact-mass']")
    if smoke:
        c5 = ("import polars as pl\n"
              "_t=pl.read_parquet(TEST);_ids=_t['molecule_id'].unique(maintain_order=True).head(6).to_list()\n"
              "_t.filter(pl.col('molecule_id').is_in(_ids)).write_parquet(WORK/'test_smoke.parquet');TEST=WORK/'test_smoke.parquet'\n"
              "print(json.dumps({'smoke_test_molecules':len(_ids)}))\n") + c5
    put(5, c5)
    # 4. first markdown cell: say what this is
    put(0, ('> **Build zcode, 26-11 (AUDIT "B7").** De Z4-build (bevroren V23a 4ba2330c, `t2_regen.py` ingebed, `--t2-k 80`) plus een variabele: '
            '`--t2-skip-exact-mass`. Een analogon met exact de massa van de query levert alleen positie-isomeren; die worden overgeslagen. '
            + ('Rooktest met zes moleculen; wordt nooit ingediend. ' if smoke else '') + '\n\n') + get(0))
    for i, c in enumerate(cells):
        if c['cell_type'] == 'code':
            ast.parse(get(i))
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    meta = json.loads((SRC/'kernel-metadata.json').read_text())
    meta['id'] = 'develuse/'+slug; meta['title'] = slug.replace('-', ' ')
    (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    sha = hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()
    print(slug, 'notebook sha256', sha, '| driver sha256', hashlib.sha256(drv.encode()).hexdigest()[:16], '| gpu', meta.get('enable_gpu'), '| internet', meta.get('enable_internet'))
    return sha


if __name__ == '__main__':
    build('casmi26-v23a-t2x-smoke', smoke=True)
    build('casmi26-v23a-t2x')
