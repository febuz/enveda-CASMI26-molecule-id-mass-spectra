"""Lossless pre-feature source payload retention, independent of metric deduplication."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import polars as pl

SCHEMA_VERSION = 'v30-rich-retention-v1'
CONTEXT_FIELDS = ('cand_smiles','original_smiles','isomeric_smiles','source_record_id',
                  'source_name','source_version','source_hash','adduct','adduct_orig',
                  'collision_energy','collision_energies','collision_energy_orig',
                  'collision_energy_units','collision_energy_orig_units',
                  'instrument_type','precursor_mz','ionmode','polarity','spectrum_row_ids')
FORBIDDEN_FEATURE_FIELDS = ('label','is_truth','truth','truth_smiles','truth_key','target','key')


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def model_context(frame):
    """Explicit context projection, never a select-all-numeric label shortcut."""
    return frame.select([name for name in CONTEXT_FIELDS if name in frame.columns])


def write_sidecar(frame, path, source_records):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    source_json=json.dumps(source_records,sort_keys=True,separators=(',',':'))
    source_set_sha=hashlib.sha256(source_json.encode()).hexdigest()
    reserved={'retention_row_id','retention_source_set_sha256'}
    if reserved & set(frame.columns):
        raise ValueError('Reserved retention fields already exist')
    # These are local retained-row IDs, not invented upstream record IDs.
    retained=frame.with_row_index('_retention_position').with_columns(
        pl.concat_str([pl.lit(source_set_sha),pl.lit(':'),pl.col('_retention_position').cast(pl.String)]).alias('retention_row_id'),
        pl.lit(source_set_sha).alias('retention_source_set_sha256'),
    ).drop('_retention_position')
    structure_fields=[name for name in ('original_smiles','isomeric_smiles','cand_smiles') if name in frame.columns]
    structure_field=structure_fields[0] if structure_fields else None
    if structure_fields:
        retained=retained.with_columns(pl.coalesce([pl.col(name).cast(pl.String) for name in structure_fields]).str.contains(r'[@/\\]').alias('raw_stereo_token_present'))
    else:
        retained=retained.with_columns(pl.lit(None,dtype=pl.Boolean).alias('raw_stereo_token_present'))
    tmp=path.with_name(path.name+'.tmp')
    retained.write_parquet(tmp)
    os.replace(tmp,path)
    required=['source_record_id','source_name','source_version','source_hash',
              'adduct','collision_energy','collision_energy_units','instrument_type']
    missing={name:frame.height if name not in frame.columns else frame[name].null_count() for name in required}
    groups=[name for name in ('gid','cand_key') if name in frame.columns]
    variants=retained.select(groups).unique().height if len(groups)==2 else None
    report={'schema_version':SCHEMA_VERSION,'rows_retained':frame.height,
            'source_columns':frame.columns,'retained_columns':retained.columns,
            'source_schema':{name:str(dtype) for name,dtype in frame.schema.items()},
            'source_records':source_records,'source_set_sha256':source_set_sha,
            'sidecar_sha256':digest(path),'available_structure_fields':structure_fields,
            'row_id_scope':'Use (sidecar_sha256,retention_row_id); the row ID is local to this retained artifact',
            'stereo_token_rows':retained['raw_stereo_token_present'].sum() if structure_field else None,
            'stereo_unknown_rows':retained['raw_stereo_token_present'].null_count(),
            'metric_group_rows':variants,'metadata_missing_counts':missing,
            'context_feature_allowlist':model_context(frame).columns,
            'forbidden_feature_fields':[name for name in FORBIDDEN_FEATURE_FIELDS if name in frame.columns],
            'status':'payload_retained_metadata_incomplete' if any(missing.values()) else 'payload_retained',
            'stereo_recovery_claim':False,'quality_measured':False,
            'note':'Zero explicit stereo tokens does not identify which upstream operation removed information. Source labels/debug remain outside the model context allowlist.'}
    metadata=path.with_suffix('.manifest.json')
    metadata_tmp=metadata.with_name(metadata.name+'.tmp')
    metadata_tmp.write_text(json.dumps(report,indent=2)+'\n')
    os.replace(metadata_tmp,metadata)
    return report


def validate_sidecar(path):
    path=Path(path)
    metadata=path.with_suffix('.manifest.json')
    if not path.exists() or not metadata.exists():
        raise ValueError('Existing numeric part has no rich sidecar. Use a fresh output directory with --rich-retention.')
    report=json.loads(metadata.read_text())
    if report['schema_version']!=SCHEMA_VERSION or digest(path)!=report['sidecar_sha256']:
        raise ValueError('Rich sidecar schema/hash mismatch')
    return report
