"""TB-S3: timsTOF / test-adduct fine-tune of a finished Track B kit arm (Claude, 7 December 2026).

Hidden test = Bruker timsTOF, 10 adducts. The arm (default S2 adv) was trained on all instruments and adducts. S3 continues
it on competition spectra that are timsTOF AND carry one of the 10 test adducts (trackb_spectrum_meta.parquet, written by
tb_eval_strata.py's exact alignment), with lr 5e-5, up to 15 epochs, patience 3. Everything else is the kit's training
code (the base arm's staged, resume-patched copy):
* holdout stage: starts from the base arm's best_validation_model.pt; train/validation identities restricted to those with
  at least one such spectrum; best epoch by the kit diagnostic on those spectra;
* refit stage (deploy model): starts from the base arm's final_model.pt; all identities with such spectra; best_epoch epochs.
The registered comparison with S2 is tb_eval_strata.py on S3's best_validation_model.pt with S2's candidate sets.
Usage: python3 -u tb_finetune.py BASE_ARM_DIR OUTDIR   (BASE_ARM_DIR = e.g. .../s2_adv with bundle/, work/, kit_staged/)
Opt-in (07-12, Claude): env TB_FT_WAIT_REFIT=PATH lets the holdout stage start before the base arm has finished its refit;
the refit stage then waits until PATH exists (the base arm's training_result.json) before it loads init_refit. Without
the variable the staged train.py and the run are unchanged.
"""
import hashlib, json, os, shutil, sys, time
from pathlib import Path

import numpy as np
import polars as pl

TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']
log = lambda *a: print(time.strftime('%H:%M:%SZ', time.gmtime()), *a, flush=True)


WAIT = os.environ.get('TB_FT_WAIT_REFIT', '')


def main():
    base, out = Path(sys.argv[1]), Path(sys.argv[2]); bundle = out / 'bundle'; stage = out / 'kit_staged'
    if (bundle / 'training_result.json').exists():
        log('DONE_ALREADY'); return
    for f in ('best_validation_model.pt', 'final_model.pt', 'config.json'):
        assert (base / 'bundle' / f).exists(), f
    sm_path = base / 'work' / 'trackb_spectrum_meta.parquet'; assert sm_path.exists(), 'run tb_eval_strata.py on the base arm first'
    if stage.exists():
        shutil.move(str(stage), str(stage) + f'.partial_{int(time.time())}')
    shutil.copytree(base / 'kit_staged', stage, ignore=shutil.ignore_patterns('__pycache__'))
    tp = stage / 'train.py'; src = tp.read_text()
    assert "_ck=out/('resume_refit.pt'" in src, 'base kit_staged lacks the resume patch'
    for old, new in [("    model=SpectrumCandidateModel(cfg).to(device)\n",
                      "    model=SpectrumCandidateModel(cfg).to(device);_init=cfg.get('init_refit' if refit else 'init_holdout')\n"
                      "    if _init:model.load_state_dict(torch.load(_init,map_location=device,weights_only=True)['state_dict']);print('INIT',_init,flush=True)\n"),
                     ("    ids=np.arange(len(data.mol)) if refit else data.train\n",
                      "    ids=getattr(data,'refit_ids',np.arange(len(data.mol))) if refit else data.train\n")]:
        assert src.count(old) == 1, old; src = src.replace(old, new)
    if WAIT:   # refit stage waits for the base arm's finished refit (training_result.json) before loading init_refit
        line = "    model=SpectrumCandidateModel(cfg).to(device);_init=cfg.get('init_refit' if refit else 'init_holdout')\n"
        assert src.count(line) == 1
        src = src.replace(line, "    if refit and cfg.get('wait_refit'):\n        import os as _o, time as _t\n"
                          "        while not _o.path.exists(cfg['wait_refit']):_t.sleep(120)\n"
                          "        print('WAITED_REFIT',cfg['wait_refit'],flush=True)\n" + line)
    tp.write_text(src)
    sys.path.insert(0, str(stage))
    import train as K   # noqa: E402
    cfg = json.loads((base / 'bundle' / 'config.json').read_text())
    cfg.update(work=str(base / 'work'), output=str(bundle), lr=5e-5, epochs=15, patience=3, holdout_hours=48.0, refit_hours=48.0,
               init_holdout=str(base / 'bundle' / 'best_validation_model.pt'), init_refit=str(base / 'bundle' / 'final_model.pt'),
               trackb_variant=cfg.get('trackb_variant', '?') + '+tims_ft', finetune_base=str(base))
    cfg['refit_full'] = False   # CV5 (PREREG 11:35): holdout stage only on the fold work dir
    if WAIT:
        cfg['wait_refit'] = WAIT
    sm = pl.read_parquet(sm_path); keep = ((sm['instrument'] == 'timsTOF') & sm['adduct'].is_in(TEST_ADDUCTS)).fill_null(False).to_numpy()
    orig_init = K.Data.__init__

    def init(self, c):   # the kit's Data, then by_mol restricted to the fine-tune spectra
        orig_init(self, c); assert len(keep) == len(self.spec)
        self.by_mol = {i: r[keep[r]] for i, r in self.by_mol.items() if keep[r].any()}
        has = np.zeros(len(self.mol), bool); has[list(self.by_mol)] = True
        self.train = self.train[has[self.train]]; self.val = self.val[has[self.val]]; self.refit_ids = np.flatnonzero(has)
        log('FT_DATA', 'spectra', int(keep.sum()), 'train_ids', len(self.train), 'val_ids', len(self.val), 'refit_ids', len(self.refit_ids))
    K.Data.__init__ = init
    log('CFG', json.dumps({k: cfg[k] for k in ('lr', 'epochs', 'patience', 'n_adduct_ids', 'trackb_variant', 'init_holdout', 'init_refit')}))
    result = K.run(cfg)
    log('TRAIN_RESULT', json.dumps(result))
    cfg.pop('wait_refit', None)   # scheduling only, not part of the deployed config
    (bundle / 'config.json').write_text(json.dumps(cfg, indent=2)); (bundle / 'config_used.json').write_text(json.dumps(cfg, indent=2))
    for name in ('model.py', 'features.py', 'inference.py'):
        shutil.copy2(stage / name, bundle / name)
    shutil.copy2(base / 'work' / 'data_audit.json', bundle / 'data_audit.json')
    shas = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(bundle.iterdir()) if p.is_file() and not p.name.startswith('resume_')}
    (bundle / 'sha256.json').write_text(json.dumps(shas, indent=2)); log('TB_FT_DONE', json.dumps(result))


if __name__ == '__main__':
    main()
