"""Deterministic evidence graph from exact schema and source-bound reports.

No raw training labels, test identities, credentials or millions of SMILES enter
the language/graph layer. Declared sources stay declarations, not usage proof.
"""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
spec=json.loads((HERE/'schema.json').read_text());inv=json.loads((HERE/'source_inventory.json').read_text())
chunks=[];entities=[];relations={}
for name,t in spec['tables'].items():
    entity='CASMI26:TABLE:'+name
    description=json.dumps({'evidence_level':'hypothesis','scope':'versioned physical design contract, not populated data',
        'table':name,'domain':t['domain'],'primary_key':t['primary_key'],
        'columns':{c['name']:c['type']+('?' if c['nullable'] else '!') for c in t['columns']},
        'foreign_keys':t['foreign_keys'],'source_uri':'repo://experiments/data_model_v1_20261207/schema.json',
        'source_sha256':hashlib.sha256((HERE/'schema.json').read_bytes()).hexdigest()},sort_keys=True)
    chunks.append({'source_id':entity,'content':description,'file_path':'casmi26/schema/v1/'+name})
    entities.append({'entity_name':entity,'entity_type':'DATA_TABLE','description':description,'source_id':entity,
                     'file_path':'casmi26/schema/v1/'+name})
    for fk in t['foreign_keys']:
        target='CASMI26:TABLE:'+fk['table']
        if target==entity:continue
        key=(entity,target)
        rel=relations.setdefault(key,{'src_id':entity,'tgt_id':target,'description':'Physical foreign keys: ',
                                      'keywords':'FOREIGN_KEY,LINEAGE,JOIN','weight':1.,'source_id':entity,
                                      'file_path':'casmi26/schema/v1/'+name})
        rel['description']+=','.join(fk['columns'])+' -> '+','.join(fk['target_columns'])+'; '
for domain,package in spec['packages'].items():
    entity='CASMI26:DOMAIN:'+domain
    description=json.dumps({'evidence_level':'hypothesis','domain':domain,'planned_package':package,
                             'scope':'package design; does not claim published production data',
                             'embedding_profile':spec['embedding_profiles'].get(domain+'_current')},sort_keys=True)
    chunks.append({'source_id':entity,'content':description,'file_path':'casmi26/schema/v1/packages'})
    entities.append({'entity_name':entity,'entity_type':'DATA_DOMAIN','description':description,'source_id':entity})
    for name,t in spec['tables'].items():
        if t['domain']==domain:
            target='CASMI26:TABLE:'+name
            relations[(entity,target)]={'src_id':entity,'tgt_id':target,'description':domain+' contains '+name,
                'keywords':'PACKAGE_TABLE','weight':1.,'source_id':entity,'file_path':'casmi26/schema/v1/packages'}
for ref,records in sorted(inv['sources'].items()):
    entity='CASMI26:SOURCE:'+hashlib.sha256(ref.encode()).hexdigest()[:24]
    description=json.dumps({'reference':ref,'evidence_level':'agent_reported','scope':'frozen registry declarations; consumption not established',
        'declared_statuses':sorted({r['policy_status'] for r in records}),
        'registries':[{'path':r['registry'],'sha256':r['registry_sha256']} for r in records]},sort_keys=True)
    chunks.append({'source_id':entity,'content':description,'file_path':'casmi26/source_inventory/'+ref})
    entities.append({'entity_name':entity,'entity_type':'DECLARED_SOURCE','description':description,'source_id':entity})
pilot=ROOT/'reports/mass_factory_20261207/pilot_summary.json';readback=ROOT/'reports/mass_factory_20261207/dataset_readback.json'
if pilot.exists() and readback.exists():
    report=json.loads(pilot.read_text());verified=json.loads(readback.read_text())
    if not verified['passed']:raise ValueError('Pilot dataset readback failed')
    entity='CASMI26:EXPERIMENT:MASS_FACTORY_PILOT_V1'
    description=json.dumps({'evidence_level':'contract_validated','claim':report,
        'kaggle_dataset':'develuse/casmi26-mass-factory-stereo-pilot/1',
        'readback_files_verified':verified['files_verified'],
        'source_uri':'repo://reports/mass_factory_20261207/pilot_summary.json',
        'source_sha256':hashlib.sha256(pilot.read_bytes()).hexdigest(),
        'readback_sha256':hashlib.sha256(readback.read_bytes()).hexdigest(),
        'limits':'No trained ranker, true forward spectra, stability or leaderboard result'},sort_keys=True)
    chunks.append({'source_id':entity,'content':description,'file_path':'casmi26/experiments/mass_factory_pilot/v1'})
    entities.append({'entity_name':entity,'entity_type':'EXPERIMENT_RESULT','description':description,'source_id':entity})
    relations[(entity,'CASMI26:DOMAIN:M2')]={'src_id':entity,'tgt_id':'CASMI26:DOMAIN:M2',
        'description':'Legacy structure pilot informs M2 migration; not yet a full v1 producer',
        'keywords':'INFORMS,NOT_MIGRATED','weight':1.,'source_id':entity}
protocol='CASMI26:PROTOCOL:CHEMISTRY_AND_EVALUATION'
description=json.dumps({'evidence_level':'hypothesis','scope':'required design/evaluation rules, not a result',
    'rules':spec['chemical_invariants'],'id_rules':spec['id_rules'],
    'bus_role':'live coordination, claims and owner decisions; this graph has no release authority',
    'llm_policy':'CPU retrieval only; no LLM-generated facts or molecule labels'},sort_keys=True)
chunks.append({'source_id':protocol,'content':description,'file_path':'casmi26/protocol/v1'})
entities.append({'entity_name':protocol,'entity_type':'PROTOCOL','description':description,'source_id':protocol})
payload={'chunks':chunks,'entities':entities,'relationships':list(relations.values())}
(HERE/'knowledge_bundle.json').write_text(json.dumps(payload,indent=2)+'\n')
print(json.dumps({'entities':len(entities),'relationships':len(relations),'chunks':len(chunks),
                  'bundle_sha256':hashlib.sha256((HERE/'knowledge_bundle.json').read_bytes()).hexdigest()}))
