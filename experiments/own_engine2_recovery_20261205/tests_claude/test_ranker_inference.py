"""CPU end-to-end test of ranker.py + inference.py + fusion_cell on the synthetic prepared set (Claude, 05-12; issue #56).

1. neutral_mass parity with production numeric_contract for every adduct the model knows;
2. tiny FPNet checkpoints trained on the synthetic set and saved with train.py's own engine2_save_checkpoint (exact schema);
3. ranker.py end to end: ranker.txt, report fields, controls, gap, holdout after freeze, determinism (two runs, same bytes);
4. inference.py on a synthetic test parquet + main panel: molecule set, unique keys, library-lock abstention, determinism;
5. fusion_cell.fuse_bundle accepts the engine-2 CSV;
6. errors: wrong fp_bits for a checkpoint, missing test column.
Needs rdkit==2026.03.3, torch, lightgbm, polars, pyarrow. Usage: python test_ranker_inference.py
"""
from pathlib import Path
import csv, hashlib, json, shutil, sys, tempfile
import numpy as np

HERE = Path(__file__).resolve().parent; OWNED = HERE.parent; EXP = OWNED.parent
for p in (OWNED, EXP/'engine2_overflow_hardening_20261205'/'tests', EXP/'campaign_20261117', EXP/'engine_fusion_20261205'):
    sys.path.insert(0, str(p))
import torch, pyarrow as pa, pyarrow.parquet as pq
import make_synth, numeric_contract as NC
import ranker as R, inference as I, fusion_cell as FC
import train as T
from runtime_contract import engine2_load_prepared, engine2_sample_rows, engine2_row_batch, engine2_fp_rows
from recovered_prepare.common import ADDUCTS
from vendor.fpmodel import FPNet

INSTR = ['timsTOF', 'Orbitrap', 'QTOF', 'ion trap', 'other']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tiny_models(data, out, steps, seed=0):
    out.mkdir(parents=True, exist_ok=True); cfg = {'width': 32, 'layers': 1, 'heads': 2, 'split_salt': 'synthetic-tests-only'}
    for phase, merge in (('single', 0.), ('merged', .6)):
        torch.manual_seed(seed); rng = np.random.default_rng(seed)
        m = FPNet(data['n_bits'], d=32, layers=1, heads=2); opt = torch.optim.Adam(m.parameters(), lr=3e-3); loss = torch.tensor(0.)
        for step in range(steps):
            rows = engine2_sample_rows(data, 'train', 16, rng)
            args = engine2_row_batch(data, rows, 'cpu', merge, rng)
            target = torch.as_tensor(engine2_fp_rows(data, data['meta']['iid'][rows]))
            loss = torch.nn.functional.binary_cross_entropy_with_logits(m(*args), target)
            opt.zero_grad(); loss.backward(); opt.step()
        m.eval(); T.engine2_save_checkpoint(out/f'{phase}.pt', m, phase, steps, float(loss), cfg, data)
    np.save(out/'bit_prior.npy', data['bit_prior'], allow_pickle=False)
    return out


def main():
    res = {}
    # 1. neutral mass parity
    worst = 0.
    for a in ADDUCTS:
        for mz in (150.1, 523.4321):
            x, y = R.neutral_mass(mz, a), NC.neutral_mass(mz, a)
            assert (np.isnan(x) and np.isnan(y)) or abs(x - y) < 1e-9, (a, mz, x, y)
            worst = max(worst, 0. if np.isnan(x) else abs(x - y))
    res['neutral_mass_parity_max_abs'] = worst
    tmp = Path(tempfile.mkdtemp(prefix='e2claude_'))
    root = make_synth.build(tmp/'prep'); data = engine2_load_prepared(root)
    cfg = json.loads((OWNED/'recovered_prepare'/'config.json').read_text()); cfg.update(ranker_queries=1000, evaluation_queries_per_role=1000)
    (tmp/'config.json').write_text(json.dumps(cfg))
    # 2. trained tiny models (positive) and untrained (negative)
    trained = tiny_models(data, tmp/'models', steps=600); untrained = tiny_models(data, tmp/'models0', steps=0)
    # 3. ranker end to end, twice
    reps = []
    for k in (1, 2):
        reps.append(R.main(['--prepared', str(root), '--models', str(trained), '--out', str(tmp/f'rk{k}'), '--config', str(tmp/'config.json'), '--max-seconds', '900']))
    rep = reps[0]
    assert sha(tmp/'rk1'/'ranker.txt') == sha(tmp/'rk2'/'ranker.txt'), 'ranker not deterministic'
    for key in ('feature_schema_sha256', 'train_dev_gap_pct', 'dev_controls', 'dev_vs_controls_paired90', 'beats_all_controls', 'hashes', 'best_iteration'):
        assert key in rep, key
    assert set(rep['roles']) == {'ranker', 'dev', 'holdout'} and set(rep['dev_controls']) >= {'mass_only', 'tanimoto_single', 'spectrum_shuffle', 'random_expectation'}
    assert all(0 <= v['natural_recall'] <= 1 for v in rep['roles'].values())
    rep0 = R.main(['--prepared', str(root), '--models', str(untrained), '--out', str(tmp/'rk0'), '--config', str(tmp/'config.json'), '--max-seconds', '900'])
    res['ranker_trained'] = {k: rep[k] for k in ('roles', 'train_dev_gap_pct', 'dev_controls', 'dev_learned_all', 'beats_all_controls', 'best_iteration')}
    res['ranker_untrained_models'] = {k: rep0[k] for k in ('dev_controls', 'dev_learned_all', 'beats_all_controls')}
    # 4. inference on a synthetic test file built from dev+holdout spectra, panel = 60 nearest-mass synthetic structures
    st = data['structures']; masses = np.asarray(data['masses']); keys = st['metric_key'].to_list(); smiles = st['smiles'].to_list()
    meta = data['meta']; test = {c: [] for c in ('molecule_id', 'precursor_mz', 'adduct', 'ionization_mode', 'instrument_type',
                                                 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities')}
    detail = []; truth = {}
    ids = [int(i) for i in np.flatnonzero(data['structure_roles'] >= 2)][:12]
    for n, iid in enumerate(ids):
        rows = np.flatnonzero((meta['iid'] == iid) & meta['valid'])
        mid = f'm_{n:03d}'; truth[mid] = keys[iid]
        for r in rows:
            mz = np.asarray(data['mz'][r]); it = np.asarray(data['intensity'][r]); ok = it > 0
            test['molecule_id'].append(mid); test['precursor_mz'].append(float(meta['precursor'][r])); test['adduct'].append(ADDUCTS[int(meta['adduct'][r])])
            test['ionization_mode'].append('positive' if meta['mode'][r] > 0 else 'negative'); test['instrument_type'].append(INSTR[int(meta['instrument'][r])])
            test['collision_energy_ev'].append(float(meta['energy'][r])); test['ms2_mzs'].append(mz[ok].astype(float).tolist())
            test['ms2_normalized_intensities'].append((it[ok].astype(float)**2).tolist())   # stored values are sqrt-normalised
        near = np.argsort(np.abs(masses - masses[iid]), kind='stable')[:60]
        detail.append({'molecule_id': mid, 'smiles': [smiles[j] for j in near[:25]], 'keys': [keys[j] for j in near[:25]],
                       'library_lock': n == 0, 'smiles60': [smiles[j] for j in near], 'keys60': [keys[j] for j in near], 'scores60': [0.]*len(near)})
    pq.write_table(pa.table(test), tmp/'test.parquet')
    bundle = tmp/'bundle'; bundle.mkdir()
    (bundle/'molecule_detail.jsonl').write_text(''.join(json.dumps(d)+'\n' for d in detail))
    with (bundle/'submission.csv').open('w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['molecule_id', 'smiles'])
        for d in detail: w.writerow([d['molecule_id'], ';'.join(d['smiles'])])
    (bundle/'submission_audit.json').write_text(json.dumps({'status': 'passed', 'submission_sha256': sha(bundle/'submission.csv')}))
    assets = {'models': trained, 'ranker': tmp/'rk1'/'ranker.txt', 'fp_bits': root/'fp_bits.npy', 'main_detail': bundle/'molecule_detail.jsonl'}
    a1 = I.run_engine2(tmp/'test.parquet', tmp/'eng2_a.csv', assets); a2 = I.run_engine2(tmp/'test.parquet', tmp/'eng2_b.csv', assets)
    assert sha(tmp/'eng2_a.csv') == sha(tmp/'eng2_b.csv'), 'inference not deterministic'
    out = {r['molecule_id']: r['smiles'].split(';') for r in csv.DictReader((tmp/'eng2_a.csv').open())}
    assert set(out) == {d['molecule_id'] for d in detail}
    assert out['m_000'] == detail[0]['smiles'], 'library-locked molecule must keep the main list'
    for d in detail[1:]:
        ks = [FC.metric_key(s) for s in out[d['molecule_id']]]
        assert len(ks) == len(set(ks)) and len(ks) == min(40, len(set(d['keys60']))), (d['molecule_id'], len(ks))
    assert a1['abstain_library_lock'] == 1 and a1['reranked'] == len(detail) - 1 and a1['key_mismatch_vs_main'] == 0
    rr = [1.0/(out[m].index(next(s for s in out[m] if FC.metric_key(s) == truth[m]))+1) if any(FC.metric_key(s) == truth[m] for s in out[m]) else 0. for m in out]
    res['inference'] = {k: a1[k] for k in ('molecules', 'reranked', 'abstain_library_lock', 'min_keys', 'max_keys', 'key_mismatch_vs_main', 'seconds')} | {'synthetic_mrr': round(float(np.mean(rr)), 4)}
    # 5. fusion accepts the engine-2 CSV
    fusion = FC.fuse_bundle(bundle, tmp/'eng2_a.csv', {'engine2_audit': a1['hashes']})
    assert fusion['molecules'] == len(detail) and fusion['short_lists'] == 0
    res['fusion'] = {k: fusion[k] for k in ('molecules', 'short_lists', 'eng2_only_slots', 'rank1_from_eng2_only')}
    # 6. errors
    bad = tmp/'bad_bits.npy'; np.save(bad, np.asarray(np.load(root/'fp_bits.npy'))[::-1].copy(), allow_pickle=False)
    try:
        R.load_models(trained, bad, data['n_bits'], 'cpu'); raise AssertionError('wrong fp_bits accepted')
    except ValueError:
        pass
    pq.write_table(pa.table({k: v for k, v in test.items() if k != 'adduct'}), tmp/'test_bad.parquet')
    try:
        I.run_engine2(tmp/'test_bad.parquet', tmp/'x.csv', assets); raise AssertionError('missing column accepted')
    except ValueError:
        pass
    res['errors'] = 'wrong fp_bits and missing column both raise'
    print(json.dumps(res, indent=1)); print('ALL ENGINE2 RANKER/INFERENCE TESTS PASSED')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
