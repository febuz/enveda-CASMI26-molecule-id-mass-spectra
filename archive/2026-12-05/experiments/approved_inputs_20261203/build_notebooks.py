"""Build private functional and integrated inference notebooks, never submit."""
from pathlib import Path
import argparse, ast, hashlib, json
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]


def cell(source,kind='code'):
    if kind=='code':
        ast.parse(source)
    row={'cell_type':kind,'metadata':{},'source':source.splitlines(True),'id':hashlib.sha256(source.encode()).hexdigest()[:12]}
    if kind=='code':row.update(outputs=[],execution_count=None)
    return row


def build(mode):
    report=ROOT/'reports/approved_inputs_20261203'
    profile=json.loads((BASE/'profile.json').read_text())
    assets=profile['inference_sources']
    slug='casmi26-approved-input-functional-check' if mode=='smoke' else 'casmi26-approved-input-research-integration'
    setup="from pathlib import Path\nimport sys,os,subprocess,json,hashlib\nAPP=Path('/tmp/casmi_approved');APP.mkdir(exist_ok=True)\n"
    for p in [BASE/'runtime.py',BASE/'profile.json',*sorted((BASE/'vendor').rglob('*.py'))]:
        relative=p.relative_to(BASE);target=str(relative).removeprefix('vendor/')
        setup+=f"p=APP/{target!r};p.parent.mkdir(parents=True,exist_ok=True);p.write_text({p.read_text()!r})\n"
    setup+="I=Path('/kaggle/input');W=Path('/kaggle/working')\nwheels=list(I.rglob('rdkit-2026.3.3-cp'+str(sys.version_info.major)+str(sys.version_info.minor)+'-*.whl'));assert len(wheels)==1,wheels\n(W/'approved_wheel.json').write_text(json.dumps({'name':wheels[0].name,'sha256':hashlib.file_digest(wheels[0].open('rb'),'sha256').hexdigest()}))\nPIN=APP/'pinned'\nsubprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps','--target',str(PIN),str(wheels[0])],check=True)\nenv=dict(os.environ,PYTHONPATH=str(PIN)+os.pathsep+str(APP))\n"
    invoke="cmd=[sys.executable,str(APP/'runtime.py'),'--profile',str(APP/'profile.json'),'--out',str(W)]\n"
    if mode=='smoke':
        invoke+="cmd+=['--discovery-smoke']\n"
        cells=[cell('# Approved-source integration: functional self-match fixture\n\nNo quality estimate, no competition submission. NP panel is excluded from inference.','markdown'),cell(setup),cell(invoke+"subprocess.run(cmd,env=env,check=True,timeout=3600)\n")]
        meta={'kernel_sources':[],'dataset_sources':assets}
    else:
        lock=report/'functional/approved_loaded_inputs.json'
        assert lock.exists(),'Successful discovery and immutable file hashes required first'
        wheel=json.loads((report/'functional/approved_wheel.json').read_text())
        setup+=f"assert wheels[0].name=={wheel['name']!r} and hashlib.file_digest(wheels[0].open('rb'),'sha256').hexdigest()=={wheel['sha256']!r}, 'Pinned official wheel changed'\n"
        setup+=f"(APP/'source_lock.json').write_text({lock.read_text()!r})\n"
        src=report/'baseline';meta=json.loads((src/'kernel-metadata.json').read_text());nb=json.loads((src/meta['code_file']).read_text())
        cells=nb['cells'];old="OWN_ONLY=True\nif OWN_ONLY:\n    foreign=sorted({str(p) for p in INPUT.glob('*/*') if p.is_dir() and p.parent.name in ('datasets','notebooks','models') and p.name!='develuse'})\n    assert not POPF and not foreign, f'zero-trust violation: {POPF} {foreign}'"
        replacement="APPROVED_PROFILE="+repr(assets)+"\nforeign_refs={p.parent.name+'/'+p.name for p in INPUT.glob('datasets/*/*') if p.is_dir() and p.parent.name!='develuse'}\nassert foreign_refs<=set(APPROVED_PROFILE), 'Unapproved attached source: '+str(foreign_refs-set(APPROVED_PROFILE))\nassert not POPF, 'Unexpected popularity CSV'\n"
        count=0
        for c in cells:
            if c['cell_type']=='code':
                s=''.join(c['source']);count+=s.count(old);c['source']=s.replace(old,replacement).splitlines(True);c['outputs']=[];c['execution_count']=None
        assert count==1,'Baseline policy changed; review source rather than silently patch'
        cells.insert(0,cell('# Approved-source research fusion\n\nLive V39e/1 baseline followed by GNPS/MassBank retrieval, fold-safe FPNet and virtual candidate/prior/parent integration. Fixed research weights require OOF testing before release. Named-source profile replaces the prior own-only policy for this notebook only.','markdown'))
        invoke+="baseline=W/'submission_baseline.csv'\n(W/'submission.csv').replace(baseline)\ncmd+=['--lock',str(APP/'source_lock.json'),'--baseline',str(baseline),'--test',str(TEST)]\nsubprocess.run(cmd,env=env,check=True,timeout=7200)\n"
        cells.extend([cell(setup),cell(invoke)])
        meta['dataset_sources']=list(dict.fromkeys(meta['dataset_sources']+assets))
    meta.update(id='develuse/'+slug,title='CASMI26 approved input '+('functional check' if mode=='smoke' else 'research integration'),code_file='notebook.ipynb',language='python',kernel_type='notebook',is_private=True,enable_gpu=False,enable_internet=False,competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'])
    for k in ['id_no','docker_image','machine_shape']:
        meta.pop(k,None)
    target=BASE/mode;target.mkdir(exist_ok=True)
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':cells}
    (target/'notebook.ipynb').write_text(json.dumps(nb));(target/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
    print(target)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['smoke','integrated']);build(p.parse_args().mode)
