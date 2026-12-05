"""Frozen fixed-top60 interaction diagnostic; exploratory reused DEV, issue15.

BIO .28, ICE .5, GL .5. No tuning. Top60 is frozen from V26e; this intentionally
does not certify the full V33/V36 candidate path or its pre-BIO top150 gate.
BIO bonuses apply to this fixed60 panel only. Class1 is absent. No promotion.
"""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import polars as pl

root = next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
manifest = json.loads((root/'interaction_manifest.json').read_text())
for name, entry in manifest['files'].items():
    assert hashlib.file_digest((root/name).open('rb'), 'sha256').hexdigest() == entry['sha256']
m2, m3 = {}, {}
for r in pl.read_parquet(root/'m2_enzyme_orthology.parquet').iter_rows(named=True):
    hub = bool(r['is_hub_cofactor'])
    ne = int(r['n_sprot_enzymes'])
    secondary = float(bool(r['is_secondary_metab_ec']))
    m2[r['ik14']] = (math.tanh(.30*math.log1p(ne)+.35*secondary) if not hub else .10) * ((.85 if ne > 0 else .55) if not hub else .15)
for r in pl.read_parquet(root/'m3_molecule_alphafold.parquet').iter_rows(named=True):
    quality = float(r['max_global_plddt'])/100*(.5+.5*float(r['max_frac_plddt_very_high']))
    pocket = 0.
    if r['has_afill_pocket'] and r['min_afill_local_rmsd'] is not None:
        pocket = .35*math.exp(-max(float(r['min_afill_local_rmsd']),0))/(1+.25*max(int(r['min_afill_clash_count'] or 0),0))
    m3[r['ik14']] = min(max(quality*.65+pocket,0),1)*(.90 if r['has_afill_pocket'] else .65)
scores = {}
for model in ('ice', 'gl'):
    acc = defaultdict(list)
    for line in (root/f'scores_{model}.jsonl').open():
        r = json.loads(line)
        if r['cos'] is not None:
            acc[(r['gid'],r['smiles'])].append(r['cos'])
    scores[model] = {key:sum(values)/len(values) for key,values in acc.items()}
base = pl.read_parquet(root/'v35_base.parquet').sort('gid','rank')
groups = defaultdict(list)
for r in base.iter_rows(named=True):
    groups[r['gid']].append(r)
arms = {'base':(False,(),False), 'bio':(True,(),False),
        'ice':(False,('ice',),False), 'bio_ice':(True,('ice',),False),
        'ice_gl':(False,('ice','gl'),False), 'bio_ice_gl':(True,('ice','gl'),False),
        'bio_shuffled_ice':(True,('ice',),True),
        'bio_shuffled_ice_gl':(True,('ice','gl'),True)}
records = []
for gid, candidates in groups.items():
    rng = np.random.default_rng(int(hashlib.sha256(gid.encode()).hexdigest()[:8],16))
    shuffled = {}
    formula_indices = defaultdict(list)
    for i,r in enumerate(candidates):
        if r['formula'] is not None:
            formula_indices[r['formula']].append(i)
    for formula, indices in formula_indices.items():
        permutation = rng.permutation(len(indices))
        for model in ('ice','gl'):
            values = [scores[model].get((gid,candidates[i]['smiles'])) for i in indices]
            for position,i in enumerate(indices):
                shuffled[(model,i)] = values[permutation[position]]
    rr = {}
    for arm,(biology,models,shuffle) in arms.items():
        sc = np.asarray([r['sc'] + (.28*(m2.get(r['cand_key'],0)+m3.get(r['cand_key'],0)) if biology else 0) for r in candidates])
        initial = list(np.argsort(-sc,kind='stable'))
        positions = {i:j for j,i in enumerate(initial)}
        order = initial.copy()
        for formula,indices0 in formula_indices.items():
            indices = sorted(indices0,key=positions.get)
            if len(indices)<2 or not models:
                continue
            vectors = [[float(sc[i]) for i in indices]]
            vectors.extend([(shuffled.get((model,i)) if shuffle else scores[model].get((gid,candidates[i]['smiles']))) for i in indices] for model in models)
            if sum(v is not None for vector in vectors[1:] for v in vector)<2:
                continue
            zs=[]
            for values in vectors:
                finite=[v for v in values if v is not None and np.isfinite(v)]
                if len(finite)<2:
                    zs.append(np.zeros(len(values)));continue
                mean=sum(finite)/len(finite)
                std=math.sqrt(sum((v-mean)**2 for v in finite)/(len(finite)-1))
                zs.append(np.asarray([(v-mean)/std if v is not None and np.isfinite(v) and std>0 else 0 for v in values]))
            fused=zs[0]+.5*sum(zs[1:])
            moved=[indices[k] for k in np.argsort(-fused,kind='stable')]
            for original,replacement in zip(indices,moved):
                order[positions[original]]=replacement
        rank=next((k for k,i in enumerate(order,1) if candidates[i]['label']==1),None)
        rr[arm]=1/rank if rank is not None and rank<=25 else 0.
    assert rr['base']==next((1/r['rank'] for r in candidates if r['label']==1 and r['rank']<=25),0.)
    records.append({'gid':gid,'key':candidates[0]['key'],'cls':candidates[0]['cls'],
                    'truth_in_msg':bool(candidates[0]['truth_in_msg']),**rr})
out={'scope':__doc__,'groups':len(records),'identities':len({r['key'] for r in records}),
     'selection_status':'exploratory fixed-panel interaction only; no full candidate or class1 test',
     'fixed_weights':{'bio':.28,'ice':.5,'gl':.5},'input_manifest':manifest,'contrasts':{}}
contrasts={
 'bio_minus_base':{'bio':1,'base':-1},'ice_minus_base':{'ice':1,'base':-1},
 'bio_ice_minus_bio':{'bio_ice':1,'bio':-1},
 'bio_ice_gl_minus_bio':{'bio_ice_gl':1,'bio':-1},
 'bio_ice_minus_base':{'bio_ice':1,'base':-1},
 'bio_ice_gl_minus_base':{'bio_ice_gl':1,'base':-1},
 'interaction_ice':{'bio_ice':1,'bio':-1,'ice':-1,'base':1},
 'interaction_ice_gl':{'bio_ice_gl':1,'bio':-1,'ice_gl':-1,'base':1},
 'spectral_control_ice':{'bio_ice':1,'bio_shuffled_ice':-1},
 'spectral_control_ice_gl':{'bio_ice_gl':1,'bio_shuffled_ice_gl':-1}}
rng=np.random.default_rng(20261201)
for stratum in ('all','truth_not_in_msg','truth_in_msg'):
    selected=[r for r in records if stratum=='all' or (stratum=='truth_not_in_msg' and not r['truth_in_msg']) or (stratum=='truth_in_msg' and r['truth_in_msg'])]
    keyed=defaultdict(dict)
    for r in selected:
        assert r['cls'] not in keyed[r['key']]
        keyed[r['key']][r['cls']]=r
    keys=sorted(keyed)
    assert all(set(keyed[key])=={'class2','class3'} for key in keys)
    indices=rng.integers(0,len(keys),size=(10000,len(keys)))
    for name,weights in contrasts.items():
        matrix=np.asarray([[sum(w*keyed[key][cls][arm] for arm,w in weights.items()) for cls in ('class2','class3')] for key in keys])
        weighted=matrix@np.asarray([.20,.55]);boot=weighted[indices].mean(axis=1)
        result={'identities':len(keys),'groups':len(selected),'delta_by_class':matrix.mean(axis=0).tolist(),
                'delta_wcomp':float(weighted.mean()),'ci90_identity_bootstrap':np.quantile(boot,[.05,.95]).tolist()}
        out['contrasts'][stratum+'/'+name]=result
        if stratum=='truth_not_in_msg':
            print(name,json.dumps(result),flush=True)
Path('/kaggle/working/bio_ice_interaction.json').write_text(json.dumps(out,indent=2,allow_nan=False))
pl.DataFrame(records).write_parquet('/kaggle/working/bio_ice_interaction_rows.parquet')
