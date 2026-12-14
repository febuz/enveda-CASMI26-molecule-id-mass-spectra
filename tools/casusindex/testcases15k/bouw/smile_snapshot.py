"""Generate offline Lens responses from the same local export as evidence.js."""
import json,gzip,base64,sys
from pathlib import Path
from molgang import load
from knitweb.lens.smile import SMILELens
from knitweb.fabric.snapshot import web_snapshot
out=Path(__file__).resolve().parents[1]/'kennis'
src=Path(sys.argv[1])
assert (out/'evidence.js').read_bytes()==(src/'evidence.js').read_bytes()
w,_=load(src)
snap=web_snapshot(w)
lens=SMILELens()
keys=sorted(w.nodes)
idx={k:i for i,k in enumerate(keys)}
rows=[]
for k in keys:
    r=w.nodes[k]
    kind=r['kind']
    q={'casmi-spectral-signal':'trace_fragment','casmi-jev-rule':'trace_fragment','casmi-model-file':'explain_model','casmi-rr':'explain_model','chemfield-vbank-review':'inspect_review'}.get(kind,'trace_provenance')
    data=lens(q,snap,{'node':k})
    assert data['status']=='ok'
    links=[[e['rel'],idx[e['dst'] if e['src']==k else e['src']],int(e['src']==k)] for e in data['context'] if k in (e['src'],e['dst'])]
    rows.append([q,links,[idx[x] for x in data['fragment_hypotheses']],r])
payload=json.dumps(dict(root=snap['state_root'],keys=keys,rows=rows),ensure_ascii=False,separators=(',',':')).encode()
encoded=base64.b64encode(gzip.compress(payload,compresslevel=5,mtime=0)).decode()
tmp=out/'smile.js.tmp'
tmp.write_text("KENNIS_DATA('smile','"+encoded+"')\n")
tmp.replace(out/'smile.js')
print(len(rows),len(encoded))
