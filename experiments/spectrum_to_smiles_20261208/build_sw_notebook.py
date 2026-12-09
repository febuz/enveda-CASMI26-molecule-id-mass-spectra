"""Build the H2O Sparkling Water top-100 reranker notebook for Kaggle and Colab (Claude, 8 December 2026).

Owner 08-12: "Verwerk ook een werkende h2o sparkling water op colab/ en of kaggle (internet aan notebook)".

The install, Java and H2OContext steps follow a validation on node2 (8 Dec). It tested:
* versions: Python 3.12, OpenJDK 17, pyspark 3.5.10, h2o_pysparkling_3.5 3.46.0.6.post1, setuptools<82, no pandas;
* start-up: Spark 2.4 s, H2OContext 8 s, a Spark -> H2O -> Spark round trip, a clean shutdown.

The real-data training run was not completed there (node2's data disk failed). This notebook is its first full run.
No pandas: data preparation and metrics use polars; Spark reads the prepared parquet and H2O trains.
Usage: python3 build_sw_notebook.py   (writes kaggle/casmi26-h2o-sparkling-water-reranker/)
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from s2s_cells import SETUP, data_layer, data_md  # noqa: E402

SLUG = 'casmi26-h2o-sparkling-water-reranker'


def md(s):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': s.strip('\n').splitlines(True)}


def code(s):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [], 'source': s.strip('\n').splitlines(True)}


def cells():
    C = []
    C.append(md(r'''
# CASMI26: top-100 reranker with H2O Sparkling Water (Kaggle / Colab, internet on)

This notebook trains an H2O gradient-boosting reranker on our candidate panels with **Sparkling Water**, i.e. H2O
running inside a Spark driver. It compares the reranker with the panel's own `baseline` order.

* **Panels:** the e5full training panels (cohorts R3TRAIN + R3DEV for cross-validation, FRESHDEV as an external check).
* **Pool:** the top 100 candidates per view by `baseline`, the same cut as V39ag.
* **Features:** the 65 V39ag base features.
* **Folds:** identity folds `sha256('casmi26-v39ag-cv5|' + key) % 5`, so all spectra of one identity share a fold.
  This is the InChIKey-14 overlap rule from the review.
* **Reports:** MRR@25, R@1 and R@25 per class, plus **train / validation / gap %** per fold.

**How to run**
* **Kaggle:** attach `develuse/casmi26-e5full-foldsafe` and `develuse/casmi26-spectrum-to-smiles-inputs`, set
  *Internet on*, then *Run all*. CPU is enough; a GPU is used only by the optional H2O XGBoost.
* **Colab:** *Run all*. The datasets come from Google Drive `MyDrive/CASMI26_Colab/datasets/`, or from a one-time Kaggle
  download cached on Drive (put a Kaggle token in the Colab secrets).

**What the validation found, and how this notebook handles it**
* `setuptools` 82+ removed `pkg_resources`, which pysparkling imports, so the notebook pins `setuptools<82`.
* Spark 3.5 runs on Java 8/11/17, not 21. The notebook uses an existing Java 8/11/17, installs OpenJDK 17 with apt
  (Kaggle and Colab run as root), or downloads Temurin 17 (sha256 checked).
* On Java 17, H2O needs `--add-opens/--add-exports java.base/sun.net.www.protocol.http`.
* The `h2o_pysparkling_3.5` package ships its own `h2o` module, so a preinstalled `h2o` is removed first.
* H2O cannot restart inside the same JVM. To run again, restart the runtime.
'''))
    C.append(code(r'''
# Options
INSTALL_RDKIT = False                   # not needed here
TOPK = 100                              # rerank depth per view (V39ag)
ALGOS = ['gbm']                         # add 'xgb' for H2O XGBoost (GPU backend when a GPU is present; CPU build is slow)
NTREES, MAX_DEPTH, LEARN_RATE = 200, 6, 0.05
MAX_RUNTIME_SECS = 2400                 # per algorithm, including its 5 CV models
SEED = 20261208
SALT = 'casmi26-v39ag-cv5|'             # identity folds, as V39ag
W_CLASS = {'class1': 0.25, 'class2': 0.20, 'class3': 0.55}
'''))
    C.append(md('## 0. Setup'))
    C.append(code(SETUP))
    C.append(md('## 1. Data layer (Kaggle datasets, or Google Drive on Colab)'))
    C.append(code(data_layer()))
    C.append(md('## 2. Panels → top 100 per view (polars)'))
    C.append(md(data_md('e5full', 'for the candidate rows, their features, `baseline` and `label`')))
    C.append(md(data_md('inputs', 'for `v39ag_report_a5000_nofix.json`, which fixes the 65 V39ag base features')))
    C.append(code(r'''
E5 = dataset_dir('e5full'); regenerate('e5full')
INP = dataset_dir('inputs')
REP = json.loads((INP / 'v39ag_report_a5000_nofix.json').read_text())
files = sorted(E5.glob('r3_p0[0-7].parquet')) + sorted(E5.glob('FRESHDEV_panels_FRESHDEV_p[0-1].parquet'))
assert len(files) == 10, files
schema = pl.read_parquet_schema(files[0])
FEATS = [c for c in REP['features']['base_list'] if c in schema]
blocked = [c for c in FEATS if 'cas9' in c.lower()]
if blocked:
    raise ValueError(f'Unverified encoder score features are quarantined (#134): {blocked}')
print(len(FEATS), 'of', len(REP['features']['base_list']), 'V39ag base features present; missing:',
      [c for c in REP['features']['base_list'] if c not in schema])
META = ['_group', 'key', 'cls', 'cohort', 'label', 'baseline', 'cand_key']
parts, views = [], []
for f in files:
    d = pl.read_parquet(f, columns=META + FEATS).with_columns(
        (pl.lit(f.stem + '_') + pl.col('_group').cast(pl.Utf8)).alias('qgroup'), (pl.col('label').cast(pl.Int8) > 0).cast(pl.Int8).alias('y'))
    views.append(d.group_by('qgroup').agg(pl.col('key').first(), pl.col('cls').first(), pl.col('cohort').first(), (pl.col('y').max() > 0).alias('in_pool')))
    d = (d.sort(['qgroup', 'baseline', 'cand_key'], descending=[False, True, False], nulls_last=True)
          .with_columns(pl.int_range(pl.len(), dtype=pl.Int64).alias('_ord'))
          .with_columns(pl.col('_ord').rank('ordinal').over('qgroup').cast(pl.Int32).alias('brank'))
          .filter(pl.col('brank') <= TOPK).drop('_ord', '_group', 'label'))
    parts.append(d)
TOP = pl.concat(parts, how='vertical_relaxed')
VIEWS = pl.concat(views, how='vertical_relaxed')
FOLD = {k: int(hashlib.sha256((SALT + k).encode()).hexdigest(), 16) % 5 for k in VIEWS['key'].unique().to_list()}
TOP = TOP.with_columns(pl.col('key').replace_strict(FOLD, return_dtype=pl.Int32).alias('fold'),
                       pl.int_range(pl.len(), dtype=pl.Int64).alias('rid'), pl.col(FEATS).cast(pl.Float64))
VIEWS = VIEWS.with_columns(pl.col('key').replace_strict(FOLD, return_dtype=pl.Int32).alias('fold'))
(WORK / 'sw').mkdir(parents=True, exist_ok=True); TOP_PATH = WORK / 'sw' / 'top100.parquet'; TOP.write_parquet(TOP_PATH)
r3k = set(VIEWS.filter(pl.col('cohort') != 'FRESHDEV')['key'].to_list()); fdk = set(VIEWS.filter(pl.col('cohort') == 'FRESHDEV')['key'].to_list())
print(json.dumps({'views': VIEWS.height, 'rows_top': TOP.height, 'views_truth_in_top': int(TOP.group_by('qgroup').agg(pl.col('y').max())['y'].sum()),
                  'keys_in_two_folds': int(VIEWS.group_by('key').agg(pl.col('fold').n_unique())['fold'].gt(1).sum()),
                  'r3_freshdev_key_overlap': len(r3k & fdk), 'fold_sizes_views': dict(sorted(VIEWS.group_by('fold').len().iter_rows()))}))
'''))
    C.append(md(r'''
## 3. Java for Spark 3.5
Spark 3.5 needs Java 8, 11 or 17; Java 21 is not supported. The cell below tries, in this order:
1. an existing supported Java;
2. `apt-get install openjdk-17-jre-headless` when running as root (Kaggle and Colab are root; about 100 MB);
3. Temurin 17 from Adoptium (about 190 MB for the JDK). Its sha256 is checked before unpacking.

Steps 2 and 3 need internet. Adoptium answers 403 to Python's default client name, so the request sends a generic one.
'''))
    C.append(code(r'''
import glob, re, tarfile, urllib.request
SUPPORTED_JAVA = {8, 11, 17}
UA = {'User-Agent': 'casmi26-notebook/1.0'}

def _apt_java17():
    if shutil.which('apt-get') is None or not hasattr(os, 'geteuid') or os.geteuid() != 0:
        return None
    subprocess.run(['apt-get', 'update', '-qq'], capture_output=True)
    subprocess.run(['apt-get', 'install', '-y', '-qq', '--no-install-recommends', 'openjdk-17-jre-headless'], capture_output=True)
    hits = sorted(glob.glob('/usr/lib/jvm/*17*/bin/java'))
    return hits[0] if hits else None

def java_major(java_bin):
    try:
        r = subprocess.run([java_bin, '-version'], capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    m = re.search(r'version "(\d+)(?:\.(\d+))?', r.stderr + r.stdout)
    if not m:
        return None
    v = int(m.group(1))
    return int(m.group(2)) if v == 1 else v

def ensure_java(dest_dir, image='jdk'):
    cands = [os.path.join(os.environ['JAVA_HOME'], 'bin', 'java')] if os.environ.get('JAVA_HOME') else []
    if shutil.which('java'):
        cands.append(shutil.which('java'))
    for j in cands:
        v = java_major(j)
        if v in SUPPORTED_JAVA:
            home = str(Path(os.path.realpath(j)).parent.parent); os.environ['JAVA_HOME'] = home
            return home, v, 'existing'
    j = _apt_java17()
    if j and java_major(j) in SUPPORTED_JAVA:
        home = str(Path(os.path.realpath(j)).parent.parent); os.environ['JAVA_HOME'] = home
        os.environ['PATH'] = home + '/bin:' + os.environ['PATH']
        return home, java_major(j), 'apt openjdk-17-jre-headless'
    api = f'https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture=x64&image_type={image}&os=linux&vendor=eclipse'
    with urllib.request.urlopen(urllib.request.Request(api, headers=UA), timeout=60) as r:
        pkg = json.load(r)[0]['binary']['package']
    dest = Path(dest_dir); dest.mkdir(parents=True, exist_ok=True); tgz = dest / pkg['name']
    if not tgz.exists():
        with urllib.request.urlopen(urllib.request.Request(pkg['link'], headers=UA), timeout=600) as r, open(tgz, 'wb') as out:
            shutil.copyfileobj(r, out, 1 << 20)
    h = hashlib.sha256()
    with open(tgz, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    if h.hexdigest() != pkg['checksum']:
        tgz.unlink(); raise RuntimeError('Temurin checksum mismatch')
    with tarfile.open(tgz) as tf:
        top = tf.next().name.split('/')[0]
        if not (dest / top / 'bin' / 'java').exists():
            tf.extractall(dest, filter='data')
    home = str(dest / top); os.environ['JAVA_HOME'] = home; os.environ['PATH'] = home + '/bin:' + os.environ['PATH']
    return home, java_major(home + '/bin/java'), f"temurin download ({pkg['name']}, {pkg['size'] / 1e6:.0f} MB)"

JAVA_HOME, JAVA_MAJOR, JAVA_HOW = ensure_java(WORK / 'java')
print(json.dumps({'java_home': JAVA_HOME, 'java_major': JAVA_MAJOR, 'how': JAVA_HOW}))
'''))
    C.append(md('## 4. Install Sparkling Water (pinned) and start Spark + H2O'))
    C.append(code(r'''
t0 = time.monotonic()
subprocess.run([sys.executable, '-m', 'pip', 'uninstall', '-y', '-q', 'h2o'], check=False)   # Sparkling Water ships its own h2o module
pip('pyspark==3.5.10', 'h2o_pysparkling_3.5==3.46.0.6.post1', 'setuptools<82')
print('installed in', round(time.monotonic() - t0, 1), 's')
'''))
    C.append(code(r'''
os.environ['PYSPARK_PYTHON'] = sys.executable
from pyspark.sql import SparkSession, functions as F
MEM_GB = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30
DRIVER_GB = int(max(4, min(16, MEM_GB * 0.45)))
JOPTS = ('--add-opens=java.base/sun.net.www.protocol.http=ALL-UNNAMED '
         '--add-exports=java.base/sun.net.www.protocol.http=ALL-UNNAMED') if JAVA_MAJOR >= 9 else ''
t0 = time.monotonic()
spark = (SparkSession.builder.master('local[*]').appName('casmi26-sparkling-water')
         .config('spark.driver.memory', f'{DRIVER_GB}g').config('spark.driver.extraJavaOptions', JOPTS)
         .config('spark.sql.shuffle.partitions', '16').config('spark.ui.enabled', 'false').getOrCreate())
spark.sparkContext.setLogLevel('WARN')
from pysparkling import H2OContext, H2OConf
import h2o
conf = H2OConf(); conf.setExtraProperties('-ip 127.0.0.1 -web_ip 127.0.0.1')   # keep H2O's REST API on loopback
hc = H2OContext.getOrCreate(conf); h2o.no_progress()
print(json.dumps({'spark': spark.version, 'h2o': h2o.__version__, 'driver_gb': DRIVER_GB, 'ram_gb': round(MEM_GB, 1),
                  'start_s': round(time.monotonic() - t0, 1)}))
'''))
    C.append(md(r'''
## 5. Spark → H2O frames
Spark reads the prepared parquet, and `hc.asH2OFrame` converts it without pandas. The R3 cohorts are used for
cross-validation with the identity folds; FRESHDEV is scored by the final model only.
'''))
    C.append(code(r'''
t0 = time.monotonic()
sdf = spark.read.parquet(str(TOP_PATH))
cols = ['rid', 'fold', 'y'] + FEATS
hf = hc.asH2OFrame(sdf.where(F.col('cohort') != 'FRESHDEV').select(cols), 'r3_top100')
hf_fd = hc.asH2OFrame(sdf.where(F.col('cohort') == 'FRESHDEV').select(cols), 'freshdev_top100')
for fr in (hf, hf_fd):
    fr['y'] = fr['y'].asfactor()
print('R3 frame', hf.dim, '| FRESHDEV frame', hf_fd.dim, '| seconds', round(time.monotonic() - t0, 1))
'''))
    C.append(md('## 6. Train with 5-fold identity cross-validation'))
    C.append(code(r'''
from h2o.estimators import H2OGradientBoostingEstimator, H2OXGBoostEstimator
HAS_GPU = shutil.which('nvidia-smi') is not None and subprocess.run(['nvidia-smi'], capture_output=True).returncode == 0
common = dict(ntrees=NTREES, max_depth=MAX_DEPTH, learn_rate=LEARN_RATE, seed=SEED, fold_column='fold',
              keep_cross_validation_predictions=True, keep_cross_validation_models=True, score_tree_interval=50,
              max_runtime_secs=MAX_RUNTIME_SECS)
MODELS, TRAIN_S = {}, {}
if 'gbm' in ALGOS:
    t0 = time.monotonic(); m = H2OGradientBoostingEstimator(model_id='gbm_top100', **common)
    m.train(x=FEATS, y='y', training_frame=hf); MODELS['gbm'] = m; TRAIN_S['gbm'] = round(time.monotonic() - t0, 1)
if 'xgb' in ALGOS and H2OXGBoostEstimator.available():
    t0 = time.monotonic(); m = H2OXGBoostEstimator(model_id='xgb_top100', tree_method='hist', backend='gpu' if HAS_GPU else 'cpu', **common)
    m.train(x=FEATS, y='y', training_frame=hf); MODELS['xgb'] = m; TRAIN_S['xgb'] = round(time.monotonic() - t0, 1)
for k, m in MODELS.items():
    try:
        trees = m._model_json['output']['model_summary']['number_of_trees']
    except Exception as ex:
        trees = f'n/a ({type(ex).__name__})'
    print(k, json.dumps({'train_s': TRAIN_S[k], 'trees': str(trees), 'cv_auc': round(m.auc(xval=True), 4), 'train_auc': round(m.auc(train=True), 4)}))
'''))
    C.append(md(r'''
## 7. Scores back to polars
These scores come back:
* the out-of-fold predictions;
* each CV model's predictions on all R3 rows, for the train side of the gap;
* the final model's predictions on FRESHDEV.

They travel H2O → Spark → parquet → polars.
'''))
    C.append(code(r'''
def to_polars(fr, name):
    out = WORK / 'sw' / name
    hc.asSparkFrame(fr).write.mode('overwrite').parquet(str(out))
    return pl.read_parquet(str(out / '*.parquet'))

SC = {}
for k, m in MODELS.items():
    cvms = m.cross_validation_models()
    parts = [hf[['rid', 'fold']], m.cross_validation_holdout_predictions()[['p1']]] + [cm.predict(hf)[['p1']] for cm in cvms]
    fr = parts[0].cbind(parts[1:]).set_names(['rid', 'fold', 'oof'] + [f'cv{i}' for i in range(len(cvms))])
    SC[k] = to_polars(fr, f'scores_{k}').with_columns(pl.col('rid').cast(pl.Int64))
    fd = hf_fd[['rid']].cbind(m.predict(hf_fd)[['p1']]).set_names(['rid', 'final'])
    SC[k + '_freshdev'] = to_polars(fd, f'scores_{k}_freshdev').with_columns(pl.col('rid').cast(pl.Int64))
    print(k, SC[k].shape, SC[k + '_freshdev'].shape)
'''))
    C.append(md(r'''
## 8. MRR@25 per class: baseline order vs the reranker
* **Denominator:** all views. A view whose truth is not in its top 100 counts as 0.
* **Ranking:** within a view by score, with ties broken by the baseline order.
* **Weighted:** uses `W_CLASS`, renormalised to the classes present.
'''))
    C.append(code(r'''
TM = pl.read_parquet(TOP_PATH, columns=['rid', 'qgroup', 'cls', 'cohort', 'brank', 'baseline', 'y', 'fold'])

def truth_ranks(d, score):
    return (d.sort(['qgroup', 'brank']).with_columns(pl.col(score).fill_null(-1e18).rank('ordinal', descending=True).over('qgroup').alias('_r'))
             .group_by('qgroup').agg(pl.col('_r').filter(pl.col('y') == 1).min().alias('tr')))

def per_class(tr, views, label):
    x = views.join(tr, on='qgroup', how='left')
    return (x.group_by('cls').agg(pl.len().alias('views'),
            pl.when(pl.col('tr') <= 25).then(1.0 / pl.col('tr')).otherwise(0.0).fill_null(0.0).mean().alias('MRR@25'),
            (pl.col('tr') == 1).fill_null(False).mean().alias('R@1'), (pl.col('tr') <= 25).fill_null(False).mean().alias('R@25'))
            .with_columns(pl.lit(label).alias('order')).sort('cls'))

def weighted(t):
    w = {c: W_CLASS[c] for c in t['cls'].to_list()}; s = sum(w.values())
    return sum(w[c] * v for c, v in t.select('cls', 'MRR@25').iter_rows()) / s

V3 = VIEWS.filter(pl.col('cohort') != 'FRESHDEV'); VF = VIEWS.filter(pl.col('cohort') == 'FRESHDEV')
R3T, FDT = TM.filter(pl.col('cohort') != 'FRESHDEV'), TM.filter(pl.col('cohort') == 'FRESHDEV')
TABLES = [per_class(truth_ranks(R3T, 'baseline'), V3, 'R3: baseline'), per_class(truth_ranks(FDT, 'baseline'), VF, 'FRESHDEV: baseline')]
for k in MODELS:
    TABLES.append(per_class(truth_ranks(R3T.join(SC[k].select('rid', 'oof'), on='rid'), 'oof'), V3, f'R3: {k} OOF'))
    TABLES.append(per_class(truth_ranks(FDT.join(SC[k + '_freshdev'], on='rid'), 'final'), VF, f'FRESHDEV: {k} final'))
RES = pl.concat(TABLES).with_columns(pl.col('MRR@25', 'R@1', 'R@25').round(4))
print({t['order'][0]: round(weighted(t), 4) for t in TABLES}, '(weighted MRR@25)')
RES
'''))
    C.append(md(r'''
## 9. Train / validation / gap per fold
For each CV model:
* **train:** MRR@25 on the views of the folds it trained on;
* **validation:** MRR@25 out of fold;
* **gap %** = (train − val) / train.

A growing gap means overfitting; a gap of 0 or below would suggest leakage.
'''))
    C.append(code(r'''
GAPS = []
for k in MODELS:
    d = R3T.join(SC[k].drop('fold'), on='rid')
    for c in sorted(x for x in SC[k].columns if x.startswith('cv')):
        md_ = d.group_by('fold').agg((pl.col(c) - pl.col('oof')).abs().max().alias('md')).sort('md')
        f_out = int(md_['fold'][0])   # the fold this CV model held out: its scores equal the OOF scores there
        tr_in = per_class(truth_ranks(d.filter(pl.col('fold') != f_out), c), V3.filter(pl.col('fold') != f_out), 'train')
        tr_out = per_class(truth_ranks(d.filter(pl.col('fold') == f_out), 'oof'), V3.filter(pl.col('fold') == f_out), 'val')
        tm, vm = weighted(tr_in), weighted(tr_out)
        GAPS.append({'model': k, 'cv_model': c, 'holdout_fold': f_out, 'train_mrr25_w': round(tm, 4), 'val_mrr25_w': round(vm, 4),
                     'gap_pct': round(100 * (tm - vm) / tm, 2) if tm else None})
GAPT = pl.DataFrame(GAPS)
print(GAPT.group_by('model').agg(pl.col('train_mrr25_w', 'val_mrr25_w', 'gap_pct').mean().round(4)))
GAPT
'''))
    C.append(code(r'''
fig, axes = plt.subplots(1, 2, figsize=(12, 3.4), sharey=True)
for ax, coh in zip(axes, ['R3', 'FRESHDEV']):
    t = RES.filter(pl.col('order').str.starts_with(coh + ':'))
    orders = t['order'].unique(maintain_order=True).to_list(); classes = sorted(t['cls'].unique().to_list())
    for j, o in enumerate(orders):
        vals = [t.filter((pl.col('order') == o) & (pl.col('cls') == c))['MRR@25'].to_list()[0] for c in classes]
        ax.bar(np.arange(len(classes)) + j * 0.38, vals, width=0.38, label=o.split(': ')[1])
    ax.set_xticks(np.arange(len(classes)) + 0.19); ax.set_xticklabels(classes); ax.set_title(coh + ' MRR@25'); ax.legend(fontsize=8)
plt.tight_layout(); plt.show()
'''))
    C.append(md('## 10. Shut down (H2O cannot restart in this JVM; restart the runtime to run again)'))
    C.append(code(r'''
hc.stop(stopSparkContext=True); spark.stop()
from pyspark import SparkContext       # in a live kernel spark.stop() leaves the py4j gateway JVM running
gw = SparkContext._gateway; proc = getattr(gw, 'proc', None); gw.shutdown()
if proc:
    proc.stdin.close(); print('gateway JVM exit code', proc.wait(timeout=120))
SparkContext._gateway = SparkContext._jvm = None
'''))
    C.append(md('## 11. Provenance'))
    C.append(code(r'''
for name in DATASETS:
    regenerate(name); print()
print(json.dumps({'runtime_s': round(time.monotonic() - T0, 1), 'kaggle': ON_KAGGLE, 'colab': ON_COLAB, 'java': JAVA_MAJOR, 'java_how': JAVA_HOW,
                  'features': len(FEATS), 'topk': TOPK, 'algos': list(MODELS), 'train_s': TRAIN_S, 'gpu': HAS_GPU,
                  'pandas_imported': 'pandas' in sys.modules,
                  'top100_sha256': hashlib.sha256(TOP_PATH.read_bytes()).hexdigest()[:16]}))
'''))
    return C


def main():
    nb = {'cells': cells(), 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                                          'language_info': {'name': 'python'}, 'colab': {'provenance': []}},
          'nbformat': 4, 'nbformat_minor': 5}
    for i, c in enumerate(nb['cells']):
        c['id'] = f'c{i:03d}'
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), '<cell>', 'exec')
    out = HERE / 'kaggle' / SLUG; out.mkdir(parents=True, exist_ok=True)
    b = (json.dumps(nb, indent=1) + '\n').encode(); (out / 'notebook.ipynb').write_bytes(b)
    meta = {'id': f'develuse/{SLUG}', 'title': 'CASMI26 H2O Sparkling Water reranker', 'code_file': 'notebook.ipynb', 'language': 'python',
            'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
            'dataset_sources': ['develuse/casmi26-e5full-foldsafe', 'develuse/casmi26-spectrum-to-smiles-inputs'],
            'competition_sources': [], 'kernel_sources': []}
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    print(json.dumps({'status': 'BUILT', 'cells': len(nb['cells']), 'code_cells': sum(c['cell_type'] == 'code' for c in nb['cells']),
                      'sha256': hashlib.sha256(b).hexdigest()}))


if __name__ == '__main__':
    main()
