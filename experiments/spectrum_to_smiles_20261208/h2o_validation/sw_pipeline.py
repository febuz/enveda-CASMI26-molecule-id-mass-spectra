#!/usr/bin/env python3
"""Sparkling Water (PySparkling) validation pipeline for node2.
Sections mirror the notebook cells. No pandas anywhere in the data path."""
import argparse, glob, hashlib, json, os, pathlib, re, resource, shutil, subprocess, sys, tarfile, time, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--java", choices=["auto", "temurin"], default="auto")
ap.add_argument("--image", choices=["jdk", "jre"], default="jdk")
ap.add_argument("--stage", choices=["full", "start"], default="full")
ap.add_argument("--algos", default="gbm,xgb")
ap.add_argument("--tag", default="sys")
ap.add_argument("--block-pandas", action="store_true")
ap.add_argument("--max-runtime", type=int, default=1500)
args = ap.parse_args()
if args.block_pandas:
    sys.modules["pandas"] = None          # any `import pandas` now raises ImportError

T = pathlib.Path(os.environ.get("T", "/media/knight2/claude-data/knight1/h2o_sw_test_20261208"))
OUT = T / "run" / f"out_{args.tag}"
OUT.mkdir(parents=True, exist_ok=True)
TIMES, RES = {}, {"args": vars(args), "python": sys.version.split()[0]}
def tick(name, t0):
    TIMES[name] = round(time.time() - t0, 2); print(f"[time] {name}: {TIMES[name]} s", flush=True)
def dump():
    (OUT / "result.json").write_text(json.dumps({"times": TIMES, "res": RES}, indent=1, default=str))

# ---------------- Cell A: Java detection + no-root Temurin 17 fallback ----------------
SUPPORTED_JAVA = {8, 11, 17}              # Spark 3.5: 8/11/17 (21 is not supported by Spark 3.5)
def java_major(java_bin):
    try:
        r = subprocess.run([java_bin, "-version"], capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    m = re.search(r'version "(\d+)(?:\.(\d+))?', r.stderr + r.stdout)
    if not m:
        return None
    v = int(m.group(1))
    return int(m.group(2)) if v == 1 else v

def ensure_java(dest_dir, force_download=False, image="jdk"):
    if not force_download:
        cands = [os.path.join(os.environ["JAVA_HOME"], "bin", "java")] if os.environ.get("JAVA_HOME") else []
        if shutil.which("java"):
            cands.append(shutil.which("java"))
        for j in cands:
            v = java_major(j)
            if v in SUPPORTED_JAVA:
                home = str(pathlib.Path(os.path.realpath(j)).parent.parent)
                os.environ["JAVA_HOME"] = home
                return home, v, "existing"
    api = ("https://api.adoptium.net/v3/assets/latest/17/hotspot"
           f"?architecture=x64&image_type={image}&os=linux&vendor=eclipse")
    with urllib.request.urlopen(api, timeout=60) as r:
        pkg = json.load(r)[0]["binary"]["package"]
    dest = pathlib.Path(dest_dir); dest.mkdir(parents=True, exist_ok=True)
    tgz = dest / pkg["name"]
    if not tgz.exists():
        urllib.request.urlretrieve(pkg["link"], tgz)
    h = hashlib.sha256()
    with open(tgz, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    if h.hexdigest() != pkg["checksum"]:
        tgz.unlink(); raise RuntimeError("Temurin checksum mismatch")
    with tarfile.open(tgz) as tf:
        top = tf.next().name.split("/")[0]
        if not (dest / top / "bin" / "java").exists():
            tf.extractall(dest, filter="data")
    home = str(dest / top)
    os.environ["JAVA_HOME"] = home
    os.environ["PATH"] = home + "/bin:" + os.environ["PATH"]
    return home, java_major(home + "/bin/java"), f"temurin-download ({pkg['name']}, {pkg['size']/1e6:.0f} MB)"

t0 = time.time()
home, jv, how = ensure_java(T / f"java_{args.image}", force_download=(args.java == "temurin"), image=args.image)
tick("java_setup", t0)
RES["java"] = dict(home=home, major=jv, how=how)
print("JAVA:", RES["java"], flush=True)

# ---------------- Cell B: Spark + H2OContext ----------------
os.environ["PYSPARK_PYTHON"] = sys.executable   # Python UDF workers must use this interpreter
t0 = time.time()
from pyspark.sql import SparkSession, Window, functions as F, types as ST
# Java 17: Sparkling Water's REST client touches sun.net.www.protocol.http (IllegalAccessError otherwise)
JOPTS = ("--add-opens=java.base/sun.net.www.protocol.http=ALL-UNNAMED "
         "--add-exports=java.base/sun.net.www.protocol.http=ALL-UNNAMED") if jv >= 9 else ""
spark = (SparkSession.builder.master("local[8]").appName("sw-test")
         .config("spark.driver.memory", "8g")
         .config("spark.driver.extraJavaOptions", JOPTS)
         .config("spark.sql.shuffle.partitions", "16")
         .config("spark.ui.enabled", "false")
         .getOrCreate())
spark.sparkContext.setLogLevel("WARN")
tick("spark_start", t0)
jvm_pid = int(spark._jvm.java.lang.ProcessHandle.current().pid())
RES.update(spark=spark.version, jvm_pid=jvm_pid, py_pid=os.getpid(),
           jvm_java=spark._jvm.java.lang.System.getProperty("java.version"),
           jvm_home=spark._jvm.java.lang.System.getProperty("java.home"))
(OUT / "jvm_pid.txt").write_text(str(jvm_pid))

t0 = time.time()
from pysparkling import H2OContext, H2OConf
import h2o
conf = H2OConf().setLogDir(str(OUT / "h2ologs")).setIcedDir(str(T / "tmp" / "h2o_iced"))
if os.environ.get("SW_LOOPBACK", "1") == "1":   # shared box: keep H2O (no auth REST API) on loopback
    conf.setExtraProperties("-ip 127.0.0.1 -web_ip 127.0.0.1")
    # the driver-side Flow/REST proxy (port 54323) always binds 0.0.0.0 -> protect it with hash login
    import secrets
    _pw = secrets.token_urlsafe(24)
    REALM = T / "tmp" / "h2o_realm.properties"
    REALM.write_text(f"swtest: {_pw}\n"); os.chmod(REALM, 0o600)
    conf.setHashLoginEnabled().setLoginConf(str(REALM)).setUserName("swtest").setPassword(_pw)
hc = H2OContext.getOrCreate(conf)
tick("h2ocontext_start", t0)
h2o.no_progress()
RES["h2o_version"] = h2o.__version__
def probe(name, fn):
    try:
        RES[name] = fn()
    except Exception as e:
        RES[name] = f"probe failed: {e!r}"
probe("h2o_cluster_version", lambda: h2o.cluster().version)
probe("h2o_nodes", lambda: [{k: n.get(k) for k in ("ip_port", "nthreads", "num_cpus", "free_mem", "max_mem")}
                            for n in h2o.cluster().nodes])
def listening(pid):
    inodes = set()
    for fd in glob.glob(f"/proc/{pid}/fd/*"):
        try:
            l = os.readlink(fd)
        except OSError:
            continue
        if l.startswith("socket:["):
            inodes.add(l[8:-1])
    out = []
    for fam in ("tcp", "tcp6"):
        for line in open(f"/proc/net/{fam}").read().splitlines()[1:]:
            f = line.split()
            if f[3] == "0A" and f[9] in inodes:
                a, port = f[1].split(":")
                ip = ".".join(str(int(a[i:i + 2], 16)) for i in (6, 4, 2, 0)) if fam == "tcp" else a
                out.append(f"{fam} {ip}:{int(port, 16)}")
    return sorted(out)
probe("jvm_listening", lambda: listening(jvm_pid))
def unauth_status():
    import urllib.error
    try:
        return urllib.request.urlopen(f"http://127.0.0.1:{hc._client_port}/3/Cloud", timeout=10).status
    except urllib.error.HTTPError as e:
        return e.code
probe("proxy_unauthenticated_http_status", unauth_status)
probe("hc_str_head", lambda: [l for l in str(hc).splitlines() if l.strip()][:14])
dump()

def descendants(pid):
    out, todo = [], [pid]
    while todo:
        p = todo.pop()
        for c in glob.glob(f"/proc/{p}/task/*/children"):
            try:
                kids = [int(x) for x in open(c).read().split()]
            except OSError:
                kids = []
            out += kids; todo += kids
    return sorted(set(out))

def peak_rss_gb(pid):
    try:
        for line in open(f"/proc/{pid}/status"):
            if line.startswith("VmHWM"):
                return round(int(line.split()[1]) / 2**20, 2)
    except OSError:
        return None

if args.stage == "start":
    t0 = time.time()
    tiny = spark.range(0, 1000).withColumn("x", F.rand(1)).withColumn("y", (F.col("x") > 0.5).cast("int"))
    hf = hc.asH2OFrame(tiny, "tiny"); back = hc.asSparkFrame(hf).count()
    RES["tiny_roundtrip_rows"] = back
    tick("tiny_roundtrip", t0)
else:
    # ---------------- Cell C: parquet -> top-100 per _group -> H2OFrame ----------------
    PATH = "/media/knight2/claude-data/knight1/joint_matrix_20261206/e5full/r3_p00.parquet"
    META = {"_group", "key", "cls", "mid", "catv", "cond", "cohort", "cand_key", "label",
            "draw", "n_cand", "n_spectra", "baseline"}
    TOK = ("truth_", "inchikey", "cand_key", "cohort", "label", "cas9")
    NUMERIC = (ST.ByteType, ST.ShortType, ST.IntegerType, ST.LongType, ST.FloatType, ST.DoubleType, ST.DecimalType)

    @F.udf(returnType=ST.IntegerType())
    def fold_udf(key):                     # readable variant (needs Python workers / PYSPARK_PYTHON)
        return int(hashlib.sha256(("casmi26-v39ag-cv5|" + key).encode()).hexdigest(), 16) % 5
    # pure-Spark variant: 16 = 1 (mod 5), so int(hex, 16) % 5 == (sum of hex digits) % 5
    FOLD_EXPR = F.expr("aggregate(sequence(1, 64), 0L, (a, i) -> a + cast(conv(substr("
                       "sha2(concat('casmi26-v39ag-cv5|', key), 256), i, 1), 16, 10) as bigint)) % 5").cast("int")

    t0 = time.time()
    raw = spark.read.parquet(PATH)
    feats = [f.name for f in raw.schema.fields if isinstance(f.dataType, NUMERIC)
             and f.name not in META and not any(t in f.name.lower() for t in TOK)]
    w = Window.partitionBy("_group").orderBy(F.col("baseline").desc(), F.col("cand_key").asc())
    top = (raw.withColumn("brank", F.row_number().over(w)).where(F.col("brank") <= 100)
              .withColumn("y", (F.col("label").cast("double") > 0).cast("int"))
              .withColumn("fold", FOLD_EXPR).withColumn("fold_udf", fold_udf("key"))
              .coalesce(1).withColumn("rid", F.monotonically_increasing_id()))
    (top.select(["rid", "_group", "key", "cls", "brank", "baseline", "y", "fold", "fold_udf"] + feats)
        .write.mode("overwrite").parquet(str(OUT / "top100")))
    top = spark.read.parquet(str(OUT / "top100"))     # materialised: rid is now stable
    RES["raw_rows"] = raw.count(); RES["top_rows"] = top.count(); RES["n_feats"] = len(feats)
    RES["fold_expr_vs_udf_mismatch"] = top.where(F.col("fold") != F.col("fold_udf")).count()
    RES["fold_sizes_rows"] = {r["fold"]: r["count"] for r in top.groupBy("fold").count().collect()}
    RES["feats"] = feats
    tick("spark_read_window_write", t0)

    t0 = time.time()
    hf = hc.asH2OFrame(top.select(["rid", "fold", "y"] + feats), "top100")
    hf["y"] = hf["y"].asfactor()
    tick("asH2OFrame", t0)
    RES["hf_dim"] = hf.dim
    tc = {}
    for c, t in hf.types.items():
        tc[t] = tc.get(t, 0) + 1
    RES["hf_types"] = tc
    dump()

    # ---------------- Cell D: GBM + XGBoost with fold_column ----------------
    from h2o.estimators import H2OGradientBoostingEstimator, H2OXGBoostEstimator
    common = dict(ntrees=200, max_depth=6, learn_rate=0.05, seed=20261208, fold_column="fold",
                  keep_cross_validation_predictions=True, keep_cross_validation_models=True,
                  score_tree_interval=50, max_runtime_secs=args.max_runtime)
    RES["xgb_available"] = H2OXGBoostEstimator.available()
    models = {}
    if "gbm" in args.algos:
        t0 = time.time()
        m = H2OGradientBoostingEstimator(model_id="gbm_top100", **common)
        m.train(x=feats, y="y", training_frame=hf)
        tick("train_gbm_5fold", t0); models["gbm"] = m
    if "xgb" in args.algos and RES["xgb_available"]:
        t0 = time.time()
        m = H2OXGBoostEstimator(model_id="xgb_top100", tree_method="hist", backend="cpu", **common)
        m.train(x=feats, y="y", training_frame=hf)
        tick("train_xgb_5fold", t0); models["xgb"] = m
    for k, m in models.items():
        probe(f"{k}_ntrees_built", lambda: m._model_json["output"]["model_summary"]["number_of_trees"])
        probe(f"{k}_cv_auc", lambda: m.auc(xval=True))
        probe(f"{k}_train_auc", lambda: m.auc(train=True))
    dump()

    # ---------------- Cell E: OOF + in-fold scores back to Spark -> parquet (no pandas) ----------------
    for k, m in models.items():
        t0 = time.time()
        parts = [hf[["rid", "fold"]], m.cross_validation_holdout_predictions()[["p1"]]]
        cvms = m.cross_validation_models()
        for cm in cvms:
            parts.append(cm.predict(hf)[["p1"]])
        fr = parts[0].cbind(parts[1:])
        fr.columns = ["rid", "fold", "oof"] + [f"cv{i}" for i in range(len(cvms))]
        hc.asSparkFrame(fr).write.mode("overwrite").parquet(str(OUT / f"scores_{k}"))
        tick(f"export_scores_{k}", t0)
    RES["jvm_peak_rss_gb"] = peak_rss_gb(jvm_pid)
    dump()

# ---------------- Cell G: shutdown ----------------
kids = descendants(jvm_pid)
RES["jvm_children_before_stop"] = kids
RES["jvm_peak_rss_gb"] = peak_rss_gb(jvm_pid)
t0 = time.time()
hc.stop(stopSparkContext=True)        # H2O cannot be restarted in this JVM afterwards
spark.stop()
from pyspark import SparkContext       # in a live kernel spark.stop() leaves the py4j gateway JVM running
gw = SparkContext._gateway; proc = getattr(gw, "proc", None)
RES["gateway_proc_pid"] = proc.pid if proc else None
gw.shutdown()
if proc:
    proc.stdin.close(); RES["gateway_exit_code"] = proc.wait(timeout=120)
SparkContext._gateway = SparkContext._jvm = None
tick("shutdown", t0)
time.sleep(2)
if os.environ.get("SW_LOOPBACK", "1") == "1":
    REALM.unlink(missing_ok=True)
RES["alive_after_shutdown"] = [p for p in [jvm_pid] + kids if os.path.exists(f"/proc/{p}")]
RES["py_maxrss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, 2)
RES["pandas_imported"] = sys.modules.get("pandas") is not None
(OUT / "pids.txt").write_text(" ".join(str(p) for p in [jvm_pid] + kids))
dump()
print(json.dumps({"times": TIMES}, indent=1))
