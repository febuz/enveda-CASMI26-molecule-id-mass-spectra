"""Generate an explained Colab from the frozen V14 source, without local inference."""
from pathlib import Path
import ast
import hashlib
import json
import textwrap

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'experiments/final_notebook/kaggle/casmi26-h1-pcp300/notebook.ipynb'
OUT = ROOT / 'notebooks/CASMI26_V14_Voorspelling_Stap_voor_Stap.ipynb'
nb = json.loads(SOURCE.read_text())
modules = {}
for node in ast.walk(ast.parse(''.join(nb['cells'][2]['source'])+'\n'+''.join(nb['cells'][4]['source']))):
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'write_text' and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
            and isinstance(node.func.value, ast.BinOp)
            and isinstance(node.func.value.right, ast.Constant)):
        modules[node.func.value.right.value] = node.args[0].value
assert 'casmi_final.py' in modules
policy_tree=ast.parse(''.join(nb['cells'][4]['source']))
registry_node=next(node for node in policy_tree.body if isinstance(node,ast.Assign)
                   and any(isinstance(t,ast.Name) and t.id=='source_registry' for t in node.targets))
modules['source_registry.json']=json.dumps(ast.literal_eval(registry_node.value),indent=2)+'\n'
original = modules['casmi_final.py']
hook = '''
def _walk_trace(out, mid, spectra, m, panel, models, cfg, rank, pop, score, dmax):
    # Observation only: no assignment to production scoring arrays or model state.
    tr = out/'walkthrough'; tr.mkdir(exist_ok=True)
    n = len(m['records'])
    cols = {'candidate_index': np.arange(n),
            'smiles': [r['output_smiles'] for r in m['records']],
            'key': [r['key'] for r in m['records']],
            'origin': ['PubChem' if r.get('pubchem') else 'NP-expansie' if r.get('expansion') else 'catalogus' for r in m['records']],
            'raw_rank': np.asarray(rank), 'prior': np.zeros(n) if pop is None else np.asarray(pop),
            'z_rank': (rank-rank.mean())/(rank.std()+1e-9),
            'final_score': np.asarray(score), 'library_dmax': np.asarray(dmax)}
    for name, values in panel.items():
        arr = np.asarray(values)
        if arr.ndim == 1 and len(arr) == n and arr.dtype.kind in 'biuf':
            cols['feature__'+name] = arr
    x = np.stack([panel[c] for c in cfg['features']], 1).astype(np.float32)
    for i, model in enumerate(models):
        cols['seed_'+str(i)] = model.predict(x)
    pl.DataFrame(cols).write_parquet(tr/'candidates.parquet')
    pl.DataFrame(spectra).write_parquet(tr/'spectra.parquet')
    (tr/'context.json').write_text(json.dumps({'molecule_id':mid, 'neutral_mass':m['mass'],
        'candidates':n, 'features':cfg['features'], 'winner':cfg['winner'],
        'w_pop':cfg.get('w_pop',0.), 'fit_calls':0, 'truth_read':False}, indent=2))

'''
anchor = '            out = []; keys = []; seen = set(); first = None; idx = []'
call = "            if not over:\n                _walk_trace(a.out, mid, spectra, m, panel, models, cfg, rank, pop, score, dmax)\n"
assert original.count(anchor) == 1
instrumented = original.replace(anchor, call+anchor)
instrumented = instrumented.replace("if __name__ == '__main__':", hook+"if __name__ == '__main__':")
# Mechanical proof that removal of our observation-only additions restores the exact AST.
tree = ast.parse(instrumented)
class RemoveTrace(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        if node.name == '_walk_trace':
            return None
        return self.generic_visit(node)
    def visit_If(self, node):
        if (len(node.body) == 1 and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Call)
                and isinstance(node.body[0].value.func, ast.Name)
                and node.body[0].value.func.id == '_walk_trace'):
            return None
        return self.generic_visit(node)
assert ast.dump(RemoveTrace().visit(tree), include_attributes=False) == ast.dump(ast.parse(original), include_attributes=False)
modules['casmi_final.py'] = instrumented
cells = []
def md(s):
    cells.append({'cell_type':'markdown', 'metadata':{}, 'source':textwrap.dedent(s).strip().splitlines(True)})
def code(s, hidden=False):
    s = textwrap.dedent(s).strip()+'\n'; ast.parse(s)
    cells.append({'cell_type':'code','metadata':{'cellView':'form'} if hidden else {},
                  'execution_count':None,'outputs':[],'source':s.splitlines(True)})
def pair(explanation, source):
    md(explanation); code(source)

md(r'''
    # CASMI26 · van massaspectrometrie naar een gerangschikte structuurvoorspelling
    **Edwin Hauwert · V14/PCP300 · toegelichte Colab · 23 november 2026**

    Deze notebook volgt één werkelijk spectrum door de bevroren V14-rekenketen.
    Hij laat de tussenresultaten zien, niet alleen een eindbestand. Eerst berekenen
    we één volledige voorspelling en leggen de tussenstappen vast. Daarna bekijken
    we die stappen afzonderlijk. Alle codeblokken hebben een voorafgaande uitleg.

    **Status bij aanmaak:** broncode en notebookstructuur gecontroleerd; deze nieuwe
    Colab is nog niet uitgevoerd. Er zijn daarom geen verzonnen uitvoerresultaten.
    Een eerdere Kaggle-score is geen resultaat van deze Colab-sessie.

    **Leesroute:** 1–5 voorbereiding → 6 één volledige inferentie → 7–14 de
    voorspelling uit elkaar halen → 15–17 controles, bewijs en opruimen.

    `MS/MS + adduct → neutrale massa → catalogus / NP / PubChem → fragment- en
    bibliotheekkenmerken + neurale fingerprint → 3× LambdaRank → prior →
    metric-deduplicatie → top 25 SMILES`

    Selecteer bij voorkeur **Runtime → Change runtime type → T4** in Colab.
    De GPU versnelt alleen de ondersteunde CUDA-bibliotheekzoekstap. De huidige
    FPNet-implementatie en LightGBM-rankers rekenen op CPU; T4 selecteren maakt
    ze niet vanzelf GPU-modellen. Deze notebook traint niet en dient niets in.
''')
pair('''
    ## 1 · Werkmap, begrenzing en herkomst
    We werken uitsluitend in de Colab-runtime, nooit op de laptop. Standaard kiezen
    we het lexicografisch eerste molecule_id, vóór het bekijken van de voorspelling.
    Dat is een reproduceerbare demonstratiekeuze, geen selectie op een goed antwoord.
    Eén molecuul kan meerdere spectra met verschillende energie/adducten hebben.
    De maximale inferentietijd is twee uur; downloaden en installatie tellen apart.
''', '''
    from pathlib import Path
    import os, sys, json, hashlib, subprocess, time, gc, shutil
    if not Path('/content').exists():
        raise RuntimeError('Voer deze notebook in Google Colab uit; geen lokale modeltests.')
    WORK = Path('/content/casmi26_walkthrough'); WORK.mkdir(exist_ok=True)
    PROJECT = WORK/'project'; PROJECT.mkdir(exist_ok=True)
    INPUT = WORK/'input'; INPUT.mkdir(exist_ok=True)
    OUTPUT = WORK/'output'; OUTPUT.mkdir(exist_ok=True)
    MOLECULE_ID = None  # None = eerste ID; nooit kiezen op grond van verborgen waarheid.
    REQUIRE_GPU = True
    INFERENCE_SECONDS = 7200
    MAX_DOWNLOAD_GIB = 35
    started = time.time()
    def sha(path):
        with Path(path).open('rb') as stream:
            return hashlib.file_digest(stream,'sha256').hexdigest()
    print({'status':'voorbereiding','local_training':False,'submission':False})
''')
pair('''
    ## 2 · Pakketten en veilige Kaggle-toegang
    De sleutel komt alleen uit Colab Secrets (`KAGGLE_API_TOKEN`) of de omgeving.
    We printen de sleutel niet, gebruiken geen wachtwoorden en schrijven hem niet
    naar Drive. Er wordt geen strenge zelfbedachte tokenregex toegepast. De API
    beoordeelt of het token geldig is. Voor de private eigen assets moet hetzelfde
    Kaggle-account toegang hebben; de wedstrijdregels moeten al geaccepteerd zijn.
    Polars/Arrow verwerken tabellen. De rekenwerker is apart van de Colab-interface,
    zodat diens eventueel aanwezige pandas geen onderdeel van onze rekenketen wordt.
''', '''
    subprocess.run([sys.executable,'-m','pip','install','-q','kaggle','six','polars','pyarrow',
                    'numpy','scipy','lightgbm','matplotlib'],check=True)
    import polars as pl
    import numpy as np
    from IPython.display import display, Markdown
    if not os.environ.get('KAGGLE_API_TOKEN','').strip():
        from google.colab import userdata
        try:
            os.environ['KAGGLE_API_TOKEN'] = userdata.get('KAGGLE_API_TOKEN').strip()
        except Exception:
            raise RuntimeError('Geef dit notebook toegang tot Colab Secret KAGGLE_API_TOKEN.') from None
    if not os.environ.get('KAGGLE_API_TOKEN','').strip():
        raise RuntimeError('KAGGLE_API_TOKEN is leeg.')
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi()
    try:
        api.authenticate()
    except (Exception, SystemExit):
        raise RuntimeError('Kaggle-authenticatie mislukt. Controleer het Secret en accounttoegang.') from None
    GPU_INFO = subprocess.run(['nvidia-smi','--query-gpu=name,memory.total','--format=csv,noheader'],
                              capture_output=True,text=True).stdout.strip() if shutil.which('nvidia-smi') else ''
    print({'kaggle_authenticated':True,'gpu':GPU_INFO or 'niet beschikbaar'})
    if REQUIRE_GPU and not GPU_INFO:
        raise RuntimeError('Selecteer T4 in Runtime-instellingen en voer opnieuw uit.')
''')
md('''
    ## 3 · De rekenbron begrijpen en in kleine delen klaarzetten
    Dit hoofdstuk bevat nu **leesbare broncode per module**, verdeeld in stukken van
    maximaal 55 bronregels. Er staan geen lange Python-strings met verborgen
    `\\n`-tekens meer. Vóór ieder deel staat wat het doet en welke functies erbij horen.

    **Wat gebeurt er bij uitvoeren?** `%%writefile` is een IPython/Colab-opdracht:
    de tekst onder die regel wordt als `.py`-bestand opgeslagen. `-a` betekent
    toevoegen aan het vorige deel. Daardoor kun je ook een deel van een lange
    functie lezen, zonder dat Colab die halve functie probeert uit te voeren.
    De eerste cel van een module overschrijft het bestand; volgende delen vullen
    het aan. Voer dus de delen in volgorde uit. De broncontrole aan het eind
    voorkomt dat onvolledige of gewijzigde bestanden stil worden gebruikt.

    **Er wordt hier nog niets voorspeld of getraind.** De modules worden pas door
    de aparte rekenwerker bij stap 6 geïmporteerd. Modelgewichten en spectra worden
    pas in stap 4 opgehaald. De officiële Kaggle-notebooks blijven dezelfde versie.

    ### De toepassingen en bibliotheken

    | Toepassing | Technische rol | Geheugen / hardware | Wat het niet bewijst |
    | --- | --- | --- | --- |
    | Python + IPython/Colab | Orkestratie, leesbare cellen, bronbestanden en subprocessen | CPU | Geen chemische juistheid op zichzelf |
    | NumPy | Numerieke vectoren, matrices, sorteren, standaardiseren | CPU-arrays; doorgaans float32/64 | Een getal is niet automatisch een gekalibreerde kans |
    | SciPy sparse/CSR | Alleen niet-nulwaarden van spectrale matrices opslaan; matrixproducten | CPU; GPU-kopie waar ondersteund | Niet iedere piek is een unieke structuur |
    | RDKit 2026.03.3 | SMILES parsen, massa's, bindingen, fingerprints, tautomeren en InChIKey | CPU; exacte metricversie vastgezet | Geen volledige fysische CID-simulatie |
    | Polars + Arrow/Parquet | Kolomtabellen, filters, kandidaten en export; geen pandas in de werker | CPU/RAM; Parquet op schijf | Arrow maakt bewerkingen niet vanzelf GPU-versneld |
    | PyTorch | Neurale architecturen en geladen checkpointgewichten; geen training in deze demo | FPNet hier CPU, bibliotheekkernel eventueel CUDA | Een willekeurig geïnitialiseerd model is niet het getrainde checkpoint |
    | NVIDIA CUDA/T4 | Versnelt de expliciet geprogrammeerde GPU-bibliotheekzoekstap | GPU/VRAM | FPNet en LightGBM blijven hier CPU-code |
    | LightGBM/LambdaRank | Drie getrainde bomenensembles geven kandidaat-rangscores | CPU | Rangscores zijn geen correctheidspercentages |
    | Kaggle API | Geautoriseerde remote assets ophalen, apart van inferentie | Netwerk + schijf | Downloads zijn geen onafhankelijke modelvalidatie |
    | Matplotlib | Alleen de latere spectrumfiguur tekenen | CPU; figuren worden gesloten | Afbeeldingen zijn hier geen vision-modelinput |
    | SHA-256 + Python AST | Exacte bestanden en programmastructuur controleren | CPU, kleine metadata | Bronpariteit is nog geen numerieke GPU/CPU-pariteit |

    PySpark, SynapseML en H2O worden in deze V14-inferentie **niet aangeroepen**.
    Hun eerdere experimentele status maakt ze niet tot onderdelen van dit ensemble.
    Ook een LLM of DreaMS wordt door deze V14-driver niet als extra scorekanaal gebruikt.

    ### 3.0 · Bronmanifest: welke bestanden horen bij deze uitleg?
    Een hash is een controlegetal van de bytes, geen modelprestatie. Het manifest
    bevat de verwachte bestandsgrootte en SHA-256 van ieder bronbestand. Bij de
    driver staat apart dat alleen een observatiefunctie is toegevoegd. Verwijderen
    van die toevoeging herstelt dezelfde Python-AST als de bevroren productiebron.
''')
source_manifest={name:{'bytes':len(src.encode()),'sha256':hashlib.sha256(src.encode()).hexdigest()}
                 for name,src in modules.items()}
code('FROZEN_NOTEBOOK_SHA = '+repr(hashlib.sha256(SOURCE.read_bytes()).hexdigest())+'\n'
     +'PRODUCTION_DRIVER_SHA = '+repr(hashlib.sha256(original.encode()).hexdigest())+'\n'
     +'SOURCE_MANIFEST = '+json.dumps(source_manifest,indent=2)+'\n'
     +"print('Bronmanifest geladen:',len(SOURCE_MANIFEST),'bestanden; nog geen modellen geladen.')")
guides = {
 'numeric_contract.py': ('Massa, chemische identiteit en gemeenschappelijke rekenregels',
    'RDKit zet SMILES om naar molecuulobjecten en verwijdert stereochemie vóór de tautomeeridentiteit. '
    '`adduct` en `neutral_mass` corrigeren de ionmassa voor adduct en lading. NumPy/SciPy zetten pieken '
    'om naar een genormaliseerde sparse matrix. `fp` levert hier een **2.048-bit** descriptor voor de '
    'oudere kandidaatkenmerken; dit is iets anders dan de **4.096-bit** neurale fingerprint verderop. '
    'Caches voorkomen herhaald parsen. Let op: piekcuratie in dit bestaande pad verwijdert niet '
    'automatisch alle pieken boven de precursor.'),
 'fragment_contract.py': ('Eenvoudige fragmenthypothesen uit bindingsbreuken',
    'RDKit levert de atomen en bindingen van iedere kandidaat. De code knipt eenvoudige niet-ringbindingen '
    'en vergelijkt berekende fragmentmassa’s en neutrale verliezen met de gemeten pieken. NumPy telt '
    'dekking en matchsterkte. Invoer: SMILES en een gemeten spectrum; uitvoer: een vaste featurevector. '
    'Dit is een ongefitte chemische heuristiek, geen kwantumchemische simulator of nieuw getraind model.'),
 'polars_catalogue_inference.py': ('Catalogus, cache en oorspronkelijke kandidaat-rangschikking',
    'Polars leest catalogi en referenties; SciPy leest sparse referentiespectra; RDKit berekent '
    'metric-identiteiten en chemische descriptoren. `FrozenEngine` laadt een bestaand LightGBM-model '
    'en start een begrensde ProcessPoolExecutor voor onafhankelijk CPU-fragmentwerk. Methoden zoals '
    '`candidates`, `neighbours` en `rank` zoeken kandidaatstructuren en leveren kenmerken/scores. '
    'De latere V14-driver voegt daar de klassegemengde LambdaRank-rankers aan toe.'),
 'isolated_catalog_runtime.py': ('De aparte rekenwerker en pakketisolatie',
    'Deze module is de processtarter. Hij stelt Python-zoekpaden samen, maakt uitsluitend de opgegeven '
    'pakketten beschikbaar en start de worker met een timeout. Standaardbibliotheken zoals subprocess '
    'regelen dat; dit is geen ML-model. Colab kan pandas geïnstalleerd hebben, terwijl de geïsoleerde '
    'werker het niet kan importeren. Een GPU-vlag geeft CUDA-toegang, maar herschrijft geen CPU-algoritme.'),
 'competition_safe_inference.py': ('Invoercontrole en reparatie van chemische duplicaten',
    '`prepare_queries` controleert verplichte kolommen, massa’s, polariteit en piekarrays. '
    '`SafeEngine` herberekent de uiteindelijke metric-identiteit en verwijdert ongeldige of dubbele '
    'kandidaten. Hiermee wordt het eerder ontdekte niet-idempotente tautomeerprobleem opgevangen. '
    'De reparatielog verklaart wat is verwijderd. Dit verbetert de uitvoerveiligheid, maar bewijst '
    'zonder labels geen hogere MRR.'),
 'fragment_contract_v2.py': ('Uitgebreidere fragmentkenmerken',
    'Deze aanvullende CPU-module bouwt op RDKit en de fragmentcontracten. Hij voegt verdergaande '
    'bindingsbreuk- en ringgerelateerde hypothesen toe. `fragment_chunk_v2` verwerkt een blok kandidaten '
    'tegen dezelfde spectrumobservaties. De vaste featurevolgorde moet overeenkomen met het getrainde '
    'model. Meer mogelijke fragmenten betekent niet vanzelf meer selectiviteit: verkeerde kandidaten '
    'kunnen eveneens meer toevallige matches krijgen.'),
 'fragment_contract_v3.py': ('Herhaalde en aanvullende fragmentpatronen',
    'Deze module bevat aanvullende fragment- en herhalingskenmerken. Het bestand wordt voorbereid, '
    'maar V14 gebruikt de berekening alleen als de geselecteerde rankerconfiguratie `rep_`-kenmerken '
    'vraagt (`NEED_V3`). De aanwezigheid van een module is dus geen bewijs dat elk onderdeel bij '
    'de huidige voorspelling actief is. De featurelijst en de runtime-log tonen het daadwerkelijke pad.'),
 'entropy_similarity.py': ('Spectrale entropie als vergelijkingsmaat',
    'NumPy vergelijkt de massapieken en intensiteitsverdelingen van query- en referentiespectrum. '
    'De entropiemaat is een alternatief of aanvulling op cosinusgelijkenis. Invoer: twee spectra; '
    'uitvoer: een numerieke gelijkenisfeature. Massatolerantie en normalisatie beïnvloeden het resultaat. '
    'De waarde is geen posterior kans op dezelfde verbinding.'),
 'query_features.py': ('Alle bewijssoorten op dezelfde kandidaatrijnummering zetten',
    '`LibraryContext` beheert referenties en identiteitssleutels. `candidate_panel` combineert '
    'bibliotheekmatches, analoge fingerprints, chemische descriptoren en fragmentfeatures per kandidaat. '
    'NumPy-arrayrij i moet overal dezelfde structuur blijven. De uitvoer bevat het featurepanel en '
    'diagnostische scores zoals dmax. Daarna wordt exact de featurekolomvolgorde uit final_config.json '
    'aan LightGBM aangeboden; een kolomverwisseling zou een andere voorspelling geven.'),
 'fpnet_train.py': ('PyTorch-architecturen: MLP, peak-transformer en optionele CNN',
    'De bestandsnaam bevat `train`, maar bij deze inferentie importeert de driver uitsluitend de '
    'architecturen en preprocessing en laadt hij bestaande .pt-checkpoints. `MLP` leert een niet-lineaire '
    'mapping; `PeakTransformer` gebruikt attention over pieken; `SpecCNN` is een optioneel kanaal. '
    'De uitvoer bestaat uit 4.096 logits, omgezet via sigmoid naar bitkansen. `peaks_of` verzorgt '
    'dezelfde piekvoorbewerking als bij training. De trainings- en evaluatiefuncties hieronder staan '
    'alleen in het gedeelde bronbestand en worden door de V14-inferentie niet gestart.'),
 'gpu_kernels.py': ('De expliciete CUDA-versnelling van bibliotheekzoeken',
    'PyTorch zet de referentiematrix en polariteitsmaskers op het geselecteerde apparaat. '
    '`GpuLibrary` berekent batches spectrum-bibliotheekproducten. GPU-versnelling komt hier uit '
    'parallelle tensorbewerkingen; VRAM en sparse-ondersteuning begrenzen de batch. De CPU-route blijft '
    'beschikbaar. Eerdere kernelpariteit is geen automatische pariteitsverklaring voor deze nog '
    'niet uitgevoerde Colab.'),
 'casmi_final.py': ('De regisseur: kandidaten, neurale features, ensemble en uitvoer',
    '`main` laadt de inputs, corrigeert massa’s, bouwt de catalogus/NP/PubChem-kandidaten en berekent '
    'features. `fp_probabilities` laadt de neurale checkpoints. Drie bestaande LightGBM-rankers '
    'worden gemiddeld en `final_score` past standaardisatie plus prior toe. De output wordt op '
    'metric-identiteit ontdubbeld en als maximaal 25 SMILES geschreven. `_walk_trace` schrijft '
    'uitsluitend extra observatietabellen voor de uitleg; hij verandert de score-arrays niet.'),
 'source_policy.py': ('Herkomstregels voor inputbronnen',
    'Deze standaard-Python-module loopt afhankelijkheden uit het herkomstregister na. '
    'Niet toegestane of onbekende inputbronnen laten de controle stoppen. De gerapporteerde '
    'goedkeuring is gebaseerd op de vastgelegde documentatie: dit is geen onafhankelijke analyse '
    'van alle bytes van een dataset en geen garantie tegen onbekende upstream-vervuiling.'),
 'source_registry.json': ('Het expliciete bronregister',
    'JSON is configuratie, geen uitvoerbare Python. Dit register benoemt de eigen Kaggle-assets '
    'en hun vastgelegde afhankelijkheden. Het wordt hier als apart bestand meegeschreven zodat '
    'de controle het werkelijk kan lezen. De bronregels vervangen geen inhoudelijke licentie- '
    'of contaminatiebeoordeling; de latere bestands-hashes leggen concrete geladen artefacten vast.')
}
for number,(name,source) in enumerate(modules.items(),1):
    title,description=guides[name]
    lines=source.splitlines(keepends=True)
    chunks=[lines[i:i+55] for i in range(0,len(lines),55)]
    definitions=[]
    if name.endswith('.py'):
        parsed=ast.parse(source)
        definitions=sorted((node.lineno,getattr(node,'end_lineno',node.lineno),node.name)
                           for node in ast.walk(parsed) if isinstance(node,(ast.FunctionDef,ast.ClassDef)))
    for part,chunk in enumerate(chunks,1):
        lo=(part-1)*55+1; hi=lo+len(chunk)-1
        names=list(dict.fromkeys(n for a,b,n in definitions if a<=hi and b>=lo))
        heading=f'### 3.{number} · {title}' if part==1 else f'#### 3.{number}.{part} · Vervolg {name}'
        explanation=(heading+'\n\n'+(description+'\n\n' if part==1 else '')
                     +f'**Bestand:** `{name}` · **deel {part}/{len(chunks)}** · bronregels {lo}–{hi}.\n\n'
                     +('**Functies/klassen in dit deel:** '+', '.join('`'+n+'`' for n in names)+'.\n\n' if names else
                        'Dit deel bevat imports, constante instellingen of het bronregister.\n\n')
                     +('De cel schrijft het eerste deel; de module wordt nog niet geïmporteerd.' if part==1 else
                        'Deze cel voegt de volgende bronregels toe. Een functie kan doorlopen uit de vorige cel; '
                        'het complete bestand wordt pas na alle delen gecompileerd.'))
        md(explanation)
        magic='%%writefile '+('-a ' if part>1 else '')+'/content/casmi26_walkthrough/project/'+name+'\n'
        cells.append({'cell_type':'code','metadata':{'casmi_source':{'file':name,'part':part,'line_start':lo,'line_end':hi}},
                      'execution_count':None,'outputs':[], 'source':(magic+''.join(chunk)).splitlines(True)})
md('''
    ### 3.15 · Bronbestanden controleren vóór we modellen laden
    Alle delen samen moeten exact de verwachte bytes opleveren. IPython kan aan het
    laatste bestanddeel een afsluitende newline toevoegen; alleen zo'n extra newline
    wordt teruggebracht tot de oorspronkelijke lengte. Een inhoudelijk verschil
    faalt op SHA-256. `compile` controleert Python-syntaxis zonder de module te
    importeren, checkpoint te laden of trainingscode te starten. JSON wordt apart
    geparseerd. Daarna controleren we de gedeclareerde bronafhankelijkheden.
''')
meta=json.loads(SOURCE.with_name('kernel-metadata.json').read_text())
refs=meta['dataset_sources']+meta['kernel_sources']+['competition:'+c for c in meta['competition_sources']]
verification="""for name, expected in SOURCE_MANIFEST.items():
    path=PROJECT/name; raw=path.read_bytes(); size=expected['bytes']
    if len(raw)>size:
        assert raw[size:] in (b'\\n',b'\\n\\n'), 'Onverwachte extra bronbytes: '+name
        raw=raw[:size]; path.write_bytes(raw)
    assert hashlib.sha256(raw).hexdigest()==expected['sha256'], 'Bron gewijzigd/onvolledig: '+name
    if name.endswith('.py'): compile(raw.decode(),str(path),'exec')
    else: json.loads(raw)
print('Alle bronbestanden byte-identiek gereconstrueerd; syntaxis en JSON geldig.')
_policy={}; exec((PROJECT/'source_policy.py').read_text(),_policy)
"""
verification+='print(_policy["validate_sources"]('+repr(refs)+',json.loads((PROJECT/"source_registry.json").read_text())))\n'
code(verification)
pair('''
    ## 4 · Alleen toegestane assets ophalen, met een downloadlimiet
    De assets komen uit onze eigen Kaggle-kernels en dataset plus de officiële
    wedstrijdinput. Geen NIST-bestanden, CASMI2022-antwoorden of verborgen labels.
    Voor elke download bekijken we de grootte en bewaren we de bestandsnamen.
    Bestaande volledige downloads worden hergebruikt. Kleine markerbestanden worden
    pas na een geslaagde download geschreven; een mislukte download wordt niet stil
    als gereed beschouwd. De grote PubChem-laag kan tijd en schijfruimte vragen.
    De API haalt de huidige outputversies op; de concrete hashes worden vastgelegd.
    Gelijkheid met de server-assets van V14 moet afzonderlijk worden gecontroleerd.
''', '''
    COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
    KERNELS = ['casmi26-fragment-ablation-and-audit','casmi26-canonical-structure-cache',
               'casmi26-library-asset','casmi26-fpnet-production','casmi26-audit-v4-analysis',
               'casmi26-own-prior-fast','casmi26-np-expansion-full','casmi26-own-pubchem']
    download_log=[]; downloaded=0
    for slug in KERNELS:
        dest=INPUT/slug; dest.mkdir(exist_ok=True); marker=dest/'_download_complete.json'
        if marker.exists():
            download_log.append(json.loads(marker.read_text())); continue
        file_rows=[]; token=None
        from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
        with api.build_kaggle_client() as client:
            while True:
                request=ApiListKernelSessionOutputRequest()
                request.user_name='develuse'; request.kernel_slug=slug; request.page_size=100
                if token: request.page_token=token
                response=client.kernels.kernels_api_client.list_kernel_session_output(request)
                file_rows.extend(response.files or []); token=response.next_page_token
                if not token: break
        import requests
        sizes=[]
        for f in file_rows:
            response=requests.head(f.url,allow_redirects=True,timeout=60)
            response.raise_for_status()
            sizes.append(int(response.headers.get('Content-Length',0)))
        size=sum(sizes)
        if not size or any(x<=0 for x in sizes):
            raise RuntimeError('Geen betrouwbare grootte gevonden voor '+slug+'; download niet blind.')
        downloaded+=size
        if downloaded>MAX_DOWNLOAD_GIB*1024**3 or size>shutil.disk_usage(WORK).free*.8:
            raise RuntimeError('Downloadgrens bereikt. Hergebruik een voorbereide remote assetmap.')
        api.kernels_output('develuse/'+slug,path=str(dest),quiet=True)
        receipt={'kernel':'develuse/'+slug,'bytes_listed':size,'files':len(sizes)}
        marker.write_text(json.dumps(receipt)); download_log.append(receipt)
        print(receipt)
    assets=INPUT/'assets'; assets.mkdir(exist_ok=True)
    for fn in ['coconut_catalog.parquet','training_candidate_catalog.parquet','references.parquet','reference_spectra.npz']:
        if not (assets/fn).exists():
            api.dataset_download_file('develuse/casmi26-ensemble-assets',fn,path=str(assets),quiet=True)
    queries=INPUT/'queries'; queries.mkdir(exist_ok=True)
    if not (queries/'test.parquet').exists():
        api.competition_download_file(COMP,'test.parquet',path=str(queries),quiet=True)
    import zipfile
    for folder in [assets,queries]:
        for z in folder.glob('*.zip'):
            with zipfile.ZipFile(z) as archive:
                for name in archive.namelist():
                    if not (folder/name).resolve().is_relative_to(folder.resolve()):
                        raise RuntimeError('Onveilig archiefpad')
                archive.extractall(folder)
            z.unlink()
    print('Assets beschikbaar; geen trainingslabels gedownload.')
''')
pair('''
    ## 5 · Eén molecule kiezen en de identiteit van de modellen controleren
    We behouden alle spectra van precies één ID. Voor dezelfde molecule vormen ze
    verschillende observaties, geen onafhankelijke testmoleculen. Het resultaat is
    een demonstratiebestand van één rij, geen volledige wedstrijdinzending.
    RDKit 2026.03.3 verzorgt de wedstrijdidentiteit. De fragmentranker heeft een vaste
    SHA; de bibliotheek controleert de eigen manifest-hashes. Ook alle gebruikte
    checkpoint- en rankerbestanden krijgen een hash in de bewijsmap.
''', '''
    query_path=queries/'test.parquet'
    ids=pl.read_parquet(query_path,columns=['molecule_id'])['molecule_id'].unique().sort()
    selected=MOLECULE_ID or ids[0]
    spectra=pl.scan_parquet(query_path).filter(pl.col('molecule_id')==selected).collect()
    assert spectra.height>0
    ONE=WORK/'one_molecule.parquet'; spectra.write_parquet(ONE)
    PINNED=WORK/'pinned'; PINNED.mkdir(exist_ok=True)
    subprocess.run([sys.executable,'-m','pip','install','-q','--no-deps','--target',str(PINNED),
                    'rdkit==2026.3.3'],check=True)
    def unique(pattern,base=INPUT):
        hits=sorted(base.rglob(pattern))
        if len(hits)!=1: raise RuntimeError(f'{pattern}: verwacht één bestand, vond {len(hits)}')
        return hits[0]
    MODEL=unique('experimental_ranker.txt',INPUT/'casmi26-fragment-ablation-and-audit')
    assert sha(MODEL)=='e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'
    CACHE=unique('structure_cache_manifest.json').parent
    LIB=unique('library_manifest.json').parent
    manifest=json.loads((LIB/'library_manifest.json').read_text())
    for name,item in manifest['files'].items(): assert sha(LIB/name)==item['sha256']
    FPNET=unique('fpnet_config.json').parent
    RANKER=unique('final_config.json',INPUT/'casmi26-audit-v4-analysis').parent
    POP=unique('own_pool_popularity.csv',INPUT/'casmi26-own-prior-fast')
    PARENT=unique('own_pool_popularity.parquet',INPUT/'casmi26-own-prior-fast')
    EXP=next((INPUT/'casmi26-np-expansion-full').rglob('np_expansion_*.parquet')).parent
    PC=next((INPUT/'casmi26-own-pubchem').rglob('pubchem_own_*.parquet')).parent
    config=json.loads((RANKER/'final_config.json').read_text())
    file_hashes={str(p.relative_to(INPUT)):sha(p) for p in
                 [MODEL,*FPNET.glob('*.pt'),*RANKER.rglob('classmixed_ranker_seed*.txt')]}
    (OUTPUT/'input_hashes.json').write_text(json.dumps(file_hashes,indent=2))
    print({'molecule_id':selected,'spectra':spectra.height,'features':len(config['features'])})
    display(spectra.select([c for c in ['molecule_id','adduct','ionization_mode','precursor_mz',
                                        'collision_energy_ev'] if c in spectra.columns]))
''')
pair(r'''
    ## 6 · De volledige voorspelling één keer berekenen
    De geïsoleerde werker voert de productiecode uit met de V14-instellingen:
    PubChem-selectie op $z(fp)+0{,}3\,pop$, maximaal 300 kandidaten uit dat kanaal;
    uiteindelijke score $z(\overline{R})+0{,}15\,pop$. Er is geen extra
    V4-bibliotheekoverride in de keuze `R+fp`. Drie LambdaRank-seeds worden gemiddeld.
    `full-limit=0` betekent alle aangeleverde moleculen: hier precies één.

    Dit is de dure cel. De onderliggende code gebruikt de GPU alleen wanneer CUDA
    beschikbaar is. Een tijdslimiet kan een fallback activeren: dan stoppen we de
    uitleg als volledige voorspelling en tonen we dat als onvolledige proef.
    We schrijven log en werkelijke wall-clocktijd weg. **Nog geen accuratieclaim:**
    voor dit voorbeeld ontbreekt de ware structuur.
''', '''
    args=['--test',str(ONE),'--assets',str(assets),'--model',str(MODEL),'--cache',str(CACHE),
          '--library',str(LIB),'--fpnet',str(FPNET),'--ranker-dir',str(RANKER),
          '--pop',str(POP),'--expansion',str(EXP),'--parent-prior',str(PARENT),
          '--pubchem-layer',str(PC),'--pubchem-k','500','--pubchem-popw','0.3',
          '--pubchem-k2','300','--winner','R+fp','--out',str(OUTPUT),
          '--budget',str(INFERENCE_SECONDS),'--full-limit','0']
    extras=['scipy','lightgbm','torch','sympy','mpmath','networkx','jinja2','markupsafe',
            'filelock','fsspec','nvidia','triton','functorch','torchgen']
    cmd=[sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',
         str(PROJECT/'casmi_final.py'),'--pinned',str(PINNED),'--gpu',
         '--extra-packages-json',json.dumps(extras),'--timeout-seconds',str(INFERENCE_SECONDS+600),
         '--args-json',json.dumps(args)]
    t=time.time()
    with (OUTPUT/'worker.log').open('w') as log:
        run=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=INFERENCE_SECONDS+900)
    print((OUTPUT/'worker.log').read_text()[-6000:])
    assert run.returncode==0,'Werker mislukt; lees worker.log, geen geslaagde inferentie claimen.'
    audit=json.loads((OUTPUT/'submission_audit.json').read_text())
    audit['colab_wall_seconds']=time.time()-t
    assert audit['status']=='passed' and audit['molecules']==1
    assert audit['degraded']==0,'Fallback gebruikt: dit is geen volledige V14-demonstratie.'
    TRACE=OUTPUT/'walkthrough'
    context=json.loads((TRACE/'context.json').read_text())
    candidates=pl.read_parquet(TRACE/'candidates.parquet')
    print(json.dumps(audit,indent=2))
''')
pair('''
    ## 7 · Wat was de invoer? Piekmassa's, intensiteiten en energie
    Een piek geeft m/z en relatieve intensiteit, niet rechtstreeks een element of
    volledige molecuulstructuur. Meerdere structuren kunnen dezelfde massa hebben.
    We tekenen het eerste spectrum; de productiecode gebruikt alle spectra van het
    geselecteerde ID. Een multi-energy-lijst wordt in de huidige FPNet-metadata
    teruggebracht tot het gemiddelde. Het informatieverlies daarvan is een bekende
    beperking, geen reeds opgeloste extra specialisatie. De plot gebruikt CPU en
    wordt direct gesloten, zodat hij geen GPU-geheugen vasthoudt.
''', '''
    import matplotlib.pyplot as plt
    first=spectra.row(0,named=True)
    fig,ax=plt.subplots(figsize=(12,3))
    ax.vlines(first['ms2_mzs'],0,first['ms2_normalized_intensities'],lw=1)
    ax.set(xlabel='m/z',ylabel='Genormaliseerde intensiteit',title=f'MS/MS · {selected}')
    display(fig); plt.close(fig)
    display(pl.DataFrame({'mz':first['ms2_mzs'],'intensiteit':first['ms2_normalized_intensities']})
            .sort('intensiteit',descending=True).head(12))
''')
pair(r'''
    ## 8 · Van ionmassa naar neutrale massa en kandidaatvensters
    Voor $[M+H]^+$ trek je de protonmassa af; voor $[M-H]^-$ tel je die erbij op.
    Andere adducten en ladingen vereisen andere correcties. De productieparser
    verzorgt dat; hieronder tonen we de werkelijk gebruikte massa uit de trace.
    Van de geldige massabepalingen over spectra wordt de mediaan gebruikt.
    Catalogus/NP-expansie gebruiken $\max(0{,}003\,Da,30\,ppm\cdot M)$;
    het PubChem-kanaal gebruikt $\max(0{,}003\,Da,10\,ppm\cdot M)$.
    Dit zijn vensters, geen formulebewijs. De bestaande cataloguscode kan bij een
    leeg venster naar naburige kandidaten uitwijken; een kandidaat is dus geen
    garantie dat een plausibele massamatch ook het echte antwoord bevat.
''', '''
    mass=context['neutral_mass']
    print({'neutrale_massa_Da':mass,'catalogus_NP_halve_venster_Da':max(.003,mass*30e-6),
           'PubChem_halve_venster_Da':max(.003,mass*10e-6)})
    display(candidates.group_by('origin').len().sort('origin'))
    display(candidates.select('candidate_index','origin','smiles','key').head(10))
''')
pair(r'''
    ## 9 · De neurale fingerprint: waarschijnlijke substructuren
    FPNet leert spectrum → 4.096 Morgan-bits. Een bit is een gehashte lokale
    structuurindicatie; botsingen zijn mogelijk. Een bitkans is **niet** de kans
    dat een volledige SMILES correct is. Bij aanwezige MLP- en transformermodellen
    wordt hun fingerprint gemiddeld; de code kan ook een CNN-kanaal leveren.
    We tonen welke fingerprintkanalen in deze werkelijke featuretabel bestaan.
    Kandidaten worden vergeleken met de voorspelde fingerprint via zachte Tanimoto:
    $T(p,b)=p^Tb/(\sum p+\sum b-p^Tb+10^{-6})$.
    PubChem selecteert in V14 op $z(T)+0{,}3\,pop$ over het volledige venster
    (met de bestaande limiet van 30.000 best gedocumenteerde kandidaten bij extreme
    vensters). De vlag `pubchem-k=500` is hierbij niet actief: `k2=300` bepaalt de top.
''', '''
    fp_columns=[c for c in candidates.columns if c.startswith('feature__fp_') and not c.endswith('_gap')]
    print('Werkelijk aangetroffen FP-kanalen:',fp_columns)
    display(candidates.select(['origin','smiles',*fp_columns]).head(12))
    if fp_columns:
        display(candidates.sort(fp_columns[0],descending=True)
                .select(['smiles',*fp_columns]).head(10))
''')
pair('''
    ## 10 · Bibliotheek en fragmentchemie voegen ander bewijs toe
    De bibliotheek vergelijkt gemeten spectra met referenties. Fragmentfeatures
    toetsen of eenvoudige bindingsbreuken en neutrale verliezen passen bij een
    kandidaat. Dit zijn benaderingen: niet ieder instrument of energieregime geeft
    dezelfde fragmentatie. We laten de werkelijk gebruikte kenmerken en hun namen
    zien. Een hoge bibliotheekscore is gelijkenis, geen geïsoleerd gemeten zekerheid.
    De productie-paden hebben verschillende piekcuratie; deze notebook verbergt dat
    verschil niet door achteraf nieuwe curatie als reeds gebruikte methode te tonen.
''', '''
    print('Ranker-inputvolgorde (dit is onderdeel van het modelcontract):')
    for i,name in enumerate(context['features']): print(i,name)
    inspect_cols=[c for c in candidates.columns if c.startswith('feature__')
                  and not c.startswith('feature__fp_')]
    display(candidates.select(['smiles','library_dmax',*inspect_cols[:10]])
            .sort('library_dmax',descending=True).head(10))
''')
pair(r'''
    ## 11 · Drie LambdaRank-modellen geven een volgorde, geen kans
    Elk LightGBM-model is getraind om kandidaten binnen een spectrum te rangschikken.
    De drie seeds krijgen exact dezelfde featurevolgorde. De productie gebruikt
    $\bar R=(R_1+R_2+R_3)/3$. We controleren hieronder dat de opgeslagen gemiddelde
    score gelijk is aan het gemiddelde van de afzonderlijke modellen.
    Scoreverschillen kunnen helpen bij een onzekerheidsdiagnose, maar bewijzen
    zonder kalibratie niet dat de eerste kandidaat bijvoorbeeld 90% zeker is.
''', '''
    candidates=candidates.with_columns(pl.mean_horizontal('seed_0','seed_1','seed_2').alias('seed_mean'))
    max_seed_error=candidates.select((pl.col('raw_rank')-pl.col('seed_mean')).abs().max()).item()
    assert max_seed_error<1e-7
    print({'max_ensemble_rekenverschil':max_seed_error})
    display(candidates.sort('raw_rank',descending=True)
            .select('smiles','seed_0','seed_1','seed_2','raw_rank').head(12))
''')
pair(r'''
    ## 12 · Prior en uiteindelijke score: wat schuift er naar boven?
    De documentation-prior is een vooraf opgebouwde catalogusindicator, geen
    spectraal bewijs en geen testantwoord. De productie gebruikt
    $S_i=z(\bar R_i)+0{,}15\,pop_i$. Voor NP-expansie kan de prior uit de ouder
    komen, met de in de driver vastgelegde aftrek. We reconstrueren de score en
    tonen de verschilcomponent. Dit verklaart **de rekenkundige** bijdrage van de
    prior, niet zijn causale bijdrage aan MRR. Voor die laatste zijn vooraf gekozen
    ablaties op onafhankelijke identiteitsgroepen nodig.
''', '''
    candidates=candidates.with_columns((pl.col('prior')*.15).alias('prior_bijdrage'))
    err=candidates.select((pl.col('final_score')-pl.col('z_rank')-pl.col('prior_bijdrage')).abs().max()).item()
    assert err<1e-7
    print({'max_score_reconstructiefout':err})
    display(candidates.sort('final_score',descending=True)
            .select('smiles','origin','raw_rank','z_rank','prior_bijdrage','final_score').head(25))
''')
pair('''
    ## 13 · SMILES-tekst, identiteit en de definitieve top 25
    Andere SMILES kunnen dezelfde verbinding beschrijven. Stereochemie en de
    toegestane tautomeerrepresentatie bepalen in deze competitie niet apart het
    goede antwoord. De vastgezette RDKit-metric canonicaliseert en vergelijkt de
    eerste InChIKey-blokidentiteit. We gebruiken de al door de productie berekende
    definitieve sleutels om de uitvoervolgorde te tonen. Dubbele identiteiten mogen
    geen plaatsen verspillen. De chemische betekenis wordt niet bepaald door de
    alfabetische volgorde van tekens in een SMILES, maar door de modelrang en
    deduplicatie op verbinding. Gelijke scores volgen de stabiele sorteervolgorde.
''', '''
    detail=json.loads((OUTPUT/'molecule_detail.jsonl').read_text().splitlines()[0])
    assert detail['molecule_id']==selected
    assert len(detail['keys'])==len(set(detail['keys']))
    assert 1<=len(detail['smiles'])<=25
    top25=pl.DataFrame({'rang':list(range(1,len(detail['smiles'])+1)),
                       'smiles':detail['smiles'],'metric_key':detail['keys']})
    display(top25)
    result=pl.read_csv(OUTPUT/'submission.csv')
    assert result.height==1 and result['smiles'][0]==';'.join(detail['smiles'])
    print('Eerste voorspelling:',detail['smiles'][0])
    print('Demonstratiebestand, NIET een volledige wedstrijdinzending:',OUTPUT/'submission.csv')
''')
pair(r'''
    ## 14 · Wat kunnen we hiermee meten, en wat nog niet?
    Zonder ware structuur van dit testmolecuul kunnen we geen MRR, top-1-accuratie
    of fingerprint-RMSE uitrekenen. Een geslaagde pipeline is geen bewezen correcte
    identificatie. MRR@25 is $1/r$ als de ware structuur op plaats $r\leq25$ staat,
    anders nul. Voor een groep neem je daarvan het gemiddelde. Fingerprint-RMSE
    vereist bitlabels op exact dezelfde identiteiten; hij is geen SMILES-afstand.
    Robuustheid vraagt aparte vooraf vastgelegde proeven met ruis, piekuitval,
    energie, polariteit en bron. Hieronder registreren we ontbrekend bewijs als
    ontbrekend, niet als nul. Het protocol leest geen antwoorden en past niets aan.
''', '''
    evidence={'molecule_id':selected,'pipeline_passed':True,'fit_calls':0,
              'test_truth_read':False,'mrr25':None,'top1_accuracy':None,'fingerprint_rmse':None,
              'robustness_delta':None,'missing_reason':'Geen labels of onafhankelijke stressproef in deze demonstratie',
              'gpu_reported_by_worker':audit['gpu'],'wall_seconds':audit['colab_wall_seconds'],
              'production_notebook_sha256':FROZEN_NOTEBOOK_SHA,
              'production_driver_sha256':PRODUCTION_DRIVER_SHA,
              'observed_driver_sha256':sha(PROJECT/'casmi_final.py'),
              'input_sha256':sha(ONE),'output_sha256':sha(OUTPUT/'submission.csv'),
              'numeric_parity_with_frozen_V14':None,
              'parity_note':'AST-controle geslaagd; geen tweede volledige inferentie als numerieke pariteitstest uitgevoerd'}
    (OUTPUT/'walkthrough_evidence.json').write_text(json.dumps(evidence,indent=2))
    display(pl.DataFrame({'maatstaf':['MRR@25','Top-1','FP-RMSE','Robuustheid'],
                          'status':['Niet meetbaar zonder waarheid']*3+['Niet getest in deze demonstratie']}))
    print(json.dumps(evidence,indent=2))
''')
pair('''
    ## 15 · Bewijs exporteren zonder modellen en grote datasets
    Dit zipbestand bevat alleen de log, hashes, één spectrumtrace, kandidaat- en
    scoretabellen en de demonstratievoorspelling. Er staan geen API-sleutels of
    modelgewichten in. Het kandidaatbestand kan nog een paar MB zijn. Bewaar het
    bij de bijbehorende Git-versie om een afwijking later te kunnen reconstrueren.
    De bestanden worden niet automatisch openbaar gemaakt of naar Kaggle ingediend.
''', '''
    archive=WORK/'CASMI26_V14_uitleg_bewijs.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in OUTPUT.rglob('*'):
            if p.is_file(): z.write(p,p.relative_to(OUTPUT))
    print({'bestand':str(archive),'bytes':archive.stat().st_size,'sha256':sha(archive)})
    from google.colab import files
    files.download(str(archive))
''')
pair('''
    ## 16 · Geheugen netjes vrijgeven
    De grote modellen leefden in de geïsoleerde werker; na zijn einde komen diens
    CPU- en CUDA-allocaties vrij. We verwijderen nu de kleine notebooktabellen en
    sluiten alle figuren. We stoppen niet tussentijds de runtime: dat zou latere
    cellen en de bewijsopbouw verbreken. Downloadbestanden blijven alleen in de
    tijdelijke Colab-schijf staan; er wordt niets op de laptop verwijderd.
''', '''
    plt.close('all')
    for name in ['candidates','spectra','top25','result','ids','first']:
        globals().pop(name,None)
    gc.collect()
    print('Tussenresultaten vrijgegeven; bewijsbestanden blijven beschikbaar in',OUTPUT)
''')
md('''
    ## Verder lezen en vervolgstap
    Bron: eigen bevroren V14-notebook `casmi26-h1-pcp300`, driver `casmi_final.py`,
    `query_features.py`, `fpnet_train.py`, drie LambdaRank-checkpoints en de
    herkomstregistratie `source_registry.json`. De monografie beschrijft de
    architectuur in hoofdstuk 45 en de officiële resultaten in §47.5.
    Een vervolgstap is een vooraf vastgelegde gelabelde holdout met dezelfde
    trace, groepsgewijze MRR/accuratie/RMSE en ablaties. De demonstratie verandert
    geen instellingen naar aanleiding van verborgen testantwoorden.
''')
for i,c in enumerate(cells):
    c['id']=hashlib.sha256(('walk-'+str(i)+''.join(c['source'])).encode()).hexdigest()[:12]
result={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'name':'python3','display_name':'Python 3'},
        'accelerator':'GPU','colab':{'name':OUT.name,'provenance':[],'toc_visible':True},
        'casmi':{'executed':False,'production_source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                 'observation_ast_restoration_passed':True}},'cells':cells}
OUT.write_text(json.dumps(result,indent=1,ensure_ascii=False))
report={'file':str(OUT),'bytes':OUT.stat().st_size,'sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
        'code_cells':sum(c['cell_type']=='code' for c in cells),'markdown_cells':sum(c['cell_type']=='markdown' for c in cells),
        'all_code_cells_preceded_by_markdown':all(i>0 and cells[i-1]['cell_type']=='markdown' for i,c in enumerate(cells) if c['cell_type']=='code'),
        'source_ast_restore_passed':True,'executed_on_colab':False}
(ROOT/'reports/prediction_walkthrough_20261123/build_validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
