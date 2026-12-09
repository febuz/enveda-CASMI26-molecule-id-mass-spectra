"""L2_tims own-scorer stage for the non-TB (less risky) track (Claude, 8 December 2026).

Purpose: write l2tims_score.parquet = (molecule_id, cand_key, l2tims_score) for the Finalist-1-Safe Stage 9 hub, which
joins it on (molecule_id, cand_key) (`apply_dual_neural_and_extlib_hook`, shared_matrix_runtime.py).

Model: our L2_tims scorer, dataset develuse/casmi26-tb-scorer-l2tims (tb_scorer.pt = deploy checkpoint, tb_model.py,
tb_features.py, tb_config.json). It was trained by us on competition train.parquet only; the model/feature code derives
from the Apache-2.0 sanpier kit. A kit bundle dir (model.py, features.py, config.json + a checkpoint name) also loads,
which the parity test uses.

Scoring is the kit's inference.Scorer rule, vectorised:
* per molecule_id, spectrum embedding z and fp head p are averaged over its spectra (features.peaks / features.metadata);
* candidate fingerprint = features.structure(smiles) (stereo removed, canonical tautomer, Morgan r2, fp_bits), computed
  once per unique SMILES in a process pool;
* score = (encode_molecules(fp) . z) / temperature + fp_score_weight * (fp . p) / fp_bits;
* an unparsable SMILES gets NaN (the hub fills null with 0 before its per-molecule z-scaling).
No pandas. Usage inside a notebook:
    from l2tims_stage import score_candidates
    out = score_candidates(cands, spectra, bundle_dir)   # polars frames, see the docstring of score_candidates
    out.write_parquet(WORK / 'l2tims_score.parquet')
"""
import importlib.util, json, sys, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl
import torch

_FEAT = None


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod; spec.loader.exec_module(mod); return mod


def load_bundle(bundle_dir, checkpoint=None, device=None):
    """Dataset layout (tb_*) or kit layout (model.py, features.py, config.json + checkpoint)."""
    d = Path(bundle_dir); ds = (d / 'tb_scorer.pt').exists()
    names = ('tb_model.py', 'tb_features.py', 'tb_config.json', 'tb_scorer.pt') if ds else ('model.py', 'features.py', 'config.json', checkpoint or 'final_model.pt')
    feat = _load_module(d / names[1], 'features')   # model.py does `from features import ...` in the kit layout
    mdl = _load_module(d / names[0], 'l2tims_model')
    cfg = json.loads((d / names[2]).read_text()); device = device or ('cuda' if torch.cuda.is_available() else 'cpu')
    model = mdl.SpectrumCandidateModel(cfg).to(device)
    model.load_state_dict(torch.load(d / names[3], map_location=device, weights_only=True)['state_dict']); model.eval()
    return model, feat, cfg, device, d / names[1]


def _init(features_path):
    global _FEAT
    _FEAT = _load_module(features_path, 'features')


def _fp(args):
    s, nbits = args
    try:
        return s, _FEAT.structure(s, nbits)[-1].astype(np.uint8)
    except (ValueError, RuntimeError):
        return s, None


def fingerprints(smiles, features_path, nbits, workers=4):
    uniq = sorted(set(smiles))
    with Pool(workers, initializer=_init, initargs=(str(features_path),)) as p:
        return dict(p.imap_unordered(_fp, [(s, nbits) for s in uniq], chunksize=256))


@torch.inference_mode()
def score_candidates(cands, spectra, bundle_dir, checkpoint=None, workers=4, device=None, smiles_col='smiles', key_col='cand_key',
                     mz_col='ms2_mzs', int_col='ms2_normalized_intensities', prec_col='precursor_mz', adduct_col='adduct',
                     mode_col='ionization_mode', ce_col='collision_energy_ev', log=print):
    """cands: polars frame with molecule_id, key_col, smiles_col (one row per candidate structure).
    spectra: polars frame with molecule_id and the raw spectrum columns (one row per spectrum).
    Returns polars frame (molecule_id, key_col, l2tims_score) aligned to cands' rows."""
    t0 = time.monotonic(); model, feat, cfg, device, fpath = load_bundle(bundle_dir, checkpoint, device)
    T, W, B = cfg['temperature'], cfg['fp_score_weight'], cfg['fp_bits']
    fps = fingerprints(cands[smiles_col].to_list(), fpath, B, workers)
    good = [s for s, v in fps.items() if v is not None]; row = {s: i for i, s in enumerate(good)}
    F = np.stack([fps[s] for s in good]) if good else np.zeros((0, B), np.uint8)
    E = torch.cat([model.encode_molecules(torch.as_tensor(F[i:i + 4096], device=device, dtype=torch.float32))
                   for i in range(0, len(F), 4096)]) if len(F) else torch.zeros((0, 1), device=device)
    log(json.dumps({'l2tims_stage': 'fingerprints', 'unique_smiles': len(fps), 'valid': len(good), 'seconds': round(time.monotonic() - t0, 1)}))
    sp = {m: g for m, g in spectra.group_by('molecule_id', maintain_order=True)} if spectra.height else {}
    sp = {(k[0] if isinstance(k, tuple) else k): g for k, g in sp.items()}
    out = np.full(cands.height, np.nan, np.float64)
    mids = cands['molecule_id'].to_list(); smi = cands[smiles_col].to_list(); by = {}
    for i, m in enumerate(mids):
        by.setdefault(m, []).append(i)
    no_spec = 0
    for m, idx in by.items():
        g = sp.get(m)
        if g is None or not g.height:
            no_spec += 1; continue
        rec = []
        for s in g.iter_rows(named=True):
            p, n = feat.peaks(s[mz_col], s[int_col], s[prec_col], cfg['max_peaks'])
            md, a = feat.metadata(s[prec_col], s.get(adduct_col, ''), s.get(mode_col, ''), s.get(ce_col))
            rec.append((p, n, md, a))
        zs, ps = [], []
        for st in range(0, len(rec), 64):
            b = rec[st:st + 64]; t = [torch.as_tensor(np.array([r[j] for r in b]), device=device) for j in range(4)]
            z, p = model.encode_spectra(t[0].float(), t[1].long(), t[2].float(), t[3].long()); zs.append(z); ps.append(p)
        z = torch.cat(zs).mean(0); p = torch.cat(ps).mean(0)
        ok = [i for i in idx if smi[i] in row]
        if not ok:
            continue
        r = torch.as_tensor([row[smi[i]] for i in ok], device=device)
        fp = torch.as_tensor(F[r.cpu().numpy()], device=device, dtype=torch.float32)
        out[ok] = ((E[r] @ z) / T + W * (fp @ p) / B).double().cpu().numpy()
    log(json.dumps({'l2tims_stage': 'scored', 'molecules': len(by), 'without_spectra': no_spec, 'candidates': cands.height,
                    'scored': int(np.isfinite(out).sum()), 'seconds': round(time.monotonic() - t0, 1)}))
    return cands.select('molecule_id', key_col).with_columns(pl.Series('l2tims_score', out))
