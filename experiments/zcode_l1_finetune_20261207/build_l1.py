"""Assemble the L1 fine-tune kernel (zcode, 07-12). ONE bounded Kaggle GPU campaign (T4; cuda:0).

Fine-tunes the frozen UltraMS-Unsupervised backbone with contrastive identity-CLIP + 4096-bit fingerprint auxiliary on
the official competition train split, fold-safe (exclusions manifest 0c1b5b28). Selection on dev identities only.
No holdout, no submission, no code publication (rule 13-12). Usage: python build_l1.py
"""
from pathlib import Path
import ast, hashlib, json, uuid

HERE = Path(__file__).resolve().parent
SLUG = 'casmi26-l1-ultrams-finetune-20261207'
EXCLUDED_SHA = '0c1b5b28ef380249'
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'

SEALED_TEMPLATE = '''# Gezegelde bron: niet aanpassen. Loader + exclusiemanifest (sha 0c1b5b28) worden hier gecontroleerd.
import sys, os, json, time, hashlib, subprocess
from pathlib import Path
import numpy as np
FILES = %r
SRC = Path('/tmp/l1_source'); SRC.mkdir(exist_ok=True)
SOURCE_HASHES = {}
for name, (digest, text) in FILES.items():
    assert hashlib.sha256(text.encode()).hexdigest() == digest, 'gezegelde bron gewijzigd: ' + name
    path = SRC/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
    SOURCE_HASHES[name] = digest
sys.path.insert(0, str(SRC))
from ums_load_l1 import ensure_package, load as _load_raw, embed as _embed_raw, clean as _clean, valid as _valid
ensure_package()
try:
    from rdkit import Chem, RDLogger
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3'], check=True)
    from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
RDLogger.DisableLog('rdApp.*')
_TAUT = rdMolStandardize.TautomerEnumerator()
INPUT = Path(os.environ.get('L1_INPUT', '/kaggle/input'))
OUTPUT = Path(os.environ.get('L1_OUTPUT', '/kaggle/working'))
print('Gezegelde bron:', len(FILES), 'bestanden, hashes kloppen')
'''

CELLS = [
    ('markdown', '# L1: UltraMS backbone fine-tune op de officiële competitiedata (één begrensde GPU-campagne)\n\n'
                 '**Doel.** Domeinadaptatie van de bevroren UltraMS-Unsupervised backbone (rev `ecf8d528`, sha `33fee6cd...`, geverifieerd bij load) naar het Enveda-instrumentregime: contrastieve identity-CLIP plus een 4096-bit fingerprint-auxiliary, uitsluitend op de officiële train-split.\n\n'
                 '**Kaders.** Één begrensde campagne (cuda:0, ≤ 20.000 stappen, wall-clock guard 7,5 h, dev-selectie per 2.500 stappen); fold-safe via exclusiemanifest `0c1b5b28`; selectie uitsluitend op dev-identiteiten; geen holdout, geen inzending; code blijft privé (regel 13-12). Vooraf vastgelegd in `PREREGISTRATION_L1.md`.'),
    ('code', "import os\nSEED = 20261205\nBATCH_IDS = 12\nSTEPS = 20000\nprint('Instellingen:', SEED, BATCH_IDS, STEPS)"),
    ('markdown', '## 0. Bevroren bron\n\nDe pinned loader (HF-fetch op revisie `ecf8d528`, fail-closed sha `33fee6cd`) en het exclusiemanifest staan in de gezegelde cel. **Niet aanpassen.**'),
    ('code', None),
    ('code', "# Officiële train-split, fold-safe: identiteiten uit het exclusiemanifest vallen weg.\nimport pyarrow.parquet as pq\nEXCLUDED = set(json.load(open(SRC/'fpnet_excluded_identities.json')))\nprint('exclusiemanifest:', len(EXCLUDED), 'IK14s')\nTRAIN_PATH = next(INPUT.rglob('train.parquet'))\nimport hashlib as _h\ntsha = _h.file_digest(open(TRAIN_PATH, 'rb'), 'sha256').hexdigest()\nprint('train.parquet sha256:', tsha[:16], '(verwacht prefix 9423f90e)')\nassert tsha.startswith('9423f90e'), 'onverwachte train input'\n# identity-replica van numeric_contract.identity (productie): stereo weg, tautomer gecanonicaliseerd, IK14\ndef _ik14(smi):\n    _m = Chem.MolFromSmiles(smi)\n    if _m is None:\n        return None\n    Chem.RemoveStereochemistry(_m)\n    _m = _TAUT.Canonicalize(_m)\n    return (Chem.MolToInchiKey(_m) or '')[:14]\nidentities = {}\noff = 0\nfor b in pq.ParquetFile(TRAIN_PATH).iter_batches(batch_size=65536, columns=['normalized_smiles', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):\n    d = b.to_pydict()\n    for smi, mz, it, pr in zip(d['normalized_smiles'], d['ms2_mzs'], d['ms2_normalized_intensities'], d['precursor_mz']):\n        off += 1\n        if not isinstance(smi, str) or not smi:\n            continue\n        k = _ik14(smi)\n        if not k or k in EXCLUDED:\n            continue\n        rec = identities.setdefault(k, {'smiles': smi, 'views': []})\n        if len(rec['views']) < 24:\n            rec['views'].append((mz, it, float(pr)))\nusable = {k: v for k, v in identities.items() if len(v['views']) >= 2}\nprint('rijen:', f'{off:,}', '| train-safe identiteiten:', f'{len(identities):,}', '| met >=2 weergaven:', f'{len(usable):,}')"),
    ('code', "# Fingerprints (Morgan 4096, radius 2) per identiteit: auxiliary-doel én dev-formuleVoor selectie.\nimport time\nfrom rdkit.Chem import rdFingerprintGenerator\n_GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096)\nt0 = time.monotonic()\nkeys_all = sorted(usable)\nfor i, k in enumerate(keys_all):\n    _m = Chem.MolFromSmiles(usable[k]['smiles'])\n    usable[k]['fp'] = np.asarray(_GEN.GetFingerprintAsNumPy(_m), np.float32) if _m is not None else np.zeros(4096, np.float32)\n    if (i + 1) % 20000 == 0:\n        print('fp', i + 1, 'van', len(keys_all), '|', round(time.monotonic() - t0), 's', flush=True)\nprint('fingerprints klaar in', round(time.monotonic() - t0), 's')"),
    ('code', "# Fold-safe dev-pool: identiteiten met rol 'dev' uit de eigen prepare-output (kernel-bron, metric_key = IK14).\nimport polars as pl\nDEV_IDS = set()\nst_paths = list(INPUT.rglob('structures.parquet'))\nif st_paths:\n    st = pl.read_parquet(st_paths[0], columns=['metric_key', 'role'])\n    DEV_IDS = set(st.filter(pl.col('role') == 'dev')['metric_key'].to_list())\n    print('dev-rollen uit prepare-structures:', len(DEV_IDS))\nif not DEV_IDS:\n    keys_sorted = sorted(usable)\n    DEV_IDS = set(keys_sorted[i] for i in np.random.default_rng(SEED).choice(len(keys_sorted), min(2000, len(keys_sorted)), replace=False))\n    print('TERUGVAL: vaste dev-steekproef (geen structures.parquet gevonden)')\nTRAIN_KEYS = [k for k in sorted(usable) if k not in DEV_IDS]\nDEV_KEYS = sorted(usable.keys() & DEV_IDS)\nprint('train-identiteiten:', f'{len(TRAIN_KEYS):,}', '| dev-identiteiten:', len(DEV_KEYS))"),
    ('code', "# Backbone ophalen op de gepinde revisie (fail-closed sha) en fine-tune-objecten bouwen.\nimport torch\nmodel, BASE_SHA = _load_raw('cuda')\nprint('backbone sha256 (unsup):', BASE_SHA[:16], '...')\ndev = next(model.parameters()).device\nFP_HEAD = torch.nn.Sequential(torch.nn.Linear(model.embedding_dim, 2048), torch.nn.GELU(), torch.nn.Linear(2048, 4096)).to(dev)\nparams = [p for p in model.parameters() if p.requires_grad] + list(FP_HEAD.parameters())\nopt = torch.optim.AdamW(params, lr=1e-5, weight_decay=0.01)\nscaler = torch.amp.GradScaler('cuda')\nprint('getrainde parameters:', f'{sum(p.numel() for p in params):,}', '| device:', dev)"),
    ('code', "TRAIN_T0 = time.monotonic()\nimport math\nTEMP, W_FP, WALL_GUARD, ACC = 0.07, 0.25, 7.5 * 3600, 2\nrng = np.random.default_rng(SEED)\ncol = model.batch_converter()\n\ndef dev_formula_mrr(step):\n    # vaste dev-steekproef (512): rang van de ware identiteit tussen dev-identiteiten met dezelfde molecuulformule\n    from rdkit.Chem import rdMolDescriptors\n    sample = DEV_KEYS[:512]\n    specs = []\n    for k in sample:\n        mz, it, pr = usable[k]['views'][0]\n        specs.append((np.asarray(mz if mz is not None else [], np.float32),\n                      np.asarray(it if it is not None else [], np.float32), pr))\n    with torch.inference_mode():\n        E, ok = _embed_raw(model, specs, batch=64)\n    ok_ids = [k for k, o in zip(sample, ok) if o]\n    E_ok = E[np.asarray([i for i, o in enumerate(ok) if o])]\n    forms = [rdMolDescriptors.CalcMolFormula(Chem.MolFromSmiles(usable[k]['smiles'])) for k in ok_ids]\n    rr = []\n    for i, k in enumerate(ok_ids):\n        same = [j for j, f in enumerate(forms) if f == forms[i]]\n        if len(same) < 2:\n            continue\n        sims = E_ok[same] @ E_ok[i]\n        order = np.argsort(-sims, kind='stable')\n        pos = int(np.flatnonzero(np.asarray(same)[order] == k)[0]) + 1\n        rr.append(1.0 / pos)\n    return float(np.mean(rr)) if rr else float('nan')\n\nbest_mrr = -1.0\nopt.zero_grad(set_to_none=True)\nfor step in range(1, STEPS + 1):\n    if time.monotonic() - TRAIN_T0 > WALL_GUARD:\n        print('wall-clock guard bij stap', step, flush=True)\n        break\n    ids = rng.choice(len(TRAIN_KEYS), size=BATCH_IDS, replace=False)\n    flat, owner = [], []\n    for bi in ids:\n        k = TRAIN_KEYS[bi]\n        v = usable[k]['views']\n        pick = rng.choice(len(v), size=2, replace=False)\n        for w in pick:\n            mz, it, pr = v[int(w)]\n            flat.append((np.asarray(mz if mz is not None else [], np.float32),\n                         np.asarray(it if it is not None else [], np.float32), float(pr)))\n            owner.append(int(bi))\n    keep_idx = [i for i, sp in enumerate(flat) if _valid(*sp)]\n    if len(keep_idx) < 4 or len(set(owner[i] for i in keep_idx)) < 3:\n        continue\n    keep_owner = [owner[i] for i in keep_idx]\n    b = col([dict(zip(('mz', 'intensity'), _clean(flat[i][0], flat[i][1])), precursor_mz=float(flat[i][2])) for i in keep_idx])\n    with torch.autocast('cuda', dtype=torch.float16):\n        z = model(b['peaks'].to(dev), b['attention_mask'].to(dev), b['precursor_mz'].to(dev)).float()\n    z = torch.nn.functional.normalize(z, dim=1)\n    sim = z @ z.T / TEMP\n    eye = torch.eye(len(keep_owner), dtype=torch.bool, device=dev)\n    pos = (torch.as_tensor(keep_owner)[:, None] == torch.as_tensor(keep_owner)[None, :]) & ~eye\n    if pos.sum() == 0:\n        continue\n    loss_clip = -(torch.log_softmax(sim.masked_fill(eye, -1e4), dim=1) * pos.float()).sum(1).mean()\n    fpts = torch.from_numpy(np.stack([usable[TRAIN_KEYS[keep_owner[i]]]['fp'] for i in range(len(keep_owner))])).to(dev)\n    loss_fp = torch.nn.functional.binary_cross_entropy_with_logits(FP_HEAD(z), fpts)\n    loss = loss_clip + W_FP * loss_fp\n    (loss / ACC).backward()\n    if step % ACC == 0:\n        torch.nn.utils.clip_grad_norm_(params, 1.0)\n        scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)\n    if step % 100 == 0:\n        print(json.dumps({'step': step, 'clip': round(float(loss_clip), 4), 'fp': round(float(loss_fp), 4),\n                          's': round(time.monotonic() - TRAIN_T0)}), flush=True)\n    if step % 2500 == 0 or step == STEPS:\n        mrr = dev_formula_mrr(step)\n        print(json.dumps({'step': step, 'dev_formula_mrr': round(mrr, 4) if mrr == mrr else None}), flush=True)\n        if mrr == mrr and mrr > best_mrr:\n            best_mrr = mrr\n            torch.save({'state_dict': {k: v.detach().cpu() for k, v in model.state_dict().items()},\n                        'fp_head': {k: v.detach().cpu() for k, v in FP_HEAD.state_dict().items()},\n                        'base_sha256': BASE_SHA, 'base_revision': 'ecf8d5280f63cf068f8bd938761ab45d860b4e99',\n                        'step': step, 'dev_formula_mrr': mrr, 'seed': SEED},\n                       '/kaggle/working/ultrams_l1.pt')\n            print('checkpoint bewaard bij stap', step, flush=True)\nprint('beste dev formula-MRR:', round(best_mrr, 4))"),
    ('code', "# Rapport wegskrijven (fine-tuned checkpoint: /kaggle/working/ultrams_l1.pt).\nreport = {'builder': 'zcode', 'design': 'PREREGISTRATION_L1.md', 'base_sha256': BASE_SHA[:16],\n          'base_revision': 'ecf8d5280f63cf068f8bd938761ab45d860b4e99', 'steps_planned': STEPS, 'batch_ids': BATCH_IDS,\n          'wall_guard_s': 7.5 * 3600, 'fold_safe': 'fpnet_excluded_identities.json sha256 0c1b5b28...', 'seed': SEED,\n          'best_dev_formula_mrr': round(best_mrr, 4), 'selection': 'dev formula-MRR; dev-identiteiten nooit getraind',\n          'official_submission': False, 'holdout_evaluated': False,\n          'pandas_imported': 'pandas' in __import__('sys').modules}\n(Path('/kaggle/working')/'l1_report.json').write_text(json.dumps(report, indent=1))\nprint(json.dumps(report, indent=1))"),
]


def sealed_files():
    files = {}
    for name in ('ums_load_l1.py', 'fpnet_excluded_identities.json'):
        text = (HERE/name).read_text()
        files[name] = (hashlib.sha256(text.encode()).hexdigest(), text)
    return files


def build():
    files = sealed_files()
    body = []
    for kind, text in CELLS:
        if kind == 'code' and text is None:
            text = SEALED_TEMPLATE % files
        if kind == 'code':
            ast.parse(text)
        cell = {'cell_type': kind, 'id': str(uuid.uuid5(uuid.NAMESPACE_URL, SLUG+str(len(body))))[:8],
                'metadata': {}, 'source': text.splitlines(True)}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        body.append(cell)
    nb = {'cells': body, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
          'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    title_slug = 'casmi26-l1-ultrams-finetune-20261207'
    meta = {'id': 'develuse/'+title_slug, 'title': 'CASMI26 L1 UltraMS Finetune 20261207', 'code_file': 'notebook.ipynb',
            'language': 'python', 'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': True, 'enable_internet': True,
            'dataset_sources': [], 'kernel_sources': [], 'competition_sources': [COMP]}
    (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    manifest = {'builder': 'zcode', 'purpose': 'L1 fine-tune campaign (PREREGISTRATION_L1.md)',
                'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
                'sealed_sources': {name: d for name, (d, _) in files.items()},
                'inputs': {'competition_sources': [COMP]}, 'gpu': True, 'bounded_steps': 20000,
                'wall_guard_s': 7.5 * 3600, 'holdout_evaluated': False, 'official_submission': False}
    (out/'build_manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ('notebook_sha256',)} | {'cells': len(nb['cells']), 'folder': str(out)}))


if __name__ == '__main__':
    build()
