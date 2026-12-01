"""Normalize existing sidecars by verified source row; never join ambiguous molecule keys.
Runs remotely on node2; preserves original sidecars and performs no model inference.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import polars as pl

ap = argparse.ArgumentParser()
ap.add_argument('--panels', type=Path, required=True)
ap.add_argument('--out', type=Path, required=True)
a = ap.parse_args()
files = sorted(a.panels.glob('p*/panels/*.parquet'))
assert files, 'No panel files'
assert all((f.parent.parent/'features_claude'/f.name).is_file() for f in files), 'Sidecar generation is incomplete'
a.out.mkdir(parents=True, exist_ok=True)
records = []
for panel in files:
    side = panel.parent.parent/'features_claude'/panel.name
    metadata = json.loads(side.with_suffix('.manifest.json').read_text())
    panel_sha = hashlib.sha256(panel.read_bytes()).hexdigest()
    assert panel_sha == metadata['panel_sha256'], f'Changed source panel: {panel}'
    keys = ['mid', 'cand_key']
    src = pl.read_parquet(panel, columns=keys).with_columns(pl.col(keys).cast(pl.String))
    frame = pl.read_parquet(side)
    observed = frame.select(pl.col(keys).cast(pl.String))
    assert src.equals(observed), f'Row alignment differs: {panel}'
    assert not observed.null_count().select(pl.sum_horizontal(pl.all())).item(), f'Null key: {panel}'
    unique = observed.select(pl.struct(keys).n_unique()).item()
    dest = a.out/panel.parent.parent.name/panel.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    frame.with_row_index('panel_row').with_columns(pl.lit(panel_sha).alias('panel_sha256')).write_parquet(dest)
    records.append({'part':panel.parent.parent.name,'file':panel.name,'rows':frame.height,
                    'duplicate_molecule_key_rows':frame.height-unique,'ordered_keys_match':True,
                    'panel_sha256':panel_sha,'sidecar_sha256':hashlib.sha256(side.read_bytes()).hexdigest(),
                    'output_sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
report = {'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'status':'data_alignment_complete','files':len(records),'rows':sum(r['rows'] for r in records),
          'all_ordered_keys_match':True,'files_with_duplicate_molecule_keys':sum(r['duplicate_molecule_key_rows']>0 for r in records),
          'join_key':['panel_sha256','panel_row'],
          'contract':'Verify source hash and row count before attaching features. Keep all unscorable queries; no MRR or production parity claim.',
          'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'records':records}
(a.out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2),flush=True)
