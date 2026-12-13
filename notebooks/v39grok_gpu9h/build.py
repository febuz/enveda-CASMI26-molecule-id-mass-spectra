"""Build v39grok_gpu9h.ipynb from the v39grok-quick skeleton.

Kept verbatim from the skeleton: the RDKit offline-wheel cell, the 27-stratum
feature vector, the embedded 1000-row training payload, the chunked LightGBM
fit, rank_stratum and candidates_for. New: a 9-hour GPU budget spent on a
spectrum -> Morgan fingerprint network trained on the full competition
train.parquet, real mass-window candidates from the competition catalogues,
validated ranking weights on a molecule-disjoint holdout, and a checkpointed
submission after every ensemble member.

Run:  python3 build.py   (writes v39grok_gpu9h.ipynb next to this file)
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKELETON = HERE / "skeleton_v39grok_quick.ipynb"
OUT = HERE / "v39grok_gpu9h.ipynb"

sk = json.loads(SKELETON.read_text())
sk_src = ["".join(c["source"]) for c in sk["cells"]]
SK_RDKIT, SK_CONST, SK_FEATURE, SK_PAYLOAD = sk_src[9], sk_src[11], sk_src[19], sk_src[21]
SK_RANK, SK_CAND = sk_src[17], sk_src[25]
assert "rdkit" in SK_RDKIT and "PAYLOAD = '''" in SK_PAYLOAD and "def candidates_for" in SK_CAND

cells = []
def md(s): cells.append(dict(cell_type="markdown", metadata={}, source=s.strip("\n")))
def code(s): cells.append(dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s.strip("\n")))

md("""
# v39grok-gpu9h

The 9-hour GPU version of `v39grok-quick`. GROK is still in the name. This is not V40.

The skeleton stays: the switch, the float64 mass math, the 27 logic models and the audit before writing. Two limits of the skeleton are removed:

* The skeleton could only propose the 1000 structures in its embedded payload. Here the candidates come from the competition catalogues plus every training identity, in a ppm window around the neutral mass.
* The skeleton ranked by ppm only. Here a spectrum-to-fingerprint network is trained on the full `train.parquet` on the GPU, for as long as the 9-hour budget allows. Candidates are ranked by fingerprint agreement plus ppm, with weights chosen on molecule-disjoint training identities.

The skeleton's 27-stratum lists remain as the tail filler, so every list still reaches 25 when the window is thin.

The 0.385 incumbent is not used as a gate or a base here. No leaderboard score is claimed. The holdout numbers this notebook prints are development numbers, not a public or private score.
""")

md("""
## How to read this notebook

The order is: switch, checks, mass math, the skeleton models, the training spectra, the test spectra, the candidate windows, the GPU network, ranking and checkpointed writing, the final audit.

Every cell prints what it decided. A failed check stops the run. There is no synthetic data and no placeholder list. If an input is missing the run stops and names it.
""")

md("""
## The training switch

`LIVE_SUBMISSION = True` is the 9-hour GPU run: a wall budget of 9 hours with a 40-minute safety margin, all training spectra, a holdout of 1500 identities, a network of width 4096, up to 60 epochs per member and up to 20 members, as many as fit before the inference reserve.

`LIVE_SUBMISSION = False` is the short proof run: 20 minutes, 60000 training spectra, 200 holdout identities, width 1024, 3 epochs per member and 2 members. It may run on a CPU. The live branch refuses to start without a GPU, because 9 hours on a CPU would not finish the same work.

A `submission.csv` is written after the first member and rewritten after every later member. If Kaggle stops the run, the file of the last finished member is the one that remains.
""")

code("""
import os, time
T0 = time.time()

LIVE_SUBMISSION = True
if os.environ.get("CASMI_LIVE") in ("0", "1"):          # local smoke tests only; Kaggle uses the flag above
    LIVE_SUBMISSION = os.environ["CASMI_LIVE"] == "1"

if LIVE_SUBMISSION:
    BRANCH = "live"
    WALL_SECONDS = 9 * 60 * 60
    SAFETY_SECONDS = 40 * 60
    INFER_RESERVE_SECONDS = 35 * 60
    MAX_TRAIN_SPECTRA = None
    HOLDOUT_IDS = 1500
    MEMBER_EPOCHS = 60
    MAX_MEMBERS = 20
    WIDTH = 4096
    EVAL_EVERY = 5
    REQUIRE_GPU = True
else:
    BRANCH = "test"
    WALL_SECONDS = int(os.environ.get("CASMI_WALL_SECONDS", 20 * 60))
    SAFETY_SECONDS = 3 * 60
    INFER_RESERVE_SECONDS = 4 * 60
    MAX_TRAIN_SPECTRA = int(os.environ.get("CASMI_MAX_SPECTRA", 60000))
    HOLDOUT_IDS = 200
    MEMBER_EPOCHS = int(os.environ.get("CASMI_EPOCHS", 3))
    MAX_MEMBERS = 2
    WIDTH = 1024
    EVAL_EVERY = 1
    REQUIRE_GPU = False

USE_CRYSTAL = True                   # the crystal dimension: needs cod_crystal_features.parquet (build_cod_crystal_table.py)
if os.environ.get("CASMI_CRYSTAL") in ("0", "1"):
    USE_CRYSTAL = os.environ["CASMI_CRYSTAL"] == "1"
SKELETON_ROUNDS = 80                 # the skeleton's 27-stratum fit; it is the tail filler, so both branches keep its proven setting
PPM_WINDOW = 10.0
MAX_CANDIDATES = 300
EXPECTED_IDS = int(os.environ.get("CASMI_EXPECTED_IDS", 400))
SEED = 20261210

def seconds_left():
    return T0 + WALL_SECONDS - SAFETY_SECONDS - time.time()

print("branch", BRANCH, "| wall_s", WALL_SECONDS, "| safety_s", SAFETY_SECONDS, "| infer_reserve_s", INFER_RESERVE_SECONDS)
print("max_train_spectra", MAX_TRAIN_SPECTRA, "| holdout_ids", HOLDOUT_IDS, "| member_epochs", MEMBER_EPOCHS, "| max_members", MAX_MEMBERS,
      "| width", WIDTH, "| eval_every", EVAL_EVERY)
""")

md("""
## RDKit offline

Unchanged from the skeleton: install the attached `rdkit-2026-3-3` wheel for the running Python, with the internet off. Nothing happens when RDKit is already importable.
""")
code(SK_RDKIT)

code("""
import base64, gzip, hashlib, json, math, multiprocessing, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import torch
import torch.nn as nn
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdFingerprintGenerator

RDLogger.DisableLog("rdApp.*")
torch.manual_seed(SEED); np.random.seed(SEED)
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
GPU_NAME = torch.cuda.get_device_name(0) if DEVICE.type == "cuda" else "none"
if REQUIRE_GPU and DEVICE.type != "cuda":
    raise SystemExit("the live branch needs a GPU accelerator; none is visible")
N_WORKERS = max(1, min(4, os.cpu_count() or 1))
print("python", sys.version.split()[0], "| lightgbm", lgb.__version__, "| numpy", np.__version__, "| torch", torch.__version__)
print("device", DEVICE, "| gpu", GPU_NAME, "| cpu_workers", N_WORKERS)
""")

md("""
## Where the inputs are

On Kaggle the competition mount is `/kaggle/input`. `CASMI_INPUT` points somewhere else for a local run. `train.parquet`, `test.parquet` and at least one candidate catalogue are required. Every catalogue file found is used, and each is printed with its row count.
""")
code("""
ROOTS = [Path(p) for p in (os.environ.get("CASMI_INPUT", ""), "/kaggle/input") if p and Path(p).is_dir()]

def find_all(pattern):
    hits = []
    for root in ROOTS:
        hits += [p for p in sorted(root.rglob(pattern)) if "sample_submission" not in str(p)]
    return hits

def find_one(name):
    hits = find_all(name)
    if not hits:
        raise SystemExit(name + " is not mounted under " + str([str(r) for r in ROOTS]))
    return hits[0]

TRAIN_PATH = find_one("train.parquet")
TEST_PATH = find_one("test.parquet")
CATALOG_PATHS = find_all("*candidate*catalog*.parquet")
if not CATALOG_PATHS:
    raise SystemExit("no *candidate*catalog*.parquet is mounted; the candidate windows need a real catalogue")
CRYSTAL_PATHS = find_all("cod_crystal_features.parquet")
if USE_CRYSTAL and not CRYSTAL_PATHS:
    raise SystemExit("USE_CRYSTAL is on but cod_crystal_features.parquet is not mounted; build it with build_cod_crystal_table.py "
                     "and attach it, or set USE_CRYSTAL = False")
OUT_DIR = Path("/kaggle/working") if Path("/kaggle/working").is_dir() else Path(os.environ.get("CASMI_WORK", "/tmp/v39grok_gpu9h_out"))
OUT_DIR.mkdir(parents=True, exist_ok=True)
print("train", TRAIN_PATH, pq.ParquetFile(TRAIN_PATH).metadata.num_rows, "rows")
print("test", TEST_PATH, pq.ParquetFile(TEST_PATH).metadata.num_rows, "rows")
for p in CATALOG_PATHS:
    print("catalog", p, pq.ParquetFile(p).metadata.num_rows, "rows", pq.read_schema(p).names)
print("out", OUT_DIR)
""")

md("""
## Neutral mass, float64

The ten competition adduct spellings with their declared offsets. Every value that enters a ppm ratio is `float64`.

The skeleton added 34.969402 for `[M+Cl]-`. The ion is M + Cl + e, so the neutral mass is the precursor minus 34.969402. That sign is fixed here. An unknown adduct uses the proton and the sign of the ionization mode, as in the skeleton.
""")
code("""
PROTON = np.float64("1.007276466812")
H2O = np.float64("18.010564684")
ADDUCT_OFFSET = {
    "[M+H]+": PROTON, "[M+NH4]+": np.float64("18.033823"), "[M-H2O+H]+": PROTON - H2O,
    "[M-2H2O+H]+": PROTON - 2 * H2O, "[M+Na]+": np.float64("22.989218"), "[M+K]+": np.float64("38.963158"),
    "[M-H]-": -PROTON, "[M-H2O-H]-": -PROTON - H2O, "[M+CH2O2-H]-": np.float64("44.998201"),
    "[M+Cl]-": np.float64("34.969402"),
}
COMP_ADDUCTS = tuple(ADDUCT_OFFSET)

def as64(value) -> np.float64:
    return np.float64(value)

def neutral_of(precursor, adduct, ionization="") -> np.float64:
    mz = as64(precursor)
    adduct = str(adduct)
    if adduct in ADDUCT_OFFSET:
        return as64(mz - ADDUCT_OFFSET[adduct])
    if adduct == "[2M+H]+":
        return as64((mz - PROTON) / as64(2))
    if adduct == "[2M-H]-":
        return as64((mz + PROTON) / as64(2))
    if str(ionization).lower().startswith("neg"):
        return as64(mz + PROTON)
    return as64(mz - PROTON)

def ppm_of(exact, neutral):
    return np.abs(as64(exact) - as64(neutral)) / as64(neutral) * as64("1e6")

assert abs(neutral_of(214.9, "[M+Cl]-") - as64("179.930598")) < 1e-9
print("neutral_example", neutral_of(180.0, "[M+H]+", "positive"), "| cl_example", neutral_of(214.9, "[M+Cl]-"))
""")

md("""
## Identity and fingerprints

The metric compares structures by InChIKey first block, after stereo and tautomer normalisation. The first block of the standard InChIKey has no stereo layer. It is used here to remove duplicates inside a list and to match the holdout truth.

The fingerprint is Morgan radius 2, 2048 bits, packed with `np.packbits` (most significant bit first). The network target and the candidate vectors use the same packing.
""")
code("""
N_BITS = 2048
_MORGAN = None

def identity_of(smiles):
    \"\"\"(ik14, exact_mass, packed_fp) or None when RDKit cannot parse the SMILES.\"\"\"
    global _MORGAN
    if _MORGAN is None:
        RDLogger.DisableLog("rdApp.*")
        _MORGAN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=N_BITS)
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        return None
    try:
        key = Chem.MolToInchiKey(mol)[:14]
    except Exception:
        return None
    if len(key) != 14:
        return None
    bits = _MORGAN.GetFingerprintAsNumPy(mol).astype(bool)
    return key, float(Descriptors.ExactMolWt(mol)), np.packbits(bits)

def _identity_chunk(chunk):
    return [identity_of(s) for s in chunk]

def identities_parallel(smiles_list, label):
    started = time.time()
    smiles_list = list(smiles_list)
    size = max(1, math.ceil(len(smiles_list) / (N_WORKERS * 8)))
    chunks = [smiles_list[i:i + size] for i in range(0, len(smiles_list), size)]
    out = []
    if N_WORKERS > 1 and len(smiles_list) > 2000:
        with ProcessPoolExecutor(N_WORKERS, mp_context=multiprocessing.get_context("fork")) as pool:   # workers never touch CUDA
            for part in pool.map(_identity_chunk, chunks):
                out += part
    else:
        for c in chunks:
            out += _identity_chunk(c)
    bad = sum(r is None for r in out)
    print(label, "structures", len(out), "unparsable", bad, "seconds", round(time.time() - started, 1))
    return dict(zip(smiles_list, out))

print("caffeine", identity_of("Cn1cnc2c1c(=O)n(C)c(=O)n2C")[:2])
""")

md("""
## The 27 logic models of the skeleton

This is the skeleton's code, unchanged: the 290-value feature vector, the embedded 1000 tested training rows, the chunked LightGBM fit, `rank_stratum` and `candidates_for`. Its role is the tail of each list: when the ppm window yields fewer than 25 distinct identities, the skeleton's stratum order fills the rest.

The skeleton's 80-round setting is used in both branches. On 1000 rows a longer fit has no measured benefit, and the 9 hours are spent on the fingerprint network instead.
""")
code(SK_CONST.replace("PROTON = np.float64", "SK_PROTON = np.float64").replace('"proton_dtype", PROTON.dtype', '"proton_dtype", SK_PROTON.dtype'))
code(SK_FEATURE)
code(SK_PAYLOAD)
code(SK_RANK)
code("""
def fit_under_cap(x, y, rounds: int, seconds: int):
    started = time.time()
    booster = None
    done = 0
    chunk = 20
    while done < rounds and (time.time() - started) < seconds:
        step = min(chunk, rounds - done)
        booster = lgb.train(
            {
                "objective": "multiclass", "num_class": 27, "learning_rate": 0.1, "num_leaves": 15,
                "min_data_in_leaf": 5, "feature_fraction": 0.9, "bagging_fraction": 0.8, "bagging_freq": 1,
                "seed": 20261210, "feature_fraction_seed": 20261210, "bagging_seed": 20261210,
                "deterministic": True, "force_row_wise": True, "verbose": -1, "num_threads": 4, "metric": "None",
            },
            lgb.Dataset(x, y),
            num_boost_round=step,
            init_model=booster,
        )
        done += step
    print("rounds_done", done, "elapsed_s", round(time.time() - started, 3), "cap_s", seconds)
    if booster is None:
        raise SystemExit("training produced no model")
    return booster

booster = fit_under_cap(x_train, y_train, SKELETON_ROUNDS, 10 * 60)
print("fit_set_accuracy_not_a_score", float((booster.predict(x_train).argmax(axis=1) == y_train).mean()))
""")
code(SK_CAND)

md("""
## Spectrum vectors for the network

Peaks are binned at 1 Da for m/z 0 to 1000 and for neutral loss 0 to 500. Intensities are square-rooted, and each half is divided by its row maximum. The adduct one-hot, the polarity, the precursor/1000 and log peak count are appended.

The binning works on whole Arrow batches with `np.bincount`, so the full training file is read without a Python loop over peaks.
""")
code("""
NB_MZ, NB_LOSS = 1000, 500
N_META = len(COMP_ADDUCTS) + 1 + 3
N_IN = NB_MZ + NB_LOSS + N_META
POSITIVE = {a for a, off in ADDUCT_OFFSET.items() if a.endswith("+")}

def spectra_matrix(precursor, adducts, mz_lists, int_lists):
    \"\"\"precursor: float64 array; adducts: list of str; mz_lists, int_lists: pyarrow list arrays.\"\"\"
    n = len(precursor)
    mz_len = pc.fill_null(pc.list_value_length(mz_lists), 0).to_numpy(zero_copy_only=False).astype(np.int64)
    it_len = pc.fill_null(pc.list_value_length(int_lists), 0).to_numpy(zero_copy_only=False).astype(np.int64)
    ok_row = (mz_len == it_len) & (mz_len > 0) & np.isfinite(precursor)
    mz = pc.list_flatten(mz_lists).to_numpy(zero_copy_only=False).astype(np.float64)
    it = pc.list_flatten(int_lists).to_numpy(zero_copy_only=False).astype(np.float64)
    if len(mz) != len(it):
        raise SystemExit("peak arrays disagree in length on %d rows" % int((mz_len != it_len).sum()))
    row = np.repeat(np.arange(n), mz_len)
    keep = ok_row[row] & np.isfinite(mz) & np.isfinite(it) & (it > 0)
    row, mz, it = row[keep], mz[keep], np.sqrt(it[keep])
    x = np.zeros((n, N_IN), np.float32)
    b = np.floor(mz).astype(np.int64)
    m = (b >= 0) & (b < NB_MZ)
    x[:, :NB_MZ] = np.bincount(row[m] * NB_MZ + b[m], weights=it[m], minlength=n * NB_MZ).reshape(n, NB_MZ)
    loss = precursor[row] - mz
    b = np.floor(loss).astype(np.int64)
    m = (b >= 0) & (b < NB_LOSS)
    x[:, NB_MZ:NB_MZ + NB_LOSS] = np.bincount(row[m] * NB_LOSS + b[m], weights=it[m], minlength=n * NB_LOSS).reshape(n, NB_LOSS)
    for lo, hi in ((0, NB_MZ), (NB_MZ, NB_MZ + NB_LOSS)):
        top = x[:, lo:hi].max(axis=1, keepdims=True)
        np.divide(x[:, lo:hi], top, out=x[:, lo:hi], where=top > 0)
    base = NB_MZ + NB_LOSS
    for i, a in enumerate(adducts):
        a = str(a)
        x[i, base + (COMP_ADDUCTS.index(a) if a in COMP_ADDUCTS else len(COMP_ADDUCTS))] = 1.0
        x[i, base + len(COMP_ADDUCTS) + 1] = 1.0 if (a in POSITIVE or a.endswith("+")) else -1.0
    x[:, base + len(COMP_ADDUCTS) + 2] = np.nan_to_num(precursor, nan=0.0) / 1000.0
    x[:, base + len(COMP_ADDUCTS) + 3] = np.log1p(mz_len) / 6.0
    return x, ok_row

print("n_in", N_IN)
""")

md("""
## Read the full training file

The file is read in Arrow batches. Each spectrum keeps the index of its structure. Structures are keyed by the `normalized_smiles` column, or `smiles` when that column is absent.

The holdout is a set of identities, chosen by a hash of the InChIKey first block. All spectra of a holdout identity stay out of training. The holdout is used to choose the ranking weights and to report a development MRR@25.
""")
code("""
schema = pq.read_schema(TRAIN_PATH).names
SMILES_COL = "normalized_smiles" if "normalized_smiles" in schema else "smiles"
need = [SMILES_COL, "adduct", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"]
missing = [c for c in need if c not in schema]
if missing:
    raise SystemExit("train.parquet lacks " + str(missing) + "; present " + str(schema))

started = time.time()
struct_index, struct_smiles = {}, []
pf = pq.ParquetFile(TRAIN_PATH)
N_ROWS = pf.metadata.num_rows
X_all = np.zeros((N_ROWS, N_IN), np.float16)      # preallocated: no second copy of the matrix at the end
S_parts, P_parts, A_parts = [], [], []
n_used = 0
rows_seen = 0
for batch in pf.iter_batches(batch_size=65536, columns=need):
    smiles = batch.column(SMILES_COL).to_pylist()
    adducts = batch.column("adduct").to_pylist()
    prec = batch.column("precursor_mz").to_numpy(zero_copy_only=False).astype(np.float64)
    x, ok = spectra_matrix(prec, adducts, batch.column("ms2_mzs"), batch.column("ms2_normalized_intensities"))
    sid = np.full(len(smiles), -1, np.int64)
    for i, s in enumerate(smiles):
        if ok[i] and s:
            j = struct_index.get(s)
            if j is None:
                j = struct_index[s] = len(struct_smiles)
                struct_smiles.append(s)
            sid[i] = j
    keep = sid >= 0
    k = int(keep.sum())
    X_all[n_used:n_used + k] = x[keep]
    n_used += k
    S_parts.append(sid[keep])
    P_parts.append(prec[keep])
    A_parts += [str(a) for a, k in zip(adducts, keep) if k]
    rows_seen += len(smiles)
X_all = X_all[:n_used]
S_all = np.concatenate(S_parts); FILE_PREC = np.concatenate(P_parts); FILE_ADD = A_parts
del S_parts, P_parts
print("train_rows", rows_seen, "| usable_spectra", len(S_all), "| structures", len(struct_smiles), "| seconds", round(time.time() - started, 1))

STRUCT = identities_parallel(struct_smiles, "train")
struct_ok = np.array([STRUCT[s] is not None for s in struct_smiles])
struct_key = np.array([STRUCT[s][0] if STRUCT[s] else "" for s in struct_smiles], dtype=object)
FP_TRAIN = np.zeros((len(struct_smiles), N_BITS // 8), np.uint8)
for j, s in enumerate(struct_smiles):
    if STRUCT[s]:
        FP_TRAIN[j] = STRUCT[s][2]

def holdout_bucket(key):
    return int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)

unique_keys = sorted({k for k in struct_key if k})
ranked_keys = sorted(unique_keys, key=holdout_bucket)
HOLDOUT_KEYS = set(ranked_keys[:HOLDOUT_IDS])
is_hold_struct = np.array([k in HOLDOUT_KEYS for k in struct_key])
spec_ok = struct_ok[S_all]
hold_spec = spec_ok & is_hold_struct[S_all]
train_spec = np.flatnonzero(spec_ok & ~is_hold_struct[S_all])
if MAX_TRAIN_SPECTRA is not None and len(train_spec) > MAX_TRAIN_SPECTRA:
    train_spec = np.sort(np.random.default_rng(SEED).choice(train_spec, MAX_TRAIN_SPECTRA, replace=False))
print("identities", len(unique_keys), "| holdout_identities", len(HOLDOUT_KEYS), "| holdout_spectra", int(hold_spec.sum()),
      "| training_spectra", len(train_spec))
""")

md("""
## Read the test spectra

One list per `molecule_id`. Every spectrum with peaks enters the network, and the predictions of a molecule's spectra are averaged. The neutral mass is the median over its spectra. The skeleton classifier still reads the first spectrum with peaks, as it did before.
""")
code("""
tcols = ["molecule_id", "adduct", "ionization_mode", "precursor_mz", "ms2_mzs", "ms2_normalized_intensities"]
tschema = pq.read_schema(TEST_PATH).names
if [c for c in tcols if c not in tschema]:
    raise SystemExit("test.parquet lacks " + str([c for c in tcols if c not in tschema]))
ttab = pq.read_table(TEST_PATH, columns=tcols)
t_prec = ttab.column("precursor_mz").to_numpy().astype(np.float64)
t_add = [str(a) for a in ttab.column("adduct").to_pylist()]
t_ion = [str(a) for a in ttab.column("ionization_mode").to_pylist()]
t_mid = [str(m) for m in ttab.column("molecule_id").to_pylist()]
X_test, t_ok = spectra_matrix(t_prec, t_add, ttab.column("ms2_mzs").combine_chunks(), ttab.column("ms2_normalized_intensities").combine_chunks())
mzs_py = ttab.column("ms2_mzs").to_pylist(); ints_py = ttab.column("ms2_normalized_intensities").to_pylist()

TEST, order = {}, []
for i, mid in enumerate(t_mid):
    if mid not in TEST:
        TEST[mid] = dict(rows=[], neutrals=[], skel=None)
        order.append(mid)
    if not t_ok[i]:
        continue
    TEST[mid]["rows"].append(i)
    TEST[mid]["neutrals"].append(neutral_of(t_prec[i], t_add[i], t_ion[i]))
    if TEST[mid]["skel"] is None:
        TEST[mid]["skel"] = feature_of(t_prec[i], t_add[i], mzs_py[i], ints_py[i])
empty = [m for m in order if not TEST[m]["rows"]]
if empty:
    raise SystemExit("no spectrum with peaks for " + str(empty[:5]))
for m in order:
    TEST[m]["neutral"] = as64(np.median(np.array(TEST[m]["neutrals"], np.float64)))
skel_proba = booster.predict(np.vstack([TEST[m]["skel"] for m in order]))
if skel_proba.shape != (len(order), 27):
    raise SystemExit("probability shape " + str(skel_proba.shape))
print("test_molecules", len(order), "| test_spectra", int(t_ok.sum()), "| expected", EXPECTED_IDS)
if len(order) != EXPECTED_IDS:
    raise SystemExit("expected %d molecules, found %d" % (EXPECTED_IDS, len(order)))
""")

md("""
## Candidate windows

The holdout neutral mass comes from the measured training precursor and adduct, exactly as on the test file.

The pool is every catalogue row plus every training identity, sorted by exact mass. For each query, the window is ±10 ppm around the neutral mass. The 300 rows nearest in ppm are kept, and one row per InChIKey first block survives.

Holdout queries use the same pool. Their truth is in the pool because training identities are in the pool. So the script also prints how often the truth is in the window from the catalogues alone. That share is the honest recall of the catalogue.
""")
code("""
pool_parts = []
for p in CATALOG_PATHS:
    names = pq.read_schema(p).names
    scol = "smiles" if "smiles" in names else ("normalized_smiles" if "normalized_smiles" in names else None)
    mcol = next((c for c in ("mass", "exact_mass", "monoisotopic_mass") if c in names), None)
    if scol is None:
        raise SystemExit(str(p) + " has no smiles column: " + str(names))
    t = pd.read_parquet(p, columns=[scol] + ([mcol] if mcol else []))
    t = t.rename(columns={scol: "smiles", mcol: "mass"} if mcol else {scol: "smiles"})
    if mcol is None:
        ids = identities_parallel(t.smiles.unique(), "catalog_mass " + p.name)
        t["mass"] = t.smiles.map(lambda s: ids[s][1] if ids.get(s) else np.nan)
    t["from_catalog"] = True
    pool_parts.append(t[["smiles", "mass", "from_catalog"]])
train_pool = pd.DataFrame({"smiles": [s for s in struct_smiles if STRUCT[s]],
                           "mass": [STRUCT[s][1] for s in struct_smiles if STRUCT[s]], "from_catalog": False})
POOL = pd.concat(pool_parts + [train_pool], ignore_index=True)
POOL = POOL[np.isfinite(POOL.mass.to_numpy(np.float64))]
POOL = POOL.sort_values(["smiles", "from_catalog"], ascending=[True, False]).drop_duplicates("smiles")
POOL = POOL.sort_values(["mass", "smiles"]).reset_index(drop=True)
POOL_MASS = POOL.mass.to_numpy(np.float64); POOL_SMILES = POOL.smiles.to_numpy(object); POOL_CAT = POOL.from_catalog.to_numpy(bool)
print("pool", len(POOL), "| from_catalog", int(POOL_CAT.sum()), "| training_identities", int((~POOL_CAT).sum()))

def window(neutral):
    w = float(neutral) * PPM_WINDOW * 1e-6
    lo, hi = np.searchsorted(POOL_MASS, float(neutral) - w), np.searchsorted(POOL_MASS, float(neutral) + w)
    idx = np.arange(lo, hi)
    if len(idx) > MAX_CANDIDATES * 2:
        idx = idx[np.argsort(np.abs(POOL_MASS[idx] - float(neutral)), kind="stable")[: MAX_CANDIDATES * 2]]
    return idx

# holdout queries: spectra of holdout identities, grouped by identity key
hold_rows = np.flatnonzero(hold_spec)
HOLD = {}
for r in hold_rows:
    k = struct_key[S_all[r]]
    HOLD.setdefault(k, dict(rows=[], smiles=struct_smiles[S_all[r]]))["rows"].append(r)
for h in HOLD.values():
    h["neutral"] = as64(np.median([neutral_of(FILE_PREC[r], FILE_ADD[r]) for r in h["rows"]]))
print("holdout_queries", len(HOLD))
""")

code("""
def build_lists(queries):
    windows = {q: window(v["neutral"]) for q, v in queries.items()}
    need = sorted({POOL_SMILES[i] for idx in windows.values() for i in idx} - set(CAND))
    CAND.update(identities_parallel(need, "candidates"))
    for q, idx in windows.items():
        idx = idx[np.argsort(np.abs(POOL_MASS[idx] - float(queries[q]["neutral"])), kind="stable")]
        seen, keep = set(), []
        for i in idx:
            ident = CAND.get(POOL_SMILES[i])
            if ident is None or ident[0] in seen:
                continue
            seen.add(ident[0]); keep.append(i)
            if len(keep) == MAX_CANDIDATES:
                break
        queries[q]["cand"] = np.array(keep, np.int64)
        queries[q]["ppm"] = np.array([ppm_of(POOL_MASS[i], queries[q]["neutral"]) for i in keep], np.float64)
        queries[q]["fp"] = np.vstack([CAND[POOL_SMILES[i]][2] for i in keep]) if keep else np.zeros((0, N_BITS // 8), np.uint8)
        queries[q]["keys"] = [CAND[POOL_SMILES[i]][0] for i in keep]
        queries[q]["catalog"] = POOL_CAT[keep] if keep else np.zeros(0, bool)

CAND = {}
started = time.time()
build_lists(TEST); build_lists(HOLD)
in_list = [k in set(h["keys"]) for k, h in HOLD.items()]
in_cat = [any(c and kk == k for kk, c in zip(h["keys"], h["catalog"])) for k, h in HOLD.items()]
sizes = [len(v["cand"]) for v in TEST.values()]
print("test_window_size median", int(np.median(sizes)), "min", min(sizes), "max", max(sizes), "| empty", sum(s == 0 for s in sizes))
print("holdout_truth_in_window", round(float(np.mean(in_list)), 4), "| truth_in_window_from_catalogues_only", round(float(np.mean(in_cat)), 4))
print("candidate_seconds", round(time.time() - started, 1), "| seconds_left", int(seconds_left()))
""")

md("""
## The GPU network

The network is an MLP from the 1,514-value spectrum vector to 2,048 fingerprint logits: an input layer, two residual blocks of width `WIDTH` (4,096 live) with LayerNorm, GELU and dropout, and a linear head. The loss is binary cross-entropy against the packed Morgan bits of the spectrum's structure.

Training uses AdamW, one warm-up epoch, a cosine schedule, mixed precision on the GPU, and batches of 2,048. The spectra matrix is copied to the GPU when it fits in 60% of free memory. Otherwise batches are streamed from pinned memory.

Every `EVAL_EVERY` epochs the holdout loss is measured, and the member keeps the weights of its best holdout epoch. The holdout loss is binary cross-entropy on the holdout fingerprints. The ranking weight is chosen later, on MRR@25.

Each member uses a different seed. A member starts only if its epochs fit before the inference reserve, measured from the first epoch. When they do not fit, the epoch count is shortened, with a minimum of 2.
""")
code("""
class Block(nn.Module):
    def __init__(self, width, drop):
        super().__init__()
        self.f = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, width), nn.GELU(), nn.Dropout(drop))
    def forward(self, x):
        return x + self.f(x)

class FPNet(nn.Module):
    def __init__(self, n_in=N_IN, width=WIDTH, n_out=N_BITS, drop=0.2):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(n_in, width), nn.GELU(), nn.Dropout(drop))
        self.blocks = nn.Sequential(Block(width, drop), Block(width, drop))
        self.head = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, n_out))
    def forward(self, x):
        return self.head(self.blocks(self.inp(x)))

SHIFTS = torch.arange(7, -1, -1, device=DEVICE, dtype=torch.uint8)
FP_T = torch.from_numpy(FP_TRAIN).to(DEVICE)
S_T = torch.from_numpy(S_all).to(DEVICE)
use_amp = DEVICE.type == "cuda"
x_bytes = X_all.nbytes
free = torch.cuda.mem_get_info()[0] if DEVICE.type == "cuda" else 0
X_ON_GPU = DEVICE.type == "cuda" and x_bytes < 0.6 * free
X_T = torch.from_numpy(X_all).to(DEVICE) if X_ON_GPU else torch.from_numpy(X_all)
if DEVICE.type == "cuda" and not X_ON_GPU:
    X_T = X_T.pin_memory()
TRAIN_IDX = torch.from_numpy(train_spec)
print("x_gb", round(x_bytes / 1e9, 2), "| x_on_gpu", X_ON_GPU, "| amp", use_amp)

def unpack(packed):
    return ((packed.unsqueeze(-1) >> SHIFTS) & 1).reshape(packed.shape[0], -1).float()

@torch.no_grad()
def predict(model, rows, batch=8192):
    model.eval()
    out = []
    for i in range(0, len(rows), batch):
        xb = torch.as_tensor(rows[i:i + batch])
        xb = xb.to(DEVICE, non_blocking=True).float()
        with torch.autocast(DEVICE.type, dtype=torch.float16, enabled=use_amp):
            out.append(torch.sigmoid(model(xb).float()).cpu())
    return torch.cat(out).numpy() if out else np.zeros((0, N_BITS), np.float32)

EPOCH_SECONDS = None
HOLD_IDX = torch.from_numpy(np.flatnonzero(hold_spec))

@torch.no_grad()
def holdout_loss(model, batch=8192):
    model.eval()
    total, n = 0.0, 0
    for i in range(0, len(HOLD_IDX), batch):
        idx = HOLD_IDX[i:i + batch]
        xb = X_T[idx.to(X_T.device)].to(DEVICE, non_blocking=True).float()
        yb = unpack(FP_T[S_T[idx.to(DEVICE)]])
        with torch.autocast(DEVICE.type, dtype=torch.float16, enabled=use_amp):
            total += float(nn.functional.binary_cross_entropy_with_logits(model(xb).float(), yb, reduction="sum"))
        n += yb.numel()
    model.train()
    return total / max(n, 1)

def train_member(seed, epochs, batch=2048, lr=1e-3):
    global EPOCH_SECONDS
    torch.manual_seed(seed)
    model = FPNet().to(DEVICE)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
    steps_per_epoch = max(1, len(TRAIN_IDX) // batch)
    total = steps_per_epoch * epochs
    warm = steps_per_epoch
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1.0, s / total))))
    lossf = nn.BCEWithLogitsLoss()
    gen = torch.Generator().manual_seed(seed)
    done_epochs = 0
    best = (float("inf"), None, 0)
    for ep in range(epochs):
        t_ep = time.time()
        model.train()
        perm = TRAIN_IDX[torch.randperm(len(TRAIN_IDX), generator=gen)]
        run = torch.zeros((), device=DEVICE)
        for s in range(steps_per_epoch):
            idx = perm[s * batch:(s + 1) * batch]
            xb = X_T[idx.to(X_T.device)].to(DEVICE, non_blocking=True).float()
            yb = unpack(FP_T[S_T[idx.to(DEVICE)]])
            with torch.autocast(DEVICE.type, dtype=torch.float16, enabled=use_amp):
                loss = lossf(model(xb).float(), yb)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt); scaler.update(); sched.step()
            run += loss.detach()
        done_epochs += 1
        hold_loss = None
        if (ep + 1) % EVAL_EVERY == 0 or ep + 1 == epochs:
            hold_loss = holdout_loss(model)
            if hold_loss < best[0]:
                best = (hold_loss, {k: v.detach().clone() for k, v in model.state_dict().items()}, ep + 1)
        EPOCH_SECONDS = time.time() - t_ep if EPOCH_SECONDS is None else 0.7 * EPOCH_SECONDS + 0.3 * (time.time() - t_ep)
        print("  seed", seed, "epoch", ep + 1, "/", epochs, "loss", round(float(run) / steps_per_epoch, 5),
              "holdout_loss", None if hold_loss is None else round(hold_loss, 5), "epoch_s", round(time.time() - t_ep, 1), "left_s", int(seconds_left()))
        if seconds_left() - INFER_RESERVE_SECONDS < 0:
            print("  stopping inside the member: inference reserve reached")
            if best[1] is None:
                best = (holdout_loss(model), {k: v.detach().clone() for k, v in model.state_dict().items()}, ep + 1)
            break
    model.load_state_dict(best[1])
    print("  kept epoch", best[2], "holdout_loss", round(best[0], 5))
    return model, best[2]
""")

md("""
## Rank, measure, write

A candidate's score is the soft Tanimoto between the predicted bit probabilities p and its fingerprint f: p·f / (Σp + Σf − p·f). A ppm penalty is added, `-a · ppm / 10`. The grid runs from 0 (fingerprint only) to 10 (ppm order, fingerprint as tie-break), so the ppm-only order of the skeleton is one of the choices. The weight `a` is chosen on one half of the holdout, by MRR@25, and the other half reports the result. This number is not a leaderboard score.

The final list takes the ranked window first and then the skeleton's stratum order, skipping identities already present, until 25. `CCO` is never a filler.
""")
code("""
A_GRID = (0.0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0, 3.0, 10.0)   # large a is ppm order with fingerprint tie-breaks

def soft_tanimoto(p, fp_packed):
    if len(fp_packed) == 0:
        return np.zeros(0)
    f = np.unpackbits(fp_packed, axis=1)[:, :N_BITS].astype(np.float32)
    inter = f @ p
    return inter / (p.sum() + f.sum(axis=1) - inter + 1e-9)

def query_probs(queries, models_probs):
    \"\"\"models_probs: list of arrays aligned with the row indexes used by each query.\"\"\"
    return {q: np.mean(models_probs[q], axis=0) for q in queries}

def ranked(q, p, a):
    s = soft_tanimoto(p, q["fp"]) - a * q["ppm"] / PPM_WINDOW
    return np.argsort(-s, kind="stable")

def mrr25(queries, probs, a, keys=None):
    rr, hit = [], []
    for k in (keys if keys is not None else list(queries)):
        q = queries[k]
        order_ = ranked(q, probs[k], a)
        ks = [q["keys"][i] for i in order_[:25]]
        rr.append(1.0 / (ks.index(k) + 1) if k in ks else 0.0)
        hit.append(k in q["keys"])
    return float(np.mean(rr)), float(np.mean(hit))

HOLD_KEYS = sorted(HOLD)
HALF_A = [k for k in HOLD_KEYS if holdout_bucket(k + "/a") % 2 == 0]
HALF_B = [k for k in HOLD_KEYS if k not in set(HALF_A)]

def choose_weight(hold_probs):
    on_a = {a: mrr25(HOLD, hold_probs, a, HALF_A)[0] for a in A_GRID}
    best = max(A_GRID, key=lambda a: (on_a[a], -a))
    report_b = mrr25(HOLD, hold_probs, best, HALF_B)[0]
    return best, on_a, report_b

def final_lists(test_probs, a, order_fn=None):
    rows = []
    for j, mid in enumerate(order):
        q = TEST[mid]
        chosen, keys = [], set()
        for i in (order_fn or ranked)(q, test_probs[mid], a) if len(q["cand"]) else []:
            sm, key = POOL_SMILES[q["cand"][i]], q["keys"][i]
            if key in keys or sm == "CCO":
                continue
            chosen.append(sm); keys.add(key)
            if len(chosen) == 25:
                break
        if len(chosen) < 25:
            filler, _primary = candidates_for(skel_proba[j], q["neutral"])
            for sm in filler:
                ident = CAND.get(sm) or identity_of(sm)
                CAND[sm] = ident
                if ident is None or ident[0] in keys or sm == "CCO":
                    continue
                chosen.append(sm); keys.add(ident[0])
                if len(chosen) == 25:
                    break
        rows.append((mid, chosen))
    return rows

def audit_and_write(rows, tag):
    lengths = [len(c) for _, c in rows]
    bad = sum(Chem.MolFromSmiles(s) is None for _, c in rows for s in c)
    dup = sum(len(c) != len(set(c)) for _, c in rows)
    cco_only = sum(c == ["CCO"] for _, c in rows)
    ids = {m for m, _ in rows}
    if len(rows) != EXPECTED_IDS or len(ids) != EXPECTED_IDS:
        raise SystemExit("expected %d molecules" % EXPECTED_IDS)
    if bad or dup or cco_only or min(lengths) < 1 or max(lengths) > 25 or any("," in s for _, c in rows for s in c):
        raise SystemExit("audit failed: bad=%d dup=%d cco_only=%d len=%d..%d" % (bad, dup, cco_only, min(lengths), max(lengths)))
    path = OUT_DIR / "submission.csv"
    tmp = OUT_DIR / "submission.csv.tmp"
    tmp.write_text("molecule_id,smiles\\n" + "".join(m + "," + ";".join(c) + "\\n" for m, c in rows))
    tmp.replace(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print("wrote", path, "| tag", tag, "| full_25", sum(n == 25 for n in lengths), "| len_min", min(lengths), "| sha256", digest)
    return digest
""")

md("""
## Train members until the budget is spent

Each loop trains one member, predicts the holdout and the test spectra, averages with the earlier members, chooses `a`, and rewrites `submission.csv`. The loop stops at `MAX_MEMBERS`, or when the next member cannot finish at least 2 epochs before the inference reserve.
""")
code("""
hold_rows_all = {k: np.array(h["rows"], np.int64) for k, h in HOLD.items()}
test_rows_all = {m: np.array(TEST[m]["rows"], np.int64) for m in order}
flat_hold = np.concatenate(list(hold_rows_all.values())); flat_test = np.concatenate(list(test_rows_all.values()))

def split_back(pred, groups):
    out, at = {}, 0
    for k, rows in groups.items():
        out[k] = pred[at:at + len(rows)].mean(axis=0); at += len(rows)
    return out

MEMBERS, SUM_HOLD, SUM_TEST, HISTORY, DIGEST = [], None, None, [], None
for m_i in range(MAX_MEMBERS):
    budget = seconds_left() - INFER_RESERVE_SECONDS
    epochs = MEMBER_EPOCHS
    if EPOCH_SECONDS is not None:
        epochs = min(MEMBER_EPOCHS, int(budget // (EPOCH_SECONDS * 1.1)))
        if epochs < 2:
            print("next member would get", epochs, "epochs; stopping with", len(MEMBERS), "members")
            break
    elif budget <= 0:
        raise SystemExit("no time left for the first member")
    t_m = time.time()
    model, done = train_member(SEED + 101 * m_i, epochs)
    ph = predict(model, X_all[flat_hold]); pt = predict(model, X_test[flat_test])
    SUM_HOLD = ph if SUM_HOLD is None else SUM_HOLD + ph
    SUM_TEST = pt if SUM_TEST is None else SUM_TEST + pt
    MEMBERS.append(dict(seed=SEED + 101 * m_i, epochs=done, seconds=round(time.time() - t_m, 1)))
    hold_member = split_back(ph, hold_rows_all)
    hold_ens = split_back(SUM_HOLD / len(MEMBERS), hold_rows_all)
    test_ens = split_back(SUM_TEST / len(MEMBERS), test_rows_all)
    a, on_a, on_b = choose_weight(hold_ens)
    member_mrr = mrr25(HOLD, hold_member, a)[0]
    ens_mrr, ens_hit = mrr25(HOLD, hold_ens, a)
    ppm_only = mrr25(HOLD, {k: np.zeros(N_BITS, np.float32) for k in HOLD}, 1.0)[0]
    fp_only = mrr25(HOLD, hold_ens, 0.0)[0]
    HISTORY.append(dict(member=len(MEMBERS), a=a, mrr25_member=round(member_mrr, 4), mrr25_ensemble=round(ens_mrr, 4),
                        mrr25_half_b=round(on_b, 4), ppm_only=round(ppm_only, 4), fp_only=round(fp_only, 4),
                        truth_in_window=round(ens_hit, 4), grid_half_a={str(k): round(v, 4) for k, v in on_a.items()}))
    print("member", len(MEMBERS), HISTORY[-1])
    DIGEST = audit_and_write(final_lists(test_ens, a), "member_%d" % len(MEMBERS))
    del model
    if DEVICE.type == "cuda":
        torch.cuda.empty_cache()
if not MEMBERS:
    raise SystemExit("no member was trained")
""")

md("""
## The crystal dimension

`cod_crystal_features.parquet` holds, for every candidate identity that has a crystal structure in the Crystallography Open Database: the number of COD entries, the cell, the density, the space group and a simulated powder-diffraction pattern in 50 detector bins. A candidate without a COD entry has `in_cod = 0` and empty crystal columns.

A LightGBM LambdaRank model reads, per candidate, the fingerprint score, the ppm error, the rank inside its list and the crystal columns. It is trained on half A of the holdout and measured on half B. Before the final fit a random N(0,1) column is added. Every feature with less gain than that column is removed, and then the column itself. Three numbers are printed for half B: the formula of the previous cell, the same ranker without the crystal columns, and the ranker with them. The difference between the last two is what the crystal dimension adds.

When at least one crystal feature survives the selection, the crystal ranker writes the final `submission.csv`, and the earlier file is kept as `submission_no_crystal.csv`. When none survives, there is no crystal information left to rank with, and the submission of the last member stands.

A separate test on public MassBank spectra found that crystal features do not improve the prediction of spectrum properties (see `CRYSTAL_TEST.md`). The half-B numbers below show whether they help ranking on this data.
""")
code("""
CRYSTAL = None
if USE_CRYSTAL:
    import shutil
    ctab = pd.read_parquet(CRYSTAL_PATHS[0])
    CRY_COLS = [c for c in ctab.columns if c not in ("ik14", "cod_id", "crystal_parsed", "n_cod_entries")]
    cry_vec = {k: np.concatenate([[1.0, n], v]).astype(np.float32)
               for k, n, v in zip(ctab.ik14, ctab.n_cod_entries, ctab[CRY_COLS].to_numpy(np.float32))}
    CRY_EMPTY = np.concatenate([[0.0, 0.0], np.full(len(CRY_COLS), np.nan)]).astype(np.float32)
    BASE_NAMES = ["soft_tanimoto", "ppm", "rank_frac", "list_size", "score_gap_to_top"]
    CRY_NAMES = ["in_cod", "n_cod_entries"] + CRY_COLS

    def pair_features(q, p):
        s = soft_tanimoto(p, q["fp"])
        n = len(s)
        rank = np.empty(n); rank[np.argsort(-s, kind="stable")] = np.arange(n)
        base = np.column_stack([s, q["ppm"], rank / max(n, 1), np.full(n, n), s.max() - s]).astype(np.float32)
        cry = np.vstack([cry_vec.get(k, CRY_EMPTY) for k in q["keys"]])
        return base, cry

    def fit_ranker(keys, with_crystal):
        X, y, groups = [], [], []
        for k in keys:
            q = HOLD[k]
            if k not in q["keys"] or len(q["keys"]) < 2:
                continue
            base, cry = pair_features(q, hold_ens[k])
            X.append(np.column_stack([base, cry]) if with_crystal else base)
            y.append(np.array([kk == k for kk in q["keys"]], np.int32)); groups.append(len(q["keys"]))
        if len(groups) < 20:
            raise SystemExit("only %d holdout lists can train the crystal ranker" % len(groups))
        params = dict(objective="lambdarank", learning_rate=0.05, num_leaves=15, min_data_in_leaf=20, feature_fraction=0.7,
                      lambda_l2=1.0, lambdarank_truncation_level=25, verbose=-1, num_threads=4, seed=SEED, deterministic=True, force_row_wise=True)
        X, y = np.vstack(X), np.concatenate(y)
        # random-probe selection: one N(0,1) column; every feature with less gain than the probe is removed, then the probe
        probe = np.random.default_rng(SEED).standard_normal(len(y)).astype(np.float32)
        gain = lgb.train(params, lgb.Dataset(np.column_stack([X, probe]), y, group=groups), 200).feature_importance("gain")
        keep = np.flatnonzero(gain[:-1] > gain[-1])
        if len(keep) == 0:
            keep = np.array([0])
        return lgb.train(params, lgb.Dataset(X[:, keep], y, group=groups), 200), keep, len(groups)

    def ranker_order(model, keep, with_crystal):
        def order_fn(q, p, a):
            base, cry = pair_features(q, p)
            X = np.column_stack([base, cry]) if with_crystal else base
            return np.argsort(-model.predict(X[:, keep]), kind="stable")
        return order_fn

    def mrr25_with(order_fn, keys):
        rr = []
        for k in keys:
            q = HOLD[k]
            ks = [q["keys"][i] for i in order_fn(q, hold_ens[k], a)[:25]]
            rr.append(1.0 / (ks.index(k) + 1) if k in ks else 0.0)
        return float(np.mean(rr))

    m_plain, keep_plain, n_lists = fit_ranker(HALF_A, False)
    m_cry, keep_cry, _ = fit_ranker(HALF_A, True)
    names = [(BASE_NAMES + CRY_NAMES)[i] for i in keep_cry]
    gain = m_cry.feature_importance("gain"); is_cry = keep_cry >= len(BASE_NAMES)
    covered = float(np.mean([any(k in cry_vec for k in TEST[m]["keys"]) for m in order]))
    CRYSTAL = dict(
        table=str(CRYSTAL_PATHS[0]), identities_in_table=int(len(ctab)), training_lists=n_lists,
        candidates_in_cod_share=round(float(np.mean([k in cry_vec for m in order for k in TEST[m]["keys"]])), 4),
        test_lists_with_a_cod_candidate=round(covered, 4),
        half_b_formula=round(mrr25(HOLD, hold_ens, a, HALF_B)[0], 4),
        half_b_ranker_without_crystal=round(mrr25_with(ranker_order(m_plain, keep_plain, False), HALF_B), 4),
        half_b_ranker_with_crystal=round(mrr25_with(ranker_order(m_cry, keep_cry, True), HALF_B), 4),
        crystal_features_kept=[n for n, c in zip(names, is_cry) if c], crystal_features_offered=len(CRY_NAMES),
        crystal_gain_share=round(float(gain[is_cry].sum() / max(gain.sum(), 1e-12)), 4),
        top_features=[(n, round(float(v / max(gain.sum(), 1e-12)), 4)) for v, n in sorted(zip(gain, names), reverse=True)[:8]],
    )
    CRYSTAL["crystal_ranker_wrote_submission"] = bool(is_cry.any())
    print(json.dumps(CRYSTAL, indent=1))
    if is_cry.any():
        shutil.copy(OUT_DIR / "submission.csv", OUT_DIR / "submission_no_crystal.csv")
        DIGEST = audit_and_write(final_lists(test_ens, a, ranker_order(m_cry, keep_cry, True)), "crystal")
    else:
        print("no crystal feature has more gain than the random column; the submission of the last member stands")
else:
    print("USE_CRYSTAL is off; the submission of the last member stands")
""")

md("""
## Receipt

The receipt records the branch, the GPU, the inputs and their row counts, the members, the holdout history and the hash of the file that was written last. It is not a score.
""")
code("""
receipt = dict(
    notebook="v39grok_gpu9h", branch=BRANCH, gpu=GPU_NAME, wall_seconds_used=round(time.time() - T0, 1),
    train_path=str(TRAIN_PATH), test_path=str(TEST_PATH), catalogs=[str(p) for p in CATALOG_PATHS],
    training_spectra=int(len(train_spec)), holdout_identities=len(HOLD), pool=int(len(POOL)),
    members=MEMBERS, history=HISTORY, crystal=CRYSTAL, submission_sha256=DIGEST,
    note="holdout MRR@25 is a molecule-disjoint development number on training identities, not a leaderboard score",
)
(OUT_DIR / "receipt_v39grok_gpu9h.json").write_text(json.dumps(receipt, indent=1))
print(json.dumps(receipt, indent=1))
print("branch", BRANCH, "| members", len(MEMBERS), "| sha256", DIGEST)
""")

md("""
## What this run does not say

The holdout MRR@25 is measured on training identities that the network never saw. It is not a public or a private score. The holdout truth is always in the pool, because the training identities are in the pool. The line `truth_in_window_from_catalogues_only` shows how often the catalogues alone contain it.

The skeleton's fit-set accuracy is not a score either. If the kernel log does not show `wrote` and a sha256, there is no submission file.
""")

nb = dict(cells=cells, metadata=dict(
    kernelspec=dict(display_name="Python 3", language="python", name="python3"),
    language_info=dict(name="python"),
    accelerator="GPU",
    kaggle=dict(accelerator="gpu", isInternetEnabled=False, isGpuEnabled=True)), nbformat=4, nbformat_minor=5)
for i, c in enumerate(nb["cells"]):
    c["id"] = "c%02d" % i
OUT.write_text(json.dumps(nb, indent=1) + "\n")
print("wrote", OUT, len(cells), "cells")
