"""Proposal patches for train.py (issue #56), written by zcode on 05-12. Codex owns train.py; the owned file is not edited here.

Every replacement must match exactly once in the frozen source (1038b61, train.py 7b792448), so each diff is verifiably minimal.
  train_overflow_fix.diff : the necessary fix. Overflows are skipped by the GradScaler, a long run of skips stays fatal,
                            each phase is isolated and the report always says what happened. Plus LR, scale and speed in the log.
  train_warm_start.diff   : optional, on top of the fix. Finish a phase from an own earlier checkpoint of that same phase.
Outputs: train_proposal.py (fix + warm start) and the two diffs.
Usage: python make_train_patch.py
"""
from pathlib import Path
import ast, difflib, hashlib, sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT/'experiments/own_engine2_recovery_20261205/train.py'
SRC_SHA = '7b792448929257592a42a5902f8a6c0f2abb7cc7f05b78d0444f2dcad6871f3c'

# ---- part 1: the necessary fix
CORE = [
    ("    recipe = config[name]; seed = int(recipe['seed'])\n",
     "    recipe = config[name]; seed = int(recipe['seed'])\n    resumed_step = 0\n"),
    ("from vendor.fpmodel import FPNet\n",
     "from vendor.fpmodel import FPNet\n\nMAX_CONSECUTIVE_SKIPS = 25   # fp16 steps skipped by the GradScaler before a phase is declared broken\n"),
    ("    best = float('inf'); selected_step = 0; steps = 0; started = time.monotonic()\n",
     "    best = float('inf'); selected_step = 0; steps = 0; started = time.monotonic()\n"
     "    skipped = 0; consecutive_skips = 0; last_log = started\n"),
    ("        scaler.scale(loss).backward(); scaler.unscale_(optimizer)\n"
     "        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)\n"
     "        if not torch.isfinite(norm):\n"
     "            raise FloatingPointError('nonfinite gradient')\n"
     "        scaler.step(optimizer); scaler.update(); steps += 1\n"
     "        if steps % 100 == 0:\n"
     "            print(json.dumps({'phase': name, 'step': steps, 'loss': float(loss),\n"
     "                              'seconds': time.monotonic()-started}), flush=True)\n",
     "        scaler.scale(loss).backward(); scaler.unscale_(optimizer)\n"
     "        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)\n"
     "        if not torch.isfinite(norm):\n"
     "            # Normal in fp16: the backward pass overflowed at the current loss scale. scaler.step skips this\n"
     "            # step and scaler.update halves the scale. Only a run of skipped steps is fatal. (The first campaign\n"
     "            # of 05-12 stopped on the old raise at step ~19,100, one growth interval after the scale reached 2**25.)\n"
     "            skipped += 1; consecutive_skips += 1\n"
     "            if consecutive_skips >= MAX_CONSECUTIVE_SKIPS:\n"
     "                raise FloatingPointError('nonfinite gradient in %d consecutive steps' % consecutive_skips)\n"
     "        else:\n"
     "            consecutive_skips = 0\n"
     "        scaler.step(optimizer); scaler.update(); steps += 1\n"
     "        if steps % 100 == 0:\n"
     "            now = time.monotonic()\n"
     "            print(json.dumps({'phase': name, 'step': steps, 'loss': float(loss), 'lr': optimizer.param_groups[0]['lr'],\n"
     "                              'skipped': skipped, 'loss_scale': scaler.get_scale(),\n"
     "                              'seconds_per_100_steps': round(now-last_log, 1)}), flush=True)\n"
     "            last_log = now\n"),
    ("              'initial_dev_bce': initial, 'final_dev_bce': final,\n",
     "              'initial_dev_bce': initial, 'final_dev_bce': final,\n"
     "              'overflowed_steps_skipped': skipped, 'final_loss_scale': scaler.get_scale(), 'resumed_from_step': resumed_step,\n"),
    ("    results = []\n"
     "    for phase in ('single', 'merged'):\n"
     "        results.append(engine2_train_phase(phase, data, cfg, args.out, deadline, 'cuda'))\n",
     "    results = []; failed = []\n"
     "    for phase in ('single', 'merged'):\n"
     "        try:\n"
     "            results.append(engine2_train_phase(phase, data, cfg, args.out, deadline, 'cuda'))\n"
     "        except Exception as error:   # one failed phase must not take the other checkpoint and the report down\n"
     "            failed.append({'phase': phase, 'error': repr(error)[:300], 'seconds': time.monotonic()-started})\n"
     "            print(json.dumps({'phase': phase, 'artifact_state': 'PHASE_FAILED', **failed[-1]}), flush=True)\n"),
    ("    report = {'state': 'FP_MODELS_TRAINED_UNPROMOTED', 'models': results,\n",
     "    report = {'state': 'FP_MODELS_TRAINED_UNPROMOTED' if not failed else 'FP_PHASE_FAILED', 'models': results,\n"
     "              'failed_phases': failed,\n"),
]

# ---- part 2: optional warm start, applied on top of part 1
WARM = [
    ("def engine2_train_phase(name, data, config, out, deadline, device):\n",
     "def engine2_train_phase(name, data, config, out, deadline, device, resume=None):\n    resume = resume or {}\n"),
    ("    initial = engine2_validate(model, data, validation_rows, recipe['merge_probability'], seed+37, device)\n",
     "    initial = engine2_validate(model, data, validation_rows, recipe['merge_probability'], seed+37, device)\n"
     "    if name in resume:   # finish from an own earlier checkpoint of this phase; it holds no optimizer state\n"
     "        saved = torch.load(resume[name], map_location='cpu', weights_only=True)\n"
     "        if (saved['phase'] != name or saved['fp_bits_sha256'] != own_sha(data['root']/'fp_bits.npy')\n"
     "                or saved['architecture']['nbits'] != data['n_bits']\n"
     "                or any(saved['architecture'][k] != config[c] for k, c in (('d', 'width'), ('layers', 'layers'), ('heads', 'heads')))):\n"
     "            raise ValueError('warm-start checkpoint does not match this phase, preparation or architecture')\n"
     "        model.load_state_dict(saved['state_dict']); resumed_step = int(saved['optimizer_step'])\n"
     "        shutil.copy2(resume[name], out/(name+'.pt'))\n"
     "        print(json.dumps({'phase': name, 'warm_start': str(resume[name]), 'step': resumed_step,\n"
     "                          'dev_bce_of_checkpoint': saved['dev_bce']}), flush=True)\n"),
    ("    best = float('inf'); selected_step = 0; steps = 0; started = time.monotonic()\n",
     "    best = float('inf'); selected_step = 0; steps = resumed_step; started = time.monotonic()\n"),
    ("    parser.add_argument('--config', required=True, type=Path)\n",
     "    parser.add_argument('--config', required=True, type=Path)\n"
     "    parser.add_argument('--warm-start', action='append', default=[], metavar='PHASE=PATH',\n"
     "                        help='finish PHASE from an own earlier checkpoint of that same phase')\n"),
    ("    data = engine2_load_prepared(args.prepared, verify=True)\n",
     "    data = engine2_load_prepared(args.prepared, verify=True)\n"
     "    warm = dict(item.split('=', 1) for item in args.warm_start)\n"),
    ("            results.append(engine2_train_phase(phase, data, cfg, args.out, deadline, 'cuda'))\n",
     "            results.append(engine2_train_phase(phase, data, cfg, args.out, deadline, 'cuda', warm))\n"),
]


def once(text, old, new):
    assert text.count(old) == 1, f'expected exactly one occurrence: {old[:60]!r}'
    return text.replace(old, new)


def apply(text, pairs):
    for old, new in pairs:
        text = once(text, old, new)
    return text


def diff(a, b, n=1):
    return ''.join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), 'a/train.py', 'b/train.py', n=n))


def main():
    original = SRC.read_bytes()
    assert hashlib.sha256(original).hexdigest() == SRC_SHA, 'train.py on this branch is not the frozen source'
    text = original.decode()
    core = apply(text, CORE); ast.parse(core); compile(core, 'train_core', 'exec')
    full = apply(core, WARM); ast.parse(full); compile(full, 'train_proposal.py', 'exec')
    (HERE/'train_overflow_fix.diff').write_text(diff(text, core))
    (HERE/'train_warm_start.diff').write_text(diff(core, full))
    (HERE/'train_proposal.py').write_text(full)
    print('core lines added/removed:', sum(1 for l in diff(text, core).splitlines() if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))),
          '| warm-start lines:', sum(1 for l in diff(core, full).splitlines() if l.startswith(('+', '-')) and not l.startswith(('+++', '---'))))
    print('proposal sha256', hashlib.sha256(full.encode()).hexdigest())


if __name__ == '__main__':
    sys.exit(main())
