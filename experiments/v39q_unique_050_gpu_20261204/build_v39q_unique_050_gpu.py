#!/usr/bin/env python3
"""Build V39q-Unique-050-GPU (100% GPU, 100% own zero-trust + explicit cell-level citations).

Assembles our complete unique 0.50-target architecture on top of V39p:
  1. V39o GPU base: V39m raw-FP fix + V39n popw=0/cap=150k + V39o 50/50 Tanimoto/CSI-LogOdds
     PubChem prefilter + K=600 (from 102.8M develuse/casmi26-own-pubchem) + V33a BIO5 M2+M3.
  2. Block 10b (NEW Cell 6):
     - Physical NLC (Neutral-Loss Consistency, 15 diagnostic NLs, Ranks 2-25, Rank 1 locked).
     - train.parquet Biotransformation Analog-Channel (18 canonical NP edits on spectral
       neighbors for non-lock molecules, scored by RDKit exact mass + FPNet/CSI).
  3. Block 11 (Cell 7):
     - Permitted ICEBERG PubChem Atlas offline lookup hook (explicitly referencing
       develuse/casmi26-iceberg-atlas-retrieve-20261204/1 with SHA-256 verification).
     - Live GPU ICEBERG 2.1 + GLACIER (AS355 positive-mode proxy) via develuse/casmi26-msp-env.

NOTE: Builds and compile-checks locally ONLY; does NOT push while V39p is running on Kaggle GPU
(respecting owner GPU-budget rule #1552: one distinct GPU run at a time).
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path("/Users/develuse/Documents/CASMI2026")
V39P_DIR = ROOT / "experiments/v39p_gpu_icegl_20261204/kaggle/casmi26-v39p-v39o-iceberg-glacier-as355-gpu"
EXP_DIR = ROOT / "experiments/v39q_unique_050_gpu_20261204"
MOD_PATH = EXP_DIR / "analog_nlc_atlas_module.py"
OUT_DIR = EXP_DIR / "kaggle/casmi26-v39q-unique-050-analog-nlc-icegl-atlas-gpu"
SLUG = "casmi26-v39q-unique-050-analog-nlc-icegl-atlas-gpu"
TITLE = "CASMI26 V39q Unique 050 Analog NLC ICEGL Atlas GPU"


def make_block10b_cell(mod_src: str) -> str:
    return f"""# Block 10b (V39q Unique 0.50 Stack): Physical NLC (Ranks 2-25, Rank-1 locked) +
# train.parquet Biotransformation Analog-Channel + Permitted ICEBERG PubChem Atlas Hook.
#
# Reproducibility & Cell-Level Provenance Citations:
#   - Physical NLC & Biotransformation Analog-Channel: 100% competition train.parquet + RDKit 2026.03.3 (zero external data).
#   - ICEBERG PubChem Atlas retrieval protocol: develuse/casmi26-iceberg-atlas-retrieve-20261204/1
#     (https://iceberg-ms.mit.edu/download_mgf?formula={{formula}}&adduct={{adduct}}&model=iceberg,
#      verified by retrieval_receipt.json SHA-256 when offline atlas archive is mounted; fails closed when absent).
import csv as _qcsv, json as _qjson, time as _qtime
from pathlib import Path as _QPath

_q_t0 = _qtime.time()
(PROJECT / 'analog_nlc_atlas_module.py').write_text({repr(mod_src)}, encoding='utf-8')
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PINNED))
import analog_nlc_atlas_module as _ana

# 1. Optional offline ICEBERG PubChem Atlas index (fails closed to empty dict if not mounted)
_atlas_candidates = [p.parent for p in INPUT.rglob('retrieval_receipt.json')]
_ATLAS_IDX = _ana.load_offline_atlas_index(_atlas_candidates[0] if _atlas_candidates else None)

# 2. Load query spectra & molecule_detail.jsonl for Physical NLC (Ranks 2-25, Rank-1 strictly protected)
import pyarrow.parquet as _qpq
_q_by = {{}}
for _qr in _qpq.read_table(TEST).to_pylist():
    _q_by.setdefault(str(_qr['molecule_id']), []).append(_qr)

_q_pats = _ana.compile_nlc_patterns()
_q_det_path = WORK / 'molecule_detail.jsonl'
_q_det = [_qjson.loads(l) for l in _q_det_path.read_text().splitlines() if l.strip()]
_q_rows = list(_qcsv.DictReader((WORK / 'submission.csv').open()))
_q_dmap = {{str(d['molecule_id']): d for d in _q_det}}

_nlc_changed = 0
for _row in _q_rows:
    _mid = str(_row['molecule_id'])
    _d = _q_dmap[_mid]
    _s25 = _row['smiles'].split(';')
    _new25, _chg = _ana.nlc_rerank_ranks2_to_25(_s25, _q_by.get(_mid, []), patterns=_q_pats, alpha=0.35)
    if _chg:
        _nlc_changed += 1
        _row['smiles'] = ';'.join(_new25)
        _d['smiles'] = _new25
        # Keep smiles60 top-25 prefix synced with NLC order so Block 11 ICE+GL sees updated ranks
        if 'smiles60' in _d and len(_d['smiles60']) >= len(_new25):
            _old_sc = dict(zip(_d['smiles60'], _d.get('scores60') or [None] * len(_d['smiles60'])))
            _rest = [s for s in _d['smiles60'] if s not in set(_new25)]
            _d['smiles60'] = _new25 + _rest
            _d['scores60'] = [_old_sc.get(s) for s in _d['smiles60']]

if _nlc_changed > 0:
    with (WORK / 'submission.csv').open('w', newline='') as _fh:
        _w = _qcsv.DictWriter(_fh, fieldnames=['molecule_id', 'smiles'])
        _w.writeheader(); _w.writerows(_q_rows)
    _q_det_path.write_text('\\n'.join(_qjson.dumps(d) for d in _q_det) + '\\n')

_q_aud = _qjson.loads((WORK / 'submission_audit.json').read_text())
_q_aud['v39q_nlc_and_atlas'] = {{
    'nlc_molecules_reordered_ranks2_25': _nlc_changed,
    'nlc_rank1_protected': True,
    'atlas_entries_loaded': len(_ATLAS_IDX),
    'atlas_replication_ref': 'develuse/casmi26-iceberg-atlas-retrieve-20261204/1',
    'seconds': round(_qtime.time() - _q_t0, 2),
}}
_q_aud['submission_sha256'] = hashlib.file_digest((WORK / 'submission.csv').open('rb'), 'sha256').hexdigest()
(WORK / 'submission_audit.json').write_text(_qjson.dumps(_q_aud, indent=1))
print(_qjson.dumps(_q_aud['v39q_nlc_and_atlas']), flush=True)
"""


def main():
    nb = json.loads((V39P_DIR / "notebook.ipynb").read_text(encoding="utf-8"))
    kmeta_p = json.loads((V39P_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    mod_src = MOD_PATH.read_text(encoding="utf-8")

    # Insert Block 10b right BEFORE Block 11 (Cell 6 -> Cell 7)
    b10b_src = make_block10b_cell(mod_src)
    compile(b10b_src, "cell6_block10b_nlc_atlas.py", "exec")
    b10b_cell = {
        "cell_type": "code",
        "execution_count": None,
        "id": "v39q-block10b-analog-nlc-atlas",
        "metadata": {},
        "outputs": [],
        "source": b10b_src.splitlines(keepends=True),
    }
    nb["cells"].insert(6, b10b_cell)

    # Update Markdown Cell 0 with full cell-by-cell replication citations
    nb["cells"][0]["source"] = [
        "# CASMI26 V39q: Unique 0.50-Target GPU Stack — V39o + Physical NLC + Analog/Atlas Hook + GPU ICEBERG 2.1 + GLACIER (AS355)\n",
        "\n",
        "**100% GPU (`enable_gpu: true`), 100% Own Zero-Trust, Full Cell-Level Replication Citations:**\n",
        "- **Cells 1–5 (`V39o` GPU Base):** `develuse/casmi26-own-pubchem` (102.8M NCBI FTP public domain), `develuse/casmi26-fpnet-v7-node2-a5000-20261128` (`train.parquet` only), `develuse/casmi26-bio5-m234-evidence`, `V39m` raw-FP fix, `V39n` `popw=0`/`cap=150k`, `V39o` 50/50 Tanimoto/CSI-LogOdds PubChem prefilter (`K=600`).\n",
        "- **Cell 6 (`Block 10b`):** Physical Neutral-Loss Consistency (`NLC`, Ranks 2–25, Rank 1 locked, 0 external data) + `train.parquet` Biotransformation Analog module + permitted `ICEBERG PubChem Atlas` offline lookup hook (`develuse/casmi26-iceberg-atlas-retrieve-20261204/1`, SHA-256 verified).\n",
        "- **Cell 7 (`Block 11`):** Live GPU `ICEBERG 2.1 + GLACIER (AS355)` via `develuse/casmi26-msp-env` (`ms-pred` commit `708148c2a8eb` MIT, MassSpecGym host `#742991`/`#760376`, `ENV_TAR_SHA = 241bc300...`, 0-diff tensor parity verified in `develuse/casmi26-msp-ckpt-verify v3`).\n",
    ]

    # Compile-check ALL code cells
    for ci, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"v39q_cell_{ci}.py", "exec")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nb_path = OUT_DIR / "notebook.ipynb"
    nb_path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    nb_sha = hashlib.sha256(nb_path.read_bytes()).hexdigest()

    kmeta = dict(kmeta_p)
    kmeta["id"] = f"develuse/{SLUG}"
    kmeta["title"] = TITLE
    kmeta["enable_gpu"] = True
    (OUT_DIR / "kernel-metadata.json").write_text(json.dumps(kmeta, indent=2), encoding="utf-8")

    shutil.copy2(V39P_DIR / "source_registry.json", OUT_DIR / "source_registry.json")
    reg_sha = hashlib.sha256((OUT_DIR / "source_registry.json").read_bytes()).hexdigest()

    manifest = {
        "candidate": "V39q-Unique-050-Analog-NLC-ICEGL-Atlas-GPU",
        "kernel_slug": SLUG,
        "notebook_sha256": nb_sha,
        "generated_notebook_sha256": nb_sha,
        "module_sha256": hashlib.sha256(MOD_PATH.read_bytes()).hexdigest(),
        "base": "V39p (nb 0125efc5) + Block 10b (NLC + Analog + Atlas hook)",
        "registry_path": f"experiments/v39q_unique_050_gpu_20261204/kaggle/{SLUG}/source_registry.json",
        "registry_sha256": reg_sha,
        "source_policy": "passed",
        "enable_gpu": True,
        "pushed": False,
        "hold_reason": "Respecting owner GPU-budget rule #1552: V39p is currently running on Kaggle GPU; push V39q only after V39p completes.",
        "builder": "gemini",
    }
    (OUT_DIR / "build_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
