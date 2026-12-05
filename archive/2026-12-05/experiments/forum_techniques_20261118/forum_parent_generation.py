"""A bounded generation-coverage experiment, not ranked identification accuracy."""
from pathlib import Path
from functools import lru_cache
from itertools import combinations
import argparse,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem,DataStructs,RDLogger
from rdkit.Chem import rdFingerprintGenerator,rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from numeric_contract import neutral_mass
assert rdkit.__version__=='2026.03.3'
RDLogger.DisableLog('rdApp.*');GEN=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)


@lru_cache(maxsize=100000)
def key(s):
    m=Chem.MolFromSmiles(s)
    if m is None:return None
    Chem.RemoveStereochemistry(m);return Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(m))[:14]


def ring_systems(mol):
    systems=[]
    for ring in mol.GetRingInfo().AtomRings():
        group=set(ring);remaining=[]
        for old in systems:
            if old&group:group|=old
            else:remaining.append(old)
        # Iterate in case the new ring bridges two earlier systems.
        changed=True
        while changed:
            changed=False;rest=[]
            for old in remaining:
                if old&group:group|=old;changed=True
                else:rest.append(old)
            remaining=rest
        systems=remaining+[group]
    return systems


@lru_cache(maxsize=2000)
def generate(smiles):
    mol=Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumAtoms()>60 or Chem.GetFormalCharge(mol)!=0:return []
    formula=rdMolDescriptors.CalcMolFormula(mol);origin=key(smiles)
    systems=ring_systems(mol);attachments=[]
    for si,system in enumerate(systems):
        for b in mol.GetBonds():
            i,j=b.GetBeginAtomIdx(),b.GetEndAtomIdx()
            if b.IsInRing() or b.GetBondType()!=Chem.BondType.SINGLE:continue
            if (i in system)==(j in system):continue
            r,x=(i,j) if i in system else (j,i);attachments.append((si,r,x))
    out={}
    def add(rw):
        try:
            candidate=rw.GetMol();Chem.SanitizeMol(candidate)
            if rdMolDescriptors.CalcMolFormula(candidate)!=formula:return
            s=Chem.MolToSmiles(candidate,isomericSmiles=False);k=key(s)
            if k and k!=origin and k not in out:out[k]=(s,float(rdMolDescriptors.CalcExactMolWt(candidate)))
        except (RuntimeError,ValueError):pass
    for si,r,x in attachments:
        for target in sorted(systems[si]):
            a=mol.GetAtomWithIdx(target)
            if target==r or a.GetAtomicNum()!=mol.GetAtomWithIdx(r).GetAtomicNum() or a.GetFormalCharge()!=0 or a.GetTotalNumHs()<1:continue
            rw=Chem.RWMol(mol);rw.RemoveBond(r,x);rw.AddBond(target,x,Chem.BondType.SINGLE);add(rw)
            if len(out)>=80:return [(k,*v) for k,v in out.items()]
    for (sa,ra,xa),(sb,rb,xb) in combinations(attachments,2):
        if sa!=sb or ra==rb or len({ra,rb,xa,xb})<4:continue
        rw=Chem.RWMol(mol);rw.RemoveBond(ra,xa);rw.RemoveBond(rb,xb)
        rw.AddBond(rb,xa,Chem.BondType.SINGLE);rw.AddBond(ra,xb,Chem.BondType.SINGLE);add(rw)
        if len(out)>=80:break
    return [(k,*v) for k,v in out.items()]


def diverse_indices(strings):
    fps=[GEN.GetFingerprint(Chem.MolFromSmiles(s)) for s in strings];chosen=[0]
    while len(chosen)<min(20,len(strings)):
        candidates=[i for i in range(len(strings)) if i not in chosen]
        next_=max(candidates,key=lambda i:(min(1-DataStructs.TanimotoSimilarity(fps[i],fps[j]) for j in chosen),-i));chosen.append(next_)
    return chosen


def main():
    p=argparse.ArgumentParser()
    for n in ['external','benchmark','out','plan']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic();plan=json.loads(a.plan.read_text())
    (a.out/'preregistered_plan.json').write_text(json.dumps(plan,indent=2))
    base=pl.read_csv(a.external/'inference/submission.csv');by_id=dict(base.select('molecule_id','smiles').iter_rows())
    ids=sorted(by_id,key=lambda m:hashlib.sha256(('20261118'+m).encode()).hexdigest())[:64]
    query=pl.read_parquet(a.benchmark/'external_measured_queries.parquet').filter(pl.col('molecule_id').is_in(ids));groups={g['molecule_id'][0]:g.to_dicts() for g in query.partition_by('molecule_id')}
    allkeys=pl.read_parquet(a.external/'inference/inference_features.parquet',columns=['molecule_id','candidate_key']).filter(pl.col('molecule_id').is_in(ids))
    full={g['molecule_id'][0]:set(g['candidate_key']) for g in allkeys.partition_by('molecule_id')}
    sets={};baseline={};records=[]
    for number,mid in enumerate(ids,1):
        ss=by_id[mid].split(';');baseline[mid]={key(s) for s in ss};mass=np.nanmedian([neutral_mass(r['precursor_mz'],r['adduct']) for r in groups[mid]]);tol=max(.003,30e-6*mass)
        parents={s:[(k,v,m) for k,v,m in generate(s) if abs(m-mass)<=tol and k not in baseline[mid]] for s in ss}
        indices={'top6':list(range(min(6,len(ss)))),'top12':list(range(min(12,len(ss)))),'top20':list(range(min(20,len(ss)))),'diverse20_of_top25':diverse_indices(ss)}
        for name,ix in indices.items():
            pool={k:s for i in ix for k,s,m in parents[ss[i]]};sets[mid,name]=set(pool)
            for k,s in pool.items():records.append({'molecule_id':mid,'setting':name,'metric_key':k,'smiles':s})
        assert sets[mid,'top6']<=sets[mid,'top12']<=sets[mid,'top20']
        if number%8==0:print(json.dumps({'generated_identities':number,'seconds':time.monotonic()-started,'labels_opened':False}),flush=True)
    if records:pl.DataFrame(records).write_parquet(a.out/'generated_candidate_sets.parquet',compression='zstd')
    # All candidate generation is frozen before truth is opened.
    truth=dict(pl.read_parquet(a.benchmark/'external_labels.parquet').select('molecule_id','truth_key').iter_rows())
    rows=[]
    for mid in ids:
        t=truth[mid];r={'molecule_id':mid,'baseline_top25_contains':t in baseline[mid],'baseline_full_panel_contains':t in full[mid]}
        for name in ['top6','top12','top20','diverse20_of_top25']:
            r[name+'_extra_count']=len(sets[mid,name]);r[name+'_generated_truth']=t in sets[mid,name];r[name+'_union_truth']=t in baseline[mid]|sets[mid,name]
        rows.append(r)
    data=pl.DataFrame(rows);data.write_csv(a.out/'generation_per_identity.csv');basev=data['baseline_top25_contains'].to_numpy().astype(float)
    rng=np.random.default_rng(20261118);boot=rng.integers(len(ids),size=(4000,len(ids)));settings={}
    for name in ['top6','top12','top20','diverse20_of_top25']:
        found=data[name+'_generated_truth'].to_numpy();union=data[name+'_union_truth'].to_numpy().astype(float);delta=union-basev
        settings[name]={'new_targets_recovered':int(found.sum()),'new_targets_absent_from_full_panel':int((found&~data['baseline_full_panel_contains'].to_numpy()).sum()),
            'union_coverage':float(union.mean()),'coverage_delta':float(delta.mean()),'paired_coverage_delta_ci95':np.quantile(delta[boot].mean(1),[.025,.975]).tolist(),
            'median_extra_candidates':float(data[name+'_extra_count'].median()),'total_extra_candidates':int(data[name+'_extra_count'].sum())}
    report={'status':'passed_generation_coverage_probe','molecules':len(ids),'settings':settings,'baseline_top25_coverage':float(basev.mean()),
        'baseline_full_panel_coverage':float(data['baseline_full_panel_contains'].mean()),'scope':plan['sample'],'ranked_mrr_measured':False,
        'unknown_truth_formula_used':False,'labels_read_after_generation':True,'hidden_test_or_fresh_confirmation_accessed':False,'fitting_performed':False,
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started,'production_promoted':False,'limits':plan['limits']}
    assert not report['pandas_imported'];(a.out/'generation_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
    generate.cache_clear();gc.collect()


if __name__=='__main__':main()
