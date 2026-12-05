"""Rebuild a documented MassBank derivative from a pinned source checkout.

Run on Kaggle/Colab. This supplies a reproducible six-step method; it does not
claim byte identity to Samartalwar's unbundled historical build. Retain source
records and this manifest to audit every retained spectrum and excluded record.
"""
from pathlib import Path
import argparse, hashlib, json, re, subprocess
import numpy as np
import polars as pl


def parse_record(path,source_root):
    fields={};mz=[];intensity=[];peaks=False
    for line in path.read_text(errors='replace').splitlines():
        if line.startswith('PK$PEAK:'):
            peaks=True;continue
        if peaks:
            if line.startswith('//'):
                peaks=False;continue
            p=line.split()
            if len(p)>=2:
                try:mz.append(float(p[0]));intensity.append(float(p[1]))
                except ValueError:pass
            continue
        if ': ' in line:
            k,v=line.split(': ',1);fields.setdefault(k,[]).append(v.strip())
    get=lambda key:'; '.join(fields.get(key,[]))
    license=get('LICENSE')
    if not license or re.search(r'(?i)(?:\bND\b|No[ -]?Derivatives|/by[^ ]*-nd/)',license):
        return None,'missing_or_ND_license'
    if get('AC$MASS_SPECTROMETRY').find('MS_TYPE MS2')<0:
        return None,'not_MS2'
    smiles=get('CH$SMILES')
    if not smiles or smiles=='N/A' or not mz:
        return None,'missing_structure_or_peaks'
    from rdkit import Chem
    from rdkit.Chem import Descriptors,MACCSkeys,rdFingerprintGenerator,rdMolDescriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    mol=Chem.MolFromSmiles(smiles)
    if mol is None:
        return None,'unparseable_structure'
    Chem.RemoveStereochemistry(mol);mol=rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
    smi=Chem.MolToSmiles(mol,isomericSmiles=False);ik=Chem.MolToInchiKey(mol)
    def sub(field,label):
        return next((v[len(label)+1:] for v in fields.get(field,[]) if v.startswith(label+' ')),'')
    try:pm=float(sub('MS$FOCUSED_ION','PRECURSOR_M/Z'))
    except ValueError:return None,'missing_precursor'
    order=np.argsort(mz,kind='stable');mz=np.asarray(mz)[order];intensity=np.asarray(intensity)[order]
    valid=np.isfinite(mz)&np.isfinite(intensity)&(mz>0)&(intensity>0)
    if not valid.any():return None,'empty_spectrum'
    row=dict(spectrum_id=get('ACCESSION'),source='MassBank',source_institution=path.parent.name,name=get('CH$NAME'),smiles=smi,inchikey=ik,formula=rdMolDescriptors.CalcMolFormula(mol),exact_mass=float(Descriptors.ExactMolWt(mol)),precursor_mz=pm,adduct=sub('MS$FOCUSED_ION','PRECURSOR_TYPE'),ion_mode=sub('AC$MASS_SPECTROMETRY','ION_MODE'),ms_type='MS2',instrument_type=get('AC$INSTRUMENT_TYPE'),collision_energy=sub('AC$MASS_SPECTROMETRY','COLLISION_ENERGY'),resolution=sub('AC$MASS_SPECTROMETRY','RESOLUTION'),retention_time_min=None,num_peaks=int(valid.sum()),mzs=mz[valid].tolist(),intensities=intensity[valid].tolist(),license=license,authors=get('AUTHORS'),publication=get('PUBLICATION'),copyright=get('COPYRIGHT'),is_casmi_subset=bool(re.search(r'CASMI.*(?:2012|2016)',get('RECORD_TITLE'),re.I)),source_path=str(path.relative_to(source_root)),source_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    morgan=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=1024).GetFingerprintAsNumPy(mol)
    structure=dict(inchikey=ik,smiles=smi,formula=row['formula'],exact_mass=row['exact_mass'],name=row['name'],morgan_fp_1024_hex=np.packbits(morgan,bitorder='big').tobytes().hex(),maccs_fp_hex=np.packbits(np.asarray(list(MACCSkeys.GenMACCSKeys(mol)),dtype=np.uint8),bitorder='big').tobytes().hex())
    return (row,structure),None


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--commit',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    import rdkit
    assert rdkit.__version__=='2026.03.3'
    actual=subprocess.check_output(['git','-C',str(a.source),'rev-parse','HEAD'],text=True).strip()
    assert len(a.commit)==40 and actual==a.commit,'Pinned 40-character upstream commit required'
    dirty=subprocess.check_output(['git','-C',str(a.source),'status','--porcelain'],text=True)
    assert not dirty,'Source checkout must be clean'
    spectra=[];structures={};excluded=[]
    for path in sorted(a.source.rglob('*.txt')):
        parsed,reason=parse_record(path,a.source)
        if parsed is None:excluded.append({'path':str(path.relative_to(a.source)),'reason':reason});continue
        row,struct=parsed;spectra.append(row);structures.setdefault(struct['inchikey'],struct)
    assert spectra,'No eligible spectra'
    a.out.mkdir(parents=True,exist_ok=True)
    pl.DataFrame(spectra,infer_schema_length=None).write_parquet(a.out/'spectra.parquet')
    pl.DataFrame(list(structures.values())).write_parquet(a.out/'structures_with_fingerprints.parquet')
    (a.out/'excluded.json').write_text(json.dumps(excluded,indent=2))
    hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in a.out.iterdir() if f.name!='BUILD.json'}
    (a.out/'BUILD.json').write_text(json.dumps({'upstream':'https://github.com/MassBank/MassBank-data','commit':actual,'rdkit':rdkit.__version__,'builder_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'spectra':len(spectra),'structures':len(structures),'excluded':len(excluded),'files':hashes,'fingerprint_packbits':'big endian, MACCS padded to byte boundary','reproduction_scope':'documented replacement build; no historical byte-equivalence claim'},indent=2))


if __name__=='__main__':
    main()
