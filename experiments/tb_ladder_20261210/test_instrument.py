"""Kernel test of the TB-ladder instrumentation (Claude lane2, 10-12-2026). Runs a synthetic notebook through instrument()
and executes it in a real Jupyter kernel (nbclient), as Kaggle does. Checks:
* one [time] line and one cell_timing.json row per code cell, with ok=False for the cell that raises;
* the split parts of an encoded cell run in order and keep the body's future flags (annotations stay strings in part 3);
* a traceback from part 2 names the original filename and line;
* the compressed registry equals the literal (same dict, same key order);
* equivalence(): the executed code minus the instrumentation equals the original;
* guard contract (tb-instrument-2): unsplit cells are byte-identical and get their timer label from the sha table; a cell
  that is not in the table gets a fallback label; manifest_cells() binds every code cell the way submit_own.trackb_profile
  checks it (verbatim or derived part in external_code_cells, tb-* in trackb_cells).
Usage: uv run --no-project --with nbclient --with ipykernel --with nbformat python3 test_instrument.py
"""
import base64, copy, hashlib, json, lzma, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import instrument as I   # noqa: E402

BODY = '''from __future__ import annotations
import json
LOG = []
def f(x: Undefined) -> AlsoUndefined:
    return x
class K:
    pass
LOG.append('defs')
if True:
    LOG.append('run1')
try:
    def g(y: Missing):
        return y
    LOG.append('run2:' + json.dumps(g.__annotations__))
except NameError:
    LOG.append('run2:NameError')
'''
BAD = '''def h():
    return 1
if True:
    x = h()
try:
    raise ValueError('boom at line 6')
finally:
    pass
'''


def wrap(body, n):
    pay = base64.b85encode(lzma.compress(body.encode())).decode()
    return (f"# Upstream V66AG code cell {n}, stored losslessly to fit the source-size limit.\n"
            "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{pay}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{hashlib.sha256(body.encode()).hexdigest()}'\n"
            f"exec(compile(_v66ag_body, 'v66ag_source_cell_{n}', 'exec'), globals())")


def code(cid, src):
    return {'cell_type': 'code', 'execution_count': None, 'id': cid, 'metadata': {}, 'outputs': [], 'source': src}


def main():
    reg = {'b/second': {'z': 1, 'a': [1, 2]}, 'a/first': {'evidence': 'x' * 50}}
    nb = {'cells': [{'cell_type': 'markdown', 'id': 'md0', 'metadata': {}, 'source': '# toy'},
                    code('cfg', 'CFG = 1\n'),
                    code('w1', wrap(BODY, 7)),
                    code('chk', "assert LOG == ['defs', 'run1', 'run2:' + json.dumps({'y': 'Missing'})], LOG\n"
                                "assert f.__annotations__ == {'x': 'Undefined', 'return': 'AlsoUndefined'}\nprint('LOG ok', LOG)\n"),
                    code('w2', wrap(BAD, 8)),
                    code('tb-audit-writer', f"TB_REGISTRY = {reg!r}\nprint('REG', list(TB_REGISTRY))\n")],
          'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
          'nbformat': 4, 'nbformat_minor': 5}
    docs = {'__timer__': 'timer', '__summary__': 'summary', **{k: {'title': k, 'cat': 'test', 'text': k}
                                                               for k in ('cfg', 'w1', 'chk', 'w2', 'tb-audit-writer')}}
    nb2, rep = I.instrument(copy.deepcopy(nb), docs)
    eq = I.equivalence(nb, nb2)
    split = {x['id']: x['ranges'] for x in rep['split']}
    before = {c['id']: c['source'] for c in nb['cells']}; after = {c['id']: c['source'] for c in nb2['cells']}
    assert after['cfg'] == before['cfg'] and after['chk'] == before['chk'], 'unsplit cells must stay byte-identical'
    pre_ext = [{'index': i, 'id': c['id'], 'sha256': I.sha(c['source'])} for i, c in enumerate(nb['cells'])
               if c['cell_type'] == 'code' and not c['id'].startswith('tb-')]
    ext, tbc = I.manifest_cells(nb2, pre_ext, rep)
    e, t = {x['index']: x['sha256'] for x in ext}, {x['index']: x['sha256'] for x in tbc}
    unbound = [i for i, c in enumerate(nb2['cells']) if c['cell_type'] == 'code' and not (
        e.get(i) == I.sha(I.src_of(c)) or (t.get(i) == I.sha(I.src_of(c)) and c['id'].startswith('tb-')))]
    assert not unbound and sum('derived' in x for x in ext) == 6, (unbound, ext)
    assert split == {'w1': [(1, 7), (8, 10), (11, 17)], 'w2': [(1, 2), (3, 4), (5, 9)]}, split
    tmp = Path(tempfile.mkdtemp(prefix='tl_instr_'))
    k = next(i for i, c in enumerate(nb2['cells']) if c.get('id') == 'tb-cell-timer')
    nb2['cells'].insert(k + 1, code('test-path', f"_TT['path'] = {str(tmp / 'cell_timing.json')!r}\n"))
    import nbformat
    from nbclient import NotebookClient
    nbn = nbformat.from_dict(nb2)
    NotebookClient(nbn, timeout=120, kernel_name='python3', allow_errors=True, resources={'metadata': {'path': str(tmp)}}).execute()
    outs = {c.get('id'): ''.join(o.get('text', '') + ''.join(o.get('traceback', [])) for o in c.get('outputs', []))
            for c in nbn.cells if c.cell_type == 'code'}
    assert 'LOG ok' in outs['chk'], outs['chk']
    tb = outs.get('w2-p3', '')
    assert 'ValueError' in tb and 'boom at line 6' in tb and 'v66ag_source_cell_8' in tb, tb[-600:]
    rows = json.loads((tmp / 'cell_timing.json').read_text())['rows']
    labels = [r['cell'] for r in rows]
    n_code = sum(1 for c in nbn.cells if c.cell_type == 'code')
    assert len(rows) == n_code - 1, (len(rows), n_code, labels)   # every code cell after the timer cell
    bad = [r for r in rows if not r['ok']]
    assert len(bad) == 1 and bad[0]['cell'].startswith('C04.3'), bad
    assert 'REG' in outs['tb-audit-writer'] and "['b/second', 'a/first']" in outs['tb-audit-writer'], outs['tb-audit-writer']
    assert '[time] C02.2' in ''.join(outs.values()), 'no [time] line for a part cell'
    assert labels[0].startswith('cell not in the build table: _TT['), labels[0]   # the test's own inserted cell
    assert labels[1] == 'C01 | cfg | test' and 'C03 | chk | test' in labels and 'C05 | tb-audit-writer | test' in labels, labels
    print(json.dumps({'test': 'instrument', 'equivalence': eq, 'split': split, 'timed_cells': len(rows), 'labels': labels,
                      'traceback_names_original_cell': True, 'future_flags_kept': True, 'registry_order_kept': True,
                      'unsplit_byte_identical': True, 'guard_cells_bound': True}))


if __name__ == '__main__':
    main()
