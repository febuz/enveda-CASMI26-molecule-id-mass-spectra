"""Active MARINA-DB candidate scoring; data CC BY-NC4.0, Zenodo23467495.

Replicator: experiments/marina_apply_20261204/prepare_asset.py; exact source URL
and hashes in marina_provenance.json. No NMR, external weights, or adduct proxies.
"""
import bisect,csv,hashlib,json,math,sqlite3,statistics,zlib
from pathlib import Path
from rdkit import Chem,rdBase,RDLogger
from rdkit.Chem.Descriptors import ExactMolWt
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.rdMolDescriptors import CalcMolFormula

_tautomers=rdMolStandardize.TautomerEnumerator()
_identity_cache={}

def marina_identity(smiles):
    if smiles not in _identity_cache:
        mol=Chem.MolFromSmiles(smiles)
        if mol is None: _identity_cache[smiles]=None
        else:
            Chem.RemoveStereochemistry(mol); mol=_tautomers.Canonicalize(mol)
            _identity_cache[smiles]=Chem.MolToInchiKey(mol)[:14]
    return _identity_cache[smiles]


def marina_cosine(observed,predicted,precursor):
    observed=[(float(m),float(v)) for m,v in observed if isinstance(m,(int,float)) and isinstance(v,(int,float))]
    predicted=[(float(m),float(v)) for m,v in predicted if isinstance(m,(int,float)) and isinstance(v,(int,float))]
    tolerance=lambda m:max(.01,abs(m)*1e-5)
    def clean(peaks):
        return [(float(m),math.sqrt(float(v))) for m,v in peaks
                if math.isfinite(float(m)) and math.isfinite(float(v)) and m>0 and v>0
                and abs(float(m)-precursor)>tolerance(precursor)]
    obs=sorted(clean(observed)); pred=sorted(clean(predicted),key=lambda p:-p[1])
    no=math.sqrt(sum(v*v for _,v in obs)); np_=math.sqrt(sum(v*v for _,v in pred))
    if not no or not np_: return None
    masses=[m for m,_ in obs]; used=set(); dot=0.
    for mass,value in pred:
        lo=bisect.bisect_left(masses,mass-tolerance(mass)); choices=[]
        while lo<len(obs) and obs[lo][0]<=mass+tolerance(mass):
            if lo not in used: choices.append(lo)
            lo+=1
        if choices:
            j=min(choices,key=lambda j:(abs(obs[j][0]-mass),j)); used.add(j); dot+=value*obs[j][1]
    return max(0.,min(1.,dot/(no*np_)))


def marina_order(smiles,scores,locked=False,weight=.25):
    if locked: return list(smiles)
    groups={}
    for i,smi in enumerate(smiles):
        if scores.get(marina_identity(smi)) is not None:
            groups.setdefault(CalcMolFormula(Chem.MolFromSmiles(smi)),[]).append(i)
    order=list(range(len(smiles)))
    for indices in groups.values():
        if len(indices)<2: continue
        raw=[-math.log(i+2) for i in indices]; spec=[scores[marina_identity(smiles[i])] for i in indices]
        def standard(values):
            sd=statistics.pstdev(values)
            return [(v-statistics.mean(values))/sd for v in values] if sd>1e-12 else [0.]*len(values)
        fused=[a+weight*b for a,b in zip(standard(raw),standard(spec))]
        ranked=sorted(range(len(indices)),key=lambda i:(-fused[i],i))
        for slot,rank in zip(indices,ranked): order[slot]=indices[rank]
    return [smiles[i] for i in order]


def marina_apply(work,test,database):
    import pyarrow.parquet as pq
    assert rdBase.rdkitVersion=='2026.03.3',rdBase.rdkitVersion
    RDLogger.DisableLog('rdApp.*'); work=Path(work)
    source=(work/'submission.csv').read_bytes(); detail_source=(work/'molecule_detail.jsonl').read_bytes()
    rows=list(csv.DictReader(source.decode().splitlines()))
    details={str(r['molecule_id']):r for r in map(json.loads,detail_source.decode().splitlines())}
    queries={}
    for r in pq.read_table(test).to_pylist(): queries.setdefault(str(r['molecule_id']),[]).append(r)
    con=sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True); lookup={}
    counters={'molecules':len(rows),'measured_library_locks':0,'changed_lists':0,'rank1_changed':0,
              'scored_candidates':0,'candidate_slots':0,'eligible_spectra':0,'unsupported_spectra':0,'db_rows_examined':0}
    records=[]
    for row in rows:
        mid=str(row['molecule_id']); d=details[mid]; smiles=row['smiles'].split(';')
        assert smiles==d['smiles'] and len(smiles)==25
        keys=[marina_identity(s) for s in smiles]; assert None not in keys and len(set(keys))==25
        scores={}; accum={}; counters['candidate_slots']+=len(smiles)
        if d.get('library_lock'):
            counters['measured_library_locks']+=1
        else:
            molecules={s:Chem.MolFromSmiles(s) for s in smiles}; masses=sorted({round(ExactMolWt(m),6) for m in molecules.values()})
            for q in queries.get(mid,[]):
                ad=q.get('adduct')
                if ad not in ('[M+H]+','[M-H]-'): counters['unsupported_spectra']+=1; continue
                counters['eligible_spectra']+=1
                mzs=q.get('ms2_mzs') or []; ints=q.get('ms2_normalized_intensities') or []
                observed=list(zip(mzs,ints))
                for mass in masses:
                    token=(mass,ad)
                    if token not in lookup:
                        tol=max(.003,mass*1e-5)
                        found={}
                        for rid,smi,blob in con.execute('SELECT rowid,smiles,peaks FROM spectra WHERE adduct=? AND mass BETWEEN ? AND ?', (ad,mass-tol,mass+tol)):
                            key=marina_identity(smi)
                            if key is not None:
                                found.setdefault(key,[]).append(json.loads(zlib.decompress(blob)))
                            counters['db_rows_examined']+=1
                        lookup[token]=found
                        if len(lookup)>32: lookup.pop(next(iter(lookup)))
                    for key,predictions in lookup[token].items():
                        if key not in keys: continue
                        vals=[marina_cosine(observed,p,float(q['precursor_mz'])) for p in predictions]
                        vals=[v for v in vals if v is not None]
                        if vals: accum.setdefault(key,{}).setdefault(ad,[]).append(statistics.mean(vals))
            scores={key:statistics.mean(statistics.mean(v) for v in by_ad.values()) for key,by_ad in accum.items()}
            counters['scored_candidates']+=len(scores)
        new=marina_order(smiles,scores,locked=bool(d.get('library_lock')))
        assert sorted(new)==sorted(smiles)
        changed=new!=smiles; counters['changed_lists']+=changed; counters['rank1_changed']+=new[0]!=smiles[0]
        row['smiles']=';'.join(new); d.update(smiles=new,keys=[marina_identity(s) for s in new])
        records.append({'molecule_id':mid,'covered_candidates':len(scores),'changed':changed,
                        'library_lock':bool(d.get('library_lock'))})
    con.close()
    (work/'pre_marina_submission.csv').write_bytes(source)
    (work/'pre_marina_molecule_detail.jsonl').write_bytes(detail_source)
    csv_tmp=work/'marina_submission.tmp'
    with csv_tmp.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['molecule_id','smiles']); writer.writeheader(); writer.writerows(rows)
    detail_tmp=work/'marina_detail.tmp'
    detail_tmp.write_text(''.join(json.dumps(details[str(r['molecule_id'])])+'\n' for r in rows))
    detail_tmp.replace(work/'molecule_detail.jsonl'); csv_tmp.replace(work/'submission.csv')
    report={'status':'APPLIED','source':'Tong et al., MARINA-DB, Zenodo23467495, CC BY-NC4.0',
            'weight':.25,'ranking_rule':'same-formula covered slots only; z(-log(rank+1))+.25z(MARINAcos)',
            'collision_energy_policy':'CE-agnostic auxiliary score; no energy equivalence claimed',
            'counters':counters,'molecules':records,'base_submission_sha256':hashlib.sha256(source).hexdigest(),
            'submission_sha256':hashlib.sha256((work/'submission.csv').read_bytes()).hexdigest(),
            'molecule_detail_sha256':hashlib.sha256((work/'molecule_detail.jsonl').read_bytes()).hexdigest(),
            'quality_tested':False,'gpu_used':False,'official_submission':False}
    (work/'marina_application.json').write_text(json.dumps(report,indent=2)+'\n')
    audit_path=work/'submission_audit.json'
    if audit_path.exists():
        audit=json.loads(audit_path.read_text()); audit.update(submission_sha256=report['submission_sha256'],molecule_detail_sha256=report['molecule_detail_sha256'])
        audit['marina_db']= {k:v for k,v in report.items() if k!='molecules'}
        audit_path.write_text(json.dumps(audit,indent=2)+'\n')
    return report
