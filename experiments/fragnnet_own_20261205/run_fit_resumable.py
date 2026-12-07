"""Resumable FraGNNet fit (Claude, 6 December 2026; owner: "never lose more than an hour of work on the gpus").

Upstream fragnnet.runner.init_run resumes only through wandb (its job_id file). With wandb 'disabled', which run_fit.py
uses, it always starts at epoch 0, and its ModelCheckpoint writes only at epoch ends; the epoch length on our data has
not been measured. This wrapper leaves the upstream code untouched and patches lightning's Trainer for this process only:
* a second ModelCheckpoint saves every 30 minutes of training time and keeps only the latest (tmp_ckpt_time/time-*.ckpt);
* resume: when trainer.fit gets ckpt_path=None, fit resumes from the newest loadable checkpoint of THIS config
  (tmp_ckpt/last.ckpt from the upstream epoch-end callback, or the time checkpoint). Model, optimizer, scheduler, step and
  epoch counters continue; a mid-epoch resume runs only the remaining batch count of that epoch, from a freshly started
  data loader (so not exactly the batches the crashed run would have seen);
* a progress log (FGN_PROGRESS, JSON lines, UTC): epoch start and end, and every 250 batches, for epoch time and ETA.
A checkpoint directory belongs to one config: marker CONFIG_SHA256 (sha of the run config + template). A directory with
another or no marker is moved aside, never deleted.
Tested 06-12 11:43 UTC on node2 CPU with a stand-in runner (BoringModel, upstream callback pattern): hard kill at step 330,
resume from the time checkpoint at step 278, finished 3 epochs at step 601 (600 without the crash).
Usage (cwd = the fragnnet repo): python run_fit_resumable.py config/casmi/full.yml casmi_full
"""
import hashlib, json, os, sys, time
from datetime import timedelta
from pathlib import Path

import torch
import lightning as L
from lightning.pytorch.callbacks import Callback, ModelCheckpoint

CFG = sys.argv[1]; JOB = sys.argv[2] if len(sys.argv) > 2 else 'casmi_pilot'
EPOCH_DIR, TIME_DIR = Path('tmp_ckpt'), Path('tmp_ckpt_time')
PROG = Path(os.environ.get('FGN_PROGRESS', 'fgn_progress.jsonl'))
INTERVAL_MIN = float(os.environ.get('FGN_CKPT_MINUTES', '30'))
T0 = time.monotonic()


def log(**k):
    with open(PROG, 'a') as f:
        f.write(json.dumps({'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 's': round(time.monotonic() - T0), **k}) + '\n')


csha = hashlib.sha256(Path(CFG).read_bytes() + Path('config/template.yml').read_bytes()).hexdigest()
stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
for d in (EPOCH_DIR, TIME_DIR):
    m = d / 'CONFIG_SHA256'
    if d.exists() and (not m.exists() or m.read_text().strip() != csha):
        d.rename(d.with_name(f'{d.name}_other_{stamp}'))
    d.mkdir(exist_ok=True); m.write_text(csha)


def latest_loadable():
    """Newest checkpoint that loads; a file truncated by a crash during its write is skipped."""
    cands = [p for p in [EPOCH_DIR / 'last.ckpt', *TIME_DIR.glob('time-*.ckpt')] if p.is_file()]
    for p in sorted(cands, key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            c = torch.load(p, map_location='cpu', weights_only=False)
            log(ev='resume_candidate_ok', ckpt=str(p), epoch=c.get('epoch'), global_step=c.get('global_step'))
            return str(p)
        except Exception as e:   # noqa: BLE001 - any unreadable file is skipped, the next older one is tried
            log(ev='resume_candidate_unreadable', ckpt=str(p), error=repr(e)[:200])
    return None


class Progress(Callback):
    def on_train_epoch_start(self, trainer, pl_module):
        log(ev='epoch_start', epoch=trainer.current_epoch, step=trainer.global_step, batches=trainer.num_training_batches)

    def on_train_batch_end(self, trainer, pl_module, outputs, batch, batch_idx):
        if batch_idx % 250 == 0:
            log(ev='batch', epoch=trainer.current_epoch, batch=batch_idx, batches=trainer.num_training_batches, step=trainer.global_step)

    def on_train_epoch_end(self, trainer, pl_module):
        m = {}
        for k, v in trainer.callback_metrics.items():
            try:
                m[k] = float(v)
            except (TypeError, ValueError, RuntimeError):
                pass
        log(ev='epoch_end', epoch=trainer.current_epoch, step=trainer.global_step, metrics=m)


_init, _fit = L.Trainer.__init__, L.Trainer.fit


def init(self, *a, **k):
    cbs = list(k.get('callbacks') or [])   # upstream callbacks first, so trainer.checkpoint_callback ("best") stays upstream's
    cbs += [ModelCheckpoint(dirpath=str(TIME_DIR), filename='time-{epoch:03d}-{step:07d}', train_time_interval=timedelta(minutes=INTERVAL_MIN),
                            save_top_k=1, save_last=False), Progress()]
    k['callbacks'] = cbs
    _init(self, *a, **k)


def fit(self, model, *a, ckpt_path=None, **k):
    if ckpt_path is None:
        ckpt_path = latest_loadable()
    log(ev='fit', job=JOB, config_sha256=csha, resume_from=ckpt_path, ckpt_minutes=INTERVAL_MIN)
    return _fit(self, model, *a, ckpt_path=ckpt_path, **k)


L.Trainer.__init__, L.Trainer.fit = init, fit
from fragnnet.runner import init_run   # noqa: E402 - after the patch, so the runner builds the patched Trainer

init_run('config/template.yml', CFG, 'disabled', JOB, None)
log(ev='done')
