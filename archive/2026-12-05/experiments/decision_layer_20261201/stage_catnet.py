"""Remote preprocessing of existing classifier-excluded DEV; never opens CONFIRM."""
import ast,hashlib,json,math
from pathlib import Path
import numpy as np
import polars as pl
from rdkit import Chem,rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize


def stage_catnet():
    assert str(Path.cwd()).startswith('/mnt/') and rdBase.rdkitVersion=='2026.03.3'
    source=Path('/mnt/pmem1/casmi26/research_ext/decision_20261201/dependencies/catnet_training_source.py')
    model=Path('/mnt/pmem1/casmi26/mac_mirror/CASMI2026/reports/catnet_v1_20261124/out/catnet_v1.pt')
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(model)=='852ac60b2cd1bea7d53af34a18acfe41701f2b8175bc7924321073228ab14553'
    base=Path('/mnt/pmem1/casmi26/research_ext/decision_20261201');base.mkdir(parents=True,exist_ok=True)
    manifest_path=Path('reports/fresh_np_manifest/fresh_np_manifest.parquet')
    manifest=pl.read_parquet(manifest_path).filter(pl.col('cohort')=='DEV');keys=set(manifest['key'])
    exclusion_path=Path('/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_excluded_identities.json')
    # CatNet's original v5 exclusion file is used when available; v7 alone is not proof.
    possibilities=list(Path('/mnt/pmem1/casmi26/runs/s1v7/data').glob('**/fpnet_excluded_identities.json'))
    original=next((p for p in possibilities if 'v5' in str(p)),None)
    if original is None:
        possibilities=list(Path('/mnt/pmem1/casmi26/mac_mirror/CASMI2026').glob('reports/**/fpnet_excluded_identities.json'))
        original=next((p for p in possibilities if 'v5' in str(p)),None)
    assert original is not None,'Cannot establish original CatNet exclusion list'
    assert keys<=set(json.loads(original.read_text()))
    data=pl.scan_parquet('/home/knight2/casmi26/data/train.parquet').filter(pl.col('inchikey14').is_in(sorted(keys))).with_row_index('_rid').collect()
    data=data.with_columns(pl.col('_rid').rank('ordinal').over('inchikey14').alias('_k')).filter(pl.col('_k')<=6)
    qnp=Path('/mnt/pmem1/casmi26/runs/s1v7/data/casmi26-quantized-np-library/out')
    meta=pl.read_parquet(qnp/'meta.parquet');masks=np.load(qnp/'kingdom_mask.npy');lookup=dict(zip(meta['ik14'],map(int,masks)))
    y5={};yb={};canonical={};enumerator=rdMolStandardize.TautomerEnumerator()
    for key in sorted(keys):
        subset=data.filter(pl.col('inchikey14')==key);mask=lookup.get(key,0)
        bits=[bool(mask&(1<<i)) for i in range(4)]
        label=next((i for i in range(3) if bits[i]),4) if sum(bits)==1 else 4
        if mask==0 and set(subset['ingest_lib'])&{'enveda-180','drug_plus'}:label=3
        y5[key]=label;yb[key]=[int(mask!=0),*map(int,bits),'enveda-180' in set(subset['ingest_lib'])]
        mol=Chem.MolFromSmiles(subset['normalized_smiles'][0]);assert mol is not None
        Chem.RemoveStereochemistry(mol);canonical[key]=Chem.MolToInchiKey(enumerator.Canonicalize(mol))[:14]
    ns={'np':np,'pl':pl,'math':math,'has_ce':True,'N_MZ':2048,'N_NL':1024,'IN_DIM':3088,
        'ADD_MAP':{a:i for i,a in enumerate(['[M+H]+','[M-H]-','[M+Na]+','[M+NH4]+','[M+K]+','[M+Cl]-','[M+CH2O2-H]-','[M+H-H2O]+'])},'key_y5':y5,'key_yb':yb}
    tree=ast.parse(source.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='encode_rows')
    encoder=ast.get_source_segment(source.read_text(),node);exec(encoder,ns)
    X,Y,_,raw_keys=ns['encode_rows'](data)
    np.savez_compressed(base/'catnet_input.npz',X=X,labels=Y,raw_keys=np.asarray(raw_keys),canonical_keys=np.asarray([canonical[k] for k in raw_keys]))
    modelnode=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='CatNet')
    (base/'catnet_definition.py').write_text('import torch\nimport torch.nn as nn\nimport torch.nn.functional as F\nIN_DIM=3088\n'+ast.get_source_segment(source.read_text(),modelnode)+'\n')
    report={'scope':'reused classifier-excluded DEV, current QNP source labels; not original exact historical annotation reproduction',
        'raw_identities':len(keys),'canonical_identities':len(set(canonical.values())),'spectra':len(raw_keys),'holdout_opened':False,
        'published_encoder_source_sha256':sha(source),'model_sha256':sha(model),'original_exclusion_sha256':sha(original),'input_sha256':sha(base/'catnet_input.npz'),
        'encoder_sha256':hashlib.sha256(encoder.encode()).hexdigest(),'definition_sha256':sha(base/'catnet_definition.py'),
        'manifest_sha256':sha(manifest_path),'qnp_meta_sha256':sha(qnp/'meta.parquet'),'qnp_mask_sha256':sha(qnp/'kingdom_mask.npy'),
        'canonical_aliases_grouped':True,'upstream_classifier_canonical_alias_exposure_fully_audited':False,
        'training_or_confirmation':False,'label_caveat':'Current catalog membership/source-proxy, not verified organism origin; unknown or multi-kingdom goes to other_np'}
    (base/'stage.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':stage_catnet()
