"""CPU FP32 reference fixture from training class definitions, without running training.

This compares exported code with original training definitions. It is not a GPU
autocast/CPU parity pass and does not replace issue #10's full K1 gate.
"""
import argparse
import ast
import hashlib
import json
import math
import sys
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path, default=Path('/mnt/pmem1/casmi26/src'))
    ap.add_argument('--asset', type=Path, default=Path('/mnt/pmem1/casmi26/assets/cas9_30M_ep8_20261129'))
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert not str(args.source).startswith('/Users/'), 'Remote tests only'
    sys.path.insert(0, str(args.source))
    import cas9_overlay as exported
    from pad57_overlay import ResBlock
    source = (args.source/'cas9_pilot.py').read_text()
    definitions = [n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name in {'CAS9Spec', 'CAS9'}]
    assert {n.name for n in definitions} == {'CAS9Spec', 'CAS9'}
    namespace = {'torch': torch, 'nn': nn, 'F': F, 'math': math, 'NBITS_R2': 4096,
                 'MOL_DIM': 6323, 'ResBlock': ResBlock, 'CAS9_CFG': exported.CAS9_CFG['30M']}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), 'original_training_class_definitions', 'exec'), namespace)
    torch.set_num_threads(4)
    torch.backends.mha.set_fastpath_enabled(False)
    torch.manual_seed(20261201)
    checkpoint = args.asset/'cas9.pt'
    checkpoint_sha = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    assert checkpoint_sha == '7687da0f51c2cd626eb05359fda1892eb70d3ca6f3884ab793505ce92a7ceddb'
    state = torch.load(checkpoint, map_location='cpu', weights_only=True)
    ref = namespace['CAS9'](17, exported.CAS9_CFG['30M']).eval()
    model = exported.CAS9(17, exported.CAS9_CFG['30M']).eval()
    ref.load_state_dict(state, strict=True)
    model.load_state_dict(state, strict=True)
    mz = torch.sort(torch.rand(4, 64)*600+20, dim=1).values
    intensity = torch.rand(4, 64)
    intensity[1, 16:] = 0
    intensity[2, 1:] = 0
    meta = torch.zeros(4, 17)
    meta[:, 0] = .7
    meta[:, 1] = 1
    meta[:, 2] = .3
    meta[:, 4] = 1
    precursor = torch.full((4,), 700.)
    molecules = torch.rand(32, 6323)
    with torch.inference_mode():
        outputs = []
        for m in (ref, model):
            zq = m.encode_spec(mz, intensity, meta, precursor)
            zm = m.encode_mol(molecules)
            bi = zm @ zq.T
            jepa = torch.stack([m.predict_jepa(zm, mt[None].expand(len(zm), -1)) @ z for mt, z in zip(meta, zq)], dim=1)
            outputs.append((zq, zm, bi, jepa))
    differences = {name: float(torch.max(torch.abs(a-b))) for name, a, b in zip(('spectrum', 'molecule', 'bi', 'jepa'), *outputs)}
    assert all(torch.isfinite(t).all() for output in outputs for t in output)
    result = {'status': 'passed' if max(differences.values()) <= 1e-6 else 'failed',
              'scope': 'synthetic CPU FP32 original training definitions vs exported definitions',
              'max_abs_differences': differences, 'checkpoint_sha256': checkpoint_sha, 'torch': torch.__version__,
              'mha_fastpath': False, 'gpu_autocast_parity_established': False, 'queries': 4, 'candidates': 32,
              'training_source_sha256': hashlib.sha256(source.encode()).hexdigest(),
              'export_source_sha256': hashlib.sha256(Path(exported.__file__).read_bytes()).hexdigest()}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2), flush=True)
    assert result['status'] == 'passed'


if __name__ == '__main__':
    main()
