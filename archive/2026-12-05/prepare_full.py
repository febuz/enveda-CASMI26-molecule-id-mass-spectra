from pathlib import Path
import sys,json,time,hashlib,urllib.request,zipfile
import pandas as pd
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import build_assets

if __name__=='__main__':
 print(json.dumps(build_assets('/Users/develuse/Downloads/CASMI2026/train.parquet',ROOT/'assets',max_references=120000)),flush=True)
 url='https://coconut.s3.uni-jena.de/prod/downloads/2026-11/coconut_csv_lite-11-2026.zip'
 archive=ROOT/'coconut_download.zip'
 if not archive.exists():urllib.request.urlretrieve(url,archive)
 sha=hashlib.sha256(archive.read_bytes()).hexdigest();parts=[]
 with zipfile.ZipFile(archive) as z:
  name=next(n for n in z.namelist() if n.endswith('.csv'))
  with z.open(name) as f:
   for b in pd.read_csv(f,chunksize=25000,usecols=['canonical_smiles','standard_inchi_key','molecular_formula','exact_molecular_weight']):
    b.columns=['smiles' if c=='canonical_smiles' else 'raw_key' if c=='standard_inchi_key' else 'formula' if c=='molecular_formula' else 'mass' for c in b.columns]
    b['raw_key']=b.raw_key.str[:14];b['source']='coconut_cc0_2026_11';parts.append(b)
 c=pd.concat(parts,ignore_index=True).drop_duplicates('raw_key').dropna(subset=['smiles','mass'])
 c.to_parquet(ROOT/'assets/coconut_catalog.parquet',index=False)
 (ROOT/'assets/coconut_provenance.json').write_text(json.dumps({'url':url,'sha256':sha,'license':'CC0-1.0','raw_keys':len(c),'version':'November 2026'},indent=2))
 print(json.dumps({'coconut_keys':len(c),'download_sha256':sha}),flush=True)
