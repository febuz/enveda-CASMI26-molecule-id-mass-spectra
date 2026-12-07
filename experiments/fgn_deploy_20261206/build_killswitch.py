"""Fill killswitch_template.py with node2 reference DAG sizes (50 dev SMILES) and the 600-SMILES benchmark sample,
write the Kaggle script kernel develuse/casmi26-fgn-killswitch (CPU, no internet). Claude, 06-12.
Usage: python3 build_killswitch.py DEV_K20_DIR BENCH_TXT TEMPLATE OUTDIR [DATASET]"""
import json, os, sys
dev, bench, tpl, out = sys.argv[1:5]
ds = sys.argv[5] if len(sys.argv) > 5 else 'develuse/casmi26-fgn-env-20261206'
smis = [s for s in open(f'{dev}/smiles_top20.txt').read().split('\n') if s]
meta = json.load(open(f'{dev}/meta_info.json'))
ids = sorted(int(k) for k in meta)[:50]; assert len(ids) == 50, len(ids)
ref = [[smis[i]] + meta[str(i)] for i in ids]
b = [s for s in open(bench).read().split('\n') if s]; assert len(b) == 600
src = open(tpl).read().replace('__REF__', json.dumps(ref)).replace('__BENCH__', json.dumps(b))
os.makedirs(out, exist_ok=True); open(f'{out}/killswitch.py', 'w').write(src)
json.dump({'id': 'develuse/casmi26-fgn-killswitch', 'title': 'casmi26-fgn-killswitch', 'code_file': 'killswitch.py',
           'language': 'python', 'kernel_type': 'script', 'is_private': True, 'enable_gpu': False, 'enable_tpu': False,
           'enable_internet': False, 'dataset_sources': [ds], 'competition_sources': [],
           'kernel_sources': []}, open(f'{out}/kernel-metadata.json', 'w'), indent=1)
print(json.dumps({'ref_ids': ids[:5], 'bench': len(b), 'bytes': len(src)}))
