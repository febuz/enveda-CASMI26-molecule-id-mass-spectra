"""Engine-2 ranker (Claude, 05-12; issue #56; owner 05-12: "Maak ook dit issue klaar, los het op").

Contract (ARCHITECTURE_CONTRACT.md): learn on ranker-role spectra only, select on dev, evaluate holdout once after the model
is frozen; the six frozen features come from runtime_contract.engine2_candidate_features (imported, never re-implemented);
candidate window 10 ppm with a 0.003 Da floor; same-role untrained candidate pools; spectrum-shuffle and metadata-only
controls; natural candidate recall and conditional MRR reported separately; train/dev gap % (owner rule 24-11).
Exports ranker.txt (LightGBM LambdaRank) and ranker_report.json with the feature-schema hash and every input hash.
No edits to runtime_contract.py, train.py, vendor/ or recovered_prepare/.

Definitions shared with inference.py (one source of truth):
  query        one (identity, adduct, instrument, mode) view group; rows in ascending row order
  single input the first row; merged input = engine2_merge_peaks over the first <= 4 rows (one row: identical to single)
  query mass   neutral mass from the first row's precursor m/z and adduct (the production numeric_contract formula),
               never the true identity mass, so a 0 ppm truth is not a free label
  models       fp32 forward, no autocast, eval mode (device-agnostic; SDPA with a boolean mask, no MHA fastpath)
Usage: python ranker.py --prepared ROOT --models MODEL_DIR --out OUT --config recovered_prepare/config.json --max-seconds S
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runtime_contract import FEATURE_NAMES, engine2_candidate_features, engine2_load_prepared, engine2_merge_peaks
from recovered_prepare.common import ADDUCTS, own_hash, own_sha

FEATURE_SCHEMA_SHA256 = hashlib.sha256(json.dumps(list(FEATURE_NAMES)).encode()).hexdigest()
PPM, MIN_DA, CAP, TOP = 10.0, 0.003, 128, 25
ELECTRON = .000548579909065
MONO = {'H': 1.00782503223, 'C': 12.0, 'N': 14.00307400443, 'O': 15.99491461957, 'Na': 22.9897692820, 'K': 38.9637064864,
        'Cl': 34.968852682, 'S': 31.9720711744, 'P': 30.97376199842, 'F': 18.99840316273, 'Br': 78.9183376, 'Li': 7.0160034366}
LGB_PARAMS = {'objective': 'lambdarank', 'metric': 'ndcg', 'eval_at': [TOP], 'lambdarank_truncation_level': TOP,
              'num_leaves': 15, 'learning_rate': 0.05, 'min_data_in_leaf': 20, 'feature_fraction': 1.0, 'bagging_fraction': 1.0,
              'seed': 20261205, 'deterministic': True, 'force_row_wise': True, 'num_threads': 4, 'verbose': -1}
MAX_ROUNDS, PATIENCE = 400, 30


def formula_mass(f):
    parts = re.findall(r'([A-Z][a-z]?)(\d*)', f)
    if ''.join(e+n for e, n in parts) != f or any(e not in MONO for e, _ in parts):
        raise ValueError(f'unsupported adduct formula {f!r}')
    return sum(MONO[e]*int(n or 1) for e, n in parts)


def neutral_mass(mz, adduct):
    """Same formula as campaign_20261117/numeric_contract.neutral_mass; NaN for an unparseable adduct."""
    p = re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])', adduct or '')
    if not p or not np.isfinite(mz):
        return float('nan')
    parts = re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)', p[2])
    if ''.join(s+n+f for s, n, f in parts) != p[2]:
        return float('nan')
    try:
        delta = sum((1 if s == '+' else -1)*int(n or 1)*formula_mass(f) for s, n, f in parts)
    except ValueError:
        return float('nan')
    n, z = int(p[1] or 1), int(p[3] or 1)*(1 if p[4] == '+' else -1)
    return (float(mz)*abs(z) - delta + z*ELECTRON)/n


def load_models(model_dir, fp_bits_path, n_bits, device):
    """single.pt + merged.pt in the train.py schema; any mismatch is an error (no fallback)."""
    import torch
    from vendor.fpmodel import FPNet
    fp_sha = own_sha(fp_bits_path); models = {}
    for phase in ('single', 'merged'):
        path = Path(model_dir)/f'{phase}.pt'
        ck = torch.load(path, map_location='cpu', weights_only=True)
        a = ck['architecture']
        if (ck.get('schema_version') != 1 or ck.get('phase') != phase or ck.get('fp_bits_sha256') != fp_sha
                or a['nbits'] != n_bits):
            raise ValueError(f'{phase}.pt does not match this preparation (phase/schema/fp_bits/nbits)')
        m = FPNet(a['nbits'], d=a['d'], layers=a['layers'], heads=a['heads'])
        m.load_state_dict(ck['state_dict'], strict=True); m.to(device).eval()
        models[phase] = m
    return models, {p: own_sha(Path(model_dir)/f'{p}.pt') for p in ('single', 'merged')}


def query_tensors(views, device):
    """views: list of (mz[128], it[128], precursor, adduct_ix, instrument, energy, mode) of one view group, row order.
    Returns the single input (first view) and the merged input (first <= 4 views), each as FPNet.forward arguments."""
    import torch
    first = views[0]; used = views[:4]
    if len(used) == 1:
        mm, mv = first[0], first[1]
    else:
        lists = [(np.asarray(v[0])[np.asarray(v[1]) > 0], np.asarray(v[1])[np.asarray(v[1]) > 0]) for v in used]
        mm, mv = engine2_merge_peaks([x[0] for x in lists], [x[1] for x in lists], float(first[2]))
    out = []
    for m, v, ce in ((first[0], first[1], first[5]), (mm, mv, float(np.mean([u[5] for u in used])))):
        mz = np.zeros(128, np.float32); it = np.zeros(128, np.float32)
        m = np.asarray(m, np.float32); v = np.asarray(v, np.float32); mz[:len(m)] = m; it[:len(v)] = v
        out.append((mz, it, it <= 0, np.float32(first[2]), np.int64(first[3]), np.int64(first[4]), np.float32(ce), np.float32(first[6])))
    return out[0], out[1]


def predict(models, inputs_single, inputs_merged, device, batch=256):
    """Bit probabilities (float64 [n, nbits]) from both models, fp32 forward, no autocast."""
    import torch
    res = {}
    for phase, inputs in (('single', inputs_single), ('merged', inputs_merged)):
        outs = []
        with torch.inference_mode():
            for s in range(0, len(inputs), batch):
                cols = list(zip(*inputs[s:s+batch]))
                args = [torch.as_tensor(np.stack(c), device=device) for c in cols]
                logits = models[phase](*args).float()
                if not torch.isfinite(logits).all():
                    raise FloatingPointError(f'non-finite {phase} logits')
                outs.append(torch.sigmoid(logits).double().cpu().numpy())
        res[phase] = np.concatenate(outs) if outs else np.zeros((0, 0))
    return res['single'], res['merged']


def build_queries(data, role, count, seed):
    """Deterministic sample of view groups of one role; query mass from precursor + adduct."""
    meta = data['meta']; keys, starts, order = data['group_index']
    first_rows = order[starts[:-1]]
    roles = data['structure_roles'][meta['iid'][first_rows]]
    cand = np.flatnonzero(roles == role)
    rng = np.random.default_rng(seed)
    # one group per identity first (identities sampled uniformly), then deterministic order
    iids = meta['iid'][first_rows[cand]]; perm = rng.permutation(len(cand)); seen = set(); chosen = []
    for j in perm:
        if iids[j] not in seen:
            seen.add(iids[j]); chosen.append(cand[j])
        if len(chosen) >= count:
            break
    out = []
    for g in sorted(chosen):
        rows = np.sort(order[starts[g]:starts[g+1]])
        r0 = rows[0]; qm = neutral_mass(float(meta['precursor'][r0]), ADDUCTS[int(meta['adduct'][r0])])
        if not np.isfinite(qm) or qm <= 0:
            continue
        views = [(np.asarray(data['mz'][r]), np.asarray(data['intensity'][r]), float(meta['precursor'][r]), int(meta['adduct'][r]),
                  int(meta['instrument'][r]), float(meta['energy'][r]), float(meta['mode'][r])) for r in rows]
        out.append({'iid': int(meta['iid'][r0]), 'mass': qm, 'views': views})
    return out


def candidate_pool(data, role, query_mass, keys_hash):
    """Same-role identities within max(10 ppm, 0.003 Da); at most CAP, nearest first, ties by a fixed key hash."""
    ids = np.flatnonzero(data['structure_roles'] == role); m = np.asarray(data['masses'])[ids]
    tol = max(query_mass*PPM*1e-6, MIN_DA)
    inside = ids[np.abs(m - query_mass) <= tol]
    if len(inside) > CAP:
        d = np.abs(np.asarray(data['masses'])[inside] - query_mass)
        inside = inside[np.lexsort((keys_hash[inside], d))][:CAP]
    return np.sort(inside)


def featurize(data, queries, ps, pm, role, keys_hash, shuffle_seed=None):
    """Feature blocks per query; with shuffle_seed the spectra are permuted across queries (spectrum-shuffle control)."""
    fp = data['fingerprints']; nb = data['n_bits']; prior = np.asarray(data['bit_prior'], np.float64)
    src = np.arange(len(queries))
    if shuffle_seed is not None and len(queries) > 1:
        src = (src + 1 + np.random.default_rng(shuffle_seed).integers(0, len(queries)-1)) % len(queries)   # derangement
    blocks = []
    for i, q in enumerate(queries):
        pool = candidate_pool(data, role, q['mass'], keys_hash)
        if not len(pool):
            blocks.append({'iid': q['iid'], 'pool': pool, 'X': np.zeros((0, len(FEATURE_NAMES)), np.float32), 'y': np.zeros(0)}); continue
        bits = np.unpackbits(np.asarray(fp[pool]), axis=1)[:, :nb]
        X = engine2_candidate_features(ps[src[i]], pm[src[i]], bits, np.asarray(data['masses'])[pool], q['mass'], prior)
        blocks.append({'iid': q['iid'], 'pool': pool, 'X': X, 'y': (pool == q['iid']).astype(np.float64)})
    return blocks


def ranks_of_truth(blocks, scores):
    """1-based rank of the truth per query (ties broken pessimistically); None when the truth is not in the pool."""
    out = []
    for b, s in zip(blocks, scores):
        if not b['y'].any():
            out.append(None); continue
        t = int(np.flatnonzero(b['y'])[0]); out.append(int((s > s[t]).sum() + (s == s[t]).sum()))   # ties count against us
    return out


def summarize(blocks, ranks):
    n = len(blocks); inpool = [r for r in ranks if r is not None]
    informative = [r for b, r in zip(blocks, ranks) if r is not None and len(b['pool']) > 1]
    rr = lambda r: (1.0/r if r is not None and r <= TOP else 0.0)
    return {'queries': n, 'natural_recall': round(len(inpool)/max(n, 1), 4), 'informative_queries': len(informative),
            'mean_pool_size': round(float(np.mean([len(b['pool']) for b in blocks])) if n else 0., 2),
            'mrr25_all': round(float(np.mean([rr(r) for r in ranks])) if n else 0., 5),
            'mrr25_conditional': round(float(np.mean([rr(r) for r in inpool])) if inpool else 0., 5),
            'mrr25_informative': round(float(np.mean([rr(r) for r in informative])) if informative else 0., 5),
            'top1_conditional': round(float(np.mean([r == 1 for r in inpool])) if inpool else 0., 5)}


def random_expectation(blocks):
    """Expected conditional MRR@25 of a uniformly random order (truth in pool)."""
    v = [float(np.mean([1.0/r for r in range(1, min(len(b['pool']), TOP)+1)]) * min(len(b['pool']), TOP)/len(b['pool']))
         for b in blocks if b['y'].any()]
    return round(float(np.mean(v)) if v else 0., 5)


def paired_bootstrap(a, b, n=2000, seed=20261205):
    a, b = np.asarray(a, float), np.asarray(b, float); rng = np.random.default_rng(seed)
    if not len(a):
        return [0., 0., 0.]
    idx = rng.integers(0, len(a), (n, len(a))); d = (a[idx] - b[idx]).mean(1)
    return [round(float((a-b).mean()), 5), round(float(np.quantile(d, .05)), 5), round(float(np.quantile(d, .95)), 5)]


def per_query_rr(blocks, scores):
    return [(1.0/r if r is not None and r <= TOP else 0.0) for r in ranks_of_truth(blocks, scores)]


def main(argv=None):
    import lightgbm as lgb, torch
    ap = argparse.ArgumentParser()
    for k in ('prepared', 'models', 'out', 'config'):
        ap.add_argument('--'+k, required=True)
    ap.add_argument('--max-seconds', type=float, required=True); a = ap.parse_args(argv)
    t0 = time.monotonic(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(Path(a.config).read_text()); device = 'cuda' if torch.cuda.is_available() else 'cpu'
    def check_time(stage):
        if time.monotonic() - t0 > a.max_seconds:
            raise TimeoutError(f'ranker exceeded --max-seconds at {stage}')
    data = engine2_load_prepared(a.prepared)
    prior_file = np.load(Path(a.models)/'bit_prior.npy', allow_pickle=False)
    if not np.array_equal(prior_file, data['bit_prior']):
        raise ValueError('bit_prior.npy in the model dir differs from the prepared train-role prior')
    models, model_sha = load_models(a.models, Path(a.prepared)/'fp_bits.npy', data['n_bits'], device)
    keys = data['structures']['metric_key'].to_list(); keys_hash = np.asarray([own_hash(k) for k in keys], np.uint64)
    roles = {'ranker': 1, 'dev': 2, 'holdout': 3}; nq = {'ranker': int(cfg['ranker_queries']), 'dev': int(cfg['evaluation_queries_per_role']),
                                                         'holdout': int(cfg['evaluation_queries_per_role'])}
    sets = {}
    for name in ('ranker', 'dev'):                    # holdout is featurized only after the model is frozen
        q = build_queries(data, roles[name], nq[name], seed=7700 + roles[name])
        ins = [query_tensors(x['views'], device) for x in q]
        ps, pm = predict(models, [i[0] for i in ins], [i[1] for i in ins], device)
        sets[name] = (q, ps, pm, featurize(data, q, ps, pm, roles[name], keys_hash)); check_time(f'features {name}')
    def to_lgb(blocks):
        use = [b for b in blocks if b['y'].any() and len(b['pool']) > 1]
        return (np.concatenate([b['X'] for b in use]), np.concatenate([b['y'] for b in use]), [len(b['pool']) for b in use])
    Xtr, ytr, gtr = to_lgb(sets['ranker'][3]); Xdv, ydv, gdv = to_lgb(sets['dev'][3])
    dtrain = lgb.Dataset(Xtr, ytr, group=gtr, feature_name=list(FEATURE_NAMES), free_raw_data=False)
    ddev = lgb.Dataset(Xdv, ydv, group=gdv, reference=dtrain, free_raw_data=False)
    booster = lgb.train(LGB_PARAMS, dtrain, num_boost_round=MAX_ROUNDS, valid_sets=[ddev], valid_names=['dev'],
                        callbacks=[lgb.early_stopping(PATIENCE, verbose=False)])
    booster.save_model(str(out/'ranker.txt'), num_iteration=booster.best_iteration)   # frozen from here on
    frozen = lgb.Booster(model_file=str(out/'ranker.txt')); check_time('ranker trained')
    score = lambda blocks: [frozen.predict(b['X']) if len(b['X']) else np.zeros(0) for b in blocks]
    report = {'status': 'TRAINED_UNPROMOTED', 'device': device, 'feature_names': list(FEATURE_NAMES),
              'feature_schema_sha256': FEATURE_SCHEMA_SHA256, 'lgb_params': LGB_PARAMS, 'best_iteration': int(booster.best_iteration),
              'window': {'ppm': PPM, 'min_da': MIN_DA, 'cap': CAP, 'pool': 'same role, all identities of that role'}, 'roles': {}}
    for name in ('ranker', 'dev'):
        blocks = sets[name][3]; report['roles'][name] = summarize(blocks, ranks_of_truth(blocks, score(blocks)))
    tr, dv = report['roles']['ranker']['mrr25_conditional'], report['roles']['dev']['mrr25_conditional']
    report['train_dev_gap_pct'] = round(100*(tr - dv)/tr, 2) if tr else None
    # controls on dev (same pools): metadata-only (mass), unlearned FP similarity, spectrum shuffle, random order
    q, ps, pm, blocks = sets['dev']
    learned = per_query_rr(blocks, score(blocks))
    controls = {'mass_only': per_query_rr(blocks, [-b['X'][:, 5] for b in blocks]),
                'tanimoto_single': per_query_rr(blocks, [b['X'][:, 0] for b in blocks])}
    shuffled = featurize(data, q, ps, pm, roles['dev'], keys_hash, shuffle_seed=99)
    controls['spectrum_shuffle'] = per_query_rr(shuffled, score(shuffled))
    report['dev_controls'] = {k: round(float(np.mean(v)), 5) for k, v in controls.items()} | {'random_expectation': random_expectation(blocks)}
    report['dev_learned_all'] = round(float(np.mean(learned)), 5)
    report['dev_vs_controls_paired90'] = {k: paired_bootstrap(learned, v) for k, v in controls.items()}
    report['beats_all_controls'] = all(v[1] > 0 for v in report['dev_vs_controls_paired90'].values())
    # holdout: once, after the freeze
    hq = build_queries(data, roles['holdout'], nq['holdout'], seed=7703)
    ins = [query_tensors(x['views'], device) for x in hq]
    hps, hpm = predict(models, [i[0] for i in ins], [i[1] for i in ins], device)
    hb = featurize(data, hq, hps, hpm, roles['holdout'], keys_hash)
    report['roles']['holdout'] = summarize(hb, ranks_of_truth(hb, score(hb)))
    report['hashes'] = {'ranker.txt': own_sha(out/'ranker.txt'), 'single.pt': model_sha['single'], 'merged.pt': model_sha['merged'],
                        'bit_prior.npy': own_sha(Path(a.models)/'bit_prior.npy'), 'fp_bits.npy': own_sha(Path(a.prepared)/'fp_bits.npy'),
                        'ranker.py': own_sha(Path(__file__)), 'runtime_contract.py': own_sha(HERE/'runtime_contract.py'),
                        'vendor/fpmodel.py': own_sha(HERE/'vendor/fpmodel.py'), 'config': own_sha(a.config),
                        'preparation_receipt.json': own_sha(Path(a.prepared)/'preparation_receipt.json')}
    report['seconds'] = round(time.monotonic() - t0, 1)
    (out/'ranker_report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps({'stage': 'ranker_done', 'roles': report['roles'], 'gap_pct': report['train_dev_gap_pct'],
                      'controls': report['dev_controls'], 'beats_all_controls': report['beats_all_controls']}), flush=True)
    return report


if __name__ == '__main__':
    main()
