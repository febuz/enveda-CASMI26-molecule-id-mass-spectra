"""Parity read of a Track B scorer replica against the published original (Claude, 8 December 2026).
The rule is pre-registered in replicators_20261208/PREREG_REPLICAS.md, written before any replica output existed.

* Both checkpoints are scored in one process by the sanpier kit's own validate() with the same candidate sets: the kit's
  diagnostic holdout of the v80 prepare (seed 20261023, val_fraction 0.1, 1000 molecules, 256 candidates).
* Both are full-data models, so these molecules are training identities of both. The numbers are a like-for-like parity
  read, not a quality estimate.
* Checkpoints load with torch.load(weights_only=True). There is no fallback to pickle for third-party files.

Reports:
* MRR@25 of each model and the difference rep - orig;
* top-1 agreement;
* Spearman of the per-molecule ranks;
* the last refit-epoch loss of each, from the refit histories, and their ratio.

Usage: python3 rep_parity.py NAME ORIG_PT ORIG_CFG REP_PT REP_CFG OUT_JSON [ORIG_REFIT_HIST REP_REFIT_HIST]
"""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np
import torch

STAGE = Path('/media/knight2/claude-data/knight1/trackb_20261207/s1_v80/kit_staged')
V80CFG = Path('/media/knight2/claude-data/knight1/trackb_20261207/s1_v80/bundle/config.json')
MODEL_KEYS = ('width', 'heads', 'layers', 'embedding', 'dropout', 'fp_bits', 'max_peaks', 'n_adduct_ids')
sys.path.insert(0, str(STAGE))
import train  # noqa: E402  staged kit (v80 patches; model.py with n_adduct_ids)

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(pt, cfg_path, base, device):
    mcfg = dict(base); own = json.loads(Path(cfg_path).read_text())
    mcfg.update({k: own[k] for k in MODEL_KEYS if k in own}); mcfg.setdefault('n_adduct_ids', 11)
    ck = torch.load(pt, map_location='cpu', weights_only=True)
    sd = ck['state_dict'] if isinstance(ck, dict) and 'state_dict' in ck else ck
    m = train.SpectrumCandidateModel(mcfg).to(device); m.load_state_dict(sd, strict=True); m.eval()
    return m, {k: mcfg.get(k) for k in MODEL_KEYS}, (ck.get('epoch'), ck.get('stage')) if isinstance(ck, dict) else (None, None)


def last_loss(p):
    h = json.loads(Path(p).read_text()); return float(h[-1]['loss']), len(h)


def main():
    name, opt, ocfg, rpt, rcfg, out = sys.argv[1:7]
    t0 = time.time(); device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    cfg = json.loads(V80CFG.read_text())
    data = train.Data(cfg); cand = train.candidate_sets(data, cfg)
    om, oc, oe = load(opt, ocfg, cfg, device); rm, rc, re_ = load(rpt, rcfg, cfg, device)
    so, fo = train.validate(om, data, cand, device, cfg); sr, fr = train.validate(rm, data, cand, device, cfg)
    j = fo[['key', 'rank', 'top1']].merge(fr[['key', 'rank', 'top1']], on='key', suffixes=('_o', '_r'))
    ro, rr = j.rank_o.rank().to_numpy(), j.rank_r.rank().to_numpy()
    res = dict(name=name, n_molecules=int(len(j)), mrr25_orig=so, mrr25_rep=sr, delta_mrr25=sr - so,
               top1_orig=float(j.top1_o.mean()), top1_rep=float(j.top1_r.mean()),
               top1_agreement=float((j.top1_o == j.top1_r).mean()), spearman_rank=float(np.corrcoef(ro, rr)[0, 1]),
               orig=dict(pt=opt, sha256=sha(opt), cfg=oc, epoch_stage=oe), rep=dict(pt=rpt, sha256=sha(rpt), cfg=rc, epoch_stage=re_),
               diagnostic=dict(work=cfg['work'], seed=cfg['seed'], val_candidates=cfg['val_candidates'],
                               max_validation_molecules=cfg['max_validation_molecules']),
               note='both models trained on all molecules: parity read, not a quality estimate', seconds=round(time.time() - t0))
    if len(sys.argv) > 8:
        (lo, no), (lr, nr) = last_loss(sys.argv[7]), last_loss(sys.argv[8])
        res.update(refit_last_loss_orig=lo, refit_epochs_orig=no, refit_last_loss_rep=lr, refit_epochs_rep=nr, refit_loss_ratio=lr / lo)
    res['within_delta'] = bool(abs(res['delta_mrr25']) <= 0.02 and ('refit_loss_ratio' not in res or abs(res['refit_loss_ratio'] - 1) <= 0.05))
    Path(out).write_text(json.dumps(res, indent=2)); print(json.dumps(res), flush=True)


if __name__ == '__main__':
    main()
