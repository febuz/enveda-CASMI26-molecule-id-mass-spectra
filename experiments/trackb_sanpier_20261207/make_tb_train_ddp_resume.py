"""Write tb_train_ddp_resume.py = tb_train_ddp.py + one guard (Claude, 8 December 2026; PREREG addendum 08-12 11:05 UTC).

Why: stage() checks the patience stop only at the END of an epoch. Restarting a run whose holdout stage had already
stopped by patience would train one extra holdout epoch before stopping, which can move best_validation_model.pt and
best_epoch. The guard returns the restored holdout state unchanged when it had already stopped, so a resume goes straight
to the refit stage, as the uninterrupted run did. Nothing else differs (asserted). The recipe file itself is not edited.
Usage: python3 make_tb_train_ddp_resume.py   (writes tb_train_ddp_resume.py next to it, prints both sha256)
"""
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / 'tb_train_ddp.py').read_text()
A = "        rng.bit_generator.state = o['rng']; st = o['st']; log('RESUME', tag, 'after epoch', st['ep'])\n"
G = ("        if not refit and st['bad'] >= cfg['patience']:   # resume guard (08-12): this stage had already stopped by patience\n"
     "            log('RESUME_STAGE_ALREADY_STOPPED', tag, 'best_epoch', st['best_epoch']); return st\n")
assert src.count(A) == 1
out = src.replace(A, A + G)
assert out.replace(G, '') == src and len(out.splitlines()) == len(src.splitlines()) + 2
compile(out, 'tb_train_ddp_resume.py', 'exec')
(HERE / 'tb_train_ddp_resume.py').write_text(out)
sha = lambda s: hashlib.sha256(s.encode()).hexdigest()
print({'tb_train_ddp.py': sha(src)[:16], 'tb_train_ddp_resume.py': sha(out)[:16]})
