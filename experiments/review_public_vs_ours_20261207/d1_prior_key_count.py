"""D1 label-free count: does the V39s documentation prior miss candidates because of a key-space mismatch? (Claude, 7 December 2026)

Review finding D1 (plan 07-12): the V39s driver looks the prior up as POP.get(r['key']), where r['key'] is
official_key(smiles) = IK14 of RemoveStereochemistry + canonical tautomer (the metric key). own_pool_popularity.csv is keyed
'inchikey14'. If that column holds standard InChIKey14 (no tautomer canonicalisation), a candidate whose metric key differs
from its standard IK14 gets prior 0 although its structure is in the table.
Label-free: uses only the submitted candidate lists (molecule_detail.jsonl of V39s v1: SMILES + metric keys) and the prior
table; no answers. Counts, over all listed candidates and over rank-1 candidates:
* alias: metric key != standard IK14 of the listed SMILES;
* lost: metric key not in the table, standard IK14 in the table (prior 0 by the key mismatch);
* gained: metric key in the table, standard IK14 not in it.
Usage: python3 d1_prior_key_count.py MOLECULE_DETAIL_JSONL OWN_POOL_POPULARITY_CSV OUT_JSON
"""
import json, sys

import polars as pl
from rdkit import Chem, RDLogger

RDLogger.DisableLog('rdApp.*')


def main():
    detail, prior, out = sys.argv[1:4]
    pop = set(pl.read_csv(prior, columns=['inchikey14'], schema_overrides={'inchikey14': pl.String})['inchikey14'].drop_nulls().to_list())
    rows = [json.loads(x) for x in open(detail) if x.strip()]
    c = dict(candidates=0, alias=0, lost=0, gained=0, std_none=0, rank1=0, rank1_alias=0, rank1_lost=0, rank1_gained=0)
    mols_lost = set(); examples = []
    for r in rows:
        for i, (s, k) in enumerate(zip(r['smiles'], r['keys'])):
            m = Chem.MolFromSmiles(s); std = Chem.MolToInchiKey(m)[:14] if m is not None else None
            c['candidates'] += 1; c['rank1'] += i == 0
            if std is None:
                c['std_none'] += 1; continue
            if std != k:
                c['alias'] += 1; c['rank1_alias'] += i == 0
                lost, gained = (k not in pop and std in pop), (k in pop and std not in pop)
                c['lost'] += lost; c['gained'] += gained; c['rank1_lost'] += lost and i == 0; c['rank1_gained'] += gained and i == 0
                if lost:
                    mols_lost.add(r['molecule_id'])
                    if len(examples) < 10:
                        examples.append({'molecule_id': r['molecule_id'], 'rank': i + 1, 'smiles': s, 'metric_key': k, 'std_ik14': std})
    res = {'detail': detail, 'prior': prior, 'prior_keys': len(pop), 'molecules': len(rows), **c,
           'molecules_with_lost_candidate': len(mols_lost), 'examples_lost': examples,
           'note': 'placeholder test (train copy) lists of V39s v1; the hidden test lists differ. Label-free: no answers used.'}
    open(out, 'w').write(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != 'examples_lost'}))


if __name__ == '__main__':
    main()
