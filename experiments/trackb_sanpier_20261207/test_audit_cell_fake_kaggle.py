# node2 CPU test of the Track B audit cell (Claude 07-12): fake /kaggle layout, globals as the K9/VT cells leave them. Usage: python3 test_audit_cell_fake_kaggle.py CELL.py OUTDIR OLD_FIXTURE_DIR
import json, shutil, sys, io, contextlib
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
cell_path, base, old = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
if base.exists(): shutil.rmtree(base)
inp, w = base / 'input', base / 'working'
(inp / 'competitions/casmi').mkdir(parents=True); w.mkdir(parents=True)
for f in ('test.parquet', 'sample_submission.csv'):
    shutil.copy(old / 'input/competitions/casmi' / f, inp / 'competitions/casmi' / f)
(w / 'submission.csv').write_text('molecule_id,smiles\nm1,CCO;CCCO\nm2,c1ccccc1O;C[C@H](N)C(=O)O\nm3,CC(=O)O\n')   # no metric duplicates (the old fixture had 2 on purpose)
ids = [l.split(',')[0] for l in (w / 'submission.csv').read_text().splitlines()[1:]]
pub = inp / 'datasets/sanpier/casmi-spectrum-model-v1/bundle'; pub.mkdir(parents=True)
for n in ('final_model.pt', 'config.json'): (pub / n).write_bytes(b'pub-' + n.encode())
v80 = inp / 'datasets/popwenman/v80/out'; v80.mkdir(parents=True); (v80 / 'final_model.pt').write_bytes(b'v80')
vt = inp / 'datasets/ishankarnick/vt/sub/vt'; vt.mkdir(parents=True); (vt / 'final_model.pt').write_bytes(b'vt-short')
(inp / 'datasets/ishankarnick/vt/sub/deeper/vt').mkdir(parents=True); (inp / 'datasets/ishankarnick/vt/sub/deeper/vt/final_model.pt').write_bytes(b'vt-long')
own = w / 'tb_own_bundle'; own.mkdir(); (own / 'final_model.pt').write_bytes(b'own'); (own / 'config.json').write_text('{}')
pq.write_table(pa.table({'molecule_id': ids * 3, 'neural_ok': [True] * len(ids) * 2 + [False] * len(ids)}), w / 'neural_public.parquet')
pq.write_table(pa.table({'molecule_id': ids[:-2], 'neural_ok': [True] * (len(ids) - 2)}), w / 'neural_ours.parquet')
pq.write_table(pa.table({'molecule_id': ids, 'x': list(range(len(ids)))}), w / 'frozen_candidate_evidence.parquet')
(w / 'vt_lists.json').write_text(json.dumps({i: [] for i in ids}))
(w / 'neural_ours.parquet.errors.json').write_text(json.dumps([{'molecule_id': ids[-1]}, {'molecule_id': ids[-2]}]))
(w / 'submission_neural.log').write_text('ok\nkept at baseline for 2 molecules\n')
src = cell_path.read_text(); head, tail = src.split('\n\ntry:\n    _tb_audit_writer()', 1)
g = {'__name__': '__main__', 'IS_RERUN': False, 'PUB_BUNDLE': pub, 'V80_BUNDLE': v80, 'OURS_BUNDLE': v80,
     'VT_CFG': {'NEURAL': [('vt/final_model.pt', 0.15)]}}
exec(compile(head, 'tb_audit_cell', 'exec'), g)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    g['_tb_audit_writer'](str(w), str(inp))
out = buf.getvalue(); print(out[-1500:])
a = json.loads((w / 'submission_audit.json').read_text()); h = json.loads((w / 'input_hashes.json').read_text())
vtr = a['consumed_receipts']['vt_neural_resolved_by_vt_rule']['vt/final_model.pt']
checks = {
 'status_passed': a['status'] == 'passed', 'ids_exact': a['ids_match_sample_exactly'] is True,
 'degraded_2': a['degraded'] == 2 and a['degraded_sources'] == {'neural_ours.parquet.errors.json': 2},
 'consumed_keys': sorted(a['consumed_receipts']) == ['OURS_BUNDLE', 'PUB_BUNDLE', 'V80_BUNDLE', 'tb_own_bundle', 'vt_neural_resolved_by_vt_rule'],
 'vt_shortest_glob': vtr['resolved'].endswith('sub/vt/final_model.pt') and vtr['sha'] is not None,
 'cover_public': a['stage_coverage']['neural_public.parquet'] == {'rows': 3 * len(ids), 'molecules': len(ids), 'molecules_neural_ok': len(ids)},
 'cover_ours': a['stage_coverage']['neural_ours.parquet']['molecules_neural_ok'] == len(ids) - 2,
 'cover_frozen_no_ok_col': a['stage_coverage']['frozen_candidate_evidence.parquet']['molecules_neural_ok'] is None,
 'cover_vt_lists': a['stage_coverage']['vt_lists.json'] == {'molecules': len(ids)},
 'mounted_has_all': len(h['mounted_inventory']) == 6 and 'NOT a consumption claim' in h['mounted_inventory_note'],
 'log_marker': a['log_markers'] == {'submission_neural.log': {'kept at baseline': 1}},
 'lines': all(x in out for x in ('"candidate": "TB-ours-ltims"', '"source_policy": "passed"', '"stage": "done"', '"pop_keys": null')),
}
# negative 1: the old fixture with 2 metric duplicates -> failed
shutil.copy(old / 'working/submission.csv', w / 'submission.csv')
with contextlib.redirect_stdout(io.StringIO()):
    g['_tb_audit_writer'](str(w), str(inp))
a1 = json.loads((w / 'submission_audit.json').read_text())
checks['neg_metric_duplicates_fail'] = a1['status'] == 'failed' and a1['rows_metric_duplicates'] == 2
# negative 2: drop one id from the submission -> ids_match_sample_exactly False, status failed
rows = (w / 'submission.csv').read_text().splitlines(); (w / 'submission.csv').write_text('\n'.join(rows[:-1]) + '\n')
with contextlib.redirect_stdout(io.StringIO()):
    g['_tb_audit_writer'](str(w), str(inp))
a2 = json.loads((w / 'submission_audit.json').read_text())
checks['neg_missing_id_fails'] = a2['status'] == 'failed' and a2['ids_match_sample_exactly'] is False
print(json.dumps(checks)); print('ALL', all(checks.values()))
