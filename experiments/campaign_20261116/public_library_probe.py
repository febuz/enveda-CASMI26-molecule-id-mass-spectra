"""Licensed public spectral retrieval, paired robustness, and an unlabeled test probe.

Known-library validation excludes the exact accession and identical peak arrays.
It is not an unseen-structure benchmark. Hidden test labels are never loaded.
"""
from pathlib import Path
import argparse,collections,gc,hashlib,json,re,sys,time
import ijson
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem,RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*');TAUT=rdMolStandardize.TautomerEnumerator()
ALLOWED={'[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+CH2O2-H]-','[M+Cl]-'}
def digest(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def key(s):
    m=Chem.MolFromSmiles(s)
    if m is None:return None
    Chem.RemoveStereochemistry(m);return Chem.MolToInchiKey(TAUT.Canonicalize(m))[:14]
def parse(path):
    meta={};peaks=[];reading=False
    with path.open() as source:
        for raw in source:
            line=raw.strip()
            if not line:
                if meta:yield meta,peaks
                meta={};peaks=[];reading=False;continue
            if reading:
                match=re.match(r'^([+\-\d.eE]+)\s+([+\-\d.eE]+)',line)
                if match:peaks.append((float(match[1]),float(match[2])))
            elif ':' in line:
                name,value=line.split(':',1);name=re.sub('[^a-z0-9]','',name.casefold());meta.setdefault(name,value.strip())
                if name=='numpeaks':reading=True
    if meta:yield meta,peaks
def clean(mz,v,precursor):
    mz=np.asarray(mz,float);v=np.asarray(v,float)
    ok=np.isfinite(mz)&np.isfinite(v)&(mz>0)&(v>0)&(np.abs(mz-precursor)>1)
    mz=mz[ok];v=v[ok]
    if not len(v):return mz,v
    keep=v>=v.max()*.005;mz=mz[keep];v=v[keep]
    if len(v)>128:
        keep=np.argsort(v,kind='stable')[-128:];mz=mz[keep];v=v[keep]
    order=np.argsort(mz,kind='stable');mz=mz[order];v=np.sqrt(v[order]);v/=max(np.linalg.norm(v),1e-12)
    return mz,v
def similarity(a,b):
    ma,va=a;mb,vb=b;i=j=0;dot=0.;matches=0
    while i<len(ma) and j<len(mb):
        tolerance=max(.005,20e-6*ma[i]);difference=ma[i]-mb[j]
        if abs(difference)<=tolerance:dot+=va[i]*vb[j];matches+=1;i+=1;j+=1
        elif difference<0:i+=1
        else:j+=1
    return float(min(dot,1.)),matches
def rank(row,by_adduct,exclude_accession=None,exclude_peak_hash=None,exclude_identity=None):
    group=by_adduct.get(row['adduct']);query=clean(row['mzs'],row['intensities'],row['precursor_mz'])
    if group is None:return []
    masses,records=group;mass=row['precursor_mz'];tol=max(.003,10e-6*mass)
    lo=np.searchsorted(masses,mass-tol);hi=np.searchsorted(masses,mass+tol,'right');best={}
    for r in records[int(lo):int(hi)]:
        if r['accession']==exclude_accession or r['peak_hash']==exclude_peak_hash or r['key']==exclude_identity:continue
        cosine,matches=similarity(query,r['peaks'])
        value={'key':r['key'],'smiles':r['smiles'],'cosine':cosine,'matched_peaks':matches,
            'accession':r['accession'],'source_url':r['source_url'],'source_license':r['source_license']}
        old=best.get(r['key'])
        if old is None or (cosine,matches,r['accession'])>(old['cosine'],old['matched_peaks'],old['accession']):best[r['key']]=value
    return sorted(best.values(),key=lambda x:(-x['cosine'],-x['matched_peaks'],x['key']))[:25]
def main():
    parser=argparse.ArgumentParser()
    for name in ['source','test','out']:parser.add_argument('--'+name,required=True,type=Path)
    a=parser.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    assert Path('/kaggle/working').exists() or Path('/content').exists()
    plan={'seed':20261116,'matching':'same adduct; precursor 10ppm/.003Da; fragment20ppm/.005Da; square-root intensities; fixed top128 peaks',
        'validation':'128 deterministic public identities with different accessions and non-identical peak arrays; exact query copy excluded.',
        'limitation':'Known-library identification. Same compound is intentionally present in the reference. Not independent unseen-structure accuracy.',
        'robustness':['mz_5ppm','intensity_sigma02','weak_peak_drop25'],
        'test_probe':'Unlabeled candidate availability and fixed cosine>=.99 with >=6 matched peaks. No true test labels or parameter selection.',
        'auto_promote':False,'official_submission':False}
    (a.out/'preregistered_plan.json').write_text(json.dumps(plan,indent=2))
    jsonpath=a.source/'MassBank_2026_11.json';msp=a.source/'MassBank_2026_11.msp'
    assert digest(jsonpath)=='293e4738173558c3c344b7eb9ecb05187ada8e99922c65d216060f7b981e472d'
    assert digest(msp)=='436efa9197ba7e255f6da0822fe2172f47422c3529d63df5afc607cdb012d236'
    permitted={}
    with jsonpath.open('rb') as stream:
        for obj in ijson.items(stream,'item'):
            if obj.get('@type')=='Dataset' and re.search(r'creativecommons.org/(?:licenses/(?:by|by-sa)/|publicdomain/zero/)',str(obj.get('license',''))):
                permitted[obj['identifier']]={'source_license':str(obj['license']),'source_url':str(obj.get('url',''))}
    records=[];identities={};counts=collections.Counter()
    for meta,peaks in parse(msp):
        accession=meta.get('db');source=permitted.get(accession);adduct=meta.get('precursortype')
        if source is None or adduct not in ALLOWED or meta.get('spectrumtype')!='MS2' or 'ESI' not in meta.get('instrumenttype',''):continue
        try:mass=float(meta['precursormz']);smiles=meta['smiles']
        except (KeyError,ValueError):continue
        if smiles not in identities:
            try:identities[smiles]=key(smiles)
            except Exception:identities[smiles]=None
        metric_key=identities[smiles]
        if metric_key is None or len(peaks)<3:continue
        values=np.asarray(peaks,float);cleaned=clean(values[:,0],values[:,1],mass)
        if len(cleaned[0])<3:continue
        peak_hash=hashlib.sha256(np.column_stack(cleaned).tobytes()).hexdigest()
        records.append({'accession':accession,'adduct':adduct,'precursor_mz':mass,'key':metric_key,'smiles':smiles,
            'peaks':cleaned,'mzs':values[:,0].tolist(),'intensities':values[:,1].tolist(),'peak_hash':peak_hash,**source})
    by_adduct={}
    for adduct in ALLOWED:
        group=sorted([r for r in records if r['adduct']==adduct],key=lambda x:(x['precursor_mz'],x['accession']))
        by_adduct[adduct]=(np.array([r['precursor_mz'] for r in group]),group)
    identities={}
    for r in records:identities.setdefault(r['key'],[]).append(r)
    eligible_queries={k:[r for r in g if len({x['peak_hash'] for x in g if x['adduct']==r['adduct']})>=2] for k,g in identities.items()}
    eligible=[k for k,g in eligible_queries.items() if g]
    eligible=sorted(eligible,key=lambda k:hashlib.sha256(('20261116'+k).encode()).hexdigest())[:128]
    evaluated=[]
    for truth in eligible:
        query=sorted(eligible_queries[truth],key=lambda r:r['accession'])[0];result=rank(query,by_adduct,query['accession'],query['peak_hash'])
        guesses=[r['key'] for r in result];rr=1/(guesses.index(truth)+1) if truth in guesses else 0.
        row={'key':truth,'clean_rr':rr};rng=np.random.default_rng(int(hashlib.sha256(truth.encode()).hexdigest()[:8],16))
        for condition in plan['robustness']:
            mz=np.array(query['mzs']);v=np.array(query['intensities'])
            if condition=='mz_5ppm':mz=mz*(1+rng.normal(0,5e-6,len(mz)))
            elif condition=='intensity_sigma02':v=v*np.exp(rng.normal(0,.2,len(v)))
            else:
                keep=np.argsort(v,kind='stable')[len(v)//4:];mz=mz[keep];v=v[keep]
            guesses=[r['key'] for r in rank({**query,'mzs':mz,'intensities':v},by_adduct,query['accession'],query['peak_hash'])]
            row[condition+'_rr']=1/(guesses.index(truth)+1) if truth in guesses else 0.
        evaluated.append(row)
    assert len(evaluated)>=20,'Insufficient distinct public cases for the declared library validation'
    validation=pl.DataFrame(evaluated);validation.write_csv(a.out/'known_library_per_identity.csv')
    probe=pl.read_parquet(a.test,columns=['molecule_id','adduct','precursor_mz','ms2_mzs','ms2_normalized_intensities'])
    collected={}
    for q in probe.iter_rows(named=True):
        row={'adduct':q['adduct'],'precursor_mz':q['precursor_mz'],'mzs':q['ms2_mzs'],'intensities':q['ms2_normalized_intensities']}
        for hit in rank(row,by_adduct):
            bucket=collected.setdefault(q['molecule_id'],{});old=bucket.get(hit['key'])
            if old is None or hit['cosine']>old['cosine']:bucket[hit['key']]=hit
    candidates=[]
    for molecule_id,hits in collected.items():
        for i,hit in enumerate(sorted(hits.values(),key=lambda r:(-r['cosine'],-r['matched_peaks'],r['key']))[:25],1):
            candidates.append({'molecule_id':molecule_id,'rank':i,**hit})
    if candidates:pl.DataFrame(candidates).write_parquet(a.out/'unlabeled_public_library_candidates.parquet')
    stress={};base=validation['clean_rr'].to_numpy();bootstrap=np.random.default_rng(20261116).integers(len(base),size=(4000,len(base)))
    for condition in plan['robustness']:
        values=validation[condition+'_rr'].to_numpy();delta=values-base
        stress[condition]={'mrr25':float(values.mean()),'delta_vs_clean':float(delta.mean()),
            'paired_identity_bootstrap_delta95':np.quantile(delta[bootstrap].mean(1),[.025,.975]).tolist()}
    report={'status':'passed_probe','source':'MassBank2026.11; record-level CC0/BY/BY-SA',
        'reference_records':len(records),'reference_metric_identities':len(identities),
        'known_library_validation_identities':len(base),'known_library_mrr25':float(base.mean()),'known_library_top1':float((base==1).mean()),
        'validation_limit':plan['limitation'],'robustness':stress,'test_molecules':probe['molecule_id'].n_unique(),
        'unlabeled_molecules_with_candidates':len(collected),
        'unlabeled_molecules_with_near_exact_hit':len({r['molecule_id'] for r in candidates if r['cosine']>=.99 and r['matched_peaks']>=6}),
        'test_accuracy_measured':False,'test_labels_loaded':False,'production_promoted':False,
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started}
    assert not report['pandas_imported'];(a.out/'public_library_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
