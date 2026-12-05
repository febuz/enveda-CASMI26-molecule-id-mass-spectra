"""Freeze one existing execution candidate; no scoring or official submission."""
from pathlib import Path
import json,hashlib,datetime
ROOT=Path(__file__).resolve().parents[2];B=Path(__file__).parent
folder=ROOT/'experiments/taxonomy_strategy_20261124/kaggle/casmi26-v21-catnet-bio3-h2b'
nb=folder/'notebook.ipynb'
plan={'candidate':'V21-CatNet-Bio3-H2b','kernel':'develuse/casmi26-v21-catnet-bio3-h2b','version':4,'notebook':str(nb.relative_to(ROOT)),'notebook_sha256':hashlib.sha256(nb.read_bytes()).hexdigest(),
      'owner_instruction':'continueer en wees de eerste die de volgende submissie plaatst','policy':'Evidence first; prior safeguards not waived',
      'frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
      'confirmation_evidence':'reports/next_release_20261124/V21_release_evidence.json',
      'expires_utc':'2026-11-24T23:45:00+00:00','exploratory_public_score_window':[0.33,0.41],
      'window_scope':'Conservative scenario only, not a calibrated leaderboard forecast',
      'required_primary_reference':'V16','secondary_attribution_reference':'V17','comparison_family_size':3,
      'minimum_weighted_mrr_gain':.02,'minimum_class_delta':-.005,'minimum_perturbed_delta':-.005}
(B/'candidate_freeze.json').write_text(json.dumps(plan,indent=2)+'\n');print(json.dumps(plan,indent=2))
