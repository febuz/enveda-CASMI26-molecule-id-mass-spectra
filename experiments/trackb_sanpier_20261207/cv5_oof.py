"""CV5 out-of-fold score from the five fold reads (Claude, 8 December 2026; PREREG_TRACKB.md addendum 11:35 UTC).

Input: the strata JSONs of tb_eval_strata.py, one per fold (each read on its own fold's validation identities).
Per stratum (A, B, T, ALL) of the extended read: OOF MRR25 = identity-weighted mean over the folds (= the mean over all
identities), per-fold values and their SD. Per fold: train MRR25 (2,000 seeded train identities), validation MRR25 and
the gap in percent (owner rule: report train, validation and gap). The kit-set read (1,000 per fold) is reported too.
Missing folds are listed and the result is marked partial.
Usage: python3 cv5_oof.py STRATA_F0.json,...,STRATA_F4.json > cv5_oof.json
"""
import json, sys
from pathlib import Path

import numpy as np


def main():
    paths = [Path(p) for p in sys.argv[1].split(',')]
    reads = {i: json.loads(p.read_text()) for i, p in enumerate(paths) if p.exists()}
    res = dict(folds_read=sorted(reads), folds_missing=[i for i, p in enumerate(paths) if not p.exists()], oof={}, kit_set={}, per_fold={})
    res['partial'] = bool(res['folds_missing'])
    for part, key in (('oof', 'strata_ext'), ('kit_set', 'strata')):
        for s in ('A', 'B', 'T', 'ALL'):
            v = np.array([reads[i][key][s]['mrr25'] for i in reads]); n = np.array([reads[i][key][s]['identities'] for i in reads])
            res[part][s] = dict(mrr25=float((v * n).sum() / n.sum()), identities=int(n.sum()), fold_mrr25=[round(float(x), 4) for x in v],
                                fold_sd=float(v.std(ddof=1)) if len(v) > 1 else None)
    for i, r in reads.items():
        g = r['gap']
        res['per_fold'][i] = dict(train_mrr25=g['train_mrr25'], val_mrr25=g['val_mrr25'], gap_pct=g['gap_pct'], arm=r['arm'], work=r['work'])
    gaps = [res['per_fold'][i]['gap_pct'] for i in reads]
    res['gap_pct_mean'] = float(np.mean(gaps)) if gaps else None
    print(json.dumps(res, indent=2))


if __name__ == '__main__':
    main()
