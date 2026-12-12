#!/usr/bin/env python3
"""End-to-end test of run_jev_cases.py on a synthetic shard (12-12-2026, Claude 0440f7): the logging switch, the MRR bins and
the typed records. Run: python3 test_driver_synth.py [--keep DIR]"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import polars as pl

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from jev import rules as R                                  # noqa: E402
from jev.constructor import DUMP_CHANNELS, MetricKey         # noqa: E402

TRUTHS = ['Cn1c(=O)c2c(ncn2C)n(C)c1=O', 'CC(=O)Oc1ccccc1C(=O)O', 'CC(=O)Nc1ccc(O)cc1', 'O=C(O)c1ccccc1O', 'COc1cc(C=O)ccc1O', 'CN1CCCC1c1cccnc1']
DECOYS = ['CCCCCCCCCCCCCCCC(=O)O', 'CCO', 'c1ccc2ccccc2c1', 'OCC1OC(O)C(O)C(O)C1O', 'CC(C)Cc1ccc(C(C)C(=O)O)cc1', 'NCCc1ccc(O)c(O)c1',
          'O=c1ccc2ccccc2o1', 'CC(C)CC(N)C(=O)O', 'OCC(O)CO', 'CCCCO', 'CCCCCC', 'c1ccncc1']
RANKS = [1, 2, 3, 5, 9, None]                                # rank of the truth per case; None = not in the list


def make(d):
    mk = MetricKey()
    sh, wk = d / 'shards' / 'shard_01', d / 'runs' / 'shard_01' / 'work'
    (wk / 'zoo').mkdir(parents=True)
    sh.mkdir(parents=True)
    spec, dump, zoo, lists, labels = [], [], [], [], []
    for i, (t, r) in enumerate(zip(TRUTHS, RANKS)):
        mid, c = f'H5K_{i:04d}', R.candidate_context(t, [], {})
        pm = R.ion_mz(c.formula, '[M+H]+')
        for j in range(2):
            spec.append({'molecule_id': mid, 'spectrum_id': f'{mid}_s{j}', 'precursor_mz': pm, 'adduct': '[M+H]+', 'ionization_mode': 'positive',
                         'ms2_mzs': [pm - 18.0106, pm - 43.0184, pm], 'ms2_normalized_intensities': [1.0, 0.5, 0.2], 'base_peak_intensity': 100.0, 'collision_energy_ev': [20.0]})
        lst = list(DECOYS)
        if r:
            lst.insert(r - 1, t)
        pool = lst + ([] if r or i % 2 == 0 else [t])        # case 5 (odd): truth in the pool, not in the list
        for j, smi in enumerate(pool):
            key = mk(smi)
            dump.append({'molecule_id': mid, 'cand_key': key, 'expansion': j % 2 == 0, 'library': False, 'coconut': j % 3 == 0,
                         **{ch: float(len(pool) - j) / 10 for ch in DUMP_CHANNELS}})
            zoo.append({'molecule_id': mid, 'cand_key': key, 'zoo_score': 2.0 - 0.1 * j, 'zoo_rank': j + 1})
        lists.append({'molecule_id': mid, 'smiles': lst, 'keys': [mk(x) for x in lst]})
        labels.append({'molecule_id': mid, 'metric_key': mk(t), 'inchikey14_raw': mk(t), 'smiles_truth': t})
    pl.DataFrame(spec).write_parquet(sh / 'test.parquet')
    (sh / 'sample_submission.csv').write_text('molecule_id,smiles\n' + ''.join(f"{l['molecule_id']},C\n" for l in lists))
    pl.DataFrame(dump).write_parquet(wk / 'e5_dump.parquet')
    pl.DataFrame(zoo).write_parquet(wk / 'zoo' / 'zoo_scores.parquet')
    for n in ('molecule_detail.jsonl', 'molecule_detail_v39cq.jsonl', 'pre_compose_lists.jsonl'):
        (wk / n).write_text(''.join(json.dumps(l) + '\n' for l in lists))
    (wk / 'runner_receipt.json').write_text(json.dumps({'status': 'ok', 'nb_sha256': 'a' * 64, 'v39cq_nb_sha256': 'b' * 64}))
    pl.DataFrame(labels).write_parquet(d / 'labels.parquet')
    return lists


def run(d, out, log, labels=True, extra=()):
    cmd = [sys.executable, str(HERE / 'run_jev_cases.py'), '--shards-dir', str(d / 'shards'), '--runs', str(d / 'runs'), '--shards', '1',
           '--out', str(d / out), '--bins-root', str(d / 'bins'), '--log', log, '--test-set', 'synthetisch', *extra]
    if labels:
        cmd += ['--labels', str(d / 'labels.parquet')]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-3500:]
    return {p.name for p in (d / out).iterdir()}


def main():
    keep = sys.argv[sys.argv.index('--keep') + 1] if '--keep' in sys.argv else None
    with tempfile.TemporaryDirectory() as t:
        d = Path(keep) if keep else Path(t)
        lists = make(d)
        off = run(d, 'off', 'off')
        agg = {'jev_lists_V39cp.csv', 'jev_lists_V39cq.csv', 'jev_metrics.json', 'jev_ranker_V39cp.json', 'jev_ranker_V39cq.json'}
        assert off == agg and not (d / 'bins').exists(), off
        live = run(d, 'live', 'off', labels=False)                       # live: no labels, no weights -> the notebook's own order
        assert live == {'jev_lists_V39cp.csv', 'jev_lists_V39cq.csv', 'jev_metrics.json'}, live
        got = (d / 'live' / 'jev_lists_V39cp.csv').read_text().splitlines()[1:]
        assert got == [f"{l['molecule_id']},{';'.join(l['smiles'])}" for l in lists]
        rec = run(d, 'rec', 'records')
        assert {'case_records_V39cp.jsonl', 'case_records_V39cq.jsonl', 'index_V39cp.tsv', 'index_V39cq.tsv', 'jev_types.d.ts'} <= rec and not (d / 'bins').exists(), rec
        run(d, 'pdf', 'pdf')
        for v in ('V39cp', 'V39cq'):                                     # logging never changes the lists
            assert len({(d / o / f'jev_lists_{v}.csv').read_bytes() for o in ('off', 'rec', 'pdf')}) == 1
        pdfs = sorted(str(p.relative_to(d / 'bins' / 'V39cp')) for p in (d / 'bins' / 'V39cp').rglob('*.pdf'))
        want = sorted(['MRR08-10/MRR100_H5K_0000_V39cp.pdf', 'MRR04-06/MRR050_H5K_0001_V39cp.pdf', 'MRR02-04/MRR033_H5K_0002_V39cp.pdf',
                       'MRR02-04/MRR020_H5K_0003_V39cp.pdf', 'MRR0-02/MRR011_H5K_0004_V39cp.pdf', 'MRR0-02/MRR000_H5K_0005_V39cp.pdf'])
        assert pdfs == want, pdfs
        recs = [json.loads(x) for x in (d / 'pdf' / 'case_records_V39cp.jsonl').read_text().splitlines()]
        assert [r['truth']['rank']['V39cp'] for r in recs] == RANKS and recs[5]['truth']['in_pool'] is True
        assert all(any(x['rule_id'] == 'R6_fragment_coverage' for x in c['rules']) for r in recs for c in r['candidates'])
        print('ok: schakelaar (off/records/pdf), live zonder labels, MRR-mappen en -namen, typen,', len(pdfs), "PDF's per versie")


if __name__ == '__main__':
    main()
