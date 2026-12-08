"""Own final-list modification over a frozen attributed Track B reproduction."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABEL = 'TB-Codex-MassGuard'
SLUG = 'casmi26-tb-codex-massguard'
BASE_SHA = '3167f916d74473db96de9d9b3de0f0fdf02b8189fd763e2743f9293b807962ea'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source(cell):
    return ''.join(cell['source']) if isinstance(cell['source'], list) else cell['source']


def build():
    base = ROOT/'base'; assert digest(base/'notebook.ipynb') == BASE_SHA
    nb = json.loads((base/'notebook.ipynb').read_text())
    bm = json.loads((base/'build_manifest.json').read_text())
    original = {x['id']:x['sha256'] for x in bm['external_code_cells']}
    for c in nb['cells']:
        if c.get('id') in original:
            assert hashlib.sha256(source(c).encode()).hexdigest() == original[c['id']]
    audit = source(nb['cells'][-1]); assert audit.count('TB-base-kozykappa-repro') == 1
    nb['cells'][-1]['source'] = audit.replace('TB-base-kozykappa-repro', LABEL)
    code = (ROOT/'mass_guard.py').read_text()
    cell = {'cell_type':'code', 'id':'tb-codex-massguard', 'metadata':{},'execution_count':None,'outputs':[],
            'source':"from pathlib import Path\n"+
                     "Path('/kaggle/working/codex_mass_guard.py').write_text("+repr(code)+")\n"+
                     "import sys\nsys.path.insert(0, '/kaggle/working')\n"+
                     "import codex_mass_guard\ncodex_mass_guard.run()\n"}
    nb['cells'].insert(len(nb['cells'])-2,cell)
    out = ROOT/'kaggle'/SLUG; out.mkdir(parents=True,exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb,indent=1,ensure_ascii=False)+'\n')
    meta = json.loads((base/'kernel-metadata.json').read_text())
    meta.update(id='develuse/'+SLUG,title='CASMI26 TB Codex MassGuard')
    (out/'kernel-metadata.json').write_text(json.dumps(meta,indent=2)+'\n')
    (out/'source_registry.json').write_bytes((base/'source_registry.json').read_bytes())
    ext, own = [], []
    for i,c in enumerate(nb['cells']):
        if c['cell_type'] != 'code':continue
        entry = {'index':i,'id':c['id'],'sha256':hashlib.sha256(source(c).encode()).hexdigest()}
        if c['id'] in original:
            assert entry['sha256'] == original[c['id']];ext.append(entry)
        else:
            assert c['id'].startswith('tb-');own.append(entry)
    bm.update(builder='codex',candidate=LABEL,track='B',kernel_slug=SLUG,kernel_id=meta['id'],
              notebook_sha256=digest(out/'notebook.ipynb'),generated_notebook_sha256=digest(out/'notebook.ipynb'),
              registry_sha256=digest(out/'source_registry.json'),external_code_cells=ext,trackb_cells=own,
              base_notebook_sha256=BASE_SHA,massguard_source_sha256=digest(ROOT/'mass_guard.py'),
              registry_path=(out/'source_registry.json').relative_to(ROOT.parents[1]).as_posix(),
              candidate_changes='Final stable reorder only; all incoming source SMILES retained; unknown stays eligible')
    bm['cells']={'source':40,'built':len(nb['cells']),'code_cells_identical':len(ext),
                 'added':['original attribution markdown','massguard','stage receipts','audit writer']}
    bm['parent_source_commit']=bm.get('source_commit')
    bm['source_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    (out/'build_manifest.json').write_text(json.dumps(bm,indent=2)+'\n')
    print(json.dumps({'kernel':meta['id'],'label':LABEL,'notebook_sha256':bm['notebook_sha256'],'external_cells':len(ext),'own_cells':len(own)}))


if __name__ == '__main__':build()
