"""Actual pinned MIST inference on non-oracle raw-spectrum features, T4 FP32."""
from pathlib import Path
import argparse
import importlib.util
import json
import sys
import time

assert importlib.util.find_spec('pandas') is None
import numpy as np
import torch
from mist.models.scaled_mist import ScaledMIST


def main():
    parser = argparse.ArgumentParser()
    for name in ('features', 'checkpoint', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    a = parser.parse_args();a.out.mkdir(exist_ok=True);started = time.monotonic()
    assert torch.cuda.is_available() and 'T4' in torch.cuda.get_device_name(0)
    torch.set_num_threads(2)
    torch.backends.cuda.matmul.allow_tf32 = False;torch.backends.cudnn.allow_tf32 = False
    arrays = np.load(a.features, allow_pickle=False)
    assert set(arrays.files) == {'form_vec', 'ion_vec', 'intens', 'types', 'num_peaks', 'instruments'}
    n = len(arrays['form_vec']);assert n > 0
    def batch(first, last, device):
        return {key: torch.from_numpy(arrays[key][first:last]).to(device=device,
            dtype=torch.float32 if key in ('form_vec', 'intens') else torch.long) for key in arrays.files}
    checkpoint = torch.load(a.checkpoint, weights_only=False, map_location='cpu')
    model = ScaledMIST(**checkpoint['config']['model'])
    model.load_state_dict(checkpoint['ema_model'], strict=True);model.eval()
    with torch.inference_mode():reference, _ = model(batch(0, min(8, n), 'cpu'))
    model = model.cuda();torch.cuda.reset_peak_memory_stats()
    outputs = []
    with torch.inference_mode():
        for first in range(0, n, 16):
            values, _ = model(batch(first, min(first+16, n), 'cuda:0'))
            outputs.append(values.float().cpu().numpy())
        repeated, _ = model(batch(0, min(8, n), 'cuda:0'))
    torch.cuda.synchronize()
    predictions = np.concatenate(outputs)
    difference = float(np.max(np.abs(predictions[:len(reference)]-reference.numpy())))
    repeat_difference = float(np.max(np.abs(predictions[:len(reference)]-repeated.cpu().numpy())))
    assert predictions.shape == (n, 4096) and np.isfinite(predictions).all()
    assert np.min(predictions) >= 0 and np.max(predictions) <= 1
    assert difference < 1e-4 and repeat_difference < 1e-5
    np.save(a.out/'mist_raw_fingerprint_probabilities.npy', predictions, allow_pickle=False)
    report = {'status': 'passed_raw_input_t4_fp32', 'gpu': torch.cuda.get_device_name(0),
        'input_rows': n, 'fingerprint_shape': list(predictions.shape), 'strict_checkpoint_loading': True,
        'max_cpu_gpu_absolute_error': difference, 'max_repeat_absolute_error': repeat_difference,
        'torch_peak_allocated_bytes': torch.cuda.max_memory_allocated(),
        'seconds': time.monotonic()-started, 'pandas_imported': 'pandas' in sys.modules,
        'true_formula_or_fingerprint_targets_read': False, 'identification_accuracy_measured': False,
        'colab_tested': False}
    del model, checkpoint, outputs, predictions, reference, repeated, values, _
    import gc;gc.collect();torch.cuda.empty_cache()
    report['torch_allocated_after_cleanup_bytes'] = torch.cuda.memory_allocated()
    assert not report['pandas_imported']
    (a.out/'mist_raw_gpu_report.json').write_text(json.dumps(report, indent=2));print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
