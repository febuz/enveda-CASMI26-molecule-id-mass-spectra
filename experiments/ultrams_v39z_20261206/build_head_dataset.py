"""Package the selected U-head epoch as the Kaggle dataset develuse/casmi26-ultrams-head-20261206 (Claude 06-12; PREREGISTRATION.md).
Runs on node2 after ums_head_train.py. Copies the selected epoch byte-identical, records every input/script hash, the per-epoch
train/dev metrics (with the train-dev gap) and the CAS9 META adduct list the head was trained with.
Usage: python build_head_dataset.py RUN_DIR OUT_DIR [POOL_JSON]"""
import hashlib, json, shutil, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / 'src'
V6_CFG = Path('/home/knight2/casmi26/data/v6')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def main(run, out, pool=None):
    run, out = Path(run), Path(out); out.mkdir(parents=True, exist_ok=True)
    ep = json.loads((run / 'epochs.json').read_text()); sel = json.loads((run / 'selected.json').read_text())
    src_pt = run / f"uhead_ep{sel['epoch']:02d}.pt"; shutil.copyfile(src_pt, out / 'uhead.pt')
    cfgs = sorted(V6_CFG.rglob('fpnet_config.json')); assert len(cfgs) == 1, cfgs
    c = ep['config']
    head_cfg = {'uhead_sha256': sha(out / 'uhead.pt'), 'selected_epoch': sel['epoch'], 'selection': 'max dev_sel formula-MRR (PREREGISTRATION.md)',
                'meta_dim': c['meta_dim'], 'mol_dim': c['mol_dim'], 'nbits_fp': 4096,
                'adducts': json.loads(cfgs[0].read_text())['adducts'], 'adducts_source': {'file': 'fpnet_config.json (CAS9 META rule)', 'sha256': sha(cfgs[0])},
                'meta_rule': '[P/1000, polarity +-1, nan_to_num(CE/100) (list mean), isnan(CE), adduct one-hot + other]',
                'mol_features': 'build_pc_index.feats: Morgan r2 4096 + r3 2048 + MACCS 167 + 12 scaled descriptors',
                'ultrams': {'repo': 'dsadd4/UltraMS-Unsupervised', 'revision': 'ecf8d5280f63cf068f8bd938761ab45d860b4e99', 'model_pt_sha256': c['ultrams_sha256'],
                            'precision_train_embeddings': 'TF32 matmul, stored fp16 (min cos 0.999999 vs fp32)', 'precision_inference': 'fp32 CPU'},
                'data': {'train_parquet_sha256_prefix': c['train_sha256_prefix'], 'exclusions_sha256_prefix': c['exclusions_sha256_prefix'],
                         'split': "CAS9 fold-safe identity split h64(ik14+'fpval') % 100: 0 dev_sel, {1,2} blind, >= 3 train", 'seed': c['seed']},
                'training': {k: c[k] for k in ('epochs', 'bs', 'lr', 'wd', 'w_fp', 'tims_w')},
                'scripts_sha256': {p.name: sha(p) for p in sorted(SRC.glob('*.py')) + sorted(SRC.glob('*.sh'))},
                'metrics_selected': sel, 'licence': 'own model weights; UltraMS backbone Apache-2.0 (not included here)'}
    if pool:
        head_cfg['pool_test'] = {'file': Path(pool).name, 'sha256': sha(pool), 'gate': json.loads(Path(pool).read_text())['gate']}
        shutil.copyfile(pool, out / Path(pool).name)
    (out / 'head_config.json').write_text(json.dumps(head_cfg, indent=1))
    shutil.copyfile(run / 'epochs.json', out / 'epochs.json')
    (out / 'README.md').write_text(
        '# CASMI26 UltraMS U-head (own weights)\n\nSpectrum head on frozen UltraMS-Unsupervised embeddings plus the CAS9 molecule tower, trained '
        'with CLIP + FP auxiliary on the official CASMI26 train split (fold-safe; exclusions 0c1b5b28). Pre-registration, training and proof '
        'code: experiments/ultrams_v39z_20261206 in the CASMI26 repository. head_config.json lists every hash. The UltraMS backbone itself '
        'is not included; it comes from develuse/casmi26-ultrams-unsup-fetch (pinned download, sha256-verified).\n')
    (out / 'dataset-metadata.json').write_text(json.dumps({'title': 'CASMI26 UltraMS Head 20261206', 'id': 'develuse/casmi26-ultrams-head-20261206',
                                                           'licenses': [{'name': 'other'}]}, indent=1))
    print(json.dumps({'out': str(out), 'uhead_sha256': head_cfg['uhead_sha256'], 'epoch': sel['epoch']}))


if __name__ == '__main__':
    main(*sys.argv[1:])
