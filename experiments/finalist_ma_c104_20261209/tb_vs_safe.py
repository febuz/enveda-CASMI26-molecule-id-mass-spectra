"""Label-free comparison on the visible test: is TB-531's pick in Safe v3's pool, and which order agrees with TB?"""
import csv, json, sys
from pathlib import Path
import polars as pl
from polars_catalogue_inference import official_key

safe, tbdir = Path(sys.argv[1]), Path(sys.argv[2])
csv.field_size_limit(10**9)

def read_sub(p):
    out = {}
    for r in csv.DictReader(open(p)):
        smis = [s for s in r['smiles'].split(';') if s]
        keys = []
        for s in smis:
            try: k = official_key(s)
            except Exception: k = None
            keys.append(k)
        out[r['molecule_id']] = keys
    return out

e5 = pl.read_parquet(safe / 'e5_dump.parquet', columns=['molecule_id', 'cand_key', '_e5', 'baseline'])
l2 = pl.read_parquet(safe / 'l2tims_score.parquet')
panel = (e5.join(l2, on=['molecule_id', 'cand_key'], how='left')
         .group_by(['molecule_id', 'cand_key']).agg(pl.col('_e5').max(), pl.col('l2tims_score').max()))
pool = {m: set(g['cand_key'].to_list()) for (m,), g in panel.group_by('molecule_id')}
e5_top = {r['molecule_id']: r['cand_key'] for r in panel.sort(['molecule_id', '_e5', 'cand_key'], descending=[False, True, False]).group_by('molecule_id', maintain_order=True).first().iter_rows(named=True)}
l2_top = {r['molecule_id']: r['cand_key'] for r in panel.sort(['molecule_id', 'l2tims_score', 'cand_key'], descending=[False, True, False]).group_by('molecule_id', maintain_order=True).first().iter_rows(named=True)}
l2_rank = {}
for (m,), g in panel.group_by('molecule_id'):
    order = g.sort(['l2tims_score', 'cand_key'], descending=[True, False])['cand_key'].to_list()
    l2_rank[m] = {k: i + 1 for i, k in enumerate(order)}
final = {json.loads(l)['molecule_id']: json.loads(l)['keys'] for l in open(safe / 'molecule_detail.jsonl') if l.strip()}
res = {}
for name in sorted(p.name for p in tbdir.iterdir() if (p / 'submission.csv').exists()):
    tb = read_sub(tbdir / name / 'submission.csv')
    mids = sorted(m for m in set(tb) & set(final) if len(tb[m]) >= 10)
    t1 = {m: tb[m][0] for m in mids if tb[m] and tb[m][0]}
    in_pool = sum(1 for m, k in t1.items() if k in pool.get(m, ()))
    in_top25_final = sum(1 for m, k in t1.items() if k in final[m][:25])
    tb_top25_in_pool = sum(sum(1 for k in tb[m][:25] if k in pool.get(m, ())) for m in mids) / max(1, sum(min(25, len(tb[m])) for m in mids))
    l2r = sorted(l2_rank[m].get(k, 10**6) for m, k in t1.items() if k in pool.get(m, ()))
    res[name] = {
        'molecules': len(mids), 'tb_top1_in_safe_pool': in_pool, 'tb_top1_in_safe_final_top25': in_top25_final,
        'tb_top25_keys_in_safe_pool_frac': round(tb_top25_in_pool, 4),
        'top1_agree_final': sum(1 for m, k in t1.items() if final[m] and final[m][0] == k),
        'top1_agree_e5': sum(1 for m, k in t1.items() if e5_top.get(m) == k),
        'top1_agree_l2': sum(1 for m, k in t1.items() if l2_top.get(m) == k),
        'tb_top1_l2_rank_median_when_in_pool': l2r[len(l2r) // 2] if l2r else None,
        'tb_top1_l2_rank_le5': sum(1 for r in l2r if r <= 5),
    }
res['_safe_internal'] = {'molecules': len(final), 'e5_vs_l2_top1_differ': sum(1 for m in final if e5_top.get(m) != l2_top.get(m)),
                         'final_top1_equals_e5': sum(1 for m in final if final[m] and final[m][0] == e5_top.get(m)),
                         'final_top1_equals_l2': sum(1 for m in final if final[m] and final[m][0] == l2_top.get(m))}
print(json.dumps(res, indent=1))
