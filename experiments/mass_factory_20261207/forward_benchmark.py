"""Bounded FIORA CLI throughput benchmark; never launched by import/merge.

Each external CLI call includes model load, graph preparation and prediction.
It is a cold-call end-to-end measurement, not GPU-only kernel timing. Requires
an independently approved model checkpoint/source and a scheduled GPU slot.
"""
import argparse
import csv
import fcntl
import hashlib
import json
import math
import os
import subprocess
import time
from pathlib import Path
import polars as pl
from factory import factory_digest, factory_atomic_json


def fiora_parse_mgf(path):
    spectra={}; title=None; peaks=None
    for line in Path(path).read_text().splitlines():
        value=line.strip()
        if value=='BEGIN IONS':
            if peaks is not None:raise ValueError('Nested spectrum')
            peaks=[];title=None
        elif value.startswith('TITLE='):
            title=value.split('=',1)[1].strip()
        elif value=='END IONS':
            if peaks is None or not title or title in spectra:raise ValueError('Invalid/duplicate spectrum identity')
            spectra[title]=peaks;title=None;peaks=None
        elif peaks is not None and value and '=' not in value:
            parts=value.split()
            if len(parts)<2:raise ValueError('Malformed peak')
            mz,intensity=map(float,parts[:2])
            if not math.isfinite(mz) or not math.isfinite(intensity) or mz<=0 or intensity<0:
                raise ValueError('Invalid predicted peak')
            peaks.append((mz,intensity))
    if peaks is not None:raise ValueError('Truncated MGF')
    return spectra


def fiora_benchmark(structures,out,model_manifest,conditions,workers=1,worker_id=0,chunk_size=100,device='cuda',timeout=900):
    """Independent worker partitions; frozen model/code/input binding; full peaks."""
    if not 1<=workers<=4 or not 0<=worker_id<workers or not 1<=chunk_size<=1000 or not 1<=timeout<=3600:
        raise ValueError('Invalid bounded benchmark configuration')
    if device not in ('cuda','cpu'):raise ValueError('Explicit cpu/cuda device required')
    if not conditions or len(conditions)>6:raise ValueError('One to six explicit conditions required')
    for c in conditions:
        if set(c)!={'adduct','ce_ev'} or c['adduct'] not in ('[M+H]+','[M-H]-') or not math.isfinite(c['ce_ev']) or not 0<=c['ce_ev']<=100:
            raise ValueError('Supported adduct and CE in eV required; no NCE conversion')
    if len({json.dumps(c,sort_keys=True) for c in conditions})!=len(conditions):raise ValueError('Repeated condition')
    manifest=json.loads(Path(model_manifest).read_text())
    if not manifest.get('source_review_ref') or not manifest.get('licence'):
        raise ValueError('Model source review and licence required')
    for key in ('checkpoint','params','entrypoint'):
        if factory_digest(manifest[key])!=manifest[key+'_sha256']:raise ValueError('Model asset mismatch: '+key)
    expected_params=Path(manifest['checkpoint']).with_name(Path(manifest['checkpoint']).stem+'_params.json')
    if Path(manifest['params']).resolve()!=expected_params.resolve():
        raise ValueError('Parameters must be the file auto-loaded by the FIORA CLI')
    revision=subprocess.check_output(['git','-C',manifest['repo'],'rev-parse','HEAD'],text=True).strip()
    if revision!=manifest['revision']:raise ValueError('Model source revision mismatch')
    # Changed source in the model checkout cannot silently use the same revision.
    dirty=subprocess.check_output(['git','-C',manifest['repo'],'status','--porcelain','--untracked-files=no'],text=True)
    if dirty.strip():raise ValueError('Model source tree has tracked changes')
    paths=sorted(Path(p) for p in structures)
    if not paths:raise ValueError('No structure shards')
    frame=pl.concat([pl.read_parquet(p).filter(pl.col('status')=='ok')
                     .select('representation_key','isomeric_smiles','formal_charge','components') for p in paths])
    raw_rows=frame.height
    frame=frame.filter((pl.col('formal_charge')==0)&(pl.col('components')==1)).unique('representation_key').sort('representation_key')
    if not 1<=frame.height<=100000:raise ValueError('Bounded panel of 1..100000 representations required')
    frame=frame.with_row_index('_position').filter(pl.col('_position')%workers==worker_id).drop('_position')
    binding={'inputs':{str(p):factory_digest(p) for p in paths},'model_manifest_sha256':factory_digest(model_manifest),
             'worker_sha256':factory_digest(__file__),'factory_sha256':factory_digest(Path(__file__).with_name('factory.py')),
             'conditions':conditions,'workers':workers,'worker_id':worker_id,'chunk_size':chunk_size,
             'device':device,'timeout':timeout,'cuda_visible_devices':os.environ.get('CUDA_VISIBLE_DEVICES')}
    out=Path(out)/f'forward-{worker_id:02d}-of-{workers:02d}';out.mkdir(parents=True,exist_ok=True)
    with (out/'worker.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        bind=out/'binding.json'
        if bind.exists() and json.loads(bind.read_text())!=binding:raise ValueError('Forward resume binding mismatch')
        factory_atomic_json(bind,binding)
        receipts=[];reused=0;started=time.monotonic();new_requests=0
        for i,chunk in enumerate(frame.iter_slices(chunk_size)):
            stem=out/f'prediction-{i:05d}';receipt=stem.with_suffix('.receipt.json');dest=stem.with_suffix('.parquet')
            if receipt.exists():
                r=json.loads(receipt.read_text())
                if not dest.exists() or factory_digest(dest)!=r['sha256']:raise ValueError('Corrupt prediction shard')
                receipts.append(r);reused+=1;continue
            requests={}
            for record in chunk.iter_rows(named=True):
                for condition in conditions:
                    cid=hashlib.sha256(json.dumps(condition,sort_keys=True).encode()).hexdigest()[:16]
                    name=record['representation_key']+':'+cid
                    requests[name]={**record,**condition,'condition_id':cid}
            csv_path=stem.with_suffix('.csv');mgf=stem.with_suffix('.mgf');log=stem.with_suffix('.log')
            if mgf.exists():mgf.unlink()  # unreceipted output is never accepted from an earlier failed invocation
            with csv_path.open('w',newline='') as handle:
                writer=csv.writer(handle);writer.writerow(['Name','SMILES','Precursor_type','CE','Instrument_type'])
                for name,r in requests.items():writer.writerow([name,r['isomeric_smiles'],r['adduct'],r['ce_ev'],'HCD'])
            command=[manifest['entrypoint'],'--model',manifest['checkpoint'],'-i',str(csv_path),'-o',str(mgf),
                     '--dev',device,'--no-rt','--no-ccs']
            t=time.monotonic()
            with log.open('wb') as handle:
                subprocess.run(command,stdout=handle,stderr=subprocess.STDOUT,check=True,timeout=timeout,
                               env={**os.environ,'OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'1'})
            seconds=time.monotonic()-t;predictions=fiora_parse_mgf(mgf)
            if set(predictions)-requests.keys():raise ValueError('Prediction IDs outside requested set')
            rows=[]
            for name,r in requests.items():
                peaks=predictions.get(name)
                rows.append({'representation_key':r['representation_key'],'condition_id':r['condition_id'],
                             'adduct':r['adduct'],'ce_ev':r['ce_ev'],'instrument_assumption':'HCD',
                             'mz':[p[0] for p in peaks] if peaks is not None else [],
                             'intensity':[p[1] for p in peaks] if peaks is not None else [],
                             'status':'ok' if peaks else 'empty' if peaks is not None else 'missing'})
            table=pl.from_dicts(rows,schema={'representation_key':pl.String,'condition_id':pl.String,'adduct':pl.String,
                'ce_ev':pl.Float64,'instrument_assumption':pl.String,'mz':pl.List(pl.Float64),'intensity':pl.List(pl.Float64),'status':pl.String})
            tmp=dest.with_suffix('.tmp.parquet');table.write_parquet(tmp);os.replace(tmp,dest)
            r={'file':dest.name,'sha256':factory_digest(dest),'rows':len(rows),'structures':chunk.height,
               'ok_spectra':sum(x['status']=='ok' for x in rows),'missing_or_empty':sum(x['status']!='ok' for x in rows),
               'cli_seconds':seconds,'input_csv_sha256':factory_digest(csv_path),'mgf_sha256':factory_digest(mgf),
               'bytes':dest.stat().st_size}
            factory_atomic_json(receipt,r);receipts.append(r);new_requests+=len(rows)
        elapsed=time.monotonic()-started;cli_seconds=sum(r['cli_seconds'] for r in receipts)
        report={'device':device,'raw_structure_rows':raw_rows,'unique_neutral_structures_this_worker':frame.height,
                'requested_spectra':sum(r['rows'] for r in receipts),'ok_spectra':sum(r['ok_spectra'] for r in receipts),
                'missing_or_empty':sum(r['missing_or_empty'] for r in receipts),'cli_seconds_total':cli_seconds,
                'cold_cli_requested_spectra_per_second':sum(r['rows'] for r in receipts)/cli_seconds if cli_seconds else None,
                'invocation_seconds':elapsed,'new_requests':new_requests,'new_requested_spectra_per_second':new_requests/elapsed,
                'reused_shards':reused,'payload_bytes':sum(r['bytes'] for r in receipts),
                'timing_scope':'cold CLI calls including model load + graph preparation + prediction; not GPU-only timing',
                'stability_status':'not_measured','binding':binding}
        factory_atomic_json(out/'report.json',report);print(json.dumps(report),flush=True);return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--structures',nargs='+',required=True);parser.add_argument('--out',required=True)
    parser.add_argument('--model-manifest',required=True);parser.add_argument('--conditions',required=True)
    parser.add_argument('--workers',type=int,default=1);parser.add_argument('--worker-id',type=int,default=0)
    parser.add_argument('--chunk-size',type=int,default=100);parser.add_argument('--device',choices=['cpu','cuda'],default='cuda')
    args=parser.parse_args()
    fiora_benchmark(args.structures,args.out,args.model_manifest,json.loads(Path(args.conditions).read_text()),
                    args.workers,args.worker_id,args.chunk_size,args.device)
