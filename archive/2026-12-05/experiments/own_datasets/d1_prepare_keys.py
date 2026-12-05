"""D1: smiles -> InChIKey14 for the FRESHDEV window candidates (RDKit, pool). Output runs/L350F/d1_eval/smiles_ik14.parquet."""
import sys
from multiprocessing import Pool
from pathlib import Path
import polars as pl
def ik(chunk):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*'); out = []
    for s in chunk:
        m = Chem.MolFromSmiles(s)
        out.append(Chem.MolToInchiKey(m)[:14] if m is not None else None)
    return out
if __name__ == '__main__':
    R = Path('/mnt/pmem1/casmi26/runs/L350F'); (R/'d1_eval').mkdir(exist_ok=True)
    sm = pl.read_parquet(R/'a2_dump/candidates.parquet', columns=['smiles'])['smiles'].unique().to_list()
    with Pool(48) as p:
        keys = [k for part in p.map(ik, [sm[i:i+5000] for i in range(0, len(sm), 5000)]) for k in part]
    pl.DataFrame({'smiles': sm, 'ik14': keys}).write_parquet(R/'d1_eval/smiles_ik14.parquet'); print('keys', len(sm), sum(k is not None for k in keys))
