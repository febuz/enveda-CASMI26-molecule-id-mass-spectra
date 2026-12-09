import csv, json, sys
import polars as pl
from rdkit import Chem
from rdkit.Chem.Descriptors import ExactMolWt
from numeric_contract import neutral_mass
csv.field_size_limit(10**9)
t = pl.read_parquet(sys.argv[2])
m0 = {}
for (mid,), g in t.group_by('molecule_id'):
    nm = sorted(x for x in (neutral_mass(r['precursor_mz'], r['adduct']) for r in g.iter_rows(named=True)) if x and x > 0)
    m0[mid] = nm[len(nm) // 2] if nm else None
for name, path in (('tb', sys.argv[1]), ('safe', sys.argv[3])):
    rows = list(csv.DictReader(open(path)))
    errs, n_list, ids_ok = [], [], 0
    for r in rows:
        smis = [s for s in r['smiles'].split(';') if s]; n_list.append(len(smis))
        ids_ok += r['molecule_id'] in m0
        m = Chem.MolFromSmiles(smis[0]) if smis else None
        if m is None or not m0.get(r['molecule_id']): errs.append(None); continue
        errs.append((ExactMolWt(m) / m0[r['molecule_id']] - 1) * 1e6)
    e = sorted(abs(x) for x in errs if x is not None)
    print(name, json.dumps({'rows': len(rows), 'ids_in_test': ids_ok, 'parsed': len(e), 'median_abs_ppm': round(e[len(e)//2], 2) if e else None,
          'le20': sum(x <= 20 for x in e), 'le1000': sum(x <= 1000 for x in e), 'p90': round(e[int(.9*len(e))], 1) if e else None,
          'list_len_median': sorted(n_list)[len(n_list)//2], 'first_ids': [r['molecule_id'] for r in rows[:3]]}))
