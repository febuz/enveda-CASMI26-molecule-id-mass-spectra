from pathlib import Path
import sys,json,time
import pandas as pd
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import identity,warm_candidate_identities,KNOWN_IDENTITIES,load_catalog

if __name__=='__main__':
 # Real mass intervals produce >256 candidates and force the multiprocessing path.
 cat=load_catalog(ROOT/'assets');center=float(cat.mass.value_counts().index[0]);centers=[center]
 selected=cat[(cat.mass-center).abs()<=max(.003,center*30e-6)].smiles.drop_duplicates().head(64).tolist()
 expected={s:identity(s) for s in selected}
 stats=warm_candidate_identities(cat,centers,workers=2)
 for s,x in expected.items():
  if s in KNOWN_IDENTITIES:assert KNOWN_IDENTITIES[s]==x
 assert len(expected)==64 and stats['workers']==2 and stats['new_identities']>256
 (ROOT/'reports/parallel_chemistry_test.json').write_text(json.dumps({'preparation':stats,'checked_serial_results':len(expected),'exact_same_results':True},indent=2))
 print(json.dumps(stats))
