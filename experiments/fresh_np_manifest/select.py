"""Freeze a source-diverse NP manifest before any candidate ranking is scored."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import polars as pl
import rdkit
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold

assert rdkit.__version__ == '2026.03.3'
PUBLIC = ('riken', 'gnps', 'massbank', 'mona', 'msdial', 'spectraverse', 'masaryk')
MAJOR = PUBLIC[:5]
SALT = 'casmi26-fresh-np-2026-11-21-v1'


def order(key, cohort):
    return hashlib.sha256((SALT + '|' + cohort + '|' + key).encode()).hexdigest()


def scaffold(smiles):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    smi = Chem.MolToSmiles(MurckoScaffold.GetScaffoldForMol(mol),
                           isomericSmiles=False)
    return smi or ''


def main():
    p = argparse.ArgumentParser()
    for name in ('train', 'test', 'assets', 'v4-ids', 'ranker-train',
                 'validation-manifest', 'out'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--audit-keys-json', required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    v4 = set(json.loads(a.v4_ids.read_text()))
    audit = set(json.loads(a.audit_keys_json))
    validation = set(pl.read_parquet(a.validation_manifest,
                                     columns=['inchikey14'])['inchikey14'].to_list())
    excluded = v4 | audit | validation
    coconut = set(pl.read_parquet(a.assets / 'coconut_catalog.parquet',
                                  columns=['raw_key'])['raw_key'].to_list())
    allowed = set(pl.read_parquet(a.test, columns=['adduct'])['adduct']
                  .drop_nulls().unique().to_list())
    meta = (pl.scan_parquet(a.train)
            .select(['inchikey14', 'normalized_smiles', 'ingest_lib', 'adduct'])
            .collect())
    libs = meta.group_by('inchikey14').agg(
        pl.col('ingest_lib').unique().alias('libs'),
        pl.col('normalized_smiles').first().alias('smiles'))
    candidates = {}
    for key, names, smiles in libs.iter_rows():
        if key not in coconut or key in excluded or not smiles:
            continue
        if 'enveda-180' in names or 'enveda-np-examples' in names:
            continue
        if not any(name in PUBLIC for name in names):
            continue
        candidates[key] = {'key': key, 'smiles': smiles, 'libs': names}
    counts = (meta.filter(pl.col('inchikey14').is_in(list(candidates)) &
                          pl.col('ingest_lib').is_in(list(PUBLIC)) &
                          pl.col('adduct').is_in(list(allowed)))
              .group_by(['inchikey14', 'ingest_lib']).len())
    best = {}
    for key, lib, n in counts.iter_rows():
        if key not in best or (n, -PUBLIC.index(lib)) > (best[key][1], -PUBLIC.index(best[key][0])):
            best[key] = (lib, n)
    candidates = {k: {**candidates[k], 'query_lib': lib,
                       'query_spectra': int(n)}
                  for k, (lib, n) in best.items()}

    train_files = sorted(a.ranker_train.rglob('panels/*.parquet'))
    fit = pl.concat([
        pl.scan_parquet(f).filter((pl.col('split') == 'TRAIN') &
                                  (pl.col('subset') == 'NP') &
                                  pl.col('label')).select('key')
        for f in train_files], how='vertical').collect()
    fit_keys = set(fit['key'].unique().to_list())
    assert len(fit_keys) == 1117 and not fit_keys & set(candidates)
    train_scaffolds = set()
    known = libs.filter(pl.col('inchikey14').is_in(fit_keys))
    for _, _, smiles in known.iter_rows():
        s = scaffold(smiles)
        if s:
            train_scaffolds.add(s)
    for key, row in candidates.items():
        row['scaffold'] = scaffold(row['smiles'])
    candidates = {k: row for k, row in candidates.items()
                  if row['scaffold'] is not None}

    # The confirmation cohort is selected first. Keep its entire ring
    # scaffolds out of the development cohort, including alternate identities.
    ood_pool = sorted((r for r in candidates.values()
                       if r['scaffold'] and r['scaffold'] not in train_scaffolds),
                      key=lambda r: order(r['key'], 'CONFIRM'))
    confirm, held_scaffolds = [], set()
    for lib in MAJOR:
        selected = 0
        for r in (x for x in ood_pool if x['query_lib'] == lib):
            if r['scaffold'] in held_scaffolds:
                continue
            confirm.append(r)
            held_scaffolds.add(r['scaffold'])
            selected += 1
            if selected == 40:
                break
    if len(confirm) < 200:
        for r in ood_pool:
            if r['scaffold'] in held_scaffolds:
                continue
            confirm.append(r)
            held_scaffolds.add(r['scaffold'])
            if len(confirm) == 200:
                break
    confirm_keys = {r['key'] for r in confirm}
    core_pool = [r for r in candidates.values()
                 if r['key'] not in confirm_keys and
                 r['scaffold'] not in held_scaffolds]
    core, chosen = [], set()
    for lib in MAJOR:
        group = sorted((r for r in core_pool if r['query_lib'] == lib),
                       key=lambda r: order(r['key'], 'DEV'))
        for r in group[:200]:
            core.append(r)
            chosen.add(r['key'])
    if len(core) < 1000:
        remainder = sorted((r for r in core_pool if r['key'] not in chosen),
                           key=lambda r: order(r['key'], 'DEV'))
        core += remainder[:1000-len(core)]
    core = core[:1000]
    assert len(confirm) == 200 and len(core) == 1000, (
        f'not enough eligible keys: confirm={len(confirm)} dev={len(core)}')
    assert not {r['key'] for r in core} & confirm_keys
    assert not {r['scaffold'] for r in core if r['scaffold']} & held_scaffolds
    rows = [{k: r[k] for k in ('key', 'query_lib', 'query_spectra', 'scaffold')} |
            {'cohort': cohort, 'ranker_scaffold_seen': bool(
                r['scaffold'] and r['scaffold'] in train_scaffolds)}
            for cohort, seq in (('DEV', core), ('CONFIRM', confirm)) for r in seq]
    frame = pl.DataFrame(rows).sort(['cohort', 'key'])
    frame.write_parquet(a.out / 'fresh_np_manifest.parquet')
    (a.out / 'fresh_np_exclude_keys.json').write_text(json.dumps(sorted(frame['key'].to_list())))
    report = {
        'selection_salt': SALT,
        'scope': 'metadata-only, no ranking scores; future fpnet must exclude all selected identities',
        'v4_excluded': len(v4), 'audited_excluded': len(audit),
        'validation_excluded': len(validation),
        'eligible_np_candidates': len(candidates),
        'eligible_query_sources': {lib: sum(r['query_lib'] == lib for r in candidates.values())
                                   for lib in PUBLIC},
        'eligible_unseen_ring_query_sources': {
            lib: sum(r['query_lib'] == lib for r in ood_pool) for lib in PUBLIC},
        'dev_identities': len(core), 'confirm_identities': len(confirm),
        'confirm_unique_scaffolds': len(held_scaffolds),
        'confirm_scaffold_overlap_with_ranker_train': len(held_scaffolds & train_scaffolds),
        'confirm_scaffold_overlap_with_dev': len(held_scaffolds &
                                                {r['scaffold'] for r in core}),
        'dev_query_sources': {lib: sum(r['query_lib'] == lib for r in core)
                              for lib in PUBLIC},
        'confirm_query_sources': {lib: sum(r['query_lib'] == lib for r in confirm)
                                  for lib in PUBLIC},
        'rdkit_version': rdkit.__version__,
        'seconds': time.monotonic() - t0,
        'pandas_imported': 'pandas' in sys.modules,
        'warning': 'Cohorts are in the current COCONUT catalogue. No claim about novel structures or fpnet generalization until retraining with exclude list.'}
    (a.out / 'fresh_np_selection_report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
