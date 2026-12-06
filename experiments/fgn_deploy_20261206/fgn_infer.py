#!/usr/bin/env python3
"""FraGNNet candidate scores for the CASMI26 A1 arm, label-free (Claude, 6 December 2026).

Pre-registered score (fixed here, not tuned):
  f(mid, cand) = mean over the view's conditionable query spectra s of FraGNNet cos_sim_0.01(pred(cand | s), s)
  * pred(cand | s): the spectrum FraGNNet predicts for the candidate's DAG under s's precursor type, collision energy,
    instrument type and fragmentation mode (the checkpoint's own conditioning inputs);
  * cos_sim_0.01: the metric FraGNNet logs as val_cos_sim_0.01. Reused, not reimplemented: SpectrumPL.inference_step
    (src/fragnnet/pl_model/spectrum_pl.py:1473) runs the eval branch of _common_step's val path (spectrum_pl.py:1328-1407:
    preproc_spec(train=False, pred=False) for the query, preproc_spec(train=False, pred=True) for the prediction, then
    self.metric_fn -> calculate_all_auxiliary_metrics (spectrum_pl.py:532) -> spec_utils.cos_sim_helper
    (src/fragnnet/utils/spec_utils.py:672) on 0.01 Da sum-binned spectra). It is called with metrics='val'.
  * null (available=False, missing_reason set) when the candidate has no DAG (prep failed or not built yet), its SMILES
    does not parse, or none of the view's spectra can be conditioned. A view where only some spectra can be conditioned
    is averaged over those; n_spectra_used says how many.

Conditioning = the training records' path, mirrored step by step with FraGNNet's own parsers (score() does it, so the
Kaggle front-end inherits it). Training: train.parquet -> prep_mgf.py (MGF) -> 01_prepare_df.py --input_format
spectraverse -> CSV -> 02_prepare_proc.py -> FraGNNet dataset (node2_pipeline_v2.sh stages prep, s01, s02):
  * adduct kept only if in prep_mgf.PREC (prep_mgf.py:23, filter at :63); ADDUCT written as is (:98), parsed by
    data_utils.parse_prec_type_str (02_prepare_proc.py:173-175); ion mode from the adduct's last character
    (01_prepare_df.py:688, then parse_ion_mode_str, 02:179-181);
  * peaks: (m, i) with m, i not None and i > 0 (prep_mgf.py:92), written as f'{m:.5f} {i:.6f}' (:101), read back as
    float -> f"{mz} {rel_int}" (01_prepare_df.py:619-620), CSV dtype=str (02:90), data_utils.parse_peaks_str / get_res /
    convert_peaks_to_float (02:134, :136, :183). Intensities are train.parquet ms2_normalized_intensities; no further
    normalisation before the dataset (FraGNNet L1-normalises inside preproc_spec);
  * precursor m/z: f'{precursor_mz:.6f}' (prep_mgf.py:98) -> 01._parse_specverse_value('prec_mz') -> to_numeric (02:177);
  * instrument: prep_mgf.inst_class(instrument_type) (prep_mgf.py:28-34, applied at :65), INSTRUMENT_TYPE line only when
    the class is known (:99) -> data_utils.parse_inst_info (02:138) -> 'NA' when missing (02:412-415); frag_mode comes
    out 'CID' for every record (no HCD marker in the inputs);
  * collision energy: first <= 3 finite values of collision_energy_ev (prep_mgf.py:95), written f'{c:g}' (:100), read
    as '<c> eV' (01_prepare_df.py:550-552), parse_ace_str / parse_nce_str (02:143-156), ce_type (02:160-170); the
    dataset then fills NCE from ACE, precursor m/z and charge and turns the CE columns into lists
    (src/fragnnet/dataset/base_dataset.py:192-279 and :358-367), all run by FraGNNet on the frames built here;
  * FraGNNet's dataset (SpecMolFragDataset, split 'predict_only') and its collate build the batches; the config is the
    checkpoint's own hparams (script_utils.get_config_from_ckpt) passed through script_utils.apply_inference_config.
  Query spectra the training path could not have produced are marked, never guessed: adduct outside PREC, no positive
  peak, no precursor m/z, a peak line stage 01 would reject, three CEs not strictly increasing (base_dataset.py:221
  asserts), two descending CEs (empty CE ramp, base_dataset.py:224-227). Non-finite peaks are dropped (the training
  MGF had none; stage 01 would have rejected them).

Molecules: mol = data_utils.mol_from_smiles(cand_smiles) with defaults, exactly as the DAG writer fgn_dag_prep._one, so
the encoder's atom order matches the DAG (boundary_pair features index the molecule's atoms, feat_utils.py:684-697).
Stereo is removed in place (no renumbering): training molecules came from non-isomeric SMILES (02:131 with
data_utils.mol_to_smiles isomericSmiles=False), so a_chiral was always unspecified in training. Training also
standardised twice (raw -> canonical SMILES -> mol); the DAG writer standardises once; the sanity mode reports how often
the two give a different canonical SMILES.

pandas: only inside the FraGNNet adapter (spec_df/mol_df frames for its dataset, stage-01/02 parity check), because
FraGNNet's dataset API takes pandas DataFrames. Our own I/O uses pyarrow (polars hung in a futex wait reading the pmem
groups files from the fv venv, 06-12).

Label-free: from the groups files only 'mid' and 'rows' are read; from train.parquet only QUERY_COLS (spectrum and
acquisition metadata). mid is an opaque join key. Only the 'sanity' mode reads normalized_smiles, by design.

Usage (node2, FraGNNet venv, CPU; default 6 torch threads + 2 loader workers = 8, bit-identical to --workers 0):
  fv/bin/python fgn_infer.py dev --set FRESHDEV --ckpt CKPT --out OUTDIR [--n-mids 30] [--threads 6 --workers 2] [--batch 64]
  fv/bin/python fgn_infer.py sanity --ckpt CKPT --out OUTDIR [--n 20]
Library: score(cands, queries, dag_dir, ckpt, device) -> (pyarrow.Table, meta dict); see its docstring.
"""
import argparse, glob, hashlib, importlib.util, inspect, json, math, os, sys, time
from pathlib import Path

FGN_ROOT = os.environ.get('FGN_ROOT', '/media/knight2/claude-data/knight1/casmi26_fgn')
FGN_REPO = os.environ.get('FGN_REPO', f'{FGN_ROOT}/fragnnet')
PREP_MGF = f'{FGN_ROOT}/prep_mgf.py'
TRAIN_PQ = '/home/knight2/casmi26/data/train.parquet'
DEPLOY = '/media/knight2/claude-data/knight1/fgn_deploy_20261206'
SETS = {'r3': '/mnt/pmem1/casmi26/runs/r3/panels/p*/groups_train*.parquet',
        'FRESHDEV': '/mnt/pmem1/casmi26/runs/s1v7/panels/panels_FRESHDEV_p*/groups_eval*.parquet'}
QUERY_COLS = ['ms2_mzs', 'ms2_normalized_intensities', 'adduct', 'precursor_mz', 'instrument_type', 'collision_energy_ev']
OUT_COLS = ['mid', 'cand_key', 'cand_smiles', 'model_id', 'checkpoint_sha256', 'source_sha256', 'score_name', 'score',
            'available', 'missing_reason', 'n_spectra_used']
SCORE_NAME, METRIC, METRIC_SPLIT = 'fgn_cos_mean', 'cos_sim_0.01', 'val'
T0 = time.monotonic()

# ---- verbatim copies from prep_mgf.py (lines 23 and 28-34); _check_prep_copies() asserts they still match the file ----
PREC = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+K]+', '[M+NH4]+', '[M]+', '[M+HCOOH-H]-', '[M+CH3COOH-H]-', '[M+Cl]-'}


def inst_class(s):
    s = (s or '').lower()
    if 'tof' in s: return 'QTOF'
    if 'orbitrap' in s or 'ft' in s or 'hcd' in s or 'q exactive' in s or 'exactive' in s: return 'FT'
    if 'qqq' in s or 'triple' in s: return 'QqQ'
    if 'trap' in s or s == 'it': return 'IT/ion trap'
    return None
# ---- end of copies ----


def log(**k):
    print(json.dumps({**k, 't': round(time.monotonic() - T0, 1)}, default=str), flush=True)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _check_prep_copies():
    if not os.path.isfile(PREP_MGF):
        return 'skipped (prep_mgf.py not present)'
    txt = Path(PREP_MGF).read_text()
    line = "PREC = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+K]+', '[M+NH4]+', '[M]+', '[M+HCOOH-H]-', '[M+CH3COOH-H]-', '[M+Cl]-'}"
    assert line in txt and eval(line.split('=', 1)[1]) == PREC, 'prep_mgf.PREC changed'
    assert inspect.getsource(inst_class) in txt, 'prep_mgf.inst_class changed'
    return 'ok'


def set_env(threads, device, tmp):
    """Thread caps etc.; call before importing torch / fragnnet (the CLI does)."""
    if device == 'cpu':
        os.environ['CUDA_VISIBLE_DEVICES'] = ''
    for k in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'FRAGNNET_JOBLIB_N_JOBS'):
        os.environ[k] = str(threads)
    os.makedirs(tmp, exist_ok=True)
    for k in ('TMPDIR', 'JOBLIB_TEMP_FOLDER'):
        os.environ[k] = tmp
    os.environ.setdefault('WANDB_MODE', 'disabled'); os.environ.setdefault('MPLBACKEND', 'Agg')


def _load_script(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


class _Fgn:
    """Lazy FraGNNet imports (after set_env)."""
    def __init__(self):
        if f'{FGN_REPO}/src' not in sys.path:
            sys.path.insert(0, f'{FGN_REPO}/src')
        import numpy as np, pandas as pd, torch as th
        import fragnnet.utils.data_utils as du
        import fragnnet.utils.frag_utils as fu
        import fragnnet.utils.script_utils as su
        import fragnnet.runner as runner
        from fragnnet.utils.misc_utils import to_device
        from rdkit import Chem, RDLogger
        RDLogger.DisableLog('rdApp.*')
        self.np, self.pd, self.th, self.du, self.fu, self.su, self.runner, self.to_device, self.Chem = \
            np, pd, th, du, fu, su, runner, to_device, Chem
        self.s01 = _load_script(f'{FGN_REPO}/preproc_scripts/01_prepare_df.py', 'fgn_stage01')


_FGN = None


def fgn():
    global _FGN
    if _FGN is None:
        _FGN = _Fgn()
    return _FGN


def _rows(x):
    """pyarrow Table / polars or pandas DataFrame / list of dicts -> list of dicts."""
    if isinstance(x, list):
        return x
    if hasattr(x, 'to_arrow'):
        x = x.to_arrow()
    if hasattr(x, 'to_pylist'):
        return x.to_pylist()
    if hasattr(x, 'to_dict'):
        return x.to_dict('records')
    raise TypeError(type(x))


def condition_spectrum(mzs, ints, adduct, precursor_mz, instrument_type, ce):
    """One query spectrum -> the stage-02 spec_df fields FraGNNet's dataset reads, or (None, reason).

    Mirrors prep_mgf.py -> 01_prepare_df.py -> CSV(dtype=str) -> 02_prepare_proc.py (see the module docstring)."""
    F = fgn(); np, du, s01 = F.np, F.du, F.s01
    nan = np.nan
    if adduct not in PREC:                                                         # prep_mgf.py:23/:63
        return None, 'adduct_not_in_training_vocab'
    pk = [(m, i) for m, i in zip(mzs if mzs is not None else [], ints if ints is not None else [])
          if m is not None and i is not None and i > 0]                            # prep_mgf.py:92
    n_nonfinite = sum(1 for m, i in pk if not (math.isfinite(m) and math.isfinite(i)))
    pk = [(m, i) for m, i in pk if math.isfinite(m) and math.isfinite(i)]
    if not pk:
        return None, 'no_positive_peak'
    if precursor_mz is None or not math.isfinite(float(precursor_mz)):
        return None, 'no_precursor_mz'
    lines = [f'{float(m):.5f} {float(i):.6f}' for m, i in pk]                      # prep_mgf.py:101
    if not all(s01_peak_re().match(ln) for ln in lines):                           # 01_prepare_df.py:592 would raise
        return None, 'peak_line_unparsable'
    s01_peaks = ''.join('{} {}\n'.format(*[float(v) for v in ln.split()]) for ln in lines)   # 01_prepare_df.py:619-620
    peaks_s = du.parse_peaks_str(s01_peaks)                                        # 02_prepare_proc.py:134
    res = du.get_res(peaks_s)                                                      # 02:136
    peaks = du.convert_peaks_to_float(peaks_s)                                     # 02:183
    ces = [c for c in (list(ce) if isinstance(ce, (list, tuple)) or getattr(ce, 'ndim', 0) > 0 else [ce])
           if c is not None and np.isfinite(c)][:3]                                # prep_mgf.py:95
    ce_cols = ('col_energy', 'col_energy_extra_1', 'col_energy_extra_2')
    ce_str = {k: s01._parse_specverse_value(k, f'{float(c):g}') for k, c in zip(ce_cols, ces)}   # prep_mgf.py:100, 01:550-552
    row = {'inst_type': inst_class(None if instrument_type is None else str(instrument_type)) or nan,   # prep_mgf.py:65/:99
           'inst': nan, 'frag_mode': nan, 'col_energy': ce_str.get('col_energy', nan)}
    inst_type, frag_mode = du.parse_inst_info(row)                                 # 02:138
    ace = [du.parse_ace_str(ce_str.get(k, nan)) for k in ce_cols]                  # 02:143-156
    nce = [du.parse_nce_str(ce_str.get(k, nan)) for k in ce_cols]
    has_any = any(not _isnan(v) for v in ace + nce)
    has_e2 = not (_isnan(ace[2]) and _isnan(nce[2])); has_e1 = not (_isnan(ace[1]) and _isnan(nce[1]))
    ce_type = 'none' if not has_any else 'stepped' if has_e2 else 'ramped' if has_e1 else 'single'   # 02:160-170
    present = [v for v in ace if not _isnan(v)]
    if len(present) == 3 and not (ace[0] < ace[1] < ace[2]):
        return None, 'ce_stepped_not_increasing'                                  # base_dataset.py:221 assert
    if not _isnan(ace[0]) and not _isnan(ace[1]) and _isnan(ace[2]) and ace[1] < ace[0]:
        return None, 'ce_ramp_descending'                                         # empty ramp, base_dataset.py:224-227
    prec_type = du.parse_prec_type_str(adduct)                                     # 02:173-175
    ion_mode = du.parse_ion_mode_str({'+': 'P', '-': 'N'}.get(str(adduct)[-1:], nan))   # 01:688, 02:179-181
    prec_mz = float(s01._parse_specverse_value('prec_mz', f'{float(precursor_mz):.6f}'))    # prep_mgf.py:98, 02:177
    na = lambda v: 'NA' if _isnan(v) else v                                       # 02:412-415
    return {'prec_type': na(prec_type), 'inst_type': na(inst_type), 'frag_mode': na(frag_mode), 'spec_type': 'MS2',
            'ion_mode': na(ion_mode), 'dset': 'spectraverse', 'col_gas': 'NA', 'res': res,
            'ace': ace[0], 'ace_extra_1': ace[1], 'ace_extra_2': ace[2], 'nce': nce[0], 'nce_extra_1': nce[1],
            'nce_extra_2': nce[2], 'ce_type': ce_type, 'prec_mz': prec_mz, 'peaks': peaks, 'ri': du.parse_ri_str(nan),
            'n_nonfinite_dropped': n_nonfinite}, None


def _isnan(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


_PEAK_RE = None


def s01_peak_re():
    global _PEAK_RE
    if _PEAK_RE is None:
        import re
        src = inspect.getsource(fgn().s01._read_specverse_records)
        pat = 'peak_re = re.compile(r"^(\\d+(?:\\.\\d+)?)\\s(\\d+(?:\\.\\d+)?)")'
        assert pat in src, 'stage-01 peak regex changed'
        _PEAK_RE = re.compile(r"^(\d+(?:\.\d+)?)\s(\d+(?:\.\d+)?)")
    return _PEAK_RE


def encoder_mol(smiles):
    """The DAG writer's molecule (fgn_dag_prep._one: data_utils.mol_from_smiles defaults), stereo removed in place."""
    F = fgn()
    mol = F.du.mol_from_smiles(smiles)
    if mol is None or isinstance(mol, float):
        return None
    F.Chem.RemoveStereochemistry(mol)
    return mol


def ckpt_info(ckpt):
    F = fgn()
    ck = F.th.load(ckpt, map_location='cpu', weights_only=False)
    vm = {}
    for k, v in (ck.get('val_mean_metrics') or {}).items():
        try:
            vm[k] = float(v)
        except (TypeError, ValueError, RuntimeError):
            try:
                vm[k] = [round(float(x), 5) for x in v if math.isfinite(float(x))]   # per-epoch list, NaN-padded
            except Exception:  # noqa: BLE001 - metadata only
                vm[k] = str(v)[:80]
    hp = ck.get('hyper_parameters') or {}
    hps = hashlib.sha256(json.dumps(hp, sort_keys=True, default=str).encode()).hexdigest()
    d = Path(ckpt).resolve().parent
    return {'path': str(Path(ckpt).resolve()), 'sha256': sha256(ckpt), 'epoch': ck.get('epoch'), 'global_step': ck.get('global_step'),
            'hparams_sha256': hps, 'ckpt_dir_CONFIG_SHA256': (d / 'CONFIG_SHA256').read_text().strip() if (d / 'CONFIG_SHA256').is_file() else None,
            'val_mean_metrics': vm}


def config_info():
    out = {}
    full, tmpl = Path(FGN_REPO) / 'config/casmi/full.yml', Path(FGN_REPO) / 'config/template.yml'
    if full.is_file() and tmpl.is_file():
        out = {'full_yml_sha256': sha256(full), 'template_yml_sha256': sha256(tmpl),
               'config_marker_sha256': hashlib.sha256(full.read_bytes() + tmpl.read_bytes()).hexdigest()}   # run_fit_resumable.py marker
    c = Path(FGN_ROOT) / 'commit.txt'
    out['fragnnet_commit'] = c.read_text().strip() if c.is_file() else None
    return out


def score(cands, queries, dag_dir, ckpt, device='cpu', *, batch_size=64, threads=8, workers=0, model_id=None):
    """Score candidates against query views with FraGNNet; label-free.

    cands:   rows with mid, cand_key, cand_smiles, mol_id (int; the DAG is dag_dir/{mol_id}.pkl.bz2 written by
             fgn_dag_prep._one, i.e. frag_utils.get_dag_output_path(compress_dags=True, compress_format='bz2')).
             Duplicate (mid, cand_key, cand_smiles) rows are collapsed.
    queries: one row per query spectrum: mid, spec_key (unique per spectrum), mzs, ints (list of float), adduct,
             precursor_mz, instrument_type (raw string), collision_energy_ev (list of float, a float, or null).
    dag_dir: folder of DAG pickles. If its parent holds meta_info.json (FraGNNet's dataset then requires every mol_id
             in it) or failures.json, those decide 'dag_pending' / 'dag_failed'.
    Returns (pyarrow.Table with OUT_COLS, meta dict). Rows: one per unique (mid, cand_key, cand_smiles) of cands.
    """
    import numpy as np, pyarrow as pa
    F = fgn(); th, pd, fu, su = F.th, F.pd, F.fu, F.su
    t_start = time.monotonic(); load0 = os.getloadavg()
    if device == 'cpu':
        th.set_num_threads(threads)
    prep_check = _check_prep_copies()
    info = ckpt_info(ckpt)
    model_id = model_id or f"fragnnet_casmi_full_ep{int(info['epoch']):03d}_step{int(info['global_step'])}"
    src_sha = sha256(__file__)
    # ---- candidates (unique per (mid, cand_key, cand_smiles)) ----
    seen, C = set(), []
    for r in _rows(cands):
        k = (r['mid'], r['cand_key'], r['cand_smiles'])
        if k not in seen:
            seen.add(k); C.append({'mid': r['mid'], 'cand_key': r['cand_key'], 'cand_smiles': r['cand_smiles'],
                                   'mol_id': None if r.get('mol_id') is None else int(r['mol_id'])})
    # ---- query spectra -> conditioning ----
    Q, q_reason, n_nonfinite = {}, {}, 0
    for r in _rows(queries):
        rec, why = condition_spectrum(r['mzs'], r['ints'], r['adduct'], r['precursor_mz'], r['instrument_type'], r['collision_energy_ev'])
        q_reason.setdefault(r['mid'], []).append(why)
        if rec is not None:
            n_nonfinite += rec.pop('n_nonfinite_dropped')
            Q.setdefault(r['mid'], []).append((r['spec_key'], rec))
    n_spec = sum(len(v) for v in q_reason.values()); n_spec_ok = sum(len(v) for v in Q.values())
    spec_reasons = {}
    for v in q_reason.values():
        for w in v:
            if w:
                spec_reasons[w] = spec_reasons.get(w, 0) + 1
    log(stage='queries', views=len(q_reason), spectra=n_spec, conditionable=n_spec_ok, reasons=spec_reasons, nonfinite_peaks_dropped=n_nonfinite)
    # ---- DAG availability + encoder molecules ----
    parent = os.path.dirname(os.path.abspath(dag_dir))
    meta_fp, fail_fp = os.path.join(parent, 'meta_info.json'), os.path.join(parent, 'failures.json')
    meta_ids = set(int(k) for k in json.load(open(meta_fp))) if os.path.isfile(meta_fp) else None
    fails = {int(k): v for k, v in json.load(open(fail_fp)).items()} if os.path.isfile(fail_fp) else {}
    mol_reason, mols = {}, {}
    for mid_ in sorted({c['mol_id'] for c in C if c['mol_id'] is not None}):
        if mid_ in fails:
            mol_reason[mid_] = f'dag_failed: {str(fails[mid_])[:80]}'
        elif not os.path.isfile(fu.get_frag_fp(mid_, dag_dir, True)) or (meta_ids is not None and mid_ not in meta_ids):
            mol_reason[mid_] = 'dag_pending' if (meta_ids is not None or fails) else 'dag_missing'
    smi_of = {}
    for c in C:
        if c['mol_id'] is not None and c['mol_id'] not in mol_reason:
            s0 = smi_of.setdefault(c['mol_id'], c['cand_smiles'])
            assert s0 == c['cand_smiles'], f"mol_id {c['mol_id']} has two SMILES"
    for mid_, smi in smi_of.items():
        m = encoder_mol(smi)
        if m is None:
            mol_reason[mid_] = 'mol_parse_failed'
        else:
            mols[mid_] = m
    # ---- pairs (sorted by mol_id: the dataset's DAG LRU is per molecule) ----
    pairs = []   # (mol_id, cand_index, spec_key, rec)
    for ci, c in enumerate(C):
        if c['mol_id'] in mols:
            for sk, rec in Q.get(c['mid'], []):
                pairs.append((c['mol_id'], ci, sk, rec))
    pairs.sort(key=lambda p: (p[0], p[1]))
    log(stage='pairs', cands=len(C), molecules_ready=len(mols), molecules_missing=len(mol_reason), pairs=len(pairs))
    cos = np.full(len(pairs), np.nan); perr = {}
    t_ds = t_model = t_loop = t_fwd = t_load = 0.
    if pairs:
        t1 = time.monotonic()
        # FraGNNet adapter (pandas): stage-02-shaped spec_df / mol_df, one spec row per (candidate, spectrum) pair
        cols = ['prec_type', 'inst_type', 'frag_mode', 'spec_type', 'ion_mode', 'dset', 'col_gas', 'res', 'ace', 'ace_extra_1',
                'ace_extra_2', 'nce', 'nce_extra_1', 'nce_extra_2', 'ce_type', 'prec_mz', 'peaks', 'ri']
        spec_df = pd.DataFrame({k: [p[3][k] for p in pairs] for k in cols})
        spec_df.insert(0, 'spec_id', np.arange(len(pairs))); spec_df.insert(1, 'mol_id', np.array([p[0] for p in pairs], dtype=np.int64))
        spec_df['dset_spec_id'] = spec_df['spec_id']
        gk = ['mol_id', 'prec_type', 'inst_type']                                  # 02_prepare_proc.py:225-229
        g = spec_df[gk].drop_duplicates().sort_values(gk).reset_index(drop=True); g['group_id'] = np.arange(len(g))
        spec_df = spec_df.merge(g, how='inner', on=gk).sort_values('spec_id').reset_index(drop=True)
        used = sorted(set(p[0] for p in pairs))
        mol_df = pd.DataFrame({'mol_id': used, 'smiles': [F.du.mol_to_smiles(mols[i]) for i in used], 'mol': [mols[i] for i in used]})
        F.du.compute_mol_df_props(mol_df, use_tqdm=False)
        cfg = su.get_config_from_ckpt(ckpt)
        cfg = su.apply_inference_config(cfg, num_workers=0, dynamic_batch_sampler=False, eval_batch_size=batch_size,
                                        mol_src=mol_df, spec_src=spec_df)
        cfg['frag_dp'] = dag_dir; cfg['pin_memory'] = False; cfg['pl_enable_progress_bar'] = False
        cfg['accelerator'] = 'cpu' if device == 'cpu' else 'gpu'
        assert METRIC.split('_')[-1] in [str(x) for x in cfg['eval_mz_bin_res']] and 'cos_sim' in cfg['auxiliary_scores'], cfg['eval_mz_bin_res']
        ds = F.runner.init_dataset(cfg, splits=['predict_only'])[0]
        assert len(ds) == len(pairs), f'FraGNNet dataset kept {len(ds)} of {len(pairs)} pairs'
        t_ds = time.monotonic() - t1; t1 = time.monotonic()
        model = su.init_model_from_ckpt(ckpt, cfg, th.device(device))
        assert METRIC in model.auxiliary_metric_names, model.auxiliary_metric_names
        t_model = time.monotonic() - t1
        log(stage='fgn_ready', pairs=len(ds), dataset_s=round(t_ds, 1), model_s=round(t_model, 1))
        collate = ds.get_collate_fn()

        class Safe(th.utils.data.Dataset):
            def __len__(self):
                return len(ds)

            def __getitem__(self, i):
                try:
                    return i, ds[i], None
                except Exception as e:  # noqa: BLE001 - recorded per pair
                    return i, None, f'{type(e).__name__}: {str(e)[:120]}'

        def coll(lst):
            ok = [(i, it) for i, it, e in lst if e is None]
            return [i for i, _ in ok], (collate([it for _, it in ok]) if ok else None), [(i, e) for i, _, e in lst if e is not None]

        def fwd(batch):
            if device != 'cpu':
                batch = F.to_device(batch, th.device(device), non_blocking=False)
            batch['return_explainability_tensors'] = False
            with th.inference_mode():
                out = model.inference_step(batch, metrics=METRIC_SPLIT)
            u = out['unique_id'].reshape(-1).cpu().tolist(); v = out[METRIC].reshape(-1).cpu().tolist()
            assert len(u) == len(v) == int(batch['batch_size']), (len(u), len(v))
            return u, v

        chunks = [list(range(s, min(s + batch_size, len(ds)))) for s in range(0, len(ds), batch_size)]
        dl = th.utils.data.DataLoader(Safe(), batch_sampler=chunks, collate_fn=coll, num_workers=workers)
        t1 = time.monotonic(); tl = time.monotonic(); nb = 0
        for idxs, batch, bad in dl:
            t_load += time.monotonic() - tl
            for i, e in bad:
                perr[i] = e
            if batch is not None:
                tf = time.monotonic()
                try:
                    u, v = fwd(batch)
                except Exception as e:  # noqa: BLE001 - retry pair by pair to isolate the failing one
                    log(stage='batch_error', error=f'{type(e).__name__}: {str(e)[:200]}', n=len(idxs))
                    u, v = [], []
                    for i in idxs:
                        try:
                            uu, vv = fwd(collate([ds[i]])); u += uu; v += vv
                        except Exception as e2:  # noqa: BLE001
                            perr[i] = f'{type(e2).__name__}: {str(e2)[:120]}'
                t_fwd += time.monotonic() - tf
                for uu, vv in zip(u, v):
                    cos[int(uu)] = vv
            nb += 1
            if nb % 20 == 0:
                el = time.monotonic() - t1
                log(stage='progress', batches=nb, of=len(chunks), pairs_done=int(np.isfinite(cos).sum()), pairs_per_s=round(np.isfinite(cos).sum() / el, 2))
            tl = time.monotonic()
        t_loop = time.monotonic() - t1
    # ---- aggregate to (mid, cand) ----
    acc = {}
    for j, p in enumerate(pairs):
        if math.isfinite(cos[j]):
            acc.setdefault(p[1], []).append(cos[j])
    err_by_cand = {}
    for j, e in perr.items():
        err_by_cand.setdefault(pairs[j][1], e)
    out = {k: [] for k in OUT_COLS}
    for ci, c in enumerate(C):
        v = acc.get(ci, [])
        s = float(np.mean(v)) if v else None
        if s is not None:
            why = None
        elif c['mol_id'] is None:
            why = 'no_cand_smiles_or_mol_id'
        elif c['mol_id'] in mol_reason:
            why = mol_reason[c['mol_id']]
        elif c['mid'] not in q_reason:
            why = 'no_query_spectra'
        elif not Q.get(c['mid']):
            why = 'no_conditionable_spectrum: ' + ','.join(sorted({w for w in q_reason[c['mid']] if w}))
        elif ci in err_by_cand:
            why = 'fgn_error: ' + err_by_cand[ci]
        else:
            why = 'cos_not_finite'
        for k, val in (('mid', c['mid']), ('cand_key', c['cand_key']), ('cand_smiles', c['cand_smiles']), ('model_id', model_id),
                       ('checkpoint_sha256', info['sha256']), ('source_sha256', src_sha), ('score_name', SCORE_NAME), ('score', s),
                       ('available', s is not None), ('missing_reason', why), ('n_spectra_used', len(v))):
            out[k].append(val)
    tbl = pa.table({k: pa.array(out[k], type=pa.float64() if k == 'score' else pa.bool_() if k == 'available'
                                else pa.int32() if k == 'n_spectra_used' else pa.string()) for k in OUT_COLS})
    sc = np.array([x for x in out['score'] if x is not None])
    reasons = {}
    for w in out['missing_reason']:
        if w:
            w2 = w.split(':')[0]
            reasons[w2] = reasons.get(w2, 0) + 1
    n_ok = int(np.isfinite(cos).sum())
    meta = {'rows': tbl.num_rows, 'available': int(sum(out['available'])), 'coverage': round(sum(out['available']) / max(tbl.num_rows, 1), 4),
            'views': len({c['mid'] for c in C}), 'views_available': len({C[ci]['mid'] for ci in acc}),
            'missing_reasons': reasons, 'spectra': n_spec, 'spectra_conditionable': n_spec_ok, 'spectrum_reasons': spec_reasons,
            'nonfinite_peaks_dropped': n_nonfinite, 'molecules_ready': len(mols), 'molecules_missing': len(mol_reason),
            'pairs': len(pairs), 'pairs_scored': n_ok, 'pair_errors': len(perr),
            'score_summary': ({'min': float(sc.min()), 'p05': float(np.quantile(sc, .05)), 'p25': float(np.quantile(sc, .25)),
                               'median': float(np.median(sc)), 'p75': float(np.quantile(sc, .75)), 'p95': float(np.quantile(sc, .95)),
                               'max': float(sc.max()), 'mean': float(sc.mean())} if len(sc) else None),
            'seconds': {'total': round(time.monotonic() - t_start, 1), 'dataset_init': round(t_ds, 1), 'model_load': round(t_model, 1),
                        'loop_wall': round(t_loop, 1), 'forward': round(t_fwd, 1), 'data_wait': round(t_load, 1)},
            'throughput_pairs_per_s': {'loop_wall': round(n_ok / t_loop, 2) if t_loop else None, 'forward_only': round(n_ok / t_fwd, 2) if t_fwd else None},
            'device': device, 'torch_threads': th.get_num_threads(), 'workers': workers, 'batch_size': batch_size,
            'loadavg_start': load0, 'loadavg_end': os.getloadavg(), 'model_id': model_id, 'score_name': SCORE_NAME,
            'metric': f'FraGNNet {METRIC} via SpectrumPL.inference_step(metrics={METRIC_SPLIT!r}) = val_{METRIC}',
            'checkpoint': info, 'config': config_info(), 'source_sha256': src_sha, 'prep_mgf_copies': prep_check,
            'dag_dir': os.path.abspath(dag_dir), 'pandas_scope': 'FraGNNet adapter only (spec_df/mol_df for its dataset)'}
    return tbl, meta


# ------------------------------------------------------------------ front-ends ------------------------------------------------
def read_train_rows(rows, cols):
    """{row_id: {col: value}} for the given train.parquet row ids, reading only the row groups that hold them."""
    import numpy as np, pyarrow.parquet as pq
    want = np.array(sorted(set(int(r) for r in rows)), dtype=np.int64)
    pf = pq.ParquetFile(TRAIN_PQ); md = pf.metadata
    starts = np.cumsum([0] + [md.row_group(i).num_rows for i in range(md.num_row_groups)])
    out = {}
    for gi in range(md.num_row_groups):
        sel = want[(want >= starts[gi]) & (want < starts[gi + 1])]
        if len(sel):
            t = pf.read_row_group(gi, columns=cols).take(sel - starts[gi])
            for r, d in zip(sel.tolist(), t.to_pylist()):
                out[r] = d
    assert len(out) == len(want)
    return out


def _queries_from_rows(view_rows, tr):
    """view_rows: [(mid, row_id)]; tr: read_train_rows(..., QUERY_COLS)."""
    return [{'mid': m, 'spec_key': int(r), 'mzs': tr[r]['ms2_mzs'], 'ints': tr[r]['ms2_normalized_intensities'], 'adduct': tr[r]['adduct'],
             'precursor_mz': tr[r]['precursor_mz'], 'instrument_type': tr[r]['instrument_type'], 'collision_energy_ev': tr[r]['collision_energy_ev']}
            for m, r in view_rows]


def run_dev(a):
    import pyarrow as pa, pyarrow.parquet as pq
    dev = Path(a.dev_dir); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    smis = [s for s in (dev / 'smiles_top20.txt').read_text().split('\n') if s]
    mol_id = {s: i for i, s in enumerate(smis)}
    gfiles = sorted(glob.glob(SETS[a.set]))
    groups = {}
    for f in gfiles:
        for r in pq.read_table(f, columns=['mid', 'rows']).to_pylist():   # never 'key'
            groups[str(r['mid'])] = [int(x) for x in r['rows']]
    ct = pq.read_table(dev / 'cands_top20.parquet', columns=['mid', 'cand_key', 'cand_smiles']).to_pylist()
    seen, cands = set(), []
    for r in ct:
        k = (r['mid'], r['cand_key'], r['cand_smiles'])
        if r['mid'] in groups and k not in seen:
            seen.add(k); cands.append({**r, 'mol_id': mol_id.get(r['cand_smiles'])})
    selection = 'all views of the set'
    if a.n_mids:
        meta_ids = set(int(k) for k in json.load(open(dev / 'meta_info.json'))) if (dev / 'meta_info.json').is_file() else set()
        ready = lambda c: c['mol_id'] is not None and c['mol_id'] in meta_ids and os.path.isfile(dev / 'dags' / f"{c['mol_id']}.pkl.bz2")
        cov = {}
        for c in cands:
            n, k = cov.get(c['mid'], (0, 0)); cov[c['mid']] = (n + 1, k + ready(c))
        top = sorted(cov, key=lambda m: (-cov[m][1] / cov[m][0], m))[:a.n_mids]
        cands = [c for c in cands if c['mid'] in set(top)]
        selection = {'n_mids': a.n_mids, 'rule': 'highest share of candidates with a finished DAG (meta_info.json), ties by mid',
                     'dag_ready_share_min': round(min(cov[m][1] / cov[m][0] for m in top), 3), 'dag_ready_share_mean': round(sum(cov[m][1] / cov[m][0] for m in top) / len(top), 3)}
    mids = sorted({c['mid'] for c in cands})
    view_rows = [(m, r) for m in mids for r in groups[m]]
    tr = read_train_rows([r for _, r in view_rows], QUERY_COLS)
    log(stage='dev_inputs', set=a.set, views=len(mids), cand_rows=len(cands), spectra=len(view_rows), selection=selection)
    tbl, meta = score(cands, _queries_from_rows(view_rows, tr), str(dev / 'dags'), a.ckpt, a.device, batch_size=a.batch,
                      threads=a.threads, workers=a.workers, model_id=a.model_id)
    # within-view spread (does the score separate candidates?)
    import numpy as np
    byv = {}
    for m, s in zip(tbl['mid'].to_pylist(), tbl['score'].to_pylist()):
        if s is not None:
            byv.setdefault(m, []).append(s)
    sd = [float(np.std(v)) for v in byv.values() if len(v) > 1]
    meta['within_view_std'] = {'views': len(sd), 'mean': float(np.mean(sd)) if sd else None, 'min': float(np.min(sd)) if sd else None}
    meta.update({'set': a.set, 'selection': selection, 'utc_end': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                 'inputs_sha256': {'cands_top20.parquet': sha256(dev / 'cands_top20.parquet'), 'smiles_top20.txt': sha256(dev / 'smiles_top20.txt'),
                                   **{f: sha256(f) for f in gfiles}, 'train.parquet_size': os.path.getsize(TRAIN_PQ)}})
    pq.write_table(tbl, out / f'scores_long_f_{a.set}.parquet')
    meta['output_sha256'] = sha256(out / f'scores_long_f_{a.set}.parquet')
    (out / f'scores_long_f_{a.set}.json').write_text(json.dumps(meta, indent=1, default=str))
    log(stage='done', **{k: meta[k] for k in ('rows', 'available', 'coverage', 'pairs_scored', 'throughput_pairs_per_s', 'seconds', 'score_summary', 'within_view_std')})


def run_sanity(a):
    """Self vs other molecules on FraGNNet val-split spectra (reads normalized_smiles: NOT label-free, sanity only), plus a
    parity check of condition_spectrum against the literal stage-01/02 code on the same records."""
    import subprocess, numpy as np, pyarrow.csv as pacsv
    from multiprocessing import get_context
    out = Path(a.out); sd = out / 'sanity'; (sd / 'dags').mkdir(parents=True, exist_ok=True)
    mgf = Path(FGN_REPO) / 'data/raw/spectraverse/casmi_full.mgf'
    # record index -> (TITLE row id, SMILES, byte offset of BEGIN IONS); TITLE follows BEGIN IONS (prep_mgf.py:96)
    p = subprocess.run(['grep', '-a', '-b', '-E', '^(TITLE|SMILES|ADDUCT|INSTRUMENT_TYPE|COLLISION_ENERGY_[123])=', str(mgf)],
                       capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'}, check=True)
    titles, smiles, offs, stratum = [], [], [], []
    for ln in p.stdout.splitlines():
        o, kv = ln.split(':', 1)
        if kv.startswith('TITLE=SPECTRAVERSE'):
            titles.append(int(kv[18:])); offs.append(int(o) - len('BEGIN IONS\n')); stratum.append(['', 'none', 0])
        elif kv.startswith('SMILES='):
            smiles.append(kv[7:])
        elif kv.startswith('ADDUCT='):
            stratum[-1][0] = kv[7:]
        elif kv.startswith('INSTRUMENT_TYPE='):
            stratum[-1][1] = kv[16:]
        else:
            stratum[-1][2] += 1
    assert len(titles) == len(smiles) == len(stratum), (len(titles), len(smiles), len(stratum))
    n_rec = len(titles)
    # spec_id is assigned in stage 02 after dropping records without a molecule (02_prepare_proc.py:122-125, :219-220);
    # stage 04 drops spectra but never renumbers. So spec_id == MGF record index iff no_mol_df is empty and TITLEs are
    # unique; each picked record is then also checked against mol_df.pkl through the split's mol_id.
    F = fgn(); proc = Path(FGN_REPO) / 'data/proc/casmi_full'
    n_nomol = len(F.pd.read_pickle(proc / 'no_mol_df.pkl'))
    split = {}
    for s in ('train', 'val', 'test'):
        t = pacsv.read_csv(Path(FGN_REPO) / f'data/split/casmi_full/{s}_ids.csv')
        split[s] = (t['spec_id'].to_numpy(), t['mol_id'].to_numpy())
    allid = np.concatenate([v[0] for v in split.values()])
    identity = n_nomol == 0 and len(set(titles)) == n_rec and allid.max() < n_rec and len(np.unique(allid)) == len(allid)
    log(stage='mgf', records=n_rec, split_sizes={k: len(v[0]) for k, v in split.items()}, no_mol_records=n_nomol, spec_id_is_record_index=bool(identity))
    assert identity, 'spec_id != MGF record index; pick another way to find val spectra'
    mol_smiles = F.pd.read_pickle(proc / 'mol_df.pkl')[['mol_id', 'smiles']].set_index('mol_id')['smiles']
    val_mol = dict(zip(split['val'][0].tolist(), split['val'][1].tolist()))
    rng = np.random.default_rng(a.seed); picked, used, mism = [], set(), 0
    for sid in rng.permutation(split['val'][0]):
        sid = int(sid)
        if smiles[sid] in used:
            continue
        if mol_smiles.loc[val_mol[sid]] != F.du.mol_to_smiles(F.du.mol_from_smiles(smiles[sid])):   # stage-02 canonical SMILES
            mism += 1; continue
        used.add(smiles[sid]); picked.append(sid)
        if len(picked) == a.n:
            break
    log(stage='val_pick', picked=len(picked), mol_df_mismatches_skipped=mism)
    assert mism <= 2, 'record index -> val mol_id mapping does not hold'
    rows = [titles[s] for s in picked]
    tr = read_train_rows(rows, QUERY_COLS + ['normalized_smiles'])
    assert all(tr[titles[s]]['normalized_smiles'] == smiles[s] for s in picked), 'train.parquet normalized_smiles != MGF SMILES'
    # DAGs with the DAG writer itself (fgn_dag_prep._one: same standardisation and fragmentation flags)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import fgn_dag_prep
    fgn_dag_prep.DAG_DP = str(sd / 'dags')
    t1 = time.monotonic()
    with get_context('fork').Pool(min(a.threads, a.n)) as pool:
        dres = pool.map(fgn_dag_prep._one, [(k, smiles[s]) for k, s in enumerate(picked)])
    dag_fail = {i: e for i, m, e, _ in dres if m is None}
    log(stage='sanity_dags', n=len(picked), failed=dag_fail, s=round(time.monotonic() - t1, 1), dag_prep_sha256=sha256(fgn_dag_prep.__file__))
    ok = [k for k in range(len(picked)) if k not in dag_fail]
    cands = [{'mid': f'S{j:02d}', 'cand_key': f'M{k:02d}', 'cand_smiles': smiles[picked[k]], 'mol_id': k} for j in ok for k in ok]
    queries = _queries_from_rows([(f'S{j:02d}', rows[j]) for j in ok], {r: {c: tr[r][c] for c in QUERY_COLS} for r in rows})
    tbl, meta = score(cands, queries, str(sd / 'dags'), a.ckpt, a.device, batch_size=a.batch, threads=a.threads, workers=a.workers, model_id=a.model_id)
    S = np.full((len(ok), len(ok)), np.nan); pos = {k: i for i, k in enumerate(ok)}
    for m, ck, s in zip(tbl['mid'].to_pylist(), tbl['cand_key'].to_pylist(), tbl['score'].to_pylist()):
        S[pos[int(m[1:])], pos[int(ck[1:])]] = np.nan if s is None else s
    diag = np.diag(S); off = S[~np.eye(len(ok), dtype=bool)]
    ranks = [int(1 + np.sum(S[i][np.isfinite(S[i])] > S[i, i])) for i in range(len(ok))]
    # mass-matched view of the off-diagonal: the other molecule nearest in exact mass, per spectrum
    mw =[F.du.mol_to_mol_weight(encoder_mol(smiles[picked[k]]), exact=True) for k in ok]
    near = [S[i, min((j for j in range(len(ok)) if j != i), key=lambda j: abs(mw[j] - mw[i]))] for i in range(len(ok))]
    res = {'n_spectra': len(ok), 'self_mean': float(np.nanmean(diag)), 'self_median': float(np.nanmedian(diag)),
           'other_mean': float(np.nanmean(off)), 'other_median': float(np.nanmedian(off)), 'nearest_mass_other_mean': float(np.nanmean(near)),
           'self_rank_among_n': ranks, 'self_top1': int(sum(r == 1 for r in ranks)), 'self_values': [round(float(x), 4) for x in diag],
           'ckpt_val_cos_sim': {k: v for k, v in meta['checkpoint']['val_mean_metrics'].items() if 'cos_sim' in k}}
    log(stage='sanity_result', **res)
    # ---- parity: literal stage 01 + stage 02 vs condition_spectrum on the train.parquet columns, on the picked records
    # plus up to 2 records per (adduct, instrument class, number of CEs) stratum of the whole MGF ----
    by_st = {}
    for i in rng.permutation(n_rec):
        st = tuple(stratum[i])
        if len(by_st.setdefault(st, [])) < 2:
            by_st[st].append(int(i))
    extra = sorted({i for v in by_st.values() for i in v} - set(picked))
    par_ids = picked + extra
    trp = {**tr, **read_train_rows([titles[i] for i in extra], QUERY_COLS + ['normalized_smiles'])}
    par = parity_check(mgf, [offs[s] for s in par_ids], {titles[s]: trp[titles[s]] for s in par_ids}, sd)
    par['strata'] = {'|'.join(map(str, k)): len(v) for k, v in sorted(by_st.items())}
    meta.update({'sanity': res, 'parity': par, 'picked_spec_ids': picked, 'picked_train_rows': rows,
                 'utc_end': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
    (sd / 'sanity_matrix.json').write_text(json.dumps({'rows_query_spectra': [rows[j] for j in ok], 'S': S.tolist()}, default=str))
    (sd / 'sanity.json').write_text(json.dumps(meta, indent=1, default=str))
    log(stage='parity', **{k: v for k, v in par.items() if k != 'diffs'}, diffs=par['diffs'][:5])


def parity_check(mgf, offsets, trrows, sd):
    """Literal MGF records -> 01_prepare_df.process_specverse -> CSV -> read_csv(dtype=str) -> 02_prepare_proc.preprocess_spec
    (+ its NA fill); compared field by field with condition_spectrum() on the same rows' train.parquet columns."""
    F = fgn(); pd, np = F.pd, F.np
    with open(mgf, 'rb') as f:
        blocks = []
        for o in offsets:
            f.seek(o); b = []
            for ln in f:
                b.append(ln)
                if ln.strip() == b'END IONS':
                    break
            blocks.append(b''.join(b))
    assert all(b.startswith(b'BEGIN IONS\n') for b in blocks)
    (sd / 'parity.mgf').write_bytes(b''.join(blocks))
    s02 = _load_script(f'{FGN_REPO}/preproc_scripts/02_prepare_proc.py', 'fgn_stage02')
    spec1, _ = F.s01.process_specverse(str(sd / 'parity.mgf'))
    spec1.to_csv(sd / 'parity_df.csv', index=False)
    df = pd.read_csv(sd / 'parity_df.csv', dtype=str); df.loc[:, 'dset'] = 'spectraverse'; df = df.reset_index(drop=True)   # 02:90-92
    spec2, mol2, _, _ = s02.preprocess_spec(df, canonicalize_tautomers=True, skip_standardize=False)
    for col in ['inst_type', 'frag_mode', 'spec_type', 'ion_mode', 'col_gas', 'prec_type']:   # 02:412-415
        if col in spec2:
            spec2.loc[spec2[col].isna(), col] = 'NA'
    fields = ['prec_type', 'inst_type', 'frag_mode', 'spec_type', 'ion_mode', 'col_gas', 'res', 'ace', 'ace_extra_1', 'ace_extra_2',
              'nce', 'nce_extra_1', 'nce_extra_2', 'ce_type', 'prec_mz', 'peaks']
    diffs, n = [], 0
    for _, r in spec2.iterrows():
        row = int(r['dset_spec_id']); t = trrows[row]
        mine, why = condition_spectrum(t['ms2_mzs'], t['ms2_normalized_intensities'], t['adduct'], t['precursor_mz'], t['instrument_type'], t['collision_energy_ev'])
        n += 1
        if mine is None:
            diffs.append({'row': row, 'field': 'unconditionable', 'mine': why}); continue
        for k in fields:
            a, b = mine[k], r[k]
            if k == 'peaks':
                same = [tuple(map(float, x)) for x in a] == [tuple(map(float, x)) for x in b]
            elif isinstance(a, float) or isinstance(b, float):
                same = (_isnan(a) and (b is None or (isinstance(b, float) and math.isnan(b)))) or (not _isnan(a) and float(a) == float(b))
            else:
                same = a == b
            if not same:
                diffs.append({'row': row, 'field': k, 'mine': str(a)[:80], 'stage02': str(b)[:80]})
    # molecule: training's mol (stage 02 mol_df, standardised twice) vs the DAG writer's mol with stereo removed
    smi_eq = 0
    m2 = mol2.set_index('mol_id')
    for _, r in spec2.iterrows():
        tm = m2.loc[r['mol_id']]['mol']; raw = trrows[int(r['dset_spec_id'])]['normalized_smiles']
        smi_eq += F.du.mol_to_smiles(tm) == F.du.mol_to_smiles(encoder_mol(raw))
    return {'records_stage02': int(len(spec2)), 'records_in': len(offsets), 'compared': n, 'fields': fields, 'n_diffs': len(diffs), 'diffs': diffs,
            'train_mol_vs_dag_writer_mol_same_canonical_smiles': f'{smi_eq}/{len(spec2)}'}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('mode', choices=['dev', 'sanity'])
    ap.add_argument('--ckpt', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--set', choices=list(SETS), default='FRESHDEV'); ap.add_argument('--dev-dir', default=f'{DEPLOY}/dev_k20')
    ap.add_argument('--n-mids', type=int, default=0, help='0 = all views of the set')
    ap.add_argument('--n', type=int, default=20); ap.add_argument('--seed', type=int, default=20261206)
    ap.add_argument('--device', default='cpu')
    ap.add_argument('--threads', type=int, default=6, help='torch threads; with --workers 2 that is 8 in total')
    ap.add_argument('--workers', type=int, default=2, help='DataLoader workers (results are bit-identical to 0)')
    ap.add_argument('--batch', type=int, default=64)
    ap.add_argument('--model-id', default=None)
    a = ap.parse_args()
    a.ckpt, a.out, a.dev_dir = (str(Path(x).resolve()) for x in (a.ckpt, a.out, a.dev_dir))
    set_env(a.threads, a.device, os.environ.get('FGN_TMP', f'{DEPLOY}/tmp'))   # short: DataLoader workers put AF_UNIX sockets here (108-char limit)
    log(stage='start', mode=a.mode, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), argv=sys.argv[1:], loadavg=os.getloadavg())
    os.chdir(FGN_REPO)
    fgn()
    run_dev(a) if a.mode == 'dev' else run_sanity(a)


if __name__ == '__main__':
    main()
