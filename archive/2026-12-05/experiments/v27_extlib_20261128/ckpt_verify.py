"""V27b zero-trust check (Claude, 28-11): are the Kaggle ICEBERG/GLACIER checkpoints tensor-identical to the open
MassSpecGym-trained weights published by the ms-pred authors (primary source: ms-pred README Dropbox links)?
Kaggle CPU with internet ON; nothing from the downloads is used beyond this comparison. No pandas."""
import io, json, os, sys, urllib.request, zipfile, hashlib
from pathlib import Path
import torch
assert 'pandas' not in sys.modules
URLS = {'iceberg_msg_all': 'https://www.dropbox.com/scl/fo/kwm35ih8tlfnshfrcq8ot/AOeS4M0_v9MhqeEZys9sCRQ?rlkey=f1n6pbzx94g1k2el2wcbmee61&st=dcl9pbyp&dl=1',
        'glacier': 'https://www.dropbox.com/scl/fo/r82eluc6qhm48h9b4xgze/AK_SVKXUOcJlGk8TnC6na9I?rlkey=c4upk39c21h6go4rbzxfmd9jo&st=ej5jyzdp&dl=1'}
W = Path('/kaggle/working/primary'); W.mkdir(parents=True, exist_ok=True); rep = {}
def sd(p):
    o = torch.load(p, map_location='cpu', weights_only=False)
    return o.get('state_dict', o) if isinstance(o, dict) else o
def unzip_all(b, d):
    z = zipfile.ZipFile(io.BytesIO(b)); z.extractall(d)
    for f in list(d.rglob('*.zip')):
        zipfile.ZipFile(f).extractall(f.parent/f.stem)
for k, u in URLS.items():
    try:
        b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300).read()
        d = W/k; unzip_all(b, d); rep[k] = {'zip_bytes': len(b), 'files': [str(p.relative_to(d)) for p in d.rglob('*') if p.is_file()][:50]}
    except Exception as e:
        rep[k] = {'error': repr(e)[:300]}
I = Path('/kaggle/input')
kag = {p.name + '@' + p.parent.parent.name: p for p in I.rglob('*.pt') if p.parent.name == 'ckpt'}
prim = [p for p in W.rglob('*') if p.suffix in ('.ckpt', '.pt')]
rep['kaggle_ckpts'] = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in kag.items()}
rep['primary_ckpts'] = {str(p.relative_to(W)): hashlib.sha256(p.read_bytes()).hexdigest() for p in prim}
cmp = {}
for kn, kp in kag.items():
    ks = sd(kp); best = None
    for pp in prim:
        try:
            ps = sd(pp)
        except Exception as e:
            continue
        common = [n for n in ks if n in ps and hasattr(ks[n], 'shape') and hasattr(ps[n], 'shape') and tuple(ks[n].shape) == tuple(ps[n].shape)]
        if not common:
            continue
        eq = sum(bool(torch.equal(ks[n], ps[n])) for n in common)
        r = {'primary': str(pp.relative_to(W)), 'kaggle_tensors': len(ks), 'primary_tensors': len(ps), 'common': len(common), 'equal': eq,
             'max_abs_diff': float(max((ks[n].float()-ps[n].float()).abs().max().item() for n in common))}
        if best is None or (r['equal'], r['common']) > (best['equal'], best['common']):
            best = r
    cmp[kn] = best
rep['comparison'] = cmp
print(json.dumps(rep, indent=1)); Path('/kaggle/working/ckpt_verify.json').write_text(json.dumps(rep, indent=1))
