"""Arm step for Kaggle: re-rank the driver's E5 frame with a joint-matrix arm plus its gate (Claude, 6 December 2026).

Decision object (PREREG_P1_P3.md, S3 addendum and the deploy addendum): arm score s from model_<ARM>.txt over the E5
frame plus the channel blocks; the gate p from gate_<ARM>.txt; when p >= theta the E0 top-1 (baseline = _e5 + M1-only
BIO5) is pinned to rank 1, otherwise the whole list follows s; ranks 2-25 always follow s. This replicates e_arms.py:
* dedup per (view, cand_key), keeping the highest baseline, ties by cand_key (prepare_e5_full.py);
* channel block per view: x, x_z (mean/std over the view, std ddof 1 + 1e-9), x_rank (ordinal, descending, ties in
  frame order, nulls stay null), x_gap (x - max), x_avail (add_block in e_arms.py);
* arm and gate features in their .features.json order; a missing column is an error, never a zero fill;
* gate features and the final order use ranks over the frame sorted by (view, cand_key) (fit_predict / views()).
Then the driver's output rule: official_key dedup over output_smiles, top 25. Views the driver did not score in the E5
branch (absent from the dump) keep the driver's row unchanged.

Channel U (UltraMS U-head v1): the V39z code (ums_channel.py) over EVERY dumped candidate, not only the top 25:
score = sum_i w_i <z_i, e_c>, w = log1p(n_peaks) normalised, exactly as ums_r3_scores.py / ums_pool_test.py.
Channels S and U2 are added only when their arm passes (separate inputs, --s-scores / --u2-scores parquet with
molecule_id, cand_smiles, score).
Usage: python3 arm_step.py --work W --dump W/e5_dump.parquet --arm-dir D --arm E1S --test T --ultrams U --head H --bpi B
"""
import argparse, hashlib, importlib.util, json, os, sys, time
from pathlib import Path

import numpy as np
import polars as pl

NCPU = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else max(1, os.cpu_count() or 1)   # usable CPUs (Kaggle: 4)


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def add_block(d, name, s, on=('molecule_id', 'cand_smiles')):
    """e_arms.add_block on the deduped frame (frame order = baseline desc, cand_key)."""
    d = d.join(s, on=list(on), how='left', maintain_order='left')
    return d.with_columns(pl.col(name).is_not_null().cast(pl.Int8).alias(f'{name}_avail'),
                          ((pl.col(name) - pl.col(name).mean().over('molecule_id')) / (pl.col(name).std().over('molecule_id') + 1e-9)).alias(f'{name}_z'),
                          pl.col(name).rank('ordinal', descending=True).over('molecule_id').alias(f'{name}_rank'),
                          (pl.col(name) - pl.col(name).max().over('molecule_id')).alias(f'{name}_gap'))


def feats_parallel(BPI, smis):
    """build_pc_index.feats over chunks in worker processes (fork, before any torch op); per-molecule, so identical to one call."""
    import multiprocessing as mp
    sys.modules['build_pc_index'] = BPI   # pickled by reference in the workers
    chunks = [smis[i:i + 5000] for i in range(0, len(smis), 5000)]
    with mp.get_context('fork').Pool(NCPU) as pool:
        res = pool.map(BPI.feats, chunks)
    if not res:
        return BPI.feats([])
    return ([x for r in res for x in r[0]], [x for r in res for x in r[1]], *[np.concatenate([r[k] for r in res]) for k in range(2, 7)])


def u_scores(a, frame, BPI):
    """U-head v1 scores for every (molecule_id, cand_smiles) of the frame: ums_channel.py's code path, all candidates."""
    allsmi = sorted(set(frame['cand_smiles'].to_list()))
    _, _, r2, r3, mc, de, fok = feats_parallel(BPI, allsmi)   # first: forks before torch starts its thread pools
    import torch
    torch.set_num_threads(NCPU); torch.backends.cuda.matmul.allow_tf32 = False
    spec = importlib.util.spec_from_file_location('ums_channel', a.ums_channel); UC = importlib.util.module_from_spec(spec); spec.loader.exec_module(UC)
    sys.path[:0] = [str(Path(a.ums_channel).parent), str(Path(a.ums_channel).parent / 'src')]
    from ums_head_model import make_uhead
    hdir = Path(a.head); cfg = json.loads((hdir / 'head_config.json').read_text())
    assert sha(hdir / 'uhead.pt') == cfg['uhead_sha256'], 'U-head hash mismatch'

    class ResBlock(torch.nn.Module):   # identical to ums_channel.main (the CAS9 ResBlock)
        def __init__(self, d, dropout=0.15):
            super().__init__()
            self.net = torch.nn.Sequential(torch.nn.LayerNorm(d), torch.nn.Linear(d, d), torch.nn.GELU(), torch.nn.Dropout(dropout), torch.nn.Linear(d, d), torch.nn.Dropout(dropout))

        def forward(self, x):
            return x + self.net(x)
    head = make_uhead(cfg['meta_dim'], cfg['mol_dim'], cfg['nbits_fp'], ResBlock)
    head.load_state_dict(torch.load(hdir / 'uhead.pt', map_location='cpu', weights_only=True)); head.eval()
    ums = UC.load_ultrams(Path(a.ultrams)); col = ums.batch_converter()
    mids, spectra, META, npk, ok = UC.read_test(a.test, cfg['adducts']); assert META.shape[1] == cfg['meta_dim']
    Z = np.zeros((len(spectra), 512), np.float32); idx = np.flatnonzero(ok)
    with torch.inference_mode():
        for s in range(0, len(idx), 32):
            ii = idx[s:s + 32]; b = col([{'mz': spectra[i][0], 'intensity': spectra[i][1], 'precursor_mz': float(spectra[i][2])} for i in ii])
            Z[ii] = head.encode_uspec(ums(b['peaks'], b['attention_mask'], b['precursor_mz']), torch.from_numpy(META[ii])).numpy()
    by_mol = {}
    for j, mid in enumerate(mids):
        if ok[j]:
            by_mol.setdefault(mid, []).append(j)
    X = np.c_[np.unpackbits(r2, axis=1)[:, :4096], np.unpackbits(r3, axis=1)[:, :2048], np.unpackbits(mc, axis=1)[:, :167], de.astype(np.float32)].astype(np.float32)
    assert X.shape[1] == cfg['mol_dim']
    with torch.inference_mode():
        EM = np.concatenate([head.encode_mol(torch.from_numpy(X[s:s + 4096])).numpy() for s in range(0, len(X), 4096)]) if len(X) else np.zeros((0, 512), np.float32)
    sidx = {s: i for i, s in enumerate(allsmi)}
    out_m, out_s, out_v = [], [], []
    for (mid,), g in frame.select('molecule_id', 'cand_smiles').unique(maintain_order=True).group_by(['molecule_id'], maintain_order=True):
        js = by_mol.get(mid)
        if not js:
            continue   # no usable query vector: the block stays null for the whole view (dev: score null, never 0)
        w = np.log1p(np.maximum(npk[js], 1.)); w = w / w.sum(); zq = w @ Z[js]
        for s in g['cand_smiles'].to_list():
            i = sidx[s]
            if fok[i]:
                out_m.append(mid); out_s.append(s); out_v.append(float(zq @ EM[i]))
    return pl.DataFrame({'molecule_id': out_m, 'cand_smiles': out_s, 'u': out_v}, schema={'molecule_id': pl.String, 'cand_smiles': pl.String, 'u': pl.Float64}), \
        {'spectra': len(spectra), 'spectra_embedded': int(ok.sum()), 'smiles': len(allsmi), 'smiles_featurised': int(np.asarray(fok).sum())}


def rerank(d, model, gate, feats, gf, theta, ub):
    """e_arms.py fit_predict order + views() + gated(): returns the frame ranked by the gated arm order (_r) and the view table."""
    d = d.sort('molecule_id', 'cand_key', maintain_order=True)
    d = d.with_columns(pl.Series('s', model.predict(d.select(feats).to_numpy().astype(np.float32))))
    x = d.with_columns(*[pl.col(c).fill_null(-1e9).rank('ordinal', descending=True).over('molecule_id').alias('r_' + c) for c in ('baseline', 's', ub)])
    f1 = lambda c, r: pl.col(c).filter(pl.col(r) == 1).first()
    V = x.group_by('molecule_id', maintain_order=True).agg(
        pl.len().alias('n_cand'),
        (f1('baseline', 'r_baseline') - pl.col('baseline').filter(pl.col('r_baseline') == 2).first()).alias('b_margin'),
        (f1('s', 'r_s') - pl.col('s').filter(pl.col('r_s') == 2).first()).alias('a_margin'),
        (f1(ub, 'r_' + ub) - pl.col(ub).filter(pl.col('r_' + ub) == 2).first()).alias('u_margin'),
        f1('dmax', 'r_baseline').alias('b1_dmax'), f1('dmargin', 'r_baseline').alias('b1_dmargin'), f1('library', 'r_baseline').alias('b1_library'),
        (f1('cand_key', 'r_s') == f1('cand_key', 'r_baseline')).cast(pl.Int8).alias('agree_a'),
        (f1('cand_key', 'r_' + ub) == f1('cand_key', 'r_baseline')).cast(pl.Int8).alias('agree_u'),
        f1('cand_key', 'r_baseline').alias('b_top1'), f1('cand_key', 'r_s').alias('a_top1'))
    p = gate.predict(V.select(gf).to_numpy().astype(np.float32)); V = V.with_columns(pl.Series('p', p), pl.Series('keep', p >= theta))
    x = x.join(V.select('molecule_id', 'keep'), on='molecule_id', maintain_order='left').with_columns(
        pl.when(pl.col('keep') & (pl.col('r_baseline') == 1)).then(pl.lit(1e9)).otherwise(pl.col('s')).alias('_g'))
    x = x.with_columns(pl.col('_g').rank('ordinal', descending=True).over('molecule_id').alias('_r')).sort('molecule_id', '_r', maintain_order=True)
    return x, V, p


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ('work', 'dump', 'arm-dir', 'arm', 'test', 'ultrams', 'head', 'bpi', 'ums-channel', 'project'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--s-scores'); ap.add_argument('--u2-scores')
    a = ap.parse_args(argv); t0 = time.monotonic(); work = Path(a.work); adir = Path(a.arm_dir)
    # as ums_channel.main: build_pc_index asserts pandas is absent; load it first, then block the optional pandas imports of
    # lightgbm / sklearn (a hard pandas dependency would then fail loudly instead of passing silently)
    spec = importlib.util.spec_from_file_location('build_pc_index', a.bpi); BPI = importlib.util.module_from_spec(spec); spec.loader.exec_module(BPI)
    sys.modules.setdefault('pandas', None)
    import lightgbm as lgb
    sys.path.insert(0, a.project)
    from polars_catalogue_inference import official_key
    man = json.loads((adir / 'arm_manifest.json').read_text())
    assert man['arm'] == a.arm and man['theta'] is not None
    for f, h in man['sha256'].items():
        assert sha(adir / f) == h, f'arm asset hash mismatch: {f}'
    feats = json.loads((adir / f'model_{a.arm}.txt.features.json').read_text()); gf = json.loads((adir / f'gate_{a.arm}.features.json').read_text())
    model = lgb.Booster(model_file=str(adir / f'model_{a.arm}.txt')); gate = lgb.Booster(model_file=str(adir / f'gate_{a.arm}.txt'))
    theta, ub = float(man['theta']), man['gate_channel']
    raw = pl.read_parquet(a.dump)
    d = raw.sort(['molecule_id', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True).unique(subset=['molecule_id', 'cand_key'], keep='first', maintain_order=True)
    st = {'arm': a.arm, 'theta': theta, 'dump_rows': raw.height, 'rows_dedup': d.height, 'views': d['molecule_id'].n_unique()}
    blocks = man['blocks']
    if 'u' in blocks:
        us, st['u'] = u_scores(a, d, BPI); d = add_block(d, 'u', us)
    for b, path in (('s', a.s_scores), ('u2', a.u2_scores)):
        if b in blocks:
            s = pl.read_parquet(path, columns=['molecule_id', 'cand_smiles', 'score']).rename({'score': b}).unique(['molecule_id', 'cand_smiles'])
            d = add_block(d, b, s)
    st['block_coverage'] = {b: round(float(d[f'{b}_avail'].mean()), 4) for b in blocks}
    miss = [c for c in feats + ['dmax', 'dmargin', 'library'] if c not in d.columns]
    assert not miss, f'missing arm features: {miss}'
    d.select(['molecule_id', 'cand_key', 'cand_smiles'] + [pl.col(b).alias(f'chan_{b}') for b in blocks]).write_parquet(work / f'arm_channels_{a.arm}.parquet')
    x, V, p = rerank(d, model, gate, feats, gf, theta, ub)   # note: as in e_arms.py the arm score is written to column 's' after prediction
    x.select('molecule_id', 'cand_key', pl.col('s').alias('arm_score'), '_r').write_parquet(work / f'arm_scores_{a.arm}.parquet')
    lists = {}
    for (mid,), g in x.select('molecule_id', 'output_smiles').group_by(['molecule_id'], maintain_order=True):
        out, seen = [], set()
        for smi in g['output_smiles'].to_list():
            k = official_key(smi)
            if k is None or k in seen:
                continue
            seen.add(k); out.append((smi, k))
            if len(out) == 25:
                break
        lists[mid] = out
    sub = pl.read_csv(work / 'submission.csv', schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
    old = dict(zip(sub['molecule_id'].to_list(), sub['smiles'].to_list()))
    detail = [json.loads(l) for l in (work / 'molecule_detail.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    prod_top1 = {m: s.split(';')[0] for m, s in old.items()}
    st.update(kept_views=int(V['keep'].sum()), arm_order_views=int((~V['keep']).sum()), views_not_in_dump=sum(1 for m in old if m not in lists),
              top1_changed_vs_driver=sum(1 for m, l in lists.items() if l and l[0][0] != prod_top1.get(m)),
              arm_top1_differs_from_e0=int((V['a_top1'] != V['b_top1']).sum()),
              n_cand_quantiles=[float(q) for q in np.quantile(V['n_cand'].to_numpy(), [0, .1, .5, .9, 1])],
              p_quantiles=[float(q) for q in np.quantile(p, [0, .1, .5, .9, 1])])
    newd = []
    for dd in detail:
        m = dd['molecule_id']
        if m in lists and lists[m]:
            old[m] = ';'.join(s for s, _ in lists[m]); dd = {**dd, 'smiles': [s for s, _ in lists[m]], 'keys': [k for _, k in lists[m]], 'arm': a.arm}
        newd.append(dd)
    tmp = work / 'submission.arm.pending.csv'
    pl.DataFrame({'molecule_id': sub['molecule_id'], 'smiles': [old[m] for m in sub['molecule_id'].to_list()]}).write_csv(tmp)
    re = pl.read_csv(tmp, schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
    assert re.height == sub.height and re['smiles'].null_count() == 0 and set(re['molecule_id']) == set(sub['molecule_id'])
    assert all(1 <= len(s.split(';')) <= 25 for s in re['smiles'].to_list())
    tmp.replace(work / 'submission.csv')
    (work / 'molecule_detail.jsonl').write_text(''.join(json.dumps(dd) + '\n' for dd in newd), encoding='utf-8')
    V.write_parquet(work / f'arm_views_{a.arm}.parquet')
    audit = json.loads((work / 'submission_audit.json').read_text())
    audit.update(status='passed', submission_sha256=sha(work / 'submission.csv'), arm_step={**st, 'manifest': man, 'script_sha256': sha(__file__),
                 'seconds': round(time.monotonic() - t0, 1), 'pandas_imported': sys.modules.get('pandas') is not None})
    (work / 'submission_audit.json').write_text(json.dumps(audit, indent=1))
    print(json.dumps(audit['arm_step'] | {'manifest': None}), flush=True)


if __name__ == '__main__':
    main()
