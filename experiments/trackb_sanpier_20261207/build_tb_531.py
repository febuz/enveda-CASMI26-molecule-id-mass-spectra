"""Build TB-531: a verbatim reproduction of sanpier's public 0.531 notebook (Claude, 8 December 2026).

Registered in PREREG_TRACKB.md, addendum TB-531 (00:05 UTC 08-12), before this build.

Source: sanpier/casmi26-lb-0-531-neural-rank-1-swap, version 2 (Kaggle API 08-12 00:03:37Z: the current source equals the
pulled file byte for byte, sha256 266918c6...; api_tb531_20261208.json). It has the same 24 inputs as kozykappa v36 (TB-base).
The notebook is parsed with json only; none of its cells is executed here.

This builder reuses build_tb_base.py (input knowledge K, allowlist, receipt cell, policy checks) and asserts that the
source differs from kozykappa v36 in exactly these places:
  1. code cell 30 (embedded analog assets): only analog_core.py changes, and only TOP_NEIGHBOURS = 8 -> 12;
  2. code cell 31: only the two lines that set ac.TOP_NEIGHBOURS = 12 (and print it) are removed (net behaviour unchanged);
  3. code cell 35 (e160): the decoded body gains one line exporting _C2_E160_STATE;
  4. a new code cell 38: the NEURAL RANK-1 SWAP (C2, arm a).
All 40 code cells are copied byte for byte. Added, as in TB-base: one provenance markdown cell in front, the stage receipts
(with a C2 row) and the audit writer as the last two code cells. Outputs are stripped. Nothing is pushed or submitted.
Usage: python3 build_tb_531.py   (stdlib only; from this git worktree)
"""
from pathlib import Path
import ast, base64, difflib, json, lzma, re, sys, zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_tb_base as B   # noqa: E402  (main() is guarded; importing only defines K, RECEIPT, helpers)
import tb_audit_writer      # noqa: E402

sha, git, src_of, REPO = B.sha, B.git, B.src_of, B.REPO
SRC_DIR = HERE / 'pulled/sanpier__casmi26-lb-0-531-neural-rank-1-swap'
SRC_NB = SRC_DIR / 'casmi26-lb-0-531-neural-rank-1-swap.ipynb'
SRC_SHA = '266918c6cc6284dadb3c9c4c7dc36ff913508ca76e2efc615a132f3aef06d5e9'
SRC_REF, SRC_VERSION = 'sanpier/casmi26-lb-0-531-neural-rank-1-swap', 2
SLUG = 'casmi26-tb-531-sanpier-repro'; LABEL = 'TB-531-sanpier-repro'
API_SRC = HERE / 'api_tb531_20261208.json'

PROVENANCE_MD = f"""# CASMI26 {LABEL} (Track B)

**Verbatim reproduction, not our engine.** Every code cell below is copied byte for byte from
[sanpier/casmi26-lb-0-531-neural-rank-1-swap](https://www.kaggle.com/code/sanpier/casmi26-lb-0-531-neural-rank-1-swap)
version {SRC_VERSION} (public LB 0.531 per its title). It is kozykappa's 0.527 notebook (our TB-base) plus a neural rank-1 swap
cell and the one-line state export it reads; it builds on jnliang's e160 notebook, José Pedro Solano's V66AG, the public 0.465
pipeline and the sanpier scorer stack. The original credits follow in the next cell and inside the code. The inputs are the
same 23 datasets, the kernel source popwenman/casmi26-scorer-train-v80 and the competition, attached by slug (current versions).

* Owner exception (07-12): the sanpier stack may be used in 1 of our 2 final submissions (Track B).
* Only additions: this cell and the last two code cells. They write `/kaggle/working/stage_receipts.json` and the guard
  artefacts (`molecule_detail.jsonl`, `submission_audit.json`, `source_policy_report.json`). They read only and never change
  `submission.csv`.
* Third-party inputs, owners and licences (several are CC BY-NC-SA 4.0 or carry NC components): see the source registry and
  the disclosure draft in our repository, experiments/trackb_sanpier_20261207.
"""

C2_ROW = "        ('c2_neural_rank1_swap', 'S39', ['c2_real_dryrun.csv', 'submission_pre_c2probe.csv'], []),\n"
OLD_PROOF = "        ('v66ag_proof', 'K39', ['000-v66ag-proof.json'], []),\n"
assert B.RECEIPT.count(OLD_PROOF) == 1
RECEIPT = (B.RECEIPT.replace('appended to the verbatim kozykappa cells', 'appended to the verbatim sanpier 0.531 cells')
           .replace('(stage, kozykappa cell,', '(stage, source cell (K = kozykappa numbering, S = sanpier),')
           .replace(OLD_PROOF, C2_ROW + "        ('v66ag_proof', 'S40', ['000-v66ag-proof.json'], []),\n"))
assert RECEIPT != B.RECEIPT and C2_ROW in RECEIPT


def _assets(src):
    line = src.splitlines()[5]
    return ast.literal_eval(line[line.index('{'):line.rindex('}') + 1])


def _e160(src):
    m = re.search(r"_E160_CELL35_Z = '([^']+)'", src)
    return zlib.decompress(base64.b64decode(m.group(1))).decode()


def diff_vs_kozykappa(old, new):
    """Assert the four registered differences; return a record for the manifest."""
    assert len(old) == 39 and len(new) == 40
    assert new[:30] == old[:30] and new[32:35] == old[32:35] and new[36:38] == old[36:38] and new[39:] == old[38:], 'unexpected change'
    a, b = _assets(old[30]), _assets(new[30])
    assert old[30].splitlines()[:5] == new[30].splitlines()[:5] and old[30].splitlines()[6:] == new[30].splitlines()[6:]
    assert set(a) == set(b) and [k for k in a if a[k][0] != b[k][0]] == ['analog_core.py']
    ac_old = lzma.decompress(base64.b85decode(a['analog_core.py'][1])).decode().splitlines()
    ac_new = lzma.decompress(base64.b85decode(b['analog_core.py'][1])).decode().splitlines()
    d1 = [l for l in difflib.unified_diff(ac_old, ac_new, lineterm='', n=0) if l[:1] in '+-' and l[:3] not in ('---', '+++')]
    assert d1 == ['-TOP_NEIGHBOURS = 8', '+TOP_NEIGHBOURS = 12'], d1
    d2 = [l for l in difflib.unified_diff(old[31].splitlines(), new[31].splitlines(), lineterm='', n=0) if l[:1] in '+-' and l[:3] not in ('---', '+++')]
    assert len(d2) == 2 and all(l.startswith('-') for l in d2) and 'ac.TOP_NEIGHBOURS = 12' in d2[0], d2
    assert [l for l in old[35].splitlines() if '_E160_CELL35_Z' not in l] == [l for l in new[35].splitlines() if '_E160_CELL35_Z' not in l]
    d3 = [l for l in difflib.unified_diff(_e160(old[35]).splitlines(), _e160(new[35]).splitlines(), lineterm='', n=0)
          if l[:1] in '+-' and l[:3] not in ('---', '+++')]
    assert len(d3) == 1 and d3[0].startswith('+') and "globals()['_C2_E160_STATE']" in d3[0], d3
    c2 = new[38]
    assert 'NEURAL RANK-1 SWAP' in c2 and "C2_LIB_GUARD = 0.825" in c2 and "C2_ARM = 'a'" in c2
    return {'kozykappa_v36_sha256': B.SRC_SHA,
            'cell30_analog_core': {'old_sha256': a['analog_core.py'][0], 'new_sha256': b['analog_core.py'][0], 'diff': d1},
            'cell30_other_assets_identical': sorted(k for k in a if k != 'analog_core.py'),
            'cell31_removed': d2, 'cell35_e160_added_line': d3[0][:400],
            'cell38_c2_sha256': sha(c2), 'net_effect': 'analog N12 unchanged; C2 neural rank-1 swap added (reads the exported e160 state)'}


def main():
    raw = SRC_NB.read_bytes(); assert sha(raw) == SRC_SHA, 'pulled sanpier notebook changed'
    src_meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text()); assert src_meta['id'] == SRC_REF
    old_raw = B.SRC_NB.read_bytes(); assert sha(old_raw) == B.SRC_SHA
    old_meta = json.loads((B.SRC_DIR / 'kernel-metadata.json').read_text())
    orig = json.loads(raw); nb = json.loads(raw)
    code = [src_of(c) for c in orig['cells'] if c['cell_type'] == 'code']
    diff = diff_vs_kozykappa([src_of(c) for c in json.loads(old_raw)['cells'] if c['cell_type'] == 'code'], code)
    ncell = len(orig['cells']); assert sum(c['cell_type'] == 'code' for c in orig['cells']) == 40
    # sanpier v2 has 43 cells, 10 of them without an id (kept as is: verbatim); the ids that exist are unique
    ids = [c.get('id') for c in orig['cells'] if c.get('id') is not None]
    assert len(ids) == len(set(ids)) and not set(ids) & {'tb-provenance', 'tb-stage-receipts', 'tb-audit-writer'}
    compile(RECEIPT, 'tb_stage_receipts', 'exec')   # syntax check only; never executed here
    nb['cells'].insert(0, {'id': 'tb-provenance', 'cell_type': 'markdown', 'metadata': {}, 'source': PROVENANCE_MD})
    nb['cells'].append({'id': 'tb-stage-receipts', 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': RECEIPT})
    nb['cells'].append({'id': 'tb-audit-writer', 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': ''})
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            c['outputs'] = []; c['execution_count'] = None
    assert [src_of(c) for c in nb['cells'][1:-2]] == [src_of(c) for c in orig['cells']]
    assert [c['cell_type'] for c in nb['cells'][1:-2]] == [c['cell_type'] for c in orig['cells']] and nb['metadata'] == orig['metadata']

    meta = {k: v for k, v in src_meta.items() if k != 'id_no'}
    meta.update(id='develuse/' + SLUG, title='CASMI26 TB 531 Sanpier Repro', code_file='notebook.ipynb', is_private=True)
    for k in ('dataset_sources', 'kernel_sources', 'competition_sources', 'model_sources', 'docker_image', 'machine_shape',
              'enable_gpu', 'enable_internet', 'enable_tpu', 'language', 'kernel_type'):
        assert meta[k] == src_meta[k], k
        same = (set(src_meta[k]) == set(old_meta[k]) and len(src_meta[k]) == len(old_meta[k])) if k == 'dataset_sources' else src_meta[k] == old_meta[k]
        assert same, f'input differs from kozykappa v36: {k}'   # dataset_sources: same 23 slugs, sanpier lists them in another order (kept verbatim)
    refs3 = meta['dataset_sources'] + meta['kernel_sources']
    assert set(refs3) == set(B.K) and len(refs3) == 24

    api_bytes = B.API.read_bytes(); api = json.loads(api_bytes)['results']
    api_src_bytes = API_SRC.read_bytes(); api_src = json.loads(api_src_bytes)['source_notebook']
    assert api_src['version'] == SRC_VERSION and api_src['api_source_sha256'] == SRC_SHA
    registry = {B.COMP: {'dependencies': [], 'evidence': 'Official host-provided data; competition-source exception in ASSET_PROVENANCE.md',
                         'nist_status': 'excluded_by_documented_lineage', 'track': 'B', 'owner': 'competition host (Enveda / Kaggle)',
                         'role': 'test/train spectra, sample_submission, metric contract', 'licence': 'competition data terms (Rules)',
                         'kaggle_source_id': 143318}}
    for ref in refs3:
        k, a = B.K[ref], api[ref]
        kind = 'kernel' if ref in meta['kernel_sources'] else 'dataset'
        ver = a['version'] if type(a.get('version')) is int else 'unverified'
        unp = k['weights_unpinned']
        registry[ref] = {
            'nist_status': 'owner_exception_sanpier', 'track': 'B', 'owner_exception': B.EXC, 'kind': kind, 'owner': ref.split('/')[0],
            'role': k['role'], 'licence': k['licence_stated'] + (f' [{B.NC_NOTE}]' if k['nc'] else ''), 'licence_nc': k['nc'],
            'licence_api': a.get('licence_api') if kind == 'dataset' else None,
            'kaggle_version': ver, 'kaggle_version_source': f"Kaggle API {'get_dataset' if kind == 'dataset' else 'get_kernel'} {a.get('queried_utc')}",
            'kaggle_last_updated': a.get('last_updated') or a.get('last_run_time'),
            'source_run_version': 'see dataSources in the pulled sanpier v2 notebook metadata (ID-to-slug mapping not established)',
            'weights_pinned': k['weights_pinned'], 'weights_unpinned': unp, 'data_unpinned': k.get('data_unpinned', []),
            'in_third_party_allowlist': ref in B.ALLOWLISTED,
            'dependencies': k['deps'],
            'evidence': (f"Input of {SRC_REF} v{SRC_VERSION} (pulled sha256 {SRC_SHA[:12]}...), identical to the inputs of "
                         f"{B.SRC_REF} v{B.SRC_VERSION}, decoded as data only (ANALYSIS_PUBLIC_TOP.md section 2). Current Kaggle version {ver}. "
                         + ('Weight files read without a hash assert: ' + '; '.join(unp) + '.' if unp else 'No unpinned weight files.')),
        }
    for ref, e in registry.items():
        assert all(d in registry for d in e['dependencies']), ref

    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    refs = refs3 + ['competition:' + c for c in meta['competition_sources']]
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, B.POLICY_BASE_BLOB, B.PATCH)
    AUDIT = tb_audit_writer.cell(LABEL, registry, refs, POLICY_SRC); assert nb['cells'][-1]['id'] == 'tb-audit-writer'; nb['cells'][-1]['source'] = AUDIT
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'source_registry.json').write_text(json.dumps(registry, indent=2, sort_keys=True) + '\n')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    pol = B.policy_checks(refs, registry)
    assert pol['proposal']['source_policy'] == 'passed', pol
    nbsha = sha((out / 'notebook.ipynb').read_bytes())
    manifest = {
        'builder': 'claude', 'candidate': LABEL, 'track': 'B', 'kernel_slug': SLUG, 'kernel_id': meta['id'],
        'notebook_sha256': nbsha, 'generated_notebook_sha256': nbsha,
        'source_notebook': {'ref': SRC_REF, 'version': SRC_VERSION, 'kernel_id_no': src_meta.get('id_no'), 'sha256': SRC_SHA,
                            'path': str(SRC_NB.relative_to(REPO)), 'tracked_in_git': False, 'public_lb': '0.531 (title; not API-verified)'},
        'diff_vs_tb_base_source': diff,
        'cells': {'source': ncell, 'built': len(nb['cells']), 'code_cells_identical': 40,
                  'added': ['tb-provenance (markdown, index 0)', 'tb-stage-receipts (code, second last)', 'tb-audit-writer (code, last)']},
        'provenance_cell_sha256': sha(PROVENANCE_MD), 'receipt_cell_sha256': sha(RECEIPT), 'audit_cell_sha256': sha(AUDIT),
        'embedded_policy_sha256': sha(POLICY_SRC),
        'external_code_cells': [{'index': i, 'id': c.get('id'), 'sha256': sha(src_of(c))} for i, c in enumerate(nb['cells'])
                                if c['cell_type'] == 'code' and not str(c.get('id', '')).startswith('tb-')],
        'trackb_cells': [{'index': i, 'id': c['id'], 'sha256': sha(src_of(c))} for i, c in enumerate(nb['cells']) if str(c.get('id', '')).startswith('tb-')],
        'inputs_identical_to_source': True, 'inputs_identical_to_tb_base': True,
        'enable_gpu': meta['enable_gpu'], 'enable_internet': meta['enable_internet'],
        'docker_image': meta['docker_image'], 'machine_shape': meta['machine_shape'],
        'source_run_data_sources_verbatim': orig['metadata'].get('kaggle', {}).get('dataSources'),
        'version_note': 'kernel-metadata attaches inputs by slug = current versions at push time; registry kaggle_version = current version on 2026-12-07',
        'api_evidence': {'inputs': {'path': str(B.API.relative_to(REPO)), 'sha256': sha(api_bytes)},
                         'source': {'path': str(API_SRC.relative_to(REPO)), 'sha256': sha(api_src_bytes)}},
        'registry_path': str((out / 'source_registry.json').relative_to(REPO)),
        'registry_sha256': sha((out / 'source_registry.json').read_bytes()),
        'expected_policy_registry_sha256': pol.get('proposal', {}).get('registry_sha256'),
        'source_policy': 'blocked: owner_exception_sanpier is not in the canonical source_policy.py (proposal source_policy_trackb.patch)',
        'source_policy_checks': pol,
        'prereg': 'PREREG_TRACKB.md addendum TB-531 (00:05 UTC 08-12): public 0.531 +-0.01; read paired with TB-base v2 (59513297)',
        'source_commit': git('rev-parse', 'HEAD').strip(), 'pushed': False, 'submitted': False,
    }
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'nb': nbsha, 'cells': [ncell, len(nb['cells'])], 'registry': manifest['registry_sha256'][:16],
                      'canonical': pol['canonical']['source_policy'], 'proposal': pol['proposal']['source_policy'],
                      'versions_verified': sum(type(registry[r]['kaggle_version']) is int for r in refs3), 'inputs': len(refs3)}))


if __name__ == '__main__':
    main()
