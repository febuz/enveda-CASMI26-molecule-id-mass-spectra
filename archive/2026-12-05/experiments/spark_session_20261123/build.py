"""Package identical persistent Spark worker for Kaggle and Colab; no local test execution."""
from pathlib import Path
import ast,hashlib,json,textwrap
ROOT=Path(__file__).resolve().parents[2];BASE=Path(__file__).parent
cells=[]
def add(kind,text):
    text=textwrap.dedent(text).strip()+'\n'
    if kind=='code':ast.parse(text)
    c={'cell_type':kind,'metadata':{},'source':text.splitlines(True),
       'id':hashlib.sha256((kind+text).encode()).hexdigest()[:12]}
    if kind=='code':c.update(execution_count=None,outputs=[])
    cells.append(c)
def pair(md,py):add('markdown',md);add('code',py)
add('markdown','''
    # CASMI26 · werkende PySpark-basis vóór SynapseML en H2O
    Dezelfde Python 3.11 / Spark 3.5.3 / Java 17 werker draait op Kaggle en Colab.
    Eerst testen we de sessie, SQL, Window-functies en de Polars/Arrow/Parquet-brug.
    Er worden **geen modellen getraind, wedstrijdgegevens gelezen of inzendingen gedaan**.
    CPU is voldoende; GPU kiezen maakt Spark SQL niet automatisch GPU-versneld.

    De SparkSession blijft in een aparte Python/JVM-werker actief tussen Colab-cellen.
    Daardoor hoeft pandas niet aanwezig te zijn in het rekenproces, ook als Colab
    zelf het heeft geïnstalleerd. `spark_session.sql(...)` hieronder gebruikt diezelfde
    levende SparkSession; het is een kleine SQL-proxy, geen lokaal Python Spark-DataFrame.
    Alle echte DataFrames en Spark-plannen leven in de geïsoleerde werker.
    Dit is een functionele integratietest, geen MRR-/GPU-snelheidsbewijs.
''')
pair('''
    ## 1 · Runtime en bronbestanden
    Voor deze basis zijn geen Kaggle-sleutel, private datasets of Google Drive-mount nodig.
    De twee bronbestanden bevatten alleen procesopstart en de gegenereerde test.
''','''
    from pathlib import Path
    import sys,os,json,subprocess,time,selectors,hashlib
    if Path('/kaggle/working').exists():
        WORK=Path('/kaggle/working/spark_session')
    elif Path('/content').exists():
        WORK=Path('/content/casmi26_spark_session')
    else:
        raise RuntimeError('Alleen op Kaggle of Colab uitvoeren.')
    WORK.mkdir(exist_ok=True); PROJECT=Path('/tmp/casmi26_spark_source');PROJECT.mkdir(exist_ok=True)
    STOP_AFTER_CHECKS=Path('/kaggle/working').exists()  # Colab blijft interactief; Kaggle sluit de test af.
''')
for name in ['bootstrap.py','session_worker.py']:
    src=(BASE/name).read_text();ast.parse(src)
    parts=[src.splitlines(True)[i:i+45] for i in range(0,len(src.splitlines()),45)]
    for part,lines in enumerate(parts,1):
        add('markdown',f'''### Bronmodule `{name}` · deel {part}/{len(parts)}
Dit schrijft uitsluitend bronregels weg met de IPython-opdracht `%%writefile`.
`-a` voegt het volgende deel toe. De module wordt hier nog niet uitgevoerd.
De bootstrap installeert de runtime; de worker bevat de echte SparkSession,
SQL-, Window- en Parquet/Arrow-controles. Geen modellen of spectra in deze delen.
''')
        cell={'cell_type':'code','metadata':{'casmi_source_file':name},'execution_count':None,'outputs':[],
              'source':('%%writefile '+('-a ' if part>1 else '')+'/tmp/casmi26_spark_source/'+name+'\n'+''.join(lines)).splitlines(True)}
        cell['id']=hashlib.sha256(''.join(cell['source']).encode()).hexdigest()[:12];cells.append(cell)
pair('''
    ## 2 · Dezelfde geïsoleerde runtime installeren
    `uv` maakt een Python 3.11-omgeving. Java 17 komt uit het vastgezette jdk4py-pakket,
    zodat een ontbrekende of andere Java-installatie van de provider geen verrassing is.
    Eerste installatie/downloadtijd wordt apart gemeten. Spark zelf is lokaal met twee
    threads; er wordt geen Azure-cluster gekocht of opgestart.
''','''
    import importlib.util
    spec=importlib.util.spec_from_file_location('spark_bootstrap',PROJECT/'bootstrap.py')
    bootstrap=importlib.util.module_from_spec(spec);spec.loader.exec_module(bootstrap)
    # Houd Python/JDK/pakketcache buiten de gepubliceerde Kaggle-output.
    RUNTIME=Path('/tmp/casmi26_spark_dependencies')
    PYTHON,ENV=bootstrap.prepare(RUNTIME)
    (WORK/'bootstrap_report.json').write_bytes((RUNTIME/'bootstrap_report.json').read_bytes())
    print('Schone werker gereed; volgende cel start de SparkSession.')
''')
pair('''
    ## 3 · Een levende SparkSession starten
    De worker houdt Spark in geheugen tussen opdrachten. Logs gaan naar een apart
    bestand; JSON-antwoorden bevatten het echte application_id en de Java/Spark-versies.
    Een timeout wordt als fout gemeld, niet als geslaagde of CPU/GPU-test verborgen.
''',r'''
    class SparkSessionProxy:
        def __init__(self):
            self.log=(WORK/'spark_worker.stderr.log').open('w')
            self.proc=subprocess.Popen([str(PYTHON),'-u',str(PROJECT/'session_worker.py'),
                                        '--out',str(WORK/'results')],
                                       stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,
                                       text=True,bufsize=1,env=ENV)
        def call(self,op,**kwargs):
            self.proc.stdin.write(json.dumps({'op':op,**kwargs})+'\n');self.proc.stdin.flush()
            selector=selectors.DefaultSelector();selector.register(self.proc.stdout,selectors.EVENT_READ)
            try:
                if not selector.select(timeout=180):
                    raise TimeoutError('Spark gaf geen antwoord; zie spark_worker.stderr.log')
                line=self.proc.stdout.readline()
            finally:selector.close()
            if not line:raise RuntimeError('Spark-werker gestopt; zie stderr-log.')
            result=json.loads(line)
            if not result.get('ok'):raise RuntimeError(result)
            return result
        def sql(self,query):return self.call('sql',query=query)
        def stop(self):
            result=self.call('stop');self.proc.wait(timeout=30);self.log.close();return result
    spark_session=SparkSessionProxy()
    print(json.dumps(spark_session.call('start'),indent=2))
''')
pair('''
    ## 4 · SQL, groepering en Window-functies
    Spark maakt 10.000 deterministische rijen, 37 groepen en een rang per groep.
    We eisen 10.000 rijen en 37 winnaars. De fixture is synthetisch en test software,
    niet chemische nauwkeurigheid. De tabel blijft in dezelfde sessie beschikbaar.
''','''
    print(json.dumps(spark_session.call('sql_check'),indent=2))
    print(json.dumps(spark_session.sql('SELECT bucket, COUNT(*) AS n FROM casmi_fixture GROUP BY bucket ORDER BY bucket LIMIT 5'),indent=2))
''')
pair('''
    ## 5 · Polars, PyArrow en Parquet zonder pandas
    We testen Spark → Parquet → Arrow/Polars → Parquet → Spark, controleren waarden
    en aantallen. Dit is een expliciete schijfbrug, geen claim van zero-copy Spark-IPC.
    Polars ↔ Arrow wordt daarnaast rechtstreeks op tabelgelijkheid gecontroleerd.
    De tijdelijke Python-tabellen worden vrijgegeven; de SparkSession blijft leven.
''','''
    print(json.dumps(spark_session.call('arrow_parquet_check'),indent=2))
    print(json.dumps(spark_session.call('status'),indent=2))
''')
pair('''
    ## 6 · Controleverslag en volgende ML-stap
    Pas wanneer alle drie stappen `passed` zijn, werkt deze basis op deze provider.
    Kaggle- en Colab-resultaten worden afzonderlijk geregistreerd. SynapseML en
    H2O/Sparkling Water zijn nog geen onderdeel van deze basispass. Daarvoor volgen
    aparte installatie-, JVM- en modeltests op dezelfde gecontroleerde databrug.
''','''
    report=json.loads((WORK/'results/spark_session_report.json').read_text())
    assert report['status']=='passed_functional_session'
    assert not report['pandas_imported']
    print(json.dumps(report,indent=2))
    print('Levende sessie blijft beschikbaar voor extra spark_session.sql(...)-cellen.')
''')
pair('''
    ## 7 · Optioneel opruimen na gebruik
    Voer deze cel pas uit als je klaar bent: hij stopt de JVM en maakt caches vrij.
    Kaggle sluit de testsessie na de controle af. Colab laat haar standaard leven,
    ook bij Run all. Gebruik daar `spark_session.stop()` als je klaar bent.
    Het bewijsbestand blijft op de remote schijf staan.
''','''
    if STOP_AFTER_CHECKS:
        print(spark_session.stop())
    else:
        print('Colab SparkSession blijft actief. Sluit later met spark_session.stop().')
''')
nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3'},
    'colab':{'name':'CASMI26_PySpark_Sessie_Basis.ipynb','provenance':[],'toc_visible':True}},'cells':cells}
(ROOT/'notebooks/CASMI26_PySpark_Sessie_Basis.ipynb').write_text(json.dumps(nb,indent=1))
K=BASE/'kaggle';K.mkdir(exist_ok=True)
meta={'id':'develuse/casmi26-pyspark-session-foundation','title':'CASMI26 PySpark session foundation',
      'code_file':'notebook.ipynb','language':'python','kernel_type':'notebook','is_private':True,
      'enable_gpu':False,'enable_tpu':False,'enable_internet':True,
      'dataset_sources':[],'kernel_sources':[],'competition_sources':[]}
(K/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
(K/'notebook.ipynb').write_text(json.dumps(nb,indent=1))
print(json.dumps({'notebook':str(ROOT/'notebooks/CASMI26_PySpark_Sessie_Basis.ipynb'),
                  'cells':len(cells),'kernel':meta['id'],'sha256':hashlib.sha256((K/'notebook.ipynb').read_bytes()).hexdigest()}))
