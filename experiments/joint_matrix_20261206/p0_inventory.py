"""P0 joint-matrix inventory (Claude, 6 December 2026).

Plan: docs/PLAN_INTEGRATED_RANKER_2026-12-06.md, step 1 + the codex addendum.
Spec: docs/CLOSED_LEARNING_LOOP_PLAN_2026-12-06.rst, section 9, P0.

What it does:
* inventories which per-query x per-candidate scores already exist on labelled queries, on node2;
* for each artifact: counts, columns, label availability, file sha256;
* upstream exposure of identities against our own training split (CAS9 / U-head: h64(ik14+'fpval') % 100 >= 3 among
  identities outside exclusions 0c1b5b28).

Read-only, CPU only, Polars (no pandas), at most 4 threads.
Usage: POLARS_MAX_THREADS=4 python3 p0_inventory.py OUT.json
"""
import glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import polars as pl

T0 = time.monotonic()
R3 = '/mnt/pmem1/casmi26/runs/r3/panels'
C1 = '/mnt/pmem1/casmi26/runs/c1_residual_20261201/prepared'
UMS_POOL = '/media/knight2/claude-data/knight1/casmi26_ultrams/runs/pool_v1'
FIORA = '/media/knight2/claude-data/knight1/fiora_a4_20261206'
EXCL = '/mnt/pmem1/casmi26/runs/rt/input/casmi26-fpnet-v7-node2-a5000-20261128/fpnet_excluded_identities.json'


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def h100(k):
    return int.from_bytes(hashlib.sha256((k + 'fpval').encode()).digest()[:8], 'big') % 100


excl = set(json.load(open(EXCL)))


def exposure(keys):
    ks = sorted({k[:14] for k in keys})
    out = {'identities': len(ks), 'in_exclusions_0c1b5b28': sum(k in excl for k in ks)}
    rest = [h100(k) for k in ks if k not in excl]
    out.update({'own_train_split_mod_ge3': sum(v >= 3 for v in rest), 'own_dev_sel_mod0': sum(v == 0 for v in rest),
                'own_blind_mod12': sum(v in (1, 2) for v in rest)})
    out['upstream_safe_vs_own_training'] = out['own_train_split_mod_ge3'] == 0
    return out


inv = {'what': 'P0 joint-matrix inventory: existing per-query x per-candidate scores on labelled queries (node2)',
       'exclusions_sha256': sha(EXCL), 'artifacts': {}, 'pandas_imported': 'pandas' in sys.modules}

# A. R3 panels (E5 recipe reconstruction; driver-level features)
f = sorted(glob.glob(f'{R3}/p*/panels/*.parquet'))
lf = pl.scan_parquet(f)
cols = list(lf.collect_schema().keys())
d = lf.select('mid', 'key', 'label', 'truth_in_cands', 'n_cand').collect()
per_q = d.group_by('mid').agg(pl.col('label').sum().alias('pos'), pl.len().alias('cands'),
                              pl.col('truth_in_cands').first().alias('tic'))
inv['artifacts']['r3_panels'] = {
    'path': R3, 'files': len(f), 'files_sha256_of_shas': hashlib.sha256(''.join(sha(p) for p in f).encode()).hexdigest(),
    'rows': d.height, 'queries': per_q.height, 'candidates_per_query_median': float(per_q['cands'].median()),
    'truth_in_candidates_rate': round(float(per_q['tic'].mean()), 4), 'queries_with_positive': int((per_q['pos'] > 0).sum()),
    'columns': cols, 'n_columns': len(cols), 'label': 'label (exact metric key match, per the panel builder)',
    'query_id': "mid = 'NP_<ik14>_<draw>' (synthetic query, not a train row); spectrum-row mapping still to derive",
    'exposure': exposure(d['key'].to_list()), 'production_parity': False,
    'status': 'exploratory E5 recipe reconstruction (r3 panels); feature store substrate candidate'}

# B. C1 prepared subset (R3TRAIN / R3DEV roles + CAS9 scores)
f = sorted(glob.glob(f'{C1}/p[0-9][0-9].parquet'))
lf = pl.scan_parquet(f)
cols = list(lf.collect_schema().keys())
roles = lf.group_by('cohort').agg(pl.len().alias('rows'), pl.col('_group').n_unique().alias('queries'),
                                  pl.col('key').n_unique().alias('identities'), pl.col('label').sum().alias('positives')).collect()
keys = lf.select('key').unique().collect()['key'].to_list()
inv['artifacts']['c1_prepared'] = {
    'path': C1, 'files_sha256': {Path(p).name: sha(p) for p in f}, 'columns': cols,
    'roles': roles.sort('cohort').to_dicts(), 'exposure': exposure(keys),
    'preparation': {k: v for k, v in json.load(open(f'{C1}/preparation.json')).items() if k in ('status', 'production_panel_parity', 'holdout_opened', 'code_sha256')}}

# C. UltraMS pool features (pool level; RAW/CAS9/U)
for s in ('FRESHDEV', 'NP-DEV', 'BLIND'):
    p = f'{UMS_POOL}/ums_pool_feats_{s}.npz'
    z = np.load(p, allow_pickle=True)  # own artifact (ums_pool_test.py output) holds object arrays
    inv['artifacts'][f'ums_pool_{s}'] = {'path': p, 'sha256': sha(p),
                                         'arrays': {k: [list(z[k].shape), str(z[k].dtype)] for k in z.files}}

# D. FIORA A4 (FRESHDEV top-60), status only
rep = Path(FIORA, 'fiora_a4_report.json')
inv['artifacts']['fiora_a4'] = {'predictions_mgf_sha256': sha(f'{FIORA}/work/fiora_out.mgf'),
                                'report': sha(rep) if rep.exists() else None,
                                'status': 'report present' if rep.exists() else 'rerun running (CPU, 06-12 10:04 UTC)'}

inv['missing_at_driver_level'] = [
    'UltraMS U (v1 head), U2 (v2), S (Search) scores on the r3 panels: query->spectrum-row mapping needed',
    'FIORA, FraGNNet, ICE/GL atlas scores on the r3 panels',
    'production-parity check of r3 panels vs the V39s driver (production_parity false)']
inv['seconds'] = round(time.monotonic() - T0, 1)
Path(sys.argv[1]).write_text(json.dumps(inv, indent=1))
print(json.dumps({k: (v if k != 'artifacts' else list(v)) for k, v in inv.items()}, indent=1)[:3000])
