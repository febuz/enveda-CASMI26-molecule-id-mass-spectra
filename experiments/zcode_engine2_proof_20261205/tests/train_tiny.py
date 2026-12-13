"""Train two tiny fingerprint models on the synthetic set with the real training loop (CPU twin of the proposal), for the
proof-notebook test. No real data, no GPU, a few seconds.
Usage: python train_tiny.py <synthetic root> <output folder>   -> <output folder>/models/{single,merged}.pt
Needs torch. About a minute.
"""
from pathlib import Path
import json, sys
import torch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_train_patch as T

TINY = {'split_salt': 'synthetic-tests-only', 'width': 32, 'layers': 2, 'heads': 4, 'batch_size': 32, 'learning_rate': 3e-4,
        'warmup_steps': 200, 'validation_every': 500, 'validation_queries': 32, 'gpu_campaign_limit_seconds': 3000,
        'single': {'seed': 202, 'steps': 8000, 'max_seconds': 1200, 'merge_probability': 0.},
        'merged': {'seed': 404, 'steps': 8000, 'max_seconds': 1200, 'merge_probability': .6}}


def main(root, output):
    torch.set_num_threads(2)
    namespace = T.twin((T.HERE.parent/'train_proposal.py').read_text())
    report = T.run_main(namespace, root, Path(output), TINY, overflow_from=10**6)   # no injected overflow here
    print(json.dumps({'state': report['state'], 'models': [(m['phase'], m['steps'], round(m['initial_dev_bce'], 4), round(m['dev_bce'], 4)) for m in report['models']]}))
    return Path(output)/'models'


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
