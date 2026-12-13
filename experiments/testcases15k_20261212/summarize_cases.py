#!/usr/bin/env python3
"""Overview over all cases of one JEV run (12-12-2026, Claude 0440f7): MRR per version, the MRR folders, and where the points are lost.

Reads <out>/jev_metrics.json and the index.tsv of every version (run_jev_cases.py --log records|pdf) and writes OVERZICHT.md and
overzicht.json next to them. Nothing is recomputed from the notebook: the index is the single source.
Loss per cause: 1 - MRR of a case goes to one cause: truth not in the candidate pool, in the pool but not in the top 25, or in the
list below rank 1.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jev.casepdf import BINS, bin_of                   # noqa: E402
from jev.ranker import bootstrap_ci                    # noqa: E402


def nl(x, d=3):
    return '–' if x is None else f'{x:.{d}f}'.replace('.', ',')


def rows_of(path):
    with open(path, encoding='utf-8') as fh:
        return list(csv.DictReader(fh, delimiter='\t'))


def analyse(rows):
    rr = np.array([1.0 / int(r['truth_rank']) if r['truth_rank'] else 0.0 for r in rows])
    rj = np.array([1.0 / int(r['truth_rank_jev']) if r['truth_rank_jev'] else 0.0 for r in rows])
    bucket = np.array([r['bucket'] for r in rows])
    cause = np.array(['rang 1' if r['truth_rank'] == '1' else 'in de lijst, niet op 1' if r['truth_rank'] else
                      'in de pool, niet in de top-25' if r['in_pool'] == 'True' else 'niet in de pool' for r in rows])
    out = {'n': len(rows), 'mrr25': float(rr.mean()), 'ci95': bootstrap_ci(rr), 'mrr25_jev_oof': float(rj.mean()), 'delta_jev': float((rj - rr).mean()),
           'delta_jev_ci95': bootstrap_ci(rj - rr), 'top1': float((rr == 1).mean()), 'top25': float((rr > 0).mean()), 'bucket': {}, 'cause': {}, 'bins': {}}
    for b in sorted(set(bucket)):
        m = bucket == b
        out['bucket'][b] = {'n': int(m.sum()), 'mrr25': float(rr[m].mean()), 'ci95': bootstrap_ci(rr[m]), 'top1': float((rr[m] == 1).mean()),
                            'top25': float((rr[m] > 0).mean()), 'delta_jev': float((rj - rr)[m].mean()), 'delta_jev_ci95': bootstrap_ci((rj - rr)[m])}
    for c in ('rang 1', 'in de lijst, niet op 1', 'in de pool, niet in de top-25', 'niet in de pool'):
        m = cause == c
        out['cause'][c] = {'n': int(m.sum()), 'share': float(m.mean()), 'lost_mrr': float((1 - rr)[m].sum() / len(rr))}
    for n, _, _ in BINS:
        out['bins'][n] = int(sum(bin_of(x) == n for x in rr))
    conf = np.array([float(r['confidence']) if r['confidence'] else np.nan for r in rows])
    ok = ~np.isnan(conf)
    out['confidence'] = [{'band': f'{lo:.1f}-{hi:.1f}', 'n': int(((conf >= lo) & (conf < hi) & ok).sum()),
                          'top1': None if not ((conf >= lo) & (conf < hi) & ok).any() else float((rr[(conf >= lo) & (conf < hi) & ok] == 1).mean())}
                         for lo, hi in ((0, .1), (.1, .2), (.2, .3), (.3, .5), (.5, 1.01))]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True, help='the --out directory of run_jev_cases.py')
    ap.add_argument('--bins-root', default=None, help='with --log pdf: the index.tsv files live in <bins-root>/<version>/')
    ap.add_argument('--versions', default='V39cp,V39cq')
    a = ap.parse_args()
    out = Path(a.out)
    met = json.loads((out / 'jev_metrics.json').read_text())
    res = {}
    for v in a.versions.split(','):
        p = Path(a.bins_root) / v / 'index.tsv' if a.bins_root else out / f'index_{v}.tsv'
        res[v] = analyse(rows_of(p))
        assert abs(res[v]['mrr25'] - met[v]['notebook_mrr25']) < 1e-9, (v, res[v]['mrr25'], met[v]['notebook_mrr25'])
    res['production_mrr25'] = met.get('production_mrr25')
    (out / 'overzicht.json').write_text(json.dumps(res, indent=1) + '\n')
    vs = a.versions.split(',')
    L = ['# Overzicht testcases per notebookversie', '',
         f'Testset {met.get("test_set", "onbekend")}. Verwerkt: {res[vs[0]]["n"]} moleculen. MRR@25 met 95%-interval (bootstrap over moleculen). V39cq is afgeleid uit de V39cp-run '
         '(de notebooks verschillen alleen in het slot op rang 1).', '',
         '| versie | MRR@25 | 95% | top-1 | top-25 | JEV-ranker out-of-fold | 95% verschil |', '|---|---|---|---|---|---|---|']
    for v in vs:
        r = res[v]
        L.append(f"| {v} | {nl(r['mrr25'])} | {nl(r['ci95'][0])} – {nl(r['ci95'][1])} | {nl(r['top1'])} | {nl(r['top25'])} | {nl(r['mrr25_jev_oof'])} ({r['delta_jev']:+.4f}) | "
                 f"{nl(r['delta_jev_ci95'][0], 4)} – {nl(r['delta_jev_ci95'][1], 4)} |")
    L += [f"| zonder zoo-stap (volgorde vóór Stage 11) | {nl(res['production_mrr25'])} | | | | | |", '', '## Per deel van de testset', '',
          'De indeling volgt FPNet v7, dat kandidaten scoort en voorselecteert. Alleen "ongezien" telt als out-of-sample.', '',
          '| versie | deel | n | MRR@25 | 95% | top-1 | top-25 | verschil JEV |', '|---|---|---|---|---|---|---|---|']
    for v in vs:
        for b, r in res[v]['bucket'].items():
            L.append(f"| {v} | {b} | {r['n']} | {nl(r['mrr25'])} | {nl(r['ci95'][0])} – {nl(r['ci95'][1])} | {nl(r['top1'])} | {nl(r['top25'])} | {r['delta_jev']:+.4f} |")
    L += ['', '## Waar gaan de punten verloren?', '', '| versie | oorzaak | cases | aandeel | verloren MRR |', '|---|---|---|---|---|']
    for v in vs:
        for c, r in res[v]['cause'].items():
            L.append(f"| {v} | {c} | {r['n']} | {nl(100 * r['share'], 1)}% | {nl(r['lost_mrr'])} |")
    L += ['', '## MRR-mappen', '', '| versie | ' + ' | '.join(n for n, _, _ in BINS) + ' |', '|---|' + '---|' * len(BINS)]
    L += [f"| {v} | " + ' | '.join(str(res[v]['bins'][n]) for n, _, _ in BINS) + ' |' for v in vs]
    L += ['', '## Zekerheid (type Confidence) tegen top-1', '', '| versie | band | cases | top-1 |', '|---|---|---|---|']
    L += [f"| {v} | {r['band'].replace('.', ',')} | {r['n']} | {nl(r['top1'])} |" for v in vs for r in res[v]['confidence']]
    w = {v: met[v].get('weights_per_fold') for v in vs}
    L += ['', '## Gewichten van de JEV-ranker per fold', '', '| versie | fold | ' + ' | '.join(met[vs[0]]['features']) + ' |', '|---|---|' + '---|' * len(met[vs[0]]['features'])]
    L += [f"| {v} | {f} | " + ' | '.join(nl(x, 2) for x in ws) + ' |' for v in vs for f, ws in (w[v] or {}).items()]
    (out / 'OVERZICHT.md').write_text('\n'.join(L).replace('+0.', '+0,').replace('-0.', '-0,') + '\n', encoding='utf-8')
    print('\n'.join(L[:24]))


if __name__ == '__main__':
    main()
