from pathlib import Path
import json,hashlib,time
import pandas as pd,pyarrow.parquet as pq
ROOT=Path(__file__).parent;out=ROOT/'assets';out.mkdir(exist_ok=True)
start=time.perf_counter()
f=Path('/Users/develuse/Downloads/CASMI2026/train.parquet')
d=pq.read_table(f,columns=['normalized_smiles','inchikey14','molecular_formula','ionization_mode','ingest_lib']).to_pandas()
cat=d.drop_duplicates('inchikey14')[['normalized_smiles','inchikey14','molecular_formula']].copy()
cat.columns=['smiles','raw_key','formula'];cat['source']='competition_training'
cat.to_parquet(out/'training_candidate_catalog.parquet',index=False)
counts=d.groupby(['ingest_lib','ionization_mode']).size().reset_index(name='spectra')
counts.to_csv(out/'training_source_counts.csv',index=False)
(out/'LICENSES.txt').write_text('Component-specific rights apply.\nNew project code: MIT.\nCompetition training derivatives: retain original source terms and CASMI host clarification in discussion 745072.\nCOCONUT November 2026 (when included): CC0-1.0.\nNo competition test data or test labels are included.\nNIST data and NIST-derived weights are excluded.\n')
provenance={'version':1,'stage':'candidate catalog and reproducible preparation; model assets follow in later versions',
 'training_spectra':len(d),'training_raw_structure_keys':len(cat),'metric_canonicalization':'raw_key is NOT the tautomer-canonical metric key; done by inference code',
 'sources':[{'name':'CASMI26 training','url':'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/data',
 'host_clarification':'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/745072'}],
 'contains_test_data':False,'contains_credentials':False,'seconds_build':time.perf_counter()-start,'files':{}}
for x in out.iterdir():
 if x.is_file():provenance['files'][x.name]={'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()}
(out/'manifest.json').write_text(json.dumps(provenance,indent=2))
(out/'dataset-metadata.json').write_text(json.dumps({'title':'CASMI26 develuse Ensemble Assets','id':'develuse/casmi26-ensemble-assets',
 'licenses':[{'name':'other'}],'subtitle':'Versioned candidate catalogs, sparse spectra and reproducible ensemble experiments',
 'description':'Private preparation assets for Enveda CASMI 2026. Version 1 contains the training structure index and source counts; subsequent versions add COCONUT, sparse spectral references, models and validation. GPU development is performed in Google Colab; Kaggle is used for offline compatibility and competition inference. Source-specific rights are retained in LICENSES.txt. No hidden test data, answers, or credentials are included.'},indent=2))
print(json.dumps({'rows':len(cat),'files':list(provenance['files']),'seconds':time.perf_counter()-start}))
