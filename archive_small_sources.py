"""Download small official source files only; weights/data stay on Kaggle."""
from pathlib import Path
import json,subprocess,base64
ROOT=Path(__file__).parent;out=ROOT/'reports/research';out.mkdir(parents=True,exist_ok=True)
repo='pluskal-lab/DreaMS'
for name in ['dreams/api.py','dreams/utils/data.py','dreams/utils/spectra.py','dreams/utils/dformats.py']:
 d=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/contents/{name}'],text=True))
 p=out/'source_snapshots/pluskal-lab__DreaMS'/name;p.parent.mkdir(parents=True,exist_ok=True)
 p.write_bytes(base64.b64decode(d['content']))
 print(name,len(p.read_bytes()))
