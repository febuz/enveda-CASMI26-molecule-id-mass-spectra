"""R3 manifest (Claude, 29-11): "H2h at scale" - fold-safe NP identities for retraining the E5 rankers on production-faithful panels.
Pool = harness_v4.build_groups_np (identities with public-library spectra, InChIKey14 in COCONUT, not in validation manifest / audit keys,
not enveda-180, not enveda-np-examples), hash split np-v4 (DEV 15 / HOLDOUT 15 / TRAIN 70).
Fold safety: only identities inside the FPNet v7 exclusion list (v5/v6/v7 share the same 3,110), so every fp feature is out-of-sample.
Removed from every cohort: the fresh manifest (FRESHDEV DEV-1000 + sealed CONFIRM-200). Amendment 29-11 (before any panel): the v4 TRAIN
cap-1200 is NOT removed - the FPNet exclusions were built for exactly that set (removing it left R3TRAIN empty), and no expert feature is a
PROD score (fp fold-safe, rk from the fixed fragment engine), the same practice as H2h (425 of these identities).
Cohorts: R3TRAIN (ranker training), R3DEV and R3HOLD (extra reads next to FRESHDEV; never used for training or weight choice).
Query library per identity = harness_v4 rule (public library with most allowed-adduct spectra; ties in PUBLIC order).
Usage: python3 r3_manifest.py --train T --test T --validation-manifest V --audit-keys K --coconut C --v7-excl E --fresh-manifest F --out OUT"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
import polars as pl
assert 'pandas' not in sys.modules
PUBLIC = ('riken', 'gnps', 'massbank', 'mona', 'msdial', 'spectraverse', 'masaryk')


def h(t):
    return int.from_bytes(hashlib.sha256(t.encode()).digest()[:8], 'big')


def split_v4(k):
    r = h(k+'np-v4') % 100
    return 'DEV' if r < 15 else 'HOLDOUT' if r < 30 else 'TRAIN'


def main():
    ap = argparse.ArgumentParser()
    for n in ('train', 'test', 'validation-manifest', 'audit-keys', 'coconut', 'v7-excl', 'fresh-manifest', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    a = ap.parse_args()
    meta = pl.read_parquet(a.train, columns=['ingest_lib', 'inchikey14', 'adduct'])
    allowed = set(pl.read_parquet(a.test, columns=['adduct'])['adduct'].drop_nulls().unique().to_list())
    val = set(pl.read_parquet(a.validation_manifest, columns=['inchikey14'])['inchikey14'].to_list()); aud = set(json.loads(a.audit_keys.read_text()))
    coco = set(pl.read_parquet(a.coconut, columns=['raw_key'])['raw_key'].to_list())
    libs = dict(meta.group_by('inchikey14').agg(pl.col('ingest_lib').unique()).iter_rows())
    s1 = {k for k, l in libs.items() if 'enveda-np-examples' in l}; v3 = {k for k, l in libs.items() if 'enveda-180' in l}
    np_ids = {k for k, l in libs.items() if k in coco and k not in val | aud | v3 | s1 and any(x in PUBLIC for x in l)}
    cand = (meta.filter(pl.col('inchikey14').is_in(list(np_ids)) & pl.col('ingest_lib').is_in(list(PUBLIC)) & pl.col('adduct').is_in(list(allowed)))
                .group_by(['inchikey14', 'ingest_lib']).len())
    order = {lib: i for i, lib in enumerate(PUBLIC)}; best = {}
    for k, lib, n in cand.iter_rows():
        if k not in best or (n, -order[lib]) > (best[k][1], -order[best[k][0]]):
            best[k] = (lib, n)
    by = {}
    for k in sorted(best, key=lambda k: h(k+'order-v4')):
        by.setdefault(split_v4(k), []).append(k)
    v4_train_cap = set(by.get('TRAIN', [])[:1200])
    excl = set(json.loads(a.v7_excl.read_text())); fresh = set(pl.read_parquet(a.fresh_manifest)['key'].to_list())
    coh = {'R3TRAIN': sorted(k for k in by.get('TRAIN', []) if k in excl and k not in fresh),   # amendment 29-11: the v4 cap stays (it is the fold-safe set)
           'R3DEV': sorted(k for k in by.get('DEV', []) if k in excl and k not in fresh),
           'R3HOLD': sorted(k for k in by.get('HOLDOUT', []) if k in excl and k not in fresh)}
    rows = [(k, best[k][0], c, len(set(libs[k]) - {best[k][0]}) > 0) for c, ks in coh.items() for k in ks]
    m = pl.DataFrame(rows, schema=['key', 'query_lib', 'cohort', 'class1_ok'], orient='row')
    assert m['key'].n_unique() == m.height
    a.out.parent.mkdir(parents=True, exist_ok=True); m.write_parquet(a.out)
    rep = {'np_pool_with_query_lib': len(best), 'by_split': {s: len(v) for s, v in by.items()}, 'v7_excluded': len(excl),
           'v4_train_cap_in_r3train': len([k for k in by.get('TRAIN', []) if k in excl and k not in fresh and k in v4_train_cap]),
           'cohorts': {c: len(v) for c, v in coh.items()}, 'class1_ok': m.group_by('cohort').agg(pl.col('class1_ok').sum()).to_dicts(),
           'query_libs': m.group_by('query_lib').len().sort('len', descending=True).to_dicts(),
           'manifest_sha256': hashlib.sha256(a.out.read_bytes()).hexdigest()}
    a.out.with_suffix('.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))


if __name__ == '__main__':
    main()
