"""Recover immutable v1 checkpoints and already-computed scores, without refitting."""
from pathlib import Path
import argparse,gc,hashlib,json,shutil,sys
import numpy as np
import polars as pl
import torch
from spectrum_transformer import SpectrumFingerprintTransformer
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def metric(v):
    return {'mrr25':float(v.mean()),'top1':float((v==1).mean()),'top5':float((v>=.2).mean()),
        'top25':float((v>=.04).mean()),'molecules':len(v)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();a.out.mkdir(exist_ok=True)
    assert Path('/kaggle/working').exists() or Path('/content').exists()
    selection=json.loads((a.source/'frozen_selection.json').read_text());history=json.loads((a.source/'training_history.json').read_text())
    selected=selection['selected_variant'];assert selected=='dreams', 'Selection must be the original preconfirmation choice'
    summaries={};models={}
    for variant in ['dreams','raw','hybrid']:
        original=a.source/selection['checkpoints'][variant]['file'];expected=selection['checkpoints'][variant]['sha256']
        assert sha(original)==expected
        state=torch.load(original,weights_only=True,map_location='cpu');model=SpectrumFingerprintTransformer(variant)
        model.load_state_dict(state,strict=True)
        assert all(torch.isfinite(t).all().item() for t in state.values())
        models[variant]={'sha256':expected,'parameters':sum(v.numel() for v in model.parameters())}
        shutil.copyfile(original,a.out/original.name);del state,model;gc.collect()
    result=pl.read_csv(a.source/'confirmation_per_identity.csv');assert result.height==128
    rng=np.random.default_rng(20261116);indices=rng.integers(result.height,size=(4000,result.height))
    comparisons={};base=result['dreams_rr'].to_numpy()
    for variant in ['dreams','raw','hybrid']:
        values=result[variant+'_rr'].to_numpy();summaries[variant]=metric(values)
        if variant!='dreams':
            delta=values-base;comparisons[variant]={'absolute_mrr_delta':float(delta.mean()),
                'paired_identity_bootstrap_delta95':np.quantile(delta[indices].mean(1),[.025,.975]).tolist(),
                'secondary_comparison_only':True}
    for name in ['frozen_selection.json','split_manifest.json','preregistered_plan.json','training_history.json','confirmation_per_identity.csv']:
        shutil.copyfile(a.source/name,a.out/name)
    report={'status':'passed_receipt_recovery_only','original_training_run':'develuse/casmi26-physics-spectrum-transformer/1',
        'original_run_status':'ERROR at final pandas-import assertion after training and evaluation',
        'weights_verified_unchanged':models,'architecture_selected_before_confirmation':selected,
        'development_results':selection['development_results'],'confirmation':summaries,'comparisons_to_dreams_control':comparisons,
        'training_repeated':False,'new_model_selection':False,'confirmation_now_observed':True,
        'scope':'New identity-disjoint conditional-catalogue panel, not a leaderboard score; pretrained exposure not established.',
        'robustness_limit':'Original stress summaries were lost at the final assertion. Do not infer missing numerical values; recover separately with frozen-weight inference.',
        'original_frame_path':'Polars/Arrow/NumPy/Torch; source contains no pandas dataframe or conversion calls. A transitive module import tripped a stricter guard.',
        'pandas_imported_in_this_recovery':'pandas' in sys.modules,'production_promoted':False,'colab_tested':False}
    assert not report['pandas_imported_in_this_recovery']
    (a.out/'recovered_transformer_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
