"""Remote CPU: family matching, malformed evidence and actual submit path refusal.

All artifacts/API responses here are synthetic fixtures. No network or submit.
"""
import contextlib,copy,hashlib,importlib.util,io,json,sys,tempfile,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import v39a_recipe_guard as G
assert not str(Path.cwd()).startswith('/Users/')
checks=[]
for label in ['V39a','V39aa','V39ab','V39ac','V39ad','V39ae','V39az','V39aaa','develuse/casmi26-v39ac-v39s-ums']:
    assert G.applies(label);checks.append('family_'+label.split('/')[-1])
for label in ['V39s','V39b','V40a','notv39aa','TB-base']:
    assert not G.applies(label);checks.append('outside_'+label)
with tempfile.TemporaryDirectory() as td:
    root=Path(td);folder=root/'candidate';folder.mkdir()
    sha=lambda data:hashlib.sha256(data).hexdigest()
    h='1'*64;v='2'*64;full='3'*64
    recipe={'input_features':['fp_mlp','prod'],'csi_prior':{'enabled':True,'vector_sha256':v,'file_sha256':h},
            'incumbent':{'kind':'full_incumbent','source_sha256':full},'model_hashes':{'meta':'4'*64}}
    rid=G.recipe_digest(recipe)
    parity={'status':'PASS','scope':'labelled_full_production_replay','placeholder':False,'pairs':2,
            'recipe_sha256':rid,'cohort_manifest_sha256':'5'*64,'missing_pairs':0,'duplicate_pairs':0,
            'missing_value_mismatches':0,'max_abs_error':0.,'features_checked':['fp_mlp','prod'],'canonical_identity_split':True}
    decision={'recipe_sha256':rid,'placeholder':False,'uses_placeholder_mixture':False,
              'protocol_sha256':'6'*64,'cohort_manifest_sha256':'5'*64,'preregistered_gate_pass':True}
    runtime={'recipe_sha256':rid,'incumbent_source_sha256':full,'feature_schema_sha256':G.recipe_digest(recipe['input_features'])}
    audit={'submission_audit':{'feature_recipe':runtime,'csi_prior':{'status':'loaded_fixed_training_prior',
          'prior_vector_sha256':v,'source_sha256':h}}}
    nb=folder/'notebook.ipynb';nb.write_text('{}');nbsha=sha(nb.read_bytes())
    contract={'schema_version':1,'candidate':{'kernel':'develuse/casmi26-v39aa-test','version':1,'notebook_sha256':nbsha},
              'purpose':'model_candidate','training_recipe':recipe,'inference_recipe':copy.deepcopy(recipe)}
    def artifact(name,obj):
        data=json.dumps(obj).encode();(folder/name).write_bytes(data);return {'path':name,'sha256':sha(data)}
    def invoke(c=None,p=None,q=None,a=None,binding=None):
        c=copy.deepcopy(contract if c is None else c)
        c['feature_parity']=artifact('parity.json',parity if p is None else p)
        c['decision_evidence']=artifact('decision.json',decision if q is None else q)
        manifest={'feature_recipe_contract':artifact('feature_recipe_contract.json',c)}
        if binding:manifest.update(binding)
        result=G.check_recipe_contract(folder=folder,build_manifest=manifest,metadata={'title':'V39aa test'},
            kernel='develuse/casmi26-v39aa-test',version=1,label='V39aa',notebook_sha256=nbsha,output_audit=audit if a is None else a)
        return result,manifest
    (ok,detail),manifest=invoke();assert all(ok.values()) and detail['contract_pass'];checks.append('synthetic_complete_contract')
    for key,value in [('placeholder',True),('missing_pairs',1),('duplicate_pairs',1),('max_abs_error',.01),('canonical_identity_split',False),('scope','sample_test'),('features_checked',['prod'])]:
        p=copy.deepcopy(parity);p[key]=value
        (ok,_),_=invoke(p=p);assert not all(ok.values());checks.append('reject_parity_'+key)
    for key,value in [('placeholder',True),('uses_placeholder_mixture',True),('preregistered_gate_pass',False)]:
        q=copy.deepcopy(decision);q[key]=value
        (ok,_),_=invoke(q=q);assert not all(ok.values());checks.append('reject_decision_'+key)
    bad=copy.deepcopy(contract);bad['inference_recipe']['csi_prior']['vector_sha256']='7'*64
    (ok,_),_=invoke(c=bad);assert not all(ok.values());checks.append('reject_training_serving_skew')
    bad=copy.deepcopy(audit);bad['submission_audit']['csi_prior']['status']='computed'
    (ok,_),_=invoke(a=bad);assert not all(ok.values());checks.append('reject_dynamic_prior_for_trained_recipe')
    bad=copy.deepcopy(audit);bad['submission_audit']['arm_step']={'model_sha256':next(iter(G.FAILED_E1S))}
    (ok,_),_=invoke(a=bad);assert not all(ok.values());checks.append('reject_failed_legacy_e1s_even_with_other_evidence')
    bad=copy.deepcopy(contract);bad['candidate']['version']=2
    (ok,_),_=invoke(c=bad);assert not all(ok.values());checks.append('reject_wrong_kernel_version')
    (ok,_),_=invoke(binding={'feature_recipe_contract':{'path':'../escape.json','sha256':'1'*64}})
    assert not all(ok.values());checks.append('reject_unbound_evidence_path')
    ok,detail=G.check_recipe_contract(folder=folder,build_manifest={},metadata={},kernel='develuse/casmi26-v39aa-test',version=1,label='V39aa',notebook_sha256=nbsha,output_audit={})
    assert not all(ok.values()) and 'error' in detail;checks.append('missing_legacy_contract_fails_closed')
    ok,detail=G.check_recipe_contract(folder=folder,build_manifest={},metadata={},kernel='develuse/casmi26-v39s-test',version=1,label='V39s',notebook_sha256=nbsha,output_audit={})
    assert ok=={} and not detail['applicable'];checks.append('other_family_checks_unchanged')
    # Inherited parent: unchanged implementation, never a new E1S recipe.
    parent='cec8cb82094c4d742bebde16203ccbd8e9c61acb1cd3030bef083ea3a0f07706'
    inherited=copy.deepcopy(contract);inherited['mode']='inherited_full_incumbent'
    inherited['inherited_parent']={'kernel':'develuse/casmi26-v39s-v33a-library-hybrid','source_sha256':parent,'notebook_sha256':'0b50013f5264982ab65308e37ac9ad1405138478df8a830a6158921d022250aa'}
    inherited['training_recipe']['incumbent']['source_sha256']=parent
    inherited['inference_recipe']=copy.deepcopy(inherited['training_recipe'])
    parent_rid=G.recipe_digest(inherited['training_recipe'])
    parent_decision={**decision,'recipe_sha256':parent_rid}
    pa=copy.deepcopy(audit);pa['submission_audit']['csi_prior']['status']='computed'
    pa['submission_audit']['feature_recipe'].update(new_learned_meta_or_gate=False,parent_source_sha256=parent,incumbent_source_sha256=parent,recipe_sha256=parent_rid)
    proof={'status':'PASS','scope':'output_neutral_parent_stage','recipe_sha256':parent_rid,'parent_source_sha256':parent,
           'observed_driver_sha256':parent,'input_asset_bindings_unchanged':True,'paired_candidates':2,
           'max_abs_score_error':0.,'missing_pairs':0,'missing_value_mismatches':0,
           'parent_csi_prior':pa['submission_audit']['csi_prior']}
    inherited['parent_stage_evidence']=artifact('parent.json',proof)
    (ok,_),_=invoke(c=inherited,a=pa,q=parent_decision);assert all(ok.values());checks.append('unchanged_parent_not_blindly_given_different_prior')
    broken_parent=copy.deepcopy(inherited)
    broken_parent['training_recipe']['incumbent']['source_sha256']='9'*64
    (ok,_),_=invoke(c=broken_parent,a=pa,q=parent_decision)
    assert not all(ok.values());checks.append('inherited_route_cannot_change_training_baseline')
    broken_parent=copy.deepcopy(inherited);broken_parent['inherited_parent']['notebook_sha256']='9'*64
    (ok,_),_=invoke(c=broken_parent,a=pa,q=parent_decision)
    assert not all(ok.values());checks.append('inherited_route_pins_exact_parent_notebook')
    pa['submission_audit']['feature_recipe']['new_learned_meta_or_gate']=True
    (ok,_),_=invoke(c=inherited,a=pa,q=parent_decision);assert not all(ok.values());checks.append('inherited_route_cannot_hide_new_meta_gate')

    # Real submit_own.main with a fake API: invalid family evidence must exit
    # before the submit call even when every older release check succeeds.
    fusion=types.ModuleType('submit_fusion');fusion.kernel_log=lambda *a: ''
    sys.modules['submit_fusion']=fusion
    guards=types.ModuleType('submission_guards');guards.VALID_AGENTS=['codex','gemini','claude','zcode']
    guards.acquire_submit_lock=lambda *a,**k:contextlib.nullcontext()
    for n in ['check_builder_ownership','check_bus_claim','check_no_duplicate','check_reviewer_separation']:
        setattr(guards,n,lambda *a,**k:(True,{}))
    guards.detect_builder_agent=lambda **k:('codex','synthetic_fixture')
    guards.estimate_rerun_from_commit=lambda *a:{};guards.file_sha256=lambda p:sha(Path(p).read_bytes());guards.load_bus_messages=lambda:[]
    sys.modules['submission_guards']=guards
    policy=types.ModuleType('source_policy');policy.validate_sources=lambda *a:{'source_policy':'passed'};sys.modules['source_policy']=policy
    calls=[]
    class API:
        def authenticate(self):pass
        def kernels_status(self,*a):return types.SimpleNamespace(status='COMPLETE')
        def competition_submissions(self,*a):return []
        def competition_submit_code(self,*a,**k):calls.append((a,k));raise RuntimeError('unexpected submission')
    kaggle=types.ModuleType('kaggle');kapi=types.ModuleType('kaggle.api');kextended=types.ModuleType('kaggle.api.kaggle_api_extended');kextended.KaggleApi=API
    sys.modules.update({'kaggle':kaggle,'kaggle.api':kapi,'kaggle.api.kaggle_api_extended':kextended})
    spec=importlib.util.spec_from_file_location('actual_submit_own',Path(__file__).with_name('submit_own.py'))
    s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s);s.ROOT=root
    reg=root/'experiments/registry';reg.mkdir(parents=True);(reg/'third_party_allowlist.json').write_text('{"allowed":{}}')
    metadata={'id':'develuse/casmi26-v39aa-test','title':'V39aa test','code_file':nb.name,'dataset_sources':[],'kernel_sources':[],'competition_sources':[s.COMP]}
    meta_path=folder/'kernel-metadata.json';meta_path.write_text(json.dumps(metadata));s.find_kernel_metadata=lambda *a:meta_path
    registry=b'{}';(folder/'source_registry.json').write_bytes(registry)
    (_, _),manifest=invoke();manifest['registry_sha256']=sha(registry)
    # Current old build has no new evidence: this is the exact regression.
    manifest.pop('feature_recipe_contract');(folder/'build_manifest.json').write_text(json.dumps(manifest))
    done={'status':'passed','molecules':400,'degraded':0,'full_limit':0,'pop_keys':0,'pandas_imported':False}
    s.kernel_log=lambda *args:json.dumps({'candidate':'V39aa','rerun':False})+'\n'+json.dumps({'source_policy':'passed'})
    s.pass_criteria=lambda *args:({'all_old_checks_pass':True},done)
    s.audit_kernel_output=lambda *args:({'old_output_checks_pass':True},audit)
    # A complete contract still passes the pre-existing dry-run flow.
    _,valid_manifest=invoke();valid_manifest['registry_sha256']=sha(registry)
    oldargv=sys.argv
    try:
        for dry in [True,False]:
            sys.argv=['submit_own.py','--kernel',metadata['id'],'--winner','R+fp','--window','0.3,0.4','--authorization','synthetic_fixture','--label','V39aa','--agent','codex','--version','1']+(['--dry-run'] if dry else [])
            try:
                with contextlib.redirect_stdout(io.StringIO()):s.main()
                raise RuntimeError('invalid contract was accepted')
            except SystemExit as error:assert 'pre-checks failed' in str(error)
            assert not calls
            checks.append('actual_submit_main_blocks_'+('dry' if dry else 'live')+'_before_api_submit')
        (folder/'build_manifest.json').write_text(json.dumps(valid_manifest))
        sys.argv=['submit_own.py','--kernel',metadata['id'],'--winner','R+fp','--window','0.3,0.4','--authorization','synthetic_fixture','--label','V39aa','--agent','codex','--version','1','--dry-run']
        with contextlib.redirect_stdout(io.StringIO()):s.main()
        assert not calls;checks.append('actual_submit_main_accepts_complete_contract_dry_run_only')
        metadata['title']='V39s test';metadata['id']='develuse/casmi26-v39s-test';meta_path.write_text(json.dumps(metadata))
        (folder/'build_manifest.json').write_text(json.dumps({'registry_sha256':sha(registry)}))
        sys.argv=['submit_own.py','--kernel',metadata['id'],'--winner','R+fp','--window','0.3,0.4','--authorization','synthetic_fixture','--label','V39s','--agent','codex','--version','1','--dry-run']
        with contextlib.redirect_stdout(io.StringIO()):s.main()
        assert not calls;checks.append('actual_submit_main_other_family_unchanged')
    finally:sys.argv=oldargv
report={'status':'PASS','checks':checks,'count':len(checks),'no_network':True,'api_submit_calls':0,'gpu_used':False,'quality_measured':False,
        'source_sha256':{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ['v39a_recipe_guard.py','submit_own.py','cpu_contract.py']}}
Path('cpu_contract_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
