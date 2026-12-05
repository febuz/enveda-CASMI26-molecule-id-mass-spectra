"""Generate the Z5 analysis jobs (zcode, 26-11; AUDIT "Z5") from the Z4 analysis jobs: same embedded sources, same code path.

Edits, each asserted to occur once: the panel selector (t2u-panels -> t2p-panels), the kernel inputs (the T2u panel outputs
replaced by the Z5 panel outputs), the project folder, the title, and a rename of the output file. The analysis code itself
(analyze_t2_h2e.py, dump_t2_diag.py and their imports) is byte-identical to Z4; the builder checks that against the
committed Z4 notebooks.
Usage: python make_analysis_jobs.py
"""
from pathlib import Path
import ast, hashlib, json, re, sys

BASE = Path(__file__).parent; ROOT = BASE.parents[1]
Z4 = ROOT/'experiments/z4_t2_h2e_20261126/kaggle'
JOBS = {'casmi26-t2-on-h2e': ('casmi26-t2p-on-h2e', "z4_t2_h2e.json", "z5_t2p_h2e.json", 'CASMI26 Z5: T2 on or off on the production-faithful panels under PROD and H2e_ens_spec (zcode, pre-registered 26-11)'),
        'casmi26-t2-diag': ('casmi26-t2p-diag', "z4_diag_rows.parquet", "z5_diag_rows.parquet", 'CASMI26 Z5 diagnostics: per-candidate scores and ranks with and without T2 on the production-faithful panels (zcode)')}


def once(text, old, new):
    assert text.count(old) == 1, f'expected exactly one occurrence: {old[:70]!r}'
    return text.replace(old, new)


def main():
    for old_slug, (slug, old_out, new_out, title) in JOBS.items():
        nb = json.loads((Z4/old_slug/'notebook.ipynb').read_text())
        cells = [''.join(c['source']) if not isinstance(c['source'], str) else c['source'] for c in nb['cells']]
        assert len(cells) == 3 and cells[0].startswith('# ')
        setup, run = cells[1], cells[2]
        setup = once(setup, "'t2u-panels' in str(p)", "'t2p-panels' in str(p)")
        setup = once(setup, f"PROJECT=Path('/tmp/{old_slug}')", f"PROJECT=Path('/tmp/{slug}')")
        run = once(run, "indent=2))\n", f"indent=2))\n(OUT/{old_out!r}).rename(OUT/{new_out!r})\n")
        for s in (setup, run):
            ast.parse(s)
        nb['cells'] = [{'cell_type': 'markdown', 'metadata': {}, 'source': f'# {title}\n'.splitlines(True), 'id': hashlib.sha256(title.encode()).hexdigest()[:12]},
                       {**nb['cells'][1], 'source': setup.splitlines(True)}, {**nb['cells'][2], 'source': run.splitlines(True)}]
        meta = json.loads((Z4/old_slug/'kernel-metadata.json').read_text())
        assert meta['kernel_sources'][:2] == ['develuse/casmi26-t2u-panels-p0', 'develuse/casmi26-t2u-panels-p1'], meta['kernel_sources']
        meta['kernel_sources'] = ['develuse/casmi26-t2p-panels-p0', 'develuse/casmi26-t2p-panels-p1']+meta['kernel_sources'][2:]
        meta['id'] = 'develuse/'+slug; meta['title'] = slug.replace('-', ' ')
        folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
        (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
        (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
        print(slug, 'notebook sha256', hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(), '| sources', meta['kernel_sources'])


if __name__ == '__main__':
    sys.exit(main())
