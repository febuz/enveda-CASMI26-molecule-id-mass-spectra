"""Remote artifact preparation only; no model/data restored to the laptop."""
from pathlib import Path
import ast,hashlib,json,subprocess,sys,time,zipfile
import requests

REV='e19ef82c9a6cb9dbac92bce23e914008f1aeb44e'

def digest(path):return hashlib.file_digest(path.open('rb'),'sha256').hexdigest()

def main():
    out=Path('/kaggle/working/fiora_artifacts');out.mkdir(exist_ok=True);start=time.monotonic()
    archive=Path('/tmp/fiora_upstream.zip');url='https://api.github.com/repos/BAMeScience/fiora/zipball/'+REV
    with requests.get(url,stream=True,timeout=90) as response:
        response.raise_for_status()
        with archive.open('wb') as target:
            size=0
            for chunk in response.iter_content(1024*1024):
                size+=len(chunk);assert size<400*1024**2;target.write(chunk)
    model_names=['fiora_OS_v1.0.0_params.json','fiora_OS_v1.0.0_state.pt']
    selected=[]
    with zipfile.ZipFile(archive) as upstream,zipfile.ZipFile(out/'fiora_source.zip','w',compression=zipfile.ZIP_DEFLATED) as source:
        prefix=upstream.namelist()[0].split('/')[0]+'/'
        for full in upstream.namelist():
            rel=full.removeprefix(prefix)
            if not rel or full.endswith('/'):continue
            if (rel.startswith('fiora/') and rel.endswith('.py')) or rel=='LICENSE' or rel in ['examples/example_input.csv','examples/expected_output.mgf']:
                content=upstream.read(full)
                if rel.endswith('.py'):ast.parse(content.decode())
                source.writestr(rel,content);selected.append(rel)
            if Path(rel).name in model_names:
                target=out/Path(rel).name;target.write_bytes(upstream.read(full))
    params=json.loads((out/model_names[0]).read_text());assert params['training_library']=='MSnLib v7'
    assert 'NIST' not in params.get('comment','').upper()
    wheels=out/'wheels';wheels.mkdir(exist_ok=True)
    subprocess.run([sys.executable,'-m','pip','download','--no-deps','--only-binary=:all:','--dest',str(wheels),
                    'torch-geometric==2.6.1','treelib==1.8.0','dill==0.4.0'],check=True,timeout=300)
    manifest={'status':'prepared_public_fiora_msnlib_artifacts','source_url':url,'source_revision':REV,'source_license':'MIT',
        'upstream_zip_sha256':digest(archive),'training_library':params['training_library'],'model_params':params,
        'model_forward_tested':False,'gpu_used':False,'pandas_used':False,'source_files':selected,
        'files':[{'file':str(p.relative_to(out)),'bytes':p.stat().st_size,'sha256':digest(p)} for p in sorted(out.rglob('*')) if p.is_file()],
        'seconds':time.monotonic()-start}
    (out/'fiora_artifact_manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({k:v for k,v in manifest.items() if k not in ['files','source_files','model_params']},indent=2),flush=True)

if __name__=='__main__':main()
