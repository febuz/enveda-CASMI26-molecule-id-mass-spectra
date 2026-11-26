"""Z4 "V23a + T2" (zcode, 26-11; AUDIT "Z4"): own build on the frozen V23a notebook.

Base: experiments/taxonomy_strategy_20261124/kaggle/casmi26-v23a-h2espec-pcp300-m1-w28 (built by Gemini, notebook SHA
4ba2330cc031..., Claude PASS #396, submitted as ref 58933046). Exactly two functional changes, both asserted:
  1. t2_regen.py is embedded in the sources cell (the driver imports it as T for its t2_products / t2_mass functions);
  2. '--t2-k','80' is added to the driver arguments.
Plus the candidate label in the block 0 log line, so that the commit log identifies the build.
Also builds a six-molecule smoke variant (same sources, truncated test file) to execute the T2 path before the commit
run finishes. The smoke notebook is never submitted.
Usage: python build_v23a_t2.py
"""
from pathlib import Path
import ast, hashlib, json, sys

BASE = Path(__file__).parent; ROOT = BASE.parents[1]
SRC = ROOT/'experiments/taxonomy_strategy_20261124/kaggle/casmi26-v23a-h2espec-pcp300-m1-w28'
SRC_SHA = '4ba2330cc0316ec6cff93325408acd05f850537da201bf21a42cc91af535f50f'
T2 = ROOT/'experiments/candidate_expansion/t2_regen.py'
LABEL = 'V23a-T2-H2eSpec-PCP300-M1-w28-t2k80'
BUILD_NOTE = 'zcode own build 26-11 on frozen V23a 4ba2330c: + t2_regen.py embedded, + --t2-k 80; nothing else changed'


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

    # 1. sources cell: embed t2_regen.py after the other files
    t2 = T2.read_text(); ast.parse(t2)
    c1 = get(1); assert 't2_regen.py' not in c1 and "(PROJECT/'casmi_final.py')" in c1
    c1 += f"(PROJECT/'t2_regen.py').write_text({t2!r})\n"; put(1, c1)
    # 2. block 0: candidate label (and, for the smoke, the full-chain limit)
    c2 = get(2)
    old = "print(json.dumps({'candidate':'V23a-H2eSpec-PCP300-M1-w28',"
    assert c2.count(old) == 1, 'candidate label not found once'
    c2 = c2.replace(old, "print(json.dumps({'candidate':%r,'build':%r," % (LABEL, BUILD_NOTE))
    if smoke:
        assert c2.count('FULL_LIMIT_COMMIT=24') == 1
        c2 = c2.replace('FULL_LIMIT_COMMIT=24', 'FULL_LIMIT_COMMIT=6')
    put(2, c2)
    # 3. run cell: the T2 flag (and, for the smoke, a six-molecule test file)
    c5 = get(5); old = "'--pubchem-popw','0.3','--pubchem-k2','300']"
    assert c5.count(old) == 1, 'argument line not found once'
    c5 = c5.replace(old, "'--pubchem-popw','0.3','--pubchem-k2','300','--t2-k','80']")
    if smoke:
        c5 = ("import polars as pl\n"
              "_t=pl.read_parquet(TEST);_ids=_t['molecule_id'].unique(maintain_order=True).head(6).to_list()\n"
              "_t.filter(pl.col('molecule_id').is_in(_ids)).write_parquet(WORK/'test_smoke.parquet');TEST=WORK/'test_smoke.parquet'\n"
              "print(json.dumps({'smoke_test_molecules':len(_ids)}))\n") + c5
    put(5, c5)
    # 4. first markdown cell: say what this is
    c0 = get(0)
    put(0, ('> **Build zcode, 26-11 (AUDIT "Z4").** Afgeleid van het bevroren V23a-notebook (SHA 4ba2330c, bouwer Gemini, '
            'beoordeling Claude #396). Enige functionele wijzigingen: `t2_regen.py` ingebed en `--t2-k 80` toegevoegd. '
            + ('Rooktest met zes moleculen; wordt nooit ingediend. ' if smoke else '') + 'T2 was tot nu toe nooit in een productienotebook uitgevoerd.\n\n') + c0)
    for c in cells:
        if c['cell_type'] == 'code':
            ast.parse(get(cells.index(c)))
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    meta = json.loads((SRC/'kernel-metadata.json').read_text())
    meta['id'] = 'develuse/'+slug; meta['title'] = slug.replace('-', ' ')
    (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    sha = hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest()
    print(slug, 'notebook sha256', sha, '| gpu', meta.get('enable_gpu'), '| internet', meta.get('enable_internet'))
    return sha


if __name__ == '__main__':
    build('casmi26-v23a-t2-smoke', smoke=True)
    build('casmi26-v23a-t2', smoke=False)
