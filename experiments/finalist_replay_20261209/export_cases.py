"""Per-case evidence of the finalist replay for the PDF builder (Claude, 9 December 2026). node2, CPU, no pandas.

Reads the two replay outputs (Safe, RiskOn), the prepared inputs and the case list, and writes one JSON:
* cases: per case the view, reference structure, acquisitions, the frozen reference ranks (mass, E5, E0) and, per
  finalist, the reference rank, the top 10 with every evidence channel and the reference's own row;
* views: every replayed view with its ranks (for sums over any selection);
* run: receipts of the preparation, the L2 scoring and both replays, and the Safe/RiskOn agreement.
A case whose cv5 fold model is not finished is listed with status 'pending'.
Usage: python3 export_cases.py --inputs DIR --l2 DIR --safe DIR --riskon DIR --cases cases.json --out FILE
"""
import argparse, hashlib, json, sys
from pathlib import Path

import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors

CV = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5')
ROW = ['cand_key', 'canonical_isomeric_smiles', 'expansion', 'mass_error_ppm', 'dmax', 'emax', 'pop_e1', '_e5', 'baseline', 'l2tims_score', 'total_ev_z',
       'leader_z', 'rrf', 'final_rank', 'label', 'rank_mass', 'rank_e5', 'rank_e0']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def mol_info(smiles):
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        return {'formula': None, 'exact_mass': None}
    return {'formula': rdMolDescriptors.CalcMolFormula(mol), 'exact_mass': float(Descriptors.ExactMolWt(mol))}


def main():
    ap = argparse.ArgumentParser()
    for name in ('inputs', 'l2', 'safe', 'riskon', 'cases', 'out'):
        ap.add_argument('--' + name, type=Path, required=True)
    a = ap.parse_args()
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    cases = json.loads(a.cases.read_text())
    views = pl.read_parquet(a.inputs / 'views.parquet'); acq = pl.read_parquet(a.inputs / 'acquisitions.parquet')
    receipts = {p: json.loads((getattr(a, p) / 'replay_receipt.json').read_text()) for p in ('safe', 'riskon')}
    scored = {p: pl.read_parquet(getattr(a, p) / 'scored.parquet') for p in ('safe', 'riskon')}
    ranks = {p: pl.read_parquet(getattr(a, p) / 'ranks.parquet') for p in ('safe', 'riskon')}
    channels = list(receipts['safe']['evidence_weights'])
    replayed = set(ranks['safe']['_group'].to_list()); assert replayed == set(ranks['riskon']['_group'].to_list())
    # the neural score on its own (same fold-safe file for both finalists): rank of the reference by l2tims_score, ties by key
    l2 = (scored['safe'].sort(['molecule_id', 'l2tims_score', 'cand_key'], descending=[False, True, False], nulls_last=True)
          .with_columns(pl.int_range(1, pl.len() + 1).over('molecule_id').alias('rank_l2')))
    l2_truth = dict(l2.filter(pl.col('label') == 1).select('molecule_id', 'rank_l2').iter_rows())
    l2_rank = {(m, k): r for m, k, r in l2.select('molecule_id', 'cand_key', 'rank_l2').iter_rows()}
    l2_top = dict(l2.filter(pl.col('rank_l2') == 1).select('molecule_id', 'cand_key').iter_rows())
    keys_by_view = dict(pl.read_parquet(a.inputs / 'e5_dump.parquet', columns=['molecule_id', 'cand_key']).group_by('molecule_id').agg(pl.col('cand_key').sort()).iter_rows())
    vrow = {r['_group']: r for r in views.to_dicts()}
    out_cases = []
    for name, c in cases.items():
        gid = c['gid']; v = vrow.get(gid)
        if v is None:
            out_cases.append({'case': name, **c, 'status': 'not_in_r3dev_clean'}); continue
        alias = {k: i for i, k in enumerate(keys_by_view[gid], 1)}
        item = {'case': name, **c, 'fold': v['fold'] if v['fold'] is not None else v['fold_by_hash'], 'in_l2_training_table': v['fold'] is not None,
                'pool': v['pool'], 'truth_in_pool': v['truth_in_pool'], 'truth_alias': alias.get(v['key']),
                'reference': {'smiles': v['truth_smiles_train'], 'metric_key': v['key'], **mol_info(v['truth_smiles_train'])},
                'v1': {s: {'truth_rank': v['truth_rank_' + s], 'top1_alias': alias.get(v['top1_' + s])} for s in ('mass', 'e5', 'e0')},
                'acquisitions': acq.filter(pl.col('molecule_id') == gid).sort('source_row').drop('molecule_id', 'spectrum_id', 'normalized_smiles').to_dicts()}
        if gid not in replayed:
            item['status'] = 'pending'; out_cases.append(item); continue
        item['status'] = 'replayed'
        item['l2_only'] = {'truth_rank': l2_truth.get(gid), 'top1_alias': alias.get(l2_top.get(gid))}
        for p in ('safe', 'riskon'):
            g = scored[p].filter(pl.col('molecule_id') == gid).sort('final_rank')
            pick = g.filter((pl.col('final_rank') <= 10) | (pl.col('label') == 1) | (pl.col('rank_e0') == 1))
            rows = []
            for r in pick.select([x for x in ROW if x in g.columns] + channels).to_dicts():
                row = {x: r[x] for x in ROW if x in r}; row['alias'] = alias[r['cand_key']]; row['channels'] = {x: r[x] for x in channels}
                row['rank_l2'] = l2_rank.get((gid, r['cand_key'])); row.update(mol_info(r['canonical_isomeric_smiles'])); rows.append(row)
            rk = ranks[p].filter(pl.col('_group') == gid).to_dicts()[0]
            item[p] = {'truth_rank': rk['truth_rank_final'], 'top1_alias': alias.get(rk['top1_final']), 'rank1_swapped': rk['rank1_swapped'], 'rows': rows,
                       'top25_keys': g.filter(pl.col('final_rank') <= 25)['cand_key'].to_list()}
        out_cases.append(item)
    both = ranks['safe'].select('_group', 'key', 'cls', 'fold', 'fold_by_hash', 't_identity', 'pool', 'truth_in_pool', 'truth_rank_mass', 'truth_rank_e5', 'truth_rank_e0',
                                pl.col('truth_rank_final').alias('truth_rank_safe'), pl.col('rank1_swapped').alias('swap_safe')).join(
        ranks['riskon'].select('_group', pl.col('truth_rank_final').alias('truth_rank_riskon'), pl.col('rank1_swapped').alias('swap_riskon')), on='_group')
    both = both.with_columns(pl.col('_group').replace_strict(l2_truth, default=None, return_dtype=pl.Int64).alias('truth_rank_l2'))
    top = {p: scored[p].filter(pl.col('final_rank') <= 25).sort(['molecule_id', 'final_rank']).group_by('molecule_id', maintain_order=True).agg(pl.col('cand_key')) for p in ('safe', 'riskon')}
    cmp = top['safe'].join(top['riskon'], on='molecule_id', suffix='_r')
    agreement = {'views': cmp.height, 'identical_top25_order': int((cmp['cand_key'] == cmp['cand_key_r']).sum()),
                 'identical_top25_set': int(cmp.select((pl.col('cand_key').list.sort() == pl.col('cand_key_r').list.sort()).sum()).item()),
                 'identical_top1': int(cmp.select((pl.col('cand_key').list.first() == pl.col('cand_key_r').list.first()).sum()).item()),
                 'reference_rank_differs': both.filter(pl.col('truth_rank_safe').fill_null(-1) != pl.col('truth_rank_riskon').fill_null(-1)).height}
    run = {'prepare': json.loads((a.inputs / 'prepare_receipt.json').read_text()), 'l2': json.loads((a.l2 / 'l2_receipt.json').read_text()),
           'safe': receipts['safe'], 'riskon': receipts['riskon'], 'agreement_safe_riskon': agreement, 'rdkit': rdBase.rdkitVersion,
           'pandas_imported': 'pandas' in sys.modules}
    for k, fold in run['l2']['folds_scored'].items():
        config = json.loads((CV / f'fold{k}' / 'tims' / 'bundle' / 'config.json').read_text())
        fold['config'] = {x: config.get(x) for x in ('trackb_variant', 'val_candidates', 'max_validation_molecules', 'epochs', 'lr', 'width', 'layers')}
    counts = acq.with_columns(pl.col('instrument_type').fill_null('onbekend')).group_by('instrument_type').len().sort(['len', 'instrument_type'], descending=[True, False])
    run['instruments'] = {'views': views.height, 'acquisitions': acq.height, 'timstof_identity_views': int(views['t_identity'].sum()),
                          'timstof_acquisitions': acq.filter(pl.col('instrument_type').str.to_lowercase().str.contains('tims')).height, 'counts': counts.to_dicts()}
    for p in ('safe', 'riskon'):
        run[p].pop('dump_columns_bound', None)
    run['prepare'].pop('features', None); run['prepare'].pop('dump_columns', None)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps({'schema': 'casmi26-finalist-replay-cases-v1', 'cases': out_cases, 'views': both.to_dicts(), 'run': run}, indent=1, default=str) + '\n')
    print(json.dumps({'cases': len(out_cases), 'replayed': sum(c['status'] == 'replayed' for c in out_cases), 'pending': sum(c['status'] == 'pending' for c in out_cases),
                      'agreement': agreement, 'sha256': sha(a.out)}))


if __name__ == '__main__':
    main()
