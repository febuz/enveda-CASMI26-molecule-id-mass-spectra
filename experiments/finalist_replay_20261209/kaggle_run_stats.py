"""Label-free facts of a finished finalist run on Kaggle (Claude, 9 December 2026). No pandas.

Reads the kernel output of one or two finalist runs (log, e5_dump.parquet, l2tims_score.parquet, molecule_detail.jsonl)
and writes one JSON: the stage lines of the log that matter for the review, and how the final list relates to the E5
order and to the neural order. With two runs it also compares their final lists. Nothing here uses a label: the visible
test has none.
Usage: python3 -I kaggle_run_stats.py --out FILE --run safe=DIR [--run riskon=DIR]
"""
import argparse, hashlib, json
from pathlib import Path

import polars as pl

STAGES = ('4_neighbor_network', '5_candidates_bound', '7_stability_rag_m7', '8b_l2tims_gpu_scorer', '9_multi_neural_hub', '11_export_done')


def log_lines(folder):
    path = next(folder.glob('*.log')); records = json.loads(path.read_text(errors='replace')); rows = {}
    for line in ''.join(r.get('data', '') for r in records).split('\n'):
        if line.strip().startswith('{'):
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get('stage') in STAGES or row.get('stage') in ('done', '6_pre_engine2_evidence', '0_policy_config'):
                rows[row['stage']] = row
    return rows, float(records[-1]['time']), hashlib.sha256(path.read_bytes()).hexdigest()


def one_run(folder):
    rows, seconds, log_sha = log_lines(folder); done = rows.get('done', {}); final = rows.get('11_export_done', {}); six = rows.get('6_pre_engine2_evidence', {})
    scores = pl.read_parquet(folder / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', '_e5']).join(
        pl.read_parquet(folder / 'l2tims_score.parquet'), on=['molecule_id', 'cand_key'], how='left')
    scores = scores.group_by('molecule_id', 'cand_key').agg(pl.col('_e5').max(), pl.col('l2tims_score').max())
    top = lambda col: (scores.sort(['molecule_id', col, 'cand_key'], descending=[False, True, False], nulls_last=True)
                       .group_by('molecule_id', maintain_order=True).agg(pl.col('cand_key').head(25).alias(col)))
    lists = pl.DataFrame([{'molecule_id': r['molecule_id'], 'final': r['keys']} for r in map(json.loads, (folder / 'molecule_detail.jsonl').open())])
    t = top('_e5').join(top('l2tims_score'), on='molecule_id').join(lists, on='molecule_id'); first = lambda c: pl.col(c).list.first()
    overlap = lambda a, b: float(t.select(pl.col(a).list.set_intersection(pl.col(b)).list.len().mean()).item())
    differ = t.filter(first('_e5') != first('l2tims_score'))
    facts = {'candidate': rows.get('0_policy_config', {}).get('candidate'), 'policy': rows.get('0_policy_config', {}).get('policy'), 'log_sha256': log_sha,
             'submission_sha256': final.get('submission_sha256'), 'runtime_seconds': round(seconds), 'molecules': t.height,
             'spectra': rows.get('4_neighbor_network', {}).get('test_rows'),
             'neighbor_network': {x: rows.get('4_neighbor_network', {}).get(x) for x in ('status', 'edges', 'nodes')},
             'stage_seconds': {'5_pool_and_e5': rows.get('5_candidates_bound', {}).get('seconds'), '7_stability': rows.get('7_stability_rag_m7', {}).get('seconds'),
                               '8b_l2tims': rows.get('8b_l2tims_gpu_scorer', {}).get('seconds')},
             'candidate_rows': rows.get('5_candidates_bound', {}).get('rows'), 'median_keys_per_molecule': float(scores.group_by('molecule_id').len()['len'].median()),
             'pubchem_median_per_molecule': done.get('pubchem_median_per_molecule'), 'expansion_median_per_molecule': done.get('expansion_median_per_molecule'),
             'vt0_injection': six.get('vt0_injection'), 'joined_score_files': rows.get('9_multi_neural_hub', {}).get('joined_parquets'),
             'rank1_locked': final.get('rank1_locked'), 'rank1_margin_swaps': final.get('rank1_margin_swaps'), 'late_ik14_dedup_removed': final.get('late_ik14_dedup_removed'),
             'top1': {'final_is_e5': t.filter(first('final') == first('_e5')).height, 'final_is_l2': t.filter(first('final') == first('l2tims_score')).height,
                      'e5_is_l2': t.filter(first('_e5') == first('l2tims_score')).height, 'e5_and_l2_differ': differ.height,
                      'differ_final_follows_e5': differ.filter(first('final') == first('_e5')).height,
                      'differ_final_follows_l2': differ.filter(first('final') == first('l2tims_score')).height},
             'mean_top25_overlap': {'final_e5': round(overlap('final', '_e5'), 2), 'final_l2': round(overlap('final', 'l2tims_score'), 2), 'e5_l2': round(overlap('_e5', 'l2tims_score'), 2)}}
    return facts, lists


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--run', action='append', required=True, help='name=DIR, name is safe or riskon')
    a = ap.parse_args(); result, lists = {'schema': 'casmi26-finalist-kaggle-run-stats-v1', 'runs': {}}, {}
    for item in a.run:
        name, folder = item.split('=', 1); assert name in ('safe', 'riskon'), name
        result['runs'][name], lists[name] = one_run(Path(folder))
    if len(lists) == 2:
        t = lists['safe'].join(lists['riskon'], on='molecule_id', suffix='_r')
        result['safe_against_riskon'] = {
            'molecules': t.height, 'same_top1': t.filter(pl.col('final').list.first() == pl.col('final_r').list.first()).height,
            'identical_list': t.filter(pl.col('final') == pl.col('final_r')).height,
            'same_keys_any_order': int(t.select((pl.col('final').list.sort() == pl.col('final_r').list.sort()).sum()).item()),
            'mean_top25_overlap': round(float(t.select(pl.col('final').list.set_intersection(pl.col('final_r')).list.len().mean()).item()), 2)}
    a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result)[:1800])


if __name__ == '__main__':
    main()
