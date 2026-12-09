"""Read-only CPU mass diagnostic. Input excludes labels, SMILES and theoretical masses."""
import sys, json, math, hashlib
from pathlib import Path
sys.path.insert(0,'/mnt/pmem1/casmi26/runs/r3/src')
from numeric_contract import neutral_mass, adduct, ELECTRON

payload=json.loads(sys.stdin.read())
result={}
for cid,acquisitions in payload.items():
    rows=[]
    for i,a in enumerate(acquisitions):
        text=str(a.get('instrument') or '').lower()
        family,sigma=('unknown',10.)
        if 'tims' in text: family,sigma='tims',5.
        elif 'qtof' in text or 'q-tof' in text: family,sigma='qtof',6.
        elif 'qft' in text or 'orbitrap' in text: family,sigma='ft',1.5
        elif 'qq' in text or 'triple quad' in text: family,sigma='qq',250.
        elif 'iontrap' in text or 'ion trap' in text or 'lit' in text: family,sigma='iontrap',250.
        mult,delta,charge=adduct(a['adduct'])
        mz=float(a['precursor_mz']); m=float(neutral_mass(mz,a['adduct']))
        direct=(mz*abs(charge)-delta+charge*ELECTRON)/mult
        assert abs(m-direct)<1e-10
        variance=(mz*abs(charge)/mult*sigma*1e-6)**2
        rows.append({'source_row':a['source_row'],'family':family,'sigma_ppm':sigma,
            'neutral_mass':m,'weight':1/variance,'coarse_integer':family=='qq' and abs(mz-round(mz))<=1e-6})
    precise=[r for r in rows if r['family'] not in ('qq','iontrap')] or rows
    ordered=sorted(precise,key=lambda r:r['neutral_mass'])
    cumulative=0.; half=sum(r['weight'] for r in ordered)/2
    for r in ordered:
        cumulative+=r['weight']
        if cumulative>=half: anchor=r['neutral_mass']; break
    all_coarse=all(r['coarse_integer'] for r in rows)
    kept=[r for r in rows if all_coarse or abs(r['neutral_mass']/anchor-1)*1e6<=50]
    weighted=sum(r['neutral_mass']*r['weight'] for r in kept)/sum(r['weight'] for r in kept)
    result[cid]={'neutral_mass':weighted,'anchor':anchor,'acquisitions':rows,
        'kept_source_rows':[r['source_row'] for r in kept],
        'rejected_source_rows':[r['source_row'] for r in rows if r not in kept],
        'qq_integer_rows':[r['source_row'] for r in rows if r['coarse_integer']],
        'candidate_generation_rerun':False,'ranking_rerun':False}
print(json.dumps({'status':'PASS','policy':'declared sigma priors: FT1.5, QTOF6, tims5, QQ/iontrap250, unknown10 ppm; ion-to-neutral variance propagation; 50ppm weighted-median anchor filter',
    'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'numeric_contract_sha256':hashlib.sha256(Path('/mnt/pmem1/casmi26/runs/r3/src/numeric_contract.py').read_bytes()).hexdigest(),
    'cases':result},indent=2,allow_nan=False))
