"""Decomposition probe for Kaggle: keep the driver's list only for library-locked views (Claude, 7 December 2026).

Purpose (PREREG_P1_P3 addendum "V39ab decomposition probe", 07-12): measure on the hidden test how much of V39s's LB
(0.385) comes from views whose E0 top-1 has a structural library hit (dmax >= 0.7). Only the LB can say this (G-test).
* E0 top-1 per view = rank 1 of the driver's E5 frame by baseline, after dedup per (view, cand_key) keeping the highest
  baseline, ties by cand_key (arm_step.py / prepare_e5_full.py). Locked = that row's dmax >= 0.7 (e_arms strata rule).
* Locked views keep the driver's submission row and molecule_detail row unchanged, byte for byte.
* Every other view, including views absent from the dump, gets the single SMILES 'C' (methane, key VNWKTOKETHGBQD). The
  test masses are 157-1,159 Da, so methane cannot be an answer: these views score exactly 0.
* Therefore probe LB = (sum of V39s reciprocal ranks over locked views) / n_molecules, if V39s's driver output on the
  hidden test is the one V39s scored (same driver; the --e5-dump flag does not change the output).
Writes submission.csv, molecule_detail.jsonl and submission_audit.json (status passed, new sha, probe_step block).
Usage: python3 probe_step.py --work W --dump W/e5_dump.parquet
"""
import argparse, hashlib, json, time
from pathlib import Path

import polars as pl

LOCK_DMAX = 0.7
FILL_SMILES, FILL_KEY = 'C', 'VNWKTOKETHGBQD'


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('--work', required=True); ap.add_argument('--dump', required=True)
    a = ap.parse_args(argv); t0 = time.monotonic(); work = Path(a.work)
    raw = pl.read_parquet(a.dump, columns=['molecule_id', 'cand_key', 'baseline', 'dmax'])
    d = raw.sort(['molecule_id', 'baseline', 'cand_key'], descending=[False, True, False], maintain_order=True) \
           .unique(subset=['molecule_id', 'cand_key'], keep='first', maintain_order=True)
    top = d.group_by('molecule_id', maintain_order=True).first()
    locked = set(top.filter(pl.col('dmax') >= LOCK_DMAX)['molecule_id'].to_list())
    sub = pl.read_csv(work / 'submission.csv', schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
    detail = [json.loads(l) for l in (work / 'molecule_detail.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    ids = sub['molecule_id'].to_list(); assert len(ids) == len(set(ids)) == len(detail), 'submission/detail size mismatch'
    in_dump = set(top['molecule_id'].to_list())
    old = dict(zip(ids, sub['smiles'].to_list()))
    new_s, newd = {}, []
    for dd in detail:
        m = dd['molecule_id']
        if m in locked:
            new_s[m] = old[m]; newd.append(dd)
        else:
            new_s[m] = FILL_SMILES; newd.append({**dd, 'smiles': [FILL_SMILES], 'keys': [FILL_KEY]})
    tmp = work / 'submission.probe.pending.csv'
    pl.DataFrame({'molecule_id': ids, 'smiles': [new_s[m] for m in ids]}).write_csv(tmp)
    tmp.replace(work / 'submission.csv')
    (work / 'molecule_detail.jsonl').write_text(''.join(json.dumps(dd) + '\n' for dd in newd), encoding='utf-8')
    st = {'lock_rule': f'E0 top-1 dmax >= {LOCK_DMAX}', 'molecules': len(ids), 'locked_views': len(locked & set(ids)),
          'masked_views': len(set(ids) - locked), 'views_not_in_dump': len(set(ids) - in_dump), 'fill_smiles': FILL_SMILES,
          'script_sha256': sha(__file__), 'dump_sha256': sha(a.dump), 'seconds': round(time.monotonic() - t0, 1)}
    audit = json.loads((work / 'submission_audit.json').read_text())
    audit.update(status='passed', submission_sha256=sha(work / 'submission.csv'), probe_step=st)
    (work / 'submission_audit.json').write_text(json.dumps(audit, indent=1))
    print(json.dumps(st))


if __name__ == '__main__':
    main()
