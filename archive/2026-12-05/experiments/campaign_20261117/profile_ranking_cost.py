"""Bounded, label-blind stage timings on hashed catalogue candidates, remote CPU."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,time,sys
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from numeric_contract import identity,fp,descriptors
from fragment_contract import score
from polars_catalogue_inference import query_groups


def main():
    p=argparse.ArgumentParser()
    for name in ['catalog','queries','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True)
    frame=pl.concat([pl.read_parquet(path).select('smiles','mass') for path in sorted(a.catalog.glob('filtered_*parquet'))])
    groups=query_groups(pl.read_parquet(a.queries));sizes=[]
    for mid,mass,rows in groups:
        tol=max(.003,abs(mass)*30e-6);sizes.append((mid,frame.filter((pl.col('mass')>=mass-tol)&(pl.col('mass')<=mass+tol)).height))
    selected={groups[0][0],groups[len(groups)//3][0],groups[2*len(groups)//3][0],max(sizes,key=lambda r:r[1])[0]}
    results=[]
    for mid,mass,spectra in groups:
        if mid not in selected:continue
        tol=max(.003,abs(mass)*30e-6)
        strings=frame.filter((pl.col('mass')>=mass-tol)&(pl.col('mass')<=mass+tol))['smiles'].unique().to_list()
        strings=sorted(strings,key=lambda s:hashlib.sha256(s.encode()).digest())[:64]
        stages={};start=time.monotonic();mols=[Chem.MolFromSmiles(s) for s in strings];stages['parse']=time.monotonic()-start
        start=time.monotonic();values=[identity(s) for s in strings];stages['canonical_identity']=time.monotonic()-start
        valid=[v[1] if Chem.MolFromSmiles(v[1]) is not None else s for s,v in zip(strings,values) if v]
        start=time.monotonic();bits=[fp(s) for s in valid];stages['fingerprints']=time.monotonic()-start
        start=time.monotonic();desc=[descriptors(s) for s in valid];stages['descriptors']=time.monotonic()-start
        start=time.monotonic();features=[score(s,spectra) for s in valid];stages['fragment_features']=time.monotonic()-start
        results.append({'molecule_id':mid,'spectra':len(spectra),'sample_raw_candidates':len(strings),'valid_candidates':len(valid),'seconds':stages})
        print(json.dumps(results[-1]),flush=True)
    report={'status':'passed_stage_profile','samples':results,'labels_read':False,'pandas_imported':'pandas' in sys.modules,
        'warning':'Small hashed candidate samples; linear extrapolation excludes cache reuse, worker overlap and catalogue deduplication.'}
    (a.out/'stage_profile.json').write_text(json.dumps(report,indent=2))


if __name__=='__main__':main()
