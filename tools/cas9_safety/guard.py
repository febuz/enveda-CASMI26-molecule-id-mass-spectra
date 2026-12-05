"""Fail-closed CPU entry point for the one independently checked CAS9 asset.

No model/data experiment runs on import. Historical scripts are quarantined;
new production callers must use this interface and obtain a fresh report when
any bound model, overlay, preprocessing or PyTorch version changes.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

CHECKPOINT = '7687da0f51c2cd626eb05359fda1892eb70d3ca6f3884ab793505ce92a7ceddb'
OVERLAY = '30cc40ff164a2921aaffa84f7beb361d9979d31dbf731ce3abacd73bb50e8bf5'
PAYLOAD = 'f1cbe7ff98833071b4275b15dd560b6421f0c7b99ac3e7966b1940f673923aff'
REFERENCE = 'e8a06f42ef0294ab3b8cde3ccf853d5d53fb4096c9177dd9a38363701a74c1d8'
REPORT_PATH = 'archive/2026-12-05/reports/submission_review_20261201/v28b_parity_v3_exact_ep8.json'


def require_parity(report, checkpoint_sha, overlay_sha, torch_version):
    """Validate the immutable fixture contract before loading any model."""
    if report.get('status') != 'passed' or report.get('mha_fastpath') is not False:
        raise ValueError('CAS9 numerical parity absent or unsafe MHA mode')
    for key, actual, expected in (
        ('checkpoint_sha256', checkpoint_sha, CHECKPOINT),
        ('overlay_sha256', overlay_sha, OVERLAY),
        ('reference_sha256', report.get('reference_sha256'), REFERENCE),
    ):
        if actual != expected or report.get(key) != expected:
            raise ValueError('Unverified CAS9 ' + key)
    ref = report['reference_platform']
    if (ref['checkpoint_sha256'], ref['overlay_sha256'], ref['payload_sha256']) != (CHECKPOINT, OVERLAY, PAYLOAD):
        raise ValueError('Reference model/input mismatch')
    if report['input_manifest']['payload_sha256'] != PAYLOAD:
        raise ValueError('Input fixture mismatch')
    if torch_version != report['cpu_platform']['torch']:
        raise ValueError('PyTorch version needs a new independent CPU parity report')
    details = report['details']
    if len(details) != report['queries'] or report['queries'] != 40:
        raise ValueError('Incomplete parity fixture')
    if len({d['qid'] for d in details}) != len(details):
        raise ValueError('Duplicate fixture query')
    informative = [d for d in details if d['informative']]
    if len(informative) != report['informative_queries'] or len(informative) != 39:
        raise ValueError('Wrong informative query denominator')
    if not all(d['finite'] and d['top1_equal'] for d in details):
        raise ValueError('Nonfinite output or top1 parity regression')
    if not all(d['spearman'] is not None and .99 <= d['spearman'] <= 1.000000001 for d in informative):
        raise ValueError('Within-query rank parity regression')
    if not all(0 <= d['max_abs_diff'] <= .002 for d in details):
        raise ValueError('Numerical tolerance exceeded')
    if not .99 <= report['median_spearman'] <= 1.000000001:
        raise ValueError('Median Spearman gate failed')
    return True


def score_candidates(asset_dir, spectra, smiles):
    """Return CPU scores only for the exact checked model/code/environment.

    This is numerical compatibility evidence, never a quality/coverage gate.
    Caller must separately prove candidate provenance and identity exclusions.
    """
    import torch
    import rdkit
    import numpy as np
    asset = Path(asset_dir)
    checkpoint = asset/'cas9.pt'
    overlay_path = asset/'cas9_overlay.py'
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    report = json.loads((Path(__file__).resolve().parents[2]/REPORT_PATH).read_text())
    require_parity(report, digest(checkpoint), digest(overlay_path), torch.__version__)
    if rdkit.__version__ != '2026.03.3':
        raise ValueError('RDKit version is outside the checked preprocessing contract')
    # Set at every entry: another module may have re-enabled this global switch.
    torch.backends.mha.set_fastpath_enabled(False)
    spec = importlib.util.spec_from_file_location('_checked_cas9_overlay', overlay_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    torch.backends.mha.set_fastpath_enabled(False)
    with torch.inference_mode(), torch.autocast('cpu', enabled=False):
        model = module.load(checkpoint, torch.device('cpu'))
        output = module.scores(model, spectra, smiles, torch.device('cpu'))
    if torch.backends.mha.get_fastpath_enabled():
        raise ValueError('MHA fastpath unexpectedly enabled')
    if len(output) != len(smiles) or not np.isfinite(output).all():
        raise ValueError('CAS9 returned missing/nonfinite candidate scores')
    return output
