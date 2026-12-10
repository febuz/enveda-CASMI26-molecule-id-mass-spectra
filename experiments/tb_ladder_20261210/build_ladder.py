"""Build the TB-ladder rungs R1-R3 (Claude lane2, 10-12-2026; PREREG_TB_LADDER.md, owner order bus 2364).

R1  The unscored TB-531-ours-l2tims v1 notebook (sha 1667767e...) plus the final cleanup cell. Same slug (owner GO bus 2350).
R2  build_tb_ours_ens.py with arms l2tims,l2tims-s2,l2tims-s3 (ens3), plus the cleanup cell. Read against R1.
R3  The same builder with 8 arms (ens3 plus the five CV5 tims fold models), plus the cleanup cell. Read against R2.
For R2/R3 the ens builder runs unchanged except three asserted text substitutions: the arm limit (3 -> 8) and the ladder
slug/title/label (no "TB" in the kernel name, owner 08-12). Everything else (K9 insertions, z-mean, VT keeps v80, audit
writer, source policy) is the builder's own code.
Cleanup cell: runs after tb-audit-writer and keeps only the files submit_own.audit_kernel_output reads; TB-531-ours v1
stopped in that audit on a 2001-file output listing.
Usage: python3 build_ladder.py r1|r2|r3
"""
import copy, hashlib, json, shutil, sys, types
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]; TB = REPO / 'experiments' / 'trackb_sanpier_20261207'
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
sys.path.insert(0, str(HERE)); import instrument as I, cell_docs   # noqa: E402  (amendment A1.2)
V1_SHA = '1667767e362c2dcb4c7672d9b656bb6824593c4a6b2d9a71fd888dddd7d752a1'
PREREG = 'experiments/tb_ladder_20261210/PREREG_TB_LADDER.md'
ENS3 = ['l2tims', 'l2tims-s2', 'l2tims-s3']
CV5 = [f'l2tims-cv5-f{k}' for k in range(5)]
CLEANUP = '''# CELL Z | Output cleanup | guard / audit
# ===== TB-ladder output cleanup (Claude lane2, 10-12-2026; PREREG_TB_LADDER.md) =====
# The guard (submit_own.audit_kernel_output) lists the kernel output in one page and reads exactly the files kept below.
# TB-531-ours v1 stopped there on a 2001-file listing, so every other entry of /kaggle/working is removed here, after the
# audit writer has written them. No scoring logic runs in this cell.
import shutil as _tl_sh
from pathlib import Path as _TLP
_tl_w = _TLP('/kaggle/working')
_tl_keep = {'submission.csv', 'submission_audit.json', 'molecule_detail.jsonl', 'source_policy_report.json', 'source_policy_audit.json',
            'cell_timing.json'}   # cell_timing.json: the cell timer's rows (instrumentation, amendment A1.2)
for _tl_n in ('submission.csv', 'submission_audit.json', 'molecule_detail.jsonl'):
    assert (_tl_w / _tl_n).is_file() and (_tl_w / _tl_n).stat().st_size > 0, ('TB-ladder cleanup: guard file missing', _tl_n)
assert any((_tl_w / _tl_n).is_file() for _tl_n in ('source_policy_report.json', 'source_policy_audit.json')), 'TB-ladder cleanup: no source-policy audit'
_tl_removed = 0
for _tl_p in sorted(_tl_w.iterdir()):
    if _tl_p.name in _tl_keep:
        continue
    if _tl_p.is_dir() and not _tl_p.is_symlink():
        _tl_sh.rmtree(_tl_p)
    else:
        _tl_p.unlink()
    _tl_removed += 1
_tl_left = sorted(_tl_p.name for _tl_p in _tl_w.iterdir())
assert set(_tl_left) <= _tl_keep, _tl_left
print('TB-LADDER CLEANUP removed', _tl_removed, 'entries; kept', _tl_left, flush=True)
'''
CELL = lambda: {'id': 'tb-ladder-cleanup', 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': CLEANUP}


def add_cleanup(out, rung, read_against, extra):
    """Instrumentation pass (amendment A1.2), then the cleanup cell; size and equivalence checks go into the manifest."""
    nbp = out / 'notebook.ipynb'; pre = nbp.read_bytes(); nb = json.loads(pre)
    assert nb['cells'][-1].get('id') == 'tb-audit-writer', [c.get('id') for c in nb['cells'][-2:]]
    nb2, rep = I.instrument(copy.deepcopy(nb), cell_docs.DOCS)
    eq = I.equivalence(nb, nb2)
    compile(CLEANUP, 'cleanup', 'exec')
    nb2['cells'] += [I._md('tl-md-cleanup', cell_docs.CLEANUP_MD), CELL()]
    size = I.size_bytes(nb2); assert size <= I.LIMIT_BYTES, ('notebook over the proven push size', size)
    nbp.write_text(json.dumps(nb2, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    mp = out / 'build_manifest.json'; man = json.loads(mp.read_text()) if mp.exists() else {}
    man.update(extra)
    man.update(rung=rung, prereg_ladder=PREREG, read_against=read_against, pre_instrument_notebook_sha256=sha(pre),
               notebook_sha256=sha(nbp.read_bytes()), cleanup_cell_sha256=sha(CLEANUP), cells=len(nb2['cells']),
               instrumentation={'version': I.VERSION, 'module_sha256': sha((HERE / 'instrument.py').read_bytes()),
                                'docs_sha256': sha((HERE / 'cell_docs.py').read_bytes()), 'timer_cell_sha256': sha(I.TIMER),
                                'summary_cell_sha256': sha(I.SUMMARY), 'split': rep['split'], 'registry': rep.get('registry'),
                                'equivalence': eq, 'cli_json_bytes': size, 'push_limit_note': '1,040,000 accepted / 1,049,000 rejected (10-12)'},
               pushed=False, submitted=False)
    man.pop('pre_cleanup_notebook_sha256', None)
    mp.write_text(json.dumps(man, indent=2) + '\n')
    return man


def r1():
    src = TB / 'kaggle' / 'casmi26-tb-531-ours-l2tims'; out = HERE / 'kaggle' / 'casmi26-tb-531-ours-l2tims'
    raw = (src / 'notebook.ipynb').read_bytes(); assert sha(raw) == V1_SHA, 'v1 notebook changed'
    out.mkdir(parents=True, exist_ok=True)
    for f in ('notebook.ipynb', 'kernel-metadata.json', 'source_registry.json', 'build_manifest.json'):
        shutil.copyfile(src / f, out / f)
    return add_cleanup(out, 'R1', 'develuse/casmi26-tb-531-sanpier-repro (TB-531, LB 0.531)',
                       {'parent_notebook_sha256': V1_SHA, 'single_change_r1': 'final cleanup cell after tb-audit-writer (v2 of the unscored v1)'})


def ens(rung, name, arms, read_against):
    code = (TB / 'build_tb_ours_ens.py').read_text()
    for old, new in (("assert 2 <= len(arms) <= 3", "assert 2 <= len(arms) <= 8"),
                     ("slug = f'casmi26-tb-531-ours-{a.name}'; label = f'TB-531-ours-{a.name}'",
                      "slug = f'casmi26-ladder-{a.name}'; label = f'Ladder-{a.name}'"),
                     ("title=f'CASMI26 TB 531 Ours {a.name}'", "title=f'CASMI26 Ladder {a.name}'")):
        assert code.count(old) == 1, old
        code = code.replace(old, new)
    sys.path.insert(0, str(TB))
    mod = types.ModuleType('build_tb_ours_ens_ladder'); mod.__file__ = str(TB / 'build_tb_ours_ens.py')
    exec(compile(code, mod.__file__, 'exec'), mod.__dict__)
    out = HERE / 'kaggle' / f'casmi26-ladder-{name}'
    argv = sys.argv; sys.argv = ['build_tb_ours_ens.py', name, ','.join(arms), '--outdir', str(out)]
    try:
        mod.main()
    finally:
        sys.argv = argv
    return add_cleanup(out, rung, read_against, {'ens_builder_substitutions': ['arm limit 3 -> 8', 'ladder slug/title/label'],
                                                  'ens_builder_sha256': sha((TB / 'build_tb_ours_ens.py').read_bytes())})


if __name__ == '__main__':
    which = sys.argv[1]
    man = {'r1': r1,
           'r2': lambda: ens('R2', 'r2-ens3', ENS3, 'R1 develuse/casmi26-tb-531-ours-l2tims (v2)'),
           'r3': lambda: ens('R3', 'r3-ens3-cv5', ENS3 + CV5, 'R2 develuse/casmi26-ladder-r2-ens3')}[which]()
    print(json.dumps({k: man.get(k) for k in ('rung', 'kernel_id', 'notebook_sha256', 'pre_instrument_notebook_sha256', 'cells', 'read_against')}),
          'bytes', man['instrumentation']['cli_json_bytes'], 'split', [(x['cell'], len(x['ranges'])) for x in man['instrumentation']['split']],
          'units', man['instrumentation']['equivalence'])
