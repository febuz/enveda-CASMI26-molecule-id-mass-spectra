"""CPU twin tests for the engine-2 overflow hardening (Claude, 05-12; owner: "Zoek uit waarom engine 2 vastliep en voorkom het").

Builds on zcode's harness (experiments/zcode_engine2_proof_20261205/tests/test_train_patch.py: twin(), synthetic set).
Three proposals are compared on the same synthetic data:
  frozen   = train.py 7b792448 (the 05-12 Kaggle crash: raises on the first overflowed backward step)
  zcode    = train_proposal.py (skips overflowed backward steps, isolates phases, always writes the report)
  hardened = train_proposal_hardened.py (zcode + forward-overflow skip + fp32 re-check of a nonfinite dev batch)
Scenarios: G = backward overflow at calls {30, 31, 60} (zcode's case), F = one forward overflow on training batch 25,
V = one dev batch that overflows only in reduced precision, D = 30 consecutive forward overflows (true divergence).
Usage: python test_hardening.py <synthetic prepared dir>   (needs torch; build the set with zcode's make_synth.py)
"""
from pathlib import Path
import importlib.util, json, sys, tempfile, time
import torch

HERE = Path(__file__).resolve().parent
EXP = HERE.parents[1]
spec = importlib.util.spec_from_file_location('zc', HERE/'zcode_harness.py')   # vendored copy of zcode's harness
zc = importlib.util.module_from_spec(spec); spec.loader.exec_module(zc)   # gives twin(), CONFIG, OverflowFPNet, FPNet


def _autocast_cpu():
    try:
        return torch.is_autocast_enabled('cpu')
    except TypeError:
        return torch.is_autocast_cpu_enabled()


class Hooked(zc.FPNet):
    """FPNet with programmable overflows: backward (zcode's hook), training forward, and dev forward in reduced precision."""
    grad_calls = 0; grad_at = set(); train_calls = 0; train_at = set(); val_calls = 0; val_at = set()

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.head[-1].weight.register_hook(self._grad)

    @classmethod
    def _grad(cls, g):
        cls.grad_calls += 1
        return g*float('inf') if cls.grad_calls in cls.grad_at else g

    def forward(self, *a, **k):
        out = super().forward(*a, **k)
        cls = type(self)
        if self.training:
            cls.train_calls += 1
            if cls.train_calls in cls.train_at:
                return out*float('inf')
        elif _autocast_cpu():
            cls.val_calls += 1
            if cls.val_calls in cls.val_at:
                return out*float('inf')
        return out


def reset(grad_at=(), train_at=(), val_at=()):
    Hooked.grad_calls = Hooked.train_calls = Hooked.val_calls = 0
    Hooked.grad_at, Hooked.train_at, Hooked.val_at = set(grad_at), set(train_at), set(val_at)


def namespace(source):
    source = source.replace("torch.autocast(device_type='cuda', enabled=False)", "torch.autocast(device_type='cpu', enabled=False)")
    ns = zc.twin(source); ns['FPNet'] = Hooked; return ns


def run(ns, root, work, name='single'):
    work.mkdir(parents=True, exist_ok=True); data = zc.engine2_load_prepared(root, verify=True)
    try:
        r = ns['engine2_train_phase'](name, data, zc.CONFIG, work, time.monotonic()+500, 'cpu')
        ck = torch.load(work/f'{name}.pt', map_location='cpu', weights_only=True)
        finite = all(torch.isfinite(v).all().item() for v in ck['state_dict'].values())
        return {'ok': True, 'steps': r['steps'], 'skipped': r.get('overflowed_steps_skipped'), 'forward': r.get('forward_overflow_batches'),
                'val_fp32': r.get('validation_fp32_fallbacks'), 'checkpoint_finite': finite, 'final_dev_bce': r.get('final_dev_bce'),
                'curve_points': len(r.get('curve') or []), 'at_best': r.get('at_best')}
    except FloatingPointError as e:
        return {'ok': False, 'error': repr(e)}


def main(root):
    torch.set_num_threads(2)
    src = {'frozen': (HERE/'train_frozen_7b792448.py').read_text(), 'zcode': (HERE/'train_zcode_proposal.py').read_text(),
           'hardened': (zc.OWNED/'train.py').read_text()}   # hardened = the deployed engine-2 train.py
    ns = {k: namespace(v) for k, v in src.items()}
    work = Path(tempfile.mkdtemp(prefix='claude_e2_hardening_')); out = {}
    scen = {'G_backward_overflow': dict(grad_at={30, 31, 60}), 'F_forward_overflow_once': dict(train_at={25}),
            'V_dev_overflow_reduced_precision': dict(val_at={3}), 'D_divergence_30_consecutive': dict(train_at=set(range(10, 40)))}
    for s, kw in scen.items():
        for k in ns:
            reset(**kw); out[f'{s}:{k}'] = run(ns[k], root, work/f'{s}_{k}')
    print(json.dumps(out, indent=1, default=float))
    # expectations
    assert out['G_backward_overflow:frozen'] == {'ok': False, 'error': "FloatingPointError('nonfinite gradient')"}
    for k in ('zcode', 'hardened'):
        assert out[f'G_backward_overflow:{k}']['ok'] and out[f'G_backward_overflow:{k}']['steps'] == 80 and out[f'G_backward_overflow:{k}']['checkpoint_finite']
    assert not out['F_forward_overflow_once:frozen']['ok'] and not out['F_forward_overflow_once:zcode']['ok']
    h = out['F_forward_overflow_once:hardened']; assert h['ok'] and h['steps'] == 80 and h['forward'] == 1 and h['checkpoint_finite'], h
    assert not out['V_dev_overflow_reduced_precision:zcode']['ok']
    h = out['V_dev_overflow_reduced_precision:hardened']; assert h['ok'] and h['val_fp32'] >= 1 and h['checkpoint_finite'], h
    d = out['D_divergence_30_consecutive:hardened']; assert not d['ok'] and 'consecutive' in d['error'], d
    g = out['G_backward_overflow:hardened']; assert g['curve_points'] == 4 and {'train_bce', 'dev_bce', 'train_rmse', 'dev_rmse', 'gap_pct_bce'} <= set(g['at_best']), g
    assert all(0 <= g['at_best'][k] <= 1 for k in ('train_rmse', 'dev_rmse')), g['at_best']
    print('ALL HARDENING TESTS PASSED', torch.__version__)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/zc_tools/synth_prepared')
