"""CPU standalone Search context ablation on reused FRESHDEV; not production GO."""
import argparse
import glob
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
import polars as pl
from rdkit import Chem, rdBase, DataStructs, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from context_guard import normalized_context, retrieve, transfer_scores
from metric_fingerprint import canonical_bits

BASE = Path('/media/knight2/claude-data/knight1')
TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
MANIFEST = Path('/mnt/pmem1/casmi26/submit_repo/reports/fresh_np_manifest/fresh_np_manifest.parquet')
PANEL_ROOT = '/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*'
POLICIES = ('unfiltered', 'mode', 'mode_adduct')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def ranking_metrics(keys, truth, scores, fallback):
    scores = np.asarray(scores, dtype=float)
    fallback = np.asarray(fallback, dtype=float)
    assert np.isfinite(fallback).all()
    if np.isfinite(scores).all():
        order = np.lexsort((np.asarray(keys), -fallback, -scores))
        missing = False
    else:
        assert not np.isfinite(scores).any(), 'partially missing candidate scores'
        order = np.lexsort((np.asarray(keys), -fallback))
        missing = True
    assert len(set(keys)) == len(keys)
    hits = np.flatnonzero(np.asarray(keys)[order] == truth)
    rank = int(hits[0]) + 1 if len(hits) else None
    return {'rank': rank, 'in_pool': rank is not None, 'missing_channel': missing,
            'rr25': 1. / rank if rank is not None and rank <= 25 else 0.,
            'top1': rank == 1, 'top5': rank is not None and rank <= 5,
            'top25': rank is not None and rank <= 25}


def summarize(records):
    frame = pl.DataFrame(records)
    summary = {}
    for policy in POLICIES:
        summary[policy] = {}
        for cls in ('class2', 'class3'):
            part = frame.filter((pl.col('policy') == policy) & (pl.col('cls') == cls))
            covered = part.filter(pl.col('in_pool'))
            summary[policy][cls] = {'queries': part.height,
                **{c: part[c].mean() for c in ('rr25', 'top1', 'top5', 'top25', 'in_pool')},
                'conditional_rr25': covered['rr25'].mean() if covered.height else None,
                'missing_channel': part['missing_channel'].sum()}
    # Collapse multiple mids of the same official identity together; both
    # classes stay paired in every bootstrap replicate.
    identities = sorted(set(frame['truth_metric_key'].to_list()))
    deltas = []
    for identity in identities:
        f = frame.filter(pl.col('truth_metric_key') == identity)
        ds = []
        for cls in ('class2', 'class3'):
            c = f.filter(pl.col('cls') == cls)
            b = c.filter(pl.col('policy') == 'unfiltered')['rr25'].to_numpy()
            m = c.filter(pl.col('policy') == 'mode')['rr25'].to_numpy()
            assert len(b) == len(m) and len(b)
            ds.append(float(np.mean(m - b)))
        deltas.append(ds)
    a = np.asarray(deltas)
    # Point estimates weight mids equally within class; bootstrap clusters
    # preserve multiplicity through summed identity numerators/counts below.
    counts = np.asarray([frame.filter((pl.col('truth_metric_key') == k) &
                        (pl.col('policy') == 'mode') & (pl.col('cls') == 'class2')).height for k in identities])
    rng = np.random.default_rng(391207)
    boot = np.asarray([(lambda ix: (a[ix] * counts[ix, None]).sum(axis=0) / counts[ix].sum())
                       (rng.integers(0, len(a), len(a))) for _ in range(10000)])
    point = np.asarray([summary['mode'][c]['rr25'] - summary['unfiltered'][c]['rr25'] for c in ('class2', 'class3')])
    ci = np.quantile(boot.mean(axis=1), [.025, .975]).tolist()
    return {'by_policy_class': summary, 'primary': {'M1_minus_B0_macro_delta': float(point.mean()),
        'class_deltas': dict(zip(('class2', 'class3'), point.tolist())), 'ci95': ci,
        'identity_clusters': len(identities), 'bootstrap_seed': 391207,
        'screen_gate_pass': bool(point.mean() >= .002 and ci[0] > 0 and point.min() >= -.002),
        'promotion_allowed': False, 'reused_DEV': True}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--crosswalk', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    assert rdBase.rdkitVersion == '2026.03.3'
    assert not str(Path.cwd()).startswith('/Users/')
    args.out.mkdir(parents=True, exist_ok=True)
    assert not (args.out / 'quality_report.json').exists(), 'immutable completed run'
    started = time.monotonic()
    receipt = json.loads((args.crosswalk / 'receipt.json').read_text())
    assert receipt['status'] == 'COMPLETE' and receipt['invalid'] == 0
    for name, digest in receipt['parts'].items():
        assert sha(args.crosswalk / name) == digest
    contract = json.loads((args.crosswalk / 'contract.json').read_text())
    assert sha(args.crosswalk / 'contract.json') == receipt['contract_sha256']
    for path, digest in contract['sources'].items():
        assert sha(path) == digest
    mapping = pl.concat([pl.read_parquet(args.crosswalk / name) for name in sorted(receipt['parts'])])
    assert mapping['smiles'].n_unique() == mapping.height
    lookup = {r['smiles']: (r['metric_key'], r['canonical_smiles']) for r in mapping.to_dicts()}
    meta = pl.read_parquet(TRAIN, columns=['normalized_smiles', 'inchikey14', 'ionization_mode', 'adduct', 'num_peaks'])
    all_smiles = meta['normalized_smiles'].to_list()
    metric = np.asarray([lookup[s][0] for s in all_smiles])
    manifest = pl.read_parquet(MANIFEST).filter(pl.col('cohort') == 'DEV')
    keys = set(manifest['key'].to_list())
    host = meta['inchikey14'].to_numpy()
    assert keys <= set(host.tolist())
    excluded = set(metric[np.isin(host, list(keys))].tolist())
    groups = pl.concat([pl.read_parquet(p) for p in sorted(glob.glob(PANEL_ROOT + '/groups_eval*.parquet'))])
    assert groups['mid'].n_unique() == groups.height == 300
    assert set(groups['key'].to_list()) <= keys
    panels = pl.concat([pl.read_parquet(p, columns=['mid','cls','catv','cond','cand_key','cand_smiles','label','fusion'])
                       for p in sorted(glob.glob(PANEL_ROOT + '/panels/*.parquet'))])
    assert set(panels['cond'].to_list()) == {'clean'}
    assert set(panels['cls'].to_list()) == {'class2','class3'}
    panels = panels.with_columns(pl.Series('metric_key', [lookup[s][0] for s in panels['cand_smiles']]))
    panels.write_parquet(args.out / 'rich_candidate_sidecar.parquet')
    library = BASE / 'arm_deploy_20261206/search_library'
    lib_receipt = json.loads((library / 'receipt.json').read_text())
    for name in ('lib_rows.npy', 'lib_es.npy'):
        assert sha(library / name) == lib_receipt['files_sha256'][name]
    source_rows = np.load(library / 'lib_rows.npy')
    vectors = np.load(library / 'lib_es.npy', mmap_mode='r')
    emb = BASE / 'casmi26_ultrams/emb_search'
    spans = [(0,1270000),(1270000,2539608)]
    embedding_hashes = {}
    for lo, hi in spans:
        done = json.loads((emb / f'DONES_{lo}_{hi}.json').read_text())
        assert done['ckpt_sha256'] == lib_receipt['checkpoint']['model_pt_sha256']
        assert done['train_sha256_prefix'] == contract['sources'][str(TRAIN)][:8]
        assert done['lo'] == lo and done['hi'] == hi and done['dim'] == 512
        for prefix in ('ES', 'OKS'):
            path = emb / f'{prefix}_{lo}_{hi}.npy'
            embedding_hashes[path.name] = sha(path)
    es = [np.load(emb / f'ES_{a}_{b}.npy', mmap_mode='r') for a,b in spans]
    oks = np.concatenate([np.load(emb / f'OKS_{a}_{b}.npy') for a,b in spans])
    pos = np.flatnonzero(~np.isin(metric[source_rows], list(excluded)) & oks[source_rows])
    lib_rows = source_rows[pos]
    assert not np.isin(metric[lib_rows], list(excluded)).any()
    polarity = meta['ionization_mode'].to_list(); adduct = meta['adduct'].to_list()
    def context(row):
        try:
            return normalized_context(polarity[row], adduct[row])
        except ValueError:
            return normalized_context(None, None)
    lc = [context(int(r)) for r in lib_rows]
    lp = np.asarray([c.polarity or '' for c in lc]); la = np.asarray([c.adduct or '' for c in lc])
    qrows = sorted({int(r) for g in groups.to_dicts() for r in g['rows'] if oks[int(r)]})
    assert not np.isin(qrows, lib_rows).any()
    qindex = {r:i for i,r in enumerate(qrows)}
    qvectors = np.asarray([es[r >= 1270000][r % 1270000] for r in qrows], dtype=np.float32)
    def chunks():
        for i in range(0,len(pos),20000):
            p = pos[i:i+20000]
            yield lib_rows[i:i+20000],np.asarray(vectors[p], dtype=np.float32),lp[i:i+20000],la[i:i+20000]
    print(json.dumps({'stage':'retrieval','queries':300,'usable_views':len(qrows),'library_rows':len(lib_rows)}), flush=True)
    neighbors = retrieve(qvectors, chunks(), [context(r) for r in qrows])
    generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=False)
    fp_cache = {}; fingerprint_repairs = {}
    def bits(smiles):
        key, canonical = lookup[smiles]
        token = (key, canonical)
        if token not in fp_cache:
            fp_cache[token], reason = canonical_bits(smiles, canonical, key, generator)
            if reason:
                fingerprint_repairs[key] = reason
        return fp_cache[token]
    records = []; changes = 0; pool_before = panels.height; pool_after = 0
    for g in groups.sort('mid').to_dicts():
        mid = g['mid']; all_rows = [int(r) for r in g['rows']]
        truths = set(metric[all_rows].tolist()); assert len(truths) == 1
        truth = truths.pop()
        pp = panels.filter(pl.col('mid') == mid)
        changes += pp.filter(pl.col('label') != (pl.col('metric_key') == truth)).height
        for cls in ('class2','class3'):
            part = pp.filter(pl.col('cls') == cls)
            assert part.height
            part = part.sort(['cand_key','cand_smiles']).group_by('metric_key', maintain_order=True).agg(
                pl.col('cand_smiles').first(), pl.col('fusion').max().alias('fallback'))
            pool_after += part.height
            ckeys = part['metric_key'].to_list(); fallback = part['fallback'].to_numpy()
            cfp = np.asarray([bits(s) for s in part['cand_smiles']])
            for policy in POLICIES:
                sums = np.zeros(len(ckeys),dtype=np.float64); weight = 0.; missing_views = 0
                for row in all_rows:
                    if row not in qindex:
                        missing_views += 1; continue
                    sim, rr = neighbors['neighbors'][policy][qindex[row]]
                    if not len(rr):
                        missing_views += 1; continue
                    nfp = np.asarray([bits(all_smiles[int(r)]) for r in rr])
                    score = transfer_scores(cfp,nfp,sim)
                    w = float(np.log1p(max(1,min(150,int(meta['num_peaks'][row] or 0)))))
                    sums += w * score; weight += w
                score = sums / weight if weight else np.full(len(ckeys),np.nan)
                records.append({'mid':mid,'truth_metric_key':truth,'cls':cls,'policy':policy,
                    'missing_views':missing_views,'source_views':len(all_rows),'candidates':len(ckeys),
                    **ranking_metrics(ckeys,truth,score,fallback)})
        if len(records) % 150 == 0:
            print(json.dumps({'stage':'scoring','query_groups':len(records)//6}), flush=True)
    result_frame = pl.DataFrame(records)
    result_frame.write_parquet(args.out / 'per_query.parquet')
    report = {'status':'COMPLETE_EXPLORATORY_REUSED_DEV_NOT_PRODUCTION', **summarize(records),
        'pool_rows_before':pool_before,'pool_rows_after':pool_after,'old_label_disagreements':changes,
        'library_rows_before':len(source_rows),'library_rows_after':len(lib_rows),
        'excluded_DEV_metric_keys':len(excluded),'seconds':time.monotonic()-started,
        'gpu_used':False,'pandas_imported':'pandas' in sys.modules,
        'fingerprint_roundtrip_repairs':fingerprint_repairs,
        'metric_fingerprint_sha256':sha(Path(__file__).with_name('metric_fingerprint.py')),
        'source_sha256':sha(__file__),'context_guard_sha256':sha(Path(__file__).with_name('context_guard.py')),
        'crosswalk_receipt_sha256':sha(args.crosswalk/'receipt.json'), 'manifest_sha256':sha(MANIFEST),
        'library_receipt_sha256':sha(library/'receipt.json'),
        'embedding_source_sha256':embedding_hashes,
        'embedding_receipts':{f.name:sha(f) for f in sorted(emb.glob('DONES_*.json'))},
        'artifact_sha256':{f.name:sha(f) for f in args.out.glob('*.parquet')},
        'limitations':['reused DEV','fold-wide stricter exclusions','canonical FP shared basis',
        'standalone Search only','not scaffold/catalog blind','no calibrated E1S reuse','no official score']}
    (args.out/'quality_report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report),flush=True)


if __name__ == '__main__':
    main()
