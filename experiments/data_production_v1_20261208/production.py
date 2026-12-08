"""Resumable CPU production of source-bound stereo-preserving chemical data.

No arbitrary stereoisomer assignment, metric-level deduplication, or stability
claim. Chemistry/FP outputs use the v1 physical Arrow contract. Recovery audit
is an explicitly versioned additional table, never an inferred training label.
"""
import argparse
import concurrent.futures
import csv
import datetime as dt
import fcntl
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import zipfile

import pyarrow as pa
import pyarrow.parquet as pq
import polars as pl
from rdkit import Chem, DataStructs, RDLogger, rdBase
from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'data_model_v1_20261207'))
from validate import schema_arrow

SPEC = json.loads((HERE.parent / 'data_model_v1_20261207/schema.json').read_text())
POLICY = 'rdkit-2026.03.3-source-exact-cx-no-coordinates-v1'
ALLOWED = {1, 6, 7, 8, 9, 15, 16, 17, 35, 53}
FP_CONFIGS = [(False, 'morgan-radius2-4096-nonchiral-v1'),
              (True, 'morgan-radius2-4096-chiral-v1')]
AUDIT_SCHEMA = pa.schema([
    pa.field('source_record_id', pa.string(), False),
    pa.field('structure_id', pa.string(), True),
    pa.field('pubchem_cid', pa.int64(), False),
    pa.field('legacy_smiles', pa.string(), False),
    pa.field('source_smiles', pa.string(), False),
    pa.field('legacy_ik14', pa.string(), True),
    pa.field('connectivity_equal', pa.bool_(), False),
    pa.field('formula_equal', pa.bool_(), False),
    pa.field('mass_equal', pa.bool_(), False),
    pa.field('assigned_before', pa.uint16(), False),
    pa.field('assigned_after', pa.uint16(), False),
    pa.field('unspecified_after', pa.uint16(), False),
    pa.field('recovery_status', pa.string(), False),
    pa.field('lineage_id', pa.string(), False)],
    metadata={b'casmi.table': b'stereo_recovery_audit', b'casmi.extension_version': b'1.0'})
LINK_SCHEMA = pa.schema([
    pa.field('source_record_id', pa.string(), False),
    pa.field('structure_id', pa.string(), True),
    pa.field('source_name', pa.string(), False),
    pa.field('upstream_id', pa.string(), False),
    pa.field('source_row_ordinal', pa.uint64(), False),
    pa.field('record_sha256', pa.string(), False),
    pa.field('source_artifact_sha256', pa.string(), False),
    pa.field('status', pa.string(), False),
    pa.field('detail', pa.string(), True)],
    metadata={b'casmi.table': b'production_source_links', b'casmi.extension_version': b'1.0'})
TAX_SCHEMA = pa.schema([
    pa.field('source_record_id', pa.string(), False),
    pa.field('structure_id', pa.string(), False),
    pa.field('annotation_type', pa.string(), False),
    pa.field('source_value', pa.string(), False)],
    metadata={b'casmi.table': b'raw_taxonomy_annotations', b'casmi.extension_version': b'1.0'})


def production_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()


def production_digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def production_json(path, obj):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')
    os.replace(tmp, path)


def production_stereo(mol):
    potential = list(Chem.FindPotentialStereo(mol))
    assigned = sum(str(x.specified) == 'Specified' for x in potential)
    unknown = len(potential) - assigned
    relative = any(str(g.GetGroupType()) != 'STEREO_ABSOLUTE' for g in mol.GetStereoGroups())
    status = ('not_applicable' if not potential else 'relative_only' if relative
              else 'partial' if assigned and unknown else 'unspecified' if unknown else 'complete')
    return assigned, unknown, status


def production_structure_record(task):
    """One original record, independently verified against its same-CID legacy row."""
    RDLogger.DisableLog('rdApp.*')
    source, ordinal, upstream_id, smiles, original_hash, legacy, taxonomy, lineage = task
    record_sha = production_hash([upstream_id, smiles, taxonomy])
    source_id = production_hash(['source-record/v1', source, original_hash, upstream_id, ordinal, record_sha])
    link = dict(source_record_id=source_id, structure_id=None, source_name=source,
                upstream_id=upstream_id, source_row_ordinal=ordinal, record_sha256=record_sha,
                source_artifact_sha256=original_hash, status='invalid', detail=None)
    result = {'link': link, 'structure': None, 'fps': [], 'audit': None, 'taxonomy': []}
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol is None or not mol.GetNumHeavyAtoms():
            raise ValueError('invalid_smiles')
        # Enhanced stereo groups survive the canonical CXSMILES round trip.
        params = Chem.SmilesWriteParams()
        params.canonical = True
        params.doIsomericSmiles = True
        cx = Chem.MolToCXSmiles(mol, params, Chem.CXSmilesFields.CX_ALL_BUT_COORDS)
        canonical = Chem.MolFromSmiles(cx)
        if canonical is None:
            raise ValueError('canonical_roundtrip_failed')
        groups = [dict(type=str(g.GetGroupType()), atoms=sorted(a.GetIdx() for a in g.GetAtoms()),
                       bonds=sorted(b.GetIdx() for b in g.GetBonds())) for g in canonical.GetStereoGroups()]
        groups = sorted(groups, key=lambda x: json.dumps(x, sort_keys=True))
        stereo_json = json.dumps(groups, sort_keys=True, separators=(',', ':'))
        exact = Chem.MolToSmiles(canonical, canonical=True, isomericSmiles=True)
        sid = production_hash(['structure/v1', POLICY, cx, stereo_json])
        mass = rdMolDescriptors.CalcExactMolWt(canonical)
        formula = rdMolDescriptors.CalcMolFormula(canonical)
        assigned, unknown, stereo_status = production_stereo(canonical)
        eligible = (100 <= mass <= 1200 and len(Chem.GetMolFrags(canonical)) == 1
                    and Chem.GetFormalCharge(canonical) == 0
                    and all(a.GetAtomicNum() in ALLOWED for a in canonical.GetAtoms())
                    and not any(a.GetNumRadicalElectrons() for a in canonical.GetAtoms()))
        verified = True
        if legacy:
            old = Chem.MolFromSmiles(legacy['smiles'])
            if old is None:
                raise ValueError('invalid_legacy_smiles')
            before, _, _ = production_stereo(old)
            old_free, new_free = Chem.Mol(old), Chem.Mol(canonical)
            Chem.RemoveStereochemistry(old_free)
            Chem.RemoveStereochemistry(new_free)
            same_graph = (Chem.MolToSmiles(old_free, isomericSmiles=True)
                          == Chem.MolToSmiles(new_free, isomericSmiles=True))
            same_formula = rdMolDescriptors.CalcMolFormula(old) == formula
            same_mass = (abs(rdMolDescriptors.CalcExactMolWt(old) - mass) < 1e-8
                         and abs(legacy['mono_mass'] - mass) < .002)
            verified = same_graph and same_formula and same_mass
            recovery = ('source_mismatch' if not verified else
                        'restored_relative' if assigned > before and stereo_status == 'relative_only' else
                        'partially_restored' if assigned > before and unknown else
                        'restored_from_same_cid' if assigned > before else
                        'source_stereo_unspecified' if unknown else
                        'already_retained' if assigned else 'not_applicable')
            result['audit'] = dict(source_record_id=source_id, structure_id=sid if eligible and verified else None,
                pubchem_cid=int(upstream_id), legacy_smiles=legacy['smiles'], source_smiles=smiles,
                legacy_ik14=legacy['ik14'], connectivity_equal=same_graph, formula_equal=same_formula,
                mass_equal=same_mass, assigned_before=before, assigned_after=assigned,
                unspecified_after=unknown, recovery_status=recovery, lineage_id=lineage)
        if not verified:
            link.update(status='quarantined', detail='same-CID chemistry mismatch')
            return result
        if not eligible:
            link.update(status='excluded', detail='outside_mass_or_single_neutral_CHNOPS_halogen_closed_shell_scope')
            return result
        link.update(structure_id=sid, status='accepted')
        result['structure'] = dict(structure_id=sid, molecule_id=None, source_smiles=smiles,
            isomeric_smiles=exact, cxsmiles=cx, enhanced_stereo_json=stereo_json,
            full_inchikey=None, inchi=None, formula=formula, exact_mass_da=mass,
            formal_charge=Chem.GetFormalCharge(canonical), component_count=1,
            atom_count=canonical.GetNumAtoms(), atom_order_sha256=production_hash([cx, list(range(canonical.GetNumAtoms()))]),
            isotope_atom_count=sum(a.GetIsotope() != 0 for a in canonical.GetAtoms()),
            stereo_status=stereo_status, structure_policy_id=POLICY, metric_key=None,
            metric_policy_id=None, lineage_id=lineage)
        for chiral, profile in FP_CONFIGS:
            fp = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=chiral).GetFingerprint(canonical)
            result['fps'].append(dict(structure_id=sid, feature_definition_id=production_hash([profile, rdBase.rdkitVersion]),
                packed_bits=DataStructs.BitVectToBinaryText(fp), bit_count=4096,
                on_bit_count=fp.GetNumOnBits(), feature_status='ok', lineage_id=lineage))
        result['taxonomy'] = [dict(source_record_id=source_id, structure_id=sid,
                                  annotation_type=k, source_value=v) for k, v in taxonomy.items() if v]
        return result
    except Exception as exc:
        link['detail'] = type(exc).__name__ + ': ' + str(exc)
        return result


def production_tasks(root, source, digest, lineage):
    sources = root / 'sources'
    if source == 'coconut':
        with zipfile.ZipFile(sources / 'coconut_original.zip') as archive:
            names = [x for x in archive.namelist() if x.endswith('.csv')]
            if len(names) != 1:
                raise ValueError('Expected exactly one CSV member')
            with archive.open(names[0]) as raw:
                rows = csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig', newline=''))
                for ordinal, row in enumerate(rows):
                    taxonomy = {k: row[k] for k in ('chemical_class', 'chemical_sub_class', 'chemical_super_class',
                        'np_classifier_pathway', 'np_classifier_superclass', 'np_classifier_class') if row.get(k)}
                    yield ('coconut', ordinal, row['identifier'], row['canonical_smiles'], digest, None, taxonomy, lineage)
    else:
        targets = pl.read_parquet(sources / 'pubchem_restore_targets.parquet').to_dicts()
        by_cid = {r['cid']: r for r in targets}
        maximum = max(by_cid)
        found = set()
        with gzip.open(sources / 'CID-SMILES.gz', 'rt') as raw:
            for ordinal, line in enumerate(raw):
                cid_text, smiles = line.rstrip('\r\n').split('\t', 1)
                cid = int(cid_text)
                if cid > maximum:
                    break
                if cid in by_cid:
                    if cid in found:
                        raise ValueError('Duplicate PubChem CID in original source')
                    found.add(cid)
                    yield ('pubchem', ordinal, cid_text, smiles, digest, by_cid[cid], {}, lineage)
        production_json(root / 'pubchem_reconciliation.json', dict(targets=len(by_cid), found=len(found),
            missing=len(by_cid)-len(found), missing_cids=sorted(set(by_cid)-found)))


def production_write(root, table, rows, shard):
    schema = {'stereo_recovery_audit': AUDIT_SCHEMA, 'production_source_links': LINK_SCHEMA,
              'raw_taxonomy_annotations': TAX_SCHEMA}.get(table)
    if schema is None:
        schema = schema_arrow(SPEC, table)
    path = root / 'data' / table / (shard + '.parquet')
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    types = {pa.string(): pl.String, pa.binary(): pl.Binary, pa.bool_(): pl.Boolean,
             pa.int16(): pl.Int16, pa.int64(): pl.Int64, pa.uint16(): pl.UInt16,
             pa.uint32(): pl.UInt32, pa.uint64(): pl.UInt64, pa.float64(): pl.Float64}
    frame = pl.from_dicts(rows, schema={f.name: types[f.type] for f in schema})
    pq.write_table(frame.to_arrow().cast(schema), tmp, compression='zstd',
                   compression_level=3, row_group_size=10000)
    os.replace(tmp, path)
    return dict(path=str(path.relative_to(root)), table=table, rows=len(rows), bytes=path.stat().st_size,
                sha256=production_digest(path))


def production_build(args):
    if rdBase.rdkitVersion != '2026.03.3':
        raise RuntimeError('RDKit version must be 2026.03.3')
    root = Path(args.root)
    root.mkdir(parents=True, exist_ok=True)
    lock = (root / 'writer.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    db = sqlite3.connect(root / 'production.sqlite')
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS structures(id TEXT PRIMARY KEY) WITHOUT ROWID')
    db.execute('CREATE TABLE IF NOT EXISTS shards(id TEXT PRIMARY KEY, receipt TEXT NOT NULL) WITHOUT ROWID')
    source_file = root / 'sources' / ('coconut_original.zip' if args.source == 'coconut' else 'CID-SMILES.gz')
    binding_path = root / ('binding_' + args.source + '.json')
    code = production_digest(__file__)
    config = dict(source=args.source, shard_rows=args.shard_rows, policy=POLICY,
                  min_mass=100, max_mass=1200, allowed_atomic_numbers=sorted(ALLOWED))
    if binding_path.exists():
        binding = json.loads(binding_path.read_text())
        if binding['code_sha256'] != code or binding['config'] != config:
            raise RuntimeError('Refuse to mix producer/config versions in existing run')
        if source_file.stat().st_size != binding['source_bytes']:
            raise RuntimeError('Source file size changed')
    else:
        digest = production_digest(source_file)
        binding = dict(code_sha256=code, config=config, source_sha256=digest, source_bytes=source_file.stat().st_size,
            started_utc=dt.datetime.now(dt.timezone.utc).isoformat(), rdkit=rdBase.rdkitVersion,
            schema_sha256=production_digest(HERE.parent / 'data_model_v1_20261207/schema.json'))
        binding['lineage_id'] = production_hash(['lineage/v1', binding])
        production_json(binding_path, binding)
    tasks = production_tasks(root, args.source, binding['source_sha256'], binding['lineage_id'])
    start = time.monotonic()
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        ordinal = 0
        while True:
            batch = []
            for _ in range(args.shard_rows):
                try:
                    batch.append(next(tasks))
                except StopIteration:
                    break
            if not batch:
                break
            shard = f'{args.source}-{ordinal:06d}'
            ordinal += 1
            prior = db.execute('SELECT receipt FROM shards WHERE id=?', (shard,)).fetchone()
            if prior:
                receipt = json.loads(prior[0])
                for f in receipt['files']:
                    if production_digest(root / f['path']) != f['sha256']:
                        raise RuntimeError('Committed shard failed checksum: ' + f['path'])
                continue
            rows = {k: [] for k in ('chemical_structure', 'fingerprints_sparse', 'stereo_recovery_audit',
                                    'production_source_links', 'raw_taxonomy_annotations')}
            counts = {}
            try:
                db.execute('BEGIN IMMEDIATE')
                for item in pool.map(production_structure_record, batch, chunksize=64):
                    rows['production_source_links'].append(item['link'])
                    status = item['link']['status']
                    counts[status] = counts.get(status, 0) + 1
                    if item['audit']:
                        rows['stereo_recovery_audit'].append(item['audit'])
                    rows['raw_taxonomy_annotations'].extend(item['taxonomy'])
                    if item['structure']:
                        inserted = db.execute('INSERT OR IGNORE INTO structures(id) VALUES(?)',
                                              (item['structure']['structure_id'],)).rowcount
                        if inserted:
                            rows['chemical_structure'].append(item['structure'])
                            rows['fingerprints_sparse'].extend(item['fps'])
                files = [production_write(root, name, records, shard) for name, records in rows.items()]
                receipt = dict(shard=shard, source_records=len(batch), unique_structures=len(rows['chemical_structure']),
                               statuses=counts, files=files, elapsed_seconds=time.monotonic()-start)
                # Files precede the atomic SQLite receipt + dedup checkpoint. On a
                # crash before commit they are overwritten, never silently skipped.
                db.execute('INSERT INTO shards VALUES(?,?)', (shard, json.dumps(receipt)))
                db.commit()
            except BaseException:
                db.rollback()
                raise
            production_json(root / 'progress.json', dict(last_shard=shard,
                unique_structures=db.execute('SELECT COUNT(*) FROM structures').fetchone()[0],
                elapsed_seconds=time.monotonic()-start))
            print(json.dumps({k: v for k, v in receipt.items() if k != 'files'}), flush=True)
    production_json(root / ('DONE_' + args.source + '.json'), dict(source=args.source,
        code_sha256=code, completed_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        unique_structures=db.execute('SELECT COUNT(*) FROM structures').fetchone()[0]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', required=True)
    parser.add_argument('--source', choices=['coconut', 'pubchem'], required=True)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--shard-rows', type=int, default=10000)
    production_build(parser.parse_args())
