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
import base64, copy, hashlib, json, lzma, re, shutil, sys, types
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
    out = ens_build(name, arms)
    return add_cleanup(out, rung, read_against, {'ens_builder_substitutions': ['arm limit 3 -> 8', 'ladder slug/title/label'],
                                                  'ens_builder_sha256': sha((TB / 'build_tb_ours_ens.py').read_bytes())})


def ens_build(name, arms):
    """Run build_tb_ours_ens.py with the three asserted substitutions; returns the output dir (audit writer last)."""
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
    return out


# ---- R4 (amendment A1.3): the VT stage's x1full and bgunshui-v2 scorers -> own replicas; popwenman v80 stays ----
VT_SHA = 'f9adc25c470147c56e5c1e6a362e57f63f84762c91e8c6e24fb00672ba0314e2'   # upstream VT cell (V66AG cell 31), decoded body
R4_GLOBS = [("'casmi26-scorer-v2-model/**/final_model.pt'", "'casmi26-rep-scorer-s1v80/**/final_model.pt'"),
            ("'casmi-scorer-x1full/**/final_model.pt'", "'casmi26-rep-scorer-x1full/**/final_model.pt'")]
R4_DS = [('bgunshui/casmi26-scorer-v2-model', 'develuse/casmi26-rep-scorer-s1v80'),
         ('ishankarnick/casmi-scorer-x1full', 'develuse/casmi26-rep-scorer-x1full')]
REP = {   # sha256 of the uploaded files (node2 kaggle_upload_20261210/ds_*, 10-12); parity reads from the datasets' READMEs
    'develuse/casmi26-rep-scorer-s1v80': dict(
        files={'final_model.pt': '81b148423b1c7f0f9cd25a0fd0b2f638f0cd9d4b35b49bdb3b4d8797c1447faf',
               'config_used.json': '2570630990c947e58a3e11f7367a5f46817d10feecc301b5d7fcc3a3d3a0ebe7'},
        role='VT neural scorer (weight 0.125); replaces bgunshui/casmi26-scorer-v2-model (TB-ladder R4)',
        evidence='Own run of the public v80 scorer recipe (sanpier kit, 80 epochs, holdout 5 h, refit 6 h; trackb_20261207/s1_v80, '
                 'trained on node2 07-12), the stand-in for bgunshui/casmi26-scorer-v2-model named in PREREG_REPLICAS.md (08-12, '
                 'written before any replica output). parity_v80_bv2.json (n=1000, both full-data refits, a parity read and not a '
                 'quality estimate): MRR@25 0.7118 original vs 0.7125 own run. state_dict keys and shapes equal to the original. '
                 'Issue #175.'),
    'develuse/casmi26-rep-scorer-x1full': dict(
        files={'final_model.pt': 'bd1d46e05d2985675a19c79a8a448918175af4e9abda3adf2a233b892db7025a',
               'config_used.json': 'ae7c10dea785bda044d9798102b5598e7c1a46608659ce25f809b691ba133063'},
        role='VT neural scorer (weight 0.375); replaces ishankarnick/casmi-scorer-x1full (TB-ladder R4)',
        evidence='Own replica of ishankarnick/casmi-scorer-x1full: rep_train.py (sanpier kit, refit-only 210 epochs, train seed 1, '
                 'v80 prepare cache) on node2, registered in PREREG_REPLICAS.md (08-12). parity_x1full.json (n=1000, both full-data '
                 'refits, a parity read and not a quality estimate): MRR@25 0.8570 original vs 0.8597 replica. state_dict keys and '
                 'shapes equal to the original. Issue #175.'),
}


def _rewrap(cell_src, new_body, note):
    m = I.WRAP.match(cell_src); assert m, 'not an encoded upstream cell'
    pay = base64.b85encode(lzma.compress(new_body.encode())).decode()
    return (f"# Upstream V66AG code cell {m.group(2)} ({note}), stored losslessly to fit the source-size limit.\n"
            "import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
            f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{pay}'))\n"
            f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{sha(new_body.encode())}'\n"
            f"exec(compile(_v66ag_body, '{m.group(5)}', 'exec'), globals())" + ('\n' if cell_src.endswith('\n') else ''))


def r4():
    out = ens_build('r4-replicas', ENS3 + CV5)
    nbp = out / 'notebook.ipynb'; pre_patch = nbp.read_bytes(); nb = json.loads(pre_patch); cells = nb['cells']
    src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    dec = lambda s: lzma.decompress(base64.b85decode(I.WRAP.match(s).group(3))).decode()
    vt = [i for i, c in enumerate(cells) if I.WRAP.match(src_of(c)) and sha(dec(src_of(c)).encode()) == VT_SHA]
    assert len(vt) == 1, vt
    body = dec(src_of(cells[vt[0]])); files = dict(re.findall(r"'([\w.]+\.py)': '([A-Za-z0-9+/=]+)'", body))
    for name, b64 in files.items():   # the scorer names must not appear in the VT helper files, only in VT_CFG
        assert 'x1full' not in base64.b64decode(b64).decode() and 'scorer-v2-model' not in base64.b64decode(b64).decode(), name
    new_body = body
    for old, new in R4_GLOBS:
        assert new_body.count(old) == 1 and new_body.count(old.strip("'").split('/')[0]) == 1, old
        new_body = new_body.replace(old, new)
    cells[vt[0]]['source'] = _rewrap(src_of(cells[vt[0]]), new_body, 'TB-ladder R4: replica scorer globs')
    meta = json.loads((out / 'kernel-metadata.json').read_text()); reg = json.loads((out / 'source_registry.json').read_text())
    for old, new in R4_DS:
        assert meta['dataset_sources'].count(old) == 1 and new not in meta['dataset_sources'], old
        meta['dataset_sources'] = [new if d == old else d for d in meta['dataset_sources']]
        assert old in reg and new not in reg and not any(old in v.get('dependencies', []) for v in reg.values()), old
        del reg[old]
        reg[new] = {'nist_status': 'excluded_by_documented_lineage', 'track': 'B', 'kind': 'dataset', 'owner': 'develuse',
                    'dependencies': ['competition:enveda-CASMI26-molecule-id-mass-spectra', 'sanpier/casmi-spectrum-model-v1'],
                    'role': REP[new]['role'], 'licence': 'own; trained with the sanpier kit code (Apache-2.0) on competition train data only',
                    'weights_pinned': REP[new]['files'], 'weights_unpinned': [], 'data_unpinned': [],
                    'in_third_party_allowlist': False, 'kaggle_version': 1, 'evidence': REP[new]['evidence']}
    md = cells[0]; assert md.get('id') == 'tb-provenance'
    md['source'] = src_of(md) + ('\n\n**TB-ladder R4 (replicas):** the VT stage scores with our replicas develuse/casmi26-rep-scorer-x1full '
                                 '(for ishankarnick/casmi-scorer-x1full) and develuse/casmi26-rep-scorer-s1v80 (for bgunshui/casmi26-scorer-v2-model). '
                                 'The public v80 trainer kernel stays. Built by build_ladder.py r4.\n')
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    sys.path.insert(0, str(TB)); import tb_audit_writer
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, 'b5a212bcb8dfdd058056bf34f52bd619f770041b', TB / 'source_policy_trackb.patch')
    assert cells[-1].get('id') == 'tb-audit-writer'
    cells[-1]['source'] = AUDIT = tb_audit_writer.cell('Ladder-r4-replicas', reg, refs, POLICY_SRC)
    pol = {}; exec(compile(POLICY_SRC, 'policy', 'exec'), pol); rep = pol['validate_sources'](refs, reg)
    assert rep['source_policy'] == 'passed', rep
    nbp.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out / 'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    mp = out / 'build_manifest.json'; man = json.loads(mp.read_text())
    man.update(registry_sha256=sha((out / 'source_registry.json').read_bytes()), audit_cell_sha256=sha(AUDIT),
               source_policy_report={k: rep[k] for k in ('source_policy', 'registry_sha256')})
    mp.write_text(json.dumps(man, indent=2) + '\n')
    return add_cleanup(out, 'R4', 'R3 develuse/casmi26-ladder-r3-ens3-cv5', {
        'ens_builder_substitutions': ['arm limit 3 -> 8', 'ladder slug/title/label'],
        'ens_builder_sha256': sha((TB / 'build_tb_ours_ens.py').read_bytes()),
        'r4_patch': {'prereg': 'PREREG_TB_LADDER.md amendment A1.3', 'pre_patch_notebook_sha256': sha(pre_patch),
                     'vt_cell_index': vt[0], 'vt_upstream_sha256': VT_SHA, 'vt_patched_body_sha256': sha(new_body.encode()),
                     'vt_glob_replacements': R4_GLOBS, 'datasets_replaced': R4_DS, 'replica_files_sha256': {k: v['files'] for k, v in REP.items()},
                     'unchanged': 'popwenman/casmi26-scorer-train-v80 (K9 v80 bundle and VT 0.15 slot), arms ENS3+CV5 as in R3'}})


if __name__ == '__main__':
    which = sys.argv[1]
    man = {'r1': r1,
           'r2': lambda: ens('R2', 'r2-ens3', ENS3, 'R1 develuse/casmi26-tb-531-ours-l2tims (v2)'),
           'r3': lambda: ens('R3', 'r3-ens3-cv5', ENS3 + CV5, 'R2 develuse/casmi26-ladder-r2-ens3'),
           'r4': r4}[which]()
    print(json.dumps({k: man.get(k) for k in ('rung', 'kernel_id', 'notebook_sha256', 'pre_instrument_notebook_sha256', 'cells', 'read_against')}),
          'bytes', man['instrumentation']['cli_json_bytes'], 'split', [(x['cell'], len(x['ranges'])) for x in man['instrumentation']['split']],
          'units', man['instrumentation']['equivalence'])
