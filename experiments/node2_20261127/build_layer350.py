"""L350: candidate layer toward 350 M structures with 1-bit fingerprints (Claude, 27-11; owner: "ga voor 350 miljoen", quants =
bit-packed fingerprints). node2, system Python (no venv), CPU only. MEASUREMENT build: NP DEV identities are held out, so the
regeneration rate is honest. A production build (no hold-out) follows only if the DEV screen passes (AUDIT pre-registration).

Subcommands (run in order; each is restartable per output file):
  pubchem  RDKit canonical SMILES + fp512 for the own PubChem layer (102.8 M rows). Same Morgan as the driver (r=2, 4096 bits,
           no chirality), folded i % 512. RDKit's Morgan bit is hash % fpSize and 4096 % 512 == 0, so this fold equals fpSize=512 exactly.
  gen1     Parents = COCONUT catalogue + quantized NP library (LOTUS/NPAtlas/COCONUT). Hold-out = t9_np_dev_keys.json plus every row
           with the same stereo-free canonical SMILES (twin closure). Step 1 = all 43 tailoring transforms of t2_regen.RX,
           up to --sites1 sites each, with the clean-transform mass check.
  gen2     Step 2 = the 43 transforms on the unique step-1 products (minus parents), up to --sites2 sites, mass < --max-mass.
  gen3     Step 3 = the same on the unique step-2 products (minus parents and step-1 products), up to --sites3 sites (owner target 350 M).
  dedup    Per 50-Da bin: unique canonical SMILES over both steps, minus parents and minus PubChem (RDKit canonical);
           mass-sorted shards with fp512.
  report   Counts, regeneration rate after step 1 and within 2 steps (canonical SMILES of the held-out identities), hits by
           transform, candidates per +-10 ppm window at the truth masses (generated, PubChem, total).
Usage: nice -n 10 python3 build_layer350.py <sub> --root /mnt/pmem0/casmi26 [--workers 72]"""
from __future__ import annotations
import argparse, glob, json, os, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import t2_regen as T   # RX, NAMES, _init, apply (the 43 transforms; mass-checked)
assert 'pandas' not in sys.modules
T0 = time.monotonic()
_HOLD = frozenset()


def log(**k):
    print(json.dumps({'t': round(time.monotonic()-T0), **k}), flush=True)


def _winit(hold=frozenset()):
    global _HOLD, _GEN
    T._init(); _HOLD = hold
    from rdkit import RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    _GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)


def fp512(m):
    on = np.fromiter(_GEN.GetFingerprint(m).GetOnBits(), dtype=np.int64)
    b = np.zeros(512, np.uint8); b[on % 512] = 1
    return np.packbits(b).tobytes(), int(b.sum())


def canon_fp(smiles):
    from rdkit import Chem
    out = []
    for s in smiles:
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            out.append((None, None, 0)); continue
        Chem.RemoveStereochemistry(m)
        f, c = fp512(m); out.append((Chem.MolToSmiles(m, isomericSmiles=False), f, c))
    return out


def cmd_pubchem(a):
    src = sorted(glob.glob(str(a.root/'data/pubchem_own/**/pubchem_own_*.parquet'), recursive=True)); out = a.root/'runs/L350/pubchem_q'; out.mkdir(parents=True, exist_ok=True)
    with Pool(a.workers, initializer=_winit) as pool:
        for f in src:
            dst = out/Path(f).name.replace('pubchem_own_', 'pubchem_q_')
            if dst.exists():
                continue
            d = pl.read_parquet(f, columns=['smiles', 'mono_mass', 'pop']); sm = d['smiles'].to_list()
            res = [x for part in pool.imap(canon_fp, [sm[i:i+20000] for i in range(0, len(sm), 20000)]) for x in part]
            d = d.with_columns(pl.Series('smiles_rd', [r[0] for r in res], pl.String), pl.Series('fp512', [r[1] for r in res], pl.Binary),
                               pl.Series('fp_pc', [r[2] for r in res], pl.UInt16))
            d.write_parquet(dst.with_suffix('.tmp'), compression='zstd', row_group_size=100_000); dst.with_suffix('.tmp').rename(dst)
            log(stage='pubchem', file=dst.name, rows=d.height, bad=int(d['smiles_rd'].null_count()))


def _expand(job):
    """job = (step, sites, max_mass, [(parent_id, smiles)]) -> rows (smiles, mass, parent, rxn, step, fp512, fp_pc) + held-out hits."""
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    step, sites, max_mass, chunk = job; rows = []; hits = []
    for pid, smi in chunk:
        for s, n in T.apply(smi, T.NAMES, max_sites=sites):
            m = Chem.MolFromSmiles(s)
            if m is None:
                continue
            s = Chem.MolToSmiles(m, isomericSmiles=False)   # re-canonicalised from a parsed mol, the same form as canon_fp (hold-out, parents, PubChem)
            mw = ExactMolWt(m)
            if mw > max_mass or m.GetNumHeavyAtoms() > 120:
                continue
            if s in _HOLD:
                hits.append((s, pid, n, step))
            f, c = fp512(m); rows.append((s, mw, pid, n, step, f, c))
    return rows, hits


def _run_expand(a, parents, step, sites, out):
    out.mkdir(parents=True, exist_ok=True); hold = frozenset(json.loads((a.root/'runs/L350/holdout_canon.json').read_text()))
    jobs = [(step, sites, a.max_mass, parents[i:i+a.chunk]) for i in range(0, len(parents), a.chunk)]; hits = []; n = 0
    schema = {'smiles': pl.String, 'mass': pl.Float64, 'parent': pl.Int64, 'rxn': pl.String, 'step': pl.Int8, 'fp512': pl.Binary, 'fp_pc': pl.UInt16}
    with Pool(a.workers, initializer=_winit, initargs=(hold,)) as pool:
        for k, (rows, h) in enumerate(pool.imap_unordered(_expand, jobs)):
            hits += h
            if rows:
                pl.DataFrame(rows, schema=schema, orient='row').sort('mass').write_parquet(out/f'part_{k:06d}.parquet', compression='zstd', row_group_size=20_000)
                n += len(rows)
            if k % 50 == 0:
                log(stage=f'gen{step}', chunks_done=k+1, of=len(jobs), rows=n, hits=len(hits))
    (out/'hits.json').write_text(json.dumps(hits)); log(stage=f'gen{step}_done', rows=n, hits=len(hits), held_out_regenerated=len({x[0] for x in hits}))


def cmd_gen1(a):
    R = a.root/'runs'/a.tag; R.mkdir(parents=True, exist_ok=True)
    cat = pl.read_parquet(a.root/'data/ensemble_assets/coconut_catalog.parquet', columns=['smiles', 'raw_key']).with_columns(pl.lit('coconut_catalog').alias('src'))
    q = pl.read_parquet(next(a.root.glob('data/quantized_np/**/meta.parquet')), columns=['smiles', 'ik14']).rename({'ik14': 'raw_key'}).with_columns(pl.lit('quantized_np').alias('src'))
    cat = pl.concat([cat, q]).drop_nulls('smiles').unique('smiles', maintain_order=True); sm = cat['smiles'].to_list(); rk = cat['raw_key'].to_list()
    with Pool(a.workers, initializer=_winit) as pool:
        can = [x[0] for part in pool.imap(canon_fp, [sm[i:i+5000] for i in range(0, len(sm), 5000)]) for x in part]
    hk = set(json.loads(a.holdout_keys.read_text()))
    hold_c = {c for c, k in zip(can, rk) if c and k in hk}   # twin closure: every source row with the same stereo-free canonical SMILES
    keys_present = {k for c, k in zip(can, rk) if c and k in hk}
    parents = sorted({c for c in can if c and c not in hold_c})
    (R/'holdout_canon.json').write_text(json.dumps(sorted(hold_c))); (R/'parents_canon.json').write_text(json.dumps(parents))
    meta = {'parent_rows': len(sm), 'parents_unique_canon': len(parents), 'holdout_keys_given': len(hk), 'holdout_keys_present': len(keys_present),
            'holdout_canon': len(hold_c), 'sources': {s: int(n) for s, n in cat.group_by('src').len().iter_rows()}}
    (R/'gen1_meta.json').write_text(json.dumps(meta, indent=1)); log(stage='parents', **meta)
    _run_expand(a, list(enumerate(parents)), 1, a.sites1, R/'gen1')


def cmd_genN(a, step):
    """Step k on the unique step-(k-1) products, minus the parents and minus every earlier step's products."""
    R = a.root/'runs'/a.tag; known = pl.DataFrame({'smiles': json.loads((R/'parents_canon.json').read_text())})
    p = pl.scan_parquet(str(R/f'gen{step-1}/part_*.parquet')).select('smiles').unique()
    for s_ in range(1, step-1):
        p = p.join(pl.scan_parquet(str(R/f'gen{s_}/part_*.parquet')).select('smiles').unique(), on='smiles', how='anti')
    par = sorted(p.join(known.lazy(), on='smiles', how='anti').collect()['smiles'].to_list()); log(stage=f'gen{step}_parents', n=len(par))
    _run_expand(a, list(enumerate(par)), step, {2: a.sites2, 3: a.sites3}[step], R/f'gen{step}')


def cmd_dedup(a):
    R = a.root/'runs'/a.tag; out = R/'layer'; out.mkdir(exist_ok=True); known = pl.DataFrame({'smiles': json.loads((R/'parents_canon.json').read_text())})
    parts = [f for k in (1, 2, 3) for f in sorted(glob.glob(str(R/f'gen{k}/part_*.parquet')))]; pcq = R/'pubchem_q'; tot = 0
    for lo in range(0, 2000, 50):
        dst = out/f'gen_{lo:04d}.parquet'
        if dst.exists():
            tot += pl.scan_parquet(dst).select(pl.len()).collect().item(); continue
        g = (pl.scan_parquet(parts).filter((pl.col('mass') >= lo) & (pl.col('mass') < lo+50)).collect()
             .sort(['step', 'mass']).unique('smiles', keep='first', maintain_order=True))
        if not g.height:
            continue
        pcf = pcq/f'pubchem_q_{lo:04d}.parquet'
        if pcf.exists():
            g = g.join(pl.read_parquet(pcf, columns=['smiles_rd']).rename({'smiles_rd': 'smiles'}).unique(), on='smiles', how='anti')
        g = g.join(known, on='smiles', how='anti').sort('mass')
        g.write_parquet(dst, compression='zstd', row_group_size=100_000); tot += g.height; log(stage='dedup', bin=lo, rows=g.height, total=tot)
    log(stage='dedup_done', generated_unique=tot)


def cmd_report(a):
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    R = a.root/'runs'/a.tag; hold = json.loads((R/'holdout_canon.json').read_text()); meta = json.loads((R/'gen1_meta.json').read_text())
    H = {k: (json.loads((R/f'gen{k}/hits.json').read_text()) if (R/f'gen{k}/hits.json').exists() else []) for k in (1, 2, 3)}
    s1 = {x[0] for x in H[1]}; s12 = s1 | {x[0] for x in H[2]}; s123 = s12 | {x[0] for x in H[3]}
    by_rxn = {}
    for s, _, n, st in H[1] + H[2] + H[3]:
        by_rxn.setdefault(f'{st}:{n}', set()).add(s)
    gm = pl.scan_parquet(str(R/'layer/gen_*.parquet')).select('mass').collect()['mass'].sort().to_numpy()
    pm = pl.scan_parquet(str(R/'pubchem_q/pubchem_q_*.parquet')).select('mono_mass').collect()['mono_mass'].sort().to_numpy()
    tm = [ExactMolWt(m) for m in (Chem.MolFromSmiles(s) for s in hold) if m is not None]
    win = lambda arr: [int(np.searchsorted(arr, x*(1+10e-6))-np.searchsorted(arr, x*(1-10e-6))) for x in tm]
    wg, wp = np.array(win(gm)), np.array(win(pm)); q = lambda w: {'median': float(np.median(w)), 'p90': float(np.percentile(w, 90))}
    rep = {**meta, 'regenerated_step1': len(s1), 'regenerated_within_2_steps': len(s12),
           'regenerated_within_3_steps': len(s123), 'regeneration_rate_step1': len(s1)/max(1, len(hold)),
           'regeneration_rate_2_steps': len(s12)/max(1, len(hold)), 'regeneration_rate_3_steps': len(s123)/max(1, len(hold)),
           'products_by_step': {k: int(pl.scan_parquet(str(R/f'gen{k}/part_*.parquet')).select(pl.len()).collect().item()) for k in (1, 2, 3) if list((R/f'gen{k}').glob('part_*.parquet'))},
           'hits_by_step_transform': {k: len(v) for k, v in sorted(by_rxn.items(), key=lambda kv: -len(kv[1]))},
           'generated_unique': int(len(gm)), 'pubchem_rows': int(len(pm)), 'total_candidates': int(len(gm)+len(pm)),
           'per_10ppm_window_at_truth_mass': {'generated': q(wg), 'pubchem': q(wp), 'total': q(wg+wp)},
           'note': 'regeneration on stereo-free canonical SMILES (conservative: tautomer twins not counted); measurement build with NP DEV held out'}
    (R/'L350_report.json').write_text(json.dumps(rep, indent=1)); log(stage='report', **{k: v for k, v in rep.items() if k != 'hits_by_step_transform'})


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['pubchem', 'gen1', 'gen2', 'gen3', 'dedup', 'report'])
    ap.add_argument('--root', type=Path, default=Path('/mnt/pmem0/casmi26')); ap.add_argument('--workers', type=int, default=72)
    ap.add_argument('--chunk', type=int, default=500); ap.add_argument('--sites1', type=int, default=2); ap.add_argument('--sites2', type=int, default=2); ap.add_argument('--sites3', type=int, default=1)
    ap.add_argument('--max-mass', type=float, default=1000.); ap.add_argument('--tag', default='L350'); ap.add_argument('--holdout-keys', type=Path, default=Path('/mnt/pmem0/casmi26/src/t9_np_dev_keys.json'))
    a = ap.parse_args(); log(stage='start', cmd=a.cmd, workers=a.workers)
    {'pubchem': cmd_pubchem, 'gen1': cmd_gen1, 'gen2': lambda a: cmd_genN(a, 2), 'gen3': lambda a: cmd_genN(a, 3), 'dedup': cmd_dedup, 'report': cmd_report}[a.cmd](a)
