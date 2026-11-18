"""Bounded API-only collection of the declared v3 CPU experiment, no model tests."""
from pathlib import Path
import csv,datetime,fcntl,hashlib,json,os,subprocess,sys,time
from kaggle.api.kaggle_api_extended import KaggleApi
ROOT=Path(__file__).parent
OUT=ROOT/'reports/progress_20261118/entropy_fidelity_v3'
REF='develuse/casmi26-entropy-fidelity-comparison'
LOCK=(ROOT/'.entropy_collection.lock').open('a+')
try:fcntl.flock(LOCK,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('A collector already holds this task lock.')
api=KaggleApi();api.authenticate();started=time.monotonic()
while True:
    s=api.kernels_status(REF);status=getattr(s.status,'name',str(s.status))
    receipt={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':status,'kernel_version':3}
    (OUT/'status.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt),flush=True)
    if status=='COMPLETE':
        api.kernels_output(REF+'/3',path=str(OUT),file_pattern=r'(^|/)(entropy_probe_report.json|entropy_per_identity.csv|predeclared_entropy_plan.json|runtime_manifest.json|source_manifest.json)$',quiet=True)
        reports=list(OUT.rglob('entropy_probe_report.json'));assert len(reports)==1
        report=json.loads(reports[0].read_text())
        assert report['baseline_parity'] and report['stream_reader_fixtures_passed']
        assert report['cosine_fidelity_rank_lists_identical_for_all_queries_and_noise']
        assert not report['pandas_imported'] and not report['hidden_or_fresh_confirmation_accessed']
        rows=list(csv.DictReader(next(OUT.rglob('entropy_per_identity.csv')).open()))
        assert len(rows)==128 and len({r['metric_key'] for r in rows})==128
        for method,values in report['metrics'].items():
            assert abs(sum(float(row['clean_'+method+'_rr']) for row in rows)/128-values['mrr25'])<1e-12
        manifest=json.loads(next(OUT.rglob('source_manifest.json')).read_text())
        for name in ['entropy_fidelity_probe.py','json_stream.py']:
            assert manifest[name]==hashlib.sha256((ROOT/'experiments/campaign_20261118'/name).read_bytes()).hexdigest()
        doc=ROOT/'docs/QUANTUM_AND_MS_PRIORITIES_2026-11-18.rst'
        text=doc.read_text().split('\nRemote entropy result (v3)\n')[0]
        lines=['','Remote entropy result (v3)','--------------------------','',
            'Completed remote CPU experiment; local work here is receipt readback only.',
            'The original cosine baseline and all identical-fidelity ranks passed.',
            'Known-library retrieval on 128 reused identities; not independent CASMI accuracy.','']
        for name,v in report['metrics'].items():
            lines.append(f"* {name}: MRR@25 {v['mrr25']:.10f}; top-1 {v['top1']:.10f}; delta versus cosine {v['mrr_delta_vs_cosine']:+.10f}; paired 95% CI {v['paired_identity_delta_ci95']}.")
        lines += ['',f"Worker runtime {report['seconds']:.3f} s; {report['reference_spectra']} eligible measured reference spectra.",
            'All three fixed noise conditions are retained in the JSON and per-identity CSV.',
            'No branch is automatically promoted; no quantum advantage or official gain is claimed.','']
        doc.write_text(text+'\n'.join(lines))
        break
    if status=='ERROR':
        (OUT/'failure.log').write_text(str(api.kernels_logs(REF+'/3'))[-250000:])
        print('Failure preserved; no automatic retry or promotion.',flush=True);break
    if time.monotonic()-started>1800:
        print('Bounded collection window ended; last remote status retained.',flush=True);break
    time.sleep(30)
subprocess.run([sys.executable,str(ROOT/'record_quantum_research_20261118.py')],cwd=ROOT,check=True)
subprocess.run([sys.executable,str(ROOT/'publish_github.py')],cwd=ROOT,check=True)
