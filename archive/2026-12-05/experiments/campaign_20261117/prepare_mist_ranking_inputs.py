"""Prepare MIST and candidate fingerprints for development and SEALED confirmation.

The two roles contain query observations and candidate structures only. Neither
external nor confirmation labels are opened by this worker.
"""
from pathlib import Path
from functools import lru_cache
import argparse
import collections
import gc
import hashlib
import importlib.util
import json
import math
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors
from mist.data import featurizers
from mist.data.featurizers import assign_subformulae
from mist.data.atlas import morgan4096_packed
from mist.utils import chem_utils
from chemistry_contract_adapter import neutral_mass

MAX_PARENT_FORMULAS=32
MAX_HYPOTHESES=8


def stress_queries(query,kind):
    """Replay the predeclared noise from fresh_confirmation_runner exactly."""
    ids=sorted(query['molecule_id'].to_list(),key=lambda s:hashlib.sha256(s.encode()).hexdigest())[:32]
    rng=np.random.default_rng(202611171);rows=[]
    for row in query.filter(pl.col('molecule_id').is_in(ids)).to_dicts():
        mz=np.array(row['ms2_mzs'],float);v=np.array(row['ms2_normalized_intensities'],float)
        if kind=='mz_5ppm':mz*=1+rng.normal(0,5e-6,len(mz))
        elif kind=='intensity_sigma02':v*=np.exp(rng.normal(0,.2,len(v)))
        elif kind=='weak_peak_drop25':
            keep=np.ones(len(v),bool);keep[np.argsort(v,kind='stable')[:len(v)//4]]=False;mz=mz[keep];v=v[keep]
        else:raise ValueError(kind)
        rows.append({**row,'ms2_mzs':mz.tolist(),'ms2_normalized_intensities':v.tolist()})
    return pl.DataFrame(rows)


@lru_cache(maxsize=40000)
def candidate_properties(smiles):
    mol=Chem.MolFromSmiles(smiles)
    if mol is None:return None
    packed=morgan4096_packed(mol)
    if any(a.GetIsotope() for a in mol.GetAtoms()):return None
    formula=rdMolDescriptors.CalcMolFormula(mol)
    try:dense=chem_utils.formula_to_dense(formula)
    except (ValueError,KeyError):return None
    combinations=math.prod(int(c)+1 for i,c in enumerate(dense) if chem_utils.VALID_ELEMENTS[i]!='H')
    return formula,float(Descriptors.ExactMolWt(mol)),packed,combinations


def observed_peaks(spectrum):
    mz=np.asarray(spectrum['ms2_mzs'],float);v=np.asarray(spectrum['ms2_normalized_intensities'],float)
    keep=np.isfinite(mz)&np.isfinite(v)&(mz>0)&(mz<=spectrum['precursor_mz']+1)&(v>0)
    mz=mz[keep];v=v[keep]
    if not len(v):return None
    v=np.sqrt(v/max(float(v.max()),1e-12));top=np.argsort(-v,kind='stable')[:60]
    return mz[top],v[top]


def make_rows(spectra,panel):
    mass=float(np.median([neutral_mass(r['precursor_mz'],r['adduct']) for r in spectra]))
    formulas=collections.Counter();errors={};properties=[]
    for s in panel['raw_smiles']:
        prop=candidate_properties(s);properties.append(prop)
        if prop is None or prop[3]>200000:continue
        f,m,_,_=prop;formulas[f]+=1;errors[f]=min(errors.get(f,float('inf')),abs(m-mass))
    parents=sorted(formulas,key=lambda f:(errors[f],-formulas[f],f))[:MAX_PARENT_FORMULAS]
    alias={'[M+NH4]+':'[M+H3N+H]+','[M+H-H2O]+':'[M-H2O+H]+'}
    supported=[]
    for r in spectra:
        ion=alias.get(r['adduct'],r['adduct']);peaks=observed_peaks(r)
        if ion in chem_utils.ION_LST and peaks is not None:supported.append((r,ion,peaks))
    outcomes={};quality={}
    for formula in parents:
        tables=[];coverage=[]
        for r,ion,(mz,v) in supported:
            table=assign_subformulae({'cand_form':formula,'cand_ion':ion,
                'output_tbl':{'mz':mz.tolist(),'ms2_inten':v.tolist()}},20.)['output_tbl']
            tables.append(table);coverage.append(sum(table['ms2_inten'])/max(float(v.sum()),1e-12) if table else 0.)
        outcomes[formula]=tables;quality[formula]=float(np.mean(coverage)) if coverage else 0.
    chosen=sorted(parents,key=lambda f:(-quality[f],errors[f],-formulas[f],f))[:MAX_HYPOTHESES] if supported else []
    rows=[];meta=[]
    for slot,f in enumerate(chosen):
        for (r,ion,_),table in zip(supported,outcomes[f]):
            top=np.argsort(-np.asarray(table['ms2_inten']),kind='stable')[:10] if table else []
            fragments=[table['formula'][i] for i in top] if table else [];v=[table['ms2_inten'][i] for i in top] if table else []
            length=len(fragments)+1;forms=np.zeros((11,18),np.int16);ions=np.zeros(11,np.uint8)
            intens=np.zeros(11,np.float32);types=np.zeros(11,np.uint8)
            forms[:length]=[chem_utils.formula_to_dense(s) for s in fragments+[f]]
            ions[:length]=chem_utils.get_ion_idx(ion);intens[:length]=v+[1.];types[length-1]=3
            rows.append((forms,ions,intens,types,length,chem_utils.get_instr_idx(r.get('instrument_type','unknown'))))
            meta.append({'formula_slot':slot,'formula':f,'assigned_intensity_fraction':quality[f],
                         'assigned_fragments':length-1,'parent_mass_error_da':errors[f]})
    by_formula={f:i for i,f in enumerate(chosen)}
    slots=np.array([by_formula.get(p[0],-1) if p else -1 for p in properties],np.int16)
    fingerprints=np.stack([p[2] if p else np.zeros(512,np.uint8) for p in properties])
    if hasattr(featurizers._heavy_formula_space,'cache_clear'):featurizers._heavy_formula_space.cache_clear()
    return rows,meta,slots,fingerprints


def main():
    p=argparse.ArgumentParser()
    for name in ['development','confirmation','queries']:p.add_argument('--'+name,type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--role',choices=['both','development','confirmation','stress'],default='both')
    a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic();all_info={}
    (a.out/'frozen_preparation_plan.json').write_text(json.dumps({'parents_max':32,'retained_formulae_max':8,
        'selection':'assigned spectral intensity fraction, then observed mass error and catalogue frequency',
        'candidate_fp':'Publisher Morgan4096 radius2, little-bit-order packed, no chirality',
        'query_or_formula_labels_read':False,'fresh_confirmation_sealed':True},indent=2))
    roles=[]
    if a.role in ('both','development'):roles.append(('development',a.development/'candidate_panels',a.queries))
    if a.role in ('both','confirmation'):roles.append(('confirmation',a.confirmation/'clean/candidate_panels',a.confirmation/'fresh_queries.parquet'))
    if a.role=='stress':
        for kind in ['mz_5ppm','intensity_sigma02','weak_peak_drop25']:
            roles.append(('confirmation_'+kind,a.confirmation/kind/'candidate_panels',a.confirmation/'fresh_queries.parquet'))
    for role,panel_root,query_path in roles:
        destination=a.out/role;destination.mkdir(exist_ok=True);(destination/'panels').mkdir(exist_ok=True)
        query=pl.read_parquet(query_path)
        if role.startswith('confirmation_'):query=stress_queries(query,role.removeprefix('confirmation_'))
        groups=query.partition_by('molecule_id',maintain_order=True)
        all_rows=[];all_meta=[];coverage=[]
        assert len(list(panel_root.glob('*.parquet')))==len(groups)
        for n,frame in enumerate(sorted(groups,key=lambda f:f['molecule_id'][0]),1):
            mid=frame['molecule_id'][0];panel=pl.read_parquet(panel_root/(mid+'.parquet'))
            rows,meta,slots,fps=make_rows(frame.to_dicts(),panel)
            first=len(all_rows);all_rows.extend(rows)
            all_meta.extend({'molecule_id':mid,'feature_row':first+i,**r} for i,r in enumerate(meta))
            np.savez_compressed(destination/'panels'/(mid+'.npz'),keys=np.asarray(panel['candidate_key'].to_list(),dtype='U'),
                smiles=np.asarray(panel['raw_smiles'].to_list(),dtype='U'),formula_slots=slots,packed_fingerprints=fps,
                base_score=panel['frozen_fusion_score'].to_numpy())
            coverage.append({'molecule_id':mid,'candidate_count':panel.height,'supported_candidates':int((slots>=0).sum()),
                             'feature_rows':len(rows)})
            if n%16==0:print(json.dumps({'role':role,'molecules':n,'total':len(groups),'seconds':time.monotonic()-started}),flush=True)
            gc.collect()
        assert all_rows
        np.savez_compressed(destination/'features.npz',form_vec=np.stack([r[0] for r in all_rows]),
            ion_vec=np.stack([r[1] for r in all_rows]),intens=np.stack([r[2] for r in all_rows]),
            types=np.stack([r[3] for r in all_rows]),num_peaks=np.asarray([r[4] for r in all_rows]),
            instruments=np.asarray([r[5] for r in all_rows]))
        pl.DataFrame(all_meta).write_csv(destination/'feature_rows.csv');pl.DataFrame(coverage).write_csv(destination/'input_coverage.csv')
        all_info[role]={'molecules':len(groups),'feature_rows':len(all_rows)}
        del all_rows,all_meta;candidate_properties.cache_clear();gc.collect()
    report={'status':'passed_label_blind_mist_preparation','roles':all_info,'seconds':time.monotonic()-started,
            'pandas_imported':'pandas' in sys.modules,'query_labels_read':False,'target_fingerprints_read':False,
            'candidate_fingerprints_generated':True,'fresh_scores_viewed':False}
    assert not report['pandas_imported'];(a.out/'mist_ranking_preparation_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)


if __name__=='__main__':main()
