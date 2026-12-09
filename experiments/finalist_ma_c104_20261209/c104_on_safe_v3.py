"""Label-free: what would the c104 ranker do on Safe v3's own e5_dump (visible test, execution check only)?"""
import hashlib, json, sys
import polars as pl
import lightgbm as lgb
import c104_stage
dump, model_path, report = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
data = open(model_path, 'rb').read(); assert hashlib.sha256(data).hexdigest() == report['model_sha256']
model = lgb.Booster(model_str=data.decode())
e5 = pl.read_parquet(dump)
swaps, info = c104_stage.decide(e5, model, float(report['threshold']))
lead_e5 = (e5.sort(['molecule_id', '_e5', 'cand_key'], descending=[False, True, False]).group_by('molecule_id', maintain_order=True).first()
           .select('molecule_id', pl.col('cand_key').alias('lead_e5')))
lead_bl = (e5.sort(['molecule_id', 'baseline', 'cand_key'], descending=[False, True, False]).group_by('molecule_id', maintain_order=True).first()
           .select('molecule_id', pl.col('cand_key').alias('lead_bl')))
both = lead_e5.join(lead_bl, on='molecule_id')
j = swaps.join(lead_e5, on='molecule_id', how='left')
print(json.dumps({**info, 'swaps': swaps.height, 'swaps_where_e5_leader_is_baseline_leader': int((j['lead_e5'] == j['previous_top']).sum()),
                  'molecules_e5_leader_differs_from_baseline_leader': int((both['lead_e5'] != both['lead_bl']).sum()),
                  'challenger_rank_hist': swaps['challenger_rank'].value_counts().sort('challenger_rank').rows()[:15]}))
