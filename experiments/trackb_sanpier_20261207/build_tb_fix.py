"""Build a Track B "fix" kernel: the base reproduction plus correctness fixes only (Claude, 7 December 2026).

Registered in PREREG_TRACKB.md, addendum "0.60 route" (13:59 UTC): one kernel, read as a bundle against base, decision
rule +-0.005. No weight, threshold or scorer change.

Fix 1 (this build): ExtLib (K17, upstream V66AG code cell, decoded sha256 K17_SHA) has no entry for two of the ten test
adducts, in the competition spelling:
    [M-2H2O+H]+   delta = 1.007276 - 2*18.010565 = -35.013854
    [M-H2O-H]-    delta = -1.007276 - 18.010565  = -19.017841
Both fell back to +-1.007276. The neutral mass of such a query was then about M-36.02 or M-18.01:
  * same-compound library hits failed the MAX_PPM mass check (rejected);
  * a reference whose precursor m/z matches but whose compound is lighter could pass the mass check and be put at rank 1
    when cos >= TAU and lib_max < LIB_TAU.
The same table converts reference neutral masses, so the fix applies to both sides. The existing entry
'[M-H2O+H]+': -17.003289 (= 1.007276 - 18.010565) fixes the convention.

Fix 2 (key-space joins in K13/e160/E180X/UNIQ/NPX) is added here only if the registered hit-rate check shows a gap
>= 2 percentage points; until then this kernel carries fix 1 only.

What changes against develuse/casmi26-tb-base-kozykappa-repro (everything else byte-identical, same 23 public inputs):
  * K17 is stored as PLAIN source: decoded upstream body + the two inserted dict lines, asserted by the builder.
  * kernel-metadata id/title; audit-writer label. Registry unchanged (no new input).
Usage: python3 build_tb_fix.py   (writes kaggle/casmi26-tb-fix-extlib/)
"""
import base64, hashlib, json, lzma, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
sys.path.insert(0, str(HERE)); import tb_audit_writer   # noqa: E402
BASE = HERE / 'kaggle' / 'casmi26-tb-base-kozykappa-repro'
K17_SHA = 'eb700fe62d7b8021ec17f3de023d2a285cb231d9ec22976c01377fb635c110e2'   # upstream ExtLib cell (K17), decoded body
ANCHOR = "      '[M-H2O+H]+': -17.003289,\n"
H, H2O = 1.007276, 18.010565
NEW = {'[M-2H2O+H]+': H - 2 * H2O, '[M-H2O-H]-': -H - H2O}
INSERT = ''.join(f"      '{a}': {d:.6f},   # Track B fix (Claude 07-12): competition spelling; was the +-proton fallback\n" for a, d in NEW.items())
TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
SLUG, LABEL = 'casmi26-tb-fix-extlib', 'TB-fix-extlib'
TITLE = 'CASMI26 TB Fix ExtLib'
PREREG = 'PREREG_TRACKB.md addendum 0.60 route (13:59 UTC 07-12): TB-fix read as a bundle against base, +-0.005'
PARENTS = {   # --parent (added 08-12 00:09 UTC, amendment "TB-fix parent"); 'base' is the default and rebuilds TB-fix unchanged
    'base': (BASE, SLUG, LABEL, TITLE, PREREG),
    '531': (HERE / 'kaggle' / 'casmi26-tb-531-sanpier-repro', 'casmi26-tb-531-fix-extlib', 'TB-531-fix-extlib', 'CASMI26 TB 531 Fix ExtLib',
            'PREREG_TRACKB.md amendment TB-fix parent (00:09 UTC 08-12): TB-531-fix read against TB-531, +-0.005'),
}
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)


def decoded(cell):
    m = re.search(r"_v66ag_body = _v66ag_lz\.decompress\(_v66ag_b64\.b85decode\('([^']*)'\)\)", src_of(cell))
    return lzma.decompress(base64.b85decode(m.group(1))).decode() if m else ''


def adduct_table(body):   # the ADDUCT_DELTA literal, parsed as data
    m = re.search(r"ADDUCT_DELTA = (\{.*?\n  \})", body, re.S); assert m
    import ast
    return ast.literal_eval(m.group(1))


def main():
    global BASE, SLUG, LABEL, TITLE, PREREG
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('--parent', choices=sorted(PARENTS), default='base')
    BASE, SLUG, LABEL, TITLE, PREREG = PARENTS[ap.parse_args().parent]
    assert abs(NEW['[M-2H2O+H]+'] - (-35.013854)) < 1e-9 and abs(NEW['[M-H2O-H]-'] - (-19.017841)) < 1e-9
    bman = json.loads((BASE / 'build_manifest.json').read_text()); raw = (BASE / 'notebook.ipynb').read_bytes()
    assert sha(raw) == bman['notebook_sha256'], 'base notebook changed since its build'
    nb = json.loads(raw); cells = nb['cells']; base_cells = [src_of(c) for c in cells]
    k17 = [i for i, c in enumerate(cells) if '_v66ag_b64.b85decode(' in src_of(c) and sha(decoded(c)) == K17_SHA]
    assert len(k17) == 1, k17
    body = decoded(cells[k17[0]]); assert body.count(ANCHOR) == 1 and body.count('ADDUCT_DELTA = {') == 1
    old = adduct_table(body); assert all(a not in old for a in NEW)
    assert abs(old['[M-H2O+H]+'] - (H - H2O)) < 1e-6 and abs(old['[M+H]+'] - H) < 1e-9, 'delta convention changed'
    new_body = body.replace(ANCHOR, ANCHOR + INSERT); assert new_body.replace(INSERT, '') == body
    new = adduct_table(new_body); missing = [a for a in TEST_ADDUCTS if a not in new]
    assert not missing, ('test adducts still on the fallback', missing)
    k17_src = ('# Upstream V66AG ExtLib cell (K17), stored as plain source for Track B fix (Claude 07-12): the decoded upstream body\n'
               f'# (sha256 {K17_SHA}) plus two ADDUCT_DELTA entries marked "Track B fix".\n' + new_body)
    compile(k17_src, 'k17', 'exec')   # syntax only; never executed here
    cells[k17[0]] = dict(cells[k17[0]], source=k17_src)
    aud = [i for i, c in enumerate(cells) if c.get('id') == 'tb-audit-writer']; assert aud == [len(cells) - 1], aud
    rest = [src_of(c) for i, c in enumerate(cells) if i not in (k17[0], aud[0])]
    assert rest == [s for i, s in enumerate(base_cells) if i not in (k17[0], aud[0])], 'unexpected change outside K17'
    md = cells[0]; assert md.get('id') == 'tb-provenance'
    md['source'] = src_of(md) + ('\n\n**Track B fix (ExtLib adducts):** the ExtLib stage (K17) gains the neutral-mass deltas for [M-2H2O+H]+ '
                                 '(-35.013854) and [M-H2O-H]- (-19.017841), which fell back to +-proton. Nothing else changes. Built by build_tb_fix.py.\n')
    assert md.get('id') == 'tb-provenance' and base_cells[0] != src_of(md)
    rest_md = [src_of(c) for i, c in enumerate(cells) if i not in (0, k17[0], aud[0])]
    assert rest_md == [s for i, s in enumerate(base_cells) if i not in (0, k17[0], aud[0])]

    meta = json.loads((BASE / 'kernel-metadata.json').read_text())
    meta.update(id=f'develuse/{SLUG}', title=TITLE, is_private=True)
    reg = json.loads((BASE / 'source_registry.json').read_text())
    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:' + c for c in meta['competition_sources']]
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, 'b5a212bcb8dfdd058056bf34f52bd619f770041b', HERE / 'source_policy_trackb.patch')
    AUDIT = tb_audit_writer.cell(LABEL, reg, refs, POLICY_SRC); cells[-1]['source'] = AUDIT
    pol_mod = {}; exec(compile(POLICY_SRC, 'policy', 'exec'), pol_mod); pol_rep = pol_mod['validate_sources'](refs, reg)
    assert pol_rep['source_policy'] == 'passed', pol_rep
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (out / 'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    nbsha = sha((out / 'notebook.ipynb').read_bytes())
    manifest = {
        'builder': 'claude', 'candidate': LABEL, 'track': 'B', 'kernel_slug': SLUG, 'kernel_id': meta['id'],
        'notebook_sha256': nbsha, 'base_notebook_sha256': bman['notebook_sha256'], 'base_kernel': bman['kernel_id'],
        'single_change': 'ExtLib ADDUCT_DELTA: add [M-2H2O+H]+ and [M-H2O-H]- (were the +-proton fallback)',
        'k17': {'index': k17[0], 'upstream_sha256': K17_SHA, 'stored': 'plain', 'plain_body_sha256': sha(new_body), 'inserted': INSERT,
                'deltas': NEW, 'test_adducts_covered': TEST_ADDUCTS},
        'audit_cell_sha256': sha(AUDIT), 'embedded_policy_sha256': sha(POLICY_SRC),
        # required by submit_own --profile trackb (trackb_cells_manifest_bound); missing in the first TB-fix manifest (Claude 07-12 23:2x)
        'external_code_cells': [{'index': i, 'id': c.get('id'), 'sha256': sha(src_of(c)), **({'derived': 'K17 upstream body + Track B adduct lines'} if i == k17[0] else {})}
                                for i, c in enumerate(cells) if c['cell_type'] == 'code' and not str(c.get('id', '')).startswith('tb-')],
        'trackb_cells': [{'index': i, 'id': c['id'], 'sha256': sha(src_of(c))} for i, c in enumerate(cells) if str(c.get('id', '')).startswith('tb-')],
        'source_policy_report': {k: pol_rep[k] for k in ('source_policy', 'registry_sha256')},
        'registry_sha256': sha((out / 'source_registry.json').read_bytes()),
        'prereg': PREREG,
        'source_commit': git('rev-parse', 'HEAD').strip(), 'pushed': False, 'submitted': False,
    }
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'nb': nbsha, 'k17_index': k17[0], 'cells': len(cells), 'deltas': NEW}))


if __name__ == '__main__':
    main()
