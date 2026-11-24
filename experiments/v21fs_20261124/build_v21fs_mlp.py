"""V21-FS-MLP: the frozen V21-CatNet-Bio3-H2b v4 notebook with ONLY the FPNet input swapped to the fold-safe v5 MLP bundle.

Owner 24-11 (~16:50 UTC): option (b) of bus #330, "doe het zelf maar". Every ranker in V21 (PROD R+fp and both H2b rankers) uses
only fp_mlp / fp_mlp_gap (+ fp_density, not FPNet-derived), so no driver change is needed: the driver loads whichever fpnet_*.pt
exists and falls back from 'ens' to the MLP for the PubChem prefilter. Changes against V21 v4 (b99bf45e...):
  1. kernel source develuse/casmi26-fpnet-production -> develuse/casmi26-fpnet-foldsafe-v5 (3,110 exclusions incl. all 1,200 fresh);
  2. a pin check in block 1: exactly one fpnet dir, only fpnet_mlp.pt, the four file SHA-256 equal Codex's foldsafe_v5_manifest.json,
     production=false, model inventory {'mlp'}; the hashes are printed to the log (lineage evidence);
  3. source registry entries for the fold-safe bundle and its exclusion-list inputs; source-policy cell regenerated;
  4. version label and title. Driver sources (cell 1), arguments, GPU setting and FULL_LIMIT are byte-identical.
Attribution: Claude (Opus 5.5)."""
from pathlib import Path
import hashlib, json, sys

CPU = '--cpu' in sys.argv   # owner 24-11 ~17:50 UTC: GPU queue blocked -> CPU variant (GPU=False, no accelerator), as V16/V17 ran

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT/'experiments/taxonomy_strategy_20261124/kaggle/casmi26-v21-catnet-bio3-h2b'
SLUG = 'casmi26-v21-fs-mlp-cpu' if CPU else 'casmi26-v21-fs-mlp'
OUT = Path(__file__).resolve().parent/'kaggle'/SLUG
REG = ROOT/'experiments/final_notebook/source_registry.json'
MAN = json.loads((ROOT/'experiments/checkpoint_guard_20261124/foldsafe_v5_manifest.json').read_text())
sys.path.insert(0, str(ROOT/'experiments/final_notebook'))
from source_policy import validate_sources

src_nb = (SRC/'notebook.ipynb').read_bytes()
assert hashlib.sha256(src_nb).hexdigest() == 'b99bf45eda2e4a1856be28ed9f2e50e7e4df0217d4782750a9d4060f3af755a0', 'V21 v4 source notebook changed'
nb = json.loads(src_nb); meta = json.loads((SRC/'kernel-metadata.json').read_text())
OLD, NEW = 'develuse/casmi26-fpnet-production', 'develuse/casmi26-fpnet-foldsafe-v5'

# 1. inputs
assert meta['kernel_sources'].count(OLD) == 1 and NEW not in meta['kernel_sources']
meta.update(id='develuse/'+SLUG, title=SLUG.replace('-', ' '), enable_gpu=not CPU,
            kernel_sources=[NEW if k == OLD else k for k in meta['kernel_sources']])

# 3. registry (declared lineage of the new input; documentary, see source_policy.py)
reg = json.loads(REG.read_text()); C, EA = 'competition:enveda-CASMI26-molecule-id-mass-spectra', 'develuse/casmi26-ensemble-assets'
add = {
    'develuse/casmi26-audit-v4-np-train': {'nist_status': 'excluded_by_documented_lineage',
        'dependencies': [C, EA, 'develuse/casmi26-fragment-ablation-and-audit', 'develuse/casmi26-canonical-structure-cache'],
        'evidence': 'Own harness v4 NP TRAIN panels; experiments/audit_20261119/kaggle/casmi26-audit-v4-np-train'},
    'develuse/casmi26-v4-identity-list': {'nist_status': 'excluded_by_documented_lineage', 'dependencies': [C, EA],
        'evidence': 'InChIKey14 list of harness v4 identities (exclusion keys only); experiments/audit_20261119/kaggle/casmi26-v4-identity-list'},
    'develuse/casmi26-fresh-np-manifest': {'nist_status': 'excluded_by_documented_lineage',
        'dependencies': [C, EA, 'source:coconut', 'develuse/casmi26-v4-identity-list', 'develuse/casmi26-audit-v4-np-train'],
        'evidence': 'Metadata-only fresh NP selection (DEV-1000 + CONFIRM-200 keys); experiments/fresh_np_manifest/select.py reads train, test adducts, '
                    'coconut_catalog, v4_identities, v4 NP TRAIN panel keys and the validation manifest. The notebook template also mounts '
                    'dmitriigluzdov/casmi26-pubchem-popularity-prior, which select.py does not read; the output is used only as an exclusion key list.'},
    NEW: {'nist_status': 'excluded_by_documented_lineage',
        'dependencies': [C, EA, 'develuse/casmi26-v4-identity-list', 'develuse/casmi26-fresh-np-manifest'],
        'evidence': 'Own FPNet MLP, fold-safe: 3,110 identities excluded (v4 list + fresh 1,200); experiments/fpnet_20261119/make_fpnet_jobs.py target v5; '
                    'pinned in experiments/checkpoint_guard_20261124/foldsafe_v5_manifest.json; independent check zcode bus #320'}}
for k, v in add.items():
    assert reg.get(k, v) == v, f'registry entry differs: {k}'
    reg[k] = v
REG.write_text(json.dumps(reg, indent=2)+'\n')
refs = meta['dataset_sources'] + meta['kernel_sources'] + ['competition:'+c for c in meta['competition_sources']]
policy = validate_sources(refs, reg)

# 2/3/4. cells
cells = nb['cells']; get = lambda i: ''.join(cells[i]['source']); put = lambda i, s: cells[i].__setitem__('source', s.splitlines(True))
s4 = get(4); head, tail = s4.split('source_policy_report = ', 1); tail = tail[tail.index('\n(WORK/'):]
put(4, head+'source_policy_report = '+json.dumps(policy, indent=2)+tail)
assert all(OLD not in get(i) for i in range(len(cells)))
anchor = "FPNET=next(INPUT.rglob('fpnet_config.json')).parent\n"
s3 = get(3); assert s3.count(anchor) == 1
pin = {'fpnet_config.json', 'fpnet_excluded_identities.json', 'fpnet_report.json', 'fpnet_mlp.pt'}; pin = {n: MAN['files'][n] for n in sorted(pin)}
check = (f"_FPPIN={pin!r}\n"
         "_fpd=[p.parent for p in INPUT.rglob('fpnet_config.json')];assert len(_fpd)==1,f'V21-FS-MLP: expected one fpnet dir, got {_fpd}'\n"
         "assert sorted(p.name for p in FPNET.glob('fpnet_*.pt'))==['fpnet_mlp.pt'],'V21-FS-MLP: only the fold-safe v5 MLP may be mounted'\n"
         "_fph={n:hashlib.file_digest((FPNET/n).open('rb'),'sha256').hexdigest() for n in _FPPIN};assert _fph==_FPPIN,('fpnet pin mismatch',_fph)\n"
         "_fprep=json.loads((FPNET/'fpnet_report.json').read_text());assert _fprep['production'] is False and set(_fprep['results'])=={'mlp'}\n"
         "print(json.dumps({'fpnet_bundle':'fpnet-foldsafe-v5-mlp-only-v1','fpnet_dir':str(FPNET),'fpnet_sha256':_fph,"
         "'excluded_identities':len(set(json.loads((FPNET/'fpnet_excluded_identities.json').read_text())))}))\n")
put(3, s3.replace(anchor, anchor+check))
LABEL = 'V21-FS-MLP-CPU' if CPU else 'V21-FS-MLP'
s2 = get(2).replace('V21-CatNet-Bio3-H2b', LABEL)
if CPU:
    assert s2.count('GPU=True;') == 1 and s2.count('GPU T4') == 1
    s2 = s2.replace('GPU=True;', 'GPU=False;').replace('GPU T4', 'CPU')
    nb['metadata'].pop('accelerator', None)
put(2, s2)
put(0, f'# CASMI26 {LABEL} ({"CPU" if CPU else "GPU T4"}, zero-trust)\n\nV21-CatNet-Bio3-H2b v4 with the FPNet input replaced by the fold-safe v5 MLP '
       '(3,110 identities excluded, incl. DEV-1000 + CONFIRM-200).' + (' Runs on CPU (GPU=False), the reference path of the driver.' if CPU else '') + ' All other code, inputs and arguments unchanged.\n')
for c in cells:
    if c['cell_type'] == 'code':
        c['outputs'], c['execution_count'] = [], None
        compile(''.join(c['source']), 'cell', 'exec')
OUT.mkdir(parents=True, exist_ok=True)
(OUT/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
(OUT/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
print(json.dumps({'notebook_sha256': hashlib.sha256((OUT/'notebook.ipynb').read_bytes()).hexdigest(), 'kernel_sources': meta['kernel_sources'],
                  'registry_sha256': policy['registry_sha256'], 'pin': pin}, indent=1))
