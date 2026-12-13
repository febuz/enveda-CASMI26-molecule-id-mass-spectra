"""Property tests of the pinned FPNet architecture (vendor/fpmodel.py 69f26567). Tiny models; one latency measurement of the full configuration. Usage: python check_model.py"""
import sys, json, time, hashlib
from pathlib import Path
import numpy as np, torch
SRC = Path(__file__).resolve().parents[2]/'own_engine2_recovery_20261205'
assert hashlib.sha256((SRC/'train.py').read_bytes()).hexdigest() == '7b792448929257592a42a5902f8a6c0f2abb7cc7f05b78d0444f2dcad6871f3c', 'not the frozen source'
sys.path.insert(0, str(SRC)); sys.path.insert(0, str(SRC/'vendor'))
from vendor.fpmodel import FPNet, MAX_PEAKS, ADDUCT_LIST
from runtime_contract import engine2_row_batch
torch.set_num_threads(2); torch.manual_seed(0)
out = {}

def row(mz, it, prec=300., ad=0, ins=1, ce=25., mode=1.):
    m = np.zeros(128, np.float32); v = np.zeros(128, np.float32); m[:len(mz)] = mz; v[:len(it)] = it
    ts = [torch.from_numpy(x) for x in (m[None], v[None], v[None] <= 0, np.array([prec], np.float32), np.array([ad]), np.array([ins]), np.array([ce], np.float32), np.array([mode], np.float32))]
    return tuple(ts)

nb = 300
model = FPNet(nb, d=64, layers=4, heads=4, drop=0.).eval()
peaks_m = np.sort(np.random.default_rng(1).uniform(50, 295, 37)); peaks_v = np.sqrt(np.random.default_rng(2).uniform(.01, 1, 37) / 1.)
with torch.inference_mode():
    base = model(*row(peaks_m, peaks_v))[0]
    # P1 padding position: peaks at the end instead of the start
    m = np.zeros(128, np.float32); v = np.zeros(128, np.float32); m[-37:] = peaks_m; v[-37:] = peaks_v
    shifted = model(*row(m, v))[0]
    # P2 an extra padded slot changes nothing (already the case: 91 padded slots) ; P3 peak order
    perm = np.random.default_rng(3).permutation(37)
    reordered = model(*row(peaks_m[perm], peaks_v[perm]))[0]
    # P4 no peaks at all (metadata only)
    empty = model(*row(np.zeros(0), np.zeros(0)))[0]
    # P4b peaks present but intensity 0 everywhere is indistinguishable from padding -> pad flag comes from intensity
    # intensity scaling: model sees sqrt relative intensity; global scaling changes the output (no invariance expected)
    scaled = model(*row(peaks_m, peaks_v*.5))[0]
    # P5 neutral-loss embedding: same peaks with another precursor (100 Da higher) -> different output
    otherprec = model(*row(peaks_m, peaks_v, prec=400.))[0]
    # adduct / instrument / mode embeddings are actually used
    otherad = model(*row(peaks_m, peaks_v, ad=1))[0]; otherins = model(*row(peaks_m, peaks_v, ins=0))[0]
    neg = model(*row(peaks_m, peaks_v, mode=-1.))[0]; otherce = model(*row(peaks_m, peaks_v, ce=60.))[0]
d = lambda a, b: float((a-b).abs().max())
out['padding_position_max_abs_diff'] = d(base, shifted)
out['peak_order_max_abs_diff'] = d(base, reordered)
out['no_peaks_vs_peaks'] = d(base, empty); out['no_peaks_finite'] = bool(torch.isfinite(empty).all())
out['intensity_halved'] = d(base, scaled); out['precursor_plus_100Da'] = d(base, otherprec)
out['adduct_changed'] = d(base, otherad); out['instrument_changed'] = d(base, otherins); out['mode_changed'] = d(base, neg); out['energy_changed'] = d(base, otherce)
# gradient flow in a batch where every row is padded except one
model.train(); x = row(peaks_m, peaks_v)
model.zero_grad(); logits = model(*x); loss = logits.square().mean(); loss.backward()
nograd = [n for n, p in model.named_parameters() if p.grad is None or p.grad.abs().sum() == 0]
out['params_without_gradient'] = nograd

# ---- latency of the full configuration (512/6/8, 6710 bits), CPU fp32, thread counts
full = FPNet(6710, d=512, layers=6, heads=8, drop=.1).eval()
b = 16; mz = np.zeros((b, 128), np.float32); it = np.zeros((b, 128), np.float32)
for i in range(b):
    mz[i, :80] = np.linspace(50, 295, 80); it[i, :80] = np.random.default_rng(i).uniform(.1, 1, 80)
args = [torch.from_numpy(x) for x in (mz, it, it <= 0, np.full(b, 300., np.float32), np.zeros(b, np.int64), np.ones(b, np.int64), np.full(b, 25., np.float32), np.ones(b, np.float32))]
lat = {}
for threads in (2, 4):
    torch.set_num_threads(threads)
    with torch.inference_mode():
        full(*args); t0 = time.perf_counter(); n = 0
        while time.perf_counter() - t0 < 4:
            full(*args); n += b
        lat[f'{threads} threads'] = round((time.perf_counter() - t0) / n, 4)
out['full_model_cpu_seconds_per_spectrum'] = lat
out['full_model_params'] = sum(p.numel() for p in full.parameters())
out['torch'] = torch.__version__
assert out['padding_position_max_abs_diff'] < 1e-5 and out['peak_order_max_abs_diff'] < 1e-5 and out['no_peaks_finite']
assert out['params_without_gradient'] == [] and out['no_peaks_vs_peaks'] > .01
print(json.dumps(out, indent=1))
