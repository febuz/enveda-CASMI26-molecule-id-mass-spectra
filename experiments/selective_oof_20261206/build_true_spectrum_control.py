"""Build a frozen Kaggle CPU notebook for the matched wrong-spectrum control."""
from __future__ import annotations

import hashlib
import json
import subprocess
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE_REF = "zcode/engine2-proof-20261205"
BASE_NOTEBOOK = "experiments/zcode_engine2_proof_20261205/kaggle/casmi26-engine2-proof-dev/notebook.ipynb"
SLUG = "casmi26-engine2-matched-spectrum-control-20261206"
TRAIN_SOURCE = "develuse/casmi26-full-own-fp-training-20261205"
PREP_SOURCE = "develuse/casmi26-own-fp-prepare-20261204"
EXPECTED_SINGLE_SHA = "b584d4a55de58b33b0a24335b0d57ad1a2bdd15204a0844cf1fae68f7a64b266"
EXPECTED_BITS_SHA = "bab56c0e1a38cb6406b6bb6ffe9fefe884b4c651d9184bd54261f28e6a8c7876"
EXPECTED_PRIOR_SHA = "6fc1d0c8754b0241c5850e9d3e2cc96fd52016234c1043506e7a38173d2736af"

CONTROL = r'''# Werkelijke donorpieken; querymetadata en kandidaatpool blijven ongewijzigd.
import hashlib
from pathlib import Path

def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

single_path = MODEL_DIRS['single'] / 'single.pt'
bits_path = data['root'] / 'fp_bits.npy'
prior_path = data['root'] / 'bit_prior.npy'
single_sha, bits_sha, prior_sha = sha256_file(single_path), sha256_file(bits_path), sha256_file(prior_path)
assert single_sha == EXPECTED_SINGLE_SHA, f'onverwacht checkpoint: {single_sha}'
assert bits_sha == EXPECTED_BITS_SHA, f'onverwacht fp_bits: {bits_sha}'
assert prior_sha == EXPECTED_PRIOR_SHA, f'onverwachte bit_prior: {prior_sha}'

meta = data['meta']
eligible = [j for j, g in enumerate(SELECTED)
            if np.isfinite(groups['mass'][g]) and RANKS['prior']['n_cand'][j] >= 2
            and RANKS['prior']['truth_in_pool'][j]]
wrong_data = dict(data)
wrong_data['mz'] = np.asarray(data['mz']).copy()
wrong_data['intensity'] = np.asarray(data['intensity']).copy()
donor_rows, donor_iids = [], []
for j in eligible:
    g = SELECTED[j]
    candidates = np.flatnonzero(
        (groups['adduct'] == groups['adduct'][g])
        & (groups['instrument'] == groups['instrument'][g])
        & (groups['mode'] == groups['mode'][g])
        & (groups['iid'] != groups['iid'][g])
        & np.isfinite(groups['mass']))
    if not len(candidates):
        continue
    donor = min(candidates, key=lambda x: (abs(groups['mass'][x] - groups['mass'][g]), int(groups['iid'][x])))
    dst = int(rows_of[j][0]); src = int(groups['rows'][donor][0])
    wrong_data['mz'][dst] = data['mz'][src]
    wrong_data['intensity'][dst] = data['intensity'][src]
    donor_rows.append((j, int(groups['iid'][g]), int(groups['iid'][donor]),
                       str(ADDUCTS[int(groups['adduct'][g])]), int(groups['instrument'][g]),
                       float(groups['mass'][donor] - groups['mass'][g])))
    donor_iids.append(int(groups['iid'][donor]))

wrong_selected = [SELECTED[j] for j, *_ in donor_rows]
wrong_rows = [rows_of[j] for j, *_ in donor_rows]
logits_wrong = predict(MODELS['single'], wrong_data, wrong_rows, 'first', batch=BATCH, max_views=MAX_VIEWS)
probs_wrong = 1 / (1 + np.exp(-logits_wrong.astype(np.float64)))
wrong_rank = rank_groups(data, groups, np.asarray(wrong_selected), probs_wrong, MASS_PPM, MASS_MIN_DA)
wrong_n = wrong_rank['n_cand']
truth_iids = groups['iid'][np.asarray(wrong_selected)]

def control_summary(name, rank, counts):
    ok = np.isfinite(rank) & (counts >= 2)
    return {'groups': int(ok.sum()), 'top1': float((rank[ok] == 1).mean()) if ok.any() else None,
            'mrr': float((1 / rank[ok]).mean()) if ok.any() else None,
            'chance_top1': float((1 / counts[ok]).mean()) if ok.any() else None}

s1_keep = np.asarray([j for j in eligible if j in {x[0] for x in donor_rows}], dtype=int)
s1_ranks = RANKS['S1']['rank_llr'][s1_keep]
zero_ranks = RANKS['S1_zonder_pieken']['rank_llr'][s1_keep]
wrong_ranks = wrong_rank['rank_llr']
paired_truth_iids = groups['iid'][SELECTED[s1_keep]]
assert np.array_equal(SELECTED[s1_keep], np.asarray(wrong_selected))

report = {
    'design': 'TRUE_SPECTRUM_CONTROL_PREREGISTRATION.md',
    'kernel_source_version': 'develuse/casmi26-full-own-fp-training-20261205/2',
    'checkpoint_sha256': single_sha, 'fp_bits_sha256': bits_sha, 'bit_prior_sha256': prior_sha,
    'query_groups_selected': int(len(SELECTED)), 'candidate_eligible_groups': int(len(eligible)),
    'matched_wrong_spectrum_donors': int(len(donor_rows)),
    'no_same_metadata_donor': int(len(eligible) - len(donor_rows)),
    'controls': {
        'true_spectrum_S1': control_summary('S1', s1_ranks, wrong_n),
        'matched_wrong_spectrum': control_summary('wrong', wrong_ranks, wrong_n),
        'zero_peaks_metadata_only': control_summary('zero', zero_ranks, wrong_n),
    },
    'paired_delta_top1_vs_wrong': bootstrap_delta(s1_ranks, wrong_ranks, wrong_n, paired_truth_iids,
                                                   n_boot=BOOT, seed=SEED),
    'paired_delta_top1_vs_zero': bootstrap_delta(s1_ranks, zero_ranks, wrong_n, paired_truth_iids,
                                                  n_boot=BOOT, seed=SEED),
    'donor_examples': [{'query_iid': q, 'donor_iid': d, 'adduct': ad, 'instrument': ins,
                        'donor_minus_query_neutral_mass_da': dm}
                       for _, q, d, ad, ins, dm in donor_rows[:25]],
    'holdout_evaluated': False, 'model_selection': False, 'official_submission': False,
    'pandas_imported': 'pandas' in sys.modules,
}
control_path = OUTPUT / 'matched_spectrum_control.json'
control_path.write_text(json.dumps(report, indent=2, sort_keys=True))
print(json.dumps(report, indent=2, sort_keys=True))
'''


def git_show(spec: str) -> bytes:
    return subprocess.check_output(["git", "show", spec], cwd=ROOT)


def build() -> Path:
    notebook_raw = git_show(f"{BASE_REF}:{BASE_NOTEBOOK}")
    nb = json.loads(notebook_raw)
    assert len(nb["cells"]) == 24
    assert "EXPECTED_SINGLE_SHA" not in "".join(nb["cells"][13]["source"])
    base_meta = json.loads(git_show(
        f"{BASE_REF}:experiments/zcode_engine2_proof_20261205/kaggle/casmi26-engine2-proof-dev/kernel-metadata.json"
    ))
    base_meta.update({
        "id": f"develuse/{SLUG}",
        "title": "CASMI26 Engine2 Matched Spectrum Control 20261206",
        "kernel_sources": [PREP_SOURCE, TRAIN_SOURCE],
    })
    for cell in nb["cells"]:
        cell["outputs"] = [] if cell["cell_type"] == "code" else cell.get("outputs", [])
        if cell["cell_type"] == "code":
            cell["execution_count"] = None
    config = nb["cells"][1]["source"]
    nb["cells"][1]["source"] = config + [
        f"\nEXPECTED_SINGLE_SHA = {EXPECTED_SINGLE_SHA!r}\n",
        f"EXPECTED_BITS_SHA = {EXPECTED_BITS_SHA!r}\n",
        f"EXPECTED_PRIOR_SHA = {EXPECTED_PRIOR_SHA!r}\n",
    ]
    insert_at = 17  # after baseline ranks exist, before the remaining summaries
    control_cell = {
        "cell_type": "code", "execution_count": None, "outputs": [],
        "metadata": {}, "id": str(uuid.uuid5(uuid.NAMESPACE_URL, SLUG + "/matched-control"))[:8],
        "source": CONTROL.splitlines(True),
    }
    nb["cells"].insert(insert_at, control_cell)
    out = HERE / "kaggle" / SLUG
    out.mkdir(parents=True, exist_ok=True)
    notebook_path = out / "notebook.ipynb"
    notebook_path.write_text(json.dumps(nb, indent=1))
    meta_path = out / "kernel-metadata.json"
    meta_path.write_text(json.dumps(base_meta, indent=2))
    manifest = {
        "base_notebook_sha256": hashlib.sha256(notebook_raw).hexdigest(),
        "notebook_sha256": hashlib.sha256(notebook_path.read_bytes()).hexdigest(),
        "control_cell_sha256": hashlib.sha256(CONTROL.encode()).hexdigest(),
        "kernel_metadata_sha256": hashlib.sha256(meta_path.read_bytes()).hexdigest(),
        "training_kernel_source": TRAIN_SOURCE + "/2",
        "prepared_kernel_source": PREP_SOURCE,
        "checkpoint_sha256": EXPECTED_SINGLE_SHA,
        "fp_bits_sha256": EXPECTED_BITS_SHA,
        "bit_prior_sha256": EXPECTED_PRIOR_SHA,
        "gpu": False, "training": False, "holdout_evaluated": False,
        "model_selection": False, "official_submission": False,
    }
    (out / "build_manifest.json").write_text(json.dumps(manifest, indent=2))
    return notebook_path


if __name__ == "__main__":
    path = build()
    print(path)
