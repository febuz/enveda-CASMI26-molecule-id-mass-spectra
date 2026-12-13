"""Assemble the P1 APRIOR proof notebook (zcode, 06-12). Same sealed-source pattern as the engine-2 proof notebook; CPU only.

P1_INPUT is a prepared root (kernel_sources: casmi26-own-fp-prepare-20261204) plus the single-model dataset
(develuse/casmi26-own-fp-single-20261205) for the LLR baseline. Local smoke test: --run-local on the synthetic fixture.
Usage: python build_p1.py | python build_p1.py --run-local <prepared_root> <outdir> [model_dir]
"""
from pathlib import Path
import ast, hashlib, json, os, sys, uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWNED = ROOT/'experiments/own_engine2_recovery_20261205'
SLUG = 'casmi26-p1-aprior-proof'
SEALED = {'runtime_contract.py': 'own_engine2_recovery_20261205/runtime_contract.py',
          'recovered_prepare/common.py': 'own_engine2_recovery_20261205/recovered_prepare/common.py',
          'recovered_prepare/config.json': 'own_engine2_recovery_20261205/recovered_prepare/config.json',
          'recovered_prepare/prepare.py': 'own_engine2_recovery_20261205/recovered_prepare/prepare.py',
          'recovered_prepare/source_binding.json': 'own_engine2_recovery_20261205/recovered_prepare/source_binding.json',
          'vendor/fpmodel.py': 'own_engine2_recovery_20261205/vendor/fpmodel.py',
          'engine2_mass.py': 'zcode_engine2_proof_20261205/engine2_mass.py',
          'engine2_eval.py': 'zcode_engine2_proof_20261205/engine2_eval.py',
          'aprior_eval.py': 'zcode_p1_aprior_20261206/aprior_eval.py'}
KERNEL_SOURCES = ['develuse/casmi26-own-fp-prepare-20261204']
DATASET_SOURCES = ['develuse/casmi26-own-fp-single-20261205']

SEALED_CELL = '''# Gezegelde bron: niet aanpassen. Elke sha256 wordt hier gecontroleerd; wijkt er één af, dan stopt dit notebook.
import sys, os, json, time, hashlib
from pathlib import Path
import numpy as np
FILES = %r
SRC = Path('/tmp/p1_source'); SRC.mkdir(exist_ok=True)
SOURCE_HASHES = {}
for name, (digest, text) in FILES.items():
    assert hashlib.sha256(text.encode()).hexdigest() == digest, 'gezegelde bron gewijzigd: ' + name
    path = SRC/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
    SOURCE_HASHES[name] = digest
sys.path.insert(0, str(SRC))
import subprocess
try:
    import lightgbm
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'lightgbm==4.6.0'], check=True)
    import lightgbm
try:
    import rdkit
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
except (ImportError, AssertionError):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3'], check=True)
import torch
from runtime_contract import engine2_load_prepared, engine2_row_batch, engine2_fp_rows, engine2_candidate_features, ROLE_NAMES
from recovered_prepare.common import ADDUCTS, own_sha
from vendor.fpmodel import FPNet
from engine2_mass import neutral_mass_index
import aprior_eval as AE
from engine2_eval import (find_one, show, build_groups, select_groups, rank_metrics, bootstrap_delta)
INPUT = Path(os.environ.get('P1_INPUT', '/kaggle/input'))
OUTPUT = Path(os.environ.get('P1_OUTPUT', '/kaggle/working'))
print('Gezegelde bron:', len(FILES), 'bestanden, hashes kloppen; torch', torch.__version__, 'lightgbm', lightgbm.__version__)
'''

CELLS = [
    ('markdown', '# P1 bewijs: draagt adduct-propensiteit bij aan de rangschikking binnen zelfde-massa-pools?\n\n'
                 '**De vraag.** Een LightGBM per waargenomen adduct (getraind op onze train-role-identiteiten: structuur → welke adducten de identiteit laat zien) geeft per kandidaat een log-likelihood. Verbetert LLR + die prior de rangschikking tussen kandidaten met (vrijwel) dezelfde massa, boven LLR alleen?\n\n'
                 '**Wat het niet doet.** Geen sloten, geen holdout, geen productietraining, geen inzending. Vooraf vastgelegd in `PREREGISTRATION.md` (repositorium).\n\n'
                 '**Opbouw.** Instellingen → gezegelde bron → rekenfuncties → gegevens → APRIOR trainen (train-role) → dev-groepen → rangschikking met controles → leesregel → wegskrijven.'),
    ('code', '# ==== INSTELLINGEN (hier mag je wijzigen) ====\nimport os\nSEED = 20261205\nMASS_PPM = 10.0\nMASS_MIN_DA = 0.003\nMAX_GROUPS = 3000\nLAM = 0.5          # de lambda van het openbare recept\nMIN_POSITIVES = int(os.environ.get("P1_MIN_POSITIVES", "200"))\nBOOT = 2000\nN_DEBUG = 10\nprint("Instellingen:", SEED, MASS_PPM, MASS_MIN_DA, MAX_GROUPS, LAM, MIN_POSITIVES, BOOT)'),
    ('markdown', '## 0. Bevroren bron\n\nDe functies waarmee de model- en groepsdefinities werken (contract van Codex, massa van productie, de rekenfuncties van het engine-2-bewijs en `aprior_eval.py`) staan in de volgende cel als gezegelde tekst met sha-controle. **Niet aanpassen.**'),
    ('code', None),   # sealed cell
    ('markdown', '## Rekenfuncties (mag je lezen en wijzigen)\n\n`aprior_eval.py`: kenmerken (Morgan-count 1024 + zuur/base-SMARTS + 11 descriptoren), APRIOR-training (LightGBM per adduct op train-role), gebatchte log-likelihoods, en de groeps-/rangschikkingsfuncties uit het engine-2-bewijs.'),
    ('code', r'''# Zoek de invoer en lees de voorbereide data met hashcontrole; laad het single-model voor de LLR-basis.
import json, time
START = time.monotonic()
receipt_path = find_one("preparation_receipt.json", "prepare")
data = engine2_load_prepared(receipt_path.parent, verify=True)
receipt = data["receipt"]
MODEL_DIR = None
for p in INPUT.rglob("single.pt"):
    MODEL_DIR = p.parent
print("Voorbereide data:", receipt_path.parent, "| identiteiten:", f"{receipt['identities']:,}")
print("single.pt:", MODEL_DIR)'''),
    ('code', '# APRIOR trainen op train-role-identiteiten (dev en holdout zitten daar niet in).\nadduct_sets = AE.identity_adduct_sets(data)\nAP_MODELS, AP_TABLE, AP_INFO = AE.train_aprior_models(data, adduct_sets, MIN_POSITIVES)\nshow(AP_TABLE, title="LightGBM per adduct (train-role)")\nprint("Kenmerken:", AP_INFO["feature_dim"], "| niet-parseerbaar:", AP_INFO["unparseable"])'),
    ('code', r'''# Dev-groepen, zelfde definitie en steekproef als het engine-2-bewijs.
groups = build_groups(data)
SELECTED = select_groups(groups, "dev", MAX_GROUPS, SEED)
rows_of = [groups["rows"][g] for g in SELECTED]
print(f"dev-groepen: {int((groups['role'] == 2).sum())} totaal, {len(SELECTED)} meedoend")'''),
    ('code', '# LLR-kansen van het single-model (identieke definities als het engine-2-bewijs: eerste weergave).\nsaved = torch.load(MODEL_DIR/"single.pt", map_location="cpu", weights_only=True)\nassert saved["fp_bits_sha256"] == own_sha(data["root"]/ "fp_bits.npy") and saved["architecture"]["nbits"] == data["n_bits"]\nmodel = FPNet(saved["architecture"]["nbits"], d=saved["architecture"]["d"], layers=saved["architecture"]["layers"], heads=saved["architecture"]["heads"])\nmodel.load_state_dict(saved["state_dict"], strict=True); model.eval()\nflat = np.concatenate([np.asarray(r[:1]) for r in rows_of])\nout = np.empty((len(flat), data["n_bits"]), np.float32)\nwith torch.inference_mode():\n    for start in range(0, len(flat), 32):\n        out[start:start+32] = model(*engine2_row_batch(data, flat[start:start+32], "cpu")).numpy()\nPROBS_S1 = 1/(1+np.exp(-out.astype(np.float64)))\nprint("LLR-kansen:", PROBS_S1.shape)'),
    ('code', '# AP-log-likelihoods voor elke kandidaat die in een dev-venster voorkomt (gebatcht, een keer per model).\nmasses = np.asarray(data["masses"], np.float64); order_m = np.argsort(masses, kind="stable"); sorted_mass = masses[order_m]\nall_cands = set()\nfor g in SELECTED:\n    q = groups["mass"][g]; tol = max(MASS_MIN_DA, MASS_PPM*1e-6*abs(q))\n    all_cands.update(order_m[np.searchsorted(sorted_mass, q-tol, "left"):np.searchsorted(sorted_mass, q+tol, "right")].tolist())\nAP_LL, AP_UNPARSED = AE.batch_loglik(AP_MODELS, data, all_cands, adduct_sets)\nprint(f"kandidaten met kenmerken: {len(AP_LL)} | niet-parseerbaar: {AP_UNPARSED}")'),
    ('code', '# Rangschikking: LLR, LLR+LAM*AP, AP alleen, AP_shuffle en toeval.\ndef rank_score(score_fn):\n    r = np.full(len(SELECTED), np.nan)\n    for j, g in enumerate(SELECTED):\n        q = groups["mass"][g]; tol = max(MASS_MIN_DA, MASS_PPM*1e-6*abs(q))\n        cands = order_m[np.searchsorted(sorted_mass, q-tol, "left"):np.searchsorted(sorted_mass, q+tol, "right")]\n        if not len(cands) or not np.any(cands == groups["iid"][g]):\n            continue\n        p = np.clip(PROBS_S1[j], 1e-5, 1-1e-5)\n        f = engine2_candidate_features(p, p, engine2_fp_rows(data, cands), masses[cands], q, np.asarray(data["bit_prior"], np.float64))\n        base = f[:, 4].astype(np.float64)\n        ap = np.asarray([AP_LL.get(int(c), 0.) for c in cands])\n        score = np.asarray(score_fn(j, base, ap), np.float64)\n        t = int(np.flatnonzero(cands == groups["iid"][g])[0])\n        r[j] = 1 + int((score > score[t]).sum()) + int(((score == score[t]) & (cands < cands[t])).sum())\n    return r\nsh = np.empty(len(SELECTED)); mass_order = np.argsort(groups["mass"][SELECTED], kind="stable")\nsh[mass_order] = np.asarray([AP_LL.get(int(i), 0.) for i in groups["iid"][SELECTED]])[np.roll(mass_order, 1)]\nRANKS = {\n    "LLR": rank_score(lambda j, b, ap: b),\n    "LLR+AP": rank_score(lambda j, b, ap: b + LAM*ap),\n    "AP": rank_score(lambda j, b, ap: ap),\n    "AP_shuffle": rank_score(lambda j, b, ap: np.full(len(ap), sh[j])),\n    "toeval": rank_score(lambda j, b, ap: np.zeros(len(ap))),\n}\ncnt = []\nfor g in SELECTED:\n    q = groups["mass"][g]; tol = max(MASS_MIN_DA, MASS_PPM*1e-6*abs(q))\n    cnt.append(len(order_m[np.searchsorted(sorted_mass, q-tol, "left"):np.searchsorted(sorted_mass, q+tol, "right")]))\nn_cand = np.asarray(cnt)\nprint("kandidaten per groep:", {int(k): int(v) for k, v in zip(*np.unique(n_cand, return_counts=True))})\nshow([{"voorspeller": name, **rank_metrics(RANKS[name], n_cand, 2), "top1>=6": rank_metrics(RANKS[name], n_cand, 6).get("top1")} for name in RANKS], title="Top-1 binnen zelfde-massa-pools (>=2 kandidaten)")'),
    ('code', r'''# De vooraf vastgelegde leesregel.
iid = groups["iid"][SELECTED]
GATE = {"LLR+AP vs LLR": bootstrap_delta(RANKS["LLR+AP"], RANKS["LLR"], n_cand, iid, BOOT, SEED),
        "AP vs AP_shuffle": bootstrap_delta(RANKS["AP"], RANKS["AP_shuffle"], n_cand, iid, BOOT, SEED),
        "AP vs toeval": bootstrap_delta(RANKS["AP"], RANKS["toeval"], n_cand, iid, BOOT, SEED)}
GATE["informatief"] = all(v["lo90"] > 0 for v in GATE.values() if isinstance(v, dict))
for k, v in GATE.items():
    if isinstance(v, dict):
        print(f"{k}: {v['delta_top1']:+.4f} [{v['lo90']:+.4f}, {v['hi90']:+.4f}]")
print("APRIOR-informatief:", GATE["informatief"])'''),
    ('code', '# Wegschrijven.\nimport polars as pl\nOUTPUT.mkdir(parents=True, exist_ok=True)\nframe = pl.DataFrame({"group": SELECTED, "iid": groups["iid"][SELECTED], "n_cand": n_cand,\n                      **{f"rank_{name}": RANKS[name] for name in RANKS}})\nframe.write_parquet(OUTPUT/"per_query.parquet")\nsummary = {"builder": "zcode", "design": "PREREGISTRATION.md", "config": {"seed": SEED, "lam": LAM, "max_groups": MAX_GROUPS, "min_positives": MIN_POSITIVES, "boot": BOOT},\n           "source_hashes": SOURCE_HASHES, "aprior_training": {"table": AP_TABLE, **AP_INFO},\n           "gate": GATE, "ranks": {name: rank_metrics(RANKS[name], n_cand, 2) for name in RANKS},\n           "holdout_evaluated": False, "model_selection": False, "official_submission": False,\n           "pandas_imported": "pandas" in sys.modules, "seconds": round(time.monotonic()-START, 1)}\n(OUTPUT/"aprior_proof_summary.json").write_text(json.dumps(summary, indent=1, default=float))\nprint("Klaar in", summary["seconds"], "s ->", OUTPUT/"aprior_proof_summary.json")'),
]


def sealed_files():
    pins_path = None
    for candidate in (ROOT/'reports/team_reintegration_20261205/contract_output/engine2_contract_source_hashes.json',
                      ROOT/'archive/2026-12-05/reports/team_reintegration_20261205/contract_output/engine2_contract_source_hashes.json'):
        if candidate.is_file():
            pins_path = candidate
            break
    pins = json.loads(pins_path.read_text())
    files = {}
    for name, relative in SEALED.items():
        text = (ROOT/'experiments'/relative).read_text()
        digest = hashlib.sha256(text.encode()).hexdigest()
        assert name not in pins or digest == pins[name], f'{name} is not the frozen source'
        files[name] = (digest, text)
    return files


def cells():
    files = sealed_files()
    for kind, text in CELLS:
        if kind == 'code' and text is None:
            yield ('code', SEALED_CELL % files)
        else:
            yield (kind, text)


def notebook():
    body = []
    for kind, text in cells():
        if kind == 'code':
            ast.parse(text)
        cell = {'cell_type': kind, 'id': str(uuid.uuid5(uuid.NAMESPACE_URL, SLUG+str(len(body))))[:8],
                'metadata': {}, 'source': text.splitlines(True)}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        body.append(cell)
    return {'cells': body, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
            'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}


def build():
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
    nb = notebook(); (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    meta = {'id': 'develuse/'+SLUG, 'title': 'CASMI26 P1 Aprior Proof 20261206', 'code_file': 'notebook.ipynb', 'language': 'python',
            'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
            'dataset_sources': DATASET_SOURCES, 'kernel_sources': KERNEL_SOURCES, 'competition_sources': []}
    (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    manifest = {'builder': 'zcode', 'purpose': 'read-only P1 APRIOR panel proof (PREREGISTRATION.md)',
                'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
                'sealed_sources': {name: d for name, (d, _) in sealed_files().items()},
                'inputs': {'kernel_sources': KERNEL_SOURCES, 'dataset_sources': DATASET_SOURCES},
                'gpu': False, 'training': False, 'holdout_evaluated': False, 'official_submission': False}
    (out/'build_manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ('notebook_sha256',)} | {'cells': len(nb['cells']), 'folder': str(out)}))


def run_local(root, output, model_dir=None):
    import shutil, tempfile
    root, output = Path(root).resolve(), Path(output).resolve(); output.mkdir(parents=True, exist_ok=True)
    fake = Path(tempfile.mkdtemp(prefix='p1_fake_input_'))/'input'
    shutil.copytree(root, fake/'prepare'/'own_inputs')
    if model_dir:
        shutil.copytree(Path(model_dir).resolve(), fake/'models'/'own_fp_models')
    os.environ['P1_INPUT'] = str(fake); os.environ['P1_OUTPUT'] = str(output)
    os.environ['ENGINE2_INPUT'] = str(fake)   # engine2_eval reads its own env names
    os.environ.setdefault('P1_MIN_POSITIVES', '20')      # the synthetic fixture is small
    namespace = {'__name__': '__notebook__'}
    for kind, text in cells():
        if kind == 'code':
            exec(compile(text, '<cell>', 'exec'), namespace)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--run-local':
        run_local(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
    else:
        build()
