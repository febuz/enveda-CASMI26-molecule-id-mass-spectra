"""Read-only exact-version completion watcher; never submits or restarts models."""
import datetime,hashlib,json,os,sys,time
from pathlib import Path
sys.modules.setdefault('pandas',None)
from kaggle.api.kaggle_api_extended import KaggleApi
import polars as pl
from measure import compare,digest

ROOT=Path(__file__).resolve().parent
KERNEL='develuse/casmi26-v39ac-v39s-dualret-ums-atlas/2'
REFERENCE=Path('/media/knight2/claude-data/knight1/arm_deploy_20261206/v39aa_v2_out/e5_dump.parquet')
REFERENCE_SHA='1cb76e5c1f6e149594ed3d38db6b5807f0c2ad6deecbd509347e7f2b8f6556b0'


def main():
    assert not str(ROOT).startswith('/Users/')
    started=time.monotonic();deadline=started+9*3600;api=KaggleApi()
    def state(status,**details):
        data={'status':status,'pid':os.getpid(),'kernel_version':KERNEL,
          'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'seconds':time.monotonic()-started,
          'gpu_used':False,'api_submit_calls':0,'source_sha256':digest(__file__),**details}
        p=ROOT/'watch_status.tmp';p.write_text(json.dumps(data,indent=2)+'\n');p.replace(ROOT/'watch_status.json')
        print(json.dumps(data),flush=True)
    try:
        api.authenticate();assert digest(REFERENCE)==REFERENCE_SHA
        errors=0
        while time.monotonic()<deadline:
            try:
                status=str(api.kernels_status(KERNEL).status).split('.')[-1].upper();errors=0
            except Exception as error:
                errors+=1;state('STATUS_READ_RETRY',error=type(error).__name__,attempt=errors)
                if errors>=5:raise
                time.sleep(60);continue
            if status=='COMPLETE':break
            if status in ('ERROR','CANCELLED','CANCELED'):raise RuntimeError('kernel ended '+status)
            state('WAITING_FOR_EXACT_KERNEL',kernel_status=status)
            time.sleep(60)
        else:raise TimeoutError('completion wait limit reached')
        state('DOWNLOADING_EXACT_OUTPUT')
        output=ROOT/'runtime_v2';output.mkdir(exist_ok=True)
        files,next_page=api.kernels_output(KERNEL,str(output),force=True,quiet=True)
        if next_page:raise ValueError('incomplete paginated kernel output')
        dumps=list(output.rglob('e5_dump.parquet'));assert len(dumps)==1,'missing or ambiguous parent dump'
        state('MEASURING_PARENT_FRAME_EQUIVALENCE',candidate_dump_sha256=digest(dumps[0]))
        r=compare(pl.read_parquet(REFERENCE),pl.read_parquet(dumps[0]))
        r.update(reference_sha256=REFERENCE_SHA,candidate_sha256=digest(dumps[0]),kernel_version=KERNEL,
            reference_scope='V39aa2 native V39s dump before E1S; implementation comparison only',
            source_sha256=digest(Path(__file__).with_name('measure.py')),gpu_used=False)
        (ROOT/'measured_parent_report.json').write_text(json.dumps(r,indent=2)+'\n')
        state('PARENT_MEASUREMENT_COMPLETE_NOT_RELEASE_GO',measurement_status=r['status'],
              evidence_sha256=digest(ROOT/'measured_parent_report.json'),quality_measured=False,
              pending='Consumed-input binding and honest decision classification still need independent review')
    except Exception as error:
        state('STOPPED_ERROR',error=type(error).__name__+':'+str(error)[:250]);raise


if __name__=='__main__':main()
