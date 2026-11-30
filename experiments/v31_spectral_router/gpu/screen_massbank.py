"""FRESHDEV fixed-pool screen of GPU FPNet ensemble with an external-data checkpoint."""
import os
import s1_dump_eval as S
import inspect
import json
from pathlib import Path
import r3_e5_retrain as R

extra = Path("/home/knight2/casmi26/runs/fpnet_v7ext_mb/out")
original = Path("/home/knight2/casmi26/runs/fpnet_v7/out")
for key in ("arch", "adducts", "meta_dim", "morgan"):
    if json.loads((extra / "fpnet_config.json").read_text()).get(key) != json.loads(
        (original / "fpnet_config.json").read_text()
    ).get(key):
        raise ValueError("Checkpoint configuration mismatch for " + key)
base_ex = set(json.loads((original / "fpnet_excluded_identities.json").read_text()))
extra_ex = set(json.loads((extra / "fpnet_excluded_identities.json").read_text()))
assert base_ex <= extra_ex, "Extra model has weaker identity exclusions"
source = inspect.getsource(R.s1d_v7)
source = source.replace("def s1d_v7(", "def ensemble(")
source = source.replace(
    "model.eval(); out = []", "model=model.to('cuda'); model.eval(); out = []"
)
source = source.replace(
    "torch.from_numpy(x[s:e])", 'torch.from_numpy(x[s:e]).to("cuda")'
)
source = source.replace(".float()).numpy()", ".float()).cpu().numpy()")
needle = "pt, pmlp = run(mt), run(mm); log(stage='fp_inference', spectra=n)"
addition = """
    ecfg=json.loads((EXTRA/'fpnet_config.json').read_text())
    et=PeakTransformer(int(ecfg['meta_dim']),**ecfg['arch']['tf'])
    et.load_state_dict(torch.load(EXTRA/'fpnet_tf.pt',map_location='cpu',weights_only=True))
    em=MLP(int(ecfg['meta_dim']),**ecfg['arch']['mlp'])
    em.load_state_dict(torch.load(EXTRA/'fpnet_mlp.pt',map_location='cpu',weights_only=True))
    pt=(pt+run(et))*.5
    pmlp=(pmlp+run(em))*.5
    log(stage='gpu_ensemble',spectra=n,checkpoint=str(EXTRA))
"""
assert needle in source
if os.environ.get("V31_GPU_EXTRA", "1") == "1":
    source = source.replace(needle, needle + addition)
namespace = dict(R.__dict__)
namespace["EXTRA"] = extra
exec(compile(source, "gpu_ensemble", "exec"), namespace)
here = Path("/mnt/pmem1/casmi26/runs/v31/code")
base = (here / "refit_a2.py").read_text()
# Pair the checkpoint change against the same A2 weights as V31D.
base = base[: base.index("    half =")]
base = base.replace("from r3_e5_retrain import s1d_v7", "")
base = base.replace("'pop_e1',", "'pop_e1',")  # no panel-schema change
# Keep the rest of the original setup, then score both feature sources before fitting.
pos = base.index("    raw = raw.with_columns")
base = base[:pos] + base[pos:].replace("s1d_v7(raw,", "GPU_ENSEMBLE(raw,", 1)
# The standard program still creates A2 scores from the ensemble features.
base += """
    weights=json.loads(Path('/mnt/pmem1/casmi26/runs/v31/refit/n2_report.json').read_text())['fit_on_all']['weights']
    score=sum(weights[k]*df['z'+k].to_numpy() for k in M)+weights['pop']*df['pop_e1'].to_numpy()
    df=df.with_columns(pl.Series('E5',score))
    df=df.with_columns(pl.Series('result',add_m1(df,'E5',km,weights['m1'])))
    rr=rr_of(df,pl.col('result'))
    rr.write_parquet(a.out/'rr.parquet')
    value=sum(W_COMP[c]*float(rr.filter(pl.col('cls')==c)['rr'].mean()) for c in W_COMP if rr.filter(pl.col('cls')==c).height)
    (a.out/'gpu_screen.json').write_text(json.dumps({'weighted_mrr':value,'checkpoint':str(EXTRA),'sets':'FRESHDEV','scope':'fixed-pool screen, prospective runtime not validated'},indent=2))
    print('GPU_SCREEN',value,flush=True)

if __name__=='__main__':
    main()
"""
# Freeze estimator ordering so the two checkpoint comparisons share the same prior.
prior_source = inspect.getsource(S.estimate_bit_priors)
prior_source = prior_source.replace(
    'df = df.unique(subset=["inchikey14"]).filter(',
    'df = df.unique(subset=["inchikey14"],keep="first",maintain_order=True).sort("inchikey14").filter(',
)
assert "maintain_order=True" in prior_source
prior_namespace = dict(S.__dict__)
exec(compile(prior_source, "stable_bit_prior", "exec"), prior_namespace)
S.estimate_bit_priors = prior_namespace["estimate_bit_priors"]
namespace = dict(namespace)
namespace["GPU_ENSEMBLE"] = namespace["ensemble"]
namespace["__name__"] = "__main__"
exec(compile(base, "gpu_freshdev_screen", "exec"), namespace)
