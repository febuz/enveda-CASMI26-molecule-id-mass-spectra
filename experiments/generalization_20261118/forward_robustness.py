"""Frozen-channel perturbation diagnostics on already-consumed real spectra.

The original retrieval/baseline stays fixed. This diagnoses only the newly added
forward-spectrum evidence, not end-to-end perturbation robustness or novelty.
"""
from pathlib import Path
from functools import lru_cache
import argparse, gc, hashlib, importlib.util, json, sys, time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from replay_forward_gates import clean, cosine_count, ranked, gate_weight, key

SCENARIOS = {
    'clean': {},
    'scale_intensity_100': {'scale': 100.},
    'reverse_peak_order': {'reverse': True},
    'mass_jitter_2ppm': {'ppm': 2.},
    'mass_jitter_10ppm': {'ppm': 10.},
    'intensity_noise_sigma025': {'sigma': .25},
    'drop_20pct_peaks': {'drop': .20},
    'add_5pct_spurious': {'spurious': .05},
    'combined_moderate': {'ppm': 5., 'sigma': .25, 'drop': .10, 'spurious': .05},
    'combined_severe': {'ppm': 20., 'sigma': .50, 'drop': .30, 'spurious': .10},
}

def perturb(row, cfg, seed):
    r = dict(row)
    m, v = np.asarray(row['ms2_mzs'], float), np.asarray(row['ms2_normalized_intensities'], float)
    rng = np.random.default_rng(seed)
    if cfg.get('ppm'): m = m * (1 + rng.normal(0, cfg['ppm'] * 1e-6, len(m)))
    if cfg.get('sigma'): v = v * rng.lognormal(0, cfg['sigma'], len(v))
    if cfg.get('drop'):
        keep = rng.random(len(m)) >= cfg['drop']; m, v = m[keep], v[keep]
    if cfg.get('spurious') and len(v):
        n = max(1, round(len(v) * cfg['spurious']))
        upper = max(11., float(row['precursor_mz']) - 1.1)
        m = np.r_[m, rng.uniform(10., upper, n)]
        v = np.r_[v, rng.uniform(.005, .05, n) * np.max(v)]
    v = v * cfg.get('scale', 1.)
    if cfg.get('reverse'): m, v = m[::-1], v[::-1]
    r['ms2_mzs'], r['ms2_normalized_intensities'] = m.tolist(), v.tolist()
    return r

def metrics(x):
    x = np.asarray(x)
    return {'mrr25': float(x.mean()), 'top1': float((x == 1).mean()), 'molecules': len(x)}

def main():
    p = argparse.ArgumentParser()
    for n in ['cache', 'external', 'expanded', 'consumed', 'selection', 'out']: p.add_argument('--'+n, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(exist_ok=True); start = time.monotonic()
    cfg = json.loads(a.selection.read_text()); assert cfg['primary_method'] == 'FIORA_quality40'
    original = json.loads((a.cache/'fiora_rerank_report.json').read_text())
    cache = {(r['smiles'],r['adduct'],r['native_HCD_CE']): (np.array(r['ms2_mzs']),np.array(r['ms2_normalized_intensities']))
             for r in pl.read_parquet(a.cache/'structure_only_forward_cache.parquet').iter_rows(named=True)}
    failures = {(r['cohort'],r['molecule_id'],r['candidate_rank']) for r in original['failures']}
    frozen = pl.read_csv(a.cache/'forward_rerank_per_identity.csv')
    keys = lru_cache(maxsize=2000)(key); rows = []; invariance = []
    inputs = [('external332',a.external/'external_measured_queries.parquet',a.expanded/'baseline_submission.csv',a.external/'external_labels.parquet'),
              ('consumed128',a.consumed/'fresh_queries.parquet',a.consumed/'clean/baseline_submission.csv',a.consumed/'sealed_fresh_labels.parquet')]
    for cohort, qf, bf, lf in inputs:
        queries = pl.read_parquet(qf); base = dict(pl.read_csv(bf).select('molecule_id','smiles').iter_rows())
        truth = dict(pl.read_parquet(lf).select('molecule_id','truth_key').iter_rows())
        for mid in frozen.filter(pl.col('cohort')==cohort)['molecule_id']:
            strings = base[mid].split(';'); identities = [keys(s) for s in strings]; target = truth[mid]
            baseline_rr = 1/(identities.index(target)+1) if target in identities else 0.
            observed = queries.filter(pl.col('molecule_id')==mid).to_dicts(); clean_order = None
            for scenario, settings in SCENARIOS.items():
                seeds = [0] if scenario in ['clean','scale_intensity_100','reverse_peak_order'] else [0,1,2]
                for repeat in seeds:
                    altered = [perturb(r, settings, int(hashlib.sha256(f'forwardstress:{mid}:{j}:{repeat}'.encode()).hexdigest()[:16],16)) for j,r in enumerate(observed)]
                    scores = np.full(len(strings),np.nan); counts = np.zeros(len(strings))
                    for i,s in enumerate(strings[:cfg['candidate_cap']]):
                        if (cohort,mid,i+1) in failures: continue
                        values=[]; matches=[]; complete=True
                        for row in altered:
                            qm,qv=clean(row)
                            if not len(qm): continue
                            local=[]
                            for energy in cfg['native_CE']:
                                item=cache.get((s,row['adduct'],energy))
                                if item is None: complete=False; break
                                pm,pv=item; keep=(abs(pm-row['precursor_mz'])>1)&(pm<row['precursor_mz']+1)
                                local.append(cosine_count(qm,qv,pm[keep],pv[keep]) if keep.any() else (0.,0))
                            if not complete: break
                            best=max(range(len(local)),key=lambda j:local[j][0]); values.append(local[best][0]); matches.append(local[best][1])
                        if complete and values: scores[i]=np.mean(values); counts[i]=min(matches)
                    weight=gate_weight(scores,counts,cfg['gate']); order=ranked(identities,scores,weight,cfg['protect_prefix'])
                    if scenario=='clean': clean_order=order
                    if scenario in ['scale_intensity_100','reverse_peak_order']:
                        invariance.append({'cohort':cohort,'molecule_id':mid,'control':scenario,'identical_ranks':order==clean_order})
                    rr=1/(order.index(target)+1) if target in order else 0.
                    rows.append({'cohort':cohort,'molecule_id':mid,'scenario':scenario,'repeat':repeat,'baseline_rr':baseline_rr,'selected_rr':rr,'high_weight':int(weight==cfg['high_weight'])})
            gc.collect()
    frame=pl.DataFrame(rows); frame.write_csv(a.out/'forward_stress_per_identity.csv'); summary={}
    for cohort in ['external332','consumed128']:
        sub=frame.filter(pl.col('cohort')==cohort); clean_frame=sub.filter(pl.col('scenario')=='clean').sort('molecule_id')
        clean_rr=clean_frame['selected_rr'].to_numpy(); summary[cohort]={}
        for scenario in SCENARIOS:
            g=sub.filter(pl.col('scenario')==scenario).group_by('molecule_id').agg(pl.col('selected_rr').mean(),pl.col('baseline_rr').first()).sort('molecule_id')
            value=g['selected_rr'].to_numpy(); delta=value-clean_rr; rng=np.random.default_rng(20261118)
            bs=delta[rng.integers(0,len(delta),(4000,len(delta)))].mean(1)
            raw=sub.filter(pl.col('scenario')==scenario)
            summary[cohort][scenario]={'mrr25':float(value.mean()),'original_baseline_mrr25':float(g['baseline_rr'].mean()),'delta_vs_clean_forward':float(delta.mean()),
                'paired_identity_ci95':np.quantile(bs,[.025,.975]).tolist(),'mean_top1_over_noise_seeds':float((raw['selected_rr']==1).mean()),
                'high_weight_fraction':float(raw['high_weight'].mean()),'identities':len(g),'perturbation_repeats':raw['repeat'].n_unique()}
    invariant=all(r['identical_ranks'] for r in invariance)
    report={'status':'completed_frozen_forward_channel_stress','selection_sha256':hashlib.sha256(a.selection.read_bytes()).hexdigest(),
        'scenarios':SCENARIOS,'cohorts':summary,'invariance_checks':len(invariance),'all_invariance_checks_passed':invariant,
        'real_identities':48,'synthetic_molecules_created':False,'configuration_tuned_on_stress':False,'baseline_recomputed_on_perturbations':False,
        'scope':'Conditional forward-channel robustness only: baseline retrieval fixed; consumed development data; no end-to-end or independent generalization claim.',
        'new_locked_panel_mounted':False,'gpu_used':False,'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-start,'production_promoted':False}
    assert not report['pandas_imported']
    (a.out/'forward_robustness_report.json').write_text(json.dumps(report,indent=2,allow_nan=False)); print(json.dumps(report,indent=2),flush=True)
    assert invariant, 'Numerical invariance failure; diagnostic evidence retained'

if __name__=='__main__': main()
