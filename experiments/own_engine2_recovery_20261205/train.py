"""One bounded own single/merged FP campaign. No competition submission here."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import random
import shutil
import time
import numpy as np
import torch
import torch.nn.functional as F
from runtime_contract import (engine2_load_prepared, engine2_sample_rows,
                              engine2_row_batch, engine2_fp_rows, FEATURE_NAMES)
from recovered_prepare.common import own_sha, own_write
from vendor.fpmodel import FPNet

MAX_CONSECUTIVE_SKIPS = 25   # fp16 steps skipped by the GradScaler before a phase is declared broken
RUN_STATS = {'forward_overflow_batches': 0, 'validation_fp32_fallbacks': 0, 'last_rmse': float('nan')}   # Claude 05-12 hardening counters


def engine2_validate(model, data, rows, merge_probability, seed, device):
    model.eval(); total = 0.; count = 0; sq = 0.; n_el = 0   # Claude 05-12: also the RMSE of the bit probabilities
    rng = np.random.default_rng(seed)
    with torch.inference_mode():
        for start in range(0, len(rows), 128):
            batch = rows[start:start+128]
            args = engine2_row_batch(data, batch, device, merge_probability, rng)
            target = torch.as_tensor(engine2_fp_rows(data, data['meta']['iid'][batch]), device=device)
            with torch.autocast(device_type='cuda', dtype=torch.float16):
                logits = model(*args)
                loss = F.binary_cross_entropy_with_logits(logits, target)
            if not torch.isfinite(loss):
                # Claude 05-12: fp16 activations can overflow on a single dev batch; judge it in full precision before
                # declaring the model broken (the frozen code raised here on the first such batch).
                with torch.autocast(device_type='cuda', enabled=False):
                    logits = model(*args).float()
                    loss = F.binary_cross_entropy_with_logits(logits, target.float())
                RUN_STATS['validation_fp32_fallbacks'] += 1
                if not torch.isfinite(loss):
                    raise FloatingPointError('nonfinite development loss (also in fp32)')
            total += float(loss)*len(batch); count += len(batch)
            sq += float(((torch.sigmoid(logits.float())-target.float())**2).sum()); n_el += target.numel()
    model.train()
    RUN_STATS['last_rmse'] = (sq/n_el)**.5 if n_el else float('nan')
    return total/count


def engine2_save_checkpoint(path, model, phase, step, loss, config, data):
    temporary = path.with_suffix('.partial')
    obj = {'state_dict': {k: v.detach().cpu() for k, v in model.state_dict().items()},
           'architecture': {'nbits': data['n_bits'], 'd': config['width'],
                            'layers': config['layers'], 'heads': config['heads']},
           'phase': phase, 'optimizer_step': step, 'dev_bce': loss,
           'fp_bits_sha256': own_sha(data['root']/'fp_bits.npy'),
           'canonical_split_salt': config['split_salt'],
           'schema_version': 1, 'source': 'random initialization, own official-train data only'}
    torch.save(obj, temporary); os.replace(temporary, path)


def engine2_train_phase(name, data, config, out, deadline, device, resume=None):
    resume = resume or {}
    recipe = config[name]; seed = int(recipe['seed'])
    RUN_STATS.update(forward_overflow_batches=0, validation_fp32_fallbacks=0)   # per-phase counters
    resumed_step = 0
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    rng = np.random.default_rng(seed)
    model = FPNet(data['n_bits'], d=config['width'], layers=config['layers'], heads=config['heads']).to(device)
    prior = torch.as_tensor(data['bit_prior'], device=device)
    with torch.no_grad():
        model.head[-1].bias.copy_(torch.logit(prior))
    optimizer = torch.optim.AdamW(model.parameters(), lr=config['learning_rate'], weight_decay=.01)
    scaler = torch.amp.GradScaler('cuda')
    validation_rows = engine2_sample_rows(data, 'dev', config['validation_queries'], np.random.default_rng(seed+991))
    assert np.all(data['structure_roles'][data['meta']['iid'][validation_rows]] == 2)
    initial = engine2_validate(model, data, validation_rows, recipe['merge_probability'], seed+37, device)
    # Claude 05-12 (owner: measure RMSE reduction with robustness): a fixed train sample of the same size, evaluated like dev,
    # gives the train/validation gap at every validation step. Selection stays on dev BCE.
    train_eval_rows = engine2_sample_rows(data, 'train', config['validation_queries'], np.random.default_rng(seed+992))
    curve = []; at_best = {}
    if name in resume:   # finish from an own earlier checkpoint of this phase; it holds no optimizer state
        saved = torch.load(resume[name], map_location='cpu', weights_only=True)
        if (saved['phase'] != name or saved['fp_bits_sha256'] != own_sha(data['root']/'fp_bits.npy')
                or saved['architecture']['nbits'] != data['n_bits']
                or any(saved['architecture'][k] != config[c] for k, c in (('d', 'width'), ('layers', 'layers'), ('heads', 'heads')))):
            raise ValueError('warm-start checkpoint does not match this phase, preparation or architecture')
        model.load_state_dict(saved['state_dict']); resumed_step = int(saved['optimizer_step'])
        shutil.copy2(resume[name], out/(name+'.pt'))
        print(json.dumps({'phase': name, 'warm_start': str(resume[name]), 'step': resumed_step,
                          'dev_bce_of_checkpoint': saved['dev_bce']}), flush=True)
    best = float('inf'); selected_step = 0; steps = resumed_step; started = time.monotonic()
    skipped = 0; consecutive_skips = 0; last_log = started
    phase_deadline = min(deadline, started+recipe['max_seconds'])
    checkpoint = out/(name+'.pt')
    while steps < recipe['steps'] and time.monotonic() < phase_deadline-30:
        model.train()
        rows = engine2_sample_rows(data, 'train', config['batch_size'], rng)
        ids = data['meta']['iid'][rows]
        if not np.all(data['structure_roles'][ids] == 0):
            raise ValueError('reserved identity entered FP training')
        inputs = engine2_row_batch(data, rows, device, recipe['merge_probability'], rng)
        target = torch.as_tensor(engine2_fp_rows(data, ids), device=device)
        warm = min(1., (steps+1)/config['warmup_steps'])
        cosine = .5*(1+np.cos(np.pi*min(steps, recipe['steps'])/recipe['steps']))
        optimizer.param_groups[0]['lr'] = config['learning_rate']*warm*cosine
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type='cuda', dtype=torch.float16):
            loss = F.binary_cross_entropy_with_logits(model(*inputs), target)
        if not torch.isfinite(loss):
            # Claude 05-12: a forward overflow on one fp16 batch is not divergence; skip the batch like an overflowed
            # backward. Only a run of MAX_CONSECUTIVE_SKIPS nonfinite steps of either kind is fatal.
            skipped += 1; consecutive_skips += 1; RUN_STATS['forward_overflow_batches'] += 1
            if consecutive_skips >= MAX_CONSECUTIVE_SKIPS:
                raise FloatingPointError('nonfinite FP training loss in %d consecutive steps' % consecutive_skips)
            continue
        scaler.scale(loss).backward(); scaler.unscale_(optimizer)
        norm = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
        if not torch.isfinite(norm):
            # Normal in fp16: the backward pass overflowed at the current loss scale. scaler.step skips this
            # step and scaler.update halves the scale. Only a run of skipped steps is fatal. (The first campaign
            # of 05-12 stopped on the old raise at step ~19,100, one growth interval after the scale reached 2**25.)
            skipped += 1; consecutive_skips += 1
            if consecutive_skips >= MAX_CONSECUTIVE_SKIPS:
                raise FloatingPointError('nonfinite gradient in %d consecutive steps' % consecutive_skips)
        else:
            consecutive_skips = 0
        scaler.step(optimizer); scaler.update(); steps += 1
        if steps % 100 == 0:
            now = time.monotonic()
            print(json.dumps({'phase': name, 'step': steps, 'loss': float(loss), 'lr': optimizer.param_groups[0]['lr'],
                              'skipped': skipped, 'loss_scale': scaler.get_scale(),
                              'seconds_per_100_steps': round(now-last_log, 1)}), flush=True)
            last_log = now
        if steps % config['validation_every'] == 0:
            value = engine2_validate(model, data, validation_rows, recipe['merge_probability'], seed+37, device)
            dev_rmse = RUN_STATS['last_rmse']
            train_value = engine2_validate(model, data, train_eval_rows, recipe['merge_probability'], seed+38, device)
            point = {'step': steps, 'train_bce': train_value, 'dev_bce': value, 'train_rmse': RUN_STATS['last_rmse'], 'dev_rmse': dev_rmse,
                     'gap_pct_bce': (value-train_value)/train_value*100 if train_value else None}
            curve.append(point)
            if value < best:
                best, selected_step = value, steps; at_best = dict(point)
                engine2_save_checkpoint(checkpoint, model, name, steps, value, config, data)
            print(json.dumps({'phase': name, **point, 'best': best}), flush=True)
    if not steps:
        raise TimeoutError('no optimizer steps completed within campaign budget')
    final = engine2_validate(model, data, validation_rows, recipe['merge_probability'], seed+37, device)
    if final < best:
        best, selected_step = final, steps
        engine2_save_checkpoint(checkpoint, model, name, steps, final, config, data)
    if selected_step <= 0 or not checkpoint.is_file():
        raise RuntimeError('no trained checkpoint was selected')
    result = {'phase': name, 'artifact_state': 'TRAINED_UNPROMOTED', 'seed': seed,
              'steps': steps, 'selected_step': selected_step, 'dev_bce': best,
              'initial_dev_bce': initial, 'final_dev_bce': final, 'at_best': at_best, 'curve': curve,
              'overflowed_steps_skipped': skipped, 'forward_overflow_batches': RUN_STATS['forward_overflow_batches'], 'validation_fp32_fallbacks': RUN_STATS['validation_fp32_fallbacks'], 'final_loss_scale': scaler.get_scale(), 'resumed_from_step': resumed_step,
              'checkpoint_sha256': own_sha(checkpoint), 'seconds': time.monotonic()-started,
              'holdout_evaluated': False, 'upstream_checkpoint_loaded': False}
    own_write(out/(name+'_training.json'), result)
    del optimizer, scaler, model
    torch.cuda.empty_cache()
    return result


def engine2_train_main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--warm-start', action='append', default=[], metavar='PHASE=PATH',
                        help='finish PHASE from an own earlier checkpoint of that same phase')
    args = parser.parse_args()
    import importlib.util
    if importlib.util.find_spec('pandas') is not None:
        raise RuntimeError('training interpreter must exclude pandas')
    if not torch.cuda.is_available():
        raise RuntimeError('this campaign requires an actual GPU; no implicit CPU training')
    started = time.monotonic(); cfg = json.loads(args.config.read_text())
    # Reserve 20 minutes inside this campaign for the separately owned ranker/evaluation.
    # gpu_reserve_seconds is the external launcher's quota reservation, not this interval.
    deadline = started+cfg['gpu_campaign_limit_seconds']-1200
    args.out.mkdir(parents=True, exist_ok=True)
    data = engine2_load_prepared(args.prepared, verify=True)
    warm = dict(item.split('=', 1) for item in args.warm_start)
    if cfg['split_salt'] != data['receipt']['split_salt']:
        raise ValueError('configuration and prepared roles differ')
    np.save(args.out/'bit_prior.npy', data['bit_prior'], allow_pickle=False)
    shutil.copy2(args.prepared/'fp_bits.npy', args.out/'fp_bits.npy')
    shutil.copy2(args.config, args.out/'config.json')
    own_write(args.out/'feature_schema.json', {'version': 1, 'features': FEATURE_NAMES,
                                             'fp_bits_sha256': own_sha(args.prepared/'fp_bits.npy')})
    results = []; failed = []
    for phase in ('single', 'merged'):
        try:
            results.append(engine2_train_phase(phase, data, cfg, args.out, deadline, 'cuda', warm))
        except Exception as error:   # one failed phase must not take the other checkpoint and the report down
            failed.append({'phase': phase, 'error': repr(error)[:300], 'seconds': time.monotonic()-started})
            print(json.dumps({'phase': phase, 'artifact_state': 'PHASE_FAILED', **failed[-1]}), flush=True)
    root = Path(__file__).parent
    source_files = [Path(__file__), root/'runtime_contract.py', root/'vendor/fpmodel.py']
    source_files += sorted((root/'recovered_prepare').glob('*.py'))
    report = {'state': 'FP_MODELS_TRAINED_UNPROMOTED' if not failed else 'FP_PHASE_FAILED', 'models': results,
              'failed_phases': failed,
              'seconds': time.monotonic()-started,
              'remaining_campaign_seconds': max(0, cfg['gpu_campaign_limit_seconds']-(time.monotonic()-started)),
              'torch': torch.__version__, 'cuda': torch.version.cuda,
              'gpu': torch.cuda.get_device_name(), 'config_sha256': own_sha(args.config),
              'source_hashes': {str(p.relative_to(root)): own_sha(p) for p in source_files},
              'raw_train_sha256': data['receipt']['raw_train_sha256'],
              'fp_bits_sha256': own_sha(args.prepared/'fp_bits.npy'),
              'bit_prior_sha256': own_sha(args.out/'bit_prior.npy'),
              'role_identity_overlap': 0, 'holdout_evaluated': False,
              'ranker_trained': False, 'official_submission': False,
              'pandas_imported': 'pandas' in __import__('sys').modules}
    own_write(args.out/'fp_training_report.json', report)
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    engine2_train_main()
