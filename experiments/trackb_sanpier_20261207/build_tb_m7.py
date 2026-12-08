"""Build TB-M7: a parent Track B kernel plus the M7 virtual tier in its VT stage (Claude, 7-8 December 2026).

Registered in PREREG_TRACKB.md, addendum TB-M7 (22:41 UTC 07-12). Run this only after read 1 (and read 2, or its note)
has passed the gate registered there.

Single change. The VT stage (upstream V66AG cell 31, decoded sha256 VT_SHA) gets one config line after its VT_CFG literal:
    VT_CFG['EXTRA'] = [['m7_mass.npy', 'm7_lp.npy']]
The line uses the stage's own EXTRA hook. vt_core._tier loads m7_mass/off/smiles/pc.npy with the prefix 'm7_', and
m7_lp.npy as the prior (W_LP 0.25). Scoring, the per-query K cut, the neural re-rank and the insertion rule (kmax 1,
fill [3,8], notrestpos) are unchanged. M7 rows have no parent pool pid, so their parent-spectrum evidence is 0.
* The cell is stored as plain source: the decoded upstream body plus that one line, asserted by the builder. It keeps
  its cell id and is listed in external_code_cells as derived, as K17 is in TB-fix.
* The new input develuse/casmi26-m7-vt-tier-v1 needs an APPROVED source-registry entry (approved_by owner or codex).
  This builder never writes one; see m7_source_registry_entry.proposal.json.
Usage: python3 build_tb_m7.py --parent base|fix|531 --tier-manifest <vt_tier_v1/manifest.json> --registry-entry <approved entry json>
"""
import argparse, base64, hashlib, json, lzma, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
sys.path.insert(0, str(HERE)); import tb_audit_writer   # noqa: E402
PARENTS = {'base': ('casmi26-tb-base-kozykappa-repro', 'casmi26-tb-m7-vt', 'TB-M7-VT'),
           'fix': ('casmi26-tb-fix-extlib', 'casmi26-tb-fix-m7-vt', 'TB-fix-M7-VT'),
           # 08-12 (improvement plan priority 3): parent TB-531, whose VT cell (35) is byte-identical to TB-base's (34).
           # Building on it needs a PREREG amendment naming TB-531 as the TB-M7 parent.
           '531': ('casmi26-tb-531-sanpier-repro', 'casmi26-tb-531-m7-vt', 'TB-531-M7-VT')}
VT_SHA = 'f9adc25c470147c56e5c1e6a362e57f63f84762c91e8c6e24fb00672ba0314e2'   # upstream VT cell (V66AG cell 31), decoded body
DATASET = 'develuse/casmi26-m7-vt-tier-v1'
M7_LP = -7.6640625   # median of vt_lp_e1.npy (float16, 47,702,392 rows, sha256 3f25f53c...), node2 07-12 23:1x UTC
VT_LINE_PREFIX = "VT_CFG = {'BUDGET_S': 6000, "
INSERT = ("VT_CFG['EXTRA'] = [['m7_mass.npy', 'm7_lp.npy']]   # TB-M7 (Claude 07-12, PREREG_TRACKB addendum 22:41 UTC): "
          "M7 virtual tier via the EXTRA hook; constant prior = median vt_lp_e1 (-7.664)\n")
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)


def decoded(cell):
    m = re.search(r"_v66ag_body = _v66ag_lz\.decompress\(_v66ag_b64\.b85decode\('([^']*)'\)\)", src_of(cell))
    return lzma.decompress(base64.b85decode(m.group(1))).decode() if m else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--parent', choices=sorted(PARENTS), required=True)
    ap.add_argument('--tier-manifest', required=True); ap.add_argument('--registry-entry', required=True)
    a = ap.parse_args()
    pdir, slug, label = PARENTS[a.parent]; base = HERE / 'kaggle' / pdir
    tier = json.loads(Path(a.tier_manifest).read_text())
    assert tier.get('prefix') == 'm7_' and abs(float(tier['lp_const']) - M7_LP) < 1e-6 and tier['rows_in_tier'] > 0, 'tier manifest mismatch'
    assert set(tier['files']) >= {'m7_mass.npy', 'm7_off.npy', 'm7_smiles.npy', 'm7_lp.npy'}, tier['files'].keys()
    entry = json.loads(Path(a.registry_entry).read_text())
    assert entry.get('approved_by') in ('owner', 'codex'), 'registry entry not approved by owner or codex'
    assert entry.get('nist_status') == 'excluded_by_documented_lineage' and entry.get('evidence'), 'registry entry incomplete'

    pman = json.loads((base / 'build_manifest.json').read_text()); raw = (base / 'notebook.ipynb').read_bytes()
    assert sha(raw) == pman['notebook_sha256'], 'parent notebook changed since its build'
    nb = json.loads(raw); cells = nb['cells']; parent_src = [src_of(c) for c in cells]
    vt = [i for i, c in enumerate(cells) if '_v66ag_b64.b85decode(' in src_of(c) and sha(decoded(c)) == VT_SHA]
    assert len(vt) == 1, vt
    body = decoded(cells[vt[0]]); lines = body.split('\n')
    at = [i for i, l in enumerate(lines) if l.startswith(VT_LINE_PREFIX)]
    assert len(at) == 1 and "if cfg.get('EXTRA'):" in body and "VT_CFG['EXTRA']" not in body, at
    new_body = '\n'.join(lines[:at[0] + 1]) + '\n' + INSERT + '\n'.join(lines[at[0] + 1:])
    assert new_body.replace(INSERT, '') == body
    vt_src = ('# Upstream V66AG VT cell (upstream cell 31), stored as plain source for TB-M7 (Claude 07-12): the decoded upstream body\n'
              f'# (sha256 {VT_SHA}) plus one VT_CFG line marked "TB-M7".\n' + new_body)
    compile(vt_src, 'vt', 'exec')   # syntax only; never executed here
    cells[vt[0]] = dict(cells[vt[0]], source=vt_src)
    aud = [i for i, c in enumerate(cells) if c.get('id') == 'tb-audit-writer']; assert aud == [len(cells) - 1], aud
    md = cells[0]; assert md.get('id') == 'tb-provenance'
    md['source'] = src_of(md) + ('\n\n**TB-M7 (M7 virtual tier):** the VT stage gains one EXTRA tier, M7 (rule-based natural-product tailoring '
                                 f'products not in PubChem and not seeds; dataset {DATASET}), with a constant prior equal to the median vt0 '
                                 'prior. Nothing else changes. Built by build_tb_m7.py.\n')
    rest = [src_of(c) for i, c in enumerate(cells) if i not in (0, vt[0], aud[0])]
    assert rest == [s for i, s in enumerate(parent_src) if i not in (0, vt[0], aud[0])], 'unexpected change outside the VT cell'

    meta = json.loads((base / 'kernel-metadata.json').read_text())
    assert DATASET not in meta['dataset_sources']
    meta.update(id=f'develuse/{slug}', title='CASMI26 ' + label.replace('-', ' '), is_private=True)
    meta['dataset_sources'] = meta['dataset_sources'] + [DATASET]
    reg = json.loads((base / 'source_registry.json').read_text()); reg[DATASET] = {k: v for k, v in entry.items() if k != 'approved_by'} | {'approved_by': entry['approved_by']}
    out = HERE / 'kaggle' / slug; out.mkdir(parents=True, exist_ok=True)
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, 'b5a212bcb8dfdd058056bf34f52bd619f770041b', HERE / 'source_policy_trackb.patch')
    AUDIT = tb_audit_writer.cell(label, reg, refs, POLICY_SRC); cells[-1]['source'] = AUDIT
    pol_mod = {}; exec(compile(POLICY_SRC, 'policy', 'exec'), pol_mod); pol_rep = pol_mod['validate_sources'](refs, reg)
    assert pol_rep['source_policy'] == 'passed', pol_rep
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out / 'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    nbsha = sha((out / 'notebook.ipynb').read_bytes())
    manifest = {
        'builder': 'claude', 'candidate': label, 'track': 'B', 'kernel_slug': slug, 'kernel_id': meta['id'],
        'notebook_sha256': nbsha, 'base_notebook_sha256': pman['notebook_sha256'], 'base_kernel': pman['kernel_id'],
        'single_change': "VT stage: VT_CFG['EXTRA'] = [['m7_mass.npy', 'm7_lp.npy']] (M7 virtual tier, constant prior median vt_lp_e1)",
        'vt': {'index': vt[0], 'upstream_sha256': VT_SHA, 'stored': 'plain', 'plain_body_sha256': sha(new_body), 'inserted': INSERT},
        'm7_tier': {'dataset': DATASET, 'manifest_sha256': sha(Path(a.tier_manifest).read_bytes()), 'rows': tier['rows_in_tier'],
                    'files': tier['files'], 'lp_const': M7_LP},
        'audit_cell_sha256': sha(AUDIT), 'embedded_policy_sha256': sha(POLICY_SRC),
        'external_code_cells': [{'index': i, 'id': c.get('id'), 'sha256': sha(src_of(c)), **({'derived': 'VT upstream body + TB-M7 line'} if i == vt[0] else {})}
                                for i, c in enumerate(cells) if c['cell_type'] == 'code' and not str(c.get('id', '')).startswith('tb-')],
        'trackb_cells': [{'index': i, 'id': c['id'], 'sha256': sha(src_of(c))} for i, c in enumerate(cells) if str(c.get('id', '')).startswith('tb-')],
        'source_policy_report': {k: pol_rep[k] for k in ('source_policy', 'registry_sha256')},
        'registry_sha256': sha((out / 'source_registry.json').read_bytes()),
        'prereg': 'PREREG_TRACKB.md addendum TB-M7 (22:41 UTC 07-12): read against the parent, +-0.005',
        'source_commit': git('rev-parse', 'HEAD').strip(), 'pushed': False, 'submitted': False,
    }
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'nb': nbsha, 'vt_index': vt[0], 'cells': len(cells), 'kernel': meta['id']}))


if __name__ == '__main__':
    main()
