"""T4x2 probe v2: persistent workers, larger shards, exact parity. Synthetic data only.

A  baseline: one process, Polars window features on all rows, XGBoost predict on cuda:0.
E2 two persistent worker processes (spawn), each owns whole molecules (LPT), builds its own
   features and predicts on cuda:i. Worker start-up (imports, model load, warm-up) is timed
   separately and is NOT included in the per-run wall time.
Each run is repeated REPS times; medians are reported. Parity is checked on every run.
SMOKE=1 scales down and uses device cpu, to check the code path before a GPU session.
"""
import json, os, sys, time, statistics
import multiprocessing as mp

SMOKE = os.environ.get('SMOKE') == '1'
OUT = '/kaggle/working' if os.path.isdir('/kaggle/working') else '/tmp/probe_v2_out'
os.makedirs(OUT, exist_ok=True)
N_MOL = 300 if SMOKE else 1500
REPS = 2 if SMOKE else 3
F = 72
DEV_A = 'cpu' if SMOKE else 'cuda:0'


def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)


def build_features(X, mol):
    """Polars window features per molecule: centred value, rank within molecule, and group max."""
    import polars as pl
    cols = {f'f{j}': X[:, j] for j in range(X.shape[1])}
    df = pl.DataFrame({**cols, 'mol': mol})
    exprs = []
    for j in range(X.shape[1]):
        c = f'f{j}'
        exprs.append((pl.col(c) - pl.col(c).mean().over('mol')).alias(f'c{j}'))
        if j % 3 == 0:
            exprs.append(pl.col(c).rank('ordinal').over('mol').cast(pl.Float32).alias(f'r{j}'))
        if j % 5 == 0:
            exprs.append(pl.col(c).max().over('mol').alias(f'm{j}'))
    out = df.with_columns(exprs).select([e.meta.output_name() for e in exprs])
    return out.to_numpy().astype('float32')


def predict(model_path, feats, device):
    import xgboost as xgb
    b = xgb.Booster()
    b.load_model(model_path)
    b.set_param({'device': device, 'nthread': 2 if SMOKE else 0})
    d = xgb.DMatrix(feats)
    return b.predict(d).astype('float32')


def worker(idx, device, raw_path, model_path, conn):
    import numpy as np
    raw = np.load(raw_path, mmap_mode='r')
    X_all, mol_all = raw['X'], raw['mol']
    t0 = time.perf_counter()
    import xgboost as xgb  # noqa: F401  (import cost counted in start-up)
    warm = predict(model_path, np.zeros((64, F), 'float32'), device)
    conn.send({'ready': True, 'startup_s': round(time.perf_counter() - t0, 4)})
    while True:
        msg = conn.recv()
        if msg is None:
            break
        rows = msg
        t1 = time.perf_counter()
        X = np.asarray(X_all[rows])
        mol = mol_all[rows]
        feats = build_features(X, mol)
        t2 = time.perf_counter()
        s = predict(model_path, feats, device)
        t3 = time.perf_counter()
        conn.send({'rows': rows, 'scores': s, 'feature_s': t2 - t1, 'predict_s': t3 - t2})
    conn.close()


def lpt(sizes, k):
    loads = [0] * k
    out = {}
    for m in sorted(sizes, key=lambda m: (-sizes[m], m)):
        s = min(range(k), key=lambda i: (loads[i], i))
        out[m] = s
        loads[s] += sizes[m]
    return out, loads


def main():
    import numpy as np
    import xgboost as xgb
    rng = np.random.default_rng(20261213)
    sizes_arr = rng.integers(150, 600 if SMOKE else 4200, N_MOL)
    n = int(sizes_arr.sum())
    mol = np.repeat(np.arange(N_MOL, dtype=np.int64), sizes_arr)
    X = rng.normal(size=(n, F)).astype(np.float32)
    y = ((X[:, 0] + X[:, 1] * X[:, 2] + rng.normal(scale=0.5, size=n)) > 0).astype(np.float32)
    log(f'synthetic rows={n} molecules={N_MOL} features={F} smoke={SMOKE}')

    raw_path = os.path.join(OUT, 'raw.npz')
    np.savez(raw_path, X=X, mol=mol)

    # Train a fixed model on the features of the first 200 molecules (synthetic, not competition data).
    train_mask = mol < 200
    feat_full = build_features(X, mol)
    d = xgb.DMatrix(feat_full[train_mask], label=y[train_mask])
    params = {'objective': 'binary:logistic', 'max_depth': 6, 'tree_method': 'hist',
              'device': DEV_A, 'eta': 0.1, 'nthread': 2 if SMOKE else 0}
    bst = xgb.train(params, d, num_boost_round=40 if SMOKE else 200)
    model_path = os.path.join(OUT, 'model.json')
    bst.save_model(model_path)
    log('model trained and saved')

    # A: baseline single process on one GPU, full features every run.
    a_times, a_scores = [], None
    for r in range(REPS):
        t0 = time.perf_counter()
        f = build_features(X, mol)
        t1 = time.perf_counter()
        s = predict(model_path, f, DEV_A)
        t2 = time.perf_counter()
        a_times.append({'total_s': t2 - t0, 'feature_s': t1 - t0, 'predict_s': t2 - t1})
        a_scores = s
    log(f'A median total={statistics.median(x["total_s"] for x in a_times):.3f}s')

    # E2: persistent workers, LPT over whole molecules.
    msizes = {int(m): int(sizes_arr[m]) for m in range(N_MOL)}
    assign, loads = lpt(msizes, 2)
    row_of = [np.nonzero(np.isin(mol, [m for m in range(N_MOL) if assign[m] == s]))[0] for s in (0, 1)]
    ctx = mp.get_context('spawn')
    pipes, procs, startup = [], [], []
    t_start = time.perf_counter()
    for i, dev in enumerate(['cuda:0', 'cuda:1'] if not SMOKE else ['cpu', 'cpu']):
        a, b = ctx.Pipe()
        p = ctx.Process(target=worker, args=(i, dev, raw_path, model_path, b))
        p.start()
        pipes.append(a)
        procs.append(p)
    for a in pipes:
        startup.append(a.recv())
    startup_wall = time.perf_counter() - t_start
    log(f'E2 workers ready, startup_wall={startup_wall:.2f}s')

    e2_times, e2_ok = [], []
    for r in range(REPS):
        t0 = time.perf_counter()
        for i, a in enumerate(pipes):
            a.send(row_of[i])
        res = [a.recv() for a in pipes]
        wall = time.perf_counter() - t0
        merged = np.empty(n, dtype='float32')
        for rr in res:
            merged[rr['rows']] = rr['scores']
        exact = bool(np.array_equal(merged, a_scores))
        e2_ok.append({'exact': exact, 'max_abs_diff': float(np.max(np.abs(merged - a_scores)))})
        e2_times.append({'wall_s': wall,
                         'worker_feature_s': [round(x['feature_s'], 4) for x in res],
                         'worker_predict_s': [round(x['predict_s'], 4) for x in res]})
        log(f'E2 run {r}: wall={wall:.3f}s exact={exact}')
    for a in pipes:
        a.send(None)
    for p in procs:
        p.join(timeout=60)

    a_med = statistics.median(x['total_s'] for x in a_times)
    e_med = statistics.median(x['wall_s'] for x in e2_times)
    report = {
        'smoke': SMOKE, 'rows': n, 'molecules': N_MOL, 'features': F, 'reps': REPS,
        'lpt_shard_rows': loads, 'lpt_imbalance_pct': round((max(loads) / (sum(loads) / 2) - 1) * 100, 5),
        'A_single_gpu_runs': a_times, 'A_median_total_s': round(a_med, 4),
        'E2_startup': startup, 'E2_startup_wall_s': round(startup_wall, 3),
        'E2_runs': e2_times, 'E2_median_wall_s': round(e_med, 4),
        'E2_parity': e2_ok,
        'E2_all_runs_exact': all(x['exact'] for x in e2_ok),
        'speedup_E2_vs_A_x': round(a_med / e_med, 3),
        'note': 'speedup excludes worker start-up; Polars threads are shared between concurrent workers',
    }
    with open(os.path.join(OUT, 't4x2_probe_v2_report.json'), 'w') as fh:
        json.dump(report, fh, indent=1)
    print(json.dumps({k: report[k] for k in ['A_median_total_s', 'E2_median_wall_s', 'speedup_E2_vs_A_x',
                                              'E2_all_runs_exact', 'lpt_imbalance_pct']}, indent=1), flush=True)


if __name__ == '__main__':
    main()
