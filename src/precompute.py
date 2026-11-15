"""One-time Colab CPU preparation, fully independent of query masses or test IDs."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import json,hashlib,time
import pandas as pd
from pipeline import identity

def worker(smiles):return identity(smiles)

def canonical_catalog(assets,out,workers=4,chunk_size=2048,budget_seconds=3600):
 assets=Path(assets);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 cat=pd.concat([pd.read_parquet(assets/'training_candidate_catalog.parquet'),pd.read_parquet(assets/'coconut_catalog.parquet')],ignore_index=True)
 cat=cat.drop_duplicates('smiles').reset_index(drop=True)
 signature=hashlib.sha256('\n'.join(cat.smiles).encode()).hexdigest()
 checkpoints=out/'canonical_chunks';checkpoints.mkdir(exist_ok=True);cfg=checkpoints/'configuration.json'
 config={'input_sha256':signature,'rdkit':'2026.03.3','chunk_size':chunk_size,'rows':len(cat)}
 if cfg.exists() and json.loads(cfg.read_text())!=config:raise RuntimeError('Canonicalization checkpoint inputs changed')
 cfg.write_text(json.dumps(config,indent=2));start=time.monotonic()
 with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn')) as pool:
  for first in range(0,len(cat),chunk_size):
   target=checkpoints/f'part_{first:07d}.parquet'
   if target.exists():continue
   if time.monotonic()-start>budget_seconds-60:return {'status':'checkpointed','next_row':first,'seconds':time.monotonic()-start}
   chunk=cat.iloc[first:first+chunk_size].copy()
   # Only one bounded chunk of futures at once; never queue the whole database.
   identities=list(pool.map(worker,chunk.smiles,chunksize=32))
   chunk['metric_key']=[x[0] if x else None for x in identities]
   chunk['canonical_smiles']=[x[1] if x else None for x in identities]
   temporary=target.with_suffix('.partial');chunk.to_parquet(temporary,index=False);temporary.replace(target)
   print(json.dumps({'canonical_rows_done':min(first+chunk_size,len(cat)),'total':len(cat)}),flush=True)
 complete=pd.concat([pd.read_parquet(f) for f in sorted(checkpoints.glob('part_*.parquet'))],ignore_index=True)
 if len(complete)!=len(cat):raise RuntimeError('Missing canonicalization chunks')
 complete.to_parquet(out/'canonical_candidates.parquet',index=False)
 report={'status':'complete','raw_rows':len(cat),'metric_unique_structures':complete.metric_key.nunique(),
         'invalid':int(complete.metric_key.isna().sum()),'input_sha256':signature,'seconds':time.monotonic()-start}
 (out/'canonical_report.json').write_text(json.dumps(report,indent=2));return report
