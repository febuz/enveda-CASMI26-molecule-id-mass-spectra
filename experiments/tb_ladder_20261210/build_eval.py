"""Score-estimate copies of the four TB-ladder notebooks (owner 10-12-2026: "zorg dat de notebooks als output een schatting geven
van de behaalde score die ze op de casmi test.parquet zouden behalen").

Reads kaggle/<slug>/notebook.ipynb (never writes it) and writes OUT_DIR/eval_<rung>_<slug>.ipynb with exactly three changes
(eval_cells.py): CELL E0 (+ header) after CELL C02.2, CELL EZ (+ header) before CELL Z's header, and score_estimate.json /
panel_scores.json on CELL Z's keep list. The PREREG'd notebooks are hashed before and after and must be byte-identical.
The copies are for the labelled panel of eval_panel.py, run outside Kaggle with the panel mounted as the competition folder
(the stages locate test.parquet/train.parquet by searching /kaggle/input, so a Kaggle-side override cannot work).
They are never pushed or submitted.

Usage: python3 -I build_eval.py OUT_DIR
"""
import copy
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # python3 -I drops the script folder from sys.path
import eval_cells as ec  # noqa: E402

HERE = Path(__file__).resolve().parent
RUNGS = [('r1', 'R1', 'casmi26-tb-531-ours-l2tims', '0.520-0.540'),
         ('r2', 'R2', 'casmi26-ladder-r2-ens3', '0.520-0.545'),
         ('r3', 'R3', 'casmi26-ladder-r3-ens3-cv5', 'R2 +/- 0.010'),
         ('r4', 'R4', 'casmi26-ladder-r4-replicas', 'R3 +/- 0.005')]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def first_line(cell):
    src = cell['source'] if isinstance(cell['source'], str) else ''.join(cell['source'])
    return (src.splitlines() or [''])[0]


def cell(kind, cid, source):
    c = {'id': cid, 'cell_type': kind, 'metadata': {}, 'source': source}
    if kind == 'code':
        c.update(execution_count=None, outputs=[])
    return c


def build(nb, rung, prereg):
    cells = copy.deepcopy(nb['cells'])
    i02 = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and first_line(c).startswith('# CELL C02.2 ')]
    iz = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and first_line(c).startswith('# CELL Z ')]
    assert len(i02) == 1 and len(iz) == 1 and i02[0] < iz[0], (i02, iz)
    z = cells[iz[0]]
    zsrc = z['source'] if isinstance(z['source'], str) else ''.join(z['source'])
    assert zsrc.count(ec.Z_KEEP_OLD) == 1, 'CELL Z keep list not found exactly once'
    z['source'] = zsrc.replace(ec.Z_KEEP_OLD, ec.Z_KEEP_NEW)
    zhead = iz[0] - 1 if cells[iz[0] - 1]['cell_type'] == 'markdown' else iz[0]
    ez_code = ec.EZ_CODE.replace("'__ARM__'", repr(rung)).replace("'__PREREG__'", repr(prereg))
    assert '__ARM__' not in ez_code and '__PREREG__' not in ez_code
    cells[zhead:zhead] = [cell('markdown', 'eval-ez-md', ec.EZ_MD), cell('code', 'eval-ez', ez_code)]
    cells[i02[0] + 1:i02[0] + 1] = [cell('markdown', 'eval-e0-md', ec.E0_MD), cell('code', 'eval-e0', ec.E0_CODE)]
    ids = [c['id'] for c in cells if c.get('id')]   # 10 upstream cells carry no id; only real ids must be unique
    assert len(ids) == len(set(ids)), 'duplicate cell id'
    for c in cells:
        if c.get('id') in ('eval-e0', 'eval-ez'):
            compile(c['source'], c['id'], 'exec')
    out = dict(nb)
    out['cells'] = cells
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    record = {'what': 'build_eval.py: score-estimate copies of the TB-ladder notebooks (evaluation only, never pushed)',
              'eval_cells_sha256': sha(HERE / 'eval_cells.py'), 'rungs': []}
    for tag, rung, slug, prereg in RUNGS:
        src = HERE / 'kaggle' / slug / 'notebook.ipynb'
        before = sha(src)
        nb = json.loads(src.read_text(encoding='utf-8'))
        dst = out_dir / f'eval_{tag}_{slug}.ipynb'
        dst.write_text(json.dumps(build(nb, rung, prereg), indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        assert sha(src) == before, f'{src} changed'
        record['rungs'].append({'rung': rung, 'slug': slug, 'source_sha256': before, 'eval_copy': dst.name, 'eval_sha256': sha(dst)})
        print(rung, dst.name, before[:12], '->', sha(dst)[:12])
    (out_dir / 'eval_build.json').write_text(json.dumps(record, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
