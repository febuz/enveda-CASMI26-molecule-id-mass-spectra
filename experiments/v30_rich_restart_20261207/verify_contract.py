"""Remote CPU chemistry/retention fixtures. No training or quality claim."""
import hashlib
import json
from pathlib import Path
import polars as pl
from rdkit import Chem, rdBase
from identities import identities, research_fingerprints
from retention import model_context, write_sidecar, validate_sidecar
from query_context import write_query_context
from source_annotations import bind_variant

OUT=Path('/kaggle/working')
checks={}

def check(name,condition):
    checks[name]=bool(condition)
    if not condition:
        raise AssertionError(name)


def main():
    a='N[C@H](C)C(=O)O';b='N[C@@H](C)C(=O)O'
    left,free_l,rich_l=research_fingerprints(a)
    right,free_r,rich_r=research_fingerprints(b)
    check('enantiomers_metric_equal',left['metric_key']==right['metric_key'])
    check('enantiomers_representation_distinct',left['representation_key']!=right['representation_key'])
    check('enantiomers_structure_distinct',left['structure_key']!=right['structure_key'])
    check('legacy_fingerprint_equal',(free_l==free_r).all())
    check('rich_fingerprint_distinct',not (rich_l==rich_r).all())
    mol=Chem.MolFromSmiles(a)
    reordered=Chem.MolToSmiles(Chem.RenumberAtoms(mol,list(reversed(range(mol.GetNumAtoms())))),canonical=False,isomericSmiles=True)
    check('atom_order_invariant',identities(reordered)['representation_key']==left['representation_key'])
    ez=[identities(s) for s in ('F/C=C/F','F/C=C\\F')]
    check('ez_metric_equal',ez[0]['metric_key']==ez[1]['metric_key'])
    check('ez_representations_distinct',ez[0]['representation_key']!=ez[1]['representation_key'])
    check('ez_annotation_available',all(r['stereo_bond_count']==1 for r in ez))
    taut=[identities(s) for s in ('Oc1ccccn1','O=c1cccc[nH]1')]
    check('tautomer_metric_equal',taut[0]['metric_key']==taut[1]['metric_key'])
    check('tautomer_representations_distinct',taut[0]['representation_key']!=taut[1]['representation_key'])
    unknown=identities('NC(C)C(=O)O')
    check('unassigned_stereo_not_invented',unknown['assigned_atom_centres']==0 and unknown['unassigned_atom_centres']==1)
    frame=pl.DataFrame({'gid':['g']*3,'cand_key':[left['metric_key']]*3,
                        'cand_smiles':[a,b,None],'original_smiles':[None,None,None],
                        'label':[1,1,0],'key':['hidden-label']*3,
                        'baseline':[.9,.8,.7],'adduct':['[M+H]+']*3,
                        'collision_energy':[0.,20.,None],
                        'collision_energy_units':['eV','NCE',None],
                        'instrument_type':['Orbitrap','timsTOF',None]})
    original=frame.clone()
    path=OUT/'fixture_retention.parquet'
    report=write_sidecar(frame,path,[{'source':'synthetic fixture','sha256':'a'*64}])
    saved=pl.read_parquet(path)
    check('all_original_payload_unchanged',saved.select(frame.columns).equals(frame))
    check('caller_frame_unchanged',frame.equals(original))
    check('metric_aliases_not_deduplicated',saved.height==3 and saved['retention_row_id'].n_unique()==3)
    check('fallback_structure_annotation',saved['raw_stereo_token_present'].to_list()==[True,True,None])
    check('zero_energy_and_original_units_preserved',saved['collision_energy'].to_list()==[0.,20.,None] and saved['collision_energy_units'].to_list()==['eV','NCE',None])
    check('missing_metadata_reported',report['status']=='payload_retained_metadata_incomplete' and report['metadata_missing_counts']['source_record_id']==3)
    check('labels_outside_feature_context',not set(model_context(saved).columns)&{'label','key'})
    check('numeric_baseline_parity',saved['baseline'].to_list()==original['baseline'].to_list())
    check('sidecar_hash_verified',validate_sidecar(path)['sidecar_sha256']==report['sidecar_sha256'])
    with path.open('ab') as stream:stream.write(b'corrupt')
    try:validate_sidecar(path)
    except ValueError:checks['corrupt_sidecar_rejected']=True
    else:check('corrupt_sidecar_rejected',False)
    path.write_bytes(b'')  # fixture is invalidated and not a model artifact
    train=OUT/'fixture_spectrum_source.parquet'
    pl.DataFrame({'normalized_smiles':[a,b],'inchikey':[left['structure_key'],right['structure_key']],
                  'inchikey14':[left['metric_key'],right['metric_key']],
                  'molecular_formula':['C3H7NO2']*2,'precursor_mz':[90.,90.],
                  'adduct':['[M+H]+']*2,'adduct_orig':['M+H','[M+H]+'],
                  'collision_energy_orig':['0','20'],'collision_energy_orig_units':['eV','NCE'],
                  'collision_energy_ev':[[0.],[]],'instrument_type':['Orbitrap','timsTOF'],
                  'ms2_mzs':[[30.,45.],[31.,46.]],'ms2_normalized_intensities':[[1.,.5],[1.,.3]]}).write_parquet(train)
    source_hash=hashlib.sha256(train.read_bytes()).hexdigest()
    context_report=write_query_context(train,{'q':[1,0]},OUT/'fixture_context.parquet',source_hash)
    context=pl.read_parquet(OUT/'fixture_context.parquet')
    annotations=pl.read_parquet(OUT/'fixture_context.labels.parquet')
    check('frozen_spectrum_order_retained',context['spectrum_row_id'].to_list()==[1,0])
    check('query_labels_separate',not set(context.columns)&{'normalized_smiles','inchikey','inchikey14','molecular_formula'})
    check('exact_stereo_labels_retained',annotations['normalized_smiles'].to_list()==[b,a])
    check('raw_energy_units_not_conflated',context['collision_energy_orig_units'].to_list()==['NCE','eV'])
    check('all_raw_peaks_retained',context['ms2_mzs'].to_list()==[[31.,46.],[30.,45.]])
    check('source_hash_bound',context_report['source_records'][0]['source_sha256']==source_hash)
    try:write_query_context(train,{'q':[12]},OUT/'bad_context.parquet',source_hash)
    except ValueError:checks['missing_frozen_row_rejected']=True
    else:check('missing_frozen_row_rejected',False)
    readiness_files=list(Path('/kaggle/input').rglob('readiness_report.json'))
    if len(readiness_files)!=1:
        raise ValueError('Exactly one private TRAIN readiness asset required')
    data_path=readiness_files[0].parent
    real=json.loads(readiness_files[0].read_text())
    check('real_export_train_only',real['holdout_opened'] is False and real['model_trained'] is False)
    candidate_meta=validate_sidecar(data_path/'candidates.parquet')
    query_meta=validate_sidecar(data_path/'queries.parquet')
    real_candidates=pl.read_parquet(data_path/'candidates.parquet')
    real_context=pl.read_parquet(data_path/'queries.parquet')
    real_labels=pl.read_parquet(data_path/'queries.labels.parquet')
    check('real_candidate_rows_match',real_candidates.height==candidate_meta['rows_retained'])
    check('real_candidate_source_columns_retained',set(candidate_meta['source_columns'])<=set(real_candidates.columns))
    check('real_query_labels_separate',not set(real_context.columns)&{'normalized_smiles','inchikey','inchikey14','molecular_formula'})
    check('real_query_labels_alignment',real_context.select('mid','spectrum_row_id').equals(real_labels.select('mid','spectrum_row_id')))
    check('real_energy_context_available',{'collision_energy_orig','collision_energy_orig_units','collision_energy_ev','adduct_orig','instrument_type','ionization_mode'}<=set(real_context.columns))
    check('real_no_quality_claim',real['quality_measured'] is False)
    provenance={'source':'synthetic','source_hash':'b'*64,'source_record_id':'fixture-1'}
    bound=bind_variant('NC(C)C(=O)O',a,provenance)
    check('source_annotation_is_not_truth',bound['source_annotation_is_query_ground_truth'] is False)
    check('source_variant_chiral_features_active',bound['feature_delta']['chiral_changed_bits']>0 and bound['same_nonstereo_representation'])
    try:bind_variant('CCO','[13CH3]CO',provenance)
    except ValueError:checks['wrong_mass_source_annotation_rejected']=True
    else:check('wrong_mass_source_annotation_rejected',False)
    source_report=json.loads((data_path/'source_annotation_manifest.json').read_text())
    source_sample=data_path/'source_annotation_candidates.parquet'
    check('source_annotation_sample_hash',hashlib.sha256(source_sample.read_bytes()).hexdigest()==source_report['sample_sha256'])
    accepted=[];rejected=0
    for row in pl.read_parquet(source_sample).iter_rows(named=True):
        source_meta={**source_report,'catalogue_row_index':row['catalogue_row_index'],'raw_key':row['raw_key']}
        try:accepted.append(bind_variant(row['cand_smiles'],row['source_smiles'],source_meta))
        except ValueError:rejected+=1
    check('real_source_variants_bound',len(accepted)>0)
    source_with_stereo=sum(r['source_identity']['assigned_atom_centres']>0 or r['source_identity']['stereo_bond_count']>0 for r in accepted)
    check('real_source_stereo_available',source_with_stereo>0)
    annotation_summary={'sampled':len(accepted)+rejected,'accepted_same_metric_mass_formula':len(accepted),
                        'rejected':rejected,'accepted_with_stereo':source_with_stereo,
                        'chiral_feature_changes':sum(r['feature_delta']['chiral_changed_bits']>0 for r in accepted),
                        'pure_stereo_representation_changes':sum(r['same_nonstereo_representation'] and r['panel_identity']['representation_key']!=r['source_identity']['representation_key'] for r in accepted),
                        'not_query_ground_truth':True,'quality_measured':False}
    report={'status':'passed','checks':checks,'rdkit':rdBase.rdkitVersion,
            'source_annotation_summary':annotation_summary,
            'real_train_candidate_rows':real_candidates.height,'real_train_query_spectra':real_context.height,
            'real_candidate_stereo_token_rows':candidate_meta['stereo_token_rows'],
            'real_query_label_stereo_token_rows':query_meta.get('label_stereo_token_rows'),
            'scope':'synthetic chemistry and rich-retention contract only; no model/quality/production parity claim',
            'local_tests_run':False,'gpu_used':False,'official_score':None,
            'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/kaggle/working').glob('*.py')}}
    (OUT/'contract_report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report),flush=True)


if __name__=='__main__':
    try:main()
    except Exception:
        import traceback
        (OUT/'contract_failure.json').write_text(json.dumps({'checks':checks,'traceback':traceback.format_exc()},indent=2))
        raise
