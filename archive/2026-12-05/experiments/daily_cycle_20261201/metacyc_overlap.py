"""Native RDKit/Polars structure overlap audit; no authors' training code is executed."""
import argparse
import hashlib
import io
import json
from multiprocessing import Pool
from pathlib import Path
import zipfile
import polars as pl
from rdkit import Chem, RDLogger, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize


def normalize_record(item):
    source_id, molblock, pathways = item
    RDLogger.DisableLog('rdApp.*')
    mol = Chem.MolFromMolBlock(molblock, sanitize=True, removeHs=True, strictParsing=False)
    result = {'source_id':source_id,'pathway_count':pathways,'status':'invalid','full_inchikey':None,
              'connectivity_key':None,'metric_key':None,'smiles':None}
    if mol is None:
        return result
    if any(atom.GetAtomicNum() == 0 for atom in mol.GetAtoms()):
        result['status'] = 'generic_r_group'
        return result
    try:
        full = Chem.MolToInchiKey(mol)
        result['full_inchikey'] = full
        result['connectivity_key'] = full[:14]
        Chem.RemoveStereochemistry(mol)
        canonical = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
        result['metric_key'] = Chem.MolToInchiKey(canonical)[:14]
        result['smiles'] = Chem.MolToSmiles(canonical, isomericSmiles=False)
        result['status'] = 'valid' if len(result['metric_key']) == 14 else 'invalid_key'
    except Exception:
        result['status'] = 'canonicalization_failed'
    return result


def metacyc_overlap():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', type=Path, required=True)
    args = ap.parse_args()
    assert str(args.data).startswith('/mnt/'), 'Remote only'
    assert rdBase.rdkitVersion == '2026.03.3', rdBase.rdkitVersion
    archive = args.data/'MetaCyc.zip'
    audit = json.loads((args.data/'audit.json').read_text())
    with archive.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest() == audit['archive']['sha256']
    with zipfile.ZipFile(archive) as outer:
        links_raw = outer.read('MetaCyc/data/datasets/compound-to-pathway/metacyc.json')
        links = json.loads(links_raw)
        mols_raw = outer.read('MetaCyc/data/datasets/molfiles/metacyc.zip')
    with zipfile.ZipFile(io.BytesIO(mols_raw)) as mols:
        items = [(Path(name).stem, mols.read(name).decode('utf-8',errors='replace'), len(links[Path(name).stem]))
                 for name in mols.namelist() if name.endswith('.mol') and Path(name).stem in links]
    with Pool(4) as pool:
        records = pool.map(normalize_record, items, chunksize=40)
    frame = pl.DataFrame(records)
    frame.write_parquet(args.data/'normalized_metacyc_research_only.parquet')
    valid = frame.filter(pl.col('status') == 'valid')
    keys = sorted(valid['metric_key'].unique().to_list())
    cache = Path('/mnt/pmem1/casmi26/runs/r3/data/casmi26-canonical-structure-cache/structure_cache/structures')
    manifest_path = cache/'structure_cache_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['status'] == 'passed_structure_cache' and not manifest['labels_read']
    files = sorted(cache.glob('*.parquet'))
    assert files, 'No canonical cache files'
    matches = (pl.scan_parquet(files).select('metric_key').filter(pl.col('metric_key').is_in(keys))
               .unique().collect()['metric_key'].to_list())
    report = {'rdkit':rdBase.rdkitVersion,'archive_sha256':audit['archive']['sha256'],
        'molfile_zip_sha256':hashlib.sha256(mols_raw).hexdigest(),'compound_pathway_json_sha256':hashlib.sha256(links_raw).hexdigest(),
        'annotated_source_ids':len(links),'molfiles_with_annotation':len(items),
        'normalization_status':frame.group_by('status').len().to_dicts(),
        'valid_records':valid.height,'unique_full_inchikey':valid['full_inchikey'].n_unique(),
        'unique_metric_key':len(keys),'canonical_cache_matching_metric_keys':len(matches),
        'cache_scope':'Existing CASMI official-sample structure cache, not the complete PubChem universe or an independent validation cohort',
        'cache_manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        'cache_files':len(files),'metric':manifest['metric'],
        'training_or_ranking_run':False,'competition_redistribution_allowed':False,
        'limitations':['Structure overlap is not MS/MS coverage or MRR improvement',
                      'Stereo-specific biological links retain full InChIKey separately',
                      'Underlying MetaCyc rights remain unverified; research-only output']}
    (args.data/'overlap.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    metacyc_overlap()
