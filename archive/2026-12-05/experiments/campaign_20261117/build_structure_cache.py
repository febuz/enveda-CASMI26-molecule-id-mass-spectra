"""Remote label-free chemical normalization cache, no query features/predictions.

Cache entries are raw structure -> official identity + numerical-feature SMILES.
They are reusable for any query. Inputs absent from the cache use the unchanged
normalizer during inference. No test-label or answer-dependent selection.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import argparse,gc,importlib.util,json,multiprocessing,time,sys,hashlib
assert importlib.util.find_spec('pandas') is None
import polars as pl
from polars_catalogue_inference import build_expanded_cache,query_groups,load_baseline_catalogue,identity_chunk,digest,official_key
from numeric_contract import KNOWN_IDENTITIES


def main():
    p=argparse.ArgumentParser()
    for name in ['assets','catalog','queries','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    queries=pl.read_parquet(a.queries);groups=query_groups(queries)
    baseline=load_baseline_catalogue(a.assets)
    broad=build_expanded_cache(a.catalog,groups,a.out/'filtered_catalogue')
    # Filter baseline structures by the same observed mass windows. These
    # structures, not query-dependent rankings, are the only cache payload.
    windows=[]
    for _,mass,_ in sorted(groups,key=lambda row:row[1]):
        tol=max(.003,abs(mass)*30e-6)
        if windows and mass-tol<=windows[-1][1]:windows[-1][1]=max(windows[-1][1],mass+tol)
        else:windows.append([mass-tol,mass+tol])
    import numpy as np
    starts,ends=np.asarray(windows).T;masses=baseline['mass'].to_numpy();pos=np.searchsorted(starts,masses,side='right')-1
    keep=(pos>=0)&np.isfinite(masses)&(masses<=ends[np.maximum(pos,0)])
    baseline=baseline.filter(pl.Series(keep));strings=sorted(set(baseline['smiles'])|set(broad['smiles']))
    del baseline,broad,queries;gc.collect()
    cache=a.out/'structures';cache.mkdir(exist_ok=True);files=[];invalid=0;verified=0
    def write(number,values):
        nonlocal invalid,verified
        rows=[]
        for s,value in values:
            if value is None:invalid+=1;continue
            key,canonical=value
            if verified<16:
                assert official_key(s)==key;verified+=1
            rows.append({'smiles':s,'metric_key':key,'canonical_smiles':canonical})
        if not rows:return
        frame=pl.DataFrame(rows);target=cache/f'canonical_structures_{number:05d}.parquet'
        frame.write_parquet(target,compression='zstd');assert pl.read_parquet(target).equals(frame)
        files.append({'file':target.name,'rows':frame.height,'sha256':digest(target)})
    known=[(s,KNOWN_IDENTITIES[s]) for s in strings if s in KNOWN_IDENTITIES]
    write(0,known)
    unknown=[s for s in strings if s not in KNOWN_IDENTITIES];del known,strings;gc.collect()
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn')) as pool:
        for offset in range(0,len(unknown),3072):
            chunk=unknown[offset:offset+3072];parts=[chunk[i:i+128] for i in range(0,len(chunk),128)]
            values=[v for block in pool.map(identity_chunk,parts) for v in block]
            write(offset//3072+1,zip(chunk,values))
            print(json.dumps({'normalized_raw_structures':offset+len(chunk),'total_unknown':len(unknown),'seconds':time.monotonic()-started}),flush=True)
    manifest={'status':'passed_structure_cache','files':files,'invalid_structures':invalid,'independent_raw_metric_checks':verified,
        'query_input_sha256':digest(a.queries),'metric':'RDKit2026.03.3, stereo stripped, original tautomer canonicalization',
        'payload':'Raw structure -> official key + original feature SMILES only',
        'query_ids_stored':False,'query_peaks_stored':False,'predictions_stored':False,'labels_read':False,
        'generic_miss_fallback_required':True,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started}
    assert not manifest['pandas_imported'];(cache/'structure_cache_manifest.json').write_text(json.dumps(manifest,indent=2))
    (a.out/'structure_cache_report.json').write_text(json.dumps({k:v for k,v in manifest.items() if k!='files'}|{'files':len(files),'rows':sum(f['rows'] for f in files)},indent=2))
    print((a.out/'structure_cache_report.json').read_text(),flush=True)


if __name__=='__main__':main()
