"""Fold-safe L2_tims scores for the finalist replay (Claude, 9 December 2026). node2, GPU for the model, no pandas.

The finalists score candidates with dataset develuse/casmi26-tb-scorer-l2tims. That checkpoint is the deploy refit on
ALL train identities (make_tb_scorer_dataset.py), so on labelled development views it has seen the answer. Here every
view is scored by the cv5 fold model that never saw its identity: fold = sha256(salt + metric key) % 5, model =
trackb_20261207/cv5/fold{k}/tims/bundle (same recipe and hyperparameters as the deploy arm, trained on the other four
folds). The checkpoint is best_validation_model.pt; the epoch was chosen on the held-out fold itself, which is the only
remaining optimism.

The scoring code is the finalist's own: l2tims_stage.py is extracted from the notebook's Stage 8b cell and must match the
SHA-256 that cell asserts. Folds whose bundle is not finished are skipped and listed as pending.
Usage: CUDA_VISIBLE_DEVICES=1 python3 score_l2.py --notebook NB --inputs DIR --out DIR [--workers 8] [--gids FILE]
"""
import argparse, ast, hashlib, json, re, sys, time
from pathlib import Path

import polars as pl

CV = Path('/media/knight2/claude-data/knight1/trackb_20261207/cv5')
CHECKPOINT = 'best_validation_model.pt'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stage_source(notebook):
    cells = [''.join(c['source']) if isinstance(c['source'], list) else c['source'] for c in json.loads(notebook.read_text())['cells']]
    cell = next(c for c in cells if '_l2_stage_src = ' in c)
    source = next(ast.literal_eval(n.value) for n in ast.parse(cell).body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == '_l2_stage_src')
    expected = re.search(r"hexdigest\(\) == '([0-9a-f]{64})'", cell).group(1)
    assert hashlib.sha256(source.encode()).hexdigest() == expected, 'l2tims_stage.py differs from the SHA the notebook asserts'
    return source, expected


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--notebook', type=Path, required=True); ap.add_argument('--inputs', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--gids', type=Path, default=None, help='optional text file, one view id per line')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    source, stage_sha = stage_source(a.notebook)
    (a.out / 'l2tims_stage.py').write_text(source, encoding='utf-8'); sys.path.insert(0, str(a.out))
    import torch
    import l2tims_stage
    assert torch.cuda.is_available(), 'GPU required'
    # 71 of the 750 views have train rows that are absent from the kit's molecule table (no fold): no L2 model was trained on
    # them, so any fold model is safe; they are scored by the fold their metric key hashes to.
    views = pl.read_parquet(a.inputs / 'views.parquet').with_columns(pl.col('fold').alias('fold_in_kit'), pl.coalesce('fold', 'fold_by_hash').alias('fold'))
    if a.gids:
        views = views.filter(pl.col('_group').is_in([x for x in a.gids.read_text().split('\n') if x]))
    cands = pl.read_parquet(a.inputs / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', 'output_smiles']).rename({'output_smiles': 'canonical_isomeric_smiles'})
    spectra = pl.read_parquet(a.inputs / 'dev_test.parquet')
    frames, folds, pending = [], {}, []
    for k in range(5):
        bundle = CV / f'fold{k}' / 'tims' / 'bundle'; gids = views.filter(pl.col('fold') == k)['_group'].to_list()
        if not ((bundle / 'resume_holdout.done').exists() and (bundle / 'training_result.json').exists() and (bundle / CHECKPOINT).exists()):
            pending.append({'fold': k, 'views': len(gids)}); continue
        result = json.loads((bundle / 'training_result.json').read_text()); config = json.loads((bundle / 'config.json').read_text())
        assert config['cv'] == {'k': 5, 'fold': k, 'work': str(CV / f'fold{k}' / 'work'), 'salt': 'casmi26-cv5-20261208|'}, config['cv']
        if not gids:
            continue
        cache, meta = a.out / f'fold{k}.parquet', a.out / f'fold{k}.json'   # a finished fold is scored once; later runs add the new folds
        if a.gids is None and cache.exists() and meta.exists() and json.loads(meta.read_text())['checkpoint_sha256'] == sha(bundle / CHECKPOINT):
            out, folds[str(k)] = pl.read_parquet(cache), json.loads(meta.read_text())
        else:
            out = l2tims_stage.score_candidates(cands.filter(pl.col('molecule_id').is_in(gids)), spectra.filter(pl.col('molecule_id').is_in(gids)), bundle,
                                                checkpoint=CHECKPOINT, workers=a.workers, device='cuda', smiles_col='canonical_isomeric_smiles', key_col='cand_key')
            folds[str(k)] = {'views': len(gids), 'candidates': out.height, 'finite': int(out['l2tims_score'].is_finite().sum()), 'checkpoint': CHECKPOINT,
                             'checkpoint_sha256': sha(bundle / CHECKPOINT), 'final_model_sha256': sha(bundle / 'final_model.pt'), 'training_result': result,
                             'variant': config.get('trackb_variant'), 'device': torch.cuda.get_device_name(0)}
            if a.gids is None:
                out.write_parquet(cache); meta.write_text(json.dumps(folds[str(k)], indent=1) + '\n')
        frames.append(out.with_columns(pl.lit(k, dtype=pl.Int8).alias('fold')))
        print(json.dumps({'fold': k, **{x: folds[str(k)][x] for x in ('views', 'candidates', 'finite')}, 'seconds': round(time.monotonic() - t0, 1)}), flush=True)
    assert frames, 'no finished fold bundle'
    scores = pl.concat(frames); scores.write_parquet(a.out / 'l2tims_score.parquet')
    receipt = {'l2tims_stage_sha256': stage_sha, 'notebook_sha256': sha(a.notebook), 'folds_scored': folds, 'folds_pending': pending,
               'views_scored': scores['molecule_id'].n_unique(), 'views_absent_from_kit_training_table': views.filter(pl.col('fold_in_kit').is_null()).height,
               'score_sha256': sha(a.out / 'l2tims_score.parquet'), 'torch': torch.__version__, 'pandas_imported': 'pandas' in sys.modules,
               'seconds': round(time.monotonic() - t0, 1)}
    (a.out / 'l2_receipt.json').write_text(json.dumps(receipt, indent=1) + '\n')
    print(json.dumps({'stage': 'done', 'views_scored': receipt['views_scored'], 'folds_pending': pending, 'seconds': receipt['seconds']}), flush=True)


if __name__ == '__main__':
    main()
