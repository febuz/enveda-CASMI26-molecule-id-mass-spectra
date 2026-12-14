from pathlib import Path
import json,gzip,base64,re
root=Path.home()/'outputs/CASMI26/smile_u1229'
read=lambda f:json.loads((root/f).read_text())
d=read('ranks.json');f=read('frozen.json')
meta=json.loads(gzip.decompress(base64.b64decode(re.search(r'H4sI[\w/+=]+',Path('data/index.js').read_text())[0])))
assert {r[0]:r[7]['V39cp'] for r in meta['rows'] if 'V39cp' in r[7]}=={m:r['cp'] for m,r in d.items()}
data=dict(made=meta['meta']['made'],r=d,summary=read('report.json'),cases={m:{k:(v[:3] if isinstance(v,list) else v) for k,v in x.items()} for m,x in f.items()})
Path('node2-u.js').write_text('window.U1229='+json.dumps(data,separators=(',',':'))+';')
