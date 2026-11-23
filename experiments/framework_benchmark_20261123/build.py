"""Same real-panel backend worker on Kaggle and Colab; bounded CPU diagnostics."""
from pathlib import Path
import ast,hashlib,json,textwrap,sys
ROOT=Path(__file__).resolve().parents[2];BASE=Path(__file__).parent
sources={
 'bootstrap.py':ROOT/'experiments/spark_session_20261123/bootstrap.py',
 'backend.py':BASE/'backend.py',
 **{n:ROOT/'experiments/audit_20261119'/n for n in
    ['analyze_v3.py','analyze_v4.py','selection_guard.py','theory_ranker_dev.py']}}
KERNELS=['casmi26-audit-v4-np-eval','casmi26-audit-v4-np-train','casmi26-audit-v4-fpscore',
         'casmi26-audit-v4-analysis','casmi26-own-prior-fast']


def build(backend):
    cells=[]
    def add(kind,s):
        s=textwrap.dedent(s).strip()+'\n'
        if kind=='code':ast.parse(s)
        c={'cell_type':kind,'metadata':{},'source':s.splitlines(True),'id':hashlib.sha256((kind+s).encode()).hexdigest()[:12]}
        if kind=='code':c.update(execution_count=None,outputs=[])
        cells.append(c)
    def pair(md,py):add('markdown',md);add('code',py)
    add('markdown',f'''# CASMI26 · {backend}: backend- en kwaliteitstest
De pandas-vrije PySpark-basis is op Kaggle én Colab daadwerkelijk gecontroleerd.
Deze vervolgstap gebruikt dezelfde Polars/Parquet/Spark-brug en echte kandidaatfeatures.
Geen verborgen labels, HOLDOUT-evaluatie of officiële inzending. De hergebruikte DEV
is diagnostisch en kan geen nieuwe onafhankelijke generalisatieclaim dragen.
Train/calibratie/DEV-identiteiten blijven gescheiden. Maximaal 200 TRAIN-identiteiten,
40 TRAIN-calibratie-identiteiten en 60 DEV-identiteiten; geen kandidaatcap bij evaluatie.
Drie varianten: Spark GBT-classifier, SynapseML LambdaRank, H2O Sparkling Water AutoML.
Ze zijn nieuwe modeltakken met andere doelen, geen stilzwijgende identieke vervanging.
CPU local[2]; een T4 maakt deze configuratie niet automatisch GPU-versneld.
''')
    pair('''## 1 · Remote werkmap en backend
Deze notebook schrijft grote afhankelijkheden naar /tmp en publiceert uitsluitend
werkresultaten. Op de laptop wordt geen model uitgevoerd. In Colab mag BACKEND
op een andere genoemde tak worden gezet; er wordt niet op de uitvoerscores getuned.
''',f'''
    from pathlib import Path
    import os,sys,json,subprocess,time,hashlib
    BACKEND={backend!r}
    if Path('/kaggle/working').exists():
        WORK=Path('/kaggle/working/framework_benchmark')
        INPUT=Path('/kaggle/input')
    elif Path('/content').exists():
        WORK=Path('/content/casmi26_framework_benchmark')
        INPUT=Path('/content/casmi26_framework_inputs');INPUT.mkdir(exist_ok=True)
    else:raise RuntimeError('Alleen op Kaggle of Colab uitvoeren')
    WORK.mkdir(exist_ok=True);PROJECT=Path('/tmp/casmi26_framework_source');PROJECT.mkdir(exist_ok=True)
    OUT=WORK/BACKEND;OUT.mkdir(exist_ok=True)
    ''')
    for name,path in sources.items():
        s=path.read_text();ast.parse(s);lines=s.splitlines(True)
        for part,i in enumerate(range(0,len(lines),55),1):
            add('markdown',f'''### Bron `{name}` · deel {part}
Deze cel schrijft maximaal 55 bronregels weg en importeert of traint nog niets.
`backend.py` bereidt disjuncte data voor, voert de geselecteerde engine uit en
rapporteert de vaste maatstaven. De overige modules leveren de bevroren features
en de reeds gecontroleerde pakketbootstrap. Alle modellen draaien in de aparte worker.
''')
            text='%%writefile '+('-a ' if part>1 else '')+'/tmp/casmi26_framework_source/'+name+'\n'+''.join(lines[i:i+55])
            cells.append({'cell_type':'code','metadata':{},'execution_count':None,'outputs':[],
                          'source':text.splitlines(True),'id':hashlib.sha256(text.encode()).hexdigest()[:12]})
    pair('''## 2 · Inputassets: alleen onze eigen kandidaatpanels
Op Kaggle zijn de vijf eigen outputbronnen al gekoppeld. In Colab halen we alleen
de benodigde panelen, fingerprintscores, configuratie, drie rankers en prior op.
Het token komt uit Colab Secrets en wordt niet geprint. Trainings- en testlabels
van de competitie zelf worden niet gedownload. De bestaande gelabelde DEV-panels
worden alleen diagnostisch geëvalueerd; AutoML ziet geen DEV-labels bij selectie.
''','''
    if not Path('/kaggle/working').exists():
        subprocess.run([sys.executable,'-m','pip','install','-q','kaggle','six'],check=True)
        if not os.environ.get('KAGGLE_API_TOKEN','').strip():
            from google.colab import userdata
            os.environ['KAGGLE_API_TOKEN']=userdata.get('KAGGLE_API_TOKEN').strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        api=KaggleApi();api.authenticate()
        patterns={
         'casmi26-audit-v4-np-eval':r'(panels/.*\.parquet|v3_report_eval\.json)$',
         'casmi26-audit-v4-np-train':r'(panels/.*\.parquet|v3_report_train\.json)$',
         'casmi26-audit-v4-fpscore':r'(fp_features_(eval|train)\.parquet|fp_score_report\.json)$',
         'casmi26-audit-v4-analysis':r'(final_config\.json|Rplusfp/(features\.json|classmixed_ranker_seed.*\.txt))$',
         'casmi26-own-prior-fast':r'own_pool_popularity\.csv$'}
        for slug,pattern in patterns.items():
            folder=INPUT/slug;folder.mkdir(exist_ok=True)
            marker=folder/'_download_passed.json'
            if not marker.exists():
                files,_=api.kernels_output('develuse/'+slug,path=str(folder),file_pattern=pattern,quiet=True,page_size=100)
                if not files:raise RuntimeError('Benodigde input niet gevonden: '+slug)
                marker.write_text(json.dumps({'kernel':slug,'files':len(files)}))
    def pin(filename,slug):
        hits=[p for p in INPUT.rglob(filename) if slug in str(p)]
        if len(hits)!=1:raise RuntimeError(f'{filename} in {slug}: verwacht 1, vond {len(hits)}')
        return hits[0]
    EVAL=pin('v3_report_eval.json','np-eval').parent
    TRAIN=pin('v3_report_train.json','np-train').parent
    FP=pin('fp_score_report.json','fpscore').parent
    RK=pin('final_config.json','v4-analysis').parent
    POP=pin('own_pool_popularity.csv','prior-fast')
    print('Inputpaden geverifieerd; geen nieuwe wedstrijdlabels geladen.')
    ''')
    pair('''## 3 · De bestaande runtime uitbreiden met precies deze backend
Python 3.11, Spark 3.5.3 en Java 17 blijven vastgezet. We voegen LightGBM toe voor
de referentie en alleen de gekozen backendpakketten. pandas wordt niet geïnstalleerd.
SynapseML/H2O halen hun JVM-artifact op bij de eerste Spark-start; ook die tijd telt
mee. Een CPU native library wordt als CPU-test gerapporteerd, niet als GPU-test.
''','''
    import importlib.util
    spec=importlib.util.spec_from_file_location('bootstrap_backend',PROJECT/'bootstrap.py')
    bootstrap=importlib.util.module_from_spec(spec);spec.loader.exec_module(bootstrap)
    PYTHON,ENV=bootstrap.prepare(Path('/tmp/casmi26_backend_runtime')/BACKEND)
    extra=['lightgbm==4.6.0','scikit-learn==1.6.1']
    if BACKEND=='synapse':extra+=['synapseml==1.1.3']
    if BACKEND=='sparkling':extra+=['h2o_pysparkling_3.5==3.46.0.6.post1','h2o==3.46.0.6']
    subprocess.run(['uv','pip','install','--python',str(PYTHON),*extra],env=ENV,check=True)
    if BACKEND=='sparkling':
        ENV['JAVA_TOOL_OPTIONS']=(ENV.get('JAVA_TOOL_OPTIONS','')+' --add-exports=java.base/sun.net.www.protocol.http=ALL-UNNAMED').strip()
    print('Backendruntime geconfigureerd:',BACKEND)
    ''')
    pair('''## 4 · Begrensde modelproef en tijdmetingen
De PySpark GBT krijgt 50 iteraties; SynapseML 80 LambdaRank-iteraties; H2O maximaal
drie modellen en 180 seconden AutoML met TRAIN-calibratie. De totale workerlimiet
is 40 minuten inclusief JVM-opstart, voorbereiding en herhaalde scoring. De drie
bevroren R+fp-modellen vormen de referentie. We meten zes scoringrondes en bewaren
vijf warme tijden. Spark-tijden omvatten Parquet-uitvoer en teruglezen; native
LightGBM-tijden zijn in-memory. Dat verschil staat expliciet in het verslag.
''','''
    args=[str(PYTHON),'-u',str(PROJECT/'backend.py'),'--backend',BACKEND,'--eval',str(EVAL),
          '--train',str(TRAIN),'--fp',str(FP),'--rankers',str(RK),'--pop',str(POP),'--out',str(OUT)]
    start=time.monotonic()
    with (OUT/'worker.log').open('w') as log:
        result=subprocess.run(args,env=ENV,stdout=log,stderr=subprocess.STDOUT,timeout=2400)
    print((OUT/'worker.log').read_text()[-7000:])
    if not (OUT/'backend_report.json').exists():
        raise RuntimeError('Werker leverde geen verslag; controleer worker.log')
    report=json.loads((OUT/'backend_report.json').read_text())
    print(json.dumps(report,indent=2))
    if result.returncode!=0:raise RuntimeError('Backendtest mislukt; het foutverslag blijft bewaard.')
    ''')
    pair('''## 5 · Kwaliteit, RMSE en robuustheid lezen
Het verslag splitst MRR@25, top-1, kandidaatdekking en kandidaat-binaire RMSE uit
naar klasse en clean/perturbed. Deze RMSE gebruikt de expliciet beschreven softmax
van kandidaatscores; hij is geen fingerprint-RMSE en bewijst geen kanskalibratie.
Een vaste 80/20-blend is vooraf gedefinieerd. De paired CI groepeert op identiteit.
Een diagnostische DEV-winst promoveert niets en voorspelt geen leaderboard-score.
Modellen en ruwe panelen blijven op de remote runtime; download alleen het kleine verslag.
''','''
    assert report['status']=='passed_diagnostic'
    assert not report['pandas_imported']
    print(json.dumps({'backend':BACKEND,'candidate_delta':report['candidate_delta'],
                      'fixed_blend_delta':report['blend_delta'],'seconds':report['seconds']},indent=2))
    if Path('/content').exists():
        from google.colab import files
        files.download(str(OUT/'backend_report.json'))
    ''')
    return {'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3'},
            'colab':{'name':'CASMI26_Spark_Synapse_H2O_Backendtests.ipynb','provenance':[],'toc_visible':True}},'cells':cells}


for requested in (sys.argv[1:] or ['spark','synapse','sparkling']):
    mode=requested.removesuffix('-v2')
    assert mode in ['spark','synapse','sparkling']
    folder=BASE/'kaggle'/('casmi26-backend-'+mode+'-23nov'+('-v2' if requested.endswith('-v2') else ''));folder.mkdir(parents=True,exist_ok=True)
    notebook=build(mode);(folder/'notebook.ipynb').write_text(json.dumps(notebook,indent=1))
    meta={'id':'develuse/'+folder.name,'title':'CASMI26 backend '+requested+' 23nov',
          'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
          'enable_gpu':False,'enable_tpu':False,'enable_internet':True,'dataset_sources':[],
          'kernel_sources':['develuse/'+k for k in KERNELS],'competition_sources':[]}
    (folder/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
    print(meta['id'])
(ROOT/'notebooks/CASMI26_Spark_Synapse_H2O_Backendtests.ipynb').write_text(json.dumps(build('synapse'),indent=1))
