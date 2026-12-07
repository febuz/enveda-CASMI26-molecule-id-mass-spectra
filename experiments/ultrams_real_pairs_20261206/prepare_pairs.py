"""Prepare paired real spectra without torch; only exact audited FRESHDEV contexts."""
import argparse,csv,hashlib,json,math
from collections import defaultdict
from pathlib import Path
import h5py
import numpy as np
import polars as pl
from rdkit import Chem,rdBase,RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
from audit_inputs import digest


def binned(peaks):
    out={}
    for m,v in peaks:
        if 0<=m<1500 and v>0:out[int(m/.01)]=max(out.get(int(m/.01),0.),math.sqrt(v))
    norm=math.sqrt(sum(v*v for v in out.values()))
    return {k:v/norm for k,v in out.items()} if norm else {}


def average_bins(spectra):
    out=defaultdict(float)
    for peaks in spectra:
        for k,v in binned(peaks).items():out[k]+=v/len(spectra)
    norm=math.sqrt(sum(v*v for v in out.values()))
    return {k:v/norm for k,v in out.items()} if norm else {}


def prepare_real_pairs():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert str(a.root).startswith('/mnt/') and rdBase.rdkitVersion=='2026.03.3'
    RDLogger.DisableLog('rdApp.*');pilot=a.root/'research_ext/iceberg/pilot';audit=json.loads(a.audit.read_text())
    for f,h in audit['input_sha256'].items():assert digest(pilot/f)==h,f
    for f,h in audit['group_sha256'].items():assert digest(a.root/'src'/f)==h,f
    qs={r['mid']:r for r in json.loads((pilot/'queries.json').read_text()) if r['set']=='FRESHDEV'}
    cs=json.loads((pilot/'cands.json').read_text())
    groups={r['mid']:r for f in audit['group_sha256'] for r in pl.read_parquet(a.root/'src'/f).iter_rows(named=True)}
    needed={i for r in audit['records'] for i in qs[r['mid']]['rows']}
    for r in audit['records']:
        assert groups[r['mid']]['rows'],'No independent truth reference row'
        needed.add(int(groups[r['mid']]['rows'][0]))
    train=Path('/home/knight2/casmi26/data/train.parquet')
    assert digest(train)=='9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
    frame=(pl.scan_parquet(train).with_row_index('_row').filter(pl.col('_row').is_in(sorted(needed)))
           .select('_row','normalized_smiles','precursor_mz','ms2_mzs','ms2_normalized_intensities').collect())
    observed={r['_row']:r for r in frame.iter_rows(named=True)}
    tables={};ambig={}
    for model,f in [('ice','cands_pilot.tsv'),('gl','cands_pilot_glacier.tsv')]:
        rows=list(csv.DictReader((pilot/f).open(),delimiter='\t'));by=defaultdict(set)
        for r in rows:by[r['inchikey']].add((r['smiles'],r['ionization'],r['instrument']))
        tables[model]={(r['smiles'],r['ionization'],r['instrument']):r for r in rows}
        ambig[model]={k for k,v in by.items() if len(v)>1}
    taut=rdMolStandardize.TautomerEnumerator();metric_cache={};spectra={};items=[];duplicates=invalid=label_diff=0
    def metric(smi):
        if smi not in metric_cache:
            mol=Chem.MolFromSmiles(smi)
            if mol is None:metric_cache[smi]=None
            else:
                Chem.RemoveStereochemistry(mol);metric_cache[smi]=Chem.MolToInchiKey(taut.Canonicalize(mol)).split('-')[0]
        return metric_cache[smi]
    def add_spectrum(peaks,precursor):
        if not math.isfinite(float(precursor)) or precursor<=0:return None
        arr=np.asarray([(m,v) for m,v in peaks if math.isfinite(m) and math.isfinite(v) and m>0 and v>0],dtype=np.float32)
        if arr.ndim!=2 or len(arr)<3:return None
        d={'mz':arr[:,0].tolist(),'intensity':arr[:,1].tolist(),'precursor_mz':float(np.float32(precursor))}
        sid=hashlib.sha256(json.dumps(d,sort_keys=True,allow_nan=False).encode()).hexdigest()
        spectra[sid]={'id':sid,**d};return sid
    with h5py.File(pilot/'pred_run/preds.hdf5','r') as hi,h5py.File(pilot/'pred_glacier/preds.hdf5','r') as hg:
        h5={'ice':hi,'gl':hg}
        for ar in audit['records']:
            mid=ar['mid'];q=qs[mid];truth=metric(observed[int(groups[mid]['rows'][0])]['normalized_smiles']);assert truth
            query_ids=[];query_bins=[]
            for rowid in q['rows']:
                row=observed[rowid];assert metric(row['normalized_smiles'])==truth
                peaks=list(zip(row['ms2_mzs'],row['ms2_normalized_intensities']));sid=add_spectrum(peaks,row['precursor_mz'])
                if sid:query_ids.append(sid);query_bins.append(binned(peaks))
            pool=[];seen=set()
            for raw in sorted(cs['FRESHDEV|'+mid],key=lambda r:(-r['score'],r['rank'],r['smiles'])):
                key=metric(raw['smiles'])
                if not key:invalid+=1;continue
                if key in seen:duplicates+=1;continue
                seen.add(key);m=Chem.MolFromSmiles(raw['smiles']);join_smi=Chem.MolToSmiles(m,isomericSmiles=False)
                candidate={'key':key,'smiles':raw['smiles'],'base':float(raw['score']),'truth':key==truth}
                label_diff+=bool(raw['is_truth'])!=candidate['truth']
                for model in ('ice','gl'):
                    candidate[model+'_ids']=[];candidate[model+'_peak_cos']=None
                    lab=tables[model].get((join_smi,q['adduct'],q['fam']))
                    if lab is None or lab['inchikey'] in ambig[model]:continue
                    node=h5[model].get('pred_pilot/ikey '+lab['inchikey']);pred=[]
                    if node is None:continue
                    for ce in (20,35):
                        leaf=node.get('collision '+str(ce))
                        if leaf is None or leaf.attrs.get('adduct')!=q['adduct'] or 'f' not in leaf:break
                        arr=leaf['f'][:];peaks=[(float(v[0]),float(v[1])) for v in arr]
                        sid=add_spectrum(peaks,float(lab['precursor']))
                        if sid is None:break
                        pred.append((sid,peaks))
                    if len(pred)!=2:continue
                    candidate[model+'_ids']=[sid for sid,_ in pred]
                    pv=average_bins([peaks for _,peaks in pred])
                    if query_bins:candidate[model+'_peak_cos']=float(np.mean([sum(v*pv.get(k,0.) for k,v in qb.items()) for qb in query_bins]))
                pool.append(candidate)
            items.append({'mid':mid,'identity':truth,'query_ids':query_ids,'adduct':q['adduct'],'instrument':q['fam'],'candidates':pool})
            print(json.dumps({'stage':'prepared_query','completed':len(items),'candidates':len(pool),'unique_spectra':len(spectra)}),flush=True)
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'spectra.jsonl').open('w') as f:
        for sid in sorted(spectra):f.write(json.dumps(spectra[sid],allow_nan=False)+'\n')
    (a.out/'evaluation.json').write_text(json.dumps(items,allow_nan=False)+'\n')
    report={'scope':'16-style audited FRESHDEV pilot intersection, not production parity','queries':len(items),'identities':len({v['identity'] for v in items}),
        'unique_spectra':len(spectra),'candidate_rows':sum(len(v['candidates']) for v in items),'empty_queries':sum(not v['query_ids'] for v in items),
        'invalid_candidates_removed':invalid,'metric_alias_duplicates_removed':duplicates,'original_label_vs_metric_disagreements':label_diff,
        'audit_sha256':digest(a.audit),'input_sha256':audit['input_sha256'],'train_sha256':digest(train),'source_sha256':digest(__file__),
        'spectra_sha256':digest(a.out/'spectra.jsonl'),'evaluation_sha256':digest(a.out/'evaluation.json'),'labels_enter_encoder':False,
        'rdkit_version':rdBase.rdkitVersion,'pandas_imported':'pandas' in __import__('sys').modules,'holdout_evaluated':False,'model_fit':False}
    assert not report['pandas_imported']
    (a.out/'preparation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':prepare_real_pairs()
