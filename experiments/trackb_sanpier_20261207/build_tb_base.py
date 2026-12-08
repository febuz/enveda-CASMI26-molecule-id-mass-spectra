"""Build the Track B base kernel: a verbatim reproduction of kozykappa's public 0.527 notebook (Claude, 7 December 2026).

Owner decision 07-12: the public "sanpier stack" (notebooks built on sanpier/casmi-spectrum-model-v1 plus the public scorer
checkpoints) may be used in 1 of our 2 final submissions, Track B. This builder writes
kaggle/casmi26-tb-base-kozykappa-repro/{notebook.ipynb, kernel-metadata.json, source_registry.json, build_manifest.json}.

Source: kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12, version 36 (Kaggle API 07-12: its current source equals the
pulled file byte for byte), read from pulled/kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12/ (untracked, sha256
cc4a041c...). The notebook is parsed with json only; none of its cells is executed here.

What is identical: all 39 code cells (asserted byte for byte, in order), the notebook metadata, and every input
(23 dataset_sources, kernel source popwenman/casmi26-scorer-train-v80, the competition, the docker image pin, T4, GPU on,
internet off). What changes: the kernel id/title (private), one provenance markdown cell in front, and ONE appended last
code cell that writes /kaggle/working/stage_receipts.json (which late stages left their files, sizes, mtimes, the
audit status fields and the elapsed wall clock). That cell only reads; submission.csv is hashed, never written, and any
error in it is caught so it cannot fail the scoring rerun. Outputs are stripped.

Inputs are attached by slug, so a push attaches each dataset's CURRENT version. The versions kozykappa actually ran are
the datasetVersion / kernelVersion IDs in the notebook metadata (copied verbatim into build_manifest.json; the ID-to-slug
mapping is not established). Current version numbers come from api_versions_20261207.json (Kaggle API, sequential).

Later "ours" build (NOT implemented here; this file is the verbatim reproduction): our own trained scorers need a loader
that takes model.py, features.py and config.json from OUR bundle, because the adduct embedding grows from 11 to 19 rows
and TB-L has width 384. The hook is K9 `_swap_to_ours` (with `_seed_folders`): today it copies the PUBLIC
model.py/features.py/config.json and only final_model.pt from the second scorer into /kaggle/working/ours_bundle, which
Stage 2 (neural_scores.py with BUNDLE=OURS_BUNDLE) and K33 VT (VT_CFG['NEURAL'] third entry, OURS_BUNDLE/final_model.pt,
weight 0.15) then load. An "ours" build would replace that copy with our full bundle and pin its hashes.

Source policy: the registry uses the proposed status owner_exception_sanpier (source_policy_trackb.patch, not applied).
The builder checks the registry against the canonical policy (blob b5a212bc, expected to fail) and against a temporary
patched copy (expected to pass), and records both. Nothing is pushed or submitted.
Usage: python3 build_tb_base.py   (stdlib only; from this git worktree)
"""
from pathlib import Path
import hashlib, importlib.util, json, subprocess, sys, tempfile

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
sys.path.insert(0, str(HERE)); import tb_audit_writer   # noqa: E402 - last cell (guard artefacts), added 07-12 09:30 UTC
SRC_DIR = HERE / 'pulled/kozykappa__casmi26-lb-0-527-6-scorer-fusion-analog-n12'
SRC_NB = SRC_DIR / 'casmi26-lb-0-527-6-scorer-fusion-analog-n12.ipynb'
SRC_SHA = 'cc4a041c7318537685e791dfc1236085f6d72e1c413f74f1146819493bd8acc8'
SRC_REF, SRC_VERSION = 'kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12', 36
SLUG = 'casmi26-tb-base-kozykappa-repro'; LABEL = 'TB-base-kozykappa-repro'
API = HERE / 'api_versions_20261207.json'
PATCH = HERE / 'source_policy_trackb.patch'
POLICY_BASE_BLOB = 'b5a212bcb8dfdd058056bf34f52bd619f770041b'   # origin/main experiments/final_notebook/source_policy.py (61ee989)
COMP = 'competition:enveda-CASMI26-molecule-id-mass-spectra'
EXC = "07-12 owner: the sanpier stack is allowed in 1 of our 2 final submissions (Track B); our own engine is Track A"
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
git = lambda *a: subprocess.check_output(['git', *a], cwd=REPO, text=True)
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']

# ---------------------------------------------------------------------------------------------------------------------
# Per-input knowledge (ANALYSIS_PUBLIC_TOP.md section 2, the decoded notebook code and its licence text, the allowlist).
# weights_pinned: file -> sha256 asserted in the notebook code. weights_unpinned: weight/model files read without a hash.
# ---------------------------------------------------------------------------------------------------------------------
NC_NOTE = 'non-commercial (NC) terms'
K = {
 'samartalwar/casmi-2026-spectral-library-massbankharmonized': dict(
    role='ExtLib K17 Source B: MassBank-harmonized reference spectra (spectra.parquet), relabelled [M+H]+/[M-H]- and matched by precursor m/z; cos >= 0.80 with >= 4 peaks puts the match at rank 1, 0.72-0.80 at rank 2',
    licence_stated='CC BY-NC-SA 4.0 (dataset card); CC-*-ND records excluded (allowlist)', nc=True,
    weights_pinned={}, weights_unpinned=[], data_unpinned=['spectra.parquet (glob, MassBank path preferred)'], deps=[]),
 'sanpier/casmi-spectrum-model-v1': dict(
    role='Neural scorer bundle (public anchor): Stage 2 scores the final 25 and outsiders, 0.5*z(public)+0.5*z(v80); its model.py/features.py/config.json are also used for the v80 weights (K9 _swap_to_ours). Training kit of v80, x1full and bgunshui',
    licence_stated='Apache 2.0 (dataset card; v80 header: "Saner Turhaner\'s public training kit ... Apache-2.0")', nc=False,
    weights_pinned={'final_model.pt': '44436b2daec64373e66f9120dd2389c24fc83dd9430ebeeac18e3cb49dcb9642',
                    'model.py': '2547418857386d1c2513fd1ab6c70961e6a96e73d9d495bbfe3052197e69dc39',
                    'features.py': 'a97ad9b3ab3711517864d56e497e1672cb29bb05683c72b52db9f9b0a17b1455',
                    'config.json': '563fb2a2a81ca48ea094f9ab78c157a48a6e9a5503e85e6ce8f0fb3615c1cc03'},
    weights_unpinned=[], deps=[COMP]),
 'taeyangg4/casmi26-extlib-gnps-full': dict(
    role='ExtLib K17 Source A: GNPS-full rebuild (ext_meta.parquet, ext_mz.npy, ext_in.npy); rows whose source_library contains NIST are dropped (EXTLIB_NIST_CLEAN=True)',
    licence_stated='CC BY-NC-SA 4.0 (dataset card; record-level licence/provenance)', nc=True,
    weights_pinned={}, weights_unpinned=[], data_unpinned=['ext_meta.parquet', 'ext_mz.npy', 'ext_in.npy (glob, shortest path)'], deps=[]),
 'dmitriigluzdov/casmi26-fold-safe-fpnet': dict(
    role='fpnet_fold0.pt: PubChem channel (FROZEN.c26, +0.5*z_fold0); re-read by UNIQ FP (K21), the analog channel (K32) and VT (K33)',
    licence_stated='Other (specified in description): checkpoint under the competition data terms (non-commercial, attribution); scripts Apache 2.0', nc=True,
    weights_pinned={'fpnet_fold0.pt (FROZEN.c26 only)': 'ddf6eaaa8e541a16e3f0357ed30f0346e529054f75d5619aedb6024dcb1bd7f0'},
    weights_unpinned=['fpnet_fold0.pt as re-globbed in K21/K32/K33 (no assert there)'], deps=[COMP]),
 'taeyangg4/casmi26-fr3to25-clean': dict(
    role='FR 3-25 (K19): FRNet fragment re-ranker on ranks 3-25, key -rank + 3*z',
    licence_stated='CC BY-NC-SA 4.0 (dataset card)', nc=True,
    weights_pinned={'fr_model.pt': '4888123625bfff8b56ee631b4048a402c5620ab5e7d403132de39814687443df',
                    'fragfeat.py': '7b54023d89617fafebbd052e500dba30a7825d8e6893e8bf6567fe11ab7f8ecf',
                    'model.py': 'b6276a285903181455df40bfe1215788f31f3ed6466066152efa68d2f21f596d'},
    weights_unpinned=[], deps=[COMP]),
 'dmitriigluzdov/casmi26-natural-product-knowledge-table': dict(
    role='natural_products.parquet: LOTUS literature prior of the PubChem channel (FROZEN.c05/c17-18) and the NP lookups of NPX (K22), NPF (K23) and E180X (K24)',
    licence_stated='Other (specified in description): LOTUS 2026-04-13 CC BY 4.0, NPAtlas CC BY-NC 4.0 (npatlas_* columns), PubChem counts', nc=True,
    weights_pinned={}, weights_unpinned=[], deps=[]),
 'dmitriigluzdov/casmi26-natural-product-panel-benchmark': dict(
    role='panel.parquet (250 labelled train natural products): read by FROZEN.c05/c16 for a displayed summary; no ranking use found',
    licence_stated='Other (specified in description): derived from the competition training file, competition data terms; no spectra', nc=True,
    weights_pinned={}, weights_unpinned=[], deps=[COMP]),
 'dmitriigluzdov/casmi26-pubchem-popularity-prior': dict(
    role='PubChem 105.9 M tier + popularity prior (pc_*.npy, pc_np, pc_src_mask, aligned_public_priors.py) for the PubChem channel; pool_popularity.csv for K13 DocPrior',
    licence_stated='Other (specified in description): PubChem data courtesy of the U.S. NLM (NCBI data-use policy); LOTUS membership CC0; NPAtlas CC BY-NC 4.0', nc=True,
    weights_pinned={'aligned_public_priors.py (code, FROZEN.c26)': '89873c7312c16be2180d44bb9eb3c4e9ce19c821e74ab92bb41666ea0c0f9248'},
    weights_unpinned=[], deps=[]),
 'dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets': dict(
    role='Engines 1 and 2 of the frozen 0.465 pipeline and the PubChem channel. Bundled folders: ahmedberatozer casmi26-v4b-models (casmi package code, 4 LightGBM, generator), -v3-models (FPNet A+B, ranker_*.pkl), -fpnet-full1, -v2-pool, PubChem tier; prvsiyan -fp-models-v2, -ranker-features, COCONUT and ChEBI/LIPID MAPS candidates; megayak simulated ranker rows; sergiomalv ChEBI/LMSD; franciscoangulo (cosmicbe PubChemLite) fingerprints; hengck23 DreaMS candidates; eveliaveldrine rdkit wheels; duplicate ICE/GL copies',
    licence_stated='CC BY-NC-SA 4.0 (dataset card); each folder keeps its source licence (ATTRIBUTION.md); competition- and COCONUT-derived files non-commercial with attribution', nc=True,
    weights_pinned={},
    weights_unpinned=['casmi26-v3-models/fpnet_*.pt (FPNet A+B)', 'casmi26-v3-models/ranker_*.pkl', 'casmi26-fpnet-full1/fpnet_full1.pt',
                      'casmi26-v4b-models fpnet_0.pt and its 4 LightGBM models (loaded by dataset code)', 'prvsiyan fp-models-v2 fp_*.pt',
                      'duplicate ICEBERG/GLACIER copies (shortest-path rglob can pick them)'], deps=[COMP]),
 'jnliang/casmi26-scorer-v10-fwdfrag': dict(
    role='e160 fusion (K36): V10 forward-fragment scorer, 2 checkpoints; weight 0.22 (pos with ICE+GL), 0.48 (neither)',
    licence_stated='CC0: Public Domain (dataset card)', nc=False, weights_pinned={},
    weights_unpinned=['final_v10_fwdfrag.pt', 'best_validation_v10_fwdfrag.pt (first sorted glob hit)'], deps=[COMP]),
 'jnliang/casmi26-scorer-v11-isomercross': dict(
    role='e160 fusion (K36): V11 isomer-cross scorer, 2 checkpoints blended 0.6/0.4; weight 0.08 / 0.14',
    licence_stated='CC0: Public Domain (dataset card)', nc=False, weights_pinned={},
    weights_unpinned=['final_v11_isomercross.pt', 'best_validation_v11_isomercross.pt'], deps=[COMP]),
 'bgunshui/casmi26-scorer-v2-model': dict(
    role='VT (K33) neural scorer, weight 0.125; also the silent fallback of K9 _seed_folders when the v80 output is missing',
    licence_stated='Unknown (dataset card states no licence)', nc=False, weights_pinned={},
    weights_unpinned=['final_model.pt'], deps=['sanpier/casmi-spectrum-model-v1', COMP]),
 'jnliang/casmi26-scorer-v7-crossphys': dict(
    role='e160 fusion (K36): V7-crossphys scorer; weight 0.10 / 0.16',
    licence_stated='CC0: Public Domain (dataset card)', nc=False, weights_pinned={},
    weights_unpinned=['final_crossphys.pt'], deps=[COMP]),
 'jnliang/casmi26-scorer-v7-xinst': dict(
    role='e160 (K36): v7_g_xinst_final/final_model.pt is required (assert) and loaded as the V7 graph-token encoder',
    licence_stated='CC0: Public Domain (dataset card)', nc=False, weights_pinned={},
    weights_unpinned=['v7_g_xinst_final/final_model.pt'], deps=[COMP]),
 'ishankarnick/casmi-scorer-x1full': dict(
    role='VT (K33) neural scorer, weight 0.375 (sanpier architecture retrain)',
    licence_stated='CC BY-NC-SA 4.0 (dataset card)', nc=True, weights_pinned={},
    weights_unpinned=['final_model.pt'], deps=['sanpier/casmi-spectrum-model-v1', COMP]),
 'ishankarnick/casmi26-vt0': dict(
    role='VT (K33): virtual natural-product candidate tier (47.7 M; vt_tfmask/vt_mass/vt_fam .npy)',
    licence_stated='CC BY-NC-SA 4.0 (dataset card); code ishankarnick/casmi26-vt-training-code (MIT, allowlist)', nc=True,
    weights_pinned={}, weights_unpinned=[],
    deps=['dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets', 'dmitriigluzdov/casmi26-pubchem-popularity-prior',
          'dmitriigluzdov/casmi26-natural-product-panel-benchmark']),
 'ishankarnick/casmi26-vtlp': dict(
    role='VT (K33): learned route prior vt_lp_e1.npy, W_LP 0.25',
    licence_stated='CC BY-NC-SA 4.0 (dataset card); code casmi26-vt-training-code (MIT)', nc=True, weights_pinned={},
    weights_unpinned=['vt_lp_e1.npy (learned prior)'], deps=['ishankarnick/casmi26-vt0', COMP]),
 'ishankarnick/casmi26-vtpid': dict(
    role='VT (K33): parent structures of the virtual tier (vt_pid.npy; PS_ADD parent-spectrum term)',
    licence_stated='CC BY-NC-SA 4.0 (dataset card); code export_pid.py (MIT)', nc=True,
    weights_pinned={}, weights_unpinned=[], deps=['ishankarnick/casmi26-vt0']),
 'ahmedberatozer/casmi26-glacier': dict(
    role='GLACIER simulator: FROZEN.c41 (N1 NH4/-H2O proxies) and e160 GL fusion (K36); the dataset runner gl_runner.py is executed',
    licence_stated="Other (specified in description); ms-pred MIT per LICENSE-NOTICE.txt (allowlist); models by the ms-pred authors (Coley group), packaged by Ahmed Berat Ozer", nc=False,
    weights_pinned={'gl_runner.py (code, FROZEN.c41 N1 bench)': '5c4f74313ac54263d05d987c39d012d81ec57c5f35e1095ecd49a5bcb6440fca'},
    weights_unpinned=['ckpt/glacier.pt (no assert in notebook code; shortest-path rglob in e160)'], deps=[]),
 'ahmedberatozer/casmi26-iceberg': dict(
    role='ICEBERG 2.1 simulator: FROZEN.c41 ("covered" adducts) and e160 ICE fusion (K36); the dataset runner fuse.py is executed',
    licence_stated="Other (specified in description); ms-pred MIT per LICENSE-NOTICE.txt (allowlist); models by the ms-pred authors (Coley group), packaged by Ahmed Berat Ozer", nc=False,
    weights_pinned={}, weights_unpinned=['ckpt/gen.pt', 'ckpt/inten.pt (no assert in notebook code; shortest-path rglob in e160)'], deps=[]),
 'jnliang/casmi26-scorer-v9-fwdfrag': dict(
    role='e160 fusion (K36): V9 forward-fragment scorer; weight 0.10 / 0.22',
    licence_stated='CC0: Public Domain (dataset card)', nc=False, weights_pinned={},
    weights_unpinned=['final_v9_fwdfrag.pt'], deps=[COMP]),
 'sanpier/catalogue-experiment-saner': dict(
    role='Attached but not referenced by name anywhere in the code (ANALYSIS section 2 item 5); contents unchecked; a glob could pick up its files',
    licence_stated='Unknown (dataset card states no licence)', nc=False, weights_pinned={}, weights_unpinned=['unknown (contents unchecked)'], deps=[]),
 'metric/rdkit-2026-3-3-wheel': dict(
    role='RDKit 2026.03.3 wheel installed in Stage 0 (FROZEN.c2) and e160',
    licence_stated='Unknown on the dataset card; RDKit itself is BSD (allowlist)', nc=False, weights_pinned={}, weights_unpinned=[], deps=[]),
 'popwenman/casmi26-scorer-train-v80': dict(
    role='Kernel output final_model.pt (+ config_used.json): second neural scorer, 0.5*z in Stage 2 (loaded with the PUBLIC model.py/features.py/config.json by K9 _swap_to_ours) and VT weight 0.15. Trainer = sanpier kit, epochs 16 -> 80',
    licence_stated='Not stated in the kernel metadata; the training kit is Apache-2.0 (kernel header)', nc=False, weights_pinned={},
    weights_unpinned=['final_model.pt (kernel output; changes silently if the owner reruns the kernel)', 'config_used.json'],
    deps=['sanpier/casmi-spectrum-model-v1', 'metric/rdkit-2026-3-3-wheel', COMP]),
}
ALLOWLISTED = {'taeyangg4/casmi26-extlib-gnps-full', 'samartalwar/casmi-2026-spectral-library-massbankharmonized',
               'dmitriigluzdov/casmi26-fold-safe-fpnet', 'dmitriigluzdov/casmi26-natural-product-panel-benchmark',
               'metric/rdkit-2026-3-3-wheel', 'ishankarnick/casmi26-vt0', 'ishankarnick/casmi26-vtlp', 'ishankarnick/casmi26-vtpid',
               'ahmedberatozer/casmi26-iceberg', 'ahmedberatozer/casmi26-glacier'}   # experiments/registry/third_party_allowlist.json @ origin/main

PROVENANCE_MD = f"""# CASMI26 {LABEL} (Track B base)

**Verbatim reproduction, not our engine.** Every code cell below is copied byte for byte from
[kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12](https://www.kaggle.com/code/kozykappa/casmi26-lb-0-527-6-scorer-fusion-analog-n12)
version {SRC_VERSION} (public LB 0.527), which builds on jnliang's 0.526 e160 notebook, José Pedro Solano's V66AG, the public 0.465
pipeline and the sanpier scorer stack; the original credits follow in the next cell and inside the code. The inputs are the same
23 datasets, the kernel source popwenman/casmi26-scorer-train-v80 and the competition, attached by slug (current versions).

* Owner exception (07-12): the sanpier stack may be used in 1 of our 2 final submissions; this kernel is the Track B base.
* Only additions: this cell and the last two code cells. They write `/kaggle/working/stage_receipts.json` (which late stages
  left their files, with sizes, mtimes and the elapsed wall clock) and the guard artefacts (`molecule_detail.jsonl`,
  `submission_audit.json`, `source_policy_report.json`). They read only and never change `submission.csv`.
* Third-party inputs, owners and licences (several are CC BY-NC-SA 4.0 or carry NC components): see the source registry and
  the disclosure draft in our repository, experiments/trackb_sanpier_20261207.
"""

RECEIPT = r'''# Track B stage receipts (Claude 07-12, appended to the verbatim kozykappa cells): which late stages left their files,
# with sizes, mtimes and audit status fields, and the elapsed wall clock. Reads only: submission.csv is hashed, never
# written; any error is caught, so this cell cannot fail the run. Note: several stages write submission_pre_<stage>.csv only
# when they changed a list, so a missing snapshot alone does not mean the stage was skipped; read the audit status.
def _tb_stage_receipts(work='/kaggle/working'):
    import hashlib as _h, json as _j, time as _t
    from pathlib import Path as _P
    w, now, t0 = _P(work), _t.time(), globals().get('NB_T0')
    t0 = t0 if isinstance(t0, (int, float)) else None
    utc = lambda s: _t.strftime('%Y-%m-%dT%H:%M:%SZ', _t.gmtime(s))
    def fstat(p):
        st = p.stat()
        return {'bytes': st.st_size, 'mtime_utc': utc(st.st_mtime), 's_after_nb_start': round(st.st_mtime - t0, 1) if t0 else None}
    def audit(rel):
        p = w / rel
        if not p.is_file():
            return None
        try:
            a = _j.loads(p.read_text(encoding='utf-8', errors='replace'))
        except Exception as e:
            return {'unreadable': type(e).__name__}
        if not isinstance(a, dict):
            return {'type': type(a).__name__}
        keep = {k: (v[:200] if isinstance(v, str) else v) for k, v in a.items()
                if v is None or isinstance(v, (str, int, float, bool))}
        return dict(list(keep.items())[:40])
    stages = [  # (stage, kozykappa cell, files the stage writes, its audit/report JSON)
        ('stage1_frozen_0465', 'K9', ['submission_baseline0465.csv', 'frozen_candidate_evidence.parquet', 'submission_pipeline.log'], []),
        ('stage2_neural_public_v80', 'K9', ['neural_public.parquet', 'neural_ours.parquet', 'outsider_public.parquet', 'outsider_ours.parquet', 'submission_neural.log'], []),
        ('stage3_consensus_custom', 'K9', ['variants/submission_V1.csv', 'variants/submission_V2.csv', 'variants/submission_CUSTOM.csv'], []),
        ('parallax_physical', 'K10', ['spectral_parallax_audit.csv'], ['spectral_parallax_report.json']),
        ('provenance_reranker_off', 'K11-12', ['provenance_tournament_audit.csv'], ['provenance_tournament_report.json']),
        ('merge_docprior_mass', 'K13', ['submission_before_mass_lead.csv'], ['merge_report.json', 'v8_report.json']),
        ('n1c_network', 'K14', ['submission_pre_n1c.csv', 'n1c_edges.json'], []),
        ('n1c_dl1', 'K15', ['submission_pre_n1c_dl1.csv'], ['n1c_dl1_audit.json']),
        ('dual_mode_mass_sync', 'K16', ['submission_pre_dualsync.csv'], []),
        ('extlib', 'K17', ['submission_pre_apex_extlib.csv'], ['apex_extlib_audit.json']),
        ('p5_tail', 'K18', ['submission_pre_p5tail.csv', 'p5tail_e1.json', 'p5tail_runner.log'], ['p5tail_audit.json']),
        ('fr_3_25', 'K19', ['submission_pre_fr325.csv'], ['fr3to25_audit.json']),
        ('aprior', 'K20', ['submission_pre_aprior.csv'], ['aprior_audit.json']),
        ('uniq', 'K21', ['submission_pre_uniq.csv', 'uniq_fp_out.json'], ['uniq_audit.json']),
        ('npx', 'K22', ['submission_pre_npx.csv'], ['npx_audit.json']),
        ('npf', 'K23', ['submission_pre_npf.csv'], ['npf_audit.json']),
        ('e180x', 'K24', ['submission_pre_e180x.csv'], ['e180x_audit.json']),
        ('analog_dump_n12', 'K32', ['analog_cands.json'], ['analog_audit.json']),
        ('vt_virtual_tier', 'K33', ['vt_lists.json', 'submission_before_vt.csv'], []),
        ('vt_analog_agreement', 'K34', ['submission_before_agree.csv'], []),
        ('snapshot_pre_overlay', 'K35', ['submission_pre_overlay.csv'], []),
        ('e160_fc_an2_fusion', 'K36', ['submission_pre_e160.csv'], ['e160_0524_strat_k1_6p_h1n1_audit.json']),
        ('strat_weak_group', 'K38', ['submission_pre_strat.csv'], []),
        ('v66ag_proof', 'K39', ['000-v66ag-proof.json'], []),
    ]
    rows = []
    for name, cell, files, audits in stages:
        fs = {f: fstat(w / f) for f in files if (w / f).is_file()}
        au = {a: audit(a) for a in audits if (w / a).is_file()}
        rows.append({'stage': name, 'cell': cell, 'left_files': bool(fs or au), 'files': fs,
                     'missing': [f for f in files + audits if not (w / f).is_file()], 'audits': au})
    listing = {}
    for d in (w, w / 'variants', w / 'variants_check'):
        if d.is_dir():
            for p in sorted(d.iterdir()):
                if p.is_file() and p.name != 'stage_receipts.json':
                    listing[str(p.relative_to(w))] = fstat(p)
    sub = w / 'submission.csv'
    rec = {'what': 'Track B stage receipts (appended cell; reads only)', 'is_rerun': bool(globals().get('IS_RERUN')),
           'nb_t0_utc': utc(t0) if t0 else None, 'receipt_utc': utc(now), 'elapsed_s': round(now - t0, 1) if t0 else None,
           'time_guard_hours': globals().get('TIME_GUARD_HOURS'),
           'submission_csv': {**fstat(sub), 'sha256': _h.sha256(sub.read_bytes()).hexdigest()} if sub.is_file() else None,
           'stages': rows, 'working_files': listing}
    tmp = w / 'stage_receipts.json.tmp'
    tmp.write_text(_j.dumps(rec, indent=1), encoding='utf-8'); tmp.replace(w / 'stage_receipts.json')
    print('[tb-receipts]', _j.dumps({'elapsed_s': rec['elapsed_s'], 'stages_with_files': [r['stage'] for r in rows if r['left_files']],
                                     'stages_without_files': [r['stage'] for r in rows if not r['left_files']],
                                     'submission_sha256': (rec['submission_csv'] or {}).get('sha256')}), flush=True)


try:
    _tb_stage_receipts()
except Exception as _tb_e:
    print('[tb-receipts] not written (submission.csv untouched):', repr(_tb_e)[:300], flush=True)
'''


def load_policy(path):
    spec = importlib.util.spec_from_file_location('tb_source_policy_' + sha(str(path))[:8], path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def policy_checks(refs, registry):
    """Canonical policy (expected: refuse) and a temporary patched copy (expected: pass); nothing is written to the repo."""
    out = {}
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / 'source_policy.py'; base.write_text(git('cat-file', '-p', POLICY_BASE_BLOB))
        try:
            out['canonical'] = {'source_policy': load_policy(base).validate_sources(refs, registry)['source_policy']}
        except ValueError as e:
            out['canonical'] = {'source_policy': 'refused', 'error': str(e)}
        new = Path(td) / 'source_policy_trackb.py'
        r = subprocess.run(['patch', '-s', '-o', str(new), str(base), str(PATCH)], capture_output=True, text=True)
        if r.returncode:
            out['proposal'] = {'source_policy': 'patch_failed', 'error': (r.stdout + r.stderr)[-300:]}
        else:
            try:
                rep = load_policy(new).validate_sources(refs, registry)
                out['proposal'] = {'source_policy': rep['source_policy'], 'registry_sha256': rep['registry_sha256'],
                                   'owner_exception_sanpier': rep.get('owner_exception_sanpier'), 'track': rep.get('track'),
                                   'checked_sources': len(rep['checked_sources']), 'patched_policy_sha256': sha(new.read_bytes())}
            except ValueError as e:
                out['proposal'] = {'source_policy': 'refused', 'error': str(e)}
    out['base_blob'] = POLICY_BASE_BLOB; out['patch_sha256'] = sha(PATCH.read_bytes())
    return out


def main():
    raw = SRC_NB.read_bytes(); assert sha(raw) == SRC_SHA, 'pulled kozykappa notebook changed'
    src_meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text())
    assert src_meta['id'] == SRC_REF
    orig = json.loads(raw); nb = json.loads(raw)
    assert len(orig['cells']) == 40 and sum(c['cell_type'] == 'code' for c in orig['cells']) == 39
    ids = {c.get('id') for c in orig['cells']}; assert len(ids) == 40 and not ids & {'tb-provenance', 'tb-stage-receipts'}
    compile(RECEIPT, 'tb_stage_receipts', 'exec')   # syntax check only; never executed here
    nb['cells'].insert(0, {'id': 'tb-provenance', 'cell_type': 'markdown', 'metadata': {}, 'source': PROVENANCE_MD})
    nb['cells'].append({'id': 'tb-stage-receipts', 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': RECEIPT})
    nb['cells'].append({'id': 'tb-audit-writer', 'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': ''})   # filled below (needs the registry sha)
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            c['outputs'] = []; c['execution_count'] = None
    assert [src_of(c) for c in nb['cells'][1:-2]] == [src_of(c) for c in orig['cells']]
    assert [c['cell_type'] for c in nb['cells'][1:-2]] == [c['cell_type'] for c in orig['cells']] and nb['metadata'] == orig['metadata']

    meta = {k: v for k, v in src_meta.items() if k != 'id_no'}
    meta.update(id='develuse/' + SLUG, title='CASMI26 TB Base Kozykappa Repro', code_file='notebook.ipynb', is_private=True)
    for k in ('dataset_sources', 'kernel_sources', 'competition_sources', 'model_sources', 'docker_image', 'machine_shape',
              'enable_gpu', 'enable_internet', 'enable_tpu', 'language', 'kernel_type'):
        assert meta[k] == src_meta[k], k
    refs3 = meta['dataset_sources'] + meta['kernel_sources']
    assert set(refs3) == set(K) and len(refs3) == 24

    api_bytes = API.read_bytes(); api = json.loads(api_bytes)['results']
    registry = {COMP: {'dependencies': [], 'evidence': 'Official host-provided data; competition-source exception in ASSET_PROVENANCE.md',
                       'nist_status': 'excluded_by_documented_lineage', 'track': 'B', 'owner': 'competition host (Enveda / Kaggle)',
                       'role': 'test/train spectra, sample_submission, metric contract', 'licence': 'competition data terms (Rules)',
                       'kaggle_source_id': 143318}}
    for ref in refs3:
        k, a = K[ref], api[ref]
        kind = 'kernel' if ref in meta['kernel_sources'] else 'dataset'
        ver = a['version'] if type(a.get('version')) is int else 'unverified'
        unp = k['weights_unpinned']
        registry[ref] = {
            'nist_status': 'owner_exception_sanpier', 'track': 'B', 'owner_exception': EXC, 'kind': kind, 'owner': ref.split('/')[0],
            'role': k['role'], 'licence': k['licence_stated'] + (f' [{NC_NOTE}]' if k['nc'] else ''), 'licence_nc': k['nc'],
            'licence_api': a.get('licence_api') if kind == 'dataset' else None,
            'kaggle_version': ver, 'kaggle_version_source': f"Kaggle API {'get_dataset' if kind == 'dataset' else 'get_kernel'} {a.get('queried_utc')}",
            'kaggle_last_updated': a.get('last_updated') or a.get('last_run_time'),
            'kozykappa_run_version': ('kernelVersion 366017954 (pulled notebook metadata)' if kind == 'kernel'
                                      else 'one of the 23 datasetVersion IDs in the pulled notebook metadata (ID-to-slug mapping not established)'),
            'weights_pinned': k['weights_pinned'], 'weights_unpinned': unp, 'data_unpinned': k.get('data_unpinned', []),
            'in_third_party_allowlist': ref in ALLOWLISTED,
            'dependencies': k['deps'],
            'evidence': (f"Input of {SRC_REF} v{SRC_VERSION} (pulled sha256 {SRC_SHA[:12]}...), decoded as data only "
                         f"(ANALYSIS_PUBLIC_TOP.md section 2). Current Kaggle version {ver}. "
                         + ('Weight files read without a hash assert: ' + '; '.join(unp) + '.' if unp else 'No unpinned weight files.')),
        }
    for ref, e in registry.items():
        assert all(d in registry for d in e['dependencies']), ref

    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    refs = refs3 + ['competition:' + c for c in meta['competition_sources']]
    POLICY_SRC = tb_audit_writer.patched_policy_text(REPO, POLICY_BASE_BLOB, PATCH)
    AUDIT = tb_audit_writer.cell(LABEL, registry, refs, POLICY_SRC); assert nb['cells'][-1]['id'] == 'tb-audit-writer'; nb['cells'][-1]['source'] = AUDIT
    (out / 'notebook.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'source_registry.json').write_text(json.dumps(registry, indent=2, sort_keys=True) + '\n')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    pol = policy_checks(refs, registry)
    nbsha = sha((out / 'notebook.ipynb').read_bytes())
    manifest = {
        'builder': 'claude', 'candidate': LABEL, 'track': 'B', 'kernel_slug': SLUG, 'kernel_id': meta['id'],
        'notebook_sha256': nbsha, 'generated_notebook_sha256': nbsha,
        'source_notebook': {'ref': SRC_REF, 'version': SRC_VERSION, 'kernel_id_no': src_meta.get('id_no'), 'sha256': SRC_SHA,
                            'path': str(SRC_NB.relative_to(REPO)), 'tracked_in_git': False, 'public_lb': 0.527},
        'cells': {'source': len(orig['cells']), 'built': len(nb['cells']), 'code_cells_identical': 39,
                  'added': ['tb-provenance (markdown, index 0)', 'tb-stage-receipts (code, second last)', 'tb-audit-writer (code, last)']},
        'provenance_cell_sha256': sha(PROVENANCE_MD), 'receipt_cell_sha256': sha(RECEIPT), 'audit_cell_sha256': sha(AUDIT),
        'embedded_policy_sha256': sha(POLICY_SRC),
        'external_code_cells': [{'index': i, 'id': c.get('id'), 'sha256': sha(src_of(c))} for i, c in enumerate(nb['cells'])
                                if c['cell_type'] == 'code' and not str(c.get('id', '')).startswith('tb-')],
        'trackb_cells': [{'index': i, 'id': c['id'], 'sha256': sha(src_of(c))} for i, c in enumerate(nb['cells']) if str(c.get('id', '')).startswith('tb-')],
        'inputs_identical_to_source': True, 'enable_gpu': meta['enable_gpu'], 'enable_internet': meta['enable_internet'],
        'docker_image': meta['docker_image'], 'machine_shape': meta['machine_shape'],
        'source_run_data_sources_verbatim': orig['metadata'].get('kaggle', {}).get('dataSources'),
        'version_note': 'kernel-metadata attaches inputs by slug = current versions at push time; registry kaggle_version = current version on 2026-12-07',
        'api_evidence': {'path': str(API.relative_to(REPO)), 'sha256': sha(api_bytes)},
        'registry_path': str((out / 'source_registry.json').relative_to(REPO)),
        'registry_sha256': sha((out / 'source_registry.json').read_bytes()),
        'expected_policy_registry_sha256': pol.get('proposal', {}).get('registry_sha256'),
        'source_policy': 'blocked: owner_exception_sanpier is not in the canonical source_policy.py (proposal source_policy_trackb.patch)',
        'source_policy_checks': pol,
        'ours_hook': 'K9 _swap_to_ours/_seed_folders (Stage 2 BUNDLE=OURS_BUNDLE; K33 VT_CFG NEURAL third entry): an ours build must load model.py/features.py/config.json from our bundle (adduct embedding 11 -> 19 rows, TB-L width 384); not implemented here',
        'source_commit': git('rev-parse', 'HEAD').strip(), 'pushed': False, 'submitted': False,
    }
    (out / 'build_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'nb': nbsha, 'cells': [len(orig['cells']), len(nb['cells'])], 'registry': manifest['registry_sha256'][:16],
                      'canonical': pol['canonical']['source_policy'], 'proposal': pol['proposal']['source_policy'],
                      'versions_verified': sum(type(registry[r]['kaggle_version']) is int for r in refs3), 'inputs': len(refs3)}))


if __name__ == '__main__':
    main()
