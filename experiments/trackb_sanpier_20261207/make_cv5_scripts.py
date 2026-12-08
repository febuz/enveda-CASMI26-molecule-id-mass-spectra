"""Generate the CV5 trainer and fine-tune scripts (Claude, 8 December 2026; PREREG_TRACKB.md addendum 11:35 UTC).

* tb_train_cv.py    = tb_train_ddp_resume.py with three asserted replacements:
  - the work dir comes from TB_CV_WORK (the fold work dir) and the variant is L_ddp_adv_cv5; cfg['cv'] records the fold;
  - no refit stage: the fold model is the holdout-stage model;
  - final_model.pt = best_validation_model.pt, and the result says so.
* tb_finetune_cv.py = tb_finetune.py plus one asserted line: refit_full = False (holdout stage only; the kit then copies
  best_validation_model.pt to final_model.pt itself).
Nothing else differs; each output is compiled and its diff against the source is checked line by line. The source
recipes are not edited. Usage: python3 make_cv5_scripts.py   (prints the sha256 of the four files)
"""
import difflib, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SALT = 'casmi26-cv5-20261208|'


def derive(src_name, dst_name, reps):
    src = (HERE / src_name).read_text(); out = src
    for old, new in reps:
        assert out.count(old) == 1, (src_name, old[:60])
        out = out.replace(old, new)
    compile(out, dst_name, 'exec')
    removed = [l for l in difflib.ndiff(src.splitlines(), out.splitlines()) if l.startswith('- ')]
    assert len(removed) == sum(1 for old, new in reps if not new.startswith(old)), removed   # pure insertions remove nothing
    (HERE / dst_name).write_text(out)
    return src, out


TRAIN_REPS = [
    ("    cfg.update(OVR, work=str(BASE / 'work'), output=str(out), trackb_variant='L_ddp_adv', world_size=W, global_batch=OVR['batch_size'] * W)\n",
     "    cfg.update(OVR, work=os.environ['TB_CV_WORK'], output=str(out), trackb_variant='L_ddp_adv_cv5', world_size=W, global_batch=OVR['batch_size'] * W)\n"
     f"    cfg['cv'] = dict(k=5, fold=int(os.environ['TB_CV_FOLD']), work=os.environ['TB_CV_WORK'], salt={SALT!r})   # CV5 (PREREG 11:35)\n"),
    ("    if h['best_epoch'] > 0:\n",
     "    if False:   # CV5 (PREREG 11:35): the fold model is the holdout-stage model; no refit\n"),
    ("        res['final_model_training'] = 'full data incl. former validation identities; DO NOT evaluate on that holdout'\n",
     "        res['final_model_training'] = 'CV5 fold model: holdout stage only on the fold work dir; final_model.pt = best_validation_model.pt'; res['cv'] = cfg['cv']\n"
     "        (out / 'final_model.pt').write_bytes((out / 'best_validation_model.pt').read_bytes())\n"),
]
FT_LINE = "               trackb_variant=cfg.get('trackb_variant', '?') + '+tims_ft', finetune_base=str(base))\n"
FT_REPS = [(FT_LINE, FT_LINE + "    cfg['refit_full'] = False   # CV5 (PREREG 11:35): holdout stage only on the fold work dir\n")]

if __name__ == '__main__':
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()[:16]
    a, b = derive('tb_train_ddp_resume.py', 'tb_train_cv.py', TRAIN_REPS)
    c, d = derive('tb_finetune.py', 'tb_finetune_cv.py', FT_REPS)
    print({'tb_train_ddp_resume.py': sha(a), 'tb_train_cv.py': sha(b), 'tb_finetune.py': sha(c), 'tb_finetune_cv.py': sha(d)})
