"""Inventory declared provenance, preserving conflicting versions and unknown use."""
import hashlib
import ast
import json
import subprocess
from pathlib import Path
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
paths=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0')
registries=[ROOT/p for p in paths if p.startswith('experiments/') and p.endswith('/source_registry.json')]
sources={};errors=[]
for path in registries:
    try:
        registry=json.loads(path.read_text())
        if not isinstance(registry,dict):raise ValueError('Not a dictionary registry')
    except Exception as exc:
        errors.append({'path':str(path.relative_to(ROOT)),'error':str(exc)});continue
    for ref,entry in registry.items():
        if not isinstance(entry,dict) or 'nist_status' not in entry:continue
        record={'registry':str(path.relative_to(ROOT)),'registry_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'policy_status':entry['nist_status'],'declaration':entry}
        sources.setdefault(ref,[]).append(record)
extras=[
 {'source':'competition TRAIN','uri':'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data','file_sha256':'9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98','use':'raw spectra and separately stored TRAIN labels','evidence':'reports/v30_rich_restart_20261207/source_manifest.json'},
 {'source':'COCONUT November 2026','uri':'https://coconut.s3.uni-jena.de/prod/downloads/2026-11/coconut_csv_lite-11-2026.zip','catalogue_sha256':'4ea853373aeb24fd954dc67976936a294a0b30f53243fabcecdf40f05b12a399','licence':'CC0-1.0','use':'full source structures; 479689 source catalogue rows; pilot byte-verified on Kaggle'},
 {'source':'own PubChem pool','uri':'https://ftp.ncbi.nlm.nih.gov/pubchem/Compound/Extras/','use':'connectivity/mass/popularity pool','limitation':'manifest says stereo marks stripped; cannot certify full isomeric structures','evidence':'node2 data/pubchem_own/out/pubchem_own_manifest.json'},
 {'source':'ChEBI SDF release 258','uri':'https://ftp.ebi.ac.uk/pub/databases/chebi/SDF/','licence':'CC-BY-4.0 per local release README','use':'available source; not yet migrated into v1','status':'available_not_migrated'},
 {'source':'LOTUS / LMSD / BIO5','use':'taxonomy and chemical annotations in historical project assets','status':'per-file inventory and exact original record mappings still required; no blanket approval'},
 {'source':'UltraMS-Unsupervised','uri':'https://huggingface.co/dsadd4/UltraMS-Unsupervised','revision':'ecf8d5280f63cf068f8bd938761ab45d860b4e99','weights_sha256':'33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36','dimension':1024,'evidence':'experiments/ultrams_v39z_20261206/src/ums_embed_all.py','use':'M5 spectra encoder; other UltraMS heads/checkpoints are distinct model IDs'},
 {'source':'DreaMS','uri':'https://huggingface.co/roman-bushuiev/DreaMS','revision':'c81a62766b10dd1d39fcda3edec5ef88623e5f6b','weights_sha256':'df69866990b194b27d5497e440f87f6ceca568ee512e7c22cb1f278721376f0c','dimension':1024,'evidence':'experiments/dreams_20261206/dreams_adapter.py','domain':'current adapter: [M+H]+ and 0 < precursor <= 1000','use':'M6 spectra encoder; missing/out-of-domain zeros must not be used as valid features'},
 {'source':'mass-factory pilot v1','uri':'https://www.kaggle.com/datasets/develuse/casmi26-mass-factory-stereo-pilot','use':'10k structure/descriptor and TRAIN candidate-join pilot','schema_status':'legacy pilot schema; not yet a complete v1 producer','evidence':'reports/mass_factory_20261207/dataset_readback.json'},
]
policy=ast.parse((ROOT/'experiments/final_notebook/source_policy.py').read_text())
sanpier=next(ast.literal_eval(n.value.args[0]) for n in policy.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SANPIER_INVENTORY' for t in n.targets))
inventory={'scope':'all tracked active-tree frozen registry declarations plus explicit known project sources; not a claim that every declared input was consumed',
           'base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
           'registry_files':len(registries),'unique_declared_references':len(sources),'sources':sources,'additional_sources':extras,
           'track_b_frozen_inventory':sorted(sanpier),'track_b_scope':'owner exception inventory only; actual consumption and exact notebook approval are separate',
           'unparsed_registries':errors,'remaining_audit':'reconcile node2 assets and consumed-file hashes per exact production run; resolve historical duplicate declarations before v1 release'}
(HERE/'source_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
print(json.dumps({'registry_files':len(registries),'unique_references':len(sources),'errors':len(errors)}))
