"""Extract 30 source-bound diagnostic records on node2; historical ranking only."""
import sys, json, math, hashlib
from pathlib import Path
from collections import Counter
import polars as pl
from rdkit import rdBase

BASE=Path('/mnt/pmem1/casmi26/runs/c104_context_20261208')
sys.path.insert(0,str(BASE/'src'))
from collect_cases import choose_cases, digest, stage_snapshot, TRAIN_SHA
from series_evidence import catalog_index, graph_evidence, query_rows, FEATURES
from case_trace import ion_summary

root=Path('/mnt/pmem1/casmi26')
saved=root/'runs/c1_residual_20261201/prepared'
r3=root/'runs/r3'
train=Path('/home/knight2/casmi26/data/train.parquet')
if rdBase.rdkitVersion!='2026.03.3' or digest(train)!=TRAIN_SHA:
    raise ValueError('Pinned source or chemistry version differs')
inventory=json.loads((BASE/'taxonomy_inventory.json').read_text())
universe=(pl.scan_parquet(sorted(saved.glob('p??_universe.parquet')))
    .filter((pl.col('cohort')=='R3DEV') & (pl.col('cond')=='clean')).collect())
original_views={v['gid']:v['case'] for v in choose_cases(universe)}
old=json.loads((BASE/'src/case_evidence.json').read_text())
old_cases={c['case']:c for c in old['cases']}
queries=query_rows(train,r3,sorted({r['mid'] for r in inventory['rows']}))
catalog=catalog_index(root)
valid_keys={}
excluded=[]
for r in inventory['rows']:
    actual={graph_evidence(q['normalized_smiles'],catalog)['metric_key'] for q in queries[r['mid']]}
    if actual!={r['key']}:
        excluded.append({'gid':r['gid'],'declared_key':r['key'],'source_metric_keys':sorted(actual),
            'reason':'Source structures and declared benchmark identity differ under the pinned metric policy'})
    else: valid_keys[r['gid']]=True
selected=[]
used=set()
for cls in ('class2','class3'):
    for group in ('fungi','plant','uncertain'):
        eligible=[r for r in inventory['rows'] if r['cls']==cls and r['stratum']==group and r['gid'] in valid_keys]
        eligible.sort(key=lambda r:(r['gid'] not in original_views, r['selection_order'],r['gid']))
        chosen=[]
        for r in eligible:
            if r['key'] in used or original_views.get(r['gid']) in ('C2-02','C3-06','C3-12'):
                continue
            used.add(r['key']); chosen.append(r)
            if len(chosen)==5: break
        if len(chosen)!=5: raise ValueError('Insufficient distinct annotated structures')
        for n,r in enumerate(chosen,1):
            selected.append({**r,'case':f"C{cls[-1]}-{group.upper()}-{n:02d}",
                'previous_case':original_views.get(r['gid'])})
gids=[r['gid'] for r in selected]; mids=[r['mid'] for r in selected]
prepared=(pl.scan_parquet(sorted(saved.glob('p??.parquet')))
    .filter(pl.col('_group').is_in(gids)).collect())
raw_paths=sorted(r3.glob('panels/p*/panels/*.parquet'))
raw=(pl.scan_parquet(raw_paths).filter(pl.col('mid').is_in(mids)&(pl.col('cond')=='clean')).collect())
records=[]
for view in selected:
    panel=prepared.filter(pl.col('_group')==view['gid']).sort('cand_key')
    original=raw.filter((pl.col('mid')==view['mid'])&(pl.col('cls')==view['cls'])&(pl.col('catv')==view['catv'])).unique('cand_key')
    bykey={r['cand_key']:r for r in original.to_dicts()}
    aliases={key:i for i,key in enumerate(panel['cand_key'],1)}
    ref=graph_evidence(queries[view['mid']][0]['normalized_smiles'],catalog)
    if ref['metric_key']!=view['key']: raise ValueError('Reference mismatch')
    rows=[]
    for row in panel.to_dicts():
        key=row['cand_key']; src=bykey[key]
        if row['label'] != (key==ref['metric_key']): raise ValueError('Label mismatch')
        rows.append({**src,**row})
    stages={'mass':stage_snapshot(rows,'mass_error_ppm',aliases),
        'e0':stage_snapshot(rows,'baseline',aliases)}
    historic=old_cases.get(view['previous_case'])
    if historic:
        for stage in ('mass','e0'):
            if stages[stage]['truth_rank']!=historic['stages'][stage]['truth_rank']:
                raise ValueError('Stored historical ranks differ')
            if abs(stages[stage]['top']['score']-historic['stages'][stage]['top']['score'])>1e-6:
                raise ValueError('Historical scores differ')
        stages['e5']=historic['stages']['e5']; stages['e1u']=historic['stages']['e1u']
    else:
        for stage in ('e5','e1u'):
            stages[stage]={'scored':None,'truth_rank':None,'top':None,'truth':None,'margin':None,
                'unavailable_reason':'Originele volledige scorebestanden niet op de gezonde opslag beschikbaar; niet opnieuw berekend.'}
    anchors={ref['metric_key']}
    alias_to_key={a:k for k,a in aliases.items()}
    for stage in stages.values():
        for role in ('top','truth'):
            if stage.get(role): anchors.add(alias_to_key[stage[role]['candidate']])
    detail={}
    for key in anchors:
        if key not in bykey: continue
        src=bykey[key]
        detail[f'k{aliases[key]}' if key in aliases else 'referentie_buiten_pool']={
            **graph_evidence(src['cand_smiles'],catalog),
            'raw_features':{f:src.get(f) for f in (*FEATURES,'mass','heavy','v2_parsimony')},
            'sources':{k:src.get(k) for k in ('expansion','pubchem','coconut','t2','parent_key')}}
    acquisitions=[]
    for q in queries[view['mid']]:
        graph=graph_evidence(q['normalized_smiles'],catalog)
        if graph['metric_key']!=view['key']: raise ValueError('Acquisition identity mismatch')
        acquisitions.append({**ion_summary(q,q['normalized_smiles']),
            'source_row':q['row_id'],'library':q['ingest_lib'],
            'source_smiles':q['normalized_smiles'],'source_inchikey14':q['inchikey14']})
    valid=[a['signed_ppm'] for a in acquisitions if a.get('signed_ppm') is not None and math.isfinite(a['signed_ppm'])]
    record={'selection':view,'reference':ref,'reference_alias':f"k{aliases[view['key']]}" if view['key'] in aliases else None,
        'acquisitions':acquisitions,'stages':stages,'candidate_details':detail,
        'original_pool':original.height,'prepared_pool':panel.height,
        'original_hit':view['key'] in bykey,'prepared_hit':view['key'] in aliases,
        'reference_rmse_ppm':math.sqrt(sum(v*v for v in valid)/len(valid)) if valid else None}
    records.append(record)
    print(view['case'],view['previous_case'],stages['e0']['truth_rank'],flush=True)
sources=[train,*sorted(saved.glob('p??.parquet')),*sorted(saved.glob('p??_universe.parquet')),
    *raw_paths,*sorted(r3.glob('panels/p*/groups_train*.parquet')),
    catalog[0]/'meta.parquet',catalog[0]/'kingdom_mask.npy',
    *[catalog[0]/f'shard_{s}.npy' for s in ('plant','fungi','bacteria','animal')],BASE/'src/case_evidence.json']
receipt={'schema_version':'1.0','scope':'30 distinct R3DEV identities, six taxonomy/class strata, historical diagnostics; no new model',
    'selection_seed':'casmi26-taxonomy-pdfs-v1','taxonomy_policy':
    'fungi/plant require exclusive shard annotation; uncertain means missing or conflicting annotations, not unknown to science',
    'rdkit':rdBase.rdkitVersion,'pandas_imported':'pandas' in sys.modules,
    'available_counts':inventory['counts'],'excluded_identity_mismatches':excluded,
    'files_sha256':{str(p):digest(p) for p in sources},
    'extractor_sha256':digest(Path(__file__)),'records':records}
(BASE/'taxonomy_case_evidence.json').write_text(json.dumps(receipt,indent=2,allow_nan=False)+'\n')
print('COMPLETE',len(records),flush=True)
