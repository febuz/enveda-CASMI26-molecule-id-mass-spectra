"""Remote read-only context and coverage audit before any UltraMS quality test."""
import argparse,csv,hashlib,json
from collections import defaultdict
from pathlib import Path
import h5py
import polars as pl
from rdkit import Chem,rdBase,RDLogger


def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def audit_inputs():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert str(a.root).startswith('/mnt/'),'Remote audit only'
    assert rdBase.rdkitVersion=='2026.03.3';RDLogger.DisableLog('rdApp.*')
    pilot=a.root/'research_ext/iceberg/pilot';assert pilot.name=='pilot'
    files=['queries.json','queries_glacier.json','cands.json','cands_glacier.json','cands_pilot.tsv','cands_pilot_glacier.tsv','msg_inchikey14.txt','pred_run/preds.hdf5','pred_glacier/preds.hdf5']
    q={m:{v['mid']:v for v in json.loads((pilot/f).read_text()) if v['set']=='FRESHDEV'} for m,f in [('ice','queries.json'),('gl','queries_glacier.json')]}
    candidates={m:json.loads((pilot/f).read_text()) for m,f in [('ice','cands.json'),('gl','cands_glacier.json')]}
    groups={row['mid']:row for f in ['groups_eval0.parquet','groups_eval1.parquet'] for row in pl.read_parquet(a.root/'src'/f).iter_rows(named=True)}
    msg=set((pilot/'msg_inchikey14.txt').read_text().split())
    tables={m:list(csv.DictReader((pilot/f).open(),delimiter='\t')) for m,f in [('ice','cands_pilot.tsv'),('gl','cands_pilot_glacier.tsv')]}
    maps={};ambiguous={};context_counts={};key_lookup={}
    for m,tab in tables.items():
        by_key=defaultdict(set);lookup={}
        for r in tab:
            context=(r['smiles'],r['ionization'],r['instrument']);by_key[r['inchikey']].add(context);lookup[context]=r
        ambiguous[m]={k for k,v in by_key.items() if len(v)>1};maps[m]=lookup;key_lookup[m]=by_key
        context_counts[m]={'tsv_rows':len(tab),'unique_hdf5_identity_keys':len(by_key),'keys_with_multiple_contexts':len(ambiguous[m])}
    records=[];spectra_needed=set();pred_needed=set();excluded=[]
    with h5py.File(pilot/'pred_run/preds.hdf5','r') as hi,h5py.File(pilot/'pred_glacier/preds.hdf5','r') as hg:
        h5={'ice':hi,'gl':hg}
        for mid in sorted(set(q['ice'])&set(q['gl'])):
            qi=q['ice'][mid];qg=q['gl'][mid];g=groups.get(mid)
            if g is None or g['key'] in msg:continue
            if qi['rows']!=qg['rows'] or qi['adduct']!=qg['adduct'] or qi['fam']!=qg['fam']:
                excluded.append({'mid':mid,'key':g['key'],'reason':'query_context_differs'});continue
            c=candidates['ice'].get('FRESHDEV|'+mid,[]);cg=candidates['gl'].get('FRESHDEV|'+mid,[])
            if [(x['smiles'],x['score']) for x in c]!=[(x['smiles'],x['score']) for x in cg]:
                excluded.append({'mid':mid,'key':g['key'],'reason':'candidate_pools_differ'});continue
            good=0;bad=defaultdict(int)
            for row in c:
                for model in ('ice','gl'):
                    mol=Chem.MolFromSmiles(row['smiles'])
                    if mol is None:bad[model+'_invalid_smiles']+=1;continue
                    context=(Chem.MolToSmiles(mol,isomericSmiles=False),qi['adduct'],qi['fam']);lab=maps[model].get(context)
                    if lab is None:bad[model+'_no_tsv_match']+=1;continue
                    if lab['inchikey'] in ambiguous[model]:bad[model+'_ambiguous_identity_context']+=1;continue
                    node=h5[model].get('pred_pilot/ikey '+lab['inchikey'])
                    if node is None:bad[model+'_no_prediction']+=1;continue
                    available=True
                    for ce in (20,35):
                        leaf=node.get('collision '+str(ce))
                        if leaf is None:bad[model+'_missing_ce']+=1;available=False;break
                        if leaf.attrs.get('adduct')!=qi['adduct']:bad[model+'_adduct_mismatch']+=1;available=False;break
                        if 'f' not in leaf or leaf['f'].shape[0]<3:bad[model+'_insufficient_peaks']+=1;available=False;break
                    if available:good+=1;pred_needed.add((model,lab['inchikey']))
            spectra_needed.update(qi['rows'])
            records.append({'mid':mid,'key':g['key'],'candidates':len(c),'valid_model_candidate_pairs':good,'rejected':dict(bad),'query_spectra':len(qi['rows'])})
    report={'scope':'FRESHDEV intersection of old cached ICE/GL pilots, excludes MSG raw identity keys; no NP-DEV/BLIND evaluation',
        'source_sha256':digest(__file__),'input_sha256':{f:digest(pilot/f) for f in files},
        'group_sha256':{f:digest(a.root/'src'/f) for f in ['groups_eval0.parquet','groups_eval1.parquet']},
        'cached_context_inventory':context_counts,'queries':len(records),'identities':len({r['key'] for r in records}),
        'non_msg_common_mid_denominator':len(records)+len(excluded),'excluded_unpaired_queries':excluded,
        'candidate_rows':sum(r['candidates'] for r in records),'valid_model_candidate_pairs':sum(r['valid_model_candidate_pairs'] for r in records),
        'unique_prediction_contexts':len(pred_needed),'query_spectra':len(spectra_needed),'records':records,
        'labels_used':False,'model_fit':False,'model_forward':False,'gpu_used':False,'official_gain_measured':False,
        'limitations':['Raw MSG key exclusion only, no full canonical exposure clearance','Cached CE20/35 not measured per-spectrum CE','Instrument is TSV-bound and not stored in HDF5 leaf; ambiguous identities rejected','No production baseline parity']}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':audit_inputs()
