"""Remote CPU validator/writer for the versioned physical Arrow contract."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq

HERE=Path(__file__).parent


def schema_arrow_type(name):
    if name.startswith('list<') and name.endswith('>'):
        return pa.list_(pa.field('element',schema_arrow_type(name[5:-1]),nullable=False))
    return {'string':pa.string(),'binary':pa.binary(),'bool':pa.bool_(),'uint8':pa.uint8(),'uint16':pa.uint16(),
            'uint32':pa.uint32(),'uint64':pa.uint64(),'int8':pa.int8(),'int16':pa.int16(),'int64':pa.int64(),
            'float32':pa.float32(),'float64':pa.float64(),'timestamp':pa.timestamp('us',tz='UTC')}[name]


def schema_arrow(spec,table):
    t=spec['tables'][table]
    return pa.schema([pa.field(c['name'],schema_arrow_type(c['type']),nullable=c['nullable']) for c in t['columns']],
                     metadata={b'casmi.schema_version':spec['schema_version'].encode(),
                               b'casmi.table':table.encode(),b'casmi.table_schema_sha256':t['schema_sha256'].encode()})


def schema_write_table(spec,table,rows,path):
    """Use native Polars -> Arrow, never pandas or implicit array row alignment."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    expected=schema_arrow(spec,table)
    def dtype(name):
        if name.startswith('list<'):return pl.List(dtype(name[5:-1]))
        return {'string':pl.String,'binary':pl.Binary,'bool':pl.Boolean,'uint8':pl.UInt8,'uint16':pl.UInt16,
                'uint32':pl.UInt32,'uint64':pl.UInt64,'int8':pl.Int8,'int16':pl.Int16,'int64':pl.Int64,
                'float32':pl.Float32,'float64':pl.Float64,'timestamp':pl.Datetime('us','UTC')}[name]
    frame=pl.from_dicts(rows,schema={c['name']:dtype(c['type']) for c in spec['tables'][table]['columns']})
    arrow=frame.to_arrow().cast(expected)
    pq.write_table(arrow,path,compression='zstd',compression_level=3,row_group_size=65536,version='2.6')


def schema_validate_bundle(root,partial=False,mode='training'):
    """Validate schemas, file hashes, PKs, available FKs and cross-table invariants.

    Partial validation explicitly lists unresolved FKs; it is not release-ready.
    A release must combine its pinned package dependencies and pass full mode.
    """
    root=Path(root);spec=json.loads((HERE/'schema.json').read_text());manifest=json.loads((root/'manifest.json').read_text())
    if manifest.get('schema_version')!=spec['schema_version']:raise ValueError('Schema version mismatch')
    if manifest.get('schema_sha256')!=hashlib.sha256((HERE/'schema.json').read_bytes()).hexdigest():raise ValueError('Schema specification hash mismatch')
    if mode not in ('training','inference'):raise ValueError('Unknown access mode')
    frames={};unresolved=[]
    for table,descriptors in manifest['tables'].items():
        if table not in spec['tables']:raise ValueError('Unknown table: '+table)
        definition=spec['tables'][table]
        if mode=='inference' and definition['access']=='training_only':raise ValueError('Training-only table in inference bundle: '+table)
        parts=[]
        for descriptor in descriptors:
            path=(root/descriptor['path']).resolve()
            if not path.is_relative_to(root.resolve()):raise ValueError('Artifact escapes bundle')
            with path.open('rb') as handle:digest=hashlib.file_digest(handle,'sha256').hexdigest()
            if digest!=descriptor['sha256']:raise ValueError('File hash mismatch: '+table)
            actual=pq.read_schema(path);expected=schema_arrow(spec,table)
            if not actual.equals(expected,check_metadata=True):raise ValueError('Physical schema mismatch: '+table)
            parts.append(pl.read_parquet(path))
        if not parts:raise ValueError('A declared table needs at least one typed shard')
        frame=pl.concat(parts);frames[table]=frame
        for col in definition['columns']:
            values=frame[col['name']]
            if not col['nullable'] and values.null_count():raise ValueError('Required field is null: '+table+'.'+col['name'])
            if 'enum' in col and values.drop_nulls().filter(~values.drop_nulls().is_in(col['enum'])).len():
                raise ValueError('Invalid enum: '+table+'.'+col['name'])
            if col['type'] in ('float32','float64') and values.drop_nulls().is_finite().not_().any():
                raise ValueError('Nonfinite numeric value: '+table+'.'+col['name'])
            if col['type'].startswith('list<'):
                flat=values.drop_nulls().explode()
                # Empty lists explode to null: inspect nonempty list payloads only.
                flat=values.drop_nulls().filter(values.drop_nulls().list.len()>0).explode()
                if flat.null_count():raise ValueError('Null list element: '+table+'.'+col['name'])
                if col['type'] in ('list<float32>','list<float64>') and flat.is_finite().not_().any():
                    raise ValueError('Nonfinite list value: '+table+'.'+col['name'])
        pk=definition['primary_key']
        if frame.select(pk).unique().height!=frame.height:raise ValueError('Duplicate primary key: '+table)
    for table,frame in frames.items():
        for fk in spec['tables'][table]['foreign_keys']:
            if fk['table'] not in frames:
                unresolved.append(table+'->'+fk['table']);continue
            child=frame.select(fk['columns'])
            any_null=pl.any_horizontal(pl.all().is_null());all_null=pl.all_horizontal(pl.all().is_null())
            if child.filter(any_null & ~all_null).height:raise ValueError('Partly null composite foreign key: '+table)
            child=child.filter(~all_null)
            target=frames[fk['table']].select(fk['target_columns']).unique()
            target.columns=fk['columns']
            if child.join(target,on=fk['columns'],how='anti').height:raise ValueError('Foreign key mismatch: '+table+'->'+fk['table'])
    if unresolved and not partial:raise ValueError('Missing package dependencies: '+','.join(sorted(set(unresolved))))
    if 'spectra_clean' in frames:
        d=frames['spectra_clean']
        if d.filter((pl.col('mzs').list.len()!=pl.col('intensities').list.len()) | (pl.col('mzs').list.len()!=pl.col('peak_count')) | (pl.col('precursor_mz')<=0)).height:
            raise ValueError('Spectrum peak length/count or precursor invalid')
        if d['mzs'].explode().drop_nulls().le(0).any() or d['intensities'].explode().drop_nulls().lt(0).any():raise ValueError('Invalid spectrum peak')
    if 'fingerprints_sparse' in frames:
        for r in frames['fingerprints_sparse'].iter_rows(named=True):
            if len(r['packed_bits'])*8!=r['bit_count'] or sum(v.bit_count() for v in r['packed_bits'])!=r['on_bit_count']:
                raise ValueError('Fingerprint dimensions/popcount mismatch')
    if 'split_membership' in frames:
        # PK enforces one role/fold assignment per identity alias group and split.
        if frames['split_membership'].filter(pl.col('role').is_in(['execution_only_test','hidden_test']) & pl.col('fold_id').is_not_null()).height:
            raise ValueError('Test query assigned training/CV fold')
    if {'query_labels','query_registry'}<=frames.keys():
        joined=frames['query_labels'].join(frames['query_registry'].select('query_id','partition'),on='query_id')
        if joined.filter(pl.col('partition')!='train').height:raise ValueError('Test labels in training bundle')
    for name in ('ultrams_embeddings','dreamms_embeddings'):
        if name not in frames:continue
        d=frames[name]
        if d.filter((pl.col('embedding_status')=='ok') & (pl.col('array_artifact_id').is_null()|pl.col('array_row_index').is_null())).height:
            raise ValueError('Valid embedding without explicit array mapping')
        if d.filter((pl.col('embedding_status')!='ok') & pl.col('array_row_index').is_not_null()).height:
            raise ValueError('Invalid embedding treated as an array feature')
        if 'model_registry' in frames:
            joined=d.join(frames['model_registry'].select('model_id','output_dimension'),on='model_id')
            if joined.filter(pl.col('embedding_dimension')!=pl.col('output_dimension')).height:raise ValueError('Embedding/model dimension mismatch')
    return {'passed':True,'release_ready':not unresolved,'schema_version':spec['schema_version'],
            'tables':{name:frame.height for name,frame in frames.items()},'unresolved_dependencies':sorted(set(unresolved)),
            'scope':'physical contract/PK/FK/selected invariants; no chemical identity or model quality certification'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('bundle');p.add_argument('--partial',action='store_true');p.add_argument('--mode',choices=['training','inference'],default='training')
    a=p.parse_args();print(json.dumps(schema_validate_bundle(a.bundle,a.partial,a.mode),indent=2))
