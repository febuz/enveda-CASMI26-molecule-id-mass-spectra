"""Actual ion-aware semiempirical descriptors for known TRAINING structures.

No target/query structure is required at competition inference. Descriptors at
MMFF/UFF geometries are not experimental mechanisms, BDE, PA or free energies.
"""
from pathlib import Path
import argparse,collections,gc,hashlib,importlib.util,json,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import AllChem
from xtb.interface import Calculator,Param,XTBException
BOHR=1.8897261254578281;EV=27.211386245988
TARGETS=['ion_positive_charge_participation','protonation_bond_order_response','neutral_raw_charge_curvature_ev']

def geometry(mol,seed):
    m=Chem.Mol(mol);p=AllChem.ETKDGv3();p.randomSeed=int(seed)%2147483647;p.numThreads=1;p.maxIterations=200
    if AllChem.EmbedMolecule(m,p)!=0:raise ValueError('3D embedding failed')
    if AllChem.MMFFHasAllMoleculeParams(m):status=AllChem.MMFFOptimizeMolecule(m,maxIters=300);method='MMFF94'
    else:status=AllChem.UFFOptimizeMolecule(m,maxIters=300);method='UFF'
    if status!=0:raise ValueError('Classical geometry did not converge')
    return m,np.asarray(m.GetConformer().GetPositions())*BOHR,method

def singlepoint(mol,position,charge):
    z=np.array([a.GetAtomicNum() for a in mol.GetAtoms()],np.int32);electrons=int(z.sum())-charge;spin=electrons%2
    c=Calculator(Param.GFN2xTB,z,position,charge=float(charge),uhf=spin);c.set_verbosity(0);c.set_max_iterations(250)
    r=c.singlepoint();q=r.get_charges();w=r.get_bond_orders();energy=float(r.get_energy())
    assert np.isfinite(energy) and np.isfinite(q).all() and np.isfinite(w).all()
    assert abs(q.sum()-charge)<1e-4 and np.allclose(w,w.T,atol=1e-6)
    del r,c;return {'energy':energy,'charges':q,'wbo':w,'electrons':electrons,'unpaired':spin}

def protonated_states(smiles,max_sites=2):
    base=Chem.MolFromSmiles(smiles)
    if base is None or Chem.GetFormalCharge(base)!=0 or sum(a.GetNumRadicalElectrons() for a in base.GetAtoms()) or len(Chem.GetMolFrags(base))!=1:return None,[]
    base=Chem.AddHs(base)
    if base.GetNumAtoms()>128:return None,[]
    sites=[a.GetIdx() for a in base.GetAtoms() if a.GetAtomicNum() in [7,8,16] and a.GetFormalCharge()==0]
    # Element-diverse trial sites, not a claim about the most populated protomer.
    sites.sort(key=lambda i:({7:0,8:1,16:2}[base.GetAtomWithIdx(i).GetAtomicNum()],i))
    first=[]
    for z in [7,8,16]:
        found=next((i for i in sites if base.GetAtomWithIdx(i).GetAtomicNum()==z),None)
        if found is not None:first.append(found)
    sites=first+[i for i in sites if i not in first];ions=[];seen=set()
    for i in sites:
        rw=Chem.RWMol(base);h=rw.AddAtom(Chem.Atom(1));rw.AddBond(i,h,Chem.BondType.SINGLE);rw.GetAtomWithIdx(i).SetFormalCharge(1);rw.GetAtomWithIdx(i).SetNoImplicit(True)
        try:
            ion=rw.GetMol();Chem.SanitizeMol(ion);sm=Chem.MolToSmiles(ion,isomericSmiles=False)
            if sm in seen:continue
            assert ion.GetNumAtoms()==base.GetNumAtoms()+1 and Chem.GetFormalCharge(ion)==1
            assert sum(a.GetAtomicNum() for a in ion.GetAtoms())-1==sum(a.GetAtomicNum() for a in base.GetAtoms())
            ions.append((i,ion));seen.add(sm)
            if len(ions)==max_sites:break
        except (ValueError,RuntimeError):continue
    return base,ions

def calculate(smiles,seed,rigid_test=False):
    started=time.monotonic();base,ions=protonated_states(smiles)
    if base is None or not ions:raise ValueError('Outside neutral, connected, <=128-atom N/O/S protonation pilot')
    neutral,pos,geo=geometry(base,seed);r0=singlepoint(neutral,pos,0)
    if r0['unpaired']!=0:raise ValueError('Neutral parent is not closed shell')
    plus=singlepoint(neutral,pos,1);minus=singlepoint(neutral,pos,-1)
    curvature=(plus['energy']+minus['energy']-2*r0['energy'])*EV
    bonds=[(b.GetBeginAtomIdx(),b.GetEndAtomIdx()) for b in base.GetBonds() if b.GetBeginAtom().GetAtomicNum()>1 and b.GetEndAtom().GetAtomicNum()>1]
    if not bonds:raise ValueError('No heavy bonds')
    values=[];details=[];failures=[];invariance=None
    for number,(site,ion) in enumerate(ions):
        try:
            im,ip,gm=geometry(ion,seed+number+101);ri=singlepoint(im,ip,1);assert ri['unpaired']==0 and ri['electrons']==r0['electrons']
            positive=np.maximum(ri['charges'],0.);participation=float(positive.sum()**2/(len(positive)*max(float(positive@positive),1e-20)))
            response=max(float(r0['wbo'][i,j]-ri['wbo'][i,j]) for i,j in bonds)
            if rigid_test and invariance is None:
                rotation=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
                moved=singlepoint(im,ip@rotation+np.array([.3,-.4,.7]),1)
                invariance={'energy_abs_hartree':abs(moved['energy']-ri['energy']),'max_charge_error':float(abs(moved['charges']-ri['charges']).max())}
                assert invariance['energy_abs_hartree']<1e-5 and invariance['max_charge_error']<1e-4
            values.append([participation,response,curvature]);details.append({'site':site,'energy_hartree':ri['energy'],'positive_charge_participation':participation,
                'max_heavy_bond_order_response':response,'charge_sum':float(ri['charges'].sum()),'closed_shell':True,'geometry':gm})
        except (RuntimeError,ValueError,AssertionError,XTBException) as e:failures.append({'site':site,'error_type':type(e).__name__,'error':str(e)[:180]})
    if not values:raise ValueError('No ion state converged')
    average=np.mean(values,axis=0);assert np.isfinite(average).all()
    return {**dict(zip(TARGETS,average.tolist())),'geometry':geo,'valid_protomers':len(values),'attempted_protomers':len(ions),
        'protomer_electronic_energy_span_ev':float(np.ptp([d['energy_hartree'] for d in details]))*EV,'protomer_details':details,
        'protomer_failures':failures,'rigid_invariance':invariance,'seconds':time.monotonic()-started}

def main():
    p=argparse.ArgumentParser();p.add_argument('--parents',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=True);start=time.monotonic()
    assert Path('/kaggle/working').exists() or Path('/content').exists(),'Remote only'
    fixtures=[]
    for i,s in enumerate(['CCO','c1ccncc1','NCC(=O)O']):fixtures.append(calculate(s,20261118+i,rigid_test=True))
    frame=pl.read_parquet(a.parents);selected=[];quota={'train':512,'development':128,'validation':128}
    for role,n in quota.items():
        groups=[g.sort('metric_key').to_dicts() for g in frame.filter(pl.col('role')==role).partition_by('ring_family',maintain_order=True)]
        cursor=[0]*len(groups);picked=0
        while picked<n:
            progress=False
            for j,g in enumerate(groups):
                while cursor[j]<len(g):
                    row=g[cursor[j]];cursor[j]+=1;m=Chem.MolFromSmiles(row['normalized_smiles'])
                    if m is None or Chem.GetFormalCharge(m)!=0 or m.GetNumHeavyAtoms()>60 or Chem.AddHs(m).GetNumAtoms()>128:continue
                    selected.append(row);picked+=1;progress=True;break
                if picked==n:break
            if not progress:break
    assert len(selected)>500
    pools={r:[x for x in selected if x['role']==r] for r in quota};selected=[]
    while any(pools.values()):
        for role in ['train','train','train','train','development','validation']:
            if pools[role]:selected.append(pools[role].pop(0))
    cache=a.out/'per_parent_quantum';cache.mkdir(exist_ok=True);rows=[];failures=[]
    for number,parent in enumerate(selected):
        try:
            seed=int(hashlib.sha256(parent['metric_key'].encode()).hexdigest()[:8],16)%2147483647
            value=calculate(parent['normalized_smiles'],seed)
            (cache/(parent['metric_key']+'.json')).write_text(json.dumps(value,indent=2,allow_nan=False))
            rows.append({k:parent[k] for k in ['metric_key','role','scaffold_group','ring_family']}|{k:value[k] for k in TARGETS}|{'valid_protomers':value['valid_protomers']})
        except (RuntimeError,ValueError,AssertionError,XTBException) as e:failures.append({'metric_key':parent['metric_key'],'role':parent['role'],'error_type':type(e).__name__,'error':str(e)[:180]})
        if number%32==0:print(json.dumps({'attempted':number+1,'converged':len(rows),'seconds':time.monotonic()-start}),flush=True)
        if time.monotonic()-start>3000:break
        gc.collect()
    data=pl.DataFrame(rows);assert data.filter(pl.col('role')=='train').height>=128 and data.filter(pl.col('role')=='development').height>=32 and data.filter(pl.col('role')=='validation').height>=32
    thresholds={t:float(data.filter(pl.col('role')=='train')[t].median()) for t in TARGETS}
    for t in TARGETS:data=data.with_columns((pl.col(t)>=thresholds[t]).cast(pl.Int32).alias('label_'+t))
    data.write_parquet(a.out/'quantum_regime_labels.parquet',compression='zstd')
    report={'status':'completed_actual_ion_quantum_labels','targets':TARGETS,'thresholds_from_training_only':thresholds,'attempted':len(selected),'converged':len(rows),
        'roles':{r:data.filter(pl.col('role')==r).height for r in quota},'failures':failures,'fixture_checks':fixtures,
        'method':'GFN2-xTB single points on deterministic ETKDG/MMFF94 or UFF geometries; neutral +/- charge controls and explicit [M+H]+ protomers',
        'ensemble':'Equal descriptor averages over up to2 valid N/O/S protonation sites, not Boltzmann population estimates',
        'not_claimed':['experimental fragmentation mechanism','BDE','proton affinity','free energy','calibrated IP/EA','true experimental hardness'],
        'new_query_ground_truth_needed_at_inference':False,'new_model_accuracy_measured':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start}
    (a.out/'quantum_labels_report.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k not in ['failures','fixture_checks']},indent=2),flush=True)
if __name__=='__main__':main()
