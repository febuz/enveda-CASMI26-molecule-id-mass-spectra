"""Remote CPU behavioral contracts for exact structures and inverse mass joins."""
import json
import sys
import tempfile
import subprocess
from pathlib import Path
import polars as pl
from rdkit import RDLogger
from factory import (factory_select_panel,factory_run_shards,factory_match_queries,
                     factory_describe, factory_digest, ADDUCTS, DESCRIPTOR_SCHEMA)
from forward_benchmark import fiora_parse_mgf, fiora_benchmark

RDLogger.DisableLog('rdApp.*')
checks={}
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    smiles=['C[C@H](O)C(=O)O','C[C@@H](O)C(=O)O','CC(O)C(=O)O',
            'F/C=C/F','F/C=C\\F','CCO','OCC','[13CH3]CO','CC(=O)O','invalid_smiles']
    source=root/'source.parquet'
    pl.DataFrame({'smiles':smiles,'mass':[90.,90.,90.,64.,64.,46.,46.,47.,60.,60.]}).write_parquet(source)
    a=factory_select_panel(source,root/'a.parquet',n=10,min_mass=1,max_mass=1200)
    b=factory_select_panel(source,root/'b.parquet',n=10,min_mass=1,max_mass=1200)
    checks['deterministic_panel']=a['panel_sha256']==b['panel_sha256']
    r0=factory_run_shards(root/'a.parquet',root/'run',workers=2,worker_id=0,shard_size=2,include_metric=True)
    r1=factory_run_shards(root/'a.parquet',root/'run',workers=2,worker_id=1,shard_size=2,include_metric=True)
    files=list((root/'run').glob('worker-*/structures-*.parquet'))
    structures=pl.concat([pl.read_parquet(p) for p in files]).sort('source_row_id')
    checks['partition_no_loss_no_overlap']=structures.height==10 and structures['source_row_id'].n_unique()==10
    checks['raw_smiles_exact']=structures['source_smiles'].to_list()==smiles
    checks['invalid_row_retained']=r0['failed']+r1['failed']==1 and structures.filter(pl.col('status')=='failed').height==1
    rec=structures.to_dicts()
    checks['enantiomer_full_keys_distinct']=rec[0]['representation_key']!=rec[1]['representation_key'] and rec[0]['structure_key']!=rec[1]['structure_key']
    checks['enantiomer_metric_equal']=rec[0]['metric_key']==rec[1]['metric_key']
    checks['chiral_fp_distinct']=rec[0]['morgan4096_chiral']!=rec[1]['morgan4096_chiral'] and rec[0]['morgan4096']==rec[1]['morgan4096']
    checks['ez_distinct']=rec[3]['representation_key']!=rec[4]['representation_key'] and rec[3]['metric_key']==rec[4]['metric_key']
    checks['unknown_stereo_remains_unknown']=rec[2]['unassigned_atom_centres']==1 and rec[2]['assigned_atom_centres']==0
    checks['isotope_preserved']=rec[7]['isotopic_atoms']==1 and rec[7]['representation_key']!=rec[5]['representation_key']
    checks['atom_order_same_representation']=rec[5]['representation_key']==rec[6]['representation_key']
    checks['packed_fingerprints_512bytes']=all(len(r['morgan4096'])==512 for r in rec if r['status']=='ok')
    r=factory_run_shards(root/'a.parquet',root/'run',workers=2,worker_id=0,shard_size=2,include_metric=True)
    checks['resume_reuses_valid_shards']=r['new_rows']==0 and r['new_structures_per_second']==0 and r['reused_shards']==r0['shards']
    checks['descriptor_not_forward']=r['forward_spectra']==0 and r['forward_status']=='not_generated' and r['stability_status']=='not_measured'
    before=[factory_digest(p) for p in files]
    try:
        factory_run_shards(root/'a.parquet',root/'run',workers=2,worker_id=0,shard_size=3,include_metric=True)
        checks['resume_rejects_reconfiguration']=False
    except ValueError:
        checks['resume_rejects_reconfiguration']=before==[factory_digest(p) for p in files]
    mass=rec[0]['exact_mass'];queries=pl.DataFrame({'query_id':['id1'],'precursor_mz':[mass+ADDUCTS['[M+H]+'][1]],'adduct':['[M+H]+'],'formula':[rec[0]['formula']]})
    hits=factory_match_queries(structures,queries,ppm=5)
    checks['reverse_join_preserves_stereo_variants']=set(hits['source_row_id'])=={0,1,2}
    absent=factory_match_queries(structures,queries.with_columns(pl.lit('C999H999').alias('formula')))
    checks['formula_constraint']=absent.is_empty()
    for adduct in ('[M-H]-','[M+Na]+','[M+K]+','[M+2H]2+','[M-2H2O+H]+','[M-H2O-H]-'):
        charge,delta=ADDUCTS[adduct]
        q=queries.with_columns(pl.lit((mass+delta)/charge).alias('precursor_mz'),pl.lit(adduct).alias('adduct'))
        checks['adduct_'+adduct]=set(factory_match_queries(structures,q)['source_row_id'])=={0,1,2}
    distant=queries.with_columns((pl.col('precursor_mz')*1.001).alias('precursor_mz'))
    checks['ppm_excludes_distant']=factory_match_queries(structures,distant).is_empty()
    try:
        factory_match_queries(structures,queries.with_columns(pl.lit('SECRET').alias('inchikey14')))
        checks['query_truth_rejected']=False
    except ValueError:checks['query_truth_rejected']=True
    try:
        factory_match_queries(structures,queries.with_columns(pl.lit('unknown').alias('adduct')))
        checks['unknown_adduct_rejected']=False
    except ValueError:checks['unknown_adduct_rejected']=True
    mgf=root/'parse.mgf';mgf.write_text('BEGIN IONS\nTITLE=id1\n30 12\nEND IONS\n')
    checks['mgf_peak_values_preserved']=fiora_parse_mgf(mgf)=={'id1':[(30.,12.)]}
    for tag,text in [('truncated','BEGIN IONS\nTITLE=a\n30 12\n'),
                     ('duplicate','BEGIN IONS\nTITLE=a\n30 12\nEND IONS\nBEGIN IONS\nTITLE=a\nEND IONS\n'),
                     ('nonfinite','BEGIN IONS\nTITLE=a\nnan 12\nEND IONS\n')]:
        mgf.write_text(text)
        try:fiora_parse_mgf(mgf);checks['mgf_reject_'+tag]=False
        except ValueError:checks['mgf_reject_'+tag]=True
    # Synthetic CLI only tests invocation, provenance binding, parsing and resume.
    # Its numbers are NOT a FIORA, GPU, stability or spectral-quality result.
    model=root/'fixture_model';model.mkdir()
    subprocess.run(['git','init','-q',str(model)],check=True)
    subprocess.run(['git','-C',str(model),'-c','user.name=CPU fixture','-c','user.email=fixture@example.invalid',
                    'commit','-q','--allow-empty','-m','synthetic fixture only'],check=True)
    checkpoint=model/'fixture.pt';checkpoint.write_bytes(b'not a real checkpoint')
    params=model/'fixture_params.json';params.write_text('{}')
    cli=model/'predict';cli.write_text('''#!/usr/bin/env python3
import csv,sys
from pathlib import Path
args=sys.argv; inp=Path(args[args.index('-i')+1]);out=Path(args[args.index('-o')+1])
out.write_text(''.join('BEGIN IONS\\nTITLE='+r['Name']+'\\n30 12\\nEND IONS\\n' for r in csv.DictReader(inp.open())))
''');cli.chmod(0o700)
    manifest={'checkpoint':str(checkpoint),'params':str(params),'entrypoint':str(cli),'repo':str(model),
              'revision':subprocess.check_output(['git','-C',str(model),'rev-parse','HEAD'],text=True).strip(),
              'licence':'synthetic fixture only','source_review_ref':'CPU contract; not an approved production model'}
    for key in ('checkpoint','params','entrypoint'):manifest[key+'_sha256']=factory_digest(manifest[key])
    manifest_path=root/'model_manifest.json';manifest_path.write_text(json.dumps(manifest))
    conditions=[{'adduct':'[M+H]+','ce_ev':20.},{'adduct':'[M-H]-','ce_ev':40.}]
    fw=fiora_benchmark(files,root/'forward',manifest_path,conditions,chunk_size=3,device='cpu')
    expected=structures.filter((pl.col('status')=='ok')&(pl.col('formal_charge')==0)&(pl.col('components')==1))['representation_key'].n_unique()
    checks['forward_cli_exact_request_coverage']=fw['requested_spectra']==expected*2 and fw['ok_spectra']==expected*2 and fw['missing_or_empty']==0
    again=fiora_benchmark(files,root/'forward',manifest_path,conditions,chunk_size=3,device='cpu')
    checks['forward_resume']=again['new_requests']==0 and again['reused_shards']>0
    checkpoint.write_bytes(b'changed')
    try:
        fiora_benchmark(files,root/'forward',manifest_path,conditions,chunk_size=3,device='cpu')
        checks['forward_reject_model_change']=False
    except ValueError:checks['forward_reject_model_change']=True
    shard=next((root/'run/worker-00-of-02').glob('structures-*.parquet'))
    with shard.open('ab') as handle:handle.write(b'corrupt')
    try:
        factory_run_shards(root/'a.parquet',root/'run',workers=2,worker_id=0,shard_size=2,include_metric=True)
        checks['corrupt_completed_shard_rejected']=False
    except ValueError:checks['corrupt_completed_shard_rejected']=True
    deferred=factory_run_shards(root/'a.parquet',root/'deferred',shard_size=3)
    d=pl.concat([pl.read_parquet(p) for p in (root/'deferred').glob('worker-*/structures-*.parquet')]).sort('source_row_id')
    checks['metric_deferred_by_default']=d['metric_key'].null_count()==d.height and deferred['binding']['metric_mode'].startswith('deferred')
    compare=[c for c in structures.columns if c not in ('metric_key',)]
    checks['deferred_full_structures_equal']=d.select(compare).equals(structures.select(compare))
    checks['no_pandas']='pandas' not in sys.modules

report={'checks':checks,'passed':all(checks.values()),'passed_count':sum(checks.values()),'total':len(checks),
        'worker_sha256':factory_digest(Path(__file__).with_name('factory.py')),
        'scope':'CPU contract; fixture chemistry, identity retention, reverse mass join, synthetic CLI adapter; no spectral-quality or GPU result'}
Path('contract_report.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2),flush=True)
raise SystemExit(0 if report['passed'] else 1)
