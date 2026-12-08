"""Full E5 feature frame for the joint matrix (Claude, 6 December 2026). PREREG_P1_P3.md; plan PR96/PR97.

This is C1's prepare.py (archive/2026-12-05/experiments/c1_residual_20261201/prepare.py, code sha 95ac464d) with four changes:
1. the final frame keeps every numeric column: all five rankers' features, _s*/_z* per ranker, pop_e1, _e5 and baseline,
   instead of only baseline;
2. it also processes the FRESHDEV T9 panels (runs/s1v7/panels/panels_FRESHDEV_p*), with all FRESHDEV identities in exclusions 0c1b5b28;
3. it writes to a new --out (never C1's directory);
4. part files are prefixed with the set name; 5. resume: parts are written atomically and existing parts are skipped.
R3HOLD stays closed exactly as in C1. This is explicitly NOT a claim of production-panel numeric parity.
Issue #134: both cohorts keep the legacy score columns as null. Historical CAS9 sidecars lack a parity record bound to their outputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

DISABLED_SCORE_COLUMNS = ('cas9_bi', 'cas9_jepa')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def project_e5_panel(panel):
    """Retain the schema without admitting archived or upstream encoder scores."""
    prior_scores = [name for name in panel.columns if 'cas9' in name.lower()]
    return panel.drop(prior_scores).with_columns(
        pl.lit(None, dtype=pl.Float64).alias(name) for name in DISABLED_SCORE_COLUMNS
    )


def require_clean_e5_part(path):
    """Reject cached parts carrying old encoder scores before resuming."""
    part = pl.scan_parquet(path)
    schema = part.collect_schema()
    score_fields = {name: dtype for name, dtype in schema.items() if 'cas9' in name.lower()}
    if score_fields != dict.fromkeys(DISABLED_SCORE_COLUMNS, pl.Float64):
        raise ValueError(f'Unrecognized score schema in {path}; use a fresh --out directory')
    nonnull = part.select(pl.col(name).is_not_null().any() for name in DISABLED_SCORE_COLUMNS).collect()
    if any(nonnull.row(0)):
        raise ValueError(f'Unverified encoder scores in {path}; use a fresh --out directory')


def require_e5_feature_names(names):
    blocked = [name for name in names if 'cas9' in name.lower()]
    if blocked:
        raise ValueError(f'E5 ranker requires unverified encoder features: {blocked}')
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=Path('/mnt/pmem1/casmi26'))
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--rich-retention', action='store_true', help='Preserve source payload before feature extraction; existing parts require matching sidecars')
    args = ap.parse_args()
    assert not str(args.root).startswith('/Users/'), 'Remote tests only'
    args.out.mkdir(parents=True, exist_ok=True)
    for cached_part in sorted(args.out.glob('*_p*.parquet')):
        if not cached_part.name.endswith('_universe.parquet'):
            require_clean_e5_part(cached_part)
    retention_reports = []
    if args.rich_retention:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v30_rich_restart_20261207'))
        from retention import write_sidecar, validate_sidecar
        from query_context import write_query_context
    r3 = args.root/'runs/r3'
    sys.path[:0] = [str(r3/'src'), str(r3/'code')]
    import lightgbm as lgb
    import torch
    from analyze_v3 import with_gid
    from analyze_h2b import prep_panel
    from corrected_panels import fix_rk
    from r3_e5_retrain import s1d_v7
    from score_v24_holdout import add_m1
    from rdkit import Chem, rdBase
    from rdkit.Chem import rdFingerprintGenerator
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    assert sys.modules.get('pandas') is None
    torch.set_num_threads(8)
    torch.backends.mha.set_fastpath_enabled(False)
    start = time.monotonic()
    log = lambda **x: print(json.dumps({'seconds': round(time.monotonic()-start, 2), **x}), flush=True)
    data = args.root/'runs/s1v7/data'
    train = Path('/home/knight2/casmi26/data/train.parquet')
    retention_train_sha = sha(train) if args.rich_retention else None
    v7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out')
    excluded = set(json.loads((v7/'fpnet_excluded_identities.json').read_text()))
    manifest = pl.read_parquet(r3/'r3_manifest.parquet')
    assert set(manifest['key'].to_list()) <= excluded
    # Freeze deterministic prior across all arms and parts. Never sample after an unsorted unique.
    mols = (pl.scan_parquet(train).select('inchikey', 'normalized_smiles')
            .filter(~pl.col('inchikey').str.slice(0, 14).is_in(sorted(excluded)))
            .select('normalized_smiles').drop_nulls().unique().sort('normalized_smiles').collect()['normalized_smiles'].to_list())
    rng = np.random.default_rng(42)
    selected = sorted(rng.choice(mols, min(25000, len(mols)), replace=False).tolist())
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    counts = np.zeros(4096, dtype=np.float64)
    valid = 0
    for smiles in selected:
        mol = Chem.MolFromSmiles(smiles)
        if mol is not None:
            counts[np.asarray(generator.GetFingerprint(mol).GetOnBits(), dtype=int)] += 1
            valid += 1
    pi = np.clip((counts + 1)/(valid + 2), 1e-4, 1-1e-4)
    np.save(args.out/'fixed_bit_prior.npy', pi)
    prior = {'sha256': sha(args.out/'fixed_bit_prior.npy'), 'selected_smiles_sha256': hashlib.sha256('\n'.join(selected).encode()).hexdigest(),
             'eligible': len(mols), 'valid_selected': valid, 'scope': 'fixed deterministic nonexcluded-train prior; not proven identical to V26e library-ref prior'}
    log(stage='prior', **prior)
    pop = (pl.read_csv(data/'casmi26-own-prior-fast/out/own_pool_popularity.csv', columns=['inchikey14', 'pop'],
                       schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
           .drop_nulls().group_by('inchikey14').agg(pl.col('pop').max()))
    ppop = dict(pl.read_parquet(data/'casmi26-own-prior-fast/out/own_pool_popularity.parquet', columns=['std_ik14', 'pop'])
                .group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    meta = next((data/'casmi26-quantized-np-library').rglob('meta.parquet'))
    mask = np.load(meta.parent/'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'], mask) if int(v) & 15}
    roots = {'P': ('casmi26-audit-v4-analysis', 'Rplusfp'), 'B': ('casmi26-h2e-rkfix', 'E_bal'),
             'S': ('casmi26-h2e-rkfix', 'E_spec'), 'R4b': ('casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'),
             'R4s': ('casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')}
    models, hashes = {}, {}
    for key, (root, name) in roots.items():
        folder = next(p.parent for p in (data/root).rglob('features.json') if p.parent.name == name)
        files = sorted(folder.glob('classmixed_ranker_seed*.txt'))
        assert len(files) == 3
        features = require_e5_feature_names(json.loads((folder/'features.json').read_text()))
        models[key] = (features, [lgb.Booster(model_file=str(p)) for p in files])
        hashes[key] = {p.name: sha(p) for p in files + [folder/'features.json']}
    engine_path = data/'casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt'
    engine = lgb.Booster(model_file=str(engine_path))
    require_e5_feature_names(engine.feature_name())
    records = []
    weights = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15}
    s1v7 = args.root/'runs/s1v7/panels'
    parts = [('r3', p) for p in sorted((r3/'panels').glob('p*'))] + [('FRESHDEV', p) for p in sorted(s1v7.glob('panels_FRESHDEV_p*'))]
    for set_name, part in parts:
        result_path = args.out/(set_name+'_'+part.name+'.parquet')
        if result_path.exists():   # resume (owner 06-12): part files are written atomically, so an existing one is complete
            if args.rich_retention:
                retention_reports.append({'candidates':validate_sidecar(args.out/'retention'/(result_path.stem+'.parquet')),
                                          'queries':validate_sidecar(args.out/'retention'/(result_path.stem+'.queries.parquet'))})
            log(stage='part_skip_existing', part=set_name+'_'+part.name); continue
        frames = []
        for panel in sorted((part/'panels').glob('*.parquet')):
            frames.append(project_e5_panel(pl.read_parquet(panel)))
            records.append({'set': set_name, 'panel': str(panel), 'sha256': sha(panel), 'sidecar_sha256': None})
        raw = with_gid(pl.concat(frames, how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        if set_name == 'r3':
            raw = raw.join(manifest.select('key', 'cohort'), on='key', how='left', validate='m:1')
        else:
            assert set(raw['key'].unique().to_list()) <= excluded, 'FRESHDEV identity outside exclusions'
            raw = raw.with_columns(pl.lit('FRESHDEV').alias('cohort'))
        assert raw['cohort'].null_count() == 0
        # R3HOLD is kept closed, including feature reconstruction/model prediction.
        raw = raw.filter(pl.col('cohort').is_in(['R3TRAIN', 'R3DEV', 'FRESHDEV']))
        universe = raw.select('gid', 'key', 'cls', 'mid', 'catv', 'cond', 'cohort').unique()
        universe.write_parquet(args.out/(set_name+'_'+part.name+'_universe.parquet'))
        group_rows = {r['mid']: [int(x) for x in r['rows']] for f in part.glob('groups_*.parquet') for r in pl.read_parquet(f).to_dicts()}
        mids = set(raw['mid'].unique())
        group_rows = {m: rows for m, rows in group_rows.items() if m in mids}
        if args.rich_retention:
            part_sources = [record for record in records if record['set']==set_name and Path(record['panel']).parent.parent.name==part.name]
            retention_reports.append({
                'candidates':write_sidecar(raw, args.out/'retention'/(result_path.stem+'.parquet'), part_sources),
                'queries':write_query_context(train, group_rows, args.out/'retention'/(result_path.stem+'.queries.parquet'), retention_train_sha),
            })
        raw = raw.with_columns(pl.Series('fp_mlp', s1d_v7(raw, group_rows, train, v7, pi, log)))
        frame = prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
        t2 = pl.col('t2').fill_null('').cast(pl.String) != ''
        parents = frame.filter(~t2).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_parent_present'))
        frame = frame.join(parents, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left', maintain_order='left')
        frame = frame.filter(~(t2 & pl.col('_parent_present').fill_null(False)))
        for key, (features, boosters) in models.items():
            score = np.mean([b.predict(frame.select(features).to_numpy().astype(np.float32), num_threads=8) for b in boosters], axis=0)
            frame = frame.with_columns(pl.Series('_s'+key, score)).with_columns(
                ((pl.col('_s'+key)-pl.col('_s'+key).mean().over('gid')) /
                 (pl.col('_s'+key).std(ddof=0).over('gid')+1e-9)).alias('_z'+key))
        frame = frame.with_columns((sum(weights[k]*pl.col('_z'+k) for k in weights)+.15*pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
        idc = ['gid', 'key', 'cls', 'mid', 'catv', 'cond', 'cohort', 'cand_key', 'label']
        num = [c for c in frame.columns if c not in idc and frame.schema[c].is_numeric()]
        frame = frame.select([pl.col('gid').alias('_group')] + idc[1:] + num)
        before = frame.height
        frame = frame.sort(['_group', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True).unique(subset=['_group', 'cand_key'], keep='first', maintain_order=True)
        frame.write_parquet(str(result_path)+'.tmp'); os.replace(str(result_path)+'.tmp', result_path)
        log(stage='part', part=part.name, rows=frame.height, duplicate_candidates_removed=before-frame.height, groups=frame['_group'].n_unique())
    report = {'status': 'exploratory_frozen_recipe_reconstruction_full_features', 'sets': ['r3 (R3TRAIN, R3DEV; R3HOLD closed)', 'FRESHDEV T9'], 'base_code': 'c1 prepare.py 95ac464d', 'production_panel_parity': False, 'holdout_opened': False,
              'encoder_score_policy': 'legacy_columns_null; unverified_sidecars_excluded',
              'prior': prior, 'ranker_hashes': hashes, 'source_files': records, 'seconds': time.monotonic()-start,
              'rich_retention_requested':args.rich_retention,'retention_sidecars':retention_reports,
              'code_sha256': sha(__file__), 'pandas_imported': sys.modules.get('pandas') is not None}
    (args.out/'preparation.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
