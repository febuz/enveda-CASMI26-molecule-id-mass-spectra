"""Generate pinned model preparation and spectrum-only MIST functional test.

All weights, cache extraction and inference stay on Kaggle. No local tests.
"""
from pathlib import Path
import json
from make_integration_notebooks import ROOT,save,md,code,bootstrap,source_writer

prepare=r'''from pathlib import Path
import requests,hashlib,json,time,torch
OUT=Path('/kaggle/working');t=time.monotonic()
SOURCE_REV='48e339be6535546c87ba4f6b81a0f787c2e4ac40'
specs=[('mist_source.zip',f'https://api.github.com/repos/coleygroup/MIST/zipball/{SOURCE_REV}',None),
 ('mist_msg_noaug.ckpt','https://zenodo.org/api/records/23303289/files/mist_msg_noaug.ckpt/content','80594e4dfd82d15fb32a3b186e686b6b'),
 ('glacier_msg.ckpt','https://zenodo.org/api/records/23303289/files/glacier_msg.ckpt/content','66bb00aaa652a21cca94e254b38554e5'),
 ('msg_compact.tar.gz','https://zenodo.org/api/records/23303289/files/msg_compact.tar.gz/content','13e86837ee49ea81e15f3d096cc636ec')]
files=[]
for name,url,expected in specs:
 sha=hashlib.sha256();md5=hashlib.md5();p=OUT/name
 with requests.get(url,stream=True,timeout=120) as r:
  r.raise_for_status()
  with p.open('wb') as f:
   for block in r.iter_content(8*1024*1024):
    if block:f.write(block);sha.update(block);md5.update(block)
 if expected:assert md5.hexdigest()==expected, name+' upstream checksum mismatch'
 files.append({'name':name,'url':url,'bytes':p.stat().st_size,'sha256':sha.hexdigest(),'upstream_md5':expected})
 print(name,p.stat().st_size,flush=True)
report={'status':'prepared','source_repository':'coleygroup/MIST','source_revision':SOURCE_REV,
 'weight_source':'https://zenodo.org/records/23303289','license':'MIT','training_variant':'MassSpecGym no synthetic augmentation',
 'host_permission':'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/742991',
 'glacier_host_permission':'https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/discussion/744338',
 'files':files,'seconds':time.monotonic()-t,'model_forward_tested':False,'gpu_used':False}
(OUT/'mist_artifact_manifest.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
'''
save('casmi26-msg-model-artifact-preparation','CASMI26 MSG model artifact preparation',[
 md('# Prepare official MassSpecGym MIST / GLACIER artifacts\n\nCPU preparation on Kaggle only. Original source commit and upstream checksums are pinned. Weights and caches stay on Kaggle. This is not training and does not establish model quality.'),code(prepare)],internet=True)

run=r'''import zipfile,tarfile,hashlib,time,numpy as np,torch
start=time.monotonic();INPUT=next(Path('/kaggle/input').rglob('mist_artifact_manifest.json')).parent
manifest=json.loads((INPUT/'mist_artifact_manifest.json').read_text())
for item in manifest['files']:
 p=INPUT/item['name'];assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==item['sha256']
SOURCE=WORK/'mist_source';SOURCE.mkdir(exist_ok=True)
with zipfile.ZipFile(INPUT/'mist_source.zip') as z:
 for name in z.namelist():
  if not (SOURCE/name).resolve().is_relative_to(SOURCE.resolve()):raise ValueError('Unsafe archive path')
 z.extractall(SOURCE)
source_root=next(SOURCE.iterdir());sys.path[:0]=[str(WORK/'pinned'),str(source_root/'src')]
CACHE=WORK/'compact_cache';CACHE.mkdir(exist_ok=True)
with tarfile.open(INPUT/'msg_compact.tar.gz') as tar:tar.extractall(CACHE,filter='data')
cache=next(p.parent for p in CACHE.rglob('manifest.json') if p.parent.name=='val')
from mist.data.input_signal import SpectrumOnlyDataset,collate_spectrum_only
from mist.models.scaled_mist import ScaledMIST
torch.set_num_threads(2)
checkpoint=torch.load(INPUT/'mist_msg_noaug.ckpt',map_location='cpu',weights_only=False)
model=ScaledMIST(**checkpoint['config']['model']);model.load_state_dict(checkpoint['ema_model'],strict=True);model.eval()
dataset=SpectrumOnlyDataset(cache)
loader=torch.utils.data.DataLoader(dataset,batch_size=8,shuffle=False,num_workers=0,collate_fn=collate_spectrum_only)
batch=next(iter(loader));row_ids=batch.pop('row_indices').numpy()
ts=time.monotonic()
with torch.inference_mode():pred,_=model(batch);repeat,_=model(batch)
seconds=time.monotonic()-ts;values=pred.float().cpu().numpy()
assert values.shape==(len(row_ids),4096) and np.isfinite(values).all()
assert ((values>=0)&(values<=1)).all() and torch.allclose(pred,repeat,atol=1e-7)
# SpectrumOnlyDataset opens only spectrum arrays and names, not fingerprints.
# This checks public MSG cached inputs, NOT CASMI raw-spectrum featurization.
np.save(WORK/'mist_functional_fingerprints.npy',values,allow_pickle=False)
glacier=torch.load(INPUT/'glacier_msg.ckpt',map_location='cpu',weights_only=False,mmap=True)
assert {'state_dict','hyper_parameters'}<=set(glacier)
report={'status':'passed','platform':'kaggle_cpu','internet_required_at_inference':False,'gpu_used':False,
 'model':'MIST MSG noaug','source_revision':manifest['source_revision'],'fingerprint_shape':list(values.shape),
 'prediction_range':[float(values.min()),float(values.max())],'repeat_consistent':True,
 'two_forward_seconds':seconds,'cached_validation_spectra':len(dataset),'input_target_fingerprints_used':False,
 'casmi_raw_spectrum_featurizer_tested':False,'candidate_ranking_quality_measured':False,
 'glacier_checkpoint_format_verified':True,'glacier_forward_tested':False,
 'seconds':time.monotonic()-start,'colab_tested':False,'production_promoted':False,
 'warning':'Functional test on publisher MSG spectrum-only cache. No CASMI MRR improvement or formula inference claim.'}
(WORK/'mist_functional_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
'''
save('casmi26-mist-msg-offline-functional-test','CASMI26 MIST MSG offline functional test',[
 md('# MIST MSG offline functional test\n\nOne small batch with official pretrained MIST weights and public MassSpecGym validation spectrum features. Target fingerprint arrays are not read. Separately verifies GLACIER checkpoint format, not its forward pass. Raw CASMI formula/fragment featurization, ensemble quality and Colab parity remain pending.'),
 code(source_writer({})),code(bootstrap),code(run)],datasets=['develuse/casmi26-ensemble-assets'],kernels=['develuse/casmi26-msg-model-artifact-preparation'])

if __name__=='__main__':print('Two remote MIST notebooks generated.')
