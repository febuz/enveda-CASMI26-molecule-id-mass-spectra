"""Track B scorer training on node2 (Claude, 7 December 2026). Owner: sanpier stack allowed in 1 of the 2 finals; "gebruik
[de GPU's] intensief ... voor scores boven 0,60".

Runs the sanpier training kit (casmi_spectrum_model_v1, Apache-2.0, third-party code, untouched except the deltas below)
on the competition train.parquet, the way popwenman/casmi26-scorer-train-v80 does on Kaggle, and writes a self-contained
scorer bundle (final_model.pt, config.json = config used, staged model.py/features.py/inference.py, histories, audit).

Variants (one change each against v80):
* v80: kit config verbatim except epochs 16 -> 80 and time budgets that never bind; prepare.py alias fix (normalized_smiles).
  The control arm: same hardware and code path as the variants.
* adv: v80 + adduct vocabulary. The kit's ADDUCTS list uses spellings that do not occur in the competition data
  ('[M+FA-H]-', '[M+H-H2O]+'), so the test adducts [M+CH2O2-H]-, [M-H2O+H]+, [M-2H2O+H]+ and [M-H2O-H]- get adduct id 0,
  the same id as the dimers [2M+Na]+ / [2M+H]+ / [2M-H]- (about 340k train rows, nearly all timsTOF). adv keeps ids 1-10,
  maps the two competition spellings onto the kit ids 7/8 and gives the other frequent adducts their own ids.
  The model's adduct embedding grows from 11 to len(ADDUCTS)+1 rows via config key n_adduct_ids (default 11 = kit).
Usage: python3 -u tb_train.py VARIANT OUTDIR   (OUTDIR/work = prepare cache, OUTDIR/bundle = scorer bundle)
Env: TB_TRAIN_SEED (ensemble member: training seed only), TB_WORK (reuse a finished prepare cache of the same variant).
"""
import hashlib, json, os, shutil, sys, time
from pathlib import Path

KIT = Path('/media/knight2/claude-data/knight1/trackb_20261207/kit_dl/casmi_spectrum_model_v1')
TRAIN = '/home/knight2/casmi26/data/train.parquet'
TRAIN_SHA = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'   # = kit data_audit sources[0].sha256
TRAIN_CACHE_DIR = '/media/knight2/claude-data/knight1/trackb_20261207/cache'
T0 = time.time()
log = lambda *a: print(time.strftime('%H:%M:%SZ', time.gmtime()), *a, flush=True)

ADV_ADDUCTS = ("ADDUCTS = ['[M+H]+','[M-H]-','[M+Na]+','[M+K]+','[M+NH4]+','[M+Cl]-','[M+FA-H]-','[M+H-H2O]+','[M+2H]2+','[M-2H]2-',"
               "'[M-2H2O+H]+','[M-H2O-H]-','[2M+Na]+','[2M+H]+','[2M-H]-','[M]+','[M+C2H4O2-H]-','[2M+CH2O2-H]-']\n"
               "ADDUCT_ALIAS = {'[M+CH2O2-H]-':'[M+FA-H]-','[M-H2O+H]+':'[M+H-H2O]+'}   # Track B adv: competition spellings")


def patch(path, old, new):
    src = path.read_text(); assert src.count(old) == 1, (path.name, old[:60]); path.write_text(src.replace(old, new))


def _struct(args):
    import features
    s, nbits = args
    try:
        return s, features.structure(s, nbits)
    except (ValueError, RuntimeError):   # the same exceptions prepare.py turns into 'invalid_structure'
        return s, None


def structure_cache(features, nbits, procs=24):
    """Kit structure() for every distinct SMILES of the train file, computed in parallel once and shared by all variants.
    The kit's prepare() calls structure() serially (about 35 spectra/s on node2, hours for 2.4M rows). Results are the
    kit function's own output; the cache key includes the structure() source and the RDKit version."""
    import fcntl, inspect, multiprocessing as mp, pickle
    import polars as pl
    from rdkit import rdBase
    tag = hashlib.sha256((inspect.getsource(features.structure) + rdBase.rdkitVersion + str(nbits) + TRAIN_SHA).encode()).hexdigest()[:16]
    path = Path(TRAIN_CACHE_DIR) / f'structure_cache_{tag}.pkl'; path.parent.mkdir(parents=True, exist_ok=True)
    with open(str(path) + '.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)   # the second variant waits for the first and then reads its file
        if not path.exists():
            smiles = pl.scan_parquet(TRAIN).select(pl.col('normalized_smiles').cast(pl.String)).unique().collect()['normalized_smiles'].to_list()
            log('STRUCT_CACHE computing', len(smiles), 'smiles with', procs, 'procs')
            with mp.get_context('fork').Pool(procs) as pool:
                cache = dict(pool.imap_unordered(_struct, [(s, nbits) for s in smiles], chunksize=256))
            tmp = path.with_suffix('.tmp'); tmp.write_bytes(pickle.dumps(cache, protocol=5)); tmp.replace(path)
        cache = pickle.loads(path.read_bytes())
    log('STRUCT_CACHE', path.name, len(cache), 'smiles,', sum(v is None for v in cache.values()), 'invalid')
    real = features.structure

    def cached(s, nbits_=2048):
        if nbits_ == nbits and s in cache:
            if cache[s] is None:
                raise ValueError('Invalid structure')
            return cache[s]
        return real(s, nbits_)
    return cached


def main():
    variant, outdir = sys.argv[1], Path(sys.argv[2]); assert variant in ('v80', 'adv'), variant
    stage, work, bundle = outdir / 'kit_staged', outdir / 'work', outdir / 'bundle'
    shared = os.environ.get('TB_WORK')   # reuse another run's finished prepare cache (read-only memmaps)
    if shared:
        work = Path(shared)
    if (bundle / 'training_result.json').exists() and (bundle / 'final_model.pt').exists():
        log('DONE_ALREADY', bundle); return
    # Re-stage the kit on every start (deterministic patches). A bundle with resume files is kept and continued; a bundle
    # without them (a run from before the resume patch) is moved aside, because the kit refuses checkpoints it cannot continue.
    if stage.exists():
        shutil.move(str(stage), str(stage) + f'.partial_{int(time.time())}')
    if bundle.exists() and not list(bundle.glob('resume_*.pt')):
        shutil.move(str(bundle), str(bundle) + f'.partial_{int(time.time())}')
    shutil.copytree(KIT, stage, ignore=shutil.ignore_patterns('*.pt', '*.npz', '*.parquet', '*.csv'))
    patch(stage / 'prepare.py', "'smiles':['smiles','canonical_smiles']", "'smiles':['smiles','canonical_smiles','normalized_smiles']")
    patch(stage / 'model.py', 'self.adduct=nn.Embedding(11,d)', "self.adduct=nn.Embedding(cfg.get('n_adduct_ids',11),d)")
    # Ensemble members: training seed separate from the prepare/holdout seed, so members share one prepared cache and one
    # holdout split (TB_TRAIN_SEED; default = kit seed, i.e. unchanged).
    patch(stage / 'train.py', "seed_all(cfg['seed']+(1 if refit else 0));rng=np.random.default_rng(cfg['seed']+(1 if refit else 0))",
          "_ts=cfg.get('train_seed',cfg['seed']);seed_all(_ts+(1 if refit else 0));rng=np.random.default_rng(_ts+(1 if refit else 0))")
    # Per-epoch resume (owner rule "never lose more than an hour of work"; the kit has none). Each epoch saves model,
    # optimizer, scaler, numpy/torch RNG and best/bad/history to bundle/resume_<stage>.pt; a finished stage leaves a .done
    # marker so a restart skips it. Without a resume file the code path is the kit's.
    patch(stage / 'train.py', "    best=-1.;best_epoch=0;bad=0;history=[];max_epochs=epochs or cfg['epochs'];stopped=False\n    for ep in range(1,max_epochs+1):\n",
          "    best=-1.;best_epoch=0;bad=0;history=[];max_epochs=epochs or cfg['epochs'];stopped=False\n"
          "    _ck=out/('resume_refit.pt' if refit else 'resume_holdout.pt');_ep0=0\n"
          "    if _ck.exists():\n"
          "        _o=torch.load(_ck,map_location='cpu',weights_only=False);model.load_state_dict(_o['model']);opt.load_state_dict(_o['opt']);scaler.load_state_dict(_o['scaler'])\n"
          "        rng.bit_generator.state=_o['rng'];torch.set_rng_state(_o['torch_rng'])\n"
          "        if _o.get('cuda_rng') is not None and device.type=='cuda':torch.cuda.set_rng_state_all(_o['cuda_rng'])\n"
          "        best,best_epoch,bad,history,_ep0=_o['best'],_o['best_epoch'],_o['bad'],_o['history'],_o['ep'];print('RESUME',_ck.name,'after epoch',_ep0,flush=True)\n"
          "    if _ck.with_suffix('.done').exists():_ep0=max_epochs;print('STAGE_DONE_ALREADY',_ck.name,flush=True)\n"
          "    for ep in range(_ep0+1,max_epochs+1):\n")
    patch(stage / 'train.py', "        (out/('refit_history.json' if refit else 'training_history.json')).write_text(json.dumps(history,indent=2))\n",
          "        (out/('refit_history.json' if refit else 'training_history.json')).write_text(json.dumps(history,indent=2))\n"
          "        atomic_save(dict(model=model.state_dict(),opt=opt.state_dict(),scaler=scaler.state_dict(),rng=rng.bit_generator.state,torch_rng=torch.get_rng_state(),"
          "cuda_rng=torch.cuda.get_rng_state_all() if device.type=='cuda' else None,best=best,best_epoch=best_epoch,bad=bad,history=history,ep=ep),_ck)\n")
    patch(stage / 'train.py', "    del model,opt,scaler\n", "    _ck.with_suffix('.done').write_text('done')\n    del model,opt,scaler\n")
    patch(stage / 'train.py', "    assert not list(root.glob('*.pt')), 'Existing", "    assert not list(root.glob('*.pt')) or list(root.glob('resume_*.pt')), 'Existing")
    cfg = json.loads((KIT / 'config.json').read_text())
    if variant == 'adv':
        f = stage / 'features.py'; src = f.read_text()
        old = [l for l in src.split('\n') if l.startswith('ADDUCTS = ')]; assert len(old) == 1
        f.write_text(src.replace(old[0], ADV_ADDUCTS))
        patch(f, 'ADDUCTS.index(adduct)+1 if adduct in ADDUCTS else 0',
              'ADDUCTS.index(ADDUCT_ALIAS.get(adduct,adduct))+1 if ADDUCT_ALIAS.get(adduct,adduct) in ADDUCTS else 0')
    sys.path.insert(0, str(stage))
    import features, prepare, train   # noqa: E402 - staged kit
    n_ids = len(features.ADDUCTS) + 1
    if variant == 'adv':
        assert n_ids == 19 and features.metadata(500., '[M+CH2O2-H]-', 'negative', 20.)[1] == 7 \
            and features.metadata(500., '[M-H2O+H]+', 'positive', 20.)[1] == 8 and features.metadata(500., '[2M+Na]+', 'positive', 20.)[1] == 13
    else:
        assert n_ids == 11 and features.metadata(500., '[M+CH2O2-H]-', 'negative', 20.)[1] == 0
    while shared and not ((work / 'data_audit.json').exists() and (work / 'spectra.parquet').exists()):
        log('WAIT_SHARED_WORK', work); time.sleep(60)   # after staging, so patch asserts fail fast
    h = hashlib.sha256()
    with open(TRAIN, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 23), b''):
            h.update(b)
    assert h.hexdigest() == TRAIN_SHA, h.hexdigest()
    cfg.update(train_path=TRAIN, work=str(work), output=str(bundle), epochs=80, holdout_hours=48.0, refit_hours=48.0,
               external_paths=[], n_adduct_ids=n_ids, trackb_variant=variant)
    if os.environ.get('TB_TRAIN_SEED'):
        cfg['train_seed'] = int(os.environ['TB_TRAIN_SEED'])
    log('CFG', json.dumps({k: cfg[k] for k in ('seed', 'epochs', 'batch_size', 'steps_per_epoch', 'patience', 'width', 'layers', 'n_adduct_ids', 'trackb_variant')} | {'train_seed': cfg.get('train_seed'), 'work': str(work)}))
    if (work / 'data_audit.json').exists() and (work / 'spectra.parquet').exists():
        log('PREP_REUSE', work)
    else:
        if work.exists():
            shutil.move(str(work), str(work) + f'.partial_{int(time.time())}')
        prepare.structure = structure_cache(features, cfg['fp_bits'])   # same results, computed in parallel
        prepare.prepare(cfg)
    log('PREP_DONE', round(time.time() - T0), 's')
    result = train.run(cfg)
    log('TRAIN_RESULT', json.dumps(result))
    shutil.copy2(work / 'data_audit.json', bundle / 'data_audit.json')
    (bundle / 'config.json').write_text(json.dumps(cfg, indent=2)); (bundle / 'config_used.json').write_text(json.dumps(cfg, indent=2))
    for name in ('model.py', 'features.py', 'inference.py'):
        shutil.copy2(stage / name, bundle / name)
    shas = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(bundle.iterdir()) if p.is_file()}
    (bundle / 'sha256.json').write_text(json.dumps(shas, indent=2))
    for k, v in shas.items():
        log('ARTIFACT', k, v[:16])
    log(f'TB_TRAIN_DONE {variant} {round(time.time() - T0)}s')


if __name__ == '__main__':
    main()
