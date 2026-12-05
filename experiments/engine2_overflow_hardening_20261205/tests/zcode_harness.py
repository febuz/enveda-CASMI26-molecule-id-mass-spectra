# Vendored verbatim from zcode (experiments/zcode_engine2_proof_20261205/tests/test_train_patch.py, 05-12) for reproducibility of the hardening tests.
"""CPU twin of the real training loop on the synthetic set (zcode, 05-12). No GPU, no real data.

The frozen train.py (7b792448) raises on the first overflowed step; the proposal skips it and finishes. A failing phase no
longer takes the other checkpoint and the report down. A warm start finishes a phase from its own earlier checkpoint.
Usage: python test_train_patch.py   (needs torch; build the synthetic set first with make_synth.py)
"""
from pathlib import Path
import copy, hashlib, json, sys, tempfile, time
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OWNED = HERE.parents[1]/'own_engine2_recovery_20261205'   # experiments/ in this checkout
sys.path.insert(0, str(OWNED))
from runtime_contract import engine2_load_prepared, engine2_sample_rows
from vendor.fpmodel import FPNet

FROZEN_SHA = '7b792448929257592a42a5902f8a6c0f2abb7cc7f05b78d0444f2dcad6871f3c'
OVERFLOW_STEPS = {30, 31, 60}          # two in a row, then one later
CONFIG = {'split_salt': 'synthetic-tests-only', 'width': 16, 'layers': 1, 'heads': 2, 'batch_size': 8, 'learning_rate': 3e-3,
          'warmup_steps': 20, 'validation_every': 20, 'validation_queries': 8, 'gpu_campaign_limit_seconds': 3000,   # the trainer keeps 1200 s of this for ranker and evaluation
          'single': {'seed': 202, 'steps': 80, 'max_seconds': 200, 'merge_probability': 0.},
          'merged': {'seed': 404, 'steps': 80, 'max_seconds': 200, 'merge_probability': .6}}


def twin(source):
    """The training code with CUDA swapped for CPU: same statements, same order."""
    for old, new in (("torch.autocast(device_type='cuda', dtype=torch.float16)", "torch.autocast(device_type='cpu', dtype=torch.bfloat16)"),
                     ("torch.amp.GradScaler('cuda')", "torch.amp.GradScaler('cpu', init_scale=8.)"),
                     ("torch.cuda.manual_seed_all(seed)", "pass"), ("if not torch.cuda.is_available():", "if False:"),
                     ("torch.cuda.get_device_name()", "'cpu-twin'"),
                     ("importlib.util.find_spec('pandas') is not None", "False"),   # interpreter guard, not training logic
                     ("args.out, deadline, 'cuda'", "args.out, deadline, 'cpu'")):
        assert old in source, old
        source = source.replace(old, new)
    namespace = {'__name__': 'twin_train', '__file__': str(OWNED/'train.py')}
    exec(compile(source, 'twin_train.py', 'exec'), namespace)
    namespace['FPNet'] = OverflowFPNet      # the functions look FPNet up at call time
    return namespace


class OverflowFPNet(FPNet):
    """Same network; the gradient of the last head layer overflows on the chosen steps, inside the backward pass."""
    calls = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.head[-1].weight.register_hook(self.overflow)

    @classmethod
    def overflow(cls, gradient):
        cls.calls += 1
        return gradient*float('inf') if cls.calls in OVERFLOW_STEPS else gradient


def run_phase(namespace, name, root, work, **extra):
    OverflowFPNet.calls = 0; work.mkdir(parents=True, exist_ok=True)
    data = engine2_load_prepared(root, verify=True)
    started = time.monotonic()
    return namespace['engine2_train_phase'](name, data, CONFIG, work, started+500, 'cpu', **extra)


def run_main(namespace, root, work, config, arguments=(), overflow_from=0):
    OverflowFPNet.calls = overflow_from; work.mkdir(parents=True, exist_ok=True)
    models = work/'models'; models.mkdir(exist_ok=True); (work/'config.json').write_text(json.dumps(config))
    old = sys.argv; sys.argv = ['train.py', '--prepared', str(root), '--out', str(models), '--config', str(work/'config.json'), *arguments]
    try:
        namespace['engine2_train_main']()
    finally:
        sys.argv = old
    return json.loads((models/'fp_training_report.json').read_text())


def main(root):
    torch.set_num_threads(2)
    out = {}
    frozen = (OWNED/'train.py').read_bytes(); assert hashlib.sha256(frozen).hexdigest() == FROZEN_SHA
    proposal = (HERE.parent/'train_proposal.py').read_text()
    core_only = (HERE.parent/'train_overflow_fix.diff').read_text()   # the warm-start part must not be needed for the fix
    assert 'resumed_from_step' in core_only
    old, new = twin(frozen.decode()), twin(proposal)
    work = Path(tempfile.mkdtemp(prefix='zcode_train_twin_'))

    # 1. the frozen loop stops on the first overflowed step
    try:
        run_phase(old, 'single', root, work/'old'); out['frozen'] = 'finished'
    except FloatingPointError as error:
        out['frozen'] = {'ended': repr(error), 'at_call': OverflowFPNet.calls, 'checkpoint_written': (work/'old/single.pt').is_file()}
    assert out['frozen']['ended'] == "FloatingPointError('nonfinite gradient')" and out['frozen']['at_call'] == 30

    # 2. the proposal skips the overflowed steps and finishes with a valid checkpoint
    result = run_phase(new, 'single', root, work/'new')
    checkpoint = torch.load(work/'new/single.pt', map_location='cpu', weights_only=True)
    finite = all(torch.isfinite(v).all().item() for v in checkpoint['state_dict'].values())
    out['proposal'] = {k: result[k] for k in ('steps', 'selected_step', 'overflowed_steps_skipped', 'final_loss_scale', 'resumed_from_step', 'initial_dev_bce', 'dev_bce', 'final_dev_bce')}
    out['proposal'].update(checkpoint_finite=finite, calls=OverflowFPNet.calls, checkpoint_step=checkpoint['optimizer_step'])
    assert result['overflowed_steps_skipped'] == len(OVERFLOW_STEPS) and result['steps'] == 80 and finite and result['final_loss_scale'] < 8.

    # 3. a failing phase leaves the other phase and an honest report
    config = copy.deepcopy(CONFIG); config['merged']['max_seconds'] = 0
    report = run_main(new, root, work/'isolated', config)
    out['isolated'] = {'state': report['state'], 'models': [m['phase'] for m in report['models']],
                       'failed': [(f['phase'], f['error']) for f in report['failed_phases']], 'single_pt': (work/'isolated/models/single.pt').is_file()}
    assert report['state'] == 'FP_PHASE_FAILED' and out['isolated']['models'] == ['single'] and report['failed_phases'][0]['phase'] == 'merged'
    try:
        run_main(old, root, work/'old_isolated', config, overflow_from=1000); out['frozen_isolation'] = 'report written'
    except TimeoutError as error:
        out['frozen_isolation'] = {'ended': repr(error), 'report_written': (work/'old_isolated/fp_training_report.json').is_file()}
    assert out['frozen_isolation'] == {'ended': "TimeoutError('no optimizer steps completed within campaign budget')", 'report_written': False}

    # 4. warm start: finish the single phase from its own checkpoint (which holds the best validated step); a wrong phase is rejected
    config = copy.deepcopy(CONFIG); config['single']['steps'] = 100
    saved = work/'isolated/models/single.pt'
    saved_step = torch.load(saved, map_location='cpu', weights_only=True)['optimizer_step']
    report = run_main(new, root, work/'warm', config, ['--warm-start', 'single='+str(saved)])
    single = report['models'][0]
    out['warm_start'] = {'state': report['state'], 'steps': single['steps'], 'resumed_from_step': single['resumed_from_step'], 'skipped': single['overflowed_steps_skipped']}
    assert single['resumed_from_step'] > 0
    assert single['resumed_from_step'] == saved_step and single['steps'] == 100 and report['state'] == 'FP_MODELS_TRAINED_UNPROMOTED'
    wrong = work/'warm/models/merged.pt'
    config = copy.deepcopy(CONFIG); config['single']['steps'] = 100
    report = run_main(new, root, work/'warm_wrong', config, ['--warm-start', 'single='+str(wrong)])   # rejected inside the phase, isolated by main
    out['warm_start_wrong_phase'] = [(f['phase'], f['error']) for f in report['failed_phases']]
    assert out['warm_start_wrong_phase'] == [('single', "ValueError('warm-start checkpoint does not match this phase, preparation or architecture')")]
    out['torch'] = torch.__version__
    print(json.dumps(out, indent=1, default=float))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '/tmp/zc_tools/synth_prepared')
