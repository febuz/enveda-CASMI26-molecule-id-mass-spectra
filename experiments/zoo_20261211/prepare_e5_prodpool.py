"""E5 feature frame on the production pool, R3DEV clean views only (Claude 0440f7, 11 December 2026). Lineage action H2.

Derived from experiments/joint_matrix_20261206/prepare_e5_full.py (sha 9be476fa; itself C1 prepare.py 95ac464d) with exactly
three changes, each to follow the Safe production Stage 5 (casmi_final.py --e5-dump) instead of the H1 recipe:
1. no PubChem stage-2 cap of 300: prep_panel's h1_pcp300 filter is replaced by cap 1500 (= pubchem_k2 of Safe; the R3 harness
   panels reach rank 1487, so nothing is cut). The novel-truth corrections of h1_pcp300 (coconut 0, pop_e1 from the truth
   source, fix_rk) stay exactly as they were;
2. T2 rows whose parent is present stay (production appends every T2 product whose (key, smiles) is new);
3. the CSI bit prior uses every eligible non-excluded train SMILES (production: --csi-max 0 = every unique library SMILES)
   instead of a 25.000 sample.
Everything else (panels, sidecars, rankers, engine, popularity, BIO5 M1 0.28, E5 weights, dedup rule) is unchanged.
Only the 750 R3DEV clean views of finalist_replay_20261209 are built (R3HOLD stays closed; R3TRAIN is not needed here).
Usage: python3 prepare_e5_prodpool.py --out DIR
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl

CAP = 1500


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def prep_panel_prodpool(t, pop, ppop, add_fp_gaps, add_struct_feats):
    """analyze_h2b.prep_panel(mode='h1_pcp300') with the PubChem cap at CAP instead of 300 (change 1)."""
    t = add_fp_gaps(t).join(pop, left_on='cand_key', right_on='inchikey14', how='left', maintain_order='left')
    t = t.with_columns(pl.col('pop').fill_null(0.))
    t = t.with_columns(
        pl.col('parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('parent_pop'),
        pl.col('truth_parent_key').replace_strict(ppop, default=0., return_dtype=pl.Float64).alias('truth_parent_pop'),
    )
    nt = (pl.col('catv') == 'novel') & pl.col('label')
    t = t.with_columns(
        pl.when(nt).then(0.).otherwise(pl.col('coconut')).alias('coconut'),
        pl.when(nt & (pl.col('truth_src') == 'pubchem')).then(pl.col('truth_pc_pop'))
          .when(nt).then(pl.col('truth_parent_pop') - 1.)
          .when(pl.col('pubchem')).then(pl.col('pc_pop'))
          .when(pl.col('expansion')).then(pl.col('parent_pop') - 1.)
          .otherwise(pl.col('pop')).alias('pop_e1'),
    )
    t = t.filter((~pl.col('pubchem') | pl.col('pc_rank2').is_between(1, CAP))
                 & ~(nt & (pl.col('truth_src') == 'pubchem') & ~pl.col('truth_pc_rank2').is_between(1, CAP)))
    return add_struct_feats(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, default=Path('/mnt/pmem1/casmi26'))
    ap.add_argument('--views', type=Path, default=Path('/media/knight2/claude-data/knight1/finalist_replay_20261209/inputs/views.parquet'))
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert not str(args.root).startswith('/Users/'), 'Remote tests only'
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    log = lambda **x: print(json.dumps({'seconds': round(time.monotonic() - start, 2), **x}), flush=True)
    r3 = args.root / 'runs/r3'
    sys.path[:0] = [str(r3 / 'src'), str(r3 / 'code'), '/media/knight2/claude-data/knight1/joint_matrix_20261206']   # residual.py
    import lightgbm as lgb
    import torch
    from analyze_v3 import with_gid
    from analyze_h2b import add_struct_feats
    from analyze_t9 import add_fp_gaps
    from corrected_panels import fix_rk
    from r3_e5_retrain import s1d_v7
    from score_v24_holdout import add_m1
    from residual import attach_sidecar
    from rdkit import Chem, rdBase
    from rdkit.Chem import rdFingerprintGenerator
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    assert sys.modules.get('pandas') is None
    torch.set_num_threads(8)
    data = args.root / 'runs/s1v7/data'
    train = Path('/home/knight2/casmi26/data/train.parquet')
    v7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out')
    excluded = set(json.loads((v7 / 'fpnet_excluded_identities.json').read_text()))
    manifest = pl.read_parquet(r3 / 'r3_manifest.parquet')
    assert set(manifest['key'].to_list()) <= excluded
    want = set(pl.read_parquet(args.views, columns=['_group'])['_group'].to_list()); assert len(want) == 750
    # change 3: prior over every eligible SMILES (same generator, smoothing and clip as prepare_e5_full)
    mols = (pl.scan_parquet(train).select('inchikey', 'normalized_smiles')
            .filter(~pl.col('inchikey').str.slice(0, 14).is_in(sorted(excluded)))
            .select('normalized_smiles').drop_nulls().unique().sort('normalized_smiles').collect()['normalized_smiles'].to_list())
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    counts = np.zeros(4096, dtype=np.float64); valid = 0
    for smiles in mols:
        mol = Chem.MolFromSmiles(smiles)
        if mol is not None:
            counts[np.asarray(generator.GetFingerprint(mol).GetOnBits(), dtype=int)] += 1; valid += 1
    pi = np.clip((counts + 1) / (valid + 2), 1e-4, 1 - 1e-4)
    np.save(args.out / 'full_bit_prior.npy', pi)
    old = np.load(Path('/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full/fixed_bit_prior.npy'))
    lg = lambda p: np.log(p) - np.log1p(-p)
    prior = {'sha256': sha(args.out / 'full_bit_prior.npy'), 'eligible': len(mols), 'valid': valid,
             'vs_fixed_25k': {'max_abs_dlogit': float(np.abs(lg(pi) - lg(old)).max()), 'mean_abs_dlogit': float(np.abs(lg(pi) - lg(old)).mean()),
                              'corr_logit': float(np.corrcoef(lg(pi), lg(old))[0, 1])}}
    log(stage='prior', **prior)
    pop = (pl.read_csv(data / 'casmi26-own-prior-fast/out/own_pool_popularity.csv', columns=['inchikey14', 'pop'],
                       schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max()))
    ppop = dict(pl.read_parquet(data / 'casmi26-own-prior-fast/out/own_pool_popularity.parquet', columns=['std_ik14', 'pop'])
                .group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    meta = next((data / 'casmi26-quantized-np-library').rglob('meta.parquet'))
    mask = np.load(meta.parent / 'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'], mask) if int(v) & 15}
    roots = {'P': ('casmi26-audit-v4-analysis', 'Rplusfp'), 'B': ('casmi26-h2e-rkfix', 'E_bal'), 'S': ('casmi26-h2e-rkfix', 'E_spec'),
             'R4b': ('casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'), 'R4s': ('casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')}
    models, hashes = {}, {}
    for key, (root, name) in roots.items():
        folder = next(p.parent for p in (data / root).rglob('features.json') if p.parent.name == name)
        files = sorted(folder.glob('classmixed_ranker_seed*.txt')); assert len(files) == 3
        models[key] = (json.loads((folder / 'features.json').read_text()), [lgb.Booster(model_file=str(p)) for p in files])
        hashes[key] = {p.name: sha(p) for p in files + [folder / 'features.json']}
    ref = json.loads(Path('/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full/preparation.json').read_text())['ranker_hashes']
    assert hashes == ref, 'ranker files differ from the e5full frame'
    engine = lgb.Booster(model_file=str(data / 'casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt'))
    weights = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15}
    records, parts_log = [], []
    for part in sorted((r3 / 'panels').glob('p*')):
        result_path = args.out / ('r3_' + part.name + '.parquet')
        if result_path.exists():
            log(stage='part_skip_existing', part=part.name); continue
        frames = []
        for panel in sorted((part / 'panels').glob('*.parquet')):
            digest = sha(panel); side = args.root / 'runs/c1_evidence_20261201/row_keyed' / part.name / panel.name
            frames.append(attach_sidecar(pl.read_parquet(panel), pl.read_parquet(side), digest))
            records.append({'panel': str(panel), 'sha256': digest, 'sidecar_sha256': sha(side)})
        raw = with_gid(pl.concat(frames, how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
        raw = raw.join(manifest.select('key', 'cohort'), on='key', how='left', validate='m:1')
        raw = raw.filter((pl.col('cohort') == 'R3DEV') & pl.col('gid').is_in(sorted(want)))
        if raw.height == 0:
            log(stage='part_empty', part=part.name); continue
        group_rows = {r['mid']: [int(x) for x in r['rows']] for f in part.glob('groups_*.parquet') for r in pl.read_parquet(f).to_dicts()}
        mids = set(raw['mid'].unique()); group_rows = {m: rows for m, rows in group_rows.items() if m in mids}
        raw = raw.with_columns(pl.Series('fp_mlp', s1d_v7(raw, group_rows, train, v7, pi, log)))
        frame = prep_panel_prodpool(fix_rk(raw, engine), pop, ppop, add_fp_gaps, add_struct_feats)
        t2 = pl.col('t2').fill_null('').cast(pl.String) != ''
        n_t2 = frame.filter(t2).height   # change 2: no parent-present filter
        for key, (features, boosters) in models.items():
            score = np.mean([b.predict(frame.select(features).to_numpy().astype(np.float32), num_threads=8) for b in boosters], axis=0)
            frame = frame.with_columns(pl.Series('_s' + key, score)).with_columns(
                ((pl.col('_s' + key) - pl.col('_s' + key).mean().over('gid')) / (pl.col('_s' + key).std(ddof=0).over('gid') + 1e-9)).alias('_z' + key))
        frame = frame.with_columns((sum(weights[k] * pl.col('_z' + k) for k in weights) + .15 * pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
        idc = ['gid', 'key', 'cls', 'mid', 'catv', 'cond', 'cohort', 'cand_key', 'label']
        num = [c for c in frame.columns if c not in idc and frame.schema[c].is_numeric()]
        frame = frame.select([pl.col('gid').alias('_group')] + idc[1:] + num)
        before = frame.height
        frame = (frame.sort(['_group', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True)
                 .unique(subset=['_group', 'cand_key'], keep='first', maintain_order=True))
        frame.write_parquet(str(result_path) + '.tmp'); Path(str(result_path) + '.tmp').replace(result_path)
        parts_log.append({'part': part.name, 'rows': frame.height, 'views': frame['_group'].n_unique(), 't2_rows': n_t2, 'duplicates_removed': before - frame.height})
        log(stage='part', **parts_log[-1])
    report = {'status': 'zoo H2: E5 frame on the production pool (R3DEV clean views)', 'derived_from': 'prepare_e5_full.py 9be476fa',
              'changes': ['PubChem stage-2 cap 1500 instead of 300', 'T2 rows with a present parent kept', 'CSI prior over every eligible SMILES'],
              'cap': CAP, 'prior': prior, 'ranker_hashes': hashes, 'parts': parts_log, 'source_files': records,
              'seconds': time.monotonic() - start, 'code_sha256': sha(__file__), 'pandas_imported': sys.modules.get('pandas') is not None}
    (args.out / 'preparation.json').write_text(json.dumps(report, indent=2) + '\n')
    log(stage='done', views=sum(p['views'] for p in parts_log), rows=sum(p['rows'] for p in parts_log))


if __name__ == '__main__':
    main()
