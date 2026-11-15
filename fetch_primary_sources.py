"""Archive primary source metadata/code for review; never execute third-party cells."""
from pathlib import Path
import base64, hashlib, json, subprocess, datetime

ROOT = Path(__file__).parent
OUT = ROOT / 'reports/research'
OUT.mkdir(parents=True, exist_ok=True)
REPOS = {
 'pluskal-lab/MassSpecGym': ['notebooks/demo.ipynb', 'notebooks/evaluation.ipynb',
     'notebooks/dataset_analysis/analyze_leakage.ipynb',
     'notebooks/massspecgym_in_the_wild/massspecgym_v1.5_validation.ipynb'],
 'boschresearch/BCAI_kaggle_CHAMPS': [],
 'voanhkha/champs_kaggle_molecular_challenge_2019': [],
 'pluskal-lab/DreaMS': [], 'coleygroup/ms-pred': [], 'OpenDFM/MS-BART': [],
}

def api(path):
 return json.loads(subprocess.check_output(['gh','api',path], text=True))

def main():
 records=[]
 for repo, requested in REPOS.items():
  try:
   info=api('repos/'+repo); sha=api('repos/'+repo+'/commits/'+info['default_branch'])['sha']
   tree=api(f'repos/{repo}/git/trees/{sha}?recursive=1')['tree']
   paths={x['path'] for x in tree if x['type']=='blob'}
   files=requested+[p for p in ('README.md','README.rst','LICENSE','LICENSE.txt','LICENSE.md') if p in paths]
   if not requested:
    notebooks=sorted(p for p in paths if p.endswith('.ipynb') and not '.ipynb_checkpoints' in p)
    files+=notebooks[:2]
   entry={'repo':repo,'url':info['html_url'],'commit':sha,'license':(info.get('license') or {}).get('spdx_id'),
          'notebook_paths':sorted(p for p in paths if p.endswith('.ipynb')),'reviewed_files':[]}
   for path in files:
    if path not in paths:continue
    raw=base64.b64decode(api(f'repos/{repo}/contents/{path}?ref={sha}')['content'])
    target=OUT/'source_snapshots'/repo.replace('/','__')/path
    target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(raw)
    item={'path':path,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'url':f'https://github.com/{repo}/blob/{sha}/{path}'}
    if path.endswith('.ipynb'):
     notebook=json.loads(raw); cells=notebook.get('cells',[])
     code='\n'.join(''.join(c.get('source',[])) for c in cells if c.get('cell_type')=='code')
     item.update(code_cells=sum(c.get('cell_type')=='code' for c in cells),
                 code_lines=len(code.splitlines()),executed_by_us=False,
                 imports=[s.strip() for s in code.splitlines() if s.startswith(('import ','from '))][:35])
    entry['reviewed_files'].append(item)
   records.append(entry);print(json.dumps({'repo':repo,'files':len(entry['reviewed_files']),'license':entry['license']}),flush=True)
  except Exception as exc:
   records.append({'repo':repo,'error':str(exc)});print(repo,type(exc).__name__,flush=True)
 (OUT/'primary_source_manifest.json').write_text(json.dumps({'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
     'policy':'Review only; no third-party notebook execution. License and checkpoint lineage are separate gates.',
     'sources':records},indent=2))

if __name__=='__main__':main()
