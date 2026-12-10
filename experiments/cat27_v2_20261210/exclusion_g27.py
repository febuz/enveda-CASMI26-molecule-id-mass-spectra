#!/usr/bin/env python3
"""Can G27 categories (or 27cat L2/L3/leaf nodes) be excluded for the hidden test, using training data alone?

Population: every training identity (inchikey14) whose split_v4 hash is TRAIN or DEV. Hash-HOLDOUT identities are
never read (they are filtered on the key column before any label is touched).

Part A - pipeline invariants of the host's label pipeline (all identities): components, charge, elements, mass.
Part B - category frequencies per source group: np-examples (the only test-like sample: same timsTOF recipe as the
         hidden test), enveda-180, public libraries. Clopper-Pearson bounds, expected count in a 400-molecule test,
         Good-Turing missing mass (N1/n) at G27, L2, L3 and leaf level.
Part C - pool pressure: share of R3DEV/R3TRAIN window candidates per G27 category (what an exclusion would remove).
No pandas. Output: out/exclusion_g27.json
"""
import hashlib, json, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import beta

TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
TAXO = Path('/media/knight2/claude-data/knight1/casmi26_27cat_20261210/out/public')
WORK = Path('/media/knight2/claude-data/knight1/cat27_v2_20261210')
OUT = WORK / 'out' / 'exclusion_g27.json'
N_TEST = 400
ALLOWED = set('H B C N O F Si P S Cl Se Br I'.split())


def h(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


def split_v4(k):
    v = h(k + 'np-v4') % 100
    return 'DEV' if v < 15 else ('HOLDOUT' if v < 30 else 'TRAIN')


def init():
    global G27, Chem, Descriptors
    sys.path.insert(0, str(TAXO))
    import categories_f766385f as G27
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors
    RDLogger.DisableLog('rdApp.*')


def describe(smi):
    m = Chem.MolFromSmiles(smi) if smi else None
    if m is None:
        return (smi, None, None, None, None, None, None)
    ncomp = len(Chem.GetMolFrags(m))
    charges = [a.GetFormalCharge() for a in m.GetAtoms()]
    net = int(sum(charges))
    # permanent cation: a positive atom without H that is not balanced by a negative atom (quaternary N, P, S)
    perm = any(a.GetFormalCharge() > 0 and a.GetTotalNumHs() == 0 and a.GetSymbol() in ('N', 'P', 'S') for a in m.GetAtoms()) and net > 0
    elems = sorted({a.GetSymbol() for a in m.GetAtoms()} - ALLOWED)
    return (smi, G27.category_of_mol(m), ncomp, net, perm, ','.join(elems), float(Descriptors.ExactMolWt(m)))


def cp(k, n, a=0.05):
    lo = 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a / 2, k + 1, n - k))
    ub1 = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))   # one-sided 95 % upper bound
    return lo, hi, ub1


def good_turing(labels):
    c = Counter(labels)
    n = sum(c.values()); n1 = sum(1 for v in c.values() if v == 1); n2 = sum(1 for v in c.values() if v == 2)
    chao1 = len(c) + (n1 * n1 / (2 * n2) if n2 else n1 * (n1 - 1) / 2)
    return {'n': n, 'observed_nodes': len(c), 'singletons': n1, 'doubletons': n2, 'missing_mass_N1_over_n': round(n1 / n, 4) if n else None,
            'chao1_total_nodes': round(chao1, 1)}


def main():
    t0 = time.time()
    tr = pl.read_parquet(TRAIN, columns=['ingest_lib', 'inchikey14', 'normalized_smiles', 'adduct'])
    keys = tr.select('inchikey14').unique()
    keys = keys.with_columns(pl.col('inchikey14').map_elements(split_v4, return_dtype=pl.String).alias('split'))
    keep = keys.filter(pl.col('split') != 'HOLDOUT')
    tr = tr.join(keep, on='inchikey14', how='semi')                       # hash-HOLDOUT never past this line
    ids = tr.group_by('inchikey14').agg(pl.col('normalized_smiles').first().alias('smiles'), pl.col('ingest_lib').unique().alias('libs'),
                                        pl.col('adduct').unique().alias('adducts'))
    ids = ids.with_columns(pl.col('libs').list.contains('enveda-np-examples').alias('in_np'), pl.col('libs').list.contains('enveda-180').alias('in_e180'),
                           (pl.col('libs').list.set_difference(['enveda-180', 'enveda-np-examples']).list.len() > 0).alias('in_public'))
    with Pool(16, initializer=init) as p:
        rows = p.map(describe, ids['smiles'].to_list(), chunksize=2000)
    d = pl.DataFrame(rows, schema=['smiles', 'g27', 'ncomp', 'net_charge', 'perm_cation', 'bad_elems', 'mass'], orient='row')
    ids = ids.with_columns(d.drop('smiles'))
    res = {'population': {'identities_train_dev': ids.height, 'holdout_identities_dropped_unread': keys.height - keep.height,
                          'np_examples': int(ids['in_np'].sum()), 'enveda180': int(ids['in_e180'].sum()), 'public': int(ids['in_public'].sum())}}

    # Part A: invariants per group
    groups = {'all': ids, 'np_examples': ids.filter('in_np'), 'enveda180_only': ids.filter(pl.col('in_e180') & ~pl.col('in_public')),
              'public': ids.filter('in_public')}
    inv = {}
    for g, x in groups.items():
        inv[g] = {'n': x.height, 'multi_component': int((x['ncomp'] > 1).sum()), 'net_charge_nonzero': int((x['net_charge'] != 0).sum()),
                  'permanent_cation': int(x['perm_cation'].sum()), 'element_outside_allowed': int((x['bad_elems'] != '').sum()),
                  'unparsable': int(x['g27'].is_null().sum()),
                  'mass_q': [round(float(v), 1) for v in np.nanquantile(x['mass'].drop_nulls().to_numpy(), [0, .01, .05, .5, .95, .99, 1])],
                  'mass_outside_157_1159': int(((x['mass'] < 157) | (x['mass'] > 1159)).sum())}
    pc = ids.filter(pl.col('perm_cation'))
    inv['permanent_cation_adducts'] = Counter(a for lst in pc['adducts'].to_list() for a in lst).most_common(8)
    res['invariants'] = inv

    # Part B: category frequencies and bounds
    npx = groups['np_examples']; n_np = npx.height
    cats = sorted(ids['g27'].drop_nulls().unique().to_list())
    tab = []
    for c in cats:
        k = int((npx['g27'] == c).sum()); lo, hi, ub1 = cp(k, n_np)
        row = {'g27': c, 'np_k': k, 'np_share': round(k / n_np, 4), 'np_ci95': [round(lo, 4), round(hi, 4)], 'np_ub95_one_sided': round(ub1, 4),
               'expected_in_test_400': round(400 * k / n_np, 1), 'ub_count_in_test_400': round(400 * ub1, 1),
               'p_at_least_one_in_test_at_ub': round(1 - (1 - ub1) ** N_TEST, 3)}
        for g in ('enveda180_only', 'public', 'all'):
            x = groups[g]; row[g + '_share'] = round(float((x['g27'] == c).sum()) / x.height, 4)
        tab.append(row)
    res['g27_table'] = sorted(tab, key=lambda r: -r['np_k'])
    res['good_turing'] = {'g27_np_examples': good_turing(npx['g27'].to_list())}

    # leaves for the np-examples (and a public NP-like reference: public identities, seeded sample of 5000)
    sys.path.insert(0, str(TAXO))
    from assign_27cat import Assigner
    A = Assigner(TAXO)
    a_np = A.assign(npx['smiles'].to_list())
    for lvl in ('l2_id', 'l3_id', 'l4_id'):
        res['good_turing'][lvl + '_np_examples'] = good_turing([r.get(lvl) for r in a_np if r.get(lvl)])
    samp = groups['public'].sample(n=5000, seed=20261210)
    a_pub = A.assign(samp['smiles'].to_list())
    for lvl in ('l1_id', 'l2_id', 'l3_id', 'l4_id'):
        res['good_turing'][lvl + '_public_sample5000'] = good_turing([r.get(lvl) for r in a_pub if r.get(lvl)])
    # how many np-example leaves / L2 nodes are covered by the public sample (overlap = transfer of a leaf-level prior)
    pub_l2 = {r.get('l2_id') for r in a_pub}; pub_l4 = {r.get('l4_id') for r in a_pub}
    res['np_nodes_seen_in_public_sample'] = {'l2': round(float(np.mean([r.get('l2_id') in pub_l2 for r in a_np])), 3),
                                             'l4': round(float(np.mean([r.get('l4_id') in pub_l4 for r in a_np])), 3)}

    # Part C: pool pressure in R3 windows (G27 of candidates, labels from the pinned handoff files)
    pp = {}
    base = Path('/media/knight2/claude-data/knight1')
    for tag, frame in (('r3dev', 'finalist_replay_20261209/inputs'), ('r3train', 'five_mart_20261210/frame_r3train')):
        cf = base / 'cat27_handoff' / f'cand_categories_{tag}.parquet'          # pinned handoff (smiles, cat27, cat27_id)
        cc = pl.read_parquet(cf).select(pl.col('smiles').alias('cand_smiles'), pl.col('cat27').alias('g27')).unique('cand_smiles')
        lab = pl.read_parquet(base / frame / 'labels.parquet', columns=['molecule_id', 'cand_key', 'rank_e5'])
        dump = pl.read_parquet(base / frame / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', 'cand_smiles'])
        w = dump.join(lab, on=['molecule_id', 'cand_key']).filter(pl.col('rank_e5') <= 100).join(cc, on='cand_smiles', how='left')
        vc = w['g27'].fill_null('unlabelled').value_counts(normalize=True).sort('proportion', descending=True)
        pp[tag] = {'source': str(cf), 'rows_top100': w.height, 'share': {r[0]: round(r[1], 4) for r in vc.rows()}}
    res['pool_pressure_top100'] = pp
    res['seconds'] = round(time.time() - t0, 1)
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('population', 'good_turing', 'np_nodes_seen_in_public_sample')}, indent=1))


if __name__ == '__main__':
    main()
