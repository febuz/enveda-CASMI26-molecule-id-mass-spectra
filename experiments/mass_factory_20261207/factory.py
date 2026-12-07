"""Bounded, stereo-preserving structure factory and label-free inverse mass join.

Run data preparation remotely. No claim of thermodynamic stability or forward
MS/MS predictions is made by this CPU descriptor worker.
"""
import argparse
import bisect
import fcntl
import hashlib
import json
import math
import os
import platform
import sys
import time
from pathlib import Path

import polars as pl
from rdkit import Chem, DataStructs, rdBase
from rdkit.Chem import Crippen, Descriptors, Lipinski, rdFingerprintGenerator, rdMolDescriptors

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'v30_rich_restart_20261207'))
from identities import identities

PANEL_COLUMNS = ['source_row_id', 'source_smiles', 'mass_band', 'has_stereo_token']
DESCRIPTOR_SCHEMA = {
    'source_row_id':pl.UInt64,'source_smiles':pl.String,'mass_band':pl.Int32,'has_stereo_token':pl.Boolean,
    'isomeric_smiles':pl.String,'representation_key':pl.String,'structure_key':pl.String,'metric_key':pl.String,
    'exact_mass':pl.Float64,'formula':pl.String,'formal_charge':pl.Int32,'isotopic_atoms':pl.Int32,
    'assigned_atom_centres':pl.Int32,'unassigned_atom_centres':pl.Int32,'stereo_bond_count':pl.Int32,
    'bond_stereo_annotations':pl.List(pl.String),'rdkit':pl.String,'status':pl.String,'error':pl.String,
    'heavy_atoms':pl.Int32,'components':pl.Int32,'rings':pl.Int32,'rotatable_bonds':pl.Int32,
    'tpsa':pl.Float64,'logp':pl.Float64,'morgan4096':pl.Binary,'morgan4096_chiral':pl.Binary}
ADDUCTS = {'[M+H]+': (1, 1.007276466621), '[M-H]-': (1, -1.007276466621),
           '[M+K]+': (1, 38.9631579064),
           '[M+Na]+': (1, 22.989218), '[M+NH4]+': (1, 18.033823),
           '[M+2H]2+': (2, 2.014552933242), '[M-2H]2-': (2, -2.014552933242),
           '[M-H2O+H]+': (1, -17.003288217409),
           '[M-2H2O+H]+': (1, -35.013852901439),
           '[M-H2O-H]-': (1, -19.017841150651)}


def factory_digest(path):
    with Path(path).open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def factory_atomic_json(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    os.replace(temp, path)


def factory_select_panel(source, out, n=10000, seed=20261207, min_mass=100., max_mass=1200.):
    """Reproducible, approximately balanced mass/stereo strata, bounded pilot.

    Strata use source mass and stereo tokens ONLY for sampling; exact chemistry
    is recomputed below. Source row IDs are local to the source file hash.
    """
    if not 1 <= n <= 100000 or not 0 < min_mass <= max_mass:
        raise ValueError('Pilot limit 1..100000 and positive ordered mass bounds required')
    out = Path(out)
    if out.exists() or out.with_suffix('.manifest.json').exists():
        raise FileExistsError('Frozen panel already exists')
    start = time.monotonic()
    source_hash = factory_digest(source)
    frame = (pl.scan_parquet(source).with_row_index('source_row_id')
             .select('source_row_id', pl.col('smiles').alias('source_smiles'), 'mass')
             .filter(pl.col('mass').is_between(min_mass, max_mass) & pl.col('source_smiles').is_not_null())
             .with_columns((pl.col('mass')/100).floor().cast(pl.Int32).alias('mass_band'),
                           pl.col('source_smiles').str.contains(r'[@/\\]').alias('has_stereo_token'))
             .with_columns(pl.col('source_smiles').hash(seed=seed).alias('_sample_hash'))
             .sort(['_sample_hash','source_row_id']).collect())
    if frame.is_empty():
        raise ValueError('No eligible source rows')
    strata = frame.select('mass_band', 'has_stereo_token').unique().height
    balanced = frame.group_by('mass_band','has_stereo_token',maintain_order=True).head(max(1,n//strata))
    rest = frame.join(balanced.select('source_row_id'),on='source_row_id',how='anti')
    panel = pl.concat([balanced.select(frame.columns),rest.select(frame.columns)]).head(n).sort('source_row_id').select(PANEL_COLUMNS)
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = out.with_suffix('.tmp.parquet'); panel.write_parquet(temp); os.replace(temp,out)
    report = {'source_sha256':source_hash, 'source_name':Path(source).name,
              'source_row_id_scope':'source_sha256 plus local row ordinal; not an upstream record ID',
              'rows':panel.height,'eligible_rows':frame.height,'seed':seed,
              'mass_bounds':[min_mass,max_mass], 'panel_sha256':factory_digest(out),
              'strata':panel.group_by('mass_band','has_stereo_token').len().sort('mass_band','has_stereo_token').to_dicts(),
              'selection_seconds':time.monotonic()-start}
    factory_atomic_json(out.with_suffix('.manifest.json'),report)
    return report


def factory_describe(row, include_metric=False):
    """Preserve full identity and packed chiral/nonchiral FP; no stability label."""
    record = {'source_row_id':row['source_row_id'],'source_smiles':row['source_smiles'],
              'mass_band':row['mass_band'],'has_stereo_token':row['has_stereo_token']}
    try:
        if include_metric:
            record.update(identities(row['source_smiles']))
        else:
            mol=Chem.MolFromSmiles(row['source_smiles'])
            if mol is None or not mol.GetNumHeavyAtoms():raise ValueError('Invalid source molecule')
            exact=Chem.MolToSmiles(mol,canonical=True,isomericSmiles=True)
            key=Chem.MolToInchiKey(Chem.Mol(mol),options='-W5')
            if len(key)!=27:raise ValueError('Unresolved full InChI identity')
            centres=Chem.FindMolChiralCenters(Chem.Mol(mol),includeUnassigned=True,useLegacyImplementation=False)
            stereo_types=(Chem.BondStereo.STEREOE,Chem.BondStereo.STEREOZ,Chem.BondStereo.STEREOCIS,Chem.BondStereo.STEREOTRANS)
            record.update(isomeric_smiles=exact,representation_key=hashlib.sha256(exact.encode()).hexdigest(),
                          structure_key=key,metric_key=None,exact_mass=rdMolDescriptors.CalcExactMolWt(mol),
                          formula=rdMolDescriptors.CalcMolFormula(mol),formal_charge=Chem.GetFormalCharge(mol),
                          isotopic_atoms=sum(a.GetIsotope()!=0 for a in mol.GetAtoms()),
                          assigned_atom_centres=sum(label!='?' for _,label in centres),
                          unassigned_atom_centres=sum(label=='?' for _,label in centres),
                          stereo_bond_count=sum(b.GetStereo() in stereo_types for b in mol.GetBonds()),
                          bond_stereo_annotations=[str(b.GetStereo()) for b in mol.GetBonds() if b.GetStereo()!=Chem.BondStereo.STEREONONE],
                          rdkit=rdBase.rdkitVersion)
        mol = Chem.MolFromSmiles(record['isomeric_smiles'])
        record.update(status='ok',error=None,heavy_atoms=mol.GetNumHeavyAtoms(),
                      components=len(Chem.GetMolFrags(mol)),rings=mol.GetRingInfo().NumRings(),
                      rotatable_bonds=Lipinski.NumRotatableBonds(mol),tpsa=Descriptors.TPSA(mol),
                      logp=Crippen.MolLogP(mol))
        for chiral, name in ((False,'morgan4096'),(True,'morgan4096_chiral')):
            fp=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=4096,includeChirality=chiral).GetFingerprint(mol)
            record[name]=bytes(DataStructs.BitVectToBinaryText(fp))
    except Exception as exc:
        record.update(status='failed',error=type(exc).__name__+': '+str(exc)[:300])
    return record


def factory_run_shards(panel, out, workers=1, worker_id=0, shard_size=250, include_metric=False):
    """Disjoint workers, immutable binding, per-shard checksums and safe resume."""
    if rdBase.rdkitVersion != '2026.03.3':
        raise RuntimeError('RDKit 2026.03.3 required')
    if not 1 <= workers <= 64 or not 0 <= worker_id < workers or not 1 <= shard_size <= 10000:
        raise ValueError('Invalid worker partition or shard size')
    start = time.monotonic()
    panel = Path(panel)
    selection = json.loads(panel.with_suffix('.manifest.json').read_text())
    if factory_digest(panel) != selection['panel_sha256']:
        raise ValueError('Panel hash mismatch')
    frame = pl.read_parquet(panel)
    if frame.columns != PANEL_COLUMNS or frame.height != selection['rows'] or not 1 <= frame.height <= 100000:
        raise ValueError('Invalid frozen panel schema/count')
    frame = frame.with_row_index('_position').filter(pl.col('_position') % workers == worker_id).drop('_position')
    out = Path(out)/f'worker-{worker_id:02d}-of-{workers:02d}'
    out.mkdir(parents=True,exist_ok=True)
    with (out/'worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        config={'panel_sha256':selection['panel_sha256'],'source_sha256':selection['source_sha256'],
                'worker_sha256':factory_digest(__file__),'identity_sha256':factory_digest(Path(identities.__code__.co_filename)),
                'workers':workers,'worker_id':worker_id,'shard_size':shard_size,'rdkit':rdBase.rdkitVersion,
                'metric_mode':'computed' if include_metric else 'deferred_to_evaluation_or_final_export',
                'polars':pl.__version__,'fingerprint_format':'RDKit BitVectToBinaryText, Morgan radius2 4096bits'}
        bind=out/'binding.json'
        if bind.exists() and json.loads(bind.read_text()) != config:
            raise ValueError('Resume configuration/source/code mismatch')
        factory_atomic_json(bind,config)
        receipts=[]; reused=0; new_rows=0
        for i,chunk in enumerate(frame.iter_slices(shard_size)):
            dest=out/f'structures-{i:05d}.parquet'; receipt=dest.with_suffix('.receipt.json')
            if receipt.exists():
                rec=json.loads(receipt.read_text())
                if not dest.exists() or factory_digest(dest)!=rec['sha256'] or rec['input_row_ids']!=chunk['source_row_id'].to_list():
                    raise ValueError('Corrupt completed shard')
                receipts.append(rec); reused+=1; continue
            t=time.monotonic()
            records=[factory_describe(row,include_metric=include_metric) for row in chunk.iter_rows(named=True)]
            computed=time.monotonic()-t; t=time.monotonic()
            table=pl.from_dicts(records,schema=DESCRIPTOR_SCHEMA)
            temp=dest.with_suffix('.tmp.parquet');table.write_parquet(temp);os.replace(temp,dest)
            rec={'file':dest.name,'sha256':factory_digest(dest),'rows':chunk.height,
                 'input_row_ids':chunk['source_row_id'].to_list(),
                 'failed':sum(r['status']!='ok' for r in records),'descriptor_seconds':computed,
                 'write_hash_seconds':time.monotonic()-t,'bytes':dest.stat().st_size}
            factory_atomic_json(receipt,rec);receipts.append(rec);new_rows+=chunk.height
        elapsed=time.monotonic()-start
        report={'binding':config,'rows':sum(r['rows'] for r in receipts),
                'failed':sum(r['failed'] for r in receipts),'shards':len(receipts),'reused_shards':reused,
                'new_rows':new_rows,'invocation_seconds':elapsed,'new_structures_per_second':new_rows/elapsed,
                'descriptor_seconds':sum(r['descriptor_seconds'] for r in receipts),
                'write_hash_seconds':sum(r['write_hash_seconds'] for r in receipts),
                'payload_bytes':sum(r['bytes'] for r in receipts),'forward_spectra':0,
                'forward_status':'not_generated','stability_status':'not_measured',
                'hardware':{'platform':platform.platform(),'cpu_count':os.cpu_count(),
                            'affinity':sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None},
                'pandas_imported':'pandas' in sys.modules}
        factory_atomic_json(out/'report.json',report)
        print(json.dumps({k:v for k,v in report.items() if k not in ('binding','hardware')}),flush=True)
        return report


def factory_match_queries(structures, queries, ppm=10.):
    """Inference join only: query ID, observed precursor/adduct and optional formula.

    Enumerate ambiguous adducts as separate hypotheses, no unknown-adduct fallback.
    No query structure keys, scores or truth labels are accepted by this interface.
    """
    allowed={'query_id','precursor_mz','adduct','formula'}
    if set(queries.columns)-allowed or not {'query_id','precursor_mz','adduct'} <= set(queries.columns):
        raise ValueError('Query fields outside the label-free allowlist')
    if not math.isfinite(ppm) or not 0 < ppm <= 100:
        raise ValueError('ppm must be finite in (0,100]')
    pool=structures.filter(pl.col('status')=='ok').sort('exact_mass')
    masses=pool['exact_mass'].to_list(); result=[]
    for query in queries.iter_rows(named=True):
        mz=query['precursor_mz']; adduct=query['adduct']
        if adduct not in ADDUCTS or mz is None or not math.isfinite(mz) or mz<=0 or not query['query_id']:
            raise ValueError('Explicit supported adduct, query ID and positive precursor required')
        charge,delta=ADDUCTS[adduct]; target=mz*charge-delta
        if target<=0:raise ValueError('Nonpositive inferred mass')
        # Tolerance is defined on the observed precursor m/z, in daltons times charge.
        tolerance=mz*charge*ppm/1e6
        lo=bisect.bisect_left(masses,target-tolerance);hi=bisect.bisect_right(masses,target+tolerance)
        for record in pool.slice(lo,hi-lo).iter_rows(named=True):
            if query.get('formula') and record['formula']!=query['formula']:
                continue
            # Candidate adduct table currently defines neutral-parent hypotheses only.
            if record['formal_charge']!=0 or record['components']!=1:
                continue
            result.append({'query_id':query['query_id'],'adduct':adduct,'source_row_id':record['source_row_id'],
                           'representation_key':record['representation_key'],'isomeric_smiles':record['isomeric_smiles'],
                           'formula':record['formula'],'mass_error_ppm':(record['exact_mass']-target)/(mz*charge)*1e6})
    schema={'query_id':pl.String,'adduct':pl.String,'source_row_id':pl.UInt64,'representation_key':pl.String,
            'isomeric_smiles':pl.String,'formula':pl.String,'mass_error_ppm':pl.Float64}
    return pl.from_dicts(result,schema=schema) if result else pl.DataFrame(schema=schema)


def factory_main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    select=sub.add_parser('select');select.add_argument('--source',required=True);select.add_argument('--out',required=True)
    select.add_argument('--n',type=int,default=10000)
    worker=sub.add_parser('worker');worker.add_argument('--panel',required=True);worker.add_argument('--out',required=True)
    worker.add_argument('--workers',type=int,default=1);worker.add_argument('--worker-id',type=int,default=0)
    worker.add_argument('--shard-size',type=int,default=250)
    worker.add_argument('--compute-metric',action='store_true',help='Opt-in expensive official metric; default defers it')
    join=sub.add_parser('match');join.add_argument('--structures',required=True);join.add_argument('--queries',required=True)
    join.add_argument('--out',required=True);join.add_argument('--ppm',type=float,default=10.)
    args=parser.parse_args()
    if args.command=='select':
        print(json.dumps(factory_select_panel(args.source,args.out,args.n)))
    elif args.command=='worker':
        factory_run_shards(args.panel,args.out,args.workers,args.worker_id,args.shard_size,args.compute_metric)
    else:
        output=Path(args.out)
        if output.exists():raise FileExistsError('Existing candidate join output')
        frame=factory_match_queries(pl.read_parquet(args.structures),pl.read_parquet(args.queries),args.ppm)
        output.parent.mkdir(parents=True,exist_ok=True);frame.write_parquet(output)
        print(json.dumps({'candidate_rows':frame.height,'output_sha256':factory_digest(output)}))


if __name__=='__main__':
    factory_main()
