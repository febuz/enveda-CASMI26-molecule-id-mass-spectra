import math
"""CASMI26 final inference driver: blocks 0-10 of docs/monografie_20261119/hoofdstukken/45_finale_notebook_architectuur.md.

Config-driven: final_config.json (written by the v3 analysis) names the winning scoring
  {"winner": "V4" | "E0.7" | "D&E0.7" | "R" | "R+fp" | "R+fp+V4" | ..., "features": [...], "gate": {"kind": "dmax"|"emax"|"both", "tau": .7, "te": .7}}
so the driver needs no code change after selection. Same feature code as the harness (query_features.candidate_panel).
Offline, Polars/Arrow, no pandas. Library raw scores on CUDA when available (fp32 sparse CSR), else CPU.
"""
from pathlib import Path
import argparse, csv, json, sys, time, importlib.util, hashlib
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from numeric_contract import neutral_mass, identity, fp, rrf, spectral_matrix
from fragment_contract_v2 import fragment_chunk_v2
from fragment_contract_v3 import fragment_chunk_v3
NEED_V3 = False
POP = {}
from polars_catalogue_inference import fragment_chunk, official_key, load_structure_cache, digest
from competition_safe_inference import SafeEngine, prepare_queries
from query_features import LibraryContext, candidate_panel


def load_library(libdir):
    """Prebuilt multi library asset: LT.npz (CSR, transposed), refs.parquet (smiles, pol), entropy.npz (m, v, off)."""
    from scipy import sparse
    LT = sparse.load_npz(libdir/'LT.npz').tocsr(); refs = pl.read_parquet(libdir/'refs.parquet')
    e = np.load(libdir/'entropy.npz')
    return LT, refs['normalized_smiles'].to_list(), refs['ionization_mode'].to_numpy(), e['m'], e['v'], e['off']


def fp_probabilities(fpnet_dirs, spectra_by_mol):
    import torch
    from fpnet_train import MLP, PeakTransformer, SpecCNN, peaks_of, NPEAK
    if isinstance(fpnet_dirs, (str, Path)):
        fpnet_dirs = [Path(fpnet_dirs)]
    else:
        fpnet_dirs = [Path(d) for d in fpnet_dirs if d is not None]
    loaded = []
    for d in fpnet_dirs:
        cfg = json.loads((d/'fpnet_config.json').read_text())
        ad = {x: i for i, x in enumerate(cfg['adducts'])}
        for name, cls in (('mlp', MLP), ('tf', PeakTransformer), ('cnn', SpecCNN)):
            if (d/f'fpnet_{name}.pt').exists():
                m = cls(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {}))
                m.load_state_dict(torch.load(d/f'fpnet_{name}.pt', map_location='cpu', weights_only=True))
                loaded.append((name, m.eval(), cfg, ad))
    print(json.dumps({'stage': 'fpnet_ensemble_loaded', 'fpnet_use_tf_mlp_mean': bool(getattr(a, 'fpnet_use_tf_mlp_mean', False)) if 'a' in locals() else None, 'n_models': len(loaded), 'families': [x[0] for x in loaded]}), flush=True)
    out = {}
    with torch.inference_mode():
        for mid, spectra in spectra_by_mol.items():
            by_fam = {}
            for name, m, cfg, ad in loaded:
                M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32); X = np.zeros((len(spectra), cfg['meta_dim']), np.float32); NP = np.zeros(len(spectra), np.float32)
                for i, s in enumerate(spectra):
                    pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv; NP[i] = float(len(pm))
                    ce = s.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
                    P[i] = s['precursor_mz']; X[i, :4] = [P[i]/1000., 1. if s['ionization_mode'] == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
                    X[i, 4+ad.get(s['adduct'], len(cfg['adducts']))] = 1.
                keep = V.max(1) > 0
                if keep.any():
                    t = [torch.from_numpy(x[keep]) for x in (M, V, X, P)]
                    w = np.log1p(np.maximum(NP[keep], 1.0)).astype(np.float32); w = w / (w.sum() + 1e-12); wt = torch.from_numpy(w)[:, None]
                    by_fam.setdefault(name, []).append((torch.sigmoid(m(*t)) * wt).sum(0).numpy())
            if by_fam:
                per = {fam: np.mean(arrs, axis=0) for fam, arrs in by_fam.items()}
                if 'mlp' in per and 'tf' in per:
                    per['ens'] = (per['mlp'] + per['tf']) / 2.0
                out[mid] = per
    return out


def pad57_init(asset_dir):
    """V26g (A2, 28-11): load the locked Pad57 TriModal checkpoints, hash-checked against the asset manifest; CPU inference."""
    import torch, pad57_overlay as P57
    from rdkit import Chem
    from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
    man = json.loads((asset_dir/'pad57_asset_manifest.json').read_text())
    for name, item in man['files'].items():
        assert hashlib.sha256((asset_dir/name).read_bytes()).hexdigest() == item['sha256'], 'Pad57 asset hash mismatch: ' + name
    torch.set_num_threads(max(1, min(4, __import__('os').cpu_count() or 1)))
    bi = P57.BiEncJEPA(17); bi.load_state_dict(torch.load(asset_dir/'bienc_jepa.pt', map_location='cpu', weights_only=True), strict=True); bi.eval()
    fw = P57.ForwardMS2Net(17); fw.load_state_dict(torch.load(asset_dir/'forward_ms2.pt', map_location='cpu', weights_only=True), strict=True); fw.eval()
    gens = (Chem, Descriptors, MACCSkeys, rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=P57.NBITS_R2, includeChirality=False),
            rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=P57.NBITS_R3, includeChirality=False), rdMolDescriptors)
    return {'P57': P57, 'torch': torch, 'bi': bi, 'fw': fw, 'gens': gens, 'cache': {}}


def pad57_rescore(M57, smiles, s_fp, h1, pop, popw, spectra, n_top):
    """Fused PubChem prefilter (A2): among the top n_top rows of the H1 score h1, z(fp) + 0.6 z(bi) + 0.3 z(jepa) + 0.4 z(fw)
    (the V26f weights), then z(fused) + popw*pop. Rows outside the top n_top get -inf. Raises on failure; caller falls back to h1."""
    P57, torch = M57['P57'], M57['torch']; C, D, MK, g2, g3, RD = M57['gens']
    idx = np.argsort(-h1)[:n_top]; X = np.zeros((len(idx), 6323), np.float32); ok = np.zeros(len(idx), bool)
    for j, i in enumerate(idx):
        smi = smiles[i]; f = M57['cache'].get(smi)
        if f is None:
            f = P57.make_mol_feature(smi, C, D, MK, g2, g3, RD)
            if len(M57['cache']) < 200000:
                M57['cache'][smi] = f if f is not None else False
        if f is not None and f is not False:
            X[j] = f; ok[j] = True
    if ok.sum() < 2:
        raise ValueError('too few featurised candidates')
    specs = []
    for sp in spectra:
        prec = float(sp['precursor_mz']); mz, it, npk = P57.peaks_of(sp['ms2_mzs'], sp['ms2_normalized_intensities'], prec)
        if npk == 0 or not np.isfinite(prec) or prec <= 0:
            continue
        ce = sp.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else float('nan')
        ad = np.zeros(len(P57.ADDUCTS)+1, np.float32); ad[P57.ADDUCTS.index(sp['adduct']) if sp['adduct'] in P57.ADDUCTS else len(P57.ADDUCTS)] = 1.
        meta = np.concatenate([np.asarray([prec/1000., 1. if sp['ionization_mode'] == 'positive' else -1., 0. if not np.isfinite(ce) else ce/100., float(not np.isfinite(ce))], np.float32), ad])
        specs.append((mz, it, prec, meta, math.log1p(npk)))
    if not specs:
        raise ValueError('no usable spectra')
    xm = torch.from_numpy(X[ok]); k = len(xm); sb = np.zeros(k); sj = np.zeros(k); sf = np.zeros(k); tw = 0.
    with torch.inference_mode():
        zm = M57['bi'].encode_mol(xm)
        for mz, it, prec, meta, wgt in specs:
            mt = torch.from_numpy(meta)[None]
            zq = M57['bi'].encode_spec(torch.from_numpy(mz)[None], torch.from_numpy(it)[None], mt, torch.tensor([prec], dtype=torch.float32))[0]
            qb = P57.bin_spec(mz, it, prec, torch.device('cpu'))[0]
            sb += wgt*(zm @ zq).float().numpy(); sj += wgt*(M57['bi'].predict_jepa(zm, mt.expand(k, -1)) @ zq).float().numpy()
            sf += wgt*(M57['fw'](xm, mt.expand(k, -1)) @ qb).float().numpy(); tw += wgt
    z = lambda v: (v-v.mean())/(v.std()+1e-9)
    fused = z(s_fp[idx][ok]) + 0.6*z(sb/tw) + 0.3*z(sj/tw) + 0.4*z(sf/tw)
    out = np.full(len(h1), -np.inf); out[idx[ok]] = z(fused) + popw*pop[idx[ok]]
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ['test', 'assets', 'model', 'cache', 'library', 'out']:
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--ranker-dir', type=Path); ap.add_argument('--fpnet', type=Path); ap.add_argument('--fpnet-extra', type=Path, action='append', default=[]); ap.add_argument('--fpnet-use-tf-mlp-mean', action='store_true', help='Codex #660/#661 fix: write 0.5*(fp_tf+fp_mlp) into fp_mlp so all 5 rankers actually see PeakTransformer'); ap.add_argument('--csi-logodds-blend', type=float, default=0.0, help='S1d CSI:FingerID Bayesian Log-Odds blend weight w in [0,1] on top of V6 TF/MLP Tanimoto'); ap.add_argument('--budget', type=float, default=28000)
    ap.add_argument('--full-limit', type=int, default=0, help='commit mode: full chain for the first N molecules only (0 = all)')
    ap.add_argument('--winner', default=None, help='override the scoring rule on the same rankers, e.g. R+fp+V4')
    ap.add_argument('--pop', type=Path, default=None, help='pool_popularity.csv (documentation prior, public dataset)')
    ap.add_argument('--expansion', type=Path, default=None, help='T9: dir with np_expansion_*.parquet (smiles, mass, parent_key) added to each mass window')
    ap.add_argument('--parent-prior', type=Path, default=None, help='T9-E1: own_pool_popularity.parquet (std_ik14, pop) for pop(parent) - delta')
    ap.add_argument('--pubchem-layer', type=Path, default=None, help='X7: own PubChem layer shards (pubchem_own_*.parquet: cid, smiles, mono_mass, pop)')
    ap.add_argument('--pubchem-k', type=int, default=150); ap.add_argument('--pubchem-ppm', type=float, default=10.)
    ap.add_argument('--pubchem-popw', type=float, default=0., help='H1 amendment (pre-registered 23-11): documentation-aware prefilter z(fp) + popw*pop, top --pubchem-k2 (0 = FP-only top K, as X7)')
    ap.add_argument('--pubchem-k2', type=int, default=0)
    ap.add_argument('--pubchem-pad57', type=Path, default=None, help='V26g (A2, 28-11): Pad57 TriModal fusion on the top-N of the H1 PubChem score (Pad57 asset dir)')
    ap.add_argument('--pubchem-pad57-n', type=int, default=2000)
    ap.add_argument('--r1-theta', type=float, default=None, help='R1 (pre-registered 23-11): an expansion candidate may take rank 1 only if its score beats the best catalogue score by more than theta (inf = never)')
    ap.add_argument('--h2b-ranker-dir', type=Path, default=None, help='H2b: dir with rankers/H2b_bal and rankers/H2b_nococo for H2b_ens_all3 (0.4*PROD+0.3*bal+0.3*nococo)')
    ap.add_argument('--e5-r4-dir', type=Path, default=None, help='H2g R4_extratrees ranker dir for E5_specR4 (0.40 PROD + 0.20 H2e_bal + 0.15 H2e_spec + 0.10 R4_bal + 0.15 R4_spec)')
    ap.add_argument('--h2e-ranker-dir', type=Path, default=None, help='H2e fix_rk E_bal+E_spec ranker dir (0.4*PROD+0.3*E_bal+0.3*E_spec)')
    ap.add_argument('--bio5-np-dir', type=Path, default=None, help='Quantized NP library dir (meta.parquet + kingdom_mask.npy) for BIO5 M1')
    ap.add_argument('--bio5-m234-dir', type=Path, default=None, help='BIO5 M2/M3/M4 dir (m2_enzyme_orthology + m3_molecule_alphafold)')
    ap.add_argument('--bio5-w', type=float, default=0.06, help='Fixed conservative BIO5-11100 weight (M1+M2+M3)')
    ap.add_argument('--t2-k', type=int, default=0, help='T2 (pre-registered 23-11, T2u): query-conditioned bidirectional derivatization from the top-k library analogs (0 = off)')
    ap.add_argument('--t2-two-step-top', type=int, default=20); ap.add_argument('--t2-ppm', type=float, default=20.)
    ap.add_argument('--t2-skip-exact-mass', action='store_true', help='B7 (zcode 26-11): skip analogs whose exact mass equals the query mass within the T2 tolerance; they only yield positional isomers')
    ap.add_argument('--formula-reorder', action='store_true', help='T4 (pre-registered 23-11): slot-preserving reorder inside same-mass blocks of ranks 2-25 by 1/(3+r)+0.5/(3+r_fp)')
    ap.add_argument('--parent-prior-delta', type=float, default=1.0); ap.add_argument('--expansion-gate', type=float, default=None,
                    help='T9-E1c: rank expansion candidates only if the catalogue max dmax is below this value')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    cfg = json.loads((a.ranker_dir/'final_config.json').read_text()) if a.ranker_dir else {'winner': 'V4', 'gate': {'kind': 'dmax', 'tau': .7}}
    if getattr(a, 'winner', None):   # scoring-rule override on the same frozen rankers (e.g. the pre-registered runner-up R+fp+V4)
        assert a.winner.startswith(cfg['winner']), (a.winner, cfg['winner']); cfg['winner'] = a.winner
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    # block 1-2
    q, input_repairs = prepare_queries(a.test); load_structure_cache(a.cache); engine = SafeEngine(a.assets, a.model)
    if a.pop is not None:   # documentation prior (V5: +0.021 public); keyed by the scorer InChIKey14
        pt = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
        POP.update({k: float(v) for k, v in pt.drop_nulls().group_by('inchikey14').agg(pl.col('pop').max()).iter_rows()})
        cfg.setdefault('w_pop', 0.15)
    if 'collision_energy_ev' in pl.read_parquet_schema(a.test):   # same metadata as fpnet training (mean eV for stepped CE)
        ce = pl.read_parquet(a.test, columns=['collision_energy_ev'])['collision_energy_ev']
        if isinstance(ce.dtype, (pl.List, pl.Array)):
            ce = ce.list.mean()
        q = q.with_columns(ce.cast(pl.Float64, strict=False).alias('ce'))   # prepare_queries keeps input row order
    EXP = None; PPOP = {}
    if a.expansion is not None:   # T9 (pre-registered 22-11): one biochemical tailoring step on COCONUT parents as extra candidates
        EXP = pl.concat([pl.read_parquet(f, columns=['smiles', 'mass', 'parent_key']) for f in sorted(a.expansion.rglob('np_expansion_*.parquet'))]).sort('mass').with_columns(pl.lit(False).alias('coconut'))
        if a.parent_prior is not None:
            PPOP = dict(pl.read_parquet(a.parent_prior, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
        log(stage='expansion', products=EXP.height, parent_prior_keys=len(PPOP), delta=a.parent_prior_delta, gate=a.expansion_gate)
    EXPM = EXP['mass'].to_numpy() if EXP is not None else None
    PCL = {}   # X7: own PubChem layer, 50-Da shards loaded lazily (LRU of 2)
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator
    PCGEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    M57 = pad57_init(a.pubchem_pad57) if a.pubchem_pad57 is not None else None; PADSTAT = {'ok': 0, 'fail': 0, 'err': ''}   # V26g (A2)
    def pc_window(mass):
        tol = max(.003, abs(mass)*a.pubchem_ppm*1e-6); out = []
        for lo in sorted({int((mass-tol)//50*50), int((mass+tol)//50*50)}):
            if lo not in PCL:
                f = a.pubchem_layer/f'pubchem_own_{lo:04d}.parquet'
                if not f.exists():
                    continue
                if len(PCL) >= 2:
                    PCL.pop(next(iter(PCL)))
                PCL[lo] = pl.read_parquet(f, columns=['smiles', 'mono_mass', 'pop'])
            fr = PCL[lo]; mm = fr['mono_mass'].to_numpy(); i0, i1 = int(np.searchsorted(mm, mass-tol)), int(np.searchsorted(mm, mass+tol, side='right'))
            out.append(fr.slice(i0, i1-i0))
        return pl.concat(out) if out else None
    LT, ref_smiles, ref_pol, em, ev, eo = load_library(a.library); ctx = LibraryContext(LT, ref_smiles, ref_pol, em, ev, eo, identity)
    csi_log_pi = csi_log_1mpi = None
    csi_prior_audit = {'status': 'disabled', 'blend': float(a.csi_logodds_blend)}
    if a.csi_logodds_blend > 0:
        _uniq_ref = sorted({s for s in ref_smiles if isinstance(s, str) and s})
        _eligible_csi = len(_uniq_ref)
        _rng_csi = np.random.default_rng(42)
        if len(_uniq_ref) > 25000:
            _ix_csi = _rng_csi.choice(len(_uniq_ref), size=25000, replace=False)
            _uniq_ref = [_uniq_ref[int(i)] for i in _ix_csi]
        _cnt_csi = np.zeros(4096, dtype=np.float64); _nok_csi = 0
        for _s_csi in _uniq_ref:
            _m_csi = Chem.MolFromSmiles(_s_csi)
            if _m_csi is not None:
                _cnt_csi[list(PCGEN.GetFingerprint(_m_csi).GetOnBits())] += 1.0; _nok_csi += 1
        _pi_csi = np.clip((_cnt_csi + 1.0) / (_nok_csi + 2.0), 1e-4, 0.999).astype(np.float64)
        csi_log_pi = np.log(_pi_csi); csi_log_1mpi = np.log(1.0 - _pi_csi)
        _refs_path_csi = Path(a.library) / 'refs.parquet'
        csi_prior_audit = {'status': 'computed', 'source': 'competition training library refs.parquet', 'source_sha256': digest(_refs_path_csi), 'eligible_unique_smiles': int(_eligible_csi), 'selected_smiles': int(len(_uniq_ref)), 'valid_rdkit_molecules': int(_nok_csi), 'selected_smiles_sha256': hashlib.sha256(('\n'.join(sorted(_uniq_ref))).encode('utf-8')).hexdigest(), 'prior_vector_sha256': hashlib.sha256(_pi_csi.tobytes()).hexdigest(), 'prior_dtype': str(_pi_csi.dtype), 'fingerprint': 'Morgan radius=2 fpSize=4096', 'smoothing_alpha': 1.0, 'seed': 42, 'sampling': 'sorted unique normalized_smiles; NumPy default_rng choice without replacement, max 25000', 'blend': float(a.csi_logodds_blend)}
        log(stage='csi_bit_priors_ready', n_mols=_nok_csi, blend=float(a.csi_logodds_blend), mean_pi=float(_pi_csi.mean()), min_pi=float(_pi_csi.min()), max_pi=float(_pi_csi.max()))
    gpu = None
    try:
        import torch
        if torch.cuda.is_available():
            import gpu_kernels as gk
            gpu = gk.GpuLibrary(LT, ref_pol)   # block 5 on CUDA, fp32; parity-tested (casmi26-gpu-kernel-parity-*)
    except Exception as e:   # CPU path is the reference; GPU is only an accelerator
        log(stage='gpu_unavailable', error=str(e)[:200])
    groups = sorted(q.partition_by('molecule_id', maintain_order=True), key=lambda g: g['molecule_id'][0])
    spectra_by_mol = {g['molecule_id'][0]: g.to_dicts() for g in groups}
    global NEED_V3
    NEED_V3 = any(str(c).startswith('rep_') for c in (cfg.get('features') or []))
    log(stage='inputs', molecules=len(groups), spectra=q.height, gpu=gpu is not None, winner=cfg['winner'], fragment_v3=NEED_V3)
    # blocks 3 + 8, lazily inside the budget loop (21-11): candidates are built only for molecules that are reached;
    # fingerprints and fragment jobs only for molecules on the full path, LOOKAHEAD molecules ahead in the process pool.
    # Per-molecule computations are unchanged, so the output is identical whenever the budget is not binding.
    mol = {}; order = list(spectra_by_mol); LOOKAHEAD = 6

    def base(mid):
        if mid not in mol:
            masses = [m for m in (neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra_by_mol[mid]) if np.isfinite(m) and m > 0]
            mass = float(np.median(masses)); records = engine.candidates(engine.catalogue, mass)
            for r in records:
                r['expansion'] = False
            if EXP is not None:   # catalogue wins on duplicate keys; expansion records carry their parent's documentation
                tol = max(.003, abs(mass)*30e-6); lo_, hi_ = int(np.searchsorted(EXPM, mass-tol)), int(np.searchsorted(EXPM, mass+tol, side='right'))
                ewin = EXP.slice(lo_, hi_-lo_); pk = dict(zip(ewin['smiles'].to_list(), ewin['parent_key'].to_list())); extra = []
                if ewin.height:
                    try:
                        extra = engine.candidates(ewin, mass)
                    except ValueError:
                        extra = []
                have = {r['key'] for r in records}
                for r in extra:
                    if r['key'] not in have:
                        r['expansion'] = True; r['parent_pop'] = PPOP.get(pk.get(r['output_smiles']), 0.); records.append(r); have.add(r['key'])
            if a.pubchem_layer is not None and mid in probs:   # X7: PubChem channel, FPNet probability-Tanimoto prefilter, top K
                w = pc_window(mass)
                if w is not None and w.height:
                    pr = next(iter(probs[mid].values())) if 'ens' not in probs[mid] else probs[mid]['ens']; psum = float(pr.sum())
                    if w.height > 30000:   # memory/time bound for extreme windows: keep the best-documented 30k
                        w = w.sort('pop', descending=True).head(30000)
                    sc = np.zeros(w.height, np.float32)   # probability-Tanimoto from on-bit indices: no dense matrix, no cache (OOM fix 22-11)
                    unparsable = []
                    for i, s in enumerate(w['smiles'].to_list()):
                        mm = Chem.MolFromSmiles(s)
                        if mm is not None:
                            on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)
                        else:
                            unparsable.append(i)
                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:   # H1 amendment: top K2 by z(fp) + popw*pop, the same rule as harness_t9 --pubchem-popw
                        s64 = sc.astype(np.float64); s64[unparsable] = -1.   # no fingerprint -> lowest fp score, as in the harness
                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2
                        if M57 is not None:   # V26g (A2): Pad57 fusion on the top-N of the H1 score; per-molecule fallback to H1 on any failure
                            try:
                                sc = pad57_rescore(M57, w['smiles'].to_list(), s64, sc, w['pop'].fill_null(0.).to_numpy().astype(np.float64), a.pubchem_popw, spectra_by_mol[mid], a.pubchem_pad57_n); PADSTAT['ok'] += 1
                            except Exception as e_:
                                PADSTAT['fail'] += 1; PADSTAT['err'] = repr(e_)[:200]
                    else:
                        pc_k = a.pubchem_k
                    top = np.argsort(-sc)[:pc_k]; sel = w[top.tolist()].with_columns(pl.col('mono_mass').alias('mass'), pl.lit(False).alias('coconut')).sort('mass')
                    pcpop = dict(zip(sel['smiles'].to_list(), sel['pop'].to_list()))
                    try:
                        extra = engine.candidates(sel.select('smiles', 'mass', 'coconut'), mass)
                    except ValueError:
                        extra = []
                    have = {r['key'] for r in records}
                    for r in extra:
                        if r['key'] not in have:
                            r['pubchem'] = True; r['pc_pop'] = float(pcpop.get(r['output_smiles'], 0.)); records.append(r); have.add(r['key'])
                    npc.append(sum(1 for r in records if r.get('pubchem')))
            if a.t2_k:   # T2: mass-gated tailoring transforms (t2_regen) on the query's top-k library analogs; parent prior = pop(analog) - delta
                raws_t2 = ctx.raw_scores(spectra_by_mol[mid]); best = {}
                for raw, s_ in zip(raws_t2, spectra_by_mol[mid]):
                    pm_ = ctx.polmask.get(s_['ionization_mode'])
                    if pm_ is None:
                        continue
                    sc = np.where(pm_, raw, 0.); kk = min(4*a.t2_k, len(sc))
                    for j in np.argpartition(sc, -kk)[-kk:]:
                        idt = ctx.ref_key(int(j)) if sc[j] > 0 else None
                        if idt and sc[j] > best.get(idt[0], (0., None))[0]:
                            best[idt[0]] = (float(sc[j]), idt[1])
                t2p = {}
                for rank, (_, smi_) in enumerate(sorted(best.values(), reverse=True)[:a.t2_k]):
                    if a.t2_skip_exact_mass and (m_ := t2_mass(smi_)) is not None and abs(m_-mass) <= max(.003, a.t2_ppm*1e-6*mass):   # B7: an analog with the query's own mass only yields its positional isomers
                        continue
                    srckey = next((k for k, v in best.items() if v[1] == smi_), None)
                    for s2, _ in t2_products(smi_, mass, rank < a.t2_two_step_top, a.t2_ppm):
                        t2p.setdefault(s2, srckey)
                if t2p:
                    tdf = pl.DataFrame({'smiles': list(t2p), 'mass': [t2_mass(x) for x in t2p], 'coconut': [False]*len(t2p)}).drop_nulls('mass').sort('mass')
                    try:
                        extra = engine.candidates(tdf, mass)
                    except ValueError:
                        extra = []
                    have = {r['key'] for r in records}
                    for r in extra:
                        sk = t2p.get(r['output_smiles']) or t2p.get(r['smiles'])
                        if r['key'] not in have:
                            r['expansion'] = True; r['t2'] = True; r['parent_pop'] = PPOP.get(sk, 0.); records.append(r); have.add(r['key'])
                    nt2.append(sum(1 for r in records if r.get('t2')))
            mol[mid] = {'mass': mass, 'records': records}
        return mol[mid]

    def full(mid):
        m = base(mid)
        if 'cfp' not in m:
            records, cfp = m['records'], []
            for r in records:
                try:
                    cfp.append(fp(r['smiles']))
                except Exception:
                    r['smiles'] = r['output_smiles']; cfp.append(fp(r['smiles']))
            strings = [r['smiles'] for r in records]; chunks = [(strings[i:i+128], spectra_by_mol[mid]) for i in range(0, len(strings), 128)]
            m.update(cfp=cfp, f1=[engine.pool.submit(fragment_chunk, c) for c in chunks], f2=[engine.pool.submit(fragment_chunk_v2, c) for c in chunks],
                     f3=[engine.pool.submit(fragment_chunk_v3, c) for c in chunks] if NEED_V3 else [])
        return m
    log(stage='candidates', molecules=len(order), lazy=True)
    # block 7
    probs = fp_probabilities([a.fpnet] + list(a.fpnet_extra or []), spectra_by_mol) if a.fpnet else {}
    models = []
    if cfg['winner'].startswith('R'):
        import lightgbm as lgb
        models = [lgb.Booster(model_file=str(p)) for p in sorted((a.ranker_dir/'rankers'/cfg['ranker_subdir']).glob('classmixed_ranker_seed*.txt'))]
        assert len(models) == 3, 'expected 3 seed models'
    h2b_bal_models, h2b_bal_feats, h2b_nc_models, h2b_nc_feats = [], [], [], []
    ranker_mode = 'PROD'
    if a.h2e_ranker_dir is not None:
        import lightgbm as lgb
        bd = a.h2e_ranker_dir/'rankers'/'E_bal'
        nd = a.h2e_ranker_dir/'rankers'/'E_spec'
        h2b_bal_feats = json.loads((bd/'features.json').read_text())
        h2b_nc_feats = json.loads((nd/'features.json').read_text())
        h2b_bal_models = [lgb.Booster(model_file=str(p)) for p in sorted(bd.glob('classmixed_ranker_seed*.txt'))]
        h2b_nc_models = [lgb.Booster(model_file=str(p)) for p in sorted(nd.glob('classmixed_ranker_seed*.txt'))]
        assert len(h2b_bal_models) == 3 and len(h2b_nc_models) == 3, 'expected 3 H2e seed models each'
        ranker_mode = 'H2e_ens_spec'
        log(stage='h2e_loaded', bal_feats=len(h2b_bal_feats), spec_feats=len(h2b_nc_feats))
    e5_r4b_models, e5_r4b_feats, e5_r4s_models, e5_r4s_feats = [], [], [], []
    if a.e5_r4_dir is not None:   # E5_specR4 (V23b): as casmi_final_v23.py
        import lightgbm as lgb
        _r4bd = next(q.parent for q in a.e5_r4_dir.rglob('features.json') if q.parent.name == 'R4_extratrees_bal')
        _r4sd = next(q.parent for q in a.e5_r4_dir.rglob('features.json') if q.parent.name == 'R4_extratrees_spec')
        e5_r4b_feats = json.loads((_r4bd / 'features.json').read_text())
        e5_r4s_feats = json.loads((_r4sd / 'features.json').read_text())
        e5_r4b_models = [lgb.Booster(model_file=str(p)) for p in sorted(_r4bd.glob('classmixed_ranker_seed*.txt'))]
        e5_r4s_models = [lgb.Booster(model_file=str(p)) for p in sorted(_r4sd.glob('classmixed_ranker_seed*.txt'))]
        assert len(e5_r4b_models) == 3 and len(e5_r4s_models) == 3, 'expected 3 R4 seed models each'
        ranker_mode = 'E5_specR4'
        log(stage='e5_r4_loaded', r4b_feats=len(e5_r4b_feats), r4s_feats=len(e5_r4s_feats))
    elif a.h2b_ranker_dir is not None:
        import lightgbm as lgb
        bd = a.h2b_ranker_dir/'rankers'/'H2b_bal'
        nd = a.h2b_ranker_dir/'rankers'/'H2b_nococo'
        h2b_bal_feats = json.loads((bd/'features.json').read_text())
        h2b_nc_feats = json.loads((nd/'features.json').read_text())
        h2b_bal_models = [lgb.Booster(model_file=str(p)) for p in sorted(bd.glob('classmixed_ranker_seed*.txt'))]
        h2b_nc_models = [lgb.Booster(model_file=str(p)) for p in sorted(nd.glob('classmixed_ranker_seed*.txt'))]
        assert len(h2b_bal_models) == 3 and len(h2b_nc_models) == 3, 'expected 3 H2b seed models each'
        ranker_mode = 'H2b_ens_all3'
        log(stage='h2b_loaded', bal_feats=len(h2b_bal_feats), nococo_feats=len(h2b_nc_feats))

    bio5_m1_km, bio5_m2_sc, bio5_m3_sc = {}, {}, {}
    if a.bio5_np_dir is not None:
        _mpq = next(a.bio5_np_dir.rglob('meta.parquet'))
        _km = np.load(_mpq.parent / 'kingdom_mask.npy').astype(np.uint8)
        _iks = pl.read_parquet(_mpq, columns=['ik14'])['ik14'].to_list()
        bio5_m1_km = {k: int(v) for k, v in zip(_iks, _km.tolist()) if int(v) & 15}
    if a.bio5_m234_dir is not None:
        _m2df = pl.read_parquet(a.bio5_m234_dir / 'm2_enzyme_orthology.parquet')
        for _r in _m2df.iter_rows(named=True):
            _hub = bool(_r['is_hub_cofactor'])
            _ne = int(_r['n_sprot_enzymes'])
            _sec = 1.0 if _r['is_secondary_metab_ec'] else 0.0
            _raw2 = math.tanh(0.30 * math.log1p(_ne) + 0.35 * _sec) if not _hub else 0.10
            _conf2 = (0.85 if _ne > 0 else 0.55) if not _hub else 0.15
            bio5_m2_sc[_r['ik14']] = _raw2 * _conf2
        _m3df = pl.read_parquet(a.bio5_m234_dir / 'm3_molecule_alphafold.parquet')
        for _r in _m3df.iter_rows(named=True):
            _plddt = float(_r['max_global_plddt']) / 100.0
            _vh = float(_r['max_frac_plddt_very_high'])
            _sq = _plddt * (0.5 + 0.5 * _vh)
            _pb = 0.0
            if _r['has_afill_pocket'] and _r['min_afill_local_rmsd'] is not None:
                _rmsd = max(float(_r['min_afill_local_rmsd']), 0.0)
                _cl = max(int(_r['min_afill_clash_count'] or 0), 0)
                _pb = 0.35 * math.exp(-_rmsd) / (1.0 + 0.25 * _cl)
            _raw3 = min(max(_sq * 0.65 + _pb, 0.0), 1.0)
            _conf3 = 0.90 if _r['has_afill_pocket'] else 0.65
            bio5_m3_sc[_r['ik14']] = _raw3 * _conf3
    if bio5_m1_km or bio5_m2_sc or bio5_m3_sc:
        log(stage='bio5_11100_loaded', m1_keys=len(bio5_m1_km), m2_keys=len(bio5_m2_sc), m3_keys=len(bio5_m3_sc), w=a.bio5_w)
    tmp = a.out/'submission.pending.csv'; written = 0; degraded = 0; gated = 0; nexp = []; npc = []; nt2 = []
    detail = (a.out/'molecule_detail.jsonl').open('w')   # per-molecule ordered list + class-1 library-lock flag (fusion input)
    with tmp.open('w', newline='') as stream:
        w = csv.DictWriter(stream, fieldnames=['molecule_id', 'smiles']); w.writeheader()
        for idx, (mid, spectra) in enumerate(spectra_by_mol.items()):
            over = time.monotonic()-t0 > a.budget or (a.full_limit and idx >= a.full_limit)
            if not over:
                for j in range(idx, min(len(order), idx+LOOKAHEAD)):
                    if not (a.full_limit and j >= a.full_limit):
                        full(order[j])
            m = base(mid) if over else full(mid); records = m['records']; keys = [r['key'] for r in records]; dm = None
            if over:   # block 10 fallback: direct library score only
                degraded += 1; best = {}   # library scores on the GPU when available (parity-tested kernel), else CPU
                raws = list(gpu.scores(spectral_matrix((s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra)).cpu().numpy()) if gpu else ctx.raw_scores(spectra)
                for raw, s in zip(raws, spectra):
                    pm_ = ctx.polmask.get(s['ionization_mode']); sc = np.where(pm_, raw, 0.) if pm_ is not None else 0*raw
                    for j in np.argsort(-sc)[:256]:
                        k = (ctx.ref_key(int(j)) or (None,))[0]
                        if k and sc[j] > best.get(k, 0):
                            best[k] = float(sc[j])
                score = np.asarray([best.get(k, 0.) for k in keys])
            else:
                v1 = np.concatenate([f.result() for f in m['f1']]); v2 = np.concatenate([f.result() for f in m['f2']])
                v3 = np.concatenate([f.result() for f in m['f3']]) if m['f3'] else None
                raws = list(gpu.scores(spectral_matrix((s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra)).cpu().numpy()) if gpu else None
                panel, fusion, dmax = candidate_panel(ctx, engine.model, records, m['cfp'], spectra, m['mass'], v1, v2, raws=raws, v3=v3)
                dm = np.asarray(dmax)
                if mid in probs:   # same definition as fp_score.py: probability-Tanimoto, plus per-query gap
                    C = np.stack([_fp4096(r['smiles']) for r in records])
                    for name, pr in probs[mid].items():
                        inter = C@pr; s_ = (inter/(pr.sum()+C.sum(1)-inter+1e-6)).astype(np.float32)
                        panel['fp_'+name] = s_; panel['fp_'+name+'_gap'] = s_-s_.max()
                    if a.fpnet_use_tf_mlp_mean and 'fp_tf' in panel and 'fp_mlp' in panel:
                        _s_mix = (0.5 * (panel['fp_tf'] + panel['fp_mlp'])).astype(np.float32)
                        if a.csi_logodds_blend > 0 and csi_log_pi is not None and 'tf' in probs[mid] and 'mlp' in probs[mid] and len(records) > 1:
                            _p_ens = np.clip(0.5 * (probs[mid]['tf'] + probs[mid]['mlp']), 1e-4, 1.0 - 1e-4).astype(np.float64)
                            _lp, _l1p = np.log(_p_ens), np.log(1.0 - _p_ens)
                            _llr = C.astype(np.float64) @ ((_lp - _l1p) - (csi_log_pi - csi_log_1mpi)) + float((_l1p - csi_log_1mpi).sum())
                            _rm, _rs = float(_s_mix.mean()), float(_s_mix.std()) + 1e-6
                            _z_llr = (_llr - float(_llr.mean())) / (float(_llr.std()) + 1e-6)
                            _llr_sc = np.clip(_rm + _rs * _z_llr, 0.0, 1.0).astype(np.float32)
                            _w_csi = float(a.csi_logodds_blend)
                            _s_mix = ((1.0 - _w_csi) * _s_mix + _w_csi * _llr_sc).astype(np.float32)
                        panel['fp_mlp'] = _s_mix; panel['fp_mlp_gap'] = _s_mix - _s_mix.max()
                rank = np.mean([mdl.predict(np.stack([panel[c] for c in cfg['features']], 1).astype(np.float32)) for mdl in models], axis=0) if models else None
                pop = (np.asarray([(r['parent_pop']-a.parent_prior_delta) if r.get('expansion') else r['pc_pop'] if r.get('pubchem') else POP.get(r['key'], 0.) for r in records])
                       if (POP or PPOP or a.pubchem_layer is not None) else None)
                isexp = np.asarray([bool(r.get('expansion')) for r in records])
                if a.expansion_gate is not None and isexp.any() and (~isexp).any() and float(np.max(np.asarray(dmax)[~isexp])) >= a.expansion_gate:
                    keep = np.flatnonzero(~isexp); score = np.full(len(records), -np.inf)   # E1c: strong catalogue library hit -> catalogue only
                    sub = lambda x: None if x is None else np.asarray(x)[keep]
                    score[keep] = final_score(cfg['winner'], sub(fusion), sub(rank), sub(dmax), sub(panel['emax']), sub(pop), float(cfg.get('w_pop', 0.)))
                    gated += 1
                else:
                    if h2b_bal_models and h2b_nc_models and rank is not None and pop is not None:
                        panel['st_abs_ppm'] = np.abs(np.nan_to_num(np.asarray(panel['mass_error_ppm'], np.float64), nan=99.)).astype(np.float32)
                        for _col in ('analog', 'dmax', 'emax', 'fp_mlp', 'v2_int12w', 'v2_loghyp', 'v2_precision'):
                            _v = np.nan_to_num(np.asarray(panel[_col], np.float64), nan=0.) if _col in panel else np.zeros(len(records), np.float64)
                            panel[f'st_{_col}_gap'] = (_v - _v.max()).astype(np.float32)
                            panel[f'st_{_col}_z'] = ((_v - _v.mean()) / (_v.std() + 1e-9)).astype(np.float32)
                        _xb = np.stack([panel[c] for c in h2b_bal_feats], 1).astype(np.float32)
                        _xn = np.stack([panel[c] for c in h2b_nc_feats], 1).astype(np.float32)
                        _rb = np.mean([mdl.predict(_xb) for mdl in h2b_bal_models], axis=0)
                        _rn = np.mean([mdl.predict(_xn) for mdl in h2b_nc_models], axis=0)
                        _zn = lambda a_: (a_ - a_.mean()) / (a_.std() + 1e-9)
                        if e5_r4b_models and e5_r4s_models:   # E5_specR4 (V23b)
                            _xr4b = np.stack([panel[c] for c in e5_r4b_feats], 1).astype(np.float32)
                            _xr4s = np.stack([panel[c] for c in e5_r4s_feats], 1).astype(np.float32)
                            _r4b = np.mean([mdl.predict(_xr4b) for mdl in e5_r4b_models], axis=0)
                            _r4s = np.mean([mdl.predict(_xr4s) for mdl in e5_r4s_models], axis=0)
                            score = 0.40 * _zn(rank) + 0.20 * _zn(_rb) + 0.15 * _zn(_rn) + 0.10 * _zn(_r4b) + 0.15 * _zn(_r4s) + float(cfg.get('w_pop', 0.)) * pop
                        else:
                            score = 0.40 * _zn(rank) + 0.30 * _zn(_rb) + 0.30 * _zn(_rn) + float(cfg.get('w_pop', 0.)) * pop
                        if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc):
                            _ord = np.argsort(-score, kind='stable')
                            _qvec = np.zeros(4, dtype=np.float64)
                            for _rk_i, _ci in enumerate(_ord[:15], 1):
                                _km_i = bio5_m1_km.get(keys[int(_ci)], 0) & 15
                                if _km_i:
                                    _wrk = 1.0 / math.log2(_rk_i + 1.0)
                                    for _b in range(4):
                                        if _km_i & (1 << _b):
                                            _qvec[_b] += _wrk
                            if _qvec.sum() > 0:
                                _qvec /= _qvec.sum()
                            _bdelta = np.zeros(len(records), dtype=np.float64)
                            for _ci in _ord[:150]:
                                _ck = keys[int(_ci)]
                                _d_tot = 0.0
                                _km_c = bio5_m1_km.get(_ck, 0)
                                _kg4 = _km_c & 15
                                if _kg4:
                                    _cvec = np.array([1.0 if (_kg4 & (1 << _b)) else 0.0 for _b in range(4)], dtype=np.float64)
                                    _cvec /= max(_cvec.sum(), 1.0)
                                    if _qvec.sum() > 0:
                                        _r1 = float(np.clip(2.0 * float(np.dot(_qvec, _cvec)) - 0.35, -1.0, 1.0))
                                        _c1 = 0.75 if (_km_c & (32 | 64)) else 0.50
                                    else:
                                        _r1, _c1 = 0.25, 0.40
                                    _d_tot += a.bio5_w * _r1 * _c1
                                _v2 = bio5_m2_sc.get(_ck)
                                if _v2 is not None:
                                    _d_tot += a.bio5_w * _v2
                                _v3 = bio5_m3_sc.get(_ck)
                                if _v3 is not None:
                                    _d_tot += a.bio5_w * _v3
                                _bdelta[int(_ci)] = _d_tot
                            score = score + _bdelta
                    else:
                        score = final_score(cfg['winner'], fusion, rank, dmax, panel['emax'], pop, float(cfg.get('w_pop', 0.)))
                nexp.append(int(isexp.sum()))
                if a.r1_theta is not None and isexp.any() and (~isexp).any():   # R1: protect the catalogue leader against expansion candidates
                    sc_ = np.asarray(score, float); ct = int(np.flatnonzero(~isexp)[np.argmax(sc_[~isexp])]); et = int(np.flatnonzero(isexp)[np.argmax(sc_[isexp])])
                    if not sc_[et]-sc_[ct] > a.r1_theta:
                        score = sc_.copy(); score[ct] = sc_.max()+1.
            out = []; keys = []; seen = set(); first = None; idx = []
            for i in np.argsort(-np.asarray(score), kind='stable'):
                k = official_key(records[int(i)]['output_smiles'])
                if k is None or k in seen:
                    continue
                seen.add(k); idx.append(int(i)); first = int(i) if first is None else first
                if len(idx) == 25:
                    break
            if a.formula_reorder and not over and len(idx) > 2:   # T4: same-mass blocks keep their slots; members re-sorted by pipeline+FP rank; rank 1 fixed
                catmax = float(np.max(np.asarray(dmax)[~isexp])) if (~isexp).any() else 0.
                fpc = 'fp_ens' if 'fp_ens' in panel else next((c for c in panel if c.startswith('fp_') and not c.endswith('_gap')), None)
                if catmax < .9 and fpc is not None:
                    fpv = np.asarray(panel[fpc]); fr = {int(j): r for r, j in enumerate(np.argsort(-fpv, kind='stable'))}; pr = {j: r for r, j in enumerate(idx)}
                    mass = np.round(np.asarray(panel['mass'], float), 4); blocks = {}
                    for pos, j in enumerate(idx[1:], 1):
                        blocks.setdefault(mass[j], []).append(pos)
                    for poss in blocks.values():
                        if len(poss) > 1:
                            mem = sorted((idx[q] for q in poss), key=lambda j: -(1/(3+pr[j])+.5/(3+fr[j])))
                            for q, j in zip(poss, mem):
                                idx[q] = j
            for i in idx:
                out.append(records[i]['output_smiles']); keys.append(official_key(records[i]['output_smiles']))
            w.writerow({'molecule_id': mid, 'smiles': ';'.join(out)}); written += 1
            lock = bool(dm is not None and first is not None and dm[first] >= .7)   # our top-1 itself is a strong library identity hit
            detail.write(json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}) + '\n')
    engine.close(); detail.close()
    reread = pl.read_csv(tmp, schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
    assert reread.height == len(spectra_by_mol) and set(reread['molecule_id']) == set(spectra_by_mol) and not reread['smiles'].null_count()
    tmp.replace(a.out/'submission.csv')
    report = {'status': 'passed', 'molecules': written, 'degraded': degraded, 'full_limit': a.full_limit, 'winner': cfg['winner'], 'w_pop': cfg.get('w_pop', 0.), 'pop_keys': len(POP), 'expansion_products': 0 if EXP is None else EXP.height, 'expansion_median_per_molecule': float(np.median(nexp)) if nexp else 0., 'expansion_gated_molecules': gated, 'pubchem_median_per_molecule': float(np.median(npc)) if npc else 0., 't2_median_per_molecule': float(np.median(nt2)) if nt2 else 0., 'gpu': gpu is not None, 'ranker_mode': ranker_mode, 'fpnet_use_tf_mlp_mean': bool(a.fpnet_use_tf_mlp_mean), 'csi_logodds_blend': float(a.csi_logodds_blend), 'csi_prior': csi_prior_audit, 'h2e_ens_spec': ranker_mode == 'H2e_ens_spec', 'bio5_11100': bool(bio5_m1_km or bio5_m2_sc or bio5_m3_sc), 'bio5_w': float(a.bio5_w), 'pandas_imported': 'pandas' in sys.modules,
              'input_repairs': len(input_repairs), 'submission_sha256': digest(a.out/'submission.csv'), 'seconds': time.monotonic()-t0,
              'pad57_x7': (PADSTAT if M57 is not None else None), 'pandas_imported': 'pandas' in sys.modules}
    (a.out/'submission_audit.json').write_text(json.dumps(report, indent=2)); log(stage='done', **report)


def t2_products(smi, mass, two_step, ppm=20.):
    """T2 (chapter 88; same definition as harness_t9.t2_products): 1-step mass-gated transforms, plus 2 steps for top sources."""
    import t2_regen as T
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    if T._R is None:
        T._init()
    m = Chem.MolFromSmiles(smi or '')
    if m is None:
        return []
    need = mass-ExactMolWt(m); tol = max(.003, ppm*1e-6*mass); out = []
    one = [T.NAMES[i] for i in np.flatnonzero(np.abs(T.DELTA-need) <= tol)]
    out += T.apply(smi, one)
    if two_step:
        pairs = [(T.NAMES[i], T.NAMES[j]) for i in range(len(T.NAMES)) for j in range(len(T.NAMES)) if abs(T.DELTA[i]+T.DELTA[j]-need) <= tol]
        for s1, n1 in T.apply(smi, sorted({x for x, _ in pairs}), max_sites=2):
            out += T.apply(s1, [y for x, y in pairs if x == n1], max_sites=2)
    return out


def t2_mass(smi):
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    m = Chem.MolFromSmiles(smi)
    return None if m is None else float(ExactMolWt(m))


def final_score(winner, fusion, rank, dmax, emax, pop=None, w_pop=0.):
    """Exactly the scorings evaluated in analyze_v3/analyze_v4 when w_pop == 0; with w_pop the V5 form
    z(base) + w_pop*pop + gate (V4 + w_pop 0.15 == V5, public 0.284)."""
    big = lambda hit, val: 10.*hit*(1.+val)
    tag = winner.split('+')[-1]
    gated = tag == 'V4' or tag.startswith('E') or tag.startswith('D&E')
    def gate(t):
        if t == 'V4':
            return big(dmax >= .7, dmax)
        te = float(t.split('E')[-1])
        return big((dmax >= .7) & (emax >= te), emax) if t.startswith('D&E') else big(emax >= te, emax)
    base = rank if winner.startswith('R') else fusion
    if w_pop and pop is not None:
        z = (base-base.mean())/(base.std()+1e-9)
        return z+w_pop*pop+(gate(tag) if gated else 0.)
    if not gated:
        return base                                  # V4a, R, R+fp, R+repeat, ...
    return (rrf(rank) if winner.startswith('R') else fusion)+gate(tag)


_FPCACHE = {}


def _fp4096(smiles):
    if smiles not in _FPCACHE:
        from rdkit import Chem
        from rdkit.Chem import rdFingerprintGenerator
        g = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
        b = np.zeros(4096, np.float32); mm = Chem.MolFromSmiles(smiles)
        if mm is not None:
            b[list(g.GetFingerprint(mm).GetOnBits())] = 1
        _FPCACHE[smiles] = b
    return _FPCACHE[smiles]


if __name__ == '__main__':
    main()
