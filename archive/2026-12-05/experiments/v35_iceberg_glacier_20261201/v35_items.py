"""V35 FRESHDEV items for the ICEBERG/GLACIER same-formula re-rank (Claude, 01-12; issue #15; owner "doe de ICEBERG en GLACIER").
Same FRESHDEV pipeline as the V32/V33 probes; base score = V26e (E5 frozen weights + pop + M1 0.28, add_m1 as the driver).
Per group: top 60 by base score; same-formula subgroups (>= 2 members, RDKit CalcMolFormula); items per query spectrum:
  ICEBERG: positive [M+H]+/[M+Na]+ spectra; GLACIER: [M+H]+ only (the V27b design). Candidates = members of same-formula subgroups.
MassSpecGym overlap flag per truth key (InChIKey14 in MassSpecGym.tsv), so the not-in-MSG stratum can be read separately.
Usage (node2): cd runs/ideas && PYTHONPATH=../r3/src:../r3/code:. python3 v35_items.py --out v35 --msg /mnt/pmem1/casmi26/data/MassSpecGym.tsv"""
from __future__ import annotations
import argparse, hashlib, io, json, sys, tarfile, time
from collections import defaultdict
from pathlib import Path
import sitecustomize  # noqa: F401  node2 pandas blocker
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import lightgbm as lgb
from s1_dump_eval import W_COMP, SEED, estimate_bit_priors
from r3_e5_retrain import s1d_v7
D = Path('/mnt/pmem1/casmi26/runs/s1v7/data'); V7 = Path('/home/knight2/casmi26/runs/fpnet_v7/out'); TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
FROZEN = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15, 'pop': .15, 'm1': .28}
N2 = {'P': .25, 'B': .10, 'S': .15, 'R4b': 0., 'R4s': .25, 'pop': .15, 'm1': .42}
GRID = {'P': (.25, .4, .55), 'B': (.1, .2, .3), 'S': (.05, .15, .25), 'R4b': (0., .1, .2), 'R4s': (.05, .15, .25), 'pop': (.05, .15, .3, .5), 'm1': (.14, .28, .42)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', type=Path, required=True); ap.add_argument('--msg', type=Path, required=True); ap.add_argument('--top', type=int, default=60); a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic(); log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    W_C2 = {k: v for k, v in zip(sorted(W_COMP), (.25, .55, .20))}; assert set(W_C2) == set(W_COMP) and sorted(W_COMP) == ['class1', 'class2', 'class3'], W_COMP
    from analyze_v3 import with_gid
    from analyze_v4 import load
    import analyze_h2b as B
    from corrected_panels import fix_rk
    from hx00b_rk_leak import rr_of
    from score_v24_holdout import add_m1
    engine = lgb.Booster(model_file=str(D/'casmi26-fragment-ablation-and-audit/fragment_ablation/experimental_ranker.txt'))
    pop = pl.read_csv(D/'casmi26-own-prior-fast/out/own_pool_popularity.csv', columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(D/'casmi26-own-prior-fast/out/own_pool_popularity.parquet', columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    meta = next((D/'casmi26-quantized-np-library').rglob('meta.parquet')); km_arr = np.load(meta.parent/'kingdom_mask.npy').astype(np.uint8)
    km = {k: int(v) for k, v in zip(pl.read_parquet(meta, columns=['ik14'])['ik14'].to_list(), km_arr.tolist()) if int(v) & 15}
    gr = {}
    with tarfile.open('/mnt/pmem1/casmi26/data/panels_FRESHDEV.tar.gz', 'r:gz') as tf:
        mem = {m.name: m for m in tf.getmembers() if m.isfile()}
        for p in (0, 1):
            for row in pq.ParquetFile(io.BytesIO(tf.extractfile(mem[f'panels_FRESHDEV_p{p}/groups_eval{p}.parquet']).read())).read().to_pylist():
                gr[row['mid']] = [int(x) for x in row['rows']]
    dirs = sorted({p.parents[1] for p in Path('/mnt/pmem1/casmi26/runs/s1v7/panels').rglob('panels/*.parquet')})
    raw = with_gid(pl.concat([load(d, ['FRESHDEV']) for d in dirs], how='vertical_relaxed')).filter(pl.col('cond') == 'clean')
    fk = set(raw['key'].unique().to_list())
    excl = set(json.loads((D/'casmi26-v24-fpnet-v6-highres-gpu/out/fpnet_excluded_identities.json').read_text())) | set(json.loads((D/'casmi26-v24-fpnet-n128-inst-gpu/out/fpnet_excluded_identities.json').read_text()))
    pi = estimate_bit_priors(TRAIN, excl | fk, max_mols=25000)
    raw = raw.with_columns(pl.Series('fp_mlp', s1d_v7(raw, gr, TRAIN, V7, pi, log)))
    df = B.prep_panel(fix_rk(raw, engine), pop, ppop, mode='h1_pcp300')
    t2row = pl.col('t2').fill_null('').cast(pl.String) != ''
    base_c = df.filter(~t2row).select('gid', 'cand_key').unique().with_columns(pl.lit(True).alias('_pic'))
    df = df.join(base_c, left_on=['gid', 'parent_key'], right_on=['gid', 'cand_key'], how='left').with_columns(pl.col('_pic').fill_null(False)).filter(~(t2row & pl.col('_pic')))

    def bundle(root, name):
        d = next(q.parent for q in root.rglob('features.json') if q.parent.name == name)
        return json.loads((d/'features.json').read_text()), [lgb.Booster(model_file=str(m)) for m in sorted(d.glob('classmixed_ranker_seed*.txt'))]
    M = {'P': bundle(D/'casmi26-audit-v4-analysis', 'Rplusfp'), 'B': bundle(D/'casmi26-h2e-rkfix', 'E_bal'), 'S': bundle(D/'casmi26-h2e-rkfix', 'E_spec'),
         'R4b': bundle(D/'casmi26-h2g-regularized-ranker', 'R4_extratrees_bal'), 'R4s': bundle(D/'casmi26-h2g-regularized-ranker', 'R4_extratrees_spec')}
    z = lambda c: (pl.col(c)-pl.col(c).mean().over('gid'))/(pl.col(c).std(ddof=0).over('gid')+1e-9)
    df = df.with_columns([pl.Series('s'+k, np.mean([m.predict(df.select(f).to_numpy().astype(np.float32), num_threads=8) for m in ms], 0)) for k, (f, ms) in M.items()])
    df = df.with_columns([z('s'+k).alias('z'+k) for k in M]).select('gid', 'key', 'cls', 'label', 'cand_key', 'pop_e1', *['z'+k for k in M])
    smi = {(g, ck): sm for g, ck, sm in raw.select('gid', 'cand_key', 'cand_smiles').unique(['gid', 'cand_key']).iter_rows()}
    g2mid = dict(raw.select('gid', 'mid').unique('gid').iter_rows())
    half = {k: int(hashlib.sha256((k+'n2-half').encode()).digest()[0]) % 2 for k in df['key'].unique().to_list()}   # same halves as N2
    df = df.with_columns(pl.col('key').replace_strict(half).alias('_h'))
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog('rdApp.*')
    s = sum(FROZEN[k]*df['z'+k].to_numpy() for k in M) + FROZEN['pop']*df['pop_e1'].to_numpy()
    df = df.with_columns(pl.Series('E5', s)); df = df.with_columns(pl.Series('sc', add_m1(df, 'E5', km, FROZEN['m1'])))
    df = df.with_columns(pl.col('sc').rank('ordinal', descending=True).over('gid').alias('rank'))
    top = df.filter(pl.col('rank') <= a.top)
    fcache = {}
    def formula(sm):
        if sm not in fcache:
            m = Chem.MolFromSmiles(sm) if sm else None
            fcache[sm] = CalcMolFormula(m) if m is not None else None
        return fcache[sm]
    rows = []
    for g, k, c, lab, ck, sc, rk in top.select('gid', 'key', 'cls', 'label', 'cand_key', 'sc', 'rank').iter_rows():
        sm = smi.get((g, ck)); rows.append((g, k, c, int(lab), ck, sm, float(sc), int(rk), formula(sm)))
    base = pl.DataFrame(rows, schema={'gid': pl.String, 'key': pl.String, 'cls': pl.String, 'label': pl.Int64, 'cand_key': pl.String, 'smiles': pl.String,
                                      'sc': pl.Float64, 'rank': pl.Int64, 'formula': pl.String}, orient='row')
    base = base.with_columns(pl.len().over('gid', 'formula').alias('fsize')).with_columns(((pl.col('fsize') >= 2) & pl.col('formula').is_not_null()).alias('in_group'))
    msg = pl.read_csv(a.msg, separator='\t', columns=['inchikey'], infer_schema=False)['inchikey'].str.slice(0, 14).unique().to_list(); msg = set(msg)
    base = base.with_columns(pl.col('key').str.slice(0, 14).is_in(list(msg)).alias('truth_in_msg'))
    base.write_parquet(a.out/'v35_base.parquet')
    # spectra
    need = {g2mid[g] for g in base['gid'].unique().to_list()}
    idx = sorted({i for m in need for i in gr[m]})
    t = pl.read_parquet(TRAIN, columns=['adduct', 'ionization_mode', 'precursor_mz', 'collision_energy_ev', 'instrument_type', 'ms2_mzs', 'ms2_normalized_intensities'])[idx]
    spec = dict(zip(idx, t.iter_rows(named=True)))   # polars only (pyarrow.dataset pulls the blocked pandas shim on node2)
    grp = defaultdict(list)
    for g, sm, ing in base.select('gid', 'smiles', 'in_group').iter_rows():
        if ing and sm:
            grp[g].append(sm)
    n = {'ice': 0, 'gl': 0}
    with open(a.out/'items_ice.jsonl', 'w') as fi, open(a.out/'items_gl.jsonl', 'w') as fg:
        for g, cands in grp.items():
            for i in gr[g2mid[g]]:
                r = spec[i]; ad = r['adduct']; _ces = [float(x) for x in (r['collision_energy_ev'] or []) if x is not None and x == x]; ce = float(np.median(_ces)) if _ces else None   # stepped CE lists -> median
                it = {'qid': f'{g}|{i}', 'gid': g, 'adduct': ad, 'precursor': r['precursor_mz'], 'ce': ce,
                      'instrument': r['instrument_type'], 'peaks': [[float(m), float(v)] for m, v in zip(r['ms2_mzs'], r['ms2_normalized_intensities'])], 'cands': sorted(set(cands))}
                if r['ionization_mode'] == 'positive' and ad in ('[M+H]+', '[M+Na]+'):
                    fi.write(json.dumps(it) + '\n'); n['ice'] += 1
                if ad == '[M+H]+':
                    fg.write(json.dumps(it) + '\n'); n['gl'] += 1
    rep = {'groups': base['gid'].n_unique(), 'groups_with_same_formula': len(grp), 'items': n, 'unique_cand_smiles': len({s for c in grp.values() for s in c}),
           'truth_in_group_share': float(base.filter(pl.col('label') == 1)['in_group'].mean() or 0), 'truth_in_top': int(base.filter(pl.col('label') == 1).height),
           'msg_truth_share': float(base.filter(pl.col('label') == 1)['truth_in_msg'].mean() or 0), 'seconds': round(time.monotonic()-t0)}
    (a.out/'v35_items_report.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **rep)


if __name__ == '__main__':
    sys.exit(main())
