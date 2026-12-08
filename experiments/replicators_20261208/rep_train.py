"""Track B scorer replicas (Claude, 8 December 2026). Owner 08-12: "Ook moeten we eigen datasets hebben voor de notebooks
die goed scoren en geen replicator notebooks hebben".

Runs trackb_20261207/tb_train.py unchanged: the sanpier kit (Apache-2.0) with that script's deterministic patches. One
extra patch is applied to the staged kit's train.run():
* With TB_REFIT_ONLY_EPOCHS=N, the holdout stage is skipped and the model trains on all molecules for exactly N epochs.
  This uses the kit's own refit stage, so tb_train.py's per-epoch resume patch still applies.
* Without the variable, the kit's code path is unchanged.

Replica of ishankarnick/casmi-scorer-x1full. The original's own files say:
* config_used.json: kit config with refit_full false, refit_epochs 210, model_seed 1;
* training_result.json: "full data refit", completed_epochs 210;
* the author's VT README: trained with bgunshui's public training notebook.

Here: TB_REFIT_ONLY_EPOCHS=210 TB_TRAIN_SEED=1, on the v80 arm's prepare cache (same kit, same train.parquet sha).
Usage: python3 -u rep_train.py v80 OUTDIR   (env as above; TB_WORK = finished prepare cache; REP_OF = original dataset)
"""
import hashlib, json, os, sys
from pathlib import Path

TB = '/media/knight2/claude-data/knight1/trackb_20261207'
sys.path.insert(0, TB)
import tb_train  # noqa: E402

OLD = ("    result=train_stage(data,cfg,root,device,deadline=time.monotonic()+cfg['holdout_hours']*3600)\n"
       "    assert (root/'best_validation_model.pt').exists(),'No completed validation; increase time budget'\n"
       "    if cfg['refit_full']:\n"
       "        result['refit']=train_stage(data,cfg,root,device,refit=True,epochs=result['best_epoch'],deadline=time.monotonic()+cfg['refit_hours']*3600)\n")
NEW = ("    _ro=int(os.environ.get('TB_REFIT_ONLY_EPOCHS','0'))\n"
       "    if _ro:\n"
       "        result=dict(best_epoch=0,best_diagnostic_mrr25=None,completed_epochs=0,time_budget_exhausted=False,refit_only_epochs=_ro)\n"
       "        result['refit']=train_stage(data,cfg,root,device,refit=True,epochs=_ro,deadline=time.monotonic()+cfg['refit_hours']*3600)\n"
       "    else:\n"
       "        result=train_stage(data,cfg,root,device,deadline=time.monotonic()+cfg['holdout_hours']*3600)\n"
       "        assert (root/'best_validation_model.pt').exists(),'No completed validation; increase time budget'\n"
       "        if cfg['refit_full']:\n"
       "            result['refit']=train_stage(data,cfg,root,device,refit=True,epochs=result['best_epoch'],deadline=time.monotonic()+cfg['refit_hours']*3600)\n")
_orig_patch = tb_train.patch


def _patch(path, old, new):
    _orig_patch(path, old, new)
    if path.name == 'train.py' and old.startswith("    assert not list(root.glob('*.pt'))"):   # last train.py patch of tb_train
        _orig_patch(path, OLD, NEW); tb_train.log('REP_PATCH refit-only run() applied')


tb_train.patch = _patch
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    assert os.environ.get('TB_REFIT_ONLY_EPOCHS') and os.environ.get('TB_WORK'), 'set TB_REFIT_ONLY_EPOCHS and TB_WORK'
    tb_train.main()
    out = Path(sys.argv[2]) / 'bundle'
    man = dict(replica_of=os.environ.get('REP_OF', ''), refit_only_epochs=int(os.environ['TB_REFIT_ONLY_EPOCHS']),
               train_seed=os.environ.get('TB_TRAIN_SEED'), prepare_cache=os.environ['TB_WORK'], rep_train_sha256=sha(__file__),
               tb_train_sha256=sha(tb_train.__file__), kit_train_staged_sha256=sha(Path(sys.argv[2]) / 'kit_staged' / 'train.py'),
               training_result=json.loads((out / 'training_result.json').read_text()), final_model_sha256=sha(out / 'final_model.pt'))
    (out / 'replica_manifest.json').write_text(json.dumps(man, indent=2))
    tb_train.log('REP_DONE', json.dumps(man)[:600])


if __name__ == '__main__':
    main()
