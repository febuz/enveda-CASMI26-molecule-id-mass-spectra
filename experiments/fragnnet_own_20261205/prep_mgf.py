#!/usr/bin/env python3
"""FraGNNet own training data (Claude, 05-12; owner: "We moeten dan het zelf trainen doen op de resterende a100 capaciteit
op colab NU"; OFAT arm A1; issue #15). Converts the official train.parquet into a Spectraverse-format MGF that FraGNNet's
preproc_scripts/01_prepare_df.py --input_format=spectraverse reads unchanged.

Fold safety (AGENTS.md: all spectra and canonical aliases of held-out identities are excluded):
  excluded = FPNet-v7 exclusion manifest (FRESHDEV/NP-DEV/TIMSDEV panels) U FRESHDEV v35_base keys U NP-DEV keys,
  matched on the plain InChIKey14 AND on the official metric key (numeric_contract.identity) of every train SMILES.
Selection: only FraGNNet precursor types; <= CAP spectra per (metric key, adduct, instrument class), in a fixed order;
at most N_MOL identities (all test-like enveda-np-examples identities first, then a seeded random draw).
FOLD 1..10 = hash of the metric key (identity-grouped). Runs in system python3 with rdkit==2026.3.3 (metric keys);
FraGNNet itself runs in its own venv with its pinned rdkit.
Usage: python3 prep_mgf.py --train train.parquet --manifest fpnet_excluded_identities.json --freshdev v35_base.parquet
                           --npdev t9_np_dev_keys.json --out data/raw/spectraverse/casmi_train.mgf --n-mol 40000 --cap 4
"""
import argparse, hashlib, json, os, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np, polars as pl, pyarrow.parquet as pq
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numeric_contract as NC

PREC = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+K]+', '[M+NH4]+', '[M]+', '[M+HCOOH-H]-', '[M+CH3COOH-H]-', '[M+Cl]-'}
T0 = time.monotonic()
log = lambda **k: print(json.dumps({**k, 't': round(time.monotonic()-T0, 1)}), flush=True)


def inst_class(s):
    s = (s or '').lower()
    if 'tof' in s: return 'QTOF'
    if 'orbitrap' in s or 'ft' in s or 'hcd' in s or 'q exactive' in s or 'exactive' in s: return 'FT'
    if 'qqq' in s or 'triple' in s: return 'QqQ'
    if 'trap' in s or s == 'it': return 'IT/ion trap'
    return None


def ident(s):
    r = NC.identity(s) if s else None
    return (r[0] if r else None)


def main():
    ap = argparse.ArgumentParser()
    for k in ('train', 'manifest', 'freshdev', 'npdev', 'out'): ap.add_argument('--'+k, required=True)
    ap.add_argument('--n-mol', type=int, default=40000); ap.add_argument('--cap', type=int, default=4); ap.add_argument('--seed', type=int, default=20261205)
    a = ap.parse_args()
    cols = ['inchikey14', 'normalized_smiles', 'ingest_lib', 'instrument_type', 'ionization_mode', 'adduct', 'precursor_mz'] + \
           (['collision_energy_ev'] if 'collision_energy_ev' in pq.read_schema(a.train).names else [])
    meta = pl.read_parquet(a.train, columns=cols).with_row_index('row_id')
    excl_plain = set(json.loads(Path(a.manifest).read_text())) | set(pl.read_parquet(a.freshdev, columns=['key'])['key'].to_list()) \
        | {k[:14] for k in json.loads(Path(a.npdev).read_text())}
    usmi = sorted(set(s for s in meta['normalized_smiles'].to_list() if s))
    # metric-key cache (05-12, 'be 10x faster'): keyed by the train.parquet sha256, so a changed train file recomputes
    tsha = hashlib.sha256(Path(a.train).read_bytes()).hexdigest(); cache = Path(a.train).with_name(f'metric_keys_{tsha[:16]}.parquet')
    if cache.exists():
        c = pl.read_parquet(cache); mk = dict(zip(c['smiles'].to_list(), c['mkey'].to_list())); log(stage='metric_key_cache', hit=True, n=len(mk))
    else:
        with Pool(os.cpu_count()) as p: mk = dict(zip(usmi, p.map(ident, usmi, chunksize=2000)))
        pl.DataFrame({'smiles': list(mk), 'mkey': list(mk.values())}).write_parquet(cache); log(stage='metric_key_cache', hit=False, n=len(mk))
    meta = meta.with_columns(pl.col('normalized_smiles').replace_strict(mk, default=None).alias('mkey'))
    excl_metric = set(meta.filter(pl.col('inchikey14').is_in(sorted(excl_plain)))['mkey'].drop_nulls().to_list())
    n0 = meta.height
    keep = meta.filter(~pl.col('inchikey14').is_in(sorted(excl_plain)) & ~pl.col('mkey').is_in(sorted(excl_metric)) & pl.col('mkey').is_not_null()
                       & pl.col('adduct').is_in(sorted(PREC)))
    keep = keep.with_columns(pl.col('instrument_type').cast(pl.String).map_elements(inst_class, return_dtype=pl.String).alias('inst'))
    log(stage='filter', rows_in=n0, excluded_plain=len(excl_plain), excluded_metric_keys=len(excl_metric), rows_kept=keep.height, identities=keep['mkey'].n_unique())
    # identity selection: test-like np-examples identities first, then a seeded draw
    ids_np = set(keep.filter(pl.col('ingest_lib') == 'enveda-np-examples')['mkey'].to_list())
    rest = sorted(set(keep['mkey'].to_list()) - ids_np); rng = np.random.default_rng(a.seed)
    chosen = sorted(ids_np) + [rest[i] for i in rng.permutation(len(rest))[:max(0, a.n_mol - len(ids_np))]]
    chosen = set(chosen[:a.n_mol])
    sel = (keep.filter(pl.col('mkey').is_in(sorted(chosen))).sort(['mkey', 'adduct', 'inst', 'row_id'])
           .group_by(['mkey', 'adduct', 'inst'], maintain_order=True).head(a.cap))
    log(stage='select', identities=sel['mkey'].n_unique(), np_identities=len(ids_np & chosen), spectra=sel.height,
        adducts=dict(sel.group_by('adduct').len().iter_rows()), insts=dict(sel.group_by('inst').len().iter_rows()))
    rows = np.sort(sel['row_id'].to_numpy()); by_row = {r['row_id']: r for r in sel.iter_rows(named=True)}
    # FraGNNet stage 02 drops every spectrum whose source FORMULA differs from the molecule formula; a missing FORMULA
    # reads as 'NA' and would drop all spectra (pilot 05-12). Give the neutral molecular formula of the SMILES.
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors
    formula = {}
    for s_ in set(sel['normalized_smiles'].to_list()):
        m_ = Chem.MolFromSmiles(s_) if s_ else None
        formula[s_] = rdMolDescriptors.CalcMolFormula(m_) if m_ is not None else None
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True); n = 0; off = 0
    with out.open('w') as fh:
        for b in pq.ParquetFile(a.train).iter_batches(batch_size=65536, columns=['ms2_mzs', 'ms2_normalized_intensities']):
            lo, hi = int(np.searchsorted(rows, off)), int(np.searchsorted(rows, off+len(b)))
            if hi > lo:
                bb = b.take(rows[lo:hi]-off)
                for t, (mz, it) in enumerate(zip(bb.column(0).to_pylist(), bb.column(1).to_pylist())):
                    r = by_row[int(rows[lo+t])]; pk = [(m, i) for m, i in zip(mz or [], it or []) if m is not None and i is not None and i > 0]
                    if not pk: continue
                    fold = int(hashlib.sha256(r['mkey'].encode()).hexdigest(), 16) % 10 + 1
                    ce = r.get('collision_energy_ev'); ces = [c for c in (ce if isinstance(ce, list) else [ce]) if c is not None and np.isfinite(c)][:3]
                    fh.write('BEGIN IONS\n'); fh.write(f'TITLE=SPECTRAVERSE{int(r["row_id"])}\nFOLD={fold}\nSMILES={r["normalized_smiles"]}\n')
                    if formula.get(r['normalized_smiles']): fh.write(f'FORMULA={formula[r["normalized_smiles"]]}\n')
                    fh.write(f'ADDUCT={r["adduct"]}\nIONMODE={"POSITIVE" if r["adduct"].endswith("+") else "NEGATIVE"}\nPRECURSOR_MZ={float(r["precursor_mz"]):.6f}\nMS_LEVEL=MS2\n')
                    if r['inst']: fh.write(f'INSTRUMENT_TYPE={r["inst"]}\n')
                    for j, c in enumerate(ces): fh.write(f'COLLISION_ENERGY_{j+1}={float(c):g}\n')   # number only: the reader appends ' eV' itself
                    fh.write(f'NUM_PEAKS={len(pk)}\n'); fh.write(''.join(f'{float(m):.5f} {float(i):.6f}\n' for m, i in pk)); fh.write('END IONS\n'); n += 1
            off += len(b)
    man = {'records': n, 'identities': sel['mkey'].n_unique(), 'n_mol': a.n_mol, 'cap': a.cap, 'seed': a.seed, 'excluded_plain': len(excl_plain),
           'excluded_metric_keys': len(excl_metric), 'mgf_sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
           'train_sha256': hashlib.sha256(Path(a.train).read_bytes()).hexdigest()}
    (out.parent/'casmi_train_manifest.json').write_text(json.dumps(man, indent=1)); log(stage='done', **man)


if __name__ == '__main__':
    main()
