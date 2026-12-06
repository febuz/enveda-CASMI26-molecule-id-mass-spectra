"""Remote CPU exploratory P2 screen; R3DEV only. No production parity or training."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem, rdBase, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize
from network import prepare_spectrum,build_neighbor_graph,rerank_neighbor_tail


def file_sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def bootstrap_delta(frame):
    values=frame.group_by('key').agg(pl.col('delta').mean())['delta'].to_numpy()
    rng=np.random.default_rng(6107)
    boot=np.array([rng.choice(values,len(values),replace=True).mean() for _ in range(4000)])
    return [float(x) for x in np.quantile(boot,[.025,.975])]


def reciprocal_rank(order,labels):
    for r,k in enumerate(order[:25],1):
        if labels[k]:return 1./r
    return 0.


def run_screen():
    ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    assert str(args.root).startswith('/mnt/'),'Remote CPU only'
    assert rdBase.rdkitVersion=='2026.03.3',rdBase.rdkitVersion
    assert 'pandas' not in sys.modules
    start=time.monotonic();RDLogger.DisableLog('rdApp.warning')
    prepared=args.root/'runs/c1_residual_20261201/prepared';prep=json.loads((prepared/'preparation.json').read_text());assert prep['holdout_opened'] is False
    files=sorted(prepared.glob('p[0-9][0-9].parquet'))
    panel=pl.scan_parquet(files).filter(pl.col('cohort')=='R3DEV').collect()
    universe=pl.scan_parquet(sorted(prepared.glob('*_universe.parquet'))).filter(pl.col('cohort')=='R3DEV').unique().collect()
    assert universe.select('cls','key').unique().height==universe.height,'Repeated identity within class would leak between neighbors'
    panel=panel.sort(['_group','baseline','cand_key'],descending=[False,True,False])
    top=panel.group_by('_group',maintain_order=True).head(25)
    wanted=sorted(set(top['cand_key']))
    raw_files=sorted((args.root/'runs/r3/panels').glob('p*/panels/*.parquet'))
    chemistry=(pl.scan_parquet(raw_files).filter(pl.col('cand_key').is_in(wanted)).select('cand_key','cand_smiles').drop_nulls().unique().collect())
    taut=rdMolStandardize.TautomerEnumerator();gen=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=2048,includeChirality=False)
    fps={};bad=set();canonical={}
    for key,smi in chemistry.iter_rows():
        mol=Chem.MolFromSmiles(smi)
        if mol is None:bad.add(key);continue
        Chem.RemoveStereochemistry(mol);mol=taut.Canonicalize(mol)
        actual=Chem.MolToInchiKey(mol).split('-')[0]
        if actual!=key:bad.add(key);continue
        canon=Chem.MolToSmiles(mol)
        if key in canonical and canonical[key]!=canon:bad.add(key);continue
        canonical[key]=canon;fps[key]=gen.GetFingerprint(mol)
    for key in bad:fps.pop(key,None)
    print(json.dumps({'stage':'chemistry','keys':len(fps),'bad_metric_keys':len(bad)}),flush=True)
    mids=set(universe['mid']);groups={}
    for path in sorted((args.root/'runs/r3/panels').glob('p*/groups_*.parquet')):
        for row in pl.read_parquet(path).filter(pl.col('mid').is_in(sorted(mids))).iter_rows(named=True):
            value=sorted(set(row['rows']))
            if row['mid'] in groups:assert groups[row['mid']]==value
            groups[row['mid']]=value
    row_ids=sorted({r for rows in groups.values() for r in rows})
    train=Path('/home/knight2/casmi26/data/train.parquet')
    spectra_rows=(pl.scan_parquet(train).with_row_index('_row').filter(pl.col('_row').is_in(row_ids))
                  .select('_row','precursor_mz','ionization_mode','adduct','ms2_mzs','ms2_normalized_intensities').collect())
    rows={r['_row']:r for r in spectra_rows.iter_rows(named=True)};spectra={};chosen={}
    for mid in sorted(mids):
        for ri in groups.get(mid,[]):
            row=rows.get(ri)
            if row is None or not row['adduct'] or not row['ionization_mode'] or row['ms2_mzs'] is None or row['ms2_normalized_intensities'] is None:continue
            try:spec=prepare_spectrum(row['ms2_mzs'],row['ms2_normalized_intensities'],row['precursor_mz'],row['ionization_mode']+'|'+row['adduct'])
            except (TypeError,ValueError):continue
            if len(spec.mz)>=6:spectra[mid]=spec;chosen[mid]=ri;break
        if mid not in spectra:spectra[mid]=prepare_spectrum([],[],1.,'')
    per_group={str(k[0]):v for k,v in panel.partition_by('_group',as_dict=True).items()}
    records=[];contribution={};edge_counts={}
    for cls in sorted(set(universe['cls'])):
        queries=universe.filter(pl.col('cls')==cls).sort('key').to_dicts()
        keys=[];scores=[];labels=[];spec=[]
        for q in queries:
            frame=per_group.get(q['gid'])
            keys.append(frame['cand_key'].to_list() if frame is not None else [])
            scores.append(frame['baseline'].to_numpy() if frame is not None else np.array([]))
            labels.append(frame['label'].to_numpy() if frame is not None else np.array([],dtype=bool))
            spec.append(spectra[q['mid']])
        graph=build_neighbor_graph(spec)
        orders,audit=rerank_neighbor_tail(keys,scores,fps,graph)
        base=[np.lexsort((np.asarray(k,dtype=str),-s)) for k,s in zip(keys,scores)]
        permutation=np.random.default_rng(6106).permutation(len(spec))
        shuffled_graph=build_neighbor_graph([spec[i] for i in permutation])
        shuffled,shuffled_audit=rerank_neighbor_tail(keys,scores,fps,shuffled_graph)
        for q,b,o,c,y,a,ca in zip(queries,base,orders,shuffled,labels,audit,shuffled_audit):
            assert np.array_equal(o[:2],b[:2]) and np.array_equal(o[25:],b[25:]) and set(o)==set(b)
            assert np.array_equal(c[:2],b[:2]) and np.array_equal(c[25:],b[25:]) and set(c)==set(b)
            before=reciprocal_rank(b,y);after=reciprocal_rank(o,y);control=reciprocal_rank(c,y)
            records.append({'key':q['key'],'cls':cls,'baseline':before,'candidate':after,'control':control,
                'delta':after-before,'control_delta':control-before,'reason':a['reason'],'positions_changed':a.get('positions_changed',0)})
        contribution[cls]={reason:sum(a['reason']==reason for a in audit) for reason in sorted({a['reason'] for a in audit})}
        edge_counts[cls]={'directed_edges':sum(len(e) for e in graph),'queries_with_edges':sum(bool(e) for e in graph),
            'shuffled_directed_edges':sum(len(e) for e in shuffled_graph),'shuffled_scored_queries':sum(a['reason']=='scored' for a in shuffled_audit)}
        print(json.dumps({'stage':cls,'edges':edge_counts[cls],'contribution':contribution[cls]}),flush=True)
    result=pl.DataFrame(records);identity=result.group_by('key').agg(pl.col('baseline','candidate','delta','control_delta').mean())
    classes={c:{'queries':f.height,'baseline_mrr25':float(f['baseline'].mean()),'candidate_mrr25':float(f['candidate'].mean()),
        'delta':float(f['delta'].mean()),'control_delta':float(f['control_delta'].mean()),'ci95':bootstrap_delta(f)}
        for c in sorted(set(result['cls'])) for f in [result.filter(pl.col('cls')==c)]}
    ci=bootstrap_delta(result);delta=float(identity['delta'].mean());control_delta=float(identity['control_delta'].mean())
    green=delta>=.002 and ci[0]>0 and all(c['delta']>=-.002 for c in classes.values()) and delta>control_delta
    report={'scope':'reused reconstructed C1/E5 R3DEV; not production parity, fresh confirmation or official score',
        'status':'eligible_for_fresh_confirmation' if green else 'no_promotion','official_gain_measured':False,
        'queries':result.height,'identities':identity.height,'baseline_identity_mrr25':float(identity['baseline'].mean()),
        'candidate_identity_mrr25':float(identity['candidate'].mean()),'identity_delta':delta,'identity_delta_ci95':ci,
        'shuffled_identity_delta':control_delta,'classes':classes,'contribution':contribution,'graph':edge_counts,
        'queries_changed':int((result['positions_changed']>0).sum()),'top1_top2_and_candidate_set_preserved':True,
        'missing_query_spectra':len(mids)-len(chosen),'valid_chemistry_keys':len(fps),'invalid_or_mismatched_metric_keys':len(bad),
        'source_sha256':{p.name:file_sha(p) for p in (Path(__file__),Path(__file__).with_name('network.py'),Path(__file__).with_name('PREREG.rst'))},
        'preparation_sha256':file_sha(prepared/'preparation.json'),'prepared_sha256':{p.name:file_sha(p) for p in files},
        'selected_query_rows_sha256':hashlib.sha256(json.dumps(chosen,sort_keys=True).encode()).hexdigest(),
        'selected_spectra_sha256':hashlib.sha256(json.dumps(spectra_rows.to_dicts(),sort_keys=True).encode()).hexdigest(),
        'canonical_smiles_sha256':hashlib.sha256(json.dumps(canonical,sort_keys=True).encode()).hexdigest(),
        'holdout_opened':False,'model_fit':False,'pandas_imported':'pandas' in sys.modules,'rdkit_version':rdBase.rdkitVersion,
        'seconds':time.monotonic()-start,'limitations':['First usable spectrum per panel group only','Upstream exposure limits inherited','Exact production parity absent','Raw generator recall unavailable','No taxonomic source inference']}
    assert not report['pandas_imported']
    args.out.mkdir(parents=True,exist_ok=True);result.write_parquet(args.out/'query_results.parquet')
    (args.out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(report,indent=2,allow_nan=False),flush=True)


if __name__=='__main__':run_screen()
