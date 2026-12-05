"""Compare only small GPU reports locally; no model/data experiments here."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root/'reports/fragment_gpu_proof_20261203'
colab = json.loads((out/'colab_result.json').read_text())
matches = list((out/'gpu').rglob('result.json')) if (out/'gpu').exists() else []
if not matches:
    status = json.loads((out/'gpu_status.json').read_text())
    receipt = {'status':'PENDING_KAGGLE_GPU_RESULT','kaggle_status':status,
               'colab_decision':colab['status'],'independent_quality_confirmation':False,
               'official_submission_allowed':False}
else:
    assert len(matches) == 1
    kaggle = json.loads(matches[0].read_text())
    assert colab['source_sha256'] == kaggle['source_sha256']
    assert colab['input_sha256'] == kaggle['input_sha256']
    assert colab['groups'] == kaggle['groups'] == 600
    assert colab['canonical_identities'] == kaggle['canonical_identities'] == 300
    assert not kaggle['fresh_confirmation_opened'] and not kaggle['official_submission']
    assert not kaggle['pandas_imported']
    delta = max(abs(colab['results'][c][a][metric]-kaggle['results'][c][a][metric])
                for c in ('class2','class3') for a in ('learned','shuffled')
                for metric in ('base_mrr25','candidate_mrr25','delta'))
    assert colab['parity_vectors'].keys() == kaggle['parity_vectors'].keys()
    errors = []
    for key, values in colab['parity_vectors'].items():
        other = kaggle['parity_vectors'][key]
        assert len(values) == len(other)
        errors.extend(abs(a-b) for a,b in zip(values,other))
    max_error = max(errors,default=0.)
    feature_exact = colab['feature_sha256'] == kaggle['feature_sha256']
    passed = feature_exact and delta < 1e-8 and max_error < 1e-5
    receipt = {'status':'SCOPED_PLATFORM_PARITY_PASS' if passed else 'PLATFORM_PARITY_FAIL',
               'worker_sha256':colab['source_sha256'],'input_hashes_equal':True,
               'feature_sha256_equal':feature_exact,'class_arm_summary_max_abs_difference':delta,
               'sampled_model_outputs_max_abs_difference':max_error,
               'sampled_model_output_groups':len(colab['parity_vectors']),
               'full_ranked_list_equality_verified':False,
               'colab_decision':colab['status'],'kaggle_decision':kaggle['status'],
               'independent_quality_confirmation':False,'official_submission_allowed':False,
               'kaggle_report_sha256':hashlib.sha256(matches[0].read_bytes()).hexdigest()}
(out/'platform_comparison.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
