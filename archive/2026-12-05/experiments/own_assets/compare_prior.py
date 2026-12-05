"""Explain the difference between our own documentation prior and the third-party V5 prior (research only; the
third-party file is a REFERENCE here, never an input of any submission). Pre-registered 21-11 (AUDIT, V8 section):
Spearman/Pearson and share |delta| < 0.01 on shared keys, plus coverage of the NP DEV panel candidates. No pandas.
"""
from pathlib import Path
import argparse, json, sys
import numpy as np
import polars as pl


def ranks(x):
    o = np.argsort(x, kind='stable'); r = np.empty(len(x)); r[o] = np.arange(len(x)); return r


def main():
    ap = argparse.ArgumentParser()
    for n in ('own', 'ref', 'panels', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    own = pl.read_parquet(a.own).group_by('inchikey14').agg(pl.col('pop').max().alias('own'), pl.col('lsid').max(), pl.col('lpmid').max(),
                                                             pl.col('key_exact').all(), pl.col('in_pubchem').any())
    ref = pl.read_csv(a.ref, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max().alias('ref'))
    j = own.join(ref, on='inchikey14', how='full', coalesce=True)
    both = j.drop_nulls(['own', 'ref']); x, y = both['own'].to_numpy(), both['ref'].to_numpy()
    rep = {'own_keys': own.height, 'ref_keys': ref.height, 'shared_keys': both.height,
           'pearson': float(np.corrcoef(x, y)[0, 1]), 'spearman': float(np.corrcoef(ranks(x), ranks(y))[0, 1]),
           'share_abs_delta_lt_0.01': float((np.abs(x-y) < .01).mean()), 'median_delta_own_minus_ref': float(np.median(x-y)),
           'own_zero_ref_pos': int(((x == 0) & (y > 0)).sum()), 'own_pos_ref_zero': int(((x > 0) & (y == 0)).sum())}
    for part, flag in (('exact_key', True), ('approx_key', False)):
        b = both.filter(pl.col('key_exact') == flag)
        if b.height > 10:
            rep[f'spearman_{part}'] = float(np.corrcoef(ranks(b['own'].to_numpy()), ranks(b['ref'].to_numpy()))[0, 1]); rep[f'n_{part}'] = b.height
    for comp in ('lsid', 'lpmid'):
        rep[f'spearman_{comp}_vs_ref'] = float(np.corrcoef(ranks(both[comp].to_numpy()), ranks(y))[0, 1])
    files = sorted(a.panels.rglob('panels/*.parquet'))
    if files:
        pan = pl.scan_parquet(files).filter((pl.col('subset') == 'NP') & (pl.col('split') == 'DEV')).select('cand_key').unique().collect()
        pj = pan.join(j, left_on='cand_key', right_on='inchikey14', how='left')
        rep['dev_panel_candidates'] = pan.height
        rep['dev_cov_own_pos'] = float((pj['own'].fill_null(0) > 0).mean()); rep['dev_cov_ref_pos'] = float((pj['ref'].fill_null(0) > 0).mean())
        rep['dev_cov_ref_pos_own_zero'] = float(((pj['ref'].fill_null(0) > 0) & (pj['own'].fill_null(0) == 0)).mean())
    (a.out/'prior_compare.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep), flush=True)


if __name__ == '__main__':
    sys.exit(main())
