"""Explain the shared Colab; keep historical results separate from live tests."""
from pathlib import Path
import ast,hashlib,json,runpy
BASE=Path(__file__).parent
ROOT=BASE.parents[1]
def cell(kind,text):
    c={'cell_type':kind,'metadata':{},'id':hashlib.sha256(text.encode()).hexdigest()[:12],'source':text.splitlines(True)}
    if kind=='code':ast.parse(text);c.update(execution_count=None,outputs=[])
    return c
def main():
    runpy.run_path(str(ROOT/'experiments/campaign_20261116/make_shared_colab.py'),run_name='__main__')
    path=ROOT/'notebooks/casmi26_shared_colab_gpu_transformer.ipynb';nb=json.loads(path.read_text())
    explanation='''## Wat de modellen doen

| Methode | Invoer en uitvoer | Wat testen we? |
| --- | --- | --- |
| **DreaMS** | Voorgetrainde spectrumtransformer: piekmassa en intensiteit naar 1.024 kenmerken | Vaste model-SHA, echte CUDA-inferentie, CPU/GPU-pariteit, batchvolgorde, geheugen en snelheid. Ondersteunde positieve [M+H]+-spectra. |
| **Eigen transformer** | Twee attentionlagen over ongeordende pieken naar 2.048 fingerprintkansen | Raw-, DreaMS-head- en hybridevariant: padding, piekvolgorde, eindige gradiënten en CPU/GPU-pariteit. Kunstmatige bitlabels testen alleen de gradiënt. |
| **LightGBM / SynapseML** | 23 chemische/spectrale kandidaatkenmerken naar rangschikkingsscore | Optionele native PySpark/Arrow-koppeling, gegroepeerde fit en export. CPU-backend binnen de T4-runtime; geen Azure-cluster. |
| **H2O Sparkling Water** | Dezelfde kandidaatkenmerken naar AutoML-score en ensemblekanaal | Optionele Spark/H2O-koppeling en MOJO-pariteit. Eerder getest: twee XGBoost-modellen, GLM en GBM. CPU-backend. |
| **Zachte specialisten en fusie** | Spectrale regimes naar combinatie van globale en specialistische rankers | Softmax, reciprocal-rank fusion, rank-power en begrensde z-scores. Regimes zijn geen bewezen chemische klassen. De 1.536-configuratierun staat apart op Kaggle. |

**MRR@25** beloont de positie van de eerste correcte structuur. Top-1-accuratie
telt correcte eerste keuzes. RMSE vereist een benoemde kansvoorspelling; het
is geen SMILES-afstand. GPU-pariteit bewijst dezelfde berekening, geen hogere
chemische accuratie. MIST en GLACIER zijn nog niet volledig geïntegreerd.
Bron: [DreaMS-publicatie](https://www.nature.com/articles/s41587-025-02663-3).
'''
    reference='''## Eerder gemeten op Kaggle — geen resultaten van deze Colab-sessie

| Evaluatie | Referentie | Kandidaat | Betekenis |
| --- | ---: | ---: | --- |
| 332 externe identiteiten: MRR | 0,283401 | 0,296368 | Specialisten: +4,58% relatief; hergebruikte externe set |
| Dezelfde set: top-1 | 21,69% | 23,80% | 72 naar 79 correcte eerste keuzes |
| Geneste 156-identiteitenevaluatie: MRR | 0,579989 | 0,612596 | Verschil +0,032608; 95%-interval bevat nul |
| Dezelfde geneste evaluatie: top-1 | 44,87% | 49,36% | 70 naar 77 correct; externe bevestiging nodig |

Alle **1.536 configuraties** zijn op Kaggle geëvalueerd: 216 CPU-rankerfits
(75,22 s), daarna CUDA-fusie/rangschikking op Tesla T4 (49,74 s). Caches en fits
zijn gedeeld. Dit zijn geen 1.536 nieuwe architecturen. De beste losse
ontwikkelrij (MRR 0,644173) is selectiegevoelig en geen bevestigde accuratie.
[Kaggle-run](https://www.kaggle.com/code/develuse/casmi26-1536-nested-gpu-configurations).

**RMSE-verlaging is niet aangetoond**: een vergelijkbare oude meting ontbreekt.
Officiële inzendingen hebben API-status COMPLETE maar nog lege scorevelden.
De live-tests hieronder schrijven eigen receipts; deze tabel is alleen context.
'''
    nb['cells'][1:1]=[cell('markdown',explanation),cell('markdown',reference)]
    private='''# Optional private phases; public GPU tests need no Kaggle secret.
RUN_PRIVATE_TESTS=False
private_token=os.environ.get('KAGGLE_API_TOKEN')
if not private_token:
    try:
        from google.colab import userdata
        private_token=userdata.get('KAGGLE_API_TOKEN')
    except Exception:
        private_token=None
if private_token:
    os.environ['KAGGLE_API_TOKEN']=private_token
    if importlib.util.find_spec('kaggle') is None:
        subprocess.run([sys.executable,'-m','pip','install','--quiet','kaggle','six'],check=True)
    from kaggle.api.kaggle_api_extended import KaggleApi
    api=KaggleApi();api.authenticate();PRIVATE=WORK/'private_inputs';PRIVATE.mkdir(exist_ok=True)
    api.kernels_output('develuse/casmi26-fragment-ablation-and-audit',path=str(PRIVATE),file_pattern=r'(^|/)(pairs.parquet|experimental_ranker.txt|frozen_selection.json)$',quiet=True)
    ABLATION=next(PRIVATE.rglob('pairs.parquet')).parent
    RUN_PRIVATE_TESTS=True
    print('Private feature table located. No secret value is printed.')
else:
    print('NOT RUN: private phases. Add KAGGLE_API_TOKEN in Colab Secrets to run them; the public GPU demo remains independent.')
del private_token
'''
    for c in nb['cells']:
        if c['cell_type']!='code':continue
        s=''.join(c['source'])
        if '# Only the Spark model tests below need the private Kaggle feature table.' in s:s=private
        elif any(m in s for m in ["SYNAPSE=WORK/",'show_report(SYNAPSE/',"SPARKLING=WORK/",'show_report(SPARKLING/',"state=api.kernels_status("]):
            s='if RUN_PRIVATE_TESTS:\n'+''.join('    '+line+'\n' for line in s.splitlines())+"else:\n    print('NOT RUN: optional private phase; no pass claimed.')\n"
        if "WORK=Path('/content/casmi26_advanced')" in s:s+='\nRUN_PRIVATE_TESTS=False\n'
        ast.parse(s);c['source']=s.splitlines(True);c['id']=hashlib.sha256(s.encode()).hexdigest()[:12]
    summary='''## Bewijs van deze uitvoering

Deze laatste tabel leest uitsluitend hier geschreven receipts. Ontbrekende
bestanden zijn NOT RUN. Historische Kaggle-resultaten tellen niet als
Colab-tests. Fouten en niet-uitgevoerde privéstappen blijven zichtbaar.
'''
    show='''checks=[('DreaMS CUDA',WORK/'gpu_tests/gpu_stress_report.json'),('Eigen transformer',WORK/'transformer_numerics/transformer_gpu_validation.json'),('SynapseML CPU in T4',WORK/'synapse/backend_report.json'),('H2O CPU in T4',WORK/'sparkling/backend_report.json'),('Vaste checkpoint',WORK/'frozen_transformer_numerics/transformer_gpu_validation.json')]
rows=[]
for label,file in checks:
    receipt=json.loads(file.read_text()) if file.exists() else {}
    rows.append({'test':label,'status':receipt.get('status','NOT RUN'),'hardware':receipt.get('gpu_name',receipt.get('hardware','CPU or not run')),'seconds':receipt.get('seconds','')})
body=''.join('<tr>'+''.join('<td style="padding:9px;border-bottom:1px solid #ddd">'+html.escape(str(row[k]))+'</td>' for k in ['test','status','hardware','seconds'])+'</tr>' for row in rows)
display(HTML('<table style="font:14px Arial;text-align:left"><tr><th>Test</th><th>Status</th><th>Hardware</th><th>Seconden</th></tr>'+body+'</table>'))
(WORK/'live_demo_receipt.json').write_text(json.dumps({'provider':'Colab' if Path('/content').exists() else 'other','checks':rows,'identification_accuracy_measured_in_demo':False,'official_submission_made':False},indent=2))
del rows,body
gc.collect()
'''
    nb['cells'].extend([cell('markdown',summary),cell('code',show)])
    nb['metadata']['colab']['name']='CASMI26_Uitleg_Modellen_en_GPU_Bewijs.ipynb'
    path.write_text(json.dumps(nb,indent=1))
    for c in nb['cells']:
        if c['cell_type']=='code':assert c['execution_count'] is None and not c['outputs']
    print(json.dumps({'path':str(path),'cells':len(nb['cells']),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'executed_on_colab':False}))
if __name__=='__main__':main()

