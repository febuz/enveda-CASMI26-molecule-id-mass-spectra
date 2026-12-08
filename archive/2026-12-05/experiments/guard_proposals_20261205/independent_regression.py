"""Independent stdlib guard regression; no model, network or submission call."""
import ast
import hashlib
import importlib.util
import json
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
mods = {}
for name, filename in [('original','submission_guards_9ba8893d.py'),('patched','submission_guards_patched.py')]:
    spec = importlib.util.spec_from_file_location('independent_'+name,HERE/filename)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); mods[name]=mod
orig, patched = mods['original'], mods['patched']
messages = orig.load_bus_messages()
cand = dict(slug='casmi26-v39s-v33a-library-hybrid',
            nb_sha='0b50013f5264982ab65308e37ac9ad1405138478df8a830a6158921d022250aa',
            label='V39s-V33a-LibHybrid')
results = {}
with tempfile.TemporaryDirectory(prefix='casmi-guard-regression-') as tmp:
    tmp = Path(tmp); empty = tmp/'empty'; empty.mkdir()
    for version, module in mods.items():
        for actor in ['claude','codex','gemini']:
            ok, proof = module.check_reviewer_separation(agent=actor,builder='claude',
                bus_messages=messages,reports_root=empty,**cand)
            results[version+':real_bus:'+actor]={'ok':ok,'proof':proof}
    assert results['original:real_bus:claude']['ok'] is False
    assert results['patched:real_bus:claude']['ok'] is True
    for actor in ['codex','gemini']:
        assert results['patched:real_bus:'+actor]['ok'] is False
    real_reports = Path.home()/'Kaggle/CASMI/CASMI2026/reports'
    ok, proof = patched.check_reviewer_separation(agent='claude',builder='claude',
        bus_messages=messages,reports_root=real_reports,**cand)
    assert ok, proof
    results['actual_reports_builder']={'ok':ok,'proof':proof}
    answer={'from':'claude','type':'answer','text':cand['nb_sha']+' oordeel','_offset':0}
    for builder in [None,'gemini','claudeX']:
        ok, proof = patched.check_reviewer_separation(agent='claude',builder=builder,
            bus_messages=[answer],reports_root=empty,**cand)
        assert not ok, ('unknown/other builder must not receive exemption',builder)
    results['unknown_or_other_builder_still_blocked']=True
    report=tmp/'reports';report.mkdir()
    (report/'actual_review.json').write_text(json.dumps({'reviewer':'claude','notebook_sha256':cand['nb_sha']}))
    ok, proof = patched.check_reviewer_separation(agent='claude',builder='claude',
        bus_messages=[],reports_root=report,**cand)
    assert not ok and proof['reason']=='reviewer_cannot_submit_reviewed_notebook'
    results['report_evidence_still_blocks_even_builder']=True
    handoff=[{'from':'claude','type':'handoff','text':'to codex '+cand['nb_sha'],'_offset':0}]
    ok, _ = patched.check_builder_ownership(agent='codex',builder='claude',builder_source='frozen manifest',
        handoff_offset=0,bus_messages=handoff,**cand)
    assert ok
    ok, _ = patched.check_reviewer_separation(agent='codex',builder='claude',
        bus_messages=messages,reports_root=empty,**cand)
    assert not ok, 'a real reviewer remains blocked even when a valid handoff exists'
    results['valid_handoff_does_not_override_real_reviewer']=True
    ok, _ = patched.check_builder_ownership(agent='codex',builder='claude',builder_source='frozen manifest',
        handoff_offset=None,bus_messages=messages,**cand)
    assert not ok
    ok, _ = patched.check_builder_ownership(agent='claude',builder=None,builder_source='unknown',
        handoff_offset=None,bus_messages=messages,**cand)
    assert not ok
    results['builder_ownership_fail_closed']=True
    now=datetime.now(timezone.utc)
    claim={'from':'claude','type':'claim','text':cand['nb_sha'],
           'ts':(now-timedelta(minutes=20)).isoformat(),'_offset':0}
    objection={'from':'codex','type':'answer','text':cand['nb_sha']+' HOLD',
               'ts':(now-timedelta(minutes=10)).isoformat(),'_offset':1}
    for module in mods.values():
        ok, _ = module.check_bus_claim(agent='claude',bus_messages=[claim,objection],now_utc=now,**cand)
        assert not ok, 'unresolved objection must still block'
    results['unresolved_objection_still_blocks']=True
    for module in mods.values():
        ok, _ = module.check_bus_claim(agent='claude',bus_messages=[{
            **claim,'ts':(now-timedelta(minutes=1)).isoformat()}],now_utc=now,**cand)
        assert not ok
    results['claim_wait_still_enforced']=True
    receipts=tmp/'receipts';receipts.mkdir()
    (receipts/'v1_request_receipt.json').write_text(json.dumps({'kernel':'develuse/'+cand['slug'],
        'kernel_version':1,'notebook_sha256':cand['nb_sha'],'submission_ref':'fixture-only'}))
    for module in mods.values():
        ok, _ = module.check_no_duplicate(kernel='develuse/'+cand['slug'],version=1,nb_sha=cand['nb_sha'],
            label=cand['label'],receipts_root=receipts,live_submissions=[])
        assert not ok
    results['duplicate_receipt_still_blocks']=True
trees=[]
for filename in ['submission_guards_9ba8893d.py','submission_guards_patched.py']:
    trees.append({n.name:ast.dump(n,include_attributes=False) for n in ast.parse((HERE/filename).read_text()).body if isinstance(n,ast.FunctionDef)})
assert trees[0].keys()==trees[1].keys()
assert [key for key in trees[0] if trees[0][key]!=trees[1][key]]==['check_reviewer_separation']
report={'status':'passed','reviewer':'codex','proposal_author':'claude','bus_messages':len(messages),
        'changed_functions':['check_reviewer_separation'],'unchanged_functions':len(trees[0])-1,
        'original_sha256':hashlib.sha256((HERE/'submission_guards_9ba8893d.py').read_bytes()).hexdigest(),
        'patched_sha256':hashlib.sha256((HERE/'submission_guards_patched.py').read_bytes()).hexdigest(),
        'positive_go_requirement':'unchanged; genuine independent exact-source GO remains mandatory in release callers',
        'reviewer_did_not_modify_live_guard':True,'no_submission_attempted_by_reviewer':True,'results':results}
print(json.dumps(report,indent=2))
