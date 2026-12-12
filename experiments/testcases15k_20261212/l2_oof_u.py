#!/usr/bin/env python3
"""Out-of-fold L2-tims scores on set U: every molecule is scored by the one fold model that never saw it. (Claude 0440f7, 12-12-2026)

Measurement only. L2 was removed from Track A by the owner on 10-12 (no gain on R3DEV, which holds no timsTOF spectra; leaderboard
0.179 with L2 as leader against 0.385 for E5). Two questions here:
  1. Is the ratio L2 / E5 on U the same as on the leaderboard? If not, U does not resemble the hidden test for such scores.
  2. Does L2 add to E5 among candidates with the same formula, where 78% of the loss on U sits?
  score --set U --shards 0-34   -> <z4>/shard_XX_L2.npy (four columns, see below), aligned with the meta rows
  score --set R                 -> <z4>/r3dev_L2.npy: the R3DEV views, also out of fold. Without it "L2 is missing" would tell U and
                                   R3DEV apart, and a ranker trained on both would use that (A4).
  score --set V --shards 0-13   -> <z4_V>/shard_XX_L2.npy
  read  --shards 0-20   -> MRR of E5, L2 and fixed mixtures
Columns of <z4>/shard_XX_L2.npy: 0 cos, 1 fp part, 2 cos_null, 3 fp_null. The null is the same score against the mean encoding of a
fixed random sample of 400 molecules of U per polarity: what a candidate gets whatever was measured, so its 'library likeness'. L2 minus null
is the part that depends on the spectrum. On U the truth comes from the same libraries as the training data; on the hidden test
it may not, so a gain that comes from the null does not count.
Fingerprint: Morgan radius 2, 2048 bits without tautomer canonicalisation (the 'fast' variant, parity 0.492 / 0.494 on 09-12)."""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl

T = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5')
N = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
Z = Path('/dev/shm/testcases15k/z4')
R3 = Path('/media/knight2/claude-data/knight1/zoo_20261211/inputs_prodpool')


def fps(smiles):
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    out = np.zeros((len(smiles), 256), np.uint8)
    for i, s in enumerate(smiles):
        m = Chem.MolFromSmiles(s) if s else None
        if m is not None:
            Chem.RemoveStereochemistry(m)
            out[i] = np.packbits(g.GetFingerprintAsNumPy(m))
    return out


def records(test, cfg, peaks, metadata):
    out = {}
    for r in test.iter_rows(named=True):
        try:
            p, n = peaks(r['ms2_mzs'], r['ms2_normalized_intensities'], r['precursor_mz'], cfg['max_peaks'])
        except ValueError:
            continue
        out.setdefault(r['molecule_id'], []).append((p, n, *metadata(r['precursor_mz'], r['adduct'], r['ionization_mode'], r['collision_energy_ev'])))
    return out


def test_tables(name):
    """Spectra of a set, without any label. R = the R3DEV views."""
    if name == 'R':
        return [pl.read_parquet(R3 / 'dev_test.parquet')]
    d = sorted(Path(f'/dev/shm/testcases15k/shards{name}').glob('shard_*/test.parquet'))
    assert d, name
    return [pl.read_parquet(p) for p in d]


def load_models(which, torch):
    sys.path.insert(0, str(T / 'fold0/tims/bundle'))
    from model import SpectrumCandidateModel
    models, cfg = {}, None
    for k in range(5):
        b = T / f'fold{k}' / {'L2': 'tims/bundle', 'L2pre': 'l2'}[which]
        cfg = json.loads((b / 'config.json').read_text())
        assert cfg.get('cv', {}).get('fold', k) == k and f'cv5/fold{k}/' in str(cfg.get('work', '')) + str(cfg.get('cv', {}).get('work', '')), (k, cfg)
        m = SpectrumCandidateModel(cfg)
        m.load_state_dict(torch.load(b / 'final_model.pt', map_location='cpu', weights_only=True)['state_dict'])
        models[k] = m.eval()
    return models, cfg


def fold_of_all():
    """Fold of the L2 models per molecule, by metric key and by raw key (cv5_folds: 273,833 training molecules)."""
    c = pl.read_parquet(T / 'cv5_folds.parquet', columns=['key', 'metric14', 'fold'])
    return dict(c.select('metric14', 'fold').drop_nulls().unique().iter_rows()), dict(c.select('key', 'fold').iter_rows())


def run_model(M, spectra, torch):
    """Mean encoding per molecule for a list of molecules (each a list of spectra)."""
    flat = [q for v in spectra for q in v]
    own = np.repeat(np.arange(len(spectra)), [len(v) for v in spectra])
    x = [np.array([q[j] for q in flat]) for j in range(4)]
    zz, pp = [], []
    with torch.inference_mode():
        for i in range(0, len(flat), 128):
            z, q = M.encode_spectra(torch.as_tensor(x[0][i:i + 128]).float(), torch.as_tensor(x[1][i:i + 128]).long(), torch.as_tensor(x[2][i:i + 128]).float(), torch.as_tensor(x[3][i:i + 128]).long())
            zz.append(z.numpy())
            pp.append(q.numpy())
    cnt, out = np.bincount(own, minlength=len(spectra)).astype(np.float32)[:, None], []
    for src in (np.concatenate(zz), np.concatenate(pp)):
        m = np.zeros((len(spectra), src.shape[1]), np.float32)
        np.add.at(m, own, src)
        out.append(m / cnt)
    return out


def encode_set(name, which, models, cfg, torch, fold_by_id):
    """Encoding of every molecule by its own fold model (the one that never saw it). Cached; no label is read."""
    f = Z / f'enc_{name}_{which}.npz'
    if f.is_file():
        d = np.load(f, allow_pickle=False)
        return {k: d[k] for k in d.files}
    from features import metadata, peaks
    rec = {}
    for t in test_tables(name):
        rec.update(records(t, cfg, peaks, metadata))
    ids = sorted(m for m in rec if m in fold_by_id)
    k_of = np.array([fold_by_id[m] for m in ids])
    z = p = None
    for k in range(5):
        t0, sel = time.time(), np.flatnonzero(k_of == k)
        a, b = run_model(models[k], [rec[ids[i]] for i in sel], torch)
        if z is None:
            z, p = np.zeros((len(ids), a.shape[1]), np.float32), np.zeros((len(ids), b.shape[1]), np.float32)
        z[sel], p[sel] = a, b
        print(json.dumps({'set': name, 'fold_model': k, 'molecules': len(sel), 'seconds': round(time.time() - t0, 1)}), flush=True)
    out = {'ids': np.array(ids), 'fold': k_of, 'pol': np.array([float(rec[m][0][2][3]) for m in ids], np.float32), 'z': z, 'p': p}
    np.savez(f.with_suffix('.tmp.npz'), **out)
    f.with_suffix('.tmp.npz').rename(f)
    return out


def encode_null(which, models, cfg, torch, per_polarity=400):
    """Mean encoding of a fixed random sample of 400 molecules of U per polarity, for every fold model: what a candidate gets whatever was
    measured. Cached. The molecule under test counts for at most 1/400 in its own null."""
    f = Z / f'null_U_{which}.npz'
    if f.is_file():
        d = np.load(f)
        return d['z'], d['p']
    from features import metadata, peaks
    rec = {}
    for t in test_tables('U'):
        rec.update(records(t, cfg, peaks, metadata))
    z, p = [], []
    for k in range(5):
        for neg in (False, True):
            t0, ids = time.time(), sorted(m for m in rec if (float(rec[m][0][2][3]) < 0) == neg)
            ids = [ids[i] for i in sorted(np.random.default_rng(20261212 + neg).choice(len(ids), min(per_polarity, len(ids)), replace=False))]
            a, b = run_model(models[k], [rec[m] for m in ids], torch)
            z.append(a.mean(0))
            p.append(b.mean(0))
            print(json.dumps({'null_model': k, 'negative': neg, 'molecules': len(ids), 'seconds': round(time.time() - t0, 1)}), flush=True)
    z, p = np.stack(z).reshape(5, 2, -1), np.stack(p).reshape(5, 2, -1)
    np.savez(f.with_suffix('.tmp.npz'), z=z, p=p)
    f.with_suffix('.tmp.npz').rename(f)
    return z, p


def key_by_id(name):
    """molecule_id -> keys that decide the fold. This reads only the identity columns, and only to pick the model that never saw the molecule."""
    if name == 'R':
        return {str(m): (k,) for m, k in pl.read_parquet(R3 / 'views.parquet', columns=['_group', 'key']).iter_rows()}
    return {str(m): (a, b) for m, a, b in pl.read_parquet(N / f'{name}/{name}_labels.parquet', columns=['molecule_id', 'metric_key', 'inchikey14_raw']).iter_rows()}


def score(name, blocks, procs, which, threads, zdir):
    import torch
    torch.set_num_threads(threads)
    by_metric, by_key = fold_of_all()
    fold_by_id = {}
    for m, ks in key_by_id(name).items():
        got = {d[k] for k in ks for d in (by_metric, by_key) if k in d}
        assert len(got) <= 1, (m, 'two folds for one molecule')
        if got:
            fold_by_id[m] = got.pop()
    models, cfg = load_models(which, torch)
    Q = encode_set(name, which, models, cfg, torch, fold_by_id)
    nz, np_ = encode_null(which, models, cfg, torch)
    at = {m: i for i, m in enumerate(Q['ids'].tolist())}
    with Pool(procs) as pool:
        for b_ in blocks:
            out = zdir / f'{b_}_{which}.npy'
            if out.is_file() or not (zdir / f'{b_}_meta.parquet').is_file():
                continue
            t0 = time.time()
            meta = pl.read_parquet(zdir / f'{b_}_meta.parquet', columns=['molecule_id', 'cand_smiles'])
            uniq = meta['cand_smiles'].unique(maintain_order=True)
            ff = zdir / f'{b_}_fp.npy'
            if ff.is_file():
                F = np.load(ff)
            else:
                F = np.concatenate(pool.map(fps, [uniq[i:i + 2000].to_list() for i in range(0, len(uniq), 2000)]))
                np.save(ff, F)
            assert len(F) == len(uniq)
            pos = meta.select(pl.col('cand_smiles').replace_strict(uniq, pl.arange(0, len(uniq), eager=True), return_dtype=pl.Int64))['cand_smiles'].to_numpy()
            mids = meta['molecule_id'].to_numpy()
            cut = np.flatnonzero(np.r_[True, mids[1:] != mids[:-1], True])
            res, without = np.full((meta.height, 4), np.nan, np.float32), 0
            with torch.inference_mode():
                for a, b in zip(cut[:-1], cut[1:]):
                    m = str(mids[a])
                    if m not in at:
                        without += 1
                        continue
                    i = at[m]
                    k, neg = int(Q['fold'][i]), int(Q['pol'][i] < 0)
                    f = torch.from_numpy(np.unpackbits(F[pos[a:b]], axis=1).astype(np.float32))
                    E = models[k].encode_molecules(f)
                    z, p, n0, n1 = (torch.from_numpy(np.array(q, np.float32)) for q in (Q['z'][i], Q['p'][i], nz[k, neg], np_[k, neg]))
                    for j, q in enumerate((E @ z, (f @ p) / cfg['fp_bits'], E @ n0, (f @ n1) / cfg['fp_bits'])):
                        res[a:b, j] = q.numpy()
            np.save(out.with_suffix('.tmp.npy'), res)
            out.with_suffix('.tmp.npy').rename(out)
            print(json.dumps({'set': name, 'block': b_, 'rows': meta.height, 'unique': len(uniq), 'molecules': len(cut) - 1, 'without_fold_or_spectrum': without, 'seconds': round(time.time() - t0, 1)}), flush=True)


def read(shards):
    import z4_train as z

    class A:
        cmd, z4, runs = 'read', str(Z), '/dev/shm/testcases15k/runs/V39cp_v2_U'
    labels = z.load_labels(str(N / 'U/U_labels.parquet'))
    shards = [s for s in shards if (Z / f'shard_{s:02d}_L2.npy').is_file()]
    u, _ = z.open_blocks(A, shards, r3dev=False)
    nn = dict(pl.read_parquet(N / 'U/U_nn.parquet', columns=['molecule_id', 'nn_all']).iter_rows())
    zs = lambda v: (np.nan_to_num(v, nan=np.nanmin(v)) - np.nanmean(v)) / (np.nanstd(v) + 1e-9)
    iE = z.A2.index('_e5')
    rows = []
    for b in u:
        L = np.load(Z / f'{b.name}_L2.npy')
        for i, m in enumerate(b.mids):
            q, w = b.start[i], b.stop[i]
            t = z.truth_keys(b, i, labels)
            l2, nul = L[q:w, 0] / 0.1 + 2.0 * L[q:w, 1], L[q:w, 2] / 0.1 + 2.0 * L[q:w, 3]
            e5 = zs(np.asarray(b.X[q:w, iE], np.float64))
            rr = lambda v: z.rr_of([b.key[q + j] for j in np.argsort(-v, kind='stable')[:25]], t)
            r = {'molecule_id': m, 'nn': nn.get(m), 'E5': rr(e5), 'Z3': rr(b.z3[q:w].astype(np.float64)), 'L2': rr(zs(l2)), 'null': rr(zs(nul)), 'L2-null': rr(zs(l2 - nul))}
            for x in (0.2, 0.3, 0.4, 0.5, 0.6):
                r[f'E5+{x}L2'] = rr((1 - x) * e5 + x * zs(l2))
                r[f'E5+{x}(L2-null)'] = rr((1 - x) * e5 + x * zs(l2 - nul))
            for x in (0.1, 0.2, 0.3):
                r[f'E5+{x}null'] = rr((1 - x) * e5 + x * zs(nul))
                r[f'E5-{x}null'] = rr((1 - x) * e5 - x * zs(nul))
            rows.append(r)
    D = pl.DataFrame(rows)
    val = [c for c in D.columns if c not in ('molecule_id', 'nn')]
    print('molecules', D.height)
    D.write_parquet(Z / 'l2_read.parquet')
    for name, S in (('alle', D), ('nn<0.6', D.filter(pl.col('nn') < 0.6)), ('nn 0.6-0.7', D.filter((pl.col('nn') >= 0.6) & (pl.col('nn') < 0.7))), ('nn>=0.7', D.filter(pl.col('nn') >= 0.7))):
        print(f'{name:10s} n={S.height:5d}', ' '.join(f'{c}={float(S[c].mean()):.4f}' for c in val))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('score', 'read'))
    ap.add_argument('--shards', default='0-34')
    ap.add_argument('--procs', type=int, default=12)
    ap.add_argument('--threads', type=int, default=16)
    ap.add_argument('--set', default='U', choices=('U', 'V', 'R'))
    ap.add_argument('--which', default='L2', choices=('L2', 'L2pre'), help='L2 = after the timsTOF fine-tune, L2pre = before it')
    a = ap.parse_args()
    S = [i for p in a.shards.split(',') for x, _, y in [p.partition('-')] for i in range(int(x), int(y or x) + 1)]
    assert a.cmd == 'score' or max(S) < 35, 'labels of shards 35-44 are reserved'
    if a.cmd == 'score':
        score(a.set, ['r3dev'] if a.set == 'R' else [f'shard_{i:02d}' for i in S], a.procs, a.which, a.threads, Z if a.set != 'V' else Z.with_name('z4_V'))
    else:
        read(S)
