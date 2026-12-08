"""TB-fix part 2 (PREREG_TRACKB 0.60 route; IMPROVEMENT_PLAN_2026-12-08 priority 4): label-free key-space check of E180X.

E180X (upstream cell 26, version 1.0.1) demotes a candidate when its key is in
  tier A = enveda-180 train keys - natural keys, or tier B = (other train keys - enveda-180) - natural keys,
with natural keys = pool_meta.key (src >= 2) | natural_products.ik14 | natural_products.scorer_key.
It keys a candidate by the RAW InChIKey-14 of its SMILES (Chem.MolToInchiKey(m)[:14]), and takes train keys from
train.inchikey14 as stored. The metric key is IK14 after RemoveStereochemistry and the canonical tautomer.

Check (registered rule: fix only if the hit rates differ by >= 2 percentage points):
  * current: flags from raw candidate keys against the sets built exactly as E180X builds them;
  * metric-consistent: the same sets with every member re-keyed to the metric key (train and natural-product SMILES
    re-keyed; pool_meta.key and scorer_key kept as stored, and also re-keyed from pool_meta.smiles), and the
    candidate's metric key.
Population: a seeded uniform sample of pool_meta rows (the base's candidate pool), as in keyjoin_check.py (K13).
Usage: python3 keyjoin_e180x.py IN_DIR TRAIN_PARQUET N WORKERS > keyjoin_e180x_N.json   (prints JSON only)
"""
import json, random, sys
from multiprocessing import Pool

import pyarrow.parquet as pq

SEED = 20261207


def keys(s):
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    global _T
    try:
        _T
    except NameError:
        _T = rdMolStandardize.TautomerEnumerator()
    try:
        m = Chem.MolFromSmiles(s)
        if m is None:
            return s, '', ''
        raw = Chem.MolToInchiKey(m)[:14]
        m2 = Chem.Mol(m); Chem.RemoveStereochemistry(m2)
        mk = Chem.MolToInchiKey(_T.Canonicalize(m2))[:14]
        return s, raw, mk
    except Exception:
        return s, '', ''


def main():
    d, train, n, workers = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    from rdkit import rdBase
    tr = pq.read_table(train, columns=['ingest_lib', 'inchikey14', 'normalized_smiles']).to_pylist()
    pm = pq.read_table(f'{d}/casmi26-v2-pool/pool_meta.parquet', columns=['key', 'smiles', 'src']).to_pylist()
    npt = pq.read_table(f'{d}/natural_products.parquet', columns=['ik14', 'scorer_key', 'smiles']).to_pylist()

    # sets exactly as E180X builds them (stored keys)
    e180 = {r['inchikey14'] for r in tr if r['ingest_lib'] == 'enveda-180' and r['inchikey14']}
    other = {r['inchikey14'] for r in tr if r['ingest_lib'] not in ('enveda-180', 'enveda-np-examples') and r['inchikey14']}
    nat = {r['key'] for r in pm if (r['src'] or 0) >= 2 and r['key']} | {r['ik14'] for r in npt if r['ik14']} \
        | {r['scorer_key'] for r in npt if r['scorer_key']}
    tier_a, tier_b = e180 - nat, (other - e180) - nat

    # SMILES to re-key: train rows (e180 + other), natural products, pool rows with src >= 2, the candidate sample
    idx = sorted(random.Random(SEED).sample(range(len(pm)), min(n, len(pm))))
    smiles = {r['normalized_smiles'] for r in tr if r['normalized_smiles'] and r['ingest_lib'] != 'enveda-np-examples'}
    smiles |= {r['smiles'] for r in npt if r['smiles']} | {r['smiles'] for r in pm if (r['src'] or 0) >= 2 and r['smiles']}
    smiles |= {pm[i]['smiles'] for i in idx if pm[i]['smiles']}
    with Pool(workers) as p:
        K = dict((s, (raw, mk)) for s, raw, mk in p.imap_unordered(keys, sorted(smiles), chunksize=500))
    mk = lambda s: K.get(s, ('', ''))[1]
    rawk = lambda s: K.get(s, ('', ''))[0]

    e180_m = {mk(r['normalized_smiles']) for r in tr if r['ingest_lib'] == 'enveda-180'} - {''}
    other_m = {mk(r['normalized_smiles']) for r in tr if r['ingest_lib'] not in ('enveda-180', 'enveda-np-examples')} - {''}
    nat_m = ({mk(r['smiles']) for r in npt} | {mk(r['smiles']) for r in pm if (r['src'] or 0) >= 2}
             | {r['key'] for r in pm if (r['src'] or 0) >= 2 and r['key']} | {r['scorer_key'] for r in npt if r['scorer_key']}) - {''}
    tier_a_m, tier_b_m = e180_m - nat_m, (other_m - e180_m) - nat_m

    # how the stored train key relates to the computed keys (train.inchikey14 key space)
    trs = [r for r in tr if r['normalized_smiles'] and r['inchikey14'] and r['ingest_lib'] != 'enveda-np-examples']
    trs = random.Random(SEED).sample(trs, min(20000, len(trs)))
    train_eq_raw = sum(r['inchikey14'] == rawk(r['normalized_smiles']) for r in trs) / len(trs)
    train_eq_metric = sum(r['inchikey14'] == mk(r['normalized_smiles']) for r in trs) / len(trs)

    rows = []
    for i in idx:
        s = pm[i]['smiles']; r_, m_ = K.get(s, ('', ''))
        if not r_:
            continue
        a_cur = r_ in tier_a; b_cur = (not a_cur) and r_ in tier_b
        a_met = m_ in tier_a_m; b_met = (not a_met) and m_ in tier_b_m
        rows.append((s, r_, m_, a_cur, b_cur, a_met, b_met))
    N = len(rows)
    rate = lambda j: round(sum(r[j] for r in rows) / N, 4)
    a_only_cur = [r for r in rows if r[3] and not r[5]]; a_only_met = [r for r in rows if r[5] and not r[3]]
    b_only_cur = [r for r in rows if r[4] and not r[6]]; b_only_met = [r for r in rows if r[6] and not r[4]]
    rep = {
        'rdkit': rdBase.rdkitVersion, 'seed': SEED, 'pool_rows': len(pm), 'sample': N,
        'sets_stored': {'e180': len(e180), 'other': len(other), 'natural': len(nat), 'tier_a': len(tier_a), 'tier_b': len(tier_b)},
        'sets_metric': {'e180': len(e180_m), 'other': len(other_m), 'natural': len(nat_m), 'tier_a': len(tier_a_m), 'tier_b': len(tier_b_m)},
        'train_inchikey14_eq_raw': round(train_eq_raw, 4), 'train_inchikey14_eq_metric': round(train_eq_metric, 4),
        'raw_ne_metric_in_sample': round(sum(r[1] != r[2] for r in rows) / N, 4),
        'tier_a_rate_current': rate(3), 'tier_a_rate_metric': rate(5),
        'tier_b_rate_current': rate(4), 'tier_b_rate_metric': rate(6),
        'tier_a_gap_pp': round(100 * (rate(3) - rate(5)), 2), 'tier_b_gap_pp': round(100 * (rate(4) - rate(6)), 2),
        'tier_a_flag_disagree_pp': round(100 * (len(a_only_cur) + len(a_only_met)) / N, 2),
        'tier_b_flag_disagree_pp': round(100 * (len(b_only_cur) + len(b_only_met)) / N, 2),
        'a_only_current': len(a_only_cur), 'a_only_metric': len(a_only_met),
        'b_only_current': len(b_only_cur), 'b_only_metric': len(b_only_met),
        'examples_a_only_current': [dict(smiles=r[0][:90], raw=r[1], metric=r[2]) for r in a_only_cur[:5]],
        'examples_a_only_metric': [dict(smiles=r[0][:90], raw=r[1], metric=r[2]) for r in a_only_met[:5]],
        'rule': 'fix only if a hit-rate gap is >= 2 pp (PREREG_TRACKB TB-fix bundle); flag disagreement is reported, not a criterion',
    }
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
