"""Locate truth losses before ranking; candidate recall only, not a score claim."""
import glob,hashlib,json,time
from pathlib import Path
import polars as pl
import numpy as np
assert not str(Path.cwd()).startswith('/Users/')
started=time.monotonic();base=Path('/media/knight2/claude-data/knight1')
cross=base/'codex_v39ad_context_20261207/canonical_crosswalk'
receipt=json.loads((cross/'receipt.json').read_text());assert receipt['status']=='COMPLETE'
lookup=dict(pl.concat([pl.read_parquet(cross/p,columns=['smiles','metric_key']) for p in sorted(receipt['parts'])]).iter_rows())
truth=pl.read_parquet('output/per_view.parquet').select('mid','cls','truth').unique()
raw=pl.concat([pl.read_parquet(p,columns=['mid','cls','cand_key','cand_smiles','pubchem','expansion','t2','parent_key'])
               for p in sorted(glob.glob('/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/panels/*.parquet'))])
raw=raw.with_columns(pl.Series('metric',[lookup[s] for s in raw['cand_smiles']])).join(truth,on=['mid','cls'],validate='m:1')
selected=pl.concat([pl.read_parquet(p,columns=['mid','cls','cand_key']) for p in sorted((base/'joint_matrix_20261206/e5full').glob('FRESHDEV_*.parquet')) if not p.name.endswith('_universe.parquet')]).unique()
selected=selected.with_columns(pl.lit(True).alias('selected'))
rows=raw.join(selected,on=['mid','cls','cand_key'],how='left',validate='m:1')
per=rows.group_by('mid','cls').agg(pl.col('truth').first(),pl.len().alias('raw_rows'),pl.col('selected').fill_null(False).sum().alias('selected_rows'),
 (pl.col('metric')==pl.col('truth')).any().alias('raw_truth'),
 ((pl.col('metric')==pl.col('truth')) & pl.col('selected').fill_null(False)).any().alias('selected_truth'))
# Immutable attribution sidecar; no candidate-selection weights are fitted here.
rows.filter((pl.col('metric')==pl.col('truth')) & ~pl.col('selected').fill_null(False)).write_parquet('output/removed_truth_rows.parquet')
per.write_parquet('output/candidate_recall.parquet')
summary=per.group_by('cls').agg(pl.len().alias('views'),pl.col('raw_truth').mean().alias('raw_candidate_recall'),pl.col('selected_truth').mean().alias('selected_candidate_recall'),
 (pl.col('raw_truth') & ~pl.col('selected_truth')).sum().alias('truth_lost_in_selection'),(~pl.col('raw_truth')).sum().alias('truth_missing_before_selection')).sort('cls').to_dicts()
sha=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
report={'status':'COMPLETE_REUSED_DEV_CANDIDATE_COVERAGE_ONLY','summary':summary,
        'gpu_used':False,'seconds':time.monotonic()-started,'source_sha256':sha(__file__),
        'crosswalk_receipt_sha256':sha(cross/'receipt.json'),
        'candidate_recall_sha256':sha('output/candidate_recall.parquet'),
        'limitation':'Candidate presence is not ranking accuracy or official score; raw panel is not production candidate generation.'}
Path('candidate_loss_report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
