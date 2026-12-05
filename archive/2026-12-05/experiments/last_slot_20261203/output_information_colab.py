from pathlib import Path
import json,gzip,hashlib,csv,io,itertools
import rdkit
from rdkit import Chem,RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*')
inputs=json.loads(gzip.decompress(Path('/content/v39j_comparators.json.gz').read_bytes()))
cache={};taut=rdMolStandardize.TautomerEnumerator();tables={};meta={}
for label,item in inputs.items():
 b=item['csv'].encode();assert hashlib.sha256(b).hexdigest()==item['sha256']
 rows=list(csv.DictReader(io.StringIO(item['csv'])));assert len(rows)==400
 table={}
 for row in rows:
  keys=[]
  for s in row['smiles'].split(';'):
   if s not in cache:
    m=Chem.MolFromSmiles(s);assert m is not None
    Chem.RemoveStereochemistry(m);m=taut.Canonicalize(m)
    cache[s]=Chem.MolToInchiKey(m).split('-')[0]
   keys.append(cache[s])
  assert len(keys)==25 and len(set(keys))==25
  assert row['molecule_id'] not in table
  table[row['molecule_id']]=keys
 tables[label]=table;meta[label]={k:v for k,v in item.items() if k!='csv'}
a=tables['V39j_expected'];pairs={}
for label,b in tables.items():
 if label=='V39j_expected':continue
 assert set(a)==set(b)
 mus=[];same=rank1=0
 for mid in a:
  ra={k:1/(j+1) for j,k in enumerate(a[mid])};rb={k:1/(j+1) for j,k in enumerate(b[mid])}
  mus.append(max(abs(ra.get(k,0)-rb.get(k,0)) for k in ra.keys()|rb.keys()))
  same+=a[mid]==b[mid];rank1+=a[mid][0]!=b[mid][0]
 mus.sort(reverse=True)
 pairs[label]={'n':400,'identical_metric_lists':same,'rank1_differs':rank1,'bound_full':sum(mus)/400,'public_bounds':{str(n):sum(mus[:n])/n+.001 for n in [100,120,124,128,150]},'informative_124':sum(mus[:124])/124+.001>.005}
result={'scope':'Builder diagnostic on expected parent CSV before V39j completion; independent review and actual rerun audit still required. Conditional public subset size124 is approximate; bounds are maxima, never forecasts. Coverage is listed comparators only.','rdkit':rdkit.__version__,'canonicalization':'strip stereo, canonical tautomer, InChIKey14','meta':meta,'pairs':pairs,'all_listed_comparators_informative':all(p['informative_124'] for p in pairs.values())}
Path('/content/v39j_output_information.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
