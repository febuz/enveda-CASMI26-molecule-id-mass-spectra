"""Build the user's shared Colab; preserve source workers and clarify measured scope."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).parent;PROJECT=ROOT.parents[1]
def cell(kind,s):
    c={'cell_type':kind,'metadata':{},'source':s.splitlines(True),'id':hashlib.sha256(s.encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    return c
nb=json.loads((PROJECT/'notebooks/casmi26_advanced_ml_gpu_pyspark_polars.ipynb').read_text())
nb['metadata']['colab']={'provenance':[],'name':'CASMI26_GPU_Transformer_Validatie.ipynb','gpuType':'T4'}
nb['metadata']['accelerator']='GPU'
nb['cells'][0]=cell('markdown','''<div style="background:linear-gradient(110deg,#173248,#1d7885);color:white;padding:30px;border-radius:18px"><small>EDWIN HAUWERT · CASMI 2026</small><h1>GPU, transformer en validatie</h1><p>Echte spectra · vaste modellen · meetbare nauwkeurigheid en robuustheid</p></div>

Dit is het gedeelde werknotebook. Kies **Runtime → Change runtime type → T4 GPU**, daarna **Run all**.
De publieke GPU- en transformercontroles hebben geen Kaggle-secret nodig.
Voeg voor de latere private artefacten `KAGGLE_API_TOKEN` toe via Colab Secrets.
Plak geen tokens of wachtwoorden in cellen.

Voor de afzonderlijke accountmodules: open de
[notebookindex](https://colab.research.google.com/drive/1tx7k84YnvCSltcm1jRaKVpjyBpv1gNm1).
Modules 04, 09 en 10 zijn aan develusey@gmail.com toegewezen.

De Kaggle-achtergrondtraining en deze Colab-validatie zijn aparte uitvoeringen.
Een numerieke GPU-check bewijst geen hogere MRR. Modelkeuze blijft gebaseerd op
gegroepeerde ontwikkelvalidatie; bevestigingsmetingen worden niet gebruikt om te kiezen.
''')
code=''
for name in ['spectrum_transformer.py','transformer_gpu_validation.py']:
    code+=f"(PROJECT/{name!r}).write_text({(ROOT/name).read_text()!r})\n"
code+='''TRANSFORMER_OUT=WORK/'transformer_numerics'
subprocess.run([sys.executable,str(PROJECT/'transformer_gpu_validation.py'),'--reference',str(REFERENCE),'--out',str(TRANSFORMER_OUT)],check=True)
show_report(TRANSFORMER_OUT/'transformer_gpu_validation.json')
'''
nb['cells'][11:11]=[cell('markdown','''## Eigen spectrumtransformer · numerieke GPU-controles

De nieuwe encoder gebruikt Fourier-massafeatures, neutral losses, aandacht over
een ongeordende verzameling pieken en gemaskeerde padding. Vergelijk raw peaks,
de DreaMS-head en de hybride. Controleer CPU/GPU-gelijkheid, piekvolgorde, extra
padding en eindige gradiënten. Deze eerste checks gebruiken nog geen getrainde
checkpoint. Kunstmatige bitlabels dienen uitsluitend om de gradiënt te testen;
hier wordt geen identificatie-accuracy gemeten. Iedere worker stopt na de test.
'''),cell('code',code)]
frozen='''# Optional: validate the already-selected trained weights after Kaggle finishes.
state=api.kernels_status('develuse/casmi26-transformer-checkpoint-recovery/2')
value=state.get('status') if isinstance(state,dict) else getattr(state,'status','unknown')
name=str(getattr(value,'name',value)).rsplit('.',1)[-1]
print('Frozen checkpoint recovery version 2:',name)
if name=='COMPLETE':
    TRAINED=WORK/'trained_transformer';TRAINED.mkdir(exist_ok=True)
    api.kernels_output('develuse/casmi26-transformer-checkpoint-recovery/2',path=str(TRAINED),file_pattern=r'(^|/)(dreams.pt|raw.pt|hybrid.pt|frozen_selection.json|transformer_report.json)$',quiet=True)
    selection_path=next(TRAINED.rglob('frozen_selection.json'))
    selection=json.loads(selection_path.read_text());chosen=selection['selected_variant']
    weights=selection_path.parent/selection['checkpoints'][chosen]['file']
    assert hashlib.file_digest(weights.open('rb'),'sha256').hexdigest()==selection['checkpoints'][chosen]['sha256']
    FROZEN_OUT=WORK/'frozen_transformer_numerics'
    subprocess.run([sys.executable,str(PROJECT/'transformer_gpu_validation.py'),'--reference',str(REFERENCE),'--out',str(FROZEN_OUT),'--checkpoint',str(weights),'--variant',chosen],check=True)
    show_report(FROZEN_OUT/'transformer_gpu_validation.json')
else:
    print('Trained-weight parity deferred; no trained-model pass is claimed. Rerun this cell after Kaggle completes.')
'''
nb['cells'][-2:-2]=[cell('markdown','''## Getrainde transformer · dezelfde gewichten op Colab

Download uitsluitend de vastgekozen Kaggle-versie en controleer de checkpoint-hash.
Daarna volgen CPU/GPU- en robuustheidscontroles met dezelfde gemeten-spectrumfixture.
Er wordt geen model opnieuw gekozen of getraind op basis van deze uitkomsten.
De oorspronkelijke training voltooide de modelstappen maar faalde op de laatste
pandas-importcontrole. Recovery versie 2 bewaart en controleert de ongewijzigde
gewichten. Dit herstelt die oorspronkelijke run niet tot een geslaagde test.
Een niet-beschikbare recovery stelt deze Colab-controle expliciet uit.
'''),cell('code',frozen)]
for c in nb['cells']:
    if c['cell_type']=='code':
        s=''.join(c['source']).replace("[FIXTURE,REFERENCE,GPU_OUT,WORK/'synapse',WORK/'sparkling']", "[FIXTURE,REFERENCE,GPU_OUT,WORK/'synapse',WORK/'sparkling',WORK/'transformer_numerics',WORK/'frozen_transformer_numerics']")
        c['source']=s.splitlines(True);c['id']=hashlib.sha256(s.encode()).hexdigest()[:12]
destination=PROJECT/'notebooks/casmi26_shared_colab_gpu_transformer.ipynb';destination.write_text(json.dumps(nb,indent=1))
print(destination)
