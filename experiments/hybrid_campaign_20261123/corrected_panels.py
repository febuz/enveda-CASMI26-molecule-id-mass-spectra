"""HX-00 (hybrid campaign, VAL-01): corrected, exposure-checked panel contract for every HX arm.

One loader for all arms (Claude H2a/H1 and Codex HX-01..04), so that dLB numbers are comparable:
  * corrected novel-truth semantics = analyze_h2a.prep (single definition, imported): a class-3 truth enters as a generated
    candidate (coconut 0, pop = pop(generating parent) - 1, expansion_f 1, parent_pop = generating parent's pop);
  * hard asserts on every novel-truth row; label-side columns can never be features (assert_label_blind);
  * one pinned class weighting W = .25/.20/.55 (test class shares) and one RR@25 (ordinal ranks, ties against nobody:
    deterministic order by score then cand_key). analyze_v3.SHARES (.28/.20/.52) and analyze_v4.MIX are NOT used here;
  * tracks: recognition (class1), catalogue (class2), new_identity (class3, scaffold seen among the fitted R+fp TRAIN
    identities), new_scaffold (class3, scaffold unseen or acyclic);
  * metadata-only shortcut probe: rank class-3 groups by one non-spectral column alone vs the uniform expectation;
  * exposure table: panel identities vs FPNet fold-safe exclusions, vs fitted ranker TRAIN, vs Codex's frozen fresh
    DEV-1000 / CONFIRM-200 manifest (which must stay closed: any overlap with a scored panel is a hard failure);
  * manifest: sha256 of every panel file, of the panel generators' source manifests and of this file.
v2 (24-11): fix_rk() also removes the truth-row COCONUT flag from rk/fusion (pass engine=...).
Stress: the T2u/H1 panels are clean-only -> the HX stress gate is NOT evaluable here (reported as inconclusive).
Kaggle CPU, no pandas. Attribution: Claude (Opus 5.5), 23-11.
"""
from pathlib import Path
import argparse, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl

W = {'class1': .25, 'class2': .20, 'class3': .55}
LABEL_SIDE = {'mid', 'key', 'subset', 'split', 'draw', 'cond', 'cls', 'catv', 'gid', 'label', 'exp_truth', 'truth_in_cands', 'truth_coconut',
              'truth_parent_key', 'truth_src', 'truth_parent_pop', 'truth_pc_pop', 'truth_pc_rank', 'track', 'scaffold'}
PROBE = ['coconut', 'pop', 'pop_e1', 'parent_pop', 'expansion_f', 't2_f', 'mass_error_ppm', 'log_candidate_count', 'rk', 'mass', 'pc_pop', 'pc_rank']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def assert_label_blind(feats):
    bad = sorted(set(feats) & LABEL_SIDE); assert not bad, f'label-side columns used as features: {bad}'
    return True


def fix_rk(t, engine):
    """HX-00 v2 (24-11): recompute the frozen-engine score rk and fusion with coconut = 0 for every novel-truth row.
    Call on the RAW panel (before any prep). engine = lgb.Booster of experimental_ranker.txt (sha e82e3775...).
    The stored rk/fusion were computed with the truth's own catalogue COCONUT flag (truth-row leak, see AUDIT HX-00 result)."""
    from hx00b_rk_leak import recompute
    raw = recompute(t, engine, fix_truth=False); assert float((raw['_rk']-raw['rk']).abs().max()) < 1e-4, 'stored rk not reproduced'
    c = recompute(t, engine, fix_truth=True)
    return c.with_columns(pl.col('_rk').cast(pl.Float32).alias('rk'), pl.col('_fusion').cast(pl.Float32).alias('fusion')).drop(['_rk', '_fusion', '_row'])


def corrected(t, pop, ppop, engine=None):
    from analyze_h2a import prep   # the single definition of the corrected treatment
    return prep(fix_rk(t, engine) if engine is not None else t, pop, ppop)


def assert_corrected(t):
    nt = t.filter((pl.col('catv') == 'novel') & pl.col('label'))
    chk = {'novel_truth_rows': nt.height,
           'coconut_nonzero': int((nt['coconut'] != 0).sum()),
           'pop_e1_null': int(nt['pop_e1'].is_null().sum()), 'truth_parent_pop_null': int(nt['truth_parent_pop'].is_null().sum()),
           'pop_e1_not_parent_minus_1': int(((nt['pop_e1'] - (nt['truth_parent_pop'].fill_null(0.) - 1.)).abs() > 1e-9).sum()),
           'expansion_f_not_1': int((nt['expansion_f'] != 1).sum()),
           'parent_pop_not_truth_parent': int(((nt['parent_pop'] - nt['truth_parent_pop'].fill_null(0.)).abs() > 1e-9).sum()),
           'novel_truth_not_regenerated': int((~nt['exp_truth']).sum())}
    bad = {k: v for k, v in chk.items() if k != 'novel_truth_rows' and v}
    assert not bad, f'corrected semantics violated: {bad}'
    return chk


def rr_at25(t, score, extra=()):
    """Per (key, cls) mean RR@25 and top1 over the identity's groups; deterministic ordinal ranks (score desc, cand_key asc)."""
    x = t.with_columns(_s=score).sort(['gid', '_s', 'cand_key'], descending=[False, True, False]).with_columns(_rank=pl.int_range(1, pl.len()+1).over('gid'))
    r = x.group_by(['gid', 'key', 'cls', *extra]).agg(pl.when(pl.col('label')).then(pl.col('_rank')).otherwise(None).min().alias('rank'))
    r = r.with_columns(rr=pl.when(pl.col('rank') <= 25).then(1/pl.col('rank')).otherwise(0.).fill_null(0.), top1=(pl.col('rank') == 1).fill_null(False).cast(pl.Float64))
    return r.group_by(['key', 'cls', *extra]).agg(pl.col('rr').mean(), pl.col('top1').mean())


def lb(tab):
    return sum(W[c]*float(tab.filter(pl.col('cls') == c)['rr'].mean() or 0.) for c in W)


def scaffold_of(smiles):
    from rdkit import Chem
    from rdkit.Chem.Scaffolds import MurckoScaffold
    m = Chem.MolFromSmiles(smiles or '')
    return None if m is None else (Chem.MolToSmiles(MurckoScaffold.GetScaffoldForMol(m), isomericSmiles=False) or '')


def shortcut_probe(t):
    """Rank labelled class-3 groups by one column alone (both directions, average ranks); compare with the uniform MRR@25."""
    g = t.filter((pl.col('cls') == 'class3') & pl.col('label').any().over('gid'))
    out = {}
    n = g.group_by('gid').agg(pl.len().alias('n'))['n'].to_numpy()
    out['uniform_mrr25'] = float(np.mean([sum(1/k for k in range(1, min(m, 25)+1))/m for m in n])) if len(n) else None
    out['groups'] = int(len(n))
    for c in [c for c in PROBE if c in g.columns]:
        best = None
        for desc in (True, False):
            r = (g.with_columns(_r=pl.col(c).fill_null(0.).rank('average', descending=desc).over('gid'))
                  .filter(pl.col('label')).group_by('gid').agg(pl.col('_r').min()))
            m = float(np.where(r['_r'].to_numpy() <= 25, 1/r['_r'].to_numpy(), 0.).mean()) if r.height else 0.
            best = max(best or (0., ''), (m, 'desc' if desc else 'asc'))
        out[c] = {'mrr25': best[0], 'direction': best[1]}
    u = out['uniform_mrr25'] or 0.
    out['flagged'] = sorted(c for c in PROBE if c in out and out[c]['mrr25'] > 2*u + .02 and c not in ('pop',))   # raw pop = the leak being removed
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ('pop', 'popfull', 'rankers', 'fit-train', 'comp-train', 'out'):
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--train', type=Path, action='append', default=[]); ap.add_argument('--eval', type=Path, action='append', required=True)
    ap.add_argument('--h1', type=Path, action='append', default=[]); ap.add_argument('--fpnet-excl', type=Path, default=None); ap.add_argument('--fresh', type=Path, default=None)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    from analyze_v3 import with_gid
    from analyze_v4 import load
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}, default=float), flush=True)
    pop = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64}).drop_nulls().group_by('inchikey14').agg(pl.col('pop').max())
    ppop = dict(pl.read_parquet(a.popfull, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
    rep = {'contract': 'HX-00 corrected panels v1', 'weights': W, 'rr': 'RR@25 ordinal, ties by cand_key asc', 'stress': 'not evaluable: panels are clean-only -> inconclusive'}
    files = {}
    for role, dirs in (('eval', a.eval), ('train', a.train), ('h1', a.h1)):
        for d in dirs:
            for f in sorted(d.rglob('panels/*.parquet')):
                files[f'{role}:{d.name}/{f.name}'] = sha(f)
            for m in d.rglob('source_manifest.json'):
                rep.setdefault('generator_sources', {})[f'{role}:{d.name}'] = json.loads(m.read_text())
    rep['panel_files'] = files; rep['self_sha256'] = sha(__file__)
    ev = corrected(with_gid(pl.concat([load(d, ['DEV']) for d in a.eval], how='vertical_relaxed')).filter(pl.col('cond') == 'clean'), pop, ppop)
    rep['assert_eval'] = assert_corrected(ev)
    tr_keys = set()
    if a.train:
        tr = corrected(with_gid(pl.concat([load(d, ['TRAIN']) for d in a.train], how='vertical_relaxed')).filter(pl.col('cond') == 'clean'), pop, ppop)
        rep['assert_train'] = assert_corrected(tr); tr_keys = set(tr['key'].unique().to_list()); del tr
    h1_keys = set()
    for d in a.h1:
        h1_keys |= set(load(d, ['DEV'])['key'].unique().to_list())
    ev_keys = set(ev['key'].unique().to_list())
    fit = pl.concat([pl.scan_parquet(f).filter((pl.col('split') == 'TRAIN') & (pl.col('subset') == 'NP') & pl.col('label')).select('key')
                     for f in sorted(a.fit_train.rglob('panels/*.parquet'))]).collect()
    fit_keys = set(fit['key'].unique().to_list())
    exp = {'eval_identities': len(ev_keys), 'train_identities': len(tr_keys), 'h1_identities': len(h1_keys), 'fitted_ranker_train_identities': len(fit_keys),
           'eval_x_fitted_ranker_train': len(ev_keys & fit_keys), 'eval_x_new_train': len(ev_keys & tr_keys)}
    if a.fpnet_excl is not None:
        ex = set(json.loads(a.fpnet_excl.read_text()))
        exp.update(fpnet_excluded=len(ex), eval_not_fpnet_safe=len(ev_keys - ex), train_not_fpnet_safe=len(tr_keys - ex), h1_not_fpnet_safe=len(h1_keys - ex))
    if a.fresh is not None:
        fm = pl.read_parquet(next(a.fresh.rglob('fresh_np_manifest.parquet')))
        coh = {c: set(fm.filter(pl.col('cohort') == c)['key'].to_list()) for c in fm['cohort'].unique().to_list()}
        for c, ks in coh.items():
            exp[f'fresh_{c}_identities'] = len(ks)
            exp[f'fresh_{c}_x_scored_panels'] = len(ks & (ev_keys | tr_keys | h1_keys))
        rep['fresh_manifest_sha256'] = sha(next(a.fresh.rglob('fresh_np_manifest.parquet')))
        if a.fpnet_excl is not None:
            exp['fresh_not_fpnet_safe'] = len(set(fm['key'].to_list()) - ex)   # >0 -> explicit-exclusion FPNet retrain needed before CONFIRM
    rep['exposure'] = exp
    hard = {k: v for k, v in exp.items() if (k.endswith('_x_scored_panels') or k in ('eval_x_fitted_ranker_train', 'eval_x_new_train', 'eval_not_fpnet_safe', 'train_not_fpnet_safe')) and v}
    rep['exposure_hard_failures'] = hard
    # tracks: scaffold of the truth identity vs scaffolds of the fitted ranker TRAIN identities
    comp = pl.read_parquet(a.comp_train, columns=['inchikey14', 'normalized_smiles']).unique('inchikey14')
    smi = dict(comp.filter(pl.col('inchikey14').is_in(list(ev_keys | fit_keys))).iter_rows())
    fit_sc = {s for s in (scaffold_of(smi.get(k)) for k in fit_keys) if s}
    sc = {k: scaffold_of(smi.get(k)) for k in ev_keys}
    ev = ev.with_columns(pl.col('key').replace_strict({k: (v or '') for k, v in sc.items()}, default='').alias('scaffold'))
    ev = ev.with_columns(pl.when(pl.col('cls') == 'class1').then(pl.lit('recognition')).when(pl.col('cls') == 'class2').then(pl.lit('catalogue'))
                         .when(pl.col('scaffold').is_in(list(fit_sc)) & (pl.col('scaffold') != '')).then(pl.lit('new_identity')).otherwise(pl.lit('new_scaffold')).alias('track'))
    rep['tracks'] = dict(ev.group_by('track').agg(pl.col('key').n_unique()).iter_rows())
    rep['shortcut_probe_eval'] = shortcut_probe(ev)
    # production reference on the contract (z(R+fp) + .15 pop_e1), so every arm reports against the same number
    import lightgbm as lgb
    rdir = next(q.parent for q in a.rankers.rglob('features.json') if q.parent.name == 'Rplusfp'); feats = json.loads((rdir/'features.json').read_text())
    assert_label_blind(feats); models = [lgb.Booster(model_file=str(m)) for m in sorted(rdir.glob('classmixed_ranker_seed*.txt'))]; assert len(models) == 3
    from analyze_t9 import add_fp_gaps
    ev = add_fp_gaps(ev) if 'fp_mlp_gap' not in ev.columns else ev
    ev = ev.with_columns(pl.Series('b_rfp', np.mean([m.predict(ev.select(feats).to_numpy().astype(np.float32), num_threads=4) for m in models], 0)))
    z = (pl.col('b_rfp')-pl.col('b_rfp').mean().over('gid'))/(pl.col('b_rfp').std(ddof=0).over('gid')+1e-9)
    tab = rr_at25(ev, z + .15*pl.col('pop_e1'), extra=('track',))
    rep['production_B'] = {'lb_mapped': lb(tab), 'by_class': {c: {'n': tab.filter(pl.col('cls') == c).height, 'mrr': float(tab.filter(pl.col('cls') == c)['rr'].mean() or 0.),
                                                                   'top1': float(tab.filter(pl.col('cls') == c)['top1'].mean() or 0.)} for c in W},
                           'by_track': {r[0]: {'n': r[1], 'mrr': r[2], 'top1': r[3]} for r in tab.group_by('track').agg(pl.len(), pl.col('rr').mean(), pl.col('top1').mean()).iter_rows()}}
    keep = [c for c in ev.columns if c in set(feats) | LABEL_SIDE | {'cand_key', 'pop_e1', 'expansion_f', 't2_f', 'parent_pop', 'grp_cat_dmax', 'b_rfp', 'pubchem', 'pc_rank', 'pc_pop'}]
    ev.select(keep).write_parquet(a.out/'hx00_eval_corrected.parquet', compression='zstd')
    rep['eval_parquet_sha256'] = sha(a.out/'hx00_eval_corrected.parquet'); rep['eval_rows'] = ev.height
    rep['seconds'] = round(time.monotonic()-t0); rep['pandas_imported'] = 'pandas' in sys.modules
    (a.out/'hx00_manifest.json').write_text(json.dumps(rep, indent=1, default=float)); log(stage='done', exposure=exp, tracks=rep['tracks'], flagged=rep['shortcut_probe_eval']['flagged'], B=rep['production_B']['lb_mapped'])
    assert not hard, f'exposure hard failures: {hard}'


if __name__ == '__main__':
    main()
