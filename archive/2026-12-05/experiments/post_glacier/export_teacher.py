"""Run inside the isolated upstream ms-pred environment. Export TRAIN simulations only."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--data', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--environment', type=Path, required=True)
    p.add_argument('--extra', type=Path)
    p.add_argument('--gpu', action='store_true')
    args = p.parse_args()
    rows = [r for r in map(json.loads, args.data.read_text().splitlines()) if r['cohort']=='R3TRAIN']
    if args.extra:
        rows += [json.loads(line) for line in args.extra.read_text().splitlines()]
    unique = {r['metric_key']: r for r in rows}
    work = args.output.parent/'simulation'
    work.mkdir(parents=True, exist_ok=True)
    labels = work/'labels.tsv'
    labels.write_text('spec\tsmiles\tionization\tinstrument\tcollision_energies\tprecursor\tformula\n' + ''.join(
        f"{key}\t{r['truth_smiles']}\t[M+H]+\tOrbitrap\t['30.0']\t{r['mass']+1.007276466621}\t{r['formula']}\n" for key,r in unique.items()))
    ckpt = args.environment/'ckpt/glacier/best.ckpt'
    env = {**os.environ,'PYTHONPATH':str(args.environment/'ms-pred/src'),'DGLBACKEND':'pytorch','MPLBACKEND':'Agg'}
    command = [sys.executable,str(args.environment/'ms-pred/src/ms_pred/glacier/predict_smis_joint.py'),
               '--sparse-out','--sparse-k','100','--num-cpu-workers','2','--batch-size','16',
               '--save-dir',str(work/'pred'),'--dataset-labels',str(labels),'--subset-datasets','none',
               '--checkpoint',str(ckpt)] + (['--gpu'] if args.gpu else [])
    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=1800, cwd=work)
    (work/'stdout.log').write_text(result.stdout)
    (work/'stderr.log').write_text(result.stderr)
    result.check_returncode()
    sys.path.insert(0,str(args.environment/'ms-pred/src'))
    import ms_pred.common as common
    import numpy as np
    exported = {}
    for path in (work/'pred').rglob('*.hdf5'):
        db = common.PredSpecDB(path)
        for entry in db.get_all_specs():
            key = str(entry[0]).replace('pred_', '', 1)
            if key not in unique:
                raise ValueError(f'Unexpected teacher key {key}')
            specs = entry[-1]
            spectrum = np.zeros(2048, np.float32)
            values = specs.values() if hasattr(specs,'values') else [specs]
            peaks = []
            for sp in values:
                masses = sp.masses if getattr(sp,'masses',None) is not None else sp.masses_no_adduct
                if masses is not None:
                    peaks.extend(zip(masses,sp.intens))
            peaks = [(float(m),float(i)) for m,i in peaks if 0<m<unique[key]['mass']+.5 and i>0]
            if peaks:
                scale = max(i for _,i in peaks)
                for mass,intensity in peaks:
                    index = min(int(mass/1000*2048),2047)
                    spectrum[index] = max(spectrum[index],math_sqrt(intensity/scale))
                exported[key] = {'metric_key':key,'spectrum':spectrum.tolist(),'teacher':'GLACIER','collision_energy':30.}
    if set(exported)!=set(unique):
        raise ValueError(f'Incomplete teacher predictions {len(exported)}/{len(unique)}')
    args.output.write_text(''.join(json.dumps(r)+'\n' for r in exported.values()))
    args.output.with_suffix('.manifest.json').write_text(json.dumps({
        'train_identities':len(unique),'teacher':'GLACIER','checkpoint_sha256':hashlib.sha256(ckpt.read_bytes()).hexdigest(),
        'output_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
        'scope':'training views plus distinct competition TRAIN structures, no evaluated identities',
        'upstream_rdkit':'isolated upstream environment, not metric canonicalization'},indent=2))


def math_sqrt(value):
    return value**.5


if __name__=='__main__':
    main()
