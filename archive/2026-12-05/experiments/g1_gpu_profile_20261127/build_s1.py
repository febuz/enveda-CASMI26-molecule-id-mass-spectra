"""S1: speed patches that must leave the output unchanged, measured on the G1 subset (Claude, 27-11; owner: "ga verder").

G1 found two costs in the main process. The patches target them without changing the output by construction; parity
against the G1 CPU arm checks this.
  pc_window: 15 whole-shard reads of 4-19 M-row PubChem shards, about 17 s each, about 257 s of 1,354 s. The LRU kept 2
             shards, but each read only sliced out a +-10 ppm window.
             S1a uses polars predicate pushdown (scan_parquet + filter mono_mass in [mass-tol, mass+tol]). The shards
             are sorted by mono_mass, so this gives the rows of the old searchsorted slice (left at mass-tol, right at
             mass+tol), in the same order. The loop over 50-Da shards and its file-exists rule are unchanged.
  official_key: 30,795 calls from SafeEngine.candidates, serially in the main process (about 420 s own time). The
             patch keeps the recompute guard and the same function. S1b computes the keys of a candidate window in the
             existing spawn pool when the window has at least 256 new raw SMILES, caches them in a dict, and computes
             smaller windows inline as before. This is a measured experiment: the pool is already busy with
             fragment jobs, so it may only shift time into pool wait.
Arms (CPU, both from the G1 CPU notebook 437e2991, same 40 molecules, same cProfile wrapper):
  casmi26-s1a-pushdown-cpu         pc_window pushdown
  casmi26-s1b-pushdown-poolkey-cpu pc_window pushdown + pooled official_key
Gates: the submission.csv sha256 equals the G1 CPU output, and analyze_g1-style parity is 40/40 exact rows. The run
reports wall time against G1 CPU (1,354 s under the same profiler) and the stage shares. After the run, the notebook
logs the row-group count and mono_mass statistics of every PubChem shard (the precondition for pushdown).
Usage: python build_s1.py"""
from __future__ import annotations
import ast, hashlib, json
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE/'kaggle/casmi26-g1-profile-cpu'
raw = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('437e2991'), 'G1 CPU source changed'

OLD_PCW = """    def pc_window(mass):
        tol = max(.003, abs(mass)*a.pubchem_ppm*1e-6); out = []
        for lo in sorted({int((mass-tol)//50*50), int((mass+tol)//50*50)}):
            if lo not in PCL:
                f = a.pubchem_layer/f'pubchem_own_{lo:04d}.parquet'
                if not f.exists():
                    continue
                if len(PCL) >= 2:
                    PCL.pop(next(iter(PCL)))
                PCL[lo] = pl.read_parquet(f, columns=['smiles', 'mono_mass', 'pop'])
            fr = PCL[lo]; mm = fr['mono_mass'].to_numpy(); i0, i1 = int(np.searchsorted(mm, mass-tol)), int(np.searchsorted(mm, mass+tol, side='right'))
            out.append(fr.slice(i0, i1-i0))
        return pl.concat(out) if out else None
"""
NEW_PCW = """    def pc_window(mass):   # S1a (27-11): predicate pushdown on the mono_mass-sorted shard = the rows of the old searchsorted slice, same order
        tol = max(.003, abs(mass)*a.pubchem_ppm*1e-6); out = []
        for lo in sorted({int((mass-tol)//50*50), int((mass+tol)//50*50)}):
            f = a.pubchem_layer/f'pubchem_own_{lo:04d}.parquet'
            if not f.exists():
                continue
            out.append(pl.scan_parquet(f).select(['smiles', 'mono_mass', 'pop'])
                       .filter((pl.col('mono_mass') >= mass-tol) & (pl.col('mono_mass') <= mass+tol)).collect())
        return pl.concat(out) if out else None
"""
OLD_SAFE = "        records=super().candidates(catalogue,mass,ppm);valid=[];seen=set()\n        for r in records:\n            raw=r['output_smiles'];actual=official_key(raw)\n"
NEW_SAFE = ("        records=super().candidates(catalogue,mass,ppm);valid=[];seen=set()\n"
            "        todo=[s for s in dict.fromkeys(r['output_smiles'] for r in records) if s not in OFFICIAL_KEYS]\n"
            "        if len(todo)>=256:   # S1b (27-11): the same official_key in the existing spawn pool; small windows stay inline\n"
            "            chunks=[todo[i:i+128] for i in range(0,len(todo),128)]\n"
            "            for chunk,vals in zip(chunks,self.pool.map(official_key_chunk,chunks)):\n"
            "                OFFICIAL_KEYS.update(zip(chunk,vals))\n"
            "        for r in records:\n"
            "            raw=r['output_smiles'];actual=OFFICIAL_KEYS[raw] if raw in OFFICIAL_KEYS else official_key(raw)\n")
OLD_IMP = "from polars_catalogue_inference import FrozenEngine,official_key,load_structure_cache,digest\n"
NEW_IMP = "from polars_catalogue_inference import FrozenEngine,official_key,official_key_chunk,load_structure_cache,digest\nOFFICIAL_KEYS={}\n"
OLD_CHUNK = "def identity_chunk(strings):\n    return [identity(s) for s in strings]\n"
NEW_CHUNK = OLD_CHUNK + "\n\ndef official_key_chunk(strings):   # S1b (27-11): pool wrapper, same function\n    return [official_key(s) for s in strings]\n"

POST = '''
# S1 (Claude, 27-11): precondition for pushdown - row groups and mono_mass statistics of every PubChem shard
try:
    import pyarrow.parquet as _pq
    _rg = {}
    for _f in sorted(Path(PCLD[0]).glob('pubchem_own_*.parquet')):
        _md = _pq.ParquetFile(_f).metadata; _ci = _md.schema.names.index('mono_mass')
        _st = [_md.row_group(i).column(_ci).statistics for i in range(_md.num_row_groups)]
        _rg[_f.name] = {'rows': _md.num_rows, 'row_groups': _md.num_row_groups, 'mono_mass_stats': all(s is not None and s.has_min_max for s in _st)}
    (WORK/'s1_parquet_rowgroups.json').write_text(json.dumps(_rg, indent=1)); print('s1_rowgroups', json.dumps({k: v['row_groups'] for k, v in _rg.items()}))
except Exception as _e:
    print('s1_rowgroups_error', str(_e)[:300])
'''


def once(s, old, new, what):
    assert s.count(old) == 1, f'{what}: expected one match, found {s.count(old)}'
    return s.replace(old, new, 1)


def embedded(lines, fn):
    pre = f"(PROJECT/'{fn}').write_text("; ix = [i for i, l in enumerate(lines) if l.startswith(pre)]; assert len(ix) == 1, fn
    return ix[0], ast.literal_eval(lines[ix[0]][len(pre):].rstrip().removesuffix(')'))


ARMS = {'casmi26-s1a-pushdown-cpu': False, 'casmi26-s1b-pushdown-poolkey-cpu': True}


def patch_sources(nb, poolkey, base_cell1):
    """Apply S1a (and S1b if poolkey) to the embedded sources of cell 1; returns {file: new text}."""
    lines = ''.join(nb['cells'][1]['source']).splitlines(True); new_sha = {}
    i, drv = embedded(lines, 'casmi_final.py'); drv = once(drv, OLD_PCW, NEW_PCW, 'pc_window')
    assert 'PCL[' not in drv.replace('PCL = {}', '')
    lines[i] = f"(PROJECT/'casmi_final.py').write_text({drv!r})\n"; new_sha['casmi_final.py'] = drv
    if poolkey:
        i, csi = embedded(lines, 'competition_safe_inference.py')
        csi = once(once(csi, OLD_IMP, NEW_IMP, 'import'), OLD_SAFE, NEW_SAFE, 'SafeEngine.candidates')
        lines[i] = f"(PROJECT/'competition_safe_inference.py').write_text({csi!r})\n"; new_sha['competition_safe_inference.py'] = csi
        i, pci = embedded(lines, 'polars_catalogue_inference.py'); pci = once(pci, OLD_CHUNK, NEW_CHUNK, 'official_key_chunk')
        lines[i] = f"(PROJECT/'polars_catalogue_inference.py').write_text({pci!r})\n"; new_sha['polars_catalogue_inference.py'] = pci
    nb['cells'][1]['source'] = lines
    for fn, text in new_sha.items():
        compile(text, fn, 'exec')
    c5 = ''.join(nb['cells'][5]['source'])
    for fn, text in new_sha.items():   # keep the in-run source manifest truthful
        _, old_text = embedded(base_cell1.splitlines(True), fn)
        c5 = once(c5, hashlib.sha256(old_text.encode()).hexdigest(), hashlib.sha256(text.encode()).hexdigest(), f'manifest {fn}')
    nb['cells'][5]['source'] = c5.splitlines(True)
    return new_sha


for slug, poolkey in (ARMS.items() if __name__ == '__main__' else ()):
    nb = json.loads(raw); meta = json.loads((SRC/'kernel-metadata.json').read_text())
    new_sha = patch_sources(nb, poolkey, ''.join(json.loads(raw)['cells'][1]['source']))
    nb['cells'][5]['source'] = (''.join(nb['cells'][5]['source']).rstrip('\n') + '\n' + POST).splitlines(True)
    note = ('\n\n**S1 speed arm (Claude, 27-11; measurement only, never submitted).** ' +
            ('pc_window predicate pushdown + official_key computed in the existing pool.' if poolkey else 'pc_window predicate pushdown.') +
            ' Output must equal the G1 CPU arm byte for byte.\n')
    nb['cells'][0]['source'] = (''.join(nb['cells'][0]['source']).rstrip('\n') + note).splitlines(True)
    for k, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code' and k != 1:
            compile(''.join(c['source']), f'cell{k}', 'exec')
    meta.update(id=f'develuse/{slug}', title=slug.replace('-', ' '), enable_gpu=False)
    out = BASE/'kaggle'/slug; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False)); (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    print(slug, hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest()[:16],
          {fn: hashlib.sha256(t.encode()).hexdigest()[:8] for fn, t in new_sha.items()})
