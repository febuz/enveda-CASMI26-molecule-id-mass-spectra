"""FIORA channel A on the r3 panels and the FRESHDEV T9 panels (Claude, 6 December 2026).

Pre-registration: experiments/joint_matrix_20261206/PREREG_P1_P3.md, addendum "A4 FIORA channel A and arm E1SA"
(18:59 UTC), written before any FIORA score on these panels existed.
* Model: FIORA OS v1.0.0 (BAMeScience/fiora pinned e19ef82c, model sha 27380712...), the A4 screen's isolated venv and
  checkpoint (fiora_a4_20261206/work), used read-only.
* Prediction and cosine are the A4 screen's code (run_fiora_a4_screen.py, sha 240be845...), unchanged:
  - cosine_sim and parse_mgf are imported from the screen file by path (sha checked);
  - the SMILES prefilter (Metabolite ... fragment_MOL(depth=1)) is the screen's code string, copied verbatim;
  - the query conditioning (adduct vocabulary + ionisation fallback, CE mean / default 25 / clamp 5-80 / round 1,
    >= 3 positive peaks, sqrt intensities) is the screen's loop, copied verbatim;
  - fiora-predict CLI with the screen's CSV columns (Instrument_type 'HCD'), --model, --dev cuda, --no-rt, --no-ccs.
* Candidates: the top-20 by E0 per view (fgn_deploy_20261206/dev_k20/cands_top20.parquet), as channel F. Availability
  is per (mid, cand_key): the union over the mid's views (as fgn_infer, which collapses duplicate rows).
* a(mid, cand) = mean over the mid's usable query spectra (the groups file's train rows) of the screen cosine between
  FIORA(cand | adduct, CE) and the query; as in the screen, a spectrum whose prediction is missing is left out of the mean.
* Execution (deviation from the screen's single fiora-predict call; FIORA simulates row by row, so a row's prediction does
  not depend on the other rows of the call): the unique SMILES are cut into chunks of CHUNK; each chunk runs the prefilter
  and fiora-predict as subprocesses, PAR chunks at a time on one GPU. Chunk MGF + done marker make the job resumable.
  A fiora-predict call that fails is bisected by SMILES; a single SMILES that still fails is missing with reason
  'fiora_predict_failed' (the screen had no such case). The same bisection guards the prefilter subprocess.
* Label-free: from the groups files only 'mid' and 'rows' are read; from the panels only mid, cand_key, cand_smiles; from
  cands_top20 only cohort, mid, cand_key, cand_smiles. No accuracy or label metric is computed.
Usage: CUDA_VISIBLE_DEVICES=0 python3 fiora_channel.py OUTDIR WORKDIR
Env: FIORA_PAR (12), FIORA_CHUNK (250 SMILES), FIORA_DEV (cuda), FIORA_SMOKE (0 = all; n = first n top-20 mids per set)
"""
import csv, glob, hashlib, importlib.util, json, os, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True   # loading the screen by path must not write a __pycache__ into its directory
T0 = time.monotonic()
A4 = Path('/media/knight2/claude-data/knight1/fiora_a4_20261206')
SCREEN = A4 / 'run_fiora_a4_screen.py'
SCREEN_SHA = '240be84592069a6595a28504d1365560524fa31474933917ae3eb55d7725eca2'
FREPO, FVENV = A4 / 'work/fiora', A4 / 'work/fiora_venv'
FIORA_BIN, FIORA_PY = FVENV / 'bin/fiora-predict', FVENV / 'bin/python'
MODEL = FREPO / 'fiora/resources/models/fiora_OS_v1.0.0.pt'
PARAMS = FREPO / 'fiora/resources/models/fiora_OS_v1.0.0_params.json'
MODEL_SHA = '273807127861ca0ac8404962f111ff8628ba02e6beb5d1142d8772ced07443a0'
FIORA_COMMIT = 'e19ef82c9a6cb9dbac92bce23e914008f1aeb44e'
TRAIN = '/home/knight2/casmi26/data/train.parquet'
TRAIN_SHA = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'
CANDS = '/media/knight2/claude-data/knight1/fgn_deploy_20261206/dev_k20/cands_top20.parquet'
R3P, S1V7 = '/mnt/pmem1/casmi26/runs/r3/panels', '/mnt/pmem1/casmi26/runs/s1v7/panels'
SETS = {'r3': (('R3TRAIN', 'R3DEV'), f'{R3P}/p*/groups_train*.parquet', f'{R3P}/p*/panels/*.parquet'),
        'FRESHDEV': (('FRESHDEV',), f'{S1V7}/panels_FRESHDEV_p*/groups_eval*.parquet', f'{S1V7}/panels_FRESHDEV_p*/panels/*.parquet')}
MODEL_ID, SCORE_NAME = 'fiora_os_v1_top20_mean_cos', 'a_fiora'
PAR = int(os.environ.get('FIORA_PAR', '12'))
CHUNK = int(os.environ.get('FIORA_CHUNK', '250'))
DEV = os.environ.get('FIORA_DEV', 'cuda')
SMOKE = int(os.environ.get('FIORA_SMOKE', '0'))
SUB_TIMEOUT = 4 * 3600
ABORT = threading.Event()   # set when a chunk raises: queued chunks are cancelled, running ones stop before the next call

# Verbatim from run_fiora_a4_screen.py (main(), step 3b).
PREFILTER_CODE = (
    "import json, sys; from fiora.MOL.Metabolite import Metabolite; "
    "sms = json.load(open(sys.argv[1])); ok = []; "
    "\nfor sm in sms:\n"
    "  try:\n"
    "    m = Metabolite(sm); m.create_molecular_structure_graph(); "
    "m.compute_graph_attributes(); m.fragment_MOL(depth=1); ok.append(sm)\n"
    "  except Exception: pass\n"
    "json.dump(ok, open(sys.argv[2], 'w'))"
)


def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def log(**k):
    print(json.dumps({'utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 't': round(time.monotonic() - T0), **k}), flush=True)


def write_atomic(path, text):
    tmp = Path(f'{path}.tmp'); tmp.write_text(text); os.replace(tmp, path)


def load_screen():
    assert sha(SCREEN) == SCREEN_SHA, 'A4 screen script changed'
    spec = importlib.util.spec_from_file_location('a4_screen', SCREEN)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def query_specs(train_pq, target_qids):
    """Verbatim conditioning loop of run_fiora_a4_screen.py (main(), step 2): qid -> (adduct, ce, instrument_type, peaks)."""
    import math
    import numpy as np
    import polars as pl
    import pyarrow.parquet as pq
    target_arr = np.asarray(sorted(set(target_qids)), dtype=np.int64)
    SUPPORTED = {"[M+H]+", "[M-H]-", "[M]+", "[M]-"}
    qid_specs = {}  # qid -> (adduct, ce, instrument_type, peaks)
    off = 0
    cols = ["inchikey14", "adduct", "ionization_mode", "instrument_type", "collision_energy_ev", "ms2_mzs", "ms2_normalized_intensities"]
    cols = [c for c in cols if c != "inchikey14"]   # label-free here: the identity column is not read (the loop never uses it)
    for batch in pq.ParquetFile(train_pq).iter_batches(batch_size=65536, columns=cols):
        lo = int(np.searchsorted(target_arr, off))
        hi = int(np.searchsorted(target_arr, off + len(batch)))
        if hi > lo:
            rel = target_arr[lo:hi] - off
            # = batch.take(rel).to_pydict(); RecordBatch.take loads pyarrow.compute, which imports pandas, so gather in Polars
            d_sub = pl.from_arrow(batch).select(pl.all().gather(rel)).to_dict(as_series=False)
            for k, qid in enumerate(target_arr[lo:hi].tolist()):
                ad = str(d_sub["adduct"][k] or "").strip()
                md = str(d_sub["ionization_mode"][k] or "").strip().lower()
                if ad not in SUPPORTED:
                    ad = "[M+H]+" if md.startswith("pos") else "[M-H]-"
                ce_v = d_sub["collision_energy_ev"][k]
                if isinstance(ce_v, list):
                    vals = [float(x) for x in ce_v if x is not None and math.isfinite(float(x))]
                    ce = sum(vals) / len(vals) if vals else 25.0
                elif ce_v is not None and math.isfinite(float(ce_v)):
                    ce = float(ce_v)
                else:
                    ce = 25.0
                ce = round(min(max(ce, 5.0), 80.0), 1)
                inst = str(d_sub["instrument_type"][k] or "HCD").strip() or "HCD"
                mzs = d_sub["ms2_mzs"][k]
                ints = d_sub["ms2_normalized_intensities"][k]
                if mzs and ints:
                    pks = [(float(mz), math.sqrt(max(float(it), 0.0))) for mz, it in zip(mzs, ints) if mz is not None and it is not None and it > 0]
                    if len(pks) >= 3:
                        qid_specs[qid] = (ad, ce, inst, pks)
        off += len(batch)
    return qid_specs


def run_logged(cmd, logf):
    with open(logf, 'ab') as fh:
        try:
            return subprocess.run([str(c) for c in cmd], stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                  timeout=SUB_TIMEOUT).returncode
        except subprocess.TimeoutExpired:
            return -9


def prefilter(smis, stem, logf):
    """Screen prefilter on smis; a crashing subprocess is bisected. Returns (valid, crashed)."""
    sin, sval = Path(f'{stem}.smiles_in.json'), Path(f'{stem}.valid.json')
    sin.write_text(json.dumps(smis))
    if run_logged([FIORA_PY, '-c', PREFILTER_CODE, sin, sval], logf) == 0 and sval.exists():
        return json.loads(sval.read_text()), []
    if len(smis) == 1:
        return [], list(smis)
    h = len(smis) // 2
    a, b = prefilter(smis[:h], f'{stem}a', logf), prefilter(smis[h:], f'{stem}b', logf)
    return a[0] + b[0], a[1] + b[1]


def predict(jobs, stem, logf):
    """jobs [(name, smiles, adduct, ce)] -> (mgf part paths, smiles that fail alone). Screen CSV + CLI call."""
    if ABORT.is_set():
        raise RuntimeError('aborted')
    csvp, out = Path(f'{stem}.csv'), Path(f'{stem}.part.mgf')
    with csvp.open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(["Name", "SMILES", "Precursor_type", "CE", "Instrument_type"])
        for nm, sm, ad, ce in jobs:
            w.writerow([nm, sm, ad, ce, "HCD"])
    rc = run_logged([FIORA_BIN, '--model', MODEL, '-i', csvp, '-o', out, '--dev', DEV, '--no-rt', '--no-ccs'], logf)
    if rc == 0 and out.exists():
        return [out], []
    smis = sorted({j[1] for j in jobs})
    if len(smis) == 1:
        return [], smis
    half = set(smis[:len(smis) // 2])
    a = predict([j for j in jobs if j[1] in half], f'{stem}a', logf)
    b = predict([j for j in jobs if j[1] not in half], f'{stem}b', logf)
    if not a[0] and not b[0] and len(smis) > 4:
        raise RuntimeError(f'fiora-predict failed for every SMILES of {stem} (GPU or environment fault?)')
    return a[0] + b[0], a[1] + b[1]


def do_chunk(i, smis, jobs_of, cdir, tag, parse_mgf):
    """smis: sorted SMILES of chunk i; jobs_of: smiles -> [(name, adduct, ce)]. Resumable via the done marker."""
    stem = cdir / f'c{i:04d}'; mgf, done = Path(f'{stem}.mgf'), Path(f'{stem}.done.json')
    if done.exists() and mgf.exists():
        info = json.loads(done.read_text())
        if info.get('manifest') == tag:
            return info, True
    if ABORT.is_set():
        raise RuntimeError('aborted')
    t = time.monotonic(); logf = Path(f'{stem}.log')
    valid, crashed = prefilter(list(smis), stem, logf)
    vset = set(valid)
    jobs = [(nm, sm, ad, ce) for sm in smis if sm in vset for nm, ad, ce in jobs_of[sm]]
    parts, failed = predict(jobs, stem, logf) if jobs else ([], [])
    tmp = Path(f'{mgf}.tmp')
    with tmp.open('w', encoding='utf-8') as fo:
        for p in parts:
            fo.write(p.read_text(encoding='utf-8', errors='ignore'))
    os.replace(tmp, mgf)
    for p in parts:
        p.unlink(missing_ok=True)
    info = {'chunk': i, 'manifest': tag, 'smiles': len(smis), 'valid_smiles': len(vset), 'jobs': len(jobs),
            'predicted': len(parse_mgf(mgf)), 'invalid_smiles': sorted(set(smis) - vset), 'prefilter_crash_smiles': crashed,
            'predict_failed_smiles': failed, 'seconds': round(time.monotonic() - t, 1)}
    write_atomic(done, json.dumps(info))
    return info, False


def run_chunks(smis_sorted, jobs_of, cdir, tag, parse_mgf, par):
    chunks = [smis_sorted[k:k + CHUNK] for k in range(0, len(smis_sorted), CHUNK)]
    infos, n_done, n_pred_new, t_start = {}, 0, 0, time.monotonic()
    log(stage='chunks_start', chunks=len(chunks), chunk_smiles=CHUNK, par=par)
    with ThreadPoolExecutor(par) as ex:
        futs = {ex.submit(do_chunk, i, c, jobs_of, cdir, tag, parse_mgf): i for i, c in enumerate(chunks)}
        for f in as_completed(futs):
            try:
                info, skipped = f.result()
            except BaseException:
                ABORT.set(); ex.shutdown(wait=True, cancel_futures=True); raise
            infos[info['chunk']] = info; n_done += 1
            if not skipped:
                n_pred_new += info['predicted']
            el = time.monotonic() - t_start
            log(stage='chunk', chunk=info['chunk'], resumed=skipped, jobs=info['jobs'], predicted=info['predicted'],
                invalid=len(info['invalid_smiles']), failed=len(info['predict_failed_smiles']), seconds=info['seconds'],
                done=n_done, of=len(chunks), new_pred_per_s=round(n_pred_new / max(el, 1e-9), 3))
    return [infos[i] for i in range(len(chunks))]


def main():
    import numpy as np
    import polars as pl
    OUT, WORK = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
    cdir = WORK / 'chunks'; cdir.mkdir(parents=True, exist_ok=True)
    scr = load_screen(); cosine_sim, parse_mgf = scr.cosine_sim, scr.parse_mgf
    head = subprocess.check_output(['git', '-C', str(FREPO), 'rev-parse', 'HEAD'], text=True).strip()
    assert head == FIORA_COMMIT, head
    assert sha(MODEL) == MODEL_SHA, 'FIORA checkpoint sha mismatch'
    assert FIORA_BIN.exists() and FIORA_PY.exists()
    train_sha = sha(TRAIN); assert train_sha == TRAIN_SHA, 'train.parquet sha mismatch'
    src_sha = sha(__file__)
    log(stage='init', dev=DEV, par=PAR, chunk=CHUNK, smoke=SMOKE, script_sha=src_sha[:12], fiora_commit=head[:12], model_sha=MODEL_SHA[:12])

    top_all = pl.read_parquet(CANDS, columns=['cohort', 'mid', 'cand_key', 'cand_smiles'])
    S, qrows = {}, set()
    for name, (cohorts, gglob, pglob) in SETS.items():
        G = pl.concat([pl.read_parquet(f, columns=['mid', 'rows']) for f in sorted(glob.glob(gglob))], how='vertical_relaxed')
        groups = {str(m): [int(x) for x in rs] for m, rs in zip(G['mid'].to_list(), G['rows'].to_list())}
        assert len(groups) == G.height, f'{name}: duplicate mid in groups'
        cand = pl.scan_parquet(sorted(glob.glob(pglob))).select('mid', 'cand_key', 'cand_smiles').unique() \
                 .sort('mid', 'cand_key', 'cand_smiles').collect()
        assert cand.select(pl.struct('mid', 'cand_key').n_unique()).item() == cand.height, f'{name}: duplicate (mid, cand_key)'
        top = top_all.filter(pl.col('cohort').is_in(list(cohorts))).select('mid', 'cand_key', pl.col('cand_smiles').alias('top_smiles')).unique()
        assert top.select(pl.struct('mid', 'cand_key').n_unique()).item() == top.height, f'{name}: top-20 smiles not unique per (mid, cand_key)'
        not_in_panel = top.join(cand, on=['mid', 'cand_key'], how='anti').height
        cand = cand.join(top, on=['mid', 'cand_key'], how='left', maintain_order='left')
        mism = cand.filter(pl.col('top_smiles').is_not_null() & (pl.col('top_smiles') != pl.col('cand_smiles'))).height
        assert mism == 0 and not_in_panel == 0, f'{name}: top-20 vs panel mismatch smiles={mism} missing={not_in_panel}'
        top_mids = sorted(set(cand.filter(pl.col('top_smiles').is_not_null())['mid'].to_list()))
        smoke_mids = set(top_mids[:SMOKE]) if SMOKE else None
        S[name] = dict(groups=groups, cand=cand, top_mids=top_mids, smoke_mids=smoke_mids, not_in_panel=not_in_panel, mismatch=mism)
        for m, rs in groups.items():
            if smoke_mids is None or m in smoke_mids:
                qrows.update(rs)
        log(stage='set_loaded', set=name, views=len(groups), candidate_rows=cand.height, top20_rows=int(cand['top_smiles'].is_not_null().sum()),
            views_with_top20=len(top_mids), query_rows=sum(len(r) for r in groups.values()))

    specs = query_specs(TRAIN, sorted(qrows))
    log(stage='query_spectra', requested=len(qrows), usable=len(specs))

    # Union of (smiles, adduct, ce) jobs over both sets (the screen's job key); deterministic names.
    adce = {}
    for name, d in S.items():
        for m, sm in zip(d['cand']['mid'].to_list(), d['cand']['top_smiles'].to_list()):
            if sm is None or (d['smoke_mids'] is not None and m not in d['smoke_mids']):
                continue
            for r in d['groups'].get(m, []):
                if r in specs:
                    adce.setdefault(sm, set()).add((specs[r][0], specs[r][1]))
    smis_sorted = sorted(adce)
    jobs_of, name_of, n = {}, {}, 0
    for sm in smis_sorted:
        jobs_of[sm] = []
        for ad, ce in sorted(adce[sm]):
            nm = f'j{n}'; n += 1; jobs_of[sm].append((nm, ad, ce)); name_of[(sm, ad, ce)] = nm
    tag = hashlib.sha256(json.dumps([[sm, [[a, c] for _, a, c in jobs_of[sm]]] for sm in smis_sorted]).encode()).hexdigest()[:16] + f'_c{CHUNK}'
    man = WORK / 'jobs_manifest.json'
    if man.exists():
        assert json.loads(man.read_text())['tag'] == tag, 'job list changed since the chunks were written; use a new WORKDIR'
    else:
        write_atomic(man, json.dumps({'tag': tag, 'smiles': len(smis_sorted), 'jobs': n, 'chunk': CHUNK}))
    log(stage='jobs', unique_smiles=len(smis_sorted), unique_predictions=n, manifest=tag)

    t_pred = time.monotonic()
    infos = run_chunks(smis_sorted, jobs_of, cdir, tag, parse_mgf, PAR)
    pred_seconds = round(time.monotonic() - t_pred, 1)
    invalid = {s for i in infos for s in i['invalid_smiles']}
    failed = {s for i in infos for s in i['predict_failed_smiles']}
    crashed = {s for i in infos for s in i['prefilter_crash_smiles']}
    valid_n = len(smis_sorted) - len(invalid)
    assert len(failed) <= max(5, 0.02 * valid_n), f'too many fiora-predict failures: {len(failed)} of {valid_n}'
    preds = {}
    for i in range(len(infos)):
        preds.update(parse_mgf(cdir / f'c{i:04d}.mgf'))
    log(stage='predictions_loaded', predicted=len(preds), invalid_smiles=len(invalid), predict_failed_smiles=len(failed), seconds=pred_seconds)

    res = {'what': 'FIORA channel A (top-20 by E0 per view, mean screen cosine over the view\'s query spectra) on r3 + FRESHDEV T9 panels',
           'prereg': 'PREREG_P1_P3.md addendum "A4 FIORA channel A and arm E1SA" (18:59 UTC 06-12)',
           'model_id': MODEL_ID, 'score_name': SCORE_NAME, 'script_sha256': src_sha, 'screen_script_sha256': SCREEN_SHA,
           'fiora_commit': head, 'model_sha256': MODEL_SHA, 'params_sha256': sha(PARAMS), 'train_sha256': train_sha,
           'cands_top20_sha256': sha(CANDS), 'device': DEV, 'parallel_chunks': PAR, 'chunk_smiles': CHUNK, 'smoke_views_per_set': SMOKE,
           'availability_unit': '(mid, cand_key); union over the mid\'s views of the top-20 by E0 (as fgn_infer)',
           'predictions': {'unique_smiles': len(smis_sorted), 'valid_fiora_smiles': valid_n, 'invalid_fiora_smiles': len(invalid),
                           'prefilter_crash_smiles': len(crashed), 'predict_failed_smiles': len(failed), 'requested': n,
                           'predicted': len(preds), 'chunks': len(infos), 'manifest': tag, 'seconds': pred_seconds}, 'sets': {}}
    for name, d in S.items():
        t = time.monotonic(); cand = d['cand']; groups = d['groups']
        sc = np.full(cand.height, np.nan); why = [None] * cand.height; partial = 0; n_pairs = 0
        for k, (m, sm) in enumerate(zip(cand['mid'].to_list(), cand['top_smiles'].to_list())):
            if sm is None:
                why[k] = 'not_in_top20'; continue
            if d['smoke_mids'] is not None and m not in d['smoke_mids']:
                why[k] = 'smoke_not_scored'; continue
            sp = [specs[r] for r in groups.get(m, []) if r in specs]
            if not sp:
                why[k] = 'no_usable_query_spectrum'; continue
            if sm in invalid:
                why[k] = 'invalid_fiora_smiles'; continue
            if sm in failed:
                why[k] = 'fiora_predict_failed'; continue
            sims = []
            for ad, ce, _inst, qpks in sp:
                nm = name_of.get((sm, ad, ce))
                if nm and nm in preds:
                    sims.append(cosine_sim(qpks, preds[nm]))
            n_pairs += len(sims)
            if not sims:
                why[k] = 'fiora_prediction_missing'; continue
            partial += len(sims) < len(sp)
            sc[k] = float(np.mean(sims))
        av = np.isfinite(sc)
        out = cand.select('mid', 'cand_key', 'cand_smiles').with_columns(
            pl.lit(MODEL_ID).alias('model_id'), pl.lit(MODEL_SHA).alias('checkpoint_sha256'), pl.lit(src_sha).alias('source_sha256'),
            pl.lit(SCORE_NAME).alias('score_name'), pl.Series('score', sc, dtype=pl.Float64).fill_nan(None),
            pl.Series('available', av), pl.Series('missing_reason', why, dtype=pl.String))
        outp = OUT / f'scores_long_a_{name}.parquet'; tmp = Path(f'{outp}.tmp')
        out.write_parquet(tmp); os.replace(tmp, outp)
        reasons = {r['missing_reason']: r['len'] for r in out.filter(~pl.col('available')).group_by('missing_reason').len().to_dicts()}
        top_mids = d['top_mids'] if d['smoke_mids'] is None else sorted(d['smoke_mids'])
        res['sets'][name] = {
            'views': len(groups), 'views_with_top20': len(d['top_mids']), 'views_scored_scope': len(top_mids),
            'views_with_usable_spectrum': sum(any(r in specs for r in groups.get(m, [])) for m in top_mids),
            'query_rows': sum(len(groups.get(m, [])) for m in top_mids), 'usable_query_spectra': sum(r in specs for m in top_mids for r in groups.get(m, [])),
            'candidate_rows': cand.height, 'rows_in_top20': int(cand['top_smiles'].is_not_null().sum()), 'available_rows': int(av.sum()),
            'partial_rows': int(partial), 'cosine_pairs': int(n_pairs), 'missing_by_reason': reasons,
            'top20_not_in_panel': d['not_in_panel'], 'top20_smiles_mismatch': d['mismatch'],
            'score_min': float(np.nanmin(sc)) if av.any() else None, 'score_max': float(np.nanmax(sc)) if av.any() else None,
            'score_mean': float(np.nanmean(sc)) if av.any() else None,
            'seconds': round(time.monotonic() - t, 1), 'output_sha256': sha(outp)}
        log(stage='set_done', set=name, **{k: v for k, v in res['sets'][name].items() if k != 'output_sha256'})
    res['seconds'] = round(time.monotonic() - T0, 1); res['pandas_imported'] = 'pandas' in sys.modules
    write_atomic(OUT / 'scores_long_a.json', json.dumps(res, indent=1))   # last: the job script's done marker
    log(stage='done', seconds=res['seconds'], pandas_imported=res['pandas_imported'])


if __name__ == '__main__':
    main()
