"""Net effect of generated rows in an L350-F prefilter run (Claude, 28-11). Usage: python3 source_effect.py <prefilter_dir>
PubChem-only ranks are exact for truths with combined rank <= 300, so PubChem-only recall/MRR are lower bounds."""
import json, sys
from pathlib import Path
import numpy as np, polars as pl
d = Path(sys.argv[1]); t = pl.read_parquet(d/'topk.parquet'); q = pl.read_parquet(d/'per_query.parquet'); n = q.height
tr = t.filter(pl.col('is_truth')).select('mid', 'rank', 'src')
pc = t.filter(pl.col('src') == 1).with_columns(pl.col('rank').rank('ordinal').over('mid').alias('pc_rank'))
tp = tr.filter(pl.col('src') == 1).join(pc.select('mid', 'rank', 'pc_rank'), on=['mid', 'rank'])
m = lambda r: float(np.sum(np.where(np.asarray(r, float) <= 25, 1/np.asarray(r, float), 0)))/n
gr = tr.filter(pl.col('src') == 0)['rank'].to_numpy()
out = {'queries': n, 'truth_present': float(q['present'].mean()), 'present_generated_only': float(np.mean([x == 0 for x in q['present_src'].to_list()])),
       'present_pubchem': float(np.mean([x == 1 for x in q['present_src'].to_list()])),
       'mrr25_full': m(q['rank'].drop_nulls().to_numpy()), 'mrr25_pubchem_only_lb': m(tp['pc_rank'].to_numpy()),
       'recall_full': {K: float((q['rank'].fill_null(10**9) <= K).sum())/n for K in (1, 25, 100, 300)},
       'recall_pubchem_only_lb': {K: float((tp['pc_rank'] <= K).sum())/n for K in (1, 25, 100, 300)},
       'generated_only_truths_top300': int(len(gr)), 'generated_only_truths_top25': int((gr <= 25).sum()), 'mrr_from_generated_only': m(gr),
       'generated_share_top25': float(t.filter(pl.col('rank') <= 25).group_by('mid').agg((pl.col('src') == 0).mean().alias('g'))['g'].mean())}
out['delta_generated_rows'] = out['mrr25_full'] - out['mrr25_pubchem_only_lb']
(d/'source_effect.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
