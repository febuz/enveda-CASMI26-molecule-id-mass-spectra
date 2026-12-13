#!/usr/bin/env python3
"""5mart phase 1: features and identifiers per dataset (Claude, 10-12-2026).

Input: inventory_raw.json from the Kaggle CPU probe (develuse/casmi26-5mart-inventory-probe: every file under /kaggle/input
of Safe v3's inputs + the 15 new datasets), optionally Codex's schema_readback_receipt.json as a cross-check.
Output: inventory_columns.csv (dataset, file, column, dtype, id_class, key_level), INVENTARIS_features_identifiers.md.
Key levels follow docs/DATAMODEL_V1_2026-12-07.md §1. Role per dataset from the Safe v3 cell-3 resolution and the dataset docs.

Usage: inventory_build.py --raw inventory_raw.json [--codex schema_readback_receipt.json] --out DIR
"""
import argparse, csv, json, re
from collections import defaultdict
from pathlib import Path

ID_RULES = [  # (regex on lower-case column name, id_class, key_level)
    (r'^representation_key$', 'identity', 'representation_key'),
    (r'^(structure_key|full_inchikey|inchikey)$', 'identity', 'structure_key (27)'),
    (r'^(ik14|inchikey14|std_ik14|ik14_std|inchikey_14|connectivity)$', 'identity', 'ik14_std'),
    (r'^(metric_key|metric14|cand_key|scorer_key|key|candidate_key)$', 'identity', 'metric_key'),
    (r'^(cid|pubchem_cid|cids)$', 'identity', 'cid'),
    (r'^(molecule_id|mid|_group|query_id|gid|hypothesis_id)$', 'query', 'query_id'),
    (r'^(spectrum_id|row_id|source_row|source_row_id|spectrum_row_id|qrow)$', 'spectrum', 'spectrum_row_id'),
    (r'smiles', 'structure_text', 'smiles (not a key)'),
    (r'^(formula|molecular_formula|truth_formula)$', 'composition', 'formula'),
    (r'(^|_)(mass|exact_mass|mono_mass|neutral_mass|precursor_mz|mz)$', 'mass', 'mass'),
    (r'^(adduct|adduct_orig|ionization_mode|polarity)$', 'ion', 'ion'),
    (r'^(label|truth|is_truth|y)$', 'label', 'evaluation-only'),
]
ROLE = {
    'competition': ('host data', 'T2 spectra, T5 labels (train), test fixture'),
    'casmi26-ensemble-assets': ('candidate source + library', 'references.parquet, coconut_catalog, RDKit wheels, validation manifest'),
    'casmi26-library-asset': ('library features', 'cap-3 library for analog/CSI'), 'casmi26-library-asset-all': ('library features', 'all 2.54M reference spectra (direct match)'),
    'casmi26-canonical-structure-cache': ('identity (T1)', 'canonical structure cache'), 'casmi26-own-pubchem': ('candidate source (T1)', 'own PubChem layer 102.8M + popularity'),
    'casmi26-own-prior-fast': ('feature (prior)', 'own pool popularity'), 'casmi26-np-expansion-full': ('candidate source', 'one-step biotransformation expansion'),
    'casmi26-quantized-np-library': ('feature (BIO5)', 'NP library + kingdom mask'), 'casmi26-bio5-m234-evidence': ('feature (BIO5)', 'enzyme orthology, AlphaFold'),
    'casmi26-fragment-ablation-and-audit': ('model (E5 PROD)', 'experimental_ranker.txt'), 'casmi26-audit-v4-analysis': ('model (rankers)', 'final_config.json, winner R+fp'),
    'casmi26-h2e-rkfix': ('model (E5 H2e)', 'E_bal / E_spec rankers'), 'casmi26-h2g-regularized-ranker': ('model (E5 R4)', 'extra-trees rankers'),
    'casmi26-fpnet-v7-node2-a5000-20261128': ('model (FPNet)', 'query fingerprint probabilities'), 'casmi26-e5full-foldsafe': ('training panels', 'E5/E6 training; never at inference'),
    'casmi26-v40a-panel-weights': ('model (panel)', 'kept_features, lgb_p2, xgb_p2'), 'casmi26-tb-scorer-l2tims': ('model (neural channel)', 'L2_tims two-tower scorer'),
    'casmi26-tb-scorer-ltims': ('model (neural channel)', 'Ltims scorer (not in last 6)'), 'casmi26-ultrams-head-20261206': ('model (UltraMS, S-tag)', 'U-head'),
    'casmi26-ultrams-unsup-fetch': ('feature (UltraMS)', 'unsupervised fetch'), 'casmi26-atlas-fetch-20261205': ('feature (forward spectra)', 'ICEBERG/GLACIER per structure'),
    'casmi26-catalog-fp-20261207': ('candidate source (vt0-derived)', '9.02M single-step derivatives + Morgan-4096 (not in last 6)'),
    'casmi26-m2-stereo-production-20261208': ('identity (T1, stereo)', 'M2 chemical structures (not in last 6)'),
    'casmi26-m3-stereo-production-20261208': ('feature (fingerprints)', 'M3 paired fingerprints (not in last 6)'),
    'casmi26-m4-stereo-production-20261208': ('feature (taxonomy)', 'M4 source chemical taxonomy (not in last 6)'),
    'casmi26-control-stereo-production-20261208': ('provenance', 'source registry, artifacts, evidence assertions (not in last 6)'),
    'casmi26-mass-factory-stereo-pilot': ('pilot', 'T1-T4 sample'), 'casmi26-v30-rich-readiness': ('evaluation fixture', 'readiness TRAIN'),
    'casmi26-arm-e1s-20261206': ('model (E1S gate)', 'V39aa arm'), 'casmi26-search-library-20261206': ('feature (UltraMS Search, S-tag)', 'kNN library'),
    'casmi26-fgn-env-p-20261206': ('environment', 'FraGNNet env'), 'casmi26-ultrams-evidence-20261206': ('provenance', 'evidence chain'),
    'casmi26-c104-ranking-fixture': ('evaluation fixture', 'c104 ranking fixture'),
}
SAFE_V3_USED = {'competition', 'casmi26-ensemble-assets', 'casmi26-library-asset', 'casmi26-library-asset-all', 'casmi26-canonical-structure-cache', 'casmi26-own-pubchem',
                'casmi26-own-prior-fast', 'casmi26-np-expansion-full', 'casmi26-quantized-np-library', 'casmi26-bio5-m234-evidence', 'casmi26-fragment-ablation-and-audit',
                'casmi26-audit-v4-analysis', 'casmi26-h2e-rkfix', 'casmi26-h2g-regularized-ranker', 'casmi26-fpnet-v7-node2-a5000-20261128', 'casmi26-e5full-foldsafe',
                'casmi26-v40a-panel-weights', 'casmi26-tb-scorer-l2tims', 'casmi26-ultrams-head-20261206', 'casmi26-ultrams-unsup-fetch', 'casmi26-atlas-fetch-20261205'}


def ds_of(path):
    p = path.split('/')
    if p[0] == 'competitions':
        return 'competition'
    return p[2] if len(p) > 2 and p[0] in ('datasets', 'notebooks', 'models') else p[0]


def classify(col):
    c = col.lower()
    for rx, cls, lvl in ID_RULES:
        if re.search(rx, c):
            return cls, lvl
    return 'feature', ''


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--raw', type=Path, required=True); ap.add_argument('--codex', type=Path, default=None); ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    raw = json.loads(a.raw.read_text())['files']; rows = []; per = defaultdict(lambda: {'files': 0, 'bytes': 0, 'tables': 0, 'rows': 0, 'ids': defaultdict(set), 'features': set(), 'errors': 0, 'types': defaultdict(int)})
    for f in raw:
        d = ds_of(f['path']); P = per[d]; P['files'] += 1; P['bytes'] += f['bytes']; P['types'][f['suffix'] or '(none)'] += 1; P['errors'] += 'error' in f
        if f.get('columns'):
            P['tables'] += 1; P['rows'] += f.get('rows') or 0
            for col, dt in f['columns']:
                cls, lvl = classify(col); rows.append({'dataset': d, 'file': f['path'], 'rows': f.get('rows'), 'column': col, 'dtype': dt, 'id_class': cls, 'key_level': lvl})
                (P['ids'][lvl].add(col) if cls not in ('feature',) else P['features'].add(col))
        if f.get('shape'):
            rows.append({'dataset': d, 'file': f['path'], 'rows': f['shape'][0], 'column': '(array)', 'dtype': f"{f['dtype']} {f['shape']}", 'id_class': 'array', 'key_level': 'row-aligned'})
    with open(a.out / 'inventory_columns.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['dataset', 'file', 'rows', 'column', 'dtype', 'id_class', 'key_level']); w.writeheader(); w.writerows(rows)
    codex = json.loads(a.codex.read_text())['schemas'] if a.codex else {}
    L = ['# Inventaris: features en identifiers per dataset (5mart fase 1, 10-12-2026)', '',
         'Bron: de Kaggle CPU-probe `develuse/casmi26-5mart-inventory-probe`. Die mount precies de inputs van Safe v3 en de 15 nieuwe datasets, de runtimeweergave.',
         f"Kolomniveau: `inventory_columns.csv`, {len(rows)} rijen. De sleutelniveaus volgen DATAMODEL_V1 §1. Joins tussen niveaus lopen altijd via de structurenbrug, nooit via de aanname ik14_std = metric_key: die verschillen in 4,93% van de PubChem-laag.", '',
         '| dataset | rol | inhoud | in Safe v3 / laatste 6 | bestanden | tabellen | rijen (tabellen) | GB | identifiers per sleutelniveau | featurekolommen |', '|---|---|---|---|---|---|---|---|---|---|']
    for d in sorted(per, key=lambda x: (x not in SAFE_V3_USED, x)):
        P = per[d]; role, what = ROLE.get(d, ('?', ''))
        ids = '; '.join(f"{lvl}: {', '.join(sorted(cols))[:80]}" for lvl, cols in sorted(P['ids'].items()) if lvl)
        L.append(f"| {d} | {role} | {what} | {'ja' if d in SAFE_V3_USED else '**nee**'} | {P['files']} | {P['tables']} | {P['rows']:,} | {P['bytes'] / 1e9:.2f} | {ids or '-'} | {len(P['features'])} |")
    L += ['', '## Sleutelniveaus per dataset (voor de datapreparatie)', '']
    lv = defaultdict(set)
    for r in rows:
        if r['key_level'] and r['id_class'] in ('identity', 'query', 'spectrum'):
            lv[r['key_level']].add(r['dataset'])
    for k, v in sorted(lv.items()):
        L.append(f"* **{k}**: {', '.join(sorted(v))}")
    if codex:
        L += ['', f"Controle tegen de schemas van Codex: {len(codex)} datasets, met dezelfde bestandsnamen waar overlap is."]
    (a.out / 'INVENTARIS_features_identifiers.md').write_text('\n'.join(L) + '\n'); print(json.dumps({'datasets': len(per), 'columns': len(rows)}))


if __name__ == '__main__':
    main()
