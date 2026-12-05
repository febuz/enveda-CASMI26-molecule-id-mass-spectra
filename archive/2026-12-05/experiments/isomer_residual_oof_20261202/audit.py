"""Issue36: preregistered residual pairwise OOF diagnostic on reused fixed DEV.
No external confirmation, no candidate expansion, no model-selection or LB claim.
"""
import hashlib
import json
import math
import platform
import time
from collections import defaultdict
from pathlib import Path
import numpy as np
import polars as pl
import scipy
from scipy.optimize import minimize
from scipy.special import expit

t0 = time.monotonic()
root = next(Path('/kaggle/input').rglob('v35_base.parquet')).parent
manifest = json.loads((root/'replay_inputs_manifest.json').read_text())
expected = {'v35_base.parquet':'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba',
            'scores_ice.jsonl':'21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9',
            'scores_gl.jsonl':'8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7'}
for name, sha in expected.items():
    assert manifest['files'][name]['sha256'] == sha
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == sha
scores = {}
for model in ('ice','gl'):
    acc = defaultdict(list)
    for line in (root/f'scores_{model}.jsonl').open():
        r = json.loads(line)
        if r['cos'] is not None and math.isfinite(r['cos']):
            acc[(r['gid'],r['smiles'])].append(float(r['cos']))
    scores[model] = {key:sum(values)/len(values) for key,values in acc.items()}
base = pl.read_parquet(root/'v35_base.parquet').sort('gid','rank')
raw = defaultdict(list)
for r in base.iter_rows(named=True):
    raw[r['gid']].append(r)
assert len(raw) == 600 and base['key'].n_unique() == 300
# Selection is frozen to exact-key non-MSG. It is not a canonical-identity audit.
groups = {}
for gid, rows in raw.items():
    assert len({(r['key'],r['cls'],r['truth_in_msg']) for r in rows}) == 1
    if rows[0]['truth_in_msg']:
        continue
    assert [int(r['rank']) for r in rows] == list(range(1,len(rows)+1))
    assert all(rows[i]['sc'] >= rows[i+1]['sc'] for i in range(len(rows)-1))
    truth = [i for i,r in enumerate(rows) if r['label'] == 1]
    assert len(truth) <= 1
    formulas = defaultdict(list)
    for i,r in enumerate(rows):
        if r['formula'] is not None:
            formulas[r['formula']].append(i)
    zbase = np.zeros(len(rows)); features = np.zeros((len(rows),2)); shuffled = np.zeros_like(features)
    for formula, indices in formulas.items():
        if len(indices)<2:
            continue
        vectors = [[float(rows[i]['sc']) for i in indices]]
        vectors += [[scores[model].get((gid,rows[i]['smiles'])) for i in indices] for model in ('ice','gl')]
        for column, values in enumerate(vectors):
            finite = [v for v in values if v is not None and math.isfinite(v)]
            if len(finite)<2:
                continue
            mean = sum(finite)/len(finite)
            std = math.sqrt(sum((v-mean)**2 for v in finite)/(len(finite)-1))
            zs = np.array([(v-mean)/std if v is not None and math.isfinite(v) and std>0 else 0 for v in values])
            if column == 0:
                zbase[indices] = zs
            else:
                features[indices,column-1] = zs
        # Same joint permutation retains correlation between the two forward signals.
        seed = int(hashlib.sha256((gid+'|'+formula+'|20261202').encode()).hexdigest()[:16],16)
        perm = np.random.default_rng(seed).permutation(len(indices))
        shuffled[indices] = features[indices][perm]
    groups[gid] = dict(rows=rows,key=rows[0]['key'],cls=rows[0]['cls'],truth=truth,
                       formulas=list(formulas.values()),zbase=zbase,features=features,shuffled=shuffled)
keys = sorted({g['key'] for g in groups.values()})
assert len(keys)==108 and len(groups)==216
assert all({g['cls'] for g in groups.values() if g['key']==key} == {'class2','class3'} for key in keys)
permuted = np.random.default_rng(20261202).permutation(keys)
fold_of = {str(key):i%5 for i,key in enumerate(permuted)}
assert set(fold_of.values()) == set(range(5))
fold_rows = []; coefficient_rows = []; predictions = []
# New function: isolated diagnostic only, never called by production.
def fit_isomer_residual(train_groups, feature_name):
    xrows, offsets, weights = [], [], []
    trainable_groups = 0
    for g in train_groups:
        if not g['truth']:
            continue
        ti = g['truth'][0]
        indices = next((inds for inds in g['formulas'] if ti in inds),[])
        if len(indices)<2:
            continue
        others = [i for i in indices if i != ti]
        x = g[feature_name][ti] - g[feature_name][others]
        b = g['zbase'][ti] - g['zbase'][others]
        xrows.extend(x); offsets.extend(b); weights.extend([1/len(others)]*len(others))
        trainable_groups += 1
    assert trainable_groups > 0
    x = np.asarray(xrows); b = np.asarray(offsets); q = np.asarray(weights)/trainable_groups
    # Fixed convex objective, pair weights sum to one per trainable group.
    # Base coefficient stays 1; L2=.1, initial residual zero, no hyperparameter search.
    objective = lambda w: (float(np.sum(q*np.logaddexp(0,-(b+x@w))) + .1*np.dot(w,w)),
                           -(x.T@(q*expit(-(b+x@w))))+.2*w)
    fit = minimize(objective,np.zeros(2),method='L-BFGS-B',jac=True,
                   options={'maxiter':500,'ftol':1e-12,'gtol':1e-8})
    assert fit.success and np.isfinite(fit.x).all()
    return fit.x, dict(trainable_groups=trainable_groups,pairs=len(b),objective=float(fit.fun),
                      iterations=int(fit.nit),gradient_norm=float(np.linalg.norm(fit.jac)),optimizer=str(fit.message))

for fold in range(5):
    train = [g for g in groups.values() if fold_of[g['key']] != fold]
    test = [g for g in groups.values() if fold_of[g['key']] == fold]
    train_keys = {g['key'] for g in train}; test_keys = {g['key'] for g in test}
    assert not train_keys & test_keys and train_keys | test_keys == set(keys)
    learned, info = fit_isomer_residual(train,'features')
    shuffled_learned, control_info = fit_isomer_residual(train,'shuffled')
    coefficient_rows.append(dict(fold=fold,ice=float(learned[0]),gl=float(learned[1]),
                                 shuffled_ice=float(shuffled_learned[0]),shuffled_gl=float(shuffled_learned[1]),
                                 fit=info,shuffled_fit=control_info))
    fold_rows.append(dict(fold=fold,train_identities=len(train_keys),test_identities=len(test_keys),
                          train_identity_sha256=hashlib.sha256('\n'.join(sorted(train_keys)).encode()).hexdigest(),
                          test_identity_sha256=hashlib.sha256('\n'.join(sorted(test_keys)).encode()).hexdigest()))
    for g in test:
        arms = {'base':None,'fixed_ice':(g['features'],np.array([.5,0.])),
                'fixed_ice_gl':(g['features'],np.array([.5,.5])),
                'learned':(g['features'],learned),'learned_shuffled':(g['shuffled'],shuffled_learned)}
        record = dict(gid=g['rows'][0]['gid'],key=g['key'],cls=g['cls'],fold=fold,present=bool(g['truth']))
        orders = {}
        for arm, setting in arms.items():
            order = list(range(len(g['rows'])))
            if setting is not None:
                x,w = setting
                fused = g['zbase']+x@w
                for indices in g['formulas']:
                    if len(indices)<2:
                        continue
                    moved = [indices[k] for k in np.argsort(-fused[indices],kind='stable')]
                    for slot, replacement in zip(indices,moved):
                        order[slot] = replacement
            assert sorted(order)==list(range(len(order)))
            assert all(g['rows'][slot]['formula']==g['rows'][j]['formula'] for slot,j in enumerate(order))
            rank = next((k for k,i in enumerate(order,1) if g['rows'][i]['label']==1),0)
            record[arm] = 1/rank if 0<rank<=25 else 0.
            record[arm+'_rank'] = rank
            orders[arm] = [g['rows'][i]['cand_key'] for i in order]
        original = next((1/r['rank'] for r in g['rows'] if r['label']==1 and r['rank']<=25),0.)
        assert record['base']==original
        predictions.append(record)
assert len(predictions)==216 and len({(r['key'],r['cls']) for r in predictions})==216
out = dict(scope=__doc__,status='completed_exploratory_not_confirmed',input_hashes=expected,
           identities=108,groups=216,folds=fold_rows,coefficients=coefficient_rows,
           platform=dict(python=platform.python_version(),numpy=np.__version__,polars=pl.__version__,scipy=scipy.__version__),
           controls='fixed weights .5, L2 .1, no tuning; same-formula joint shuffle is one fixed negative control, not a permutation p-value',
           exclusions='Exact-key non-MSG only; canonical aliases, source-model training independence and fresh cohort not established',
           metrics={},contrasts={})
lookup = {(r['key'],r['cls']):r for r in predictions}
arm_names = ['base','fixed_ice','fixed_ice_gl','learned','learned_shuffled']
values = np.array([[[lookup[(key,cls)][arm] for arm in arm_names] for cls in ('class2','class3')] for key in keys])
draws = np.random.default_rng(20261203).integers(0,len(keys),size=(10000,len(keys)))
for j,arm in enumerate(arm_names):
    out['metrics'][arm] = {cls:dict(mrr25=float(values[:,i,j].mean()),
        top1=sum(lookup[(key,cls)][arm+'_rank']==1 for key in keys)/len(keys),
        recall25=sum(0<lookup[(key,cls)][arm+'_rank']<=25 for key in keys)/len(keys)) for i,cls in enumerate(('class2','class3'))}
for a,b in [('learned','base'),('learned','fixed_ice'),('learned','fixed_ice_gl'),('learned','learned_shuffled'),('fixed_ice','base'),('fixed_ice_gl','base')]:
    diff=values[:,:,arm_names.index(a)]-values[:,:,arm_names.index(b)]
    boot=diff[draws].mean(axis=1)
    entry={'by_class':{cls:dict(delta=float(diff[:,i].mean()),ci90=np.quantile(boot[:,i],[.05,.95]).tolist(),
             wins=int((diff[:,i]>0).sum()),losses=int((diff[:,i]<0).sum()),
             lost_top1=sum(lookup[(key,cls)][b+'_rank']==1 and lookup[(key,cls)][a+'_rank']!=1 for key in keys),
             gained_top1=sum(lookup[(key,cls)][a+'_rank']==1 and lookup[(key,cls)][b+'_rank']!=1 for key in keys)) for i,cls in enumerate(('class2','class3'))}}
    for name,w in [('W_COMP',[.20,.55]),('W_C2',[.55,.20])]:
        entry[name]=dict(delta=float((diff@w).mean()),ci90=np.quantile(boot@w,[.05,.95]).tolist(),weights='internal scenario, no class1')
    out['contrasts'][a+'_minus_'+b]=entry
out['seconds']=time.monotonic()-t0
Path('/kaggle/working/isomer_residual_oof.json').write_text(json.dumps(out,indent=2,allow_nan=False))
pl.DataFrame(predictions).write_parquet('/kaggle/working/isomer_residual_oof_rows.parquet')
print(json.dumps(out,indent=2,allow_nan=False))
