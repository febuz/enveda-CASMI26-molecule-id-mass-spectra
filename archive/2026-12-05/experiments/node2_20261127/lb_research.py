"""Leaderboard + public-notebook research (Claude, 28-11; owner: "leer van de inzendingen, waar zijn technieken of data die onze
gaten kunnen invullen?"). Reading/learning only: nothing from other teams enters our submissions (zero-trust rule).
Polite API use: one call at a time with pauses; public data only.
Outputs in /mnt/pmem1/casmi26/research_lb/: leaderboard.csv, kernels.parquet, kernels/<slug>/ (source + metadata), summary.json.
Usage: python3 lb_research.py --pull 80"""
from __future__ import annotations
import argparse, glob, json, re, sys, time, zipfile
from collections import Counter, defaultdict
from pathlib import Path
import polars as pl
assert 'pandas' not in sys.modules
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
TECH = {
    'massbank': r'massbank', 'gnps': r'\bgnps', 'mona': r'\bmona\b|massbank of north america', 'nist': r'\bnist\d*\b',
    'massspecgym': r'massspecgym|mass_spec_gym', 'msnlib': r'msnlib', 'isdb_insilico': r'\bisdb\b|in.?silico (ms|spectr|librar)',
    'hmdb': r'\bhmdb\b', 'chebi': r'\bchebi\b', 'chembl': r'\bchembl\b', 'zinc': r'\bzinc\d*\b', 'pubchem': r'pubchem', 'pubchemlite': r'pubchemlite|pubchem.?lite',
    'coconut': r'coconut', 'lotus': r'\blotus\b', 'npatlas': r'npatlas|np.?atlas', 'np_likeness': r'np.?likeness|nplikeness',
    'dreams': r'\bdreams\b', 'iceberg': r'iceberg', 'glacier': r'glacier', 'mist': r'\bmist\b', 'scarf': r'\bscarf\b', 'fiora': r'\bfiora\b',
    'cfm_id': r'cfm.?id|cfm4', 'sirius': r'\bsirius\b|csi:?fingerid', 'ms2deepscore': r'ms2deepscore', 'spec2vec': r'spec2vec', 'matchms': r'matchms',
    'spectral_entropy': r'spectral.?entropy|entropy similarity', 'modified_cosine': r'modified.?cosine', 'neutral_loss': r'neutral.?loss',
    'subformula': r'subformula|sub-formula|fragment(ation)? tree', 'formula_pred': r'formula (prediction|annotation|assign)', 'isotope': r'isotop',
    'lambdarank': r'lambdarank|lambda_rank|ndcg', 'lightgbm': r'lightgbm|lgbm', 'xgboost': r'xgboost', 'catboost': r'catboost',
    'contrastive': r'contrastive|infonce|clip loss|triplet', 'gnn': r'\bgnn\b|graph neural|message passing|mpnn|dgl|torch_geometric',
    'transformer': r'transformer', 'diffusion': r'diffusion', 'llm': r'\bllm\b|qwen|llama|mistral|gpt', 'rrf': r'reciprocal rank|\brrf\b',
    'ensemble': r'ensemble', 'tanimoto': r'tanimoto', 'stereo': r'stereo', 'taxonomy': r'taxonom|organism|wikidata', 'test_network': r'molecular network|cosine network|test.?time',
    'pseudo_label': r'pseudo.?label|self.?training', 'tta': r'\btta\b|test.?time augment', 'enveda_np': r'enveda.?np|np.?examples',
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, default=Path('/mnt/pmem1/casmi26/research_lb')); ap.add_argument('--pull', type=int, default=80)
    a = ap.parse_args(); out = a.out; (out/'kernels').mkdir(parents=True, exist_ok=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate()
    # 1. public leaderboard
    if not (out/'leaderboard.csv').exists():
        api.competition_leaderboard_download(COMP, path=str(out), quiet=True)
        for z in glob.glob(str(out/'*.zip')):
            with zipfile.ZipFile(z) as zf:
                name = zf.namelist()[0]; (out/'leaderboard.csv').write_bytes(zf.read(name))
    lb = pl.read_csv(out/'leaderboard.csv', infer_schema_length=None)
    print(json.dumps({'stage': 'leaderboard', 'teams': lb.height, 'columns': lb.columns}), flush=True)
    # 2. competition kernels (metadata), politely paged
    rows = []
    for sort in ('voteCount', 'scoreDescending', 'dateRun'):
        for page in range(1, 9):
            try:
                ks = api.kernels_list(competition=COMP, page=page, page_size=100, sort_by=sort) or []
            except Exception as e:
                print(json.dumps({'stage': 'kernels_list_error', 'sort': sort, 'page': page, 'err': str(e)[:120]}), flush=True); break
            for k in ks:
                rows.append({'ref': str(k.ref), 'title': str(getattr(k, 'title', '')), 'author': str(getattr(k, 'author', '')),
                             'votes': int(getattr(k, 'total_votes', None) or getattr(k, 'totalVotes', 0) or 0),
                             'last_run': str(getattr(k, 'last_run_time', '') or getattr(k, 'lastRunTime', ''))[:19], 'list_sort': sort})
            time.sleep(2.0)
            if len(ks) < 100:
                break
    K = pl.DataFrame(rows).unique('ref', keep='first')
    K = K.with_columns(pl.col('title').str.extract(r'(0\.[2-6]\d{1,3})', 1).cast(pl.Float64, strict=False).alias('score_in_title')).sort(['score_in_title', 'votes'], descending=True, nulls_last=True)
    K.write_parquet(out/'kernels.parquet'); print(json.dumps({'stage': 'kernels', 'unique': K.height, 'with_score_in_title': int(K['score_in_title'].is_not_null().sum())}), flush=True)
    # 3. pull the top kernels (by score in title, then votes), one at a time
    top = pl.concat([K.filter(pl.col('score_in_title').is_not_null()).head(a.pull//2), K.sort('votes', descending=True).head(a.pull)]).unique('ref', keep='first').head(a.pull)
    for ref in top['ref'].to_list():
        d = out/'kernels'/ref.replace('/', '__')
        if d.exists() and any(d.iterdir()):
            continue
        d.mkdir(parents=True, exist_ok=True)
        try:
            api.kernels_pull(ref, path=str(d), metadata=True, quiet=True)
        except Exception as e:
            (d/'ERROR.txt').write_text(str(e)[:300])
        time.sleep(3.0)
    # 4. extract techniques and datasets
    tech_k, ds_k, ds_score = defaultdict(set), Counter(), defaultdict(list)
    meta_by = {r['ref']: r for r in top.to_dicts()}
    for d in sorted((out/'kernels').iterdir()):
        ref = d.name.replace('__', '/'); txt = ''
        for f in d.iterdir():
            if f.suffix in ('.ipynb', '.py', '.r', '.R', '.json'):
                try:
                    raw = f.read_text(errors='ignore')
                    if f.suffix == '.ipynb':
                        raw = '\n'.join(''.join(c.get('source', [])) for c in json.loads(raw).get('cells', []))
                    txt += raw.lower() + '\n'
                except Exception:
                    pass
            if f.name == 'kernel-metadata.json':
                try:
                    md = json.loads(f.read_text()); sc = meta_by.get(ref, {}).get('score_in_title')
                    for s in md.get('dataset_sources', []):
                        ds_k[s] += 1
                        if sc is not None:
                            ds_score[s].append(sc)
                except Exception:
                    pass
        for t, rx in TECH.items():
            if re.search(rx, txt):
                tech_k[t].add(ref)
    scored = {r['ref']: r['score_in_title'] for r in top.to_dicts() if r['score_in_title'] is not None}
    tech_rows = []
    for t in TECH:
        refs = tech_k.get(t, set()); sc = [scored[r] for r in refs if r in scored]
        tech_rows.append({'technique': t, 'notebooks': len(refs), 'with_score': len(sc), 'mean_title_score': round(sum(sc)/len(sc), 4) if sc else None,
                          'max_title_score': max(sc) if sc else None})
    T = pl.DataFrame(tech_rows).sort('notebooks', descending=True); T.write_parquet(out/'techniques.parquet')
    D = pl.DataFrame([{'dataset': s, 'notebooks': n, 'max_title_score': max(ds_score[s]) if ds_score[s] else None} for s, n in ds_k.most_common()])
    D.write_parquet(out/'datasets_used.parquet')
    summary = {'teams': lb.height, 'kernels_listed': K.height, 'kernels_pulled': len(list((out/'kernels').iterdir())),
               'top_titles': K.filter(pl.col('score_in_title').is_not_null()).head(25).select('ref', 'title', 'score_in_title', 'votes').to_dicts(),
               'techniques': T.to_dicts(), 'datasets_top': D.head(60).to_dicts()}
    (out/'summary.json').write_text(json.dumps(summary, indent=1, default=str)); print(json.dumps({'stage': 'done', 'pulled': summary['kernels_pulled']}), flush=True)


if __name__ == '__main__':
    main()
