"""Validation pass of FraGNNet checkpoints on the training config's own val split (Claude, 7 December 2026).

Purpose: checkpoint selection for channel f (PREREG_P1_P3 addendum "E1SF checkpoint and GPU inference", 07-12). The rule
registered there is argmax val_cos_sim_0.01_epoch/mean (the training config's checkpoint_metric) over the listed
checkpoints, each measured by this script in one process, so every candidate gets the same val loader and code path.

How: lightning's Trainer.fit is patched for this process only. init_run builds model, train/val loaders and the trainer
from the unchanged config exactly as for training (overrides: disable_checkpoints=True, so no ModelCheckpoint is made and
the post-run checkpoint cleanup is skipped; eval_test_split=False). The patched fit runs trainer.validate(model, val_dl,
ckpt_path=c) for each checkpoint c and writes the metrics. Nothing in tmp_ckpt*/ is read or written.
Usage (cwd = the fragnnet repo, FraGNNet venv): python fgn_val.py CONFIG OUT_JSON CKPT [CKPT ...]
"""
import hashlib, json, sys, time
from pathlib import Path

import lightning as L

CFG, OUT, CKPTS = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
METRIC = 'val_cos_sim_0.01_epoch/mean'
res = {'what': 'FraGNNet val pass per checkpoint', 'config': CFG, 'metric': METRIC, 'checkpoints': [],
       'utc_start': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def fit(self, model, train_dl=None, val_dl=None, ckpt_path=None, **k):
    for c in CKPTS:
        t = time.time()
        out = self.validate(model, dataloaders=val_dl, ckpt_path=c, verbose=False)
        m = {kk: float(v) for kk, v in (out[0] if out else {}).items()}
        res['checkpoints'].append({'ckpt': c, 'sha256': sha256(c), 'val': m.get(METRIC), 'metrics': m, 'seconds': round(time.time() - t, 1)})
        OUT.write_text(json.dumps(res, indent=1))   # after each checkpoint, so a stop keeps the finished ones
        print(json.dumps({'ckpt': c, METRIC: m.get(METRIC)}), flush=True)


L.Trainer.fit = fit
from fragnnet.runner import init_run   # noqa: E402 - after the patch

init_run('config/template.yml', CFG, 'disabled', 'casmi_val_20261207', ['disable_checkpoints=True', 'eval_test_split=False'])
ok = [c for c in res['checkpoints'] if c['val'] is not None]
for c in res['checkpoints']:
    if c['val'] is None:
        print('NO METRIC', c['ckpt'], 'keys:', sorted(c['metrics']), flush=True)
# Reproduction check (added 07-12 01:45 UTC, before any val pass ran): the LAST checkpoint is an epoch-end checkpoint whose
# ModelCheckpoint state stores the val the training logged for it (current_score). This pass must reproduce it to 1e-4,
# otherwise the other candidates are not measured the same way and no checkpoint is selected (best = None, job stops).
import torch   # noqa: E402
st = torch.load(CKPTS[-1], map_location='cpu', weights_only=False).get('callbacks', {})
ref = next((float(v['current_score']) for k, v in st.items() if k.startswith('ModelCheckpoint') and v.get('monitor') == METRIC
            and v.get('current_score') is not None), None)
got = res['checkpoints'][-1]['val'] if res['checkpoints'] else None
res['reproduction_check'] = {'ckpt': CKPTS[-1], 'logged_val': ref, 'pass_val': got, 'tol': 1e-4,
                             'pass': ref is not None and got is not None and abs(got - ref) <= 1e-4}
print('REPRO', json.dumps(res['reproduction_check']), flush=True)
res['best'] = max(ok, key=lambda c: c['val'])['ckpt'] if ok and res['reproduction_check']['pass'] else None
res['utc_end'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
OUT.write_text(json.dumps(res, indent=1))
print('BEST', res['best'], flush=True)
