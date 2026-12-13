"""Build Finalist-1-Safe-L2PC from the submitted Finalist-1-Safe-L2Lead v1 notebook (Claude, 09-12-2026, cap-0385).

Changes (and nothing else):
  1. embedded casmi_final.py: l2pc_patch.PATCHES (L2_tims score as the PubChem prefilter, exact-once anchors);
  2. Stage 5 cell: locate the L2_tims bundle (tb_scorer.pt, the dataset Stage 8b already mounts) and pass
     --pubchem-l2-bundle to casmi_final;
  3. CFG candidate label and the title markdown.
Usage: python3 build_l2pc.py --base L2LEAD.ipynb --outdir DIR
Writes DIR/finalist-1-safe-l2pc.ipynb, DIR/kernel-metadata.json, DIR/build_manifest.json and prints the manifest.
"""
import argparse, ast, hashlib, json
from pathlib import Path
import l2pc_patch

LABEL, SLUG = 'Finalist-1-Safe-L2PC', 'finalist-1-safe-l2pc'
BASE_LABEL = 'Finalist-1-Safe-L2Lead'


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode('utf-8')).hexdigest()


def text(cell):
    return ''.join(cell['source']) if isinstance(cell['source'], list) else cell['source']


def set_text(cell, s):
    cell['source'] = s.splitlines(keepends=True)


def once(s, old, new, what):
    n = s.count(old)
    if n != 1:
        raise SystemExit(f'{what}: anchor found {n} times (need 1)')
    return s.replace(old, new)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--base', type=Path, required=True); ap.add_argument('--outdir', type=Path, required=True)
    a = ap.parse_args(); raw = a.base.read_bytes(); nb = json.loads(raw); C = nb['cells']
    # 1. embedded casmi_final.py
    i7 = [i for i, c in enumerate(C) if c['cell_type'] == 'code' and text(c).startswith('_BASE_MODULES = {')]
    assert len(i7) == 1; s7 = text(C[i7[0]]); mods = ast.literal_eval(ast.parse(s7).body[0].value)
    old_cf = mods['casmi_final.py']; new_cf = l2pc_patch.apply(old_cf); ast.parse(new_cf)
    set_text(C[i7[0]], once(s7, repr(old_cf), repr(new_cf), 'casmi_final literal'))
    # 2. Stage 5 arguments
    i11 = [i for i, c in enumerate(C) if c['cell_type'] == 'code' and text(c).startswith('import casmi_final\n')]
    assert len(i11) == 1; s11 = text(C[i11[0]])
    s11 = once(s11, '_cf_args = [\n',
               '_l2pc_hits = sorted(INPUT.rglob("tb_scorer.pt"))   # cap-0385: same L2_tims deploy bundle as Stage 8b\n'
               'if not _l2pc_hits:\n'
               '    raise RuntimeError("FAIL_FAST_L2PC: develuse/casmi26-tb-scorer-l2tims (tb_scorer.pt) not mounted!")\n'
               '_cf_args = [\n', 'stage5 head')
    s11 = once(s11, '    "--e5-dump", str(WORK / "e5_dump.parquet"),\n]',
               '    "--e5-dump", str(WORK / "e5_dump.parquet"),\n    "--pubchem-l2-bundle", str(_l2pc_hits[0].parent),\n]', 'stage5 args')
    s11 = once(s11, '"instrument_mass_anchor": "--instrument-mass-anchor" in _cf_args}',
               '"instrument_mass_anchor": "--instrument-mass-anchor" in _cf_args, "pubchem_l2_prefilter": "--pubchem-l2-bundle" in _cf_args}',
               'stage5 print')
    set_text(C[i11[0]], s11)
    # 3. label
    s1 = text(C[1]); set_text(C[1], once(s1, f"CFG = {{'candidate': '{BASE_LABEL}',", f"CFG = {{'candidate': '{LABEL}',", 'CFG label'))
    s0 = text(C[0]); set_text(C[0], s0.rstrip('\n') + f'\n\n**{LABEL}** = {BASE_LABEL} v1 + cap-0385 L2_tims PubChem prefilter (Claude, 09-12-2026).\n')
    a.outdir.mkdir(parents=True, exist_ok=True)
    out = a.outdir/f'{SLUG}.ipynb'; body = json.dumps(nb, indent=1, ensure_ascii=False) + '\n'; out.write_text(body, encoding='utf-8')
    md = json.loads((a.base.parent/'kernel-metadata.json').read_text())
    md.update(id=f'develuse/{SLUG}', title=LABEL, code_file=f'{SLUG}.ipynb')
    (a.outdir/'kernel-metadata.json').write_text(json.dumps(md, indent=2) + '\n')
    man = dict(builder='claude', candidate=LABEL, kernel=f'develuse/{SLUG}', notebook_sha256=sha(body.encode('utf-8')),
               policy_profile='SAFE_COMPLIANT', risk_tier='CONSERVATIVE_HOST_PERMITTED', enable_gpu=True,
               derived_from=dict(kernel='develuse/finalist-1-safe-l2lead', version=1, notebook_sha256_base=sha(raw)),
               casmi_final_sha256=dict(old=sha(old_cf), new=sha(new_cf)), patches=len(l2pc_patch.PATCHES),
               changes=['PubChem prefilter score = L2_tims (deploy tb_scorer.pt, fast fingerprint) instead of z(fp)+0.1 z(pop); '
                        'K2 300, 75 undocumented slots, 30k rule, +-10 ppm window unchanged',
                        'Stage 5 passes --pubchem-l2-bundle (dataset already mounted for Stage 8b)', 'CFG candidate label'],
               new_inputs=[], prereg='experiments/cap0385_l2pc_20261209/PREREG_L2PC.md')
    (a.outdir/'build_manifest.json').write_text(json.dumps(man, indent=1) + '\n'); print(json.dumps(man, indent=1))


if __name__ == '__main__':
    main()
