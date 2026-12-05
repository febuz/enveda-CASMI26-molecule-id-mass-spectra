"""Reconcile small saved receipts only; never runs data/model experiments locally."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import math

ROOT=Path(__file__).resolve().parents[2]


def main():
    now=datetime.now(timezone.utc);out=ROOT/'reports/progress_20261117';out.mkdir(exist_ok=True)
    external=json.loads((ROOT/'reports/external_evaluation/v2/external_evaluation/external_evaluation.json').read_text())
    routing=json.loads((ROOT/'reports/spectrum_categories_markov/v2/categorization_report.json').read_text())
    h2o=json.loads((ROOT/'reports/advanced_ml_20261116/sparkling_v6/sparkling/backend_report.json').read_text())
    library=json.loads((ROOT/'reports/campaign_20261116/casmi26-public-library-retrieval-robustness/public_library/public_library_report.json').read_text())
    nested=json.loads(next((out/'nested_v1').rglob('nested_screen_report.json')).read_text())
    analogue=external['metrics']['baseline'];fragment=external['metrics']['selected'];soft=routing['external']['routed']
    report={'period_end_utc':now.isoformat(),'period_start_utc':(now-timedelta(hours=24)).isoformat(),
        'meaning':'Evidence obtained in the last 24h; earlier reference models are rescored on matching panels. Not every model was newly trained in this window.',
        'same_external_332':{'analogue_reference':analogue,'fragment_ensemble':fragment,'soft_specialists':soft,
            'additional_soft_vs_fragment':{'mrr_delta':soft['mrr25']-fragment['mrr25'],
                'relative_mrr_change':soft['mrr25']/fragment['mrr25']-1,
                'accuracy_percentage_points':100*(soft['top1']-fragment['top1']),
                'extra_correct_top1':round(332*(soft['top1']-fragment['top1'])),
                'paired_mrr_ci95':routing['external']['paired_identity_bootstrap_delta95']},
            'soft_vs_analogue_reference':{'mrr_delta':soft['mrr25']-analogue['mrr25'],
                'relative_mrr_change':soft['mrr25']/analogue['mrr25']-1,
                'accuracy_percentage_points':100*(soft['top1']-analogue['top1']),
                'extra_correct_top1':round(332*(soft['top1']-analogue['top1']))},
            'scope':'Previously observed external panel; no injected targets; fixed development selection; not fresh confirmation or leaderboard.',
            'candidate_recall':routing['external']['candidate_recall']},
        'rmse':{'comparable_previous_value':None,'reduction_proven':False,
            'h2o_candidate_pair_grouped_cv_rmse':.07475265648917129,
            'top1_confidence_external_rmse':math.sqrt(routing['external']['probability_metrics']['brier']),
            'scope_warning':'Different targets/populations; these RMSE values cannot be subtracted or compared as before/after. SMILES identification is scored by MRR@25.'},
        'robustness':{'known_library_128':{'clean_mrr':library['known_library_mrr25'],'clean_top1':library['known_library_top1'],
            'stresses':library['robustness'],'scope':library['validation_limit']},
            'end_to_end_production_robustness_improvement_proven':False,
            'markov_gain_proven':False},
        'nested_screen':nested,
        'official_public_score':None,'official_rank':None,'colab_gpu_execution_verified':False}
    (out/'last24h_progress.json').write_text(json.dumps(report,indent=2))
    text=f'''Measured CASMI progress -- 17 November 2026
============================================

Window: {report['period_start_utc']} to {report['period_end_utc']}.
Only small experiment receipts are analysed locally. Data and models remain
remote. These measurements are not official competition scores.

Same 332-identity external panel
--------------------------------

* Analogue reference: MRR {analogue['mrr25']:.8f}, top1 {100*analogue['top1']:.4f}% (33/332).
* Frozen fragment ensemble: MRR {fragment['mrr25']:.8f}, top1 {100*fragment['top1']:.4f}% (72/332).
* Development-selected soft specialists: MRR {soft['mrr25']:.8f}, top1 {100*soft['top1']:.4f}% (79/332).

The additional specialist gain is +0.012967 MRR (+4.58% relative), +2.1084
accuracy percentage points and seven extra correct first choices. Paired MRR
95% interval [0.002860, 0.023779] excludes zero on this reused panel. This is
positive evidence, not a fresh blind result. Candidate recall is only 40.6627%:
ranking cannot identify the remaining absent catalogue structures. Markov
transitions did not add proven accuracy; soft routing explains this result.

Relative to the rescored analogue reference, total MRR difference is
{soft['mrr25']-analogue['mrr25']:.8f}; top1 improves by
{100*(soft['top1']-analogue['top1']):.4f} percentage points. These are matched-panel
reference comparisons, not proof of a model being newly trained in 24 hours.

RMSE
-----

No comparable previous RMSE is available, so no before/after RMSE reduction is
established. H2O candidate-pair grouped-CV RMSE is 0.074753. The separate
top1-correctness predictor has external probability RMSE
{report['rmse']['top1_confidence_external_rmse']:.6f} (sqrt Brier). Different
targets and cohorts make subtraction invalid. The confidence predictor is
externally overconfident; its AUC does not establish calibrated probabilities.

Robustness and efficiency
--------------------------

Public known-library retrieval: clean MRR 0.919271; 5-ppm jitter and intensity
noise each 0.915365; dropping weak 25% peaks 0.914974. Worst paired decline is
0.004297 MRR, or 0.4297 percentage points. The same compounds intentionally
exist in the library. This is no novel-structure/production robustness gain.
The actual T4 DreaMS parity fixture retained identical nearest-neighbour
top1 choices for 64 measured references; this is numerical, not identification
accuracy. Model weights remained unchanged.

The new 1,536-configuration screen actually completed on a T4: 216 CPU ranker
fits in {nested['prepare']['cpu_fitting_seconds']:.2f} seconds, followed by
{nested['gpu_evaluation_seconds']:.2f} seconds of CUDA fusion/ranking. Four fusion
families and six ranker settings are distinct; 1,536 configurations do not
mean 1,536 novel techniques. Caches and fits are shared; amortized timing is
not 1,536 standalone pipeline runtimes. The CUDA allocation high-water mark
is {nested['peak_cuda_allocated_bytes']:,} bytes, excluding context/driver memory.

Nested downstream outer MRR: {nested['nested_outer_baseline']['mrr25']:.8f} to
{nested['nested_outer_selected']['mrr25']:.8f}; top1 44.8718% to 49.3590%.
Paired MRR interval [-0.007104, +0.072943] includes zero. The exploratory best
row (0.644173 MRR) is selection-biased and must not replace the nested result.
Upstream analogue features remain frozen; a fully independent fresh
confirmation is required. The current NumPy/CUDA formula checks cover RRF;
other fusion families need an independent numeric audit before promotion.

No new production model or official submission has been promoted. Official
submission statuses are COMPLETE, but public/private score fields remain
empty at the API refresh. Colab GPU execution has not yet been verified.
'''
    (ROOT/'docs/PROGRESS_LAST24H_2026-11-17.rst').write_text(text)
    print(json.dumps({'report':str(out/'last24h_progress.json'),'rmse_reduction_proven':False,
        'completed_configurations':nested['configurations_completed'],'new_nested_mrr_delta':nested['absolute_mrr_delta']}))


if __name__=='__main__':main()
