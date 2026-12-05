"""Metadata-only scaffold and fingerprint exposure audit on NP DEV vs NP TRAIN."""
from pathlib import Path
import argparse
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from rdkit.Chem.Scaffolds import MurckoScaffold

assert rdkit.__version__ == '2026.03.3'
MORGAN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048,
                                                   includeChirality=False)


def identities(folder, split, require_positive=False):
    files = sorted(Path(folder).rglob('panels/*.parquet'))
    q = pl.concat([pl.scan_parquet(f).filter(
        (pl.col('split') == split) & (pl.col('subset') == 'NP') &
        (pl.col('label') if require_positive else pl.lit(True))).select('key')
        for f in files], how='vertical').collect()
    return set(q['key'].unique().to_list())


def scaffold_and_fp(smiles):
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None, None
    s = Chem.MolToSmiles(MurckoScaffold.GetScaffoldForMol(m),
                         isomericSmiles=False)
    return s or None, MORGAN.GetFingerprint(m)


def summary(x):
    return {'n': len(x), 'min': float(np.min(x)), 'p05': float(np.quantile(x, .05)),
            'p25': float(np.quantile(x, .25)), 'median': float(np.median(x)),
            'p75': float(np.quantile(x, .75)), 'p95': float(np.quantile(x, .95)),
            'max': float(np.max(x))}


def main():
    p = argparse.ArgumentParser()
    for name in ('eval', 'ranker-train', 'competition-train', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    dev = identities(a.eval, 'DEV')
    train_panel = identities(a.ranker_train, 'TRAIN')
    train = identities(a.ranker_train, 'TRAIN', require_positive=True)
    assert len(dev) == 300 and len(train) >= 1000
    assert not dev & train, 'exact identity leakage'
    keys = dev | train
    meta = (pl.scan_parquet(a.competition_train)
            .filter(pl.col('inchikey14').is_in(keys))
            .select(['inchikey14', 'normalized_smiles', 'ingest_lib'])
            .collect())
    meta = meta.filter(pl.col('normalized_smiles').is_not_null())
    per_key = meta.group_by('inchikey14').agg(
        pl.col('normalized_smiles').first().alias('smiles'),
        pl.col('ingest_lib').unique().alias('libs'))
    info = {k: (s, libs) for k, s, libs in per_key.iter_rows()}
    missing = keys - set(info)
    assert not missing, f'{len(missing)} keys without source SMILES'
    sfp = {k: scaffold_and_fp(info[k][0]) for k in keys}
    invalid = [k for k, (s, f) in sfp.items() if f is None]
    assert not invalid, f'{len(invalid)} unparseable SMILES'
    train_scaf = {s for k in train for s, _ in [sfp[k]] if s is not None}
    train_fps = [sfp[k][1] for k in sorted(train)]
    records = []
    for k in sorted(dev):
        scaf, fp = sfp[k]
        max_sim = max(DataStructs.BulkTanimotoSimilarity(fp, train_fps))
        records.append({'key': k, 'scaffold': scaf or '',
                        'acyclic': scaf is None,
                        'scaffold_seen_in_ranker_train':
                            bool(scaf is not None and scaf in train_scaf),
                        'nearest_train_tanimoto': float(max_sim),
                        'source_libraries': info[k][1]})
    frame = pl.DataFrame(records)
    frame.write_parquet(a.out / 'dev_scaffold_exposure.parquet')
    vals = frame['nearest_train_tanimoto'].to_numpy()
    rep = {
        'scope': 'NP DEV vs frozen NP ranker TRAIN; metadata only; HOLDOUT not read',
        'dev_identities': len(dev),
        'train_panel_identities': len(train_panel),
        'ranker_train_identities': len(train),
        'exact_identity_overlap': len(dev & train),
        'cyclic': frame.filter(~pl.col('acyclic')).height,
        'acyclic': frame.filter(pl.col('acyclic')).height,
        'cyclic_scaffold_seen': frame.filter(
            ~pl.col('acyclic') & pl.col('scaffold_seen_in_ranker_train')).height,
        'cyclic_scaffold_unseen': frame.filter(
            ~pl.col('acyclic') & ~pl.col('scaffold_seen_in_ranker_train')).height,
        'nearest_train_tanimoto': summary(vals),
        'nearest_tanimoto_lt_05': int((vals < .5).sum()),
        'nearest_tanimoto_ge_07': int((vals >= .7).sum()),
        'source_counts': {lib: int(frame.filter(
            pl.col('source_libraries').list.contains(lib)).height)
                          for lib in sorted(set(meta['ingest_lib'].to_list()))},
        'rdkit_version': rdkit.__version__,
        'seconds': time.monotonic() - t0,
        'pandas_imported': 'pandas' in sys.modules,
        'note': 'Scaffold overlap is an exposure audit, not a new test score. '
                'Acyclic structures are reported separately, not lumped into one scaffold.'
    }
    (a.out / 'scaffold_exposure_report.json').write_text(json.dumps(rep, indent=2))
    print(json.dumps({k: rep[k] for k in ('dev_identities', 'ranker_train_identities',
                                         'cyclic_scaffold_seen', 'cyclic_scaffold_unseen',
                                         'acyclic')}), flush=True)


if __name__ == '__main__':
    main()
