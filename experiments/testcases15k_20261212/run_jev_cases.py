#!/usr/bin/env python3
"""JEV stage over the outputs of a notebook run (12-12-2026, Claude 0440f7): JEV constructor + JEV ranker, with one logging
switch.

  --log off      (default; use this in a live notebook) only the JEV ranking: jev_lists_<version>.csv and the aggregate metrics.
                 No case records, no per-case text, no PDFs; the per-case features in between are deleted at the end.
  --log records  plus one typed CaseRecord per case and version (case_records_<version>.jsonl) and jev_types.d.ts.
  --log pdf      plus the case documents, in MRR folders per version: <bins-root>/<version>/MRR0-02/MRR011_<case>_<version>.pdf
                 and index.tsv.

The ranker weights: with labels, out of fold (each case is ranked with weights fitted without its fold); without labels
(live) the file given by --weights, else zeros (then the JEV order equals the notebook's order, apart from DEMOTE).
Inputs: shard directories (test.parquet) and the matching notebook work directories (run_nb_cases.py outputs).
"""
import argparse
import concurrent.futures as cf
import csv
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LOG_MODES = ('off', 'records', 'pdf')
VERSIONS = ('V39cp', 'V39cq')
HOLDOUT_U = range(35, 45)      # reserved part of set U: no model, weight or choice may use its labels before the final read


def shard_dirs(a):
    ids = []
    for part in a.shards.split(','):
        lo, _, hi = part.partition('-')
        ids += list(range(int(lo), int(hi or lo) + 1))
    out = []
    for i in ids:
        k = f'shard_{i:02d}'
        sd = Path(a.shard0_dir) / k if i == 0 and a.shard0_dir else Path(a.shards_dir) / k
        wk = Path(a.runs) / k / 'work'
        if not (wk / 'runner_receipt.json').exists():
            print(json.dumps({'shard': k, 'skip': 'geen afgeronde run'}))
            continue
        st = json.loads((wk / 'runner_receipt.json').read_text())
        if st.get('status') != 'ok':
            print(json.dumps({'shard': k, 'skip': st.get('status')}))
            continue
        out.append((k, str(sd), str(wk)))
    return out


def pass1(job):
    """Features (always) and the case cores (only when logging is on) of one shard."""
    k, sd, wk, labels, out, log = job
    os.environ.setdefault('POLARS_MAX_THREADS', '2')
    import polars as pl
    from jev import constructor as C
    t0 = time.time()
    D = C.ShardData(sd, wk, labels)
    mk = C.MetricKey()
    feats, meta = [], []
    core_fh = open(Path(out) / f'core_{k}.jsonl', 'w', encoding='utf-8') if log != 'off' else None
    from jev.records import to_jsonable
    for mid in D.order:
        cache = {}
        feats += C.case_features(D, mid, mk, cache)
        lab = D.labels.get(mid)
        tk = lab['metric_key'] if lab else None
        ranks = {v: C.rank_of_truth(D.lists[v].get(mid, []), tk, mk) if tk else None for v in D.lists}
        meta.append({'case_id': mid, 'metric_key': tk or mid, 'bucket': C.exposure_group(lab), 'ranks': ranks})
        if core_fh:
            core = C.case_core(D, mid, mk, cache)
            core_fh.write(json.dumps(to_jsonable(core), ensure_ascii=False) + '\n')
    if core_fh:
        core_fh.close()
    schema = {'case_id': pl.Utf8, 'version': pl.Utf8, 'rank': pl.Int32, 'cand_key': pl.Utf8, 'smiles': pl.Utf8, 'demote': pl.Boolean,
              'is_truth': pl.Boolean, **{f: pl.Float64 for f in C.JEV_FEATURES}}
    pl.DataFrame(feats, schema=schema, orient='row').write_parquet(Path(out) / f'features_{k}.parquet')
    (Path(out) / f'meta_{k}.json').write_text(json.dumps(meta))
    return {'shard': k, 'cases': len(D.order), 'seconds': round(time.time() - t0, 1)}


def why_lines(core, cands, truth_rank):
    t = core['truth']
    if not t:
        return []
    out = []
    if not t['in_pool']:
        return ['De waarheid zit niet in de kandidatenpool. Geen enkele ranker kan deze case goed krijgen; alleen een ruimere of andere kandidatenbron helpt.']
    tm = {m['channel']: m for m in core['models']}
    from jev.constructor import EV_LABEL
    label = {**EV_LABEL, **{m['channel']: m['model'] for m in core['models']}}
    if truth_rank is None:
        out.append(f"De waarheid staat in de pool op rang {t['pool_rank_e5']} van {t['pool_size']} volgens de E5-blend en valt buiten de top-25 van de lijst.")
        ref = cands[0] if cands else None
        if ref:
            wins = [(label[c], ref['channels'].get(c), tm[c]['truth_score']) for c in tm if c in ref['channels']
                    and ref['channels'].get(c) is not None and tm[c]['truth_score'] is not None and ref['channels'][c] > tm[c]['truth_score']]
            out.append(f"Rang 1 ({ref['formula']}) scoort hoger dan de waarheid op: " + (', '.join(w[0] for w in wins) or 'geen enkel kanaal (de afstand zit in de zoo-stap)') + '.')
        return out
    if truth_rank == 1:
        out.append('De waarheid staat op rang 1.')
        return out
    tc = cands[truth_rank - 1]
    import numpy as np
    chans = [c for c in tc['channels'] if tc['channels'][c] is not None and not isinstance(tc['channels'][c], bool)]
    sd = {}
    for c in chans:
        vals = [x['channels'].get(c) for x in cands if x['channels'].get(c) is not None]
        s = float(np.std(vals)) if len(vals) > 1 else 0.0
        sd[c] = s if s > 0 else None
    out.append(f"De waarheid staat op rang {truth_rank}. Kandidaten erboven, en de kanalen waarop die hoger scoren (in standaardafwijkingen over de lijst):")
    for c in cands[:truth_rank - 1][:5]:
        gaps = sorted(((c['channels'][k] - tc['channels'][k]) / sd[k], label.get(k, k)) for k in chans
                      if sd.get(k) and c['channels'].get(k) is not None and c['channels'][k] > tc['channels'][k])[::-1][:4]
        zs = f"zoo-score {c['zoo_score']:.2f} tegen {tc['zoo_score']:.2f}" if c.get('zoo_score') is not None and tc.get('zoo_score') is not None else 'zoo-score onbekend'
        out.append(f"Rang {c['rank']} ({c['formula']}): {zs}; hoger op " + (', '.join(f'{n} (+{g:.1f})'.replace('.', ',') for g, n in gaps) or 'geen los kanaal') + '.')
    out.append('Bij JEV: ' + (f"de JEV-ranker zet de waarheid op rang {tc['jev_rank']}." if tc.get('jev_rank') else 'geen JEV-rang.'))
    return out


def pass2(job):
    """JEV order for every case of one shard, plus records and documents when logging is on."""
    k, out, versions, log, bins_root, weights, test_set, nb_sha = job
    import polars as pl
    from jev import casepdf, jev_rules_v0
    from jev.constructor import confidence
    from jev.ranker import FEATURES, CaseMatrix, apply_order, fold_of
    from jev.records import CaseRecord, to_jsonable, validate
    from jev.ruleset import describe
    t0 = time.time()
    meta = {m['case_id']: m for m in json.loads((Path(out) / f'meta_{k}.json').read_text())}
    f = pl.read_parquet(Path(out) / f'features_{k}.parquet')
    core = {}
    if log != 'off':
        for line in (Path(out) / f'core_{k}.jsonl').read_text(encoding='utf-8').splitlines():
            c = json.loads(line)
            core[c['case_id']] = c
    spec = describe()
    res = {'lists': {v: {} for v in versions}, 'index': {v: [] for v in versions}, 'shard': k}
    rec_fh = {v: open(Path(out) / f'case_records_{v}_{k}.jsonl', 'w', encoding='utf-8') for v in versions} if log != 'off' else {}
    for v in versions:
        fv = {key[0]: g.sort('rank') for key, g in f.filter(pl.col('version') == v).group_by(['case_id'], maintain_order=True)}
        cases = [{'case_id': m, 'metric_key': meta[m]['metric_key'], 'bucket': meta[m]['bucket'], 'rows': fv[m].to_dicts()} for m in meta if m in fv]
        cm = CaseMatrix(cases)
        for i, c in enumerate(cases):
            fo = fold_of(c['metric_key']) if weights[v].get('folds') else None
            w = weights[v]['folds'][str(fo)] if fo is not None else weights[v]['all']
            order, scores = apply_order(cm, i, w)
            rows = c['rows']
            res['lists'][v][c['case_id']] = [rows[j]['smiles'] for j in order]
            jev_rank = {j: p + 1 for p, j in enumerate(order)}
            truth_before = meta[c['case_id']]['ranks'][v]
            truth_after = next((p + 1 for p, j in enumerate(order) if rows[j]['is_truth']), None)
            mrr = 0.0 if truth_before is None else 1.0 / truth_before
            if log == 'off':
                continue
            co = core[c['case_id']]
            cands = co['candidates'][v]
            for j, cd in enumerate(cands):
                cd['jev_score'] = scores[j]
                cd['jev_rank'] = jev_rank[j]
                cd['jev_features'] = {n: rows[j][n] for n in FEATURES}
                cd['reason'] = '; '.join(r['explanation'] for r in cd['rules'] if r['feature'] or not r['ok']) or 'alle regels in orde'
            zs = [cd['zoo_score'] for cd in cands]
            basis = 'zoo-score over de lijst'
            if any(z is None for z in zs):
                zs, basis = [cd['channels'].get('_e5') for cd in cands], 'E5-blend over de lijst'
            conf = confidence(zs)
            ranks = dict(meta[c['case_id']]['ranks'])
            ranks[f'{v} + JEV-ranker (OOF)'] = truth_after
            rec = {'schema': 'jev.case/1', 'case_id': c['case_id'], 'test_set': test_set, 'notebook': v, 'notebook_sha256': nb_sha.get(v, ''), 'bucket': co['bucket'],
                   'inputs': co['inputs'], 'provenance': co['provenance'], 'models': co['models'], 'candidates': cands,
                   'choice': {'case_id': c['case_id'], 'chosen_key': cands[0]['key'] if cands else '', 'chosen_smiles': cands[0]['smiles'] if cands else '',
                              'alternatives': [x['key'] for x in cands[1:5]], 'confidence': {**conf, 'basis': basis} if conf else None} if cands else None,
                   'truth': None if co['truth'] is None else {**co['truth'], 'rank': ranks, 'mrr': {a: (0.0 if b is None else 1.0 / b) for a, b in ranks.items()}},
                   'peaks': co['peaks'][v],
                   'jev_ranker': {'fold': fo, 'n_fit': (weights[v].get('n_fit') or {}).get('all' if fo is None else str(fo)), 'weights': dict(zip(FEATURES, [float(x) for x in w])), 'truth_rank_before': truth_before,
                                  'truth_rank_after': truth_after, 'top5_keys': [rows[j]['cand_key'] for j in order[:5]]},
                   'notes': []}
            rec['why'] = why_lines(co, cands, truth_before)
            rec = to_jsonable(rec)
            validate(rec, CaseRecord)   # every record has exactly the typed fields (jev/records.py)
            rec_fh[v].write(json.dumps(rec, ensure_ascii=False) + '\n')
            path = ''
            if log == 'pdf':
                d = Path(bins_root) / v / casepdf.bin_of(mrr)
                d.mkdir(parents=True, exist_ok=True)
                path = d / casepdf.file_name(mrr, c['case_id'], v)
                tokens = None
                if cands:
                    try:
                        tokens = jev_rules_v0.annotate_smiles(cands[0]['smiles'])
                    except Exception:
                        tokens = None
                casepdf.build(rec, path, spec_rows=spec, tokens=tokens)
            t = co['truth'] or {}
            res['index'][v].append({'case_id': c['case_id'], 'mrr': round(mrr, 4), 'truth_rank': truth_before, 'truth_rank_jev': truth_after, 'bucket': co['bucket'],
                                    'in_pool': t.get('in_pool'), 'pool_rank_e5': t.get('pool_rank_e5'), 'pool_size': t.get('pool_size'),
                                    'formula': t.get('formula'), 'confidence': None if not conf else round(conf['value'], 4), 'file': str(path)})
    for fh in rec_fh.values():
        fh.close()
    res['seconds'] = round(time.time() - t0, 1)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--shards-dir', required=True)
    ap.add_argument('--shard0-dir', default=None, help='shard_00 lives elsewhere (the smoke shard)')
    ap.add_argument('--runs', required=True, help='directory with shard_XX/work (run_nb_cases.py)')
    ap.add_argument('--shards', default='0-20')
    ap.add_argument('--labels', default=None, help='<set>_labels.parquet; omit on a live run')
    ap.add_argument('--out', required=True)
    ap.add_argument('--log', choices=LOG_MODES, default='off')
    ap.add_argument('--bins-root', default='/media/knight2/claude-data/knight1/analyse/case15000')
    ap.add_argument('--weights', default=None, help='directory with jev_ranker_<version>.json of an earlier run: no fitting, labels (if any) only give the truth')
    ap.add_argument('--open-holdout', action='store_true', help='allow the reserved shards 35-44 of set U together with labels (only after the models are frozen)')
    ap.add_argument('--versions', default=None, help='default: V39cp, V39cq and every later version whose lists exist in all shards')
    ap.add_argument('--test-set', default='U: 4.615 timsTOF-moleculen die FPNet v7 en de rankers niet in training hadden, test-sha 87461b0b05f4')
    ap.add_argument('--procs', type=int, default=8)
    a = ap.parse_args()
    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    jobs = shard_dirs(a)
    assert jobs, 'geen afgeronde shards'
    from jev.constructor import NOTEBOOKS
    versions = a.versions.split(',') if a.versions else [v for v, f in NOTEBOOKS.items() if v in VERSIONS or all((Path(wk) / f).exists() for _, _, wk in jobs)]
    reserved = sorted(k for k, _, _ in jobs if int(k[-2:]) in HOLDOUT_U) if a.labels and 'U_labels' in str(a.labels) else []
    assert not reserved or a.open_holdout, f'shards {reserved} zijn het achtergehouden deel (PREREG Z4, A1.1); pas openen na bevriezen, met --open-holdout'
    assert not reserved or a.weights, 'op het achtergehouden deel wordt niets gefit: geef --weights'
    ctx = mp.get_context('spawn')
    with cf.ProcessPoolExecutor(max_workers=min(a.procs, len(jobs)), mp_context=ctx) as ex:
        p1 = list(ex.map(pass1, [(k, sd, wk, a.labels, str(out), a.log) for k, sd, wk in jobs]))
    print(json.dumps({'pass1': p1}), flush=True)
    # weights: out of fold when labels exist, else a given file, else zeros
    import polars as pl
    from jev.ranker import FEATURES, fit_oof, fold_of
    rr = json.loads((Path(jobs[0][2]) / 'runner_receipt.json').read_text())
    derived = HERE / f'receipts/v39cu_lists_{Path(a.runs).name}.json'      # V39cu: computed from this run, see v39cu_lists.py
    nb_sha = {'V39cp': rr.get('nb_sha256', ''), 'V39cq': rr.get('v39cq_nb_sha256', ''), 'V39cu': json.loads(derived.read_text())['notebook_sha256']['V39cu'] if derived.exists() else ''}
    weights, metrics = {}, {'cases': sum(x['cases'] for x in p1), 'log': a.log, 'test_set': a.test_set if a.labels else 'live'}
    meta = {m['case_id']: m for k, _, _ in jobs for m in json.loads((out / f'meta_{k}.json').read_text())}
    feat = pl.concat([pl.read_parquet(out / f'features_{k}.parquet') for k, _, _ in jobs])
    for v in versions:
        if a.labels and not a.weights:
            by = {key[0]: g.sort('rank').to_dicts() for key, g in feat.filter(pl.col('version') == v).group_by(['case_id'], maintain_order=True)}
            cases = [{'case_id': m, 'metric_key': meta[m]['metric_key'], 'bucket': meta[m]['bucket'], 'rows': by.get(m, [])} for m in meta]
            res, _, w_fold = fit_oof(cases)
            fs = [fold_of(c['metric_key']) for c in cases]
            weights[v] = {'folds': {str(f): [float(x) for x in w] for f, w in w_fold.items()}, 'all': res['weights_all_in_sample'],
                          'n_fit': {str(f): sum(x != f for x in fs) for f in w_fold}}
            rk = [meta[m]['ranks'][v] for m in meta]
            res['notebook_mrr25'] = sum(1.0 / r for r in rk if r) / max(1, len(rk))
            metrics[v] = res
            (out / f'jev_ranker_{v}.json').write_text(json.dumps({'version': v, 'features': list(FEATURES), **weights[v],
                                                                  'all_by_name': dict(zip(FEATURES, weights[v]['all'])), 'oof': res}, indent=1) + '\n')
        elif a.weights:
            from jev.ruleset import weight_vector
            q = Path(a.weights)
            q = q / f'jev_ranker_{v}.json' if q.is_dir() else q
            prev = json.loads(q.read_text())
            weights[v] = {'folds': None, 'all': weight_vector(prev['all_by_name']), 'n_fit': {'all': (prev.get('oof') or {}).get('base', {}).get('n')}}
            if a.labels:
                rk = [meta[m]['ranks'][v] for m in meta]
                metrics[v] = {'notebook_mrr25': sum(1.0 / r for r in rk if r) / max(1, len(rk)), 'weights_from': str(q)}
        else:
            weights[v] = {'folds': None, 'all': [0.0] * len(FEATURES)}
    if a.labels:
        rk = {m: meta[m]['ranks']['production'] for m in meta}
        metrics['production_mrr25'] = sum(1.0 / r for r in rk.values() if r) / max(1, len(rk))
    with cf.ProcessPoolExecutor(max_workers=min(a.procs, len(jobs)), mp_context=ctx) as ex:
        p2 = list(ex.map(pass2, [(k, str(out), versions, a.log, a.bins_root, weights, a.test_set, nb_sha) for k, _, _ in jobs]))
    order = []
    for k, sd, _ in jobs:
        with open(Path(sd) / 'sample_submission.csv', encoding='utf-8') as fh:
            order += [r['molecule_id'] for r in csv.DictReader(fh)]
    for v in versions:
        lists = {m: s for r in p2 for m, s in r['lists'][v].items()}
        p = out / f'jev_lists_{v}.csv'
        with open(p, 'w', newline='', encoding='utf-8') as fh:
            w = csv.writer(fh)
            w.writerow(['molecule_id', 'smiles'])
            w.writerows((m, ';'.join(lists[m])) for m in order if m in lists)
        metrics.setdefault(v, {})['jev_lists_sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
        if a.log != 'off':
            with open(out / f'case_records_{v}.jsonl', 'w', encoding='utf-8') as fo:
                for k, _, _ in jobs:
                    q = out / f'case_records_{v}_{k}.jsonl'
                    fo.write(q.read_text(encoding='utf-8'))
                    q.unlink()
            idx = sorted((r for x in p2 for r in x['index'][v]), key=lambda r: (r['mrr'], r['case_id']))
            root = Path(a.bins_root) / v if a.log == 'pdf' else out
            root.mkdir(parents=True, exist_ok=True)
            with open(root / ('index.tsv' if a.log == 'pdf' else f'index_{v}.tsv'), 'w', encoding='utf-8') as fh:
                cols = ['case_id', 'mrr', 'truth_rank', 'truth_rank_jev', 'bucket', 'in_pool', 'pool_rank_e5', 'pool_size', 'formula', 'confidence', 'file']
                fh.write('\t'.join(cols) + '\n')
                for r in idx:
                    fh.write('\t'.join('' if r[c] is None else str(r[c]) for c in cols) + '\n')
            if a.log == 'pdf':
                metrics[v]['bins'] = {p.name: len(list(p.glob('*.pdf'))) for p in sorted(root.iterdir()) if p.is_dir()}
    if a.log != 'off':
        from jev.records import typescript_definitions
        (out / 'jev_types.d.ts').write_text(typescript_definitions())
    for k, _, _ in jobs:                        # in-between files: the case cores are in the records now; log off leaves nothing per case
        for n in (f'core_{k}.jsonl', *((f'features_{k}.parquet', f'meta_{k}.json') if a.log == 'off' else ())):
            (out / n).unlink(missing_ok=True)
    metrics['seconds'] = round(time.time() - t0, 1)
    (out / 'jev_metrics.json').write_text(json.dumps(metrics, indent=1) + '\n')
    brief = {'log': a.log, 'cases': metrics['cases'], 'seconds': metrics['seconds'], 'production_mrr25': metrics.get('production_mrr25')}
    for v in versions:
        m = metrics[v]
        brief[v] = {x: m.get(x) for x in ('notebook_mrr25', 'delta_mrr25', 'delta_ci95', 'weights_all_in_sample', 'bins') if x in m}
        if 'base' in m:
            brief[v]['base'] = m['base']
            brief[v]['jev_oof'] = m['jev_oof']
    print(json.dumps(brief, indent=1))


if __name__ == '__main__':
    main()
