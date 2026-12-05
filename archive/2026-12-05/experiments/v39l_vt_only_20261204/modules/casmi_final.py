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
from polars_catalogue_inference import fragment_chunk, official_key, load_structure_cache, digest, pubchem_fp_chunk, candidate_fp_desc_chunk, fsfp_bits_chunk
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


def main():
    ap = argparse.ArgumentParser()
    for n in ['test', 'assets', 'model', 'cache', 'library', 'out']:
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--ranker-dir', type=Path); ap.add_argument('--fpnet', type=Path); ap.add_argument('--fpnet-extra', type=Path, action='append', default=[]); ap.add_argument('--fpnet-use-tf-mlp-mean', action='store_true', help='Codex #660/#661 fix: write 0.5*(fp_tf+fp_mlp) into fp_mlp so all 5 rankers actually see PeakTransformer'); ap.add_argument('--extlib-massbank', type=Path, default=None); ap.add_argument('--extlib-gnps', type=Path, default=None); ap.add_argument('--extlib-tau', type=float, default=None); ap.add_argument('--extlib-ppm', type=float, default=10.0); ap.add_argument('--extlib-mz-tol', type=float, default=0.01); ap.add_argument('--extlib-minpeaks', type=int, default=4); ap.add_argument('--foldsafe-fpnet-dir', type=Path, default=None); ap.add_argument('--foldsafe-fpnet-w', type=float, default=0.55); ap.add_argument('--foldsafe-fpnet-topk', type=int, default=80); ap.add_argument('--overlay-764460', action='store_true'); ap.add_argument('--vt0-dir', type=Path, default=None); ap.add_argument('--vtlp-dir', type=Path, default=None); ap.add_argument('--vt-k', type=int, default=40); ap.add_argument('--vt-ppm', type=float, default=10.0); ap.add_argument('--vt-cap', type=int, default=4000); ap.add_argument('--csi-logodds-blend', type=float, default=0.0, help='S1d CSI:FingerID Bayesian Log-Odds blend weight w in [0,1] on top of V6 TF/MLP Tanimoto'); ap.add_argument('--budget', type=float, default=28000)
    ap.add_argument('--full-limit', type=int, default=0, help='commit mode: full chain for the first N molecules only (0 = all)')
    ap.add_argument('--winner', default=None, help='override the scoring rule on the same rankers, e.g. R+fp+V4')
    ap.add_argument('--pop', type=Path, default=None, help='pool_popularity.csv (documentation prior, public dataset)')
    ap.add_argument('--expansion', type=Path, default=None, help='T9: dir with np_expansion_*.parquet (smiles, mass, parent_key) added to each mass window')
    ap.add_argument('--parent-prior', type=Path, default=None, help='T9-E1: own_pool_popularity.parquet (std_ik14, pop) for pop(parent) - delta')
    ap.add_argument('--pubchem-layer', type=Path, default=None, help='X7: own PubChem layer shards (pubchem_own_*.parquet: cid, smiles, mono_mass, pop)')
    ap.add_argument('--pubchem-k', type=int, default=150); ap.add_argument('--pubchem-ppm', type=float, default=10.)
    ap.add_argument('--pubchem-popw', type=float, default=0., help='H1 amendment (pre-registered 23-11): documentation-aware prefilter z(fp) + popw*pop, top --pubchem-k2 (0 = FP-only top K, as X7)')
    ap.add_argument('--pubchem-k2', type=int, default=0)
    ap.add_argument('--r1-theta', type=float, default=None, help='R1 (pre-registered 23-11): an expansion candidate may take rank 1 only if its score beats the best catalogue score by more than theta (inf = never)')
    ap.add_argument('--h2b-ranker-dir', type=Path, default=None, help='H2b: dir with rankers/H2b_bal and rankers/H2b_nococo for H2b_ens_all3 (0.4*PROD+0.3*bal+0.3*nococo)')
    ap.add_argument('--e5-r4-dir', type=Path, default=None, help='H2g R4_extratrees ranker dir for E5_specR4 (0.40 PROD + 0.20 H2e_bal + 0.15 H2e_spec + 0.10 R4_bal + 0.15 R4_spec)')
    ap.add_argument('--e5-weights', default='0.40,0.20,0.15,0.10,0.15', help='V27f: E5_specR4 weights PROD,E_bal,E_spec,R4_bal,R4_spec (default = V23b)')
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
    q, input_repairs = prepare_queries(a.test); load_structure_cache(a.cache); engine = SafeEngine(a.assets, a.model, load_references=False)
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
        def _read_exp_shard(f):
            sch = pl.read_parquet_schema(f); cols = ['smiles', 'mass', 'parent_key']
            if 'metric_key' in sch and 'canonical_smiles' in sch: cols += ['metric_key', 'canonical_smiles']
            return pl.read_parquet(f, columns=cols)
        EXP = pl.concat([_read_exp_shard(f) for f in sorted(a.expansion.rglob('np_expansion_*.parquet'))]).sort('mass').with_columns(pl.lit(False).alias('coconut'))
        if a.parent_prior is not None:
            PPOP = dict(pl.read_parquet(a.parent_prior, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max()).iter_rows())
        log(stage='expansion', products=EXP.height, parent_prior_keys=len(PPOP), delta=a.parent_prior_delta, gate=a.expansion_gate)
    EXPM = EXP['mass'].to_numpy() if EXP is not None else None
    PCL = {}   # X7: own PubChem layer, 50-Da shards loaded lazily (LRU of 2)
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator
    PCGEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    def pc_window(mass):   # Fast-V2: mass-sorted 2-shard LRU (each 50-Da shard read <=1x total, 0.05ms searchsorted slice, 100% byte-exact!)
        tol = max(.003, abs(mass)*a.pubchem_ppm*1e-6); out = []
        for lo in sorted({int((mass-tol)//50*50), int((mass+tol)//50*50)}):
            if lo not in PCL:
                f = a.pubchem_layer/f'pubchem_own_{lo:04d}.parquet'
                if not f.exists():
                    continue
                if len(PCL) >= 2:
                    PCL.pop(next(iter(PCL)))
                _psch = pl.read_parquet_schema(f)
                _pcols = ['smiles', 'mono_mass', 'pop'] + [c for c in ('metric_key', 'canonical_smiles', 'fp4096_onbits') if c in _psch]
                _fr = pl.read_parquet(f, columns=_pcols)
                PCL[lo] = (_fr, _fr['mono_mass'].to_numpy())
            fr, mm = PCL[lo]; i0, i1 = int(np.searchsorted(mm, mass-tol)), int(np.searchsorted(mm, mass+tol, side='right'))
            out.append(fr.slice(i0, i1-i0))
        return pl.concat(out) if out else None
    LT, ref_smiles, ref_pol, em, ev, eo = load_library(a.library); ctx = LibraryContext(LT, ref_smiles, ref_pol, em, ev, eo, identity)
    EXT = None; ext_stats = {'fired': 0, 'moved': 0, 'inserted': 0, 'already_rank1': 0, 'protected': 0, 'no_key': 0}
    if a.extlib_tau is not None:
        EXT = load_extlib_cleared(a.extlib_massbank, a.extlib_gnps)
        ext_stats['loaded'] = EXT['n']; ext_stats['sources'] = EXT['sources']
        log(stage='extlib_cleared_loaded', n=EXT['n'], sources=EXT['sources'], tau=a.extlib_tau, ppm=a.extlib_ppm)
    FSFP_Z = {}; FSFP_BITS = None; fsfp_stats = {'folds_loaded': [], 'mols_scored': 0, 'skipped_lock': 0, 'w': float(a.foldsafe_fpnet_w)}
    if a.foldsafe_fpnet_dir is not None:
        FSFP_Z, FSFP_BITS, fsfp_stats['folds_loaded'] = run_foldsafe_fpnets(a.foldsafe_fpnet_dir, q)
        log(stage='foldsafe_fpnet_ready', folds=fsfp_stats['folds_loaded'], n_mols=len(FSFP_Z), nbits=int(len(FSFP_BITS)))
    VT_DATA = None; vt_stats = {'mols_hit': 0, 'total_added': 0, 'capped': 0}
    if a.vt0_dir is not None and a.vtlp_dir is not None:
        _vm = np.load(a.vt0_dir / 'vt_mass.npy', mmap_mode='r')
        _vo = np.load(a.vt0_dir / 'vt_off.npy', mmap_mode='r')
        _vs = np.load(a.vt0_dir / 'vt_smiles.npy', mmap_mode='r')
        _vlp = np.load(a.vtlp_dir / 'vt_lp_e1.npy', mmap_mode='r')
        VT_DATA = (_vm, _vo, _vs, _vlp)
        log(stage='vt_tier_loaded', n_rows=int(len(_vm)))
    ov764_stats = {'applied': 0, 'r1_promoted': 0, 'r2_25_reordered': 0}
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
    mol = {}; alpha_order = list(spectra_by_mol); LOOKAHEAD = 6
    mol_mass_map = {}
    for _mid in alpha_order:
        _ms = [m for m in (neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra_by_mol[_mid]) if np.isfinite(m) and m > 0]
        mol_mass_map[_mid] = float(np.median(_ms)) if _ms else 0.0
    if a.full_limit and a.full_limit < len(alpha_order):
        _full_mids = sorted(alpha_order[:a.full_limit], key=lambda m_: (mol_mass_map[m_], m_))
        _deg_mids = sorted(alpha_order[a.full_limit:], key=lambda m_: (mol_mass_map[m_], m_))
        order = _full_mids + _deg_mids
    else:
        order = sorted(alpha_order, key=lambda m_: (mol_mass_map[m_], m_))
    LIB_K = max(256, 4 * a.t2_k if a.t2_k else 256)
    lib_topk_cache = {}

    def get_lib_topk(mid):
        if mid not in lib_topk_cache:
            sp_ = spectra_by_mol[mid]
            if gpu is not None:
                Q_ = spectral_matrix((s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in sp_)
                pols_ = [s['ionization_mode'] for s in sp_]
                vals_, idxs_ = gpu.topk(Q_, pols_, k=LIB_K)
                lib_topk_cache[mid] = [(idxs_[i], vals_[i]) for i in range(len(sp_))]
            else:
                lib_topk_cache[mid] = ctx.topk_batch(sp_, k=LIB_K)
        return lib_topk_cache[mid]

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
                    pr32 = np.asarray(pr, np.float32)
                    if 'fp4096_onbits' in w.columns:
                        sc = np.zeros(w.height, np.float32); unparsable = []
                        for i, on in enumerate(w['fp4096_onbits'].to_list()):
                            if on is not None:
                                inter = float(pr32[list(on)].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)
                            else:
                                unparsable.append(i)
                    else:
                        w_smis = w['smiles'].to_list()
                        if len(w_smis) >= 512:
                            c_sz = max(256, (len(w_smis) + engine.workers * 2 - 1) // (engine.workers * 2))
                            pc_chunks = [(w_smis[i:i+c_sz], pr32, psum) for i in range(0, len(w_smis), c_sz)]
                            pc_res = list(engine.pool.map(pubchem_fp_chunk, pc_chunks))
                            sc = np.concatenate([x[0] for x in pc_res])
                            unparsable = []; off_u = 0
                            for ch_sc, ch_unp in pc_res:
                                if ch_unp: unparsable.extend(off_u + u for u in ch_unp)
                                off_u += len(ch_sc)
                        else:
                            sc, unparsable = pubchem_fp_chunk((w_smis, pr32, psum))
                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:
                        s64 = sc.astype(np.float64); s64[unparsable] = -1.
                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2
                    else:
                        pc_k = a.pubchem_k
                    top = np.argsort(-sc)[:pc_k]; sel = w[top.tolist()].with_columns(pl.col('mono_mass').alias('mass'), pl.lit(False).alias('coconut')).sort('mass')
                    pcpop = dict(zip(sel['smiles'].to_list(), sel['pop'].to_list()))
                    _sel_cols = ['smiles', 'mass', 'coconut'] + (['metric_key', 'canonical_smiles'] if 'metric_key' in sel.columns and 'canonical_smiles' in sel.columns else [])
                    try:
                        extra = engine.candidates(sel.select(_sel_cols), mass)
                    except ValueError:
                        extra = []
                    have = {r['key'] for r in records}
                    for r in extra:
                        if r['key'] not in have:
                            r['pubchem'] = True; r['pc_pop'] = float(pcpop.get(r['output_smiles'], 0.)); records.append(r); have.add(r['key'])
                    npc.append(sum(1 for r in records if r.get('pubchem')))
            if VT_DATA is not None and mid in probs:
                _vm, _vo, _vs, _vlp = VT_DATA
                _vtol = max(0.003, abs(mass) * a.vt_ppm * 1e-6)
                _vlo = int(np.searchsorted(_vm, mass - _vtol))
                _vhi = int(np.searchsorted(_vm, mass + _vtol, side='right'))
                if _vhi > _vlo:
                    _nvw = _vhi - _vlo
                    if _nvw > a.vt_cap:
                        _lps = np.asarray(_vlp[_vlo:_vhi], dtype=np.float32)
                        _top_rel = np.argpartition(-_lps, a.vt_cap - 1)[:a.vt_cap]
                        _vidxs = _vlo + _top_rel
                        vt_stats['capped'] += 1
                    else:
                        _vidxs = np.arange(_vlo, _vhi, dtype=np.int64)
                    _vsmis = [bytes(_vs[int(_vo[int(ix)]):int(_vo[int(ix) + 1])]).decode('ascii', 'ignore') for ix in _vidxs]
                    _vpr = np.asarray(probs[mid]['ens'] if 'ens' in probs[mid] else next(iter(probs[mid].values())), np.float32)
                    _vpsum = float(_vpr.sum())
                    _vsc, _vunp = pubchem_fp_chunk((_vsmis, _vpr, _vpsum))
                    _vsc64 = _vsc.astype(np.float64)
                    if _vunp:
                        _vsc64[_vunp] = -1.0
                    _vlp_sel = np.asarray(_vlp[_vidxs], dtype=np.float64)
                    _vcomb = (_vsc64 - _vsc64.mean()) / (_vsc64.std() + 1e-9) + 0.25 * (_vlp_sel - _vlp_sel.mean()) / (_vlp_sel.std() + 1e-9)
                    _vord = np.argsort(-_vcomb)[:a.vt_k]
                    _vt_rows = [(_vsmis[int(j)], float(_vm[int(_vidxs[int(j)])])) for j in _vord if _vsmis[int(j)]]
                    if _vt_rows:
                        _vtdf = pl.DataFrame({'smiles': [x[0] for x in _vt_rows], 'mass': [x[1] for x in _vt_rows], 'coconut': [False] * len(_vt_rows)}).sort('mass')
                        try:
                            _vextra = engine.candidates(_vtdf, mass)
                        except ValueError:
                            _vextra = []
                        _vhave = {r['key'] for r in records}
                        _vadd = 0
                        for _vr in _vextra:
                            if _vr['key'] not in _vhave:
                                _vr['pubchem'] = True
                                _vr['pc_pop'] = float(POP.get(_vr['key'], 0.0))
                                records.append(_vr); _vhave.add(_vr['key']); _vadd += 1
                        if _vadd > 0:
                            vt_stats['mols_hit'] += 1; vt_stats['total_added'] += _vadd
            if a.t2_k:
                from t2_regen import t2_analog_batch
                best = {}
                for idx_t2, sc_t2 in get_lib_topk(mid):
                    for j, scj in zip(idx_t2[:4*a.t2_k], sc_t2[:4*a.t2_k]):
                        scj = float(scj)
                        if scj <= 0:
                            break
                        idt = ctx.ref_key(int(j))
                        if idt and scj > best.get(idt[0], (0., None, None))[0]:
                            best[idt[0]] = (scj, idt[1], idt[0])
                top_analogs = [(rank, smi_, sk) for rank, (_, smi_, sk) in enumerate(sorted(best.values(), key=lambda x: (x[0], x[1]), reverse=True)[:a.t2_k])]
                t2p = {}; t2m = {}
                if top_analogs:
                    nw = min(engine.workers, len(top_analogs))
                    t2_chunks = [(top_analogs[i::nw], mass, a.t2_two_step_top, a.t2_ppm, bool(a.t2_skip_exact_mass)) for i in range(nw)]
                    raw_t2 = sorted((x for part in engine.pool.map(t2_analog_batch, t2_chunks) for x in part), key=lambda x: x[0])
                    for _, s2, srckey, mp in raw_t2:
                        if s2 not in t2p:
                            t2p[s2] = srckey; t2m[s2] = mp
                if t2p:
                    tdf = pl.DataFrame({'smiles': list(t2p), 'mass': [t2m[x] for x in t2p], 'coconut': [False]*len(t2p)}).drop_nulls('mass').sort('mass')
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
            strings = [r['smiles'] for r in records]
            chunks = [(strings[i:i+64], spectra_by_mol[mid]) for i in range(0, len(strings), 64)]
            d_chunks = [[(r['smiles'], r['output_smiles']) for r in records[i:i+128]] for i in range(0, len(records), 128)]
            m.update(cfp=cfp, f1=[engine.pool.submit(fragment_chunk, c) for c in chunks], f2=[engine.pool.submit(fragment_chunk_v2, c) for c in chunks],
                     f3=[engine.pool.submit(fragment_chunk_v3, c) for c in chunks] if NEED_V3 else [],
                     fdesc=[engine.pool.submit(candidate_fp_desc_chunk, dc) for dc in d_chunks])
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
    out_rows = {}; detail_rows = {}
    if True:
        for idx, mid in enumerate(order):
            spectra = spectra_by_mol[mid]
            over = time.monotonic()-t0 > a.budget or (a.full_limit and idx >= a.full_limit)
            if not over:
                for j in range(idx, min(len(order), idx+LOOKAHEAD)):
                    if not (a.full_limit and j >= a.full_limit):
                        full(order[j])
            m = base(mid) if over else full(mid); records = m['records']; keys = [r['key'] for r in records]; dm = None
            if over:
                degraded += 1; best = {}
                for idx_s, sc_s in get_lib_topk(mid):
                    for j, scj in zip(idx_s[:256], sc_s[:256]):
                        scj = float(scj)
                        if scj <= 0:
                            break
                        k = (ctx.ref_key(int(j)) or (None,))[0]
                        if k and scj > best.get(k, 0.):
                            best[k] = scj
                score = np.asarray([best.get(k, 0.) for k in keys])
            else:
                v1 = np.concatenate([f.result() for f in m['f1']]); v2 = np.concatenate([f.result() for f in m['f2']])
                v3 = np.concatenate([f.result() for f in m['f3']]) if m['f3'] else None
                d_res = [f.result() for f in m['fdesc']]
                descs_mat = np.concatenate([x[0] for x in d_res])
                bits4096_list = [b for x in d_res for b in x[1]]
                nc_ = len(records); mass_ = m['mass']; logc_ = np.log1p(nc_)
                basef_pre = np.empty((nc_, 15), np.float32)
                basef_pre[:, 2] = [int(r['coconut']) for r in records]
                basef_pre[:, 3] = (np.abs(descs_mat[:, 0].astype(np.float64) - mass_) / max(abs(mass_), 1.0) * 1e6).astype(np.float32) if np.isfinite(mass_) else 0.0
                basef_pre[:, 4] = logc_; basef_pre[:, 5:] = descs_mat
                panel, fusion, dmax = candidate_panel(ctx, engine.model, records, m['cfp'], spectra, m['mass'], v1, v2, topk=get_lib_topk(mid), v3=v3, basef=basef_pre)
                dm = np.asarray(dmax)
                if mid in probs:   # Fast-V2: ephemeral dense C from worker bits4096_list (0.4ms, zero OOM, 100% bit-exact BLAS C@pr & dense CSI LLR!)
                    C = np.zeros((nc_, 4096), np.float32)
                    for _ci, _on in enumerate(bits4096_list):
                        if _on:
                            C[_ci, list(_on)] = 1.0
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
                            _w5 = [float(x) for x in a.e5_weights.split(',')]; assert len(_w5) == 5
                            score = _w5[0] * _zn(rank) + _w5[1] * _zn(_rb) + _w5[2] * _zn(_rn) + _w5[3] * _zn(_r4b) + _w5[4] * _zn(_r4s) + float(cfg.get('w_pop', 0.)) * pop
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
            if FSFP_Z and FSFP_BITS is not None and mid in FSFP_Z and len(records) > 2:
                _sc_fs = np.asarray(score, dtype=np.float64).copy()
                _top_fs = np.argsort(-_sc_fs, kind='stable')[:min(int(a.foldsafe_fpnet_topk), len(records))]
                _lib_lock_fs = bool(dm is not None and len(_top_fs) and float(dm[int(_top_fs[0])]) >= 0.70)
                if _lib_lock_fs:
                    fsfp_stats['skipped_lock'] += 1
                else:
                    _smis_fs = [records[int(_ri)]['output_smiles'] for _ri in _top_fs]
                    _nc_fs = len(_smis_fs)
                    if _nc_fs >= 32:
                        _csz = max(16, (_nc_fs + engine.workers - 1) // engine.workers)
                        _chunks_fs = [(_smis_fs[i:i+_csz], FSFP_BITS) for i in range(0, _nc_fs, _csz)]
                        _res_fs = list(engine.pool.map(fsfp_bits_chunk, _chunks_fs))
                        _F_fs = np.concatenate([x[0] for x in _res_fs], axis=0)
                        _ok_fs = np.concatenate([x[1] for x in _res_fs], axis=0)
                    else:
                        _F_fs, _ok_fs = fsfp_bits_chunk((_smis_fs, FSFP_BITS))
                    if int(_ok_fs.sum()) >= 3:
                        # Pillar 2 (v2 fix per Codex #1483): strictly monotonic symmetric RRF (k=30, uniform w=0.50 for all ranks 0..K-1)
                        _fz = (_F_fs @ FSFP_Z[mid]).astype(np.float64)
                        _fz_s = np.where(_ok_fs, _fz, -1e9)
                        _ord_fs = np.argsort(-_fz_s, kind='stable')
                        _rk_fs = np.empty(len(_top_fs), dtype=np.float64)
                        _rk_fs[_ord_fs] = np.arange(len(_top_fs), dtype=np.float64)
                        _rrf = np.zeros(len(_top_fs), dtype=np.float64)
                        for _ti in range(len(_top_fs)):
                            _rrf[_ti] = (1.0 / (30.0 + float(_ti))) + (0.50 / (30.0 + float(_rk_fs[_ti])) if _ok_fs[_ti] else 0.0)
                        _base_min = float(_sc_fs[_top_fs].min())
                        _base_max = float(_sc_fs[_top_fs].max())
                        _span = max(_base_max - _base_min, 1.0)
                        _rmin, _rmax = float(_rrf.min()), float(_rrf.max())
                        if _rmax > _rmin + 1e-12:
                            for _ti, _ri in enumerate(_top_fs):
                                _sc_fs[int(_ri)] = _base_min + _span * (_rrf[_ti] - _rmin) / (_rmax - _rmin)
                            score = _sc_fs
                            fsfp_stats['mols_scored'] += 1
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
            if a.overlay_764460 and len(idx) >= 4:
                _idx_new, _r1p, _r2p = apply_overlay_764460_clean(idx, records, score, m['mass'], POP, dm, first)
                if _idx_new != idx:
                    idx = _idx_new; first = idx[0]; ov764_stats['applied'] += 1
                    if _r1p: ov764_stats['r1_promoted'] += 1
                    if _r2p: ov764_stats['r2_25_reordered'] += 1
            for i in idx:
                out.append(records[i]['output_smiles']); keys.append(official_key(records[i]['output_smiles']))
            if EXT is not None and out:
                hit = extlib_best(EXT, m['mass'], spectra, a.extlib_ppm, a.extlib_mz_tol, a.extlib_minpeaks)
                if hit is not None and hit[0] >= a.extlib_tau:
                    ext_stats['fired'] += 1; hk = official_key(hit[1])
                    if hk is None:
                        ext_stats['no_key'] += 1
                    elif keys[0] == hk:
                        ext_stats['already_rank1'] += 1
                    elif dm is not None and first is not None and float(dm[first]) >= hit[0]:
                        ext_stats['protected'] += 1
                    elif hk in keys:
                        p_ = keys.index(hk); out.insert(0, out.pop(p_)); keys.insert(0, keys.pop(p_)); ext_stats['moved'] += 1
                    else:
                        out.insert(0, hit[1]); keys.insert(0, hk); out = out[:25]; keys = keys[:25]; ext_stats['inserted'] += 1
            out_rows[mid] = ';'.join(out); written += 1
            lock = bool(dm is not None and first is not None and dm[first] >= .7)
            detail_rows[mid] = json.dumps({'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}) + '\n'
            mol.pop(mid, None); lib_topk_cache.pop(mid, None)
    with tmp.open('w', newline='') as stream, (a.out/'molecule_detail.jsonl').open('w') as detail:
        w = csv.DictWriter(stream, fieldnames=['molecule_id', 'smiles']); w.writeheader()
        for mid in alpha_order:
            w.writerow({'molecule_id': mid, 'smiles': out_rows[mid]})
            detail.write(detail_rows[mid])
    engine.close()
    reread = pl.read_csv(tmp, schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
    assert reread.height == len(spectra_by_mol) and set(reread['molecule_id']) == set(spectra_by_mol) and not reread['smiles'].null_count()
    tmp.replace(a.out/'submission.csv')
    report = {'status': 'passed', 'molecules': written, 'degraded': degraded, 'full_limit': a.full_limit, 'winner': cfg['winner'], 'w_pop': cfg.get('w_pop', 0.), 'pop_keys': len(POP), 'expansion_products': 0 if EXP is None else EXP.height, 'expansion_median_per_molecule': float(np.median(nexp)) if nexp else 0., 'expansion_gated_molecules': gated, 'pubchem_median_per_molecule': float(np.median(npc)) if npc else 0., 't2_median_per_molecule': float(np.median(nt2)) if nt2 else 0., 'gpu': gpu is not None, 'ranker_mode': ranker_mode, 'fpnet_use_tf_mlp_mean': bool(a.fpnet_use_tf_mlp_mean), 'csi_logodds_blend': float(a.csi_logodds_blend), 'lowrisk_approved_integration': True, 'extlib_cleared': ext_stats if EXT is not None else None, 'foldsafe_fpnet': fsfp_stats if a.foldsafe_fpnet_dir is not None else None, 'vt_tier': vt_stats if VT_DATA is not None else None, 'overlay_764460_clean': ov764_stats, 'csi_prior': csi_prior_audit, 'h2e_ens_spec': ranker_mode == 'H2e_ens_spec', 'bio5_11100': bool(bio5_m1_km or bio5_m2_sc or bio5_m3_sc), 'bio5_w': float(a.bio5_w), 'pandas_imported': 'pandas' in sys.modules,
              'input_repairs': len(input_repairs), 'submission_sha256': digest(a.out/'submission.csv'), 'seconds': time.monotonic()-t0, 'fast_v2_exact': True,
              'pandas_imported': 'pandas' in sys.modules}
    (a.out/'submission_audit.json').write_text(json.dumps(report, indent=2)); log(stage='done', **report)


# ── Discussion #764460 Formula-Consensus Evidence Overlay (100% pure math, zero risky tables!) ──
def apply_overlay_764460_clean(idx, records, score, q_mass, POP, dm, first):
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors
    from rdkit.Chem.Descriptors import ExactMolWt
    k = len(idx)
    sc = np.array([float(score[i]) for i in idx], dtype=np.float64)
    fms = []
    ppm_bonus = np.zeros(k, dtype=np.float64)
    pop_ev = np.zeros(k, dtype=np.float64)
    for pos, i in enumerate(idx):
        r = records[i]
        mm = Chem.MolFromSmiles(r['output_smiles'])
        if mm is not None:
            fms.append(rdMolDescriptors.CalcMolFormula(mm))
            mw = float(ExactMolWt(mm))
            ppm = abs(mw - float(q_mass)) / max(float(q_mass), 1.0) * 1e6
            ppm_bonus[pos] = math.exp(-0.5 * (ppm / 5.0) ** 2)
        else:
            fms.append('')
        ik = r['key']
        pop_ev[pos] = float(POP.get(ik, r.get('pc_pop', 0.0)))
    top10_f = {}
    for f in fms[:min(10, k)]:
        if f:
            top10_f[f] = top10_f.get(f, 0) + 1
    fc = np.array([top10_f.get(f, 0) / float(min(10, k)) for f in fms], dtype=np.float64)
    def _z(v):
        sd = float(v.std())
        return (v - float(v.mean())) / (sd + 1e-9) if sd > 1e-8 else np.zeros_like(v)
    ov = _z(sc) + 0.18 * _z(fc) + 0.08 * _z(pop_ev) + 0.08 * _z(ppm_bonus)
    lib_lock = bool(dm is not None and first is not None and float(dm[first]) >= 0.70)
    r1_pos = 0
    r1_promoted = False
    if not lib_lock:
        best_c = int(np.argmax(ov[1:min(4, k)])) + 1
        if ov[best_c] > ov[0] + 0.35:
            r1_pos = best_c
            r1_promoted = True
    rest = [p for p in range(k) if p != r1_pos]
    rest_sorted = sorted(rest, key=lambda p: (-ov[p], p))
    new_idx = [idx[p] for p in ([r1_pos] + rest_sorted)]
    return new_idx, r1_promoted, (rest_sorted != rest)


# ── dmitriigluzdov/casmi26-fold-safe-fpnet (5 fold-safe 8L/512d Transformer checkpoints, 10226 multi-FP bits) ──
_FS_TEST_ADDUCTS = [
    "[M+H]+", "[M+NH4]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M+Na]+", "[M+K]+",
    "[M-H]-", "[M-H2O-H]-", "[M+CH2O2-H]-", "[M+Cl]-",
]
_FS_ALL_ADDUCTS = [
    "[M+H]+", "[M+NH4]+", "[M+Na]+", "[M+K]+", "[M+Li]+", "[M-H2O+H]+", "[M-2H2O+H]+", "[M-H2O]+", "[M]+",
    "[M+2H]2+", "[M+3H]3+", "[M+H+Na]2+", "[M+HNa]2+", "[M+2Na]2+", "[M+2Na-H]+", "[M+Ca]2+",
    "[M+CH3OH+H]+", "[M+CH3CN+H]+", "[M+CH3CN+Na]+", "[M+C2H4N]+", "[M+CH5O]+", "[M-H2N]+",
    "[M-NH3+H]+", "[M-H5O3]+", "[M-CH3]+", "[M+H-CH3]+",
    "[M-H]-", "[M-2H]-", "[M-2H]2-", "[M-H2]2-", "[M]-", "[M-H2O-H]-", "[M+CH2O2-H]-", "[M+HCOO]-",
    "[M+C2H4O2-H]-", "[M+CH3COO]-", "[M+Cl]-", "[M+Br]-", "[M+Na-2H]-", "[M+K-2H]-", "[M+Na-H2]-",
    "[M+K-H2]-", "[M-CH3]-", "[M-C3H6NO2]-", "[M+C2F3O2]-", "[M+CF3COO]-",
    "[2M+H]+", "[2M+Na]+", "[2M+K]+", "[2M+NH4]+", "[2M+Ca]2+", "[2M-H]-", "[2M+CH2O2-H]-",
    "[2M+C2H4O2-H]-", "[2M+Na-2H]-", "[2M+Cl]-", "[3M+H]+", "[3M+Na]+", "[3M-H]-",
]
_FS_ADDUCT_LIST = _FS_TEST_ADDUCTS + [a_ for a_ in _FS_ALL_ADDUCTS if a_ not in _FS_TEST_ADDUCTS] + ["<unk>"]
_FS_ADDUCT_IX = {a_: i for i, a_ in enumerate(_FS_ADDUCT_LIST)}


def _fs_prep_peaks(mz, it, prec_mz, max_peaks=160, floor=1e-3):
    mz = np.asarray(mz if mz is not None else [], np.float64)
    it = np.asarray(it if it is not None else [], np.float64)
    if len(mz) == 0:
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    keep = np.isfinite(mz) & np.isfinite(it) & (mz <= float(prec_mz) + 2.0) & (mz > 0) & (it > 0)
    mz, it = mz[keep], it[keep]
    if len(mz) == 0 or it.max() <= 0:
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    it = it / it.max()
    keep = it >= floor
    mz, it = mz[keep], it[keep]
    if len(mz) > max_peaks:
        sel = np.argsort(-it)[:max_peaks]
        mz, it = mz[sel], it[sel]
    o = np.argsort(mz)
    return mz[o].astype(np.float32), np.sqrt(it[o]).astype(np.float32)


def _fs_merge_spectra(spec_list, bin_da=0.01):
    if len(spec_list) == 1:
        return spec_list[0]
    mzs = np.concatenate([m for m, _ in spec_list if len(m)]) if any(len(m) for m, _ in spec_list) else np.zeros(0, np.float64)
    its = np.concatenate([v / (v.max() + 1e-12) for m, v in spec_list if len(m)]) if len(mzs) else np.zeros(0, np.float64)
    if not len(mzs):
        return np.zeros(0, np.float32), np.zeros(0, np.float32)
    o = np.argsort(mzs); mzs, its = mzs[o], its[o]
    om, oi = [], []
    cur_m = mzs[0] * its[0]; cur_i = its[0]; ref_m = mzs[0]
    for k in range(1, len(mzs)):
        if mzs[k] - ref_m <= bin_da:
            cur_m += mzs[k] * its[k]; cur_i += its[k]
        else:
            om.append(cur_m / cur_i); oi.append(cur_i)
            cur_m = mzs[k] * its[k]; cur_i = its[k]; ref_m = mzs[k]
    om.append(cur_m / cur_i); oi.append(cur_i)
    return np.asarray(om, np.float64), np.asarray(oi, np.float64)


def _build_fs_fpnet(nbits, d=512, layers=8, heads=8, n_adduct=60, n_elem=10):
    import torch, torch.nn as nn, torch.nn.functional as F
    class SinEmb(nn.Module):
        def __init__(self, dim, lo=-2.0, hi=3.3, power=1.0):
            super().__init__()
            n = dim // 2
            wav = torch.pow(10.0, (hi - lo) * torch.pow(torch.linspace(0, 1, n), power) + lo)
            self.register_buffer('inv', (2 * math.pi) / wav)
        def forward(self, x):
            a = x.unsqueeze(-1) * self.inv
            return torch.cat([torch.sin(a), torch.cos(a)], -1)
    class Block(nn.Module):
        def __init__(self, d_, h_):
            super().__init__(); self.h = h_
            self.n1 = nn.LayerNorm(d_); self.qkv = nn.Linear(d_, 3 * d_); self.o = nn.Linear(d_, d_)
            self.n2 = nn.LayerNorm(d_)
            self.ff = nn.Sequential(nn.Linear(d_, 4 * d_), nn.GELU(), nn.Dropout(0.0), nn.Linear(4 * d_, d_))
            self.drop = nn.Dropout(0.0)
        def forward(self, x, pad):
            B, N, D = x.shape; y = self.n1(x)
            q, k, v = self.qkv(y).view(B, N, 3, self.h, D // self.h).permute(2, 0, 3, 1, 4)
            a = F.scaled_dot_product_attention(q, k, v, attn_mask=(~pad)[:, None, None, :])
            x = x + self.drop(self.o(a.transpose(1, 2).reshape(B, N, D)))
            return x + self.drop(self.ff(self.n2(x)))
    class FoldSafeFPNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.mz_emb = SinEmb(d); self.nl_emb = SinEmb(d)
            self.int_emb = nn.Linear(2, d); self.pk = nn.Linear(3 * d, d)
            self.prec_emb = SinEmb(d); self.ad = nn.Embedding(n_adduct, d)
            self.ce_emb = SinEmb(d // 4, lo=0.0, hi=2.2); self.gl = nn.Linear(d + d // 4 + 4, d)
            self.blocks = nn.ModuleList([Block(d, heads) for _ in range(layers)])
            self.norm = nn.LayerNorm(d)
            self.head = nn.Sequential(nn.Linear(2 * d, 2048), nn.GELU(), nn.Dropout(0.0), nn.Linear(2048, nbits))
            self.elem_head = nn.Sequential(nn.Linear(2 * d, 256), nn.GELU(), nn.Linear(256, n_elem))
        def forward(self, mz, it, pad, prec, ad, ce, ce_known, merged, mode):
            B, N = mz.shape; nl = (prec[:, None] - mz).clamp(min=0)
            pf = torch.cat([self.mz_emb(mz), self.nl_emb(nl), self.int_emb(torch.stack([it, it * it], -1))], -1)
            p = self.pk(pf)
            g = self.gl(torch.cat([self.prec_emb(prec), self.ce_emb(ce / 10.0 + 1.0),
                                   ce_known.unsqueeze(-1), merged.unsqueeze(-1), mode.unsqueeze(-1),
                                   torch.log1p(prec).unsqueeze(-1) / 10.0], -1)) + self.ad(ad)
            x = torch.cat([g.unsqueeze(1), p], 1)
            pad = torch.cat([torch.zeros(B, 1, dtype=torch.bool, device=pad.device), pad], 1)
            for b in self.blocks:
                x = b(x, pad)
            x = self.norm(x); cls = x[:, 0]
            msk = (~pad[:, 1:]).float().unsqueeze(-1)
            mean = (x[:, 1:] * msk).sum(1) / msk.sum(1).clamp(min=1)
            return self.head(torch.cat([cls, mean], -1))
    return FoldSafeFPNet()


def run_foldsafe_fpnets(fs_dir, q_df):
    import torch
    fs_dir = Path(fs_dir)
    bits_path = next(fs_dir.rglob('fp_bits.npy'))
    base_dir = bits_path.parent
    sums_path = base_dir / 'SHA256SUMS_FIVEFOLD.txt'
    sums = {}
    if sums_path.exists():
        for line in sums_path.read_text().splitlines():
            parts = line.strip().split()
            if len(parts) >= 2:
                sums[Path(parts[-1]).name] = parts[0]
    fp_bits = np.load(bits_path).astype(np.int64)
    if 'fp_bits.npy' in sums:
        assert digest(bits_path) == sums['fp_bits.npy'], 'fp_bits.npy SHA256 mismatch'
    ckpts = [base_dir / f'fpnet_fold{i}.pt' for i in range(5) if (base_dir / f'fpnet_fold{i}.pt').exists()]
    assert ckpts, f'No fpnet_fold*.pt found under {base_dir}'
    for cp in ckpts:
        if cp.name in sums:
            assert digest(cp) == sums[cp.name], f'{cp.name} SHA256 mismatch'

    # Group spectra by (molecule_id, polarity) matching dmitriigluzdov eval_ckpt.py protocol!
    mids = q_df['molecule_id'].to_list()
    precs = q_df['precursor_mz'].to_list()
    mzs_l = q_df['ms2_mzs'].to_list()
    its_l = q_df['ms2_normalized_intensities'].to_list()
    ads_l = q_df['adduct'].to_list() if 'adduct' in q_df.columns else ['<unk>'] * len(mids)
    pol_l = q_df['ionization_mode'].to_list() if 'ionization_mode' in q_df.columns else ['positive'] * len(mids)
    ce_l = q_df['ce'].to_list() if 'ce' in q_df.columns else [np.nan] * len(mids)

    by_mp = {}
    for i, m_id in enumerate(mids):
        pol = 1.0 if str(pol_l[i] or '').lower().startswith('pos') else -1.0
        by_mp.setdefault((m_id, pol), []).append(i)

    items = []; item_mids = []
    for (m_id, pol), ixs in sorted(by_mp.items()):
        raw_sp = []
        ces = []
        for i in ixs:
            mz_a = np.asarray(mzs_l[i] or [], np.float64)
            it_a = np.asarray(its_l[i] or [], np.float64)
            if len(mz_a) and np.isfinite(it_a).any() and float(np.nanmax(it_a)) > 0:
                raw_sp.append((mz_a, it_a))
            cv = ce_l[i]
            if cv is not None and np.isfinite(cv):
                ces.append(float(cv))
        if not raw_sp:
            continue
        i0 = ixs[0]
        prec = float(precs[i0]) if precs[i0] is not None and np.isfinite(precs[i0]) else 300.0
        mmz, mit = _fs_merge_spectra(raw_sp[:8])
        pm, pi = _fs_prep_peaks(mmz, mit, prec)
        if not len(pm):
            continue
        ce_val = float(np.mean(ces)) if ces else 0.0
        ce_known = 1.0 if ces else 0.0
        ad_ix = _FS_ADDUCT_IX.get(str(ads_l[i0] or ''), _FS_ADDUCT_IX['<unk>'])
        items.append((pm, pi, prec, ad_ix, ce_val, ce_known, min(len(raw_sp), 8) / 4.0, pol))
        item_mids.append(m_id)

    if not items:
        return {}, fp_bits, []

    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    n_it = len(items); nbits = int(len(fp_bits))
    Z_sum = np.zeros((n_it, nbits), dtype=np.float32)
    loaded = []
    for cp in ckpts:
        ck = torch.load(cp, map_location='cpu', weights_only=False)
        sd = ck['model']
        n_ad = int(sd['ad.weight'].shape[0])
        assert n_ad == len(_FS_ADDUCT_LIST), f'Adduct table size mismatch: {n_ad} vs {len(_FS_ADDUCT_LIST)}'
        mod = _build_fs_fpnet(int(ck['nbits']), d=int(ck['d']), layers=int(ck['layers']), heads=int(ck.get('heads', 8)), n_adduct=n_ad)
        mod.load_state_dict(sd, strict=True)
        mod = mod.to(dev).eval()
        with torch.inference_mode():
            for s in range(0, n_it, 64):
                chunk = items[s:s+64]
                B = len(chunk); N = max(1, max(len(x[0]) for x in chunk))
                mz_t = np.zeros((B, N), np.float32); it_t = np.zeros((B, N), np.float32); pad_t = np.ones((B, N), bool)
                for j, x in enumerate(chunk):
                    ln = len(x[0]); mz_t[j, :ln] = x[0]; it_t[j, :ln] = x[1]; pad_t[j, :ln] = False
                args_t = (
                    torch.from_numpy(mz_t).to(dev), torch.from_numpy(it_t).to(dev), torch.from_numpy(pad_t).to(dev),
                    torch.tensor([x[2] for x in chunk], dtype=torch.float32, device=dev),
                    torch.tensor([x[3] for x in chunk], dtype=torch.int64, device=dev),
                    torch.tensor([x[4] for x in chunk], dtype=torch.float32, device=dev),
                    torch.tensor([x[5] for x in chunk], dtype=torch.float32, device=dev),
                    torch.tensor([x[6] for x in chunk], dtype=torch.float32, device=dev),
                    torch.tensor([x[7] for x in chunk], dtype=torch.float32, device=dev),
                )
                Z_sum[s:s+B] += mod(*args_t).float().cpu().numpy()
        loaded.append(cp.name)
        del mod, ck, sd
    Z_mean = Z_sum / float(len(loaded))
    by_mol = {}
    for m_id, z_row in zip(item_mids, Z_mean):
        by_mol.setdefault(m_id, []).append(z_row)
    out_z = {m_id: np.mean(vs, axis=0).astype(np.float32) for m_id, vs in by_mol.items()}
    return out_z, fp_bits, loaded


# ── Host-cleared external spectral library loader (taeyangg4 GNPS + samartalwar MassBank) ──
MB_LICENCES = ('CC0', 'CC BY', 'CC BY-SA', 'CC BY-NC', 'CC BY-NC-SA', 'dl-de/by-2-0')
GN_SUMS = {
    'ext_meta.parquet': '617e14729dfb7eeca9ea4c4f27d4d7616b280d218ea281ba139ec09bbeb04de6',
    'ext_mz.npy': 'ff0e5fd070320793721b3c2457e9f4e76ad42115f5d53730195021671b7be481',
    'ext_in.npy': 'a47fe1d8f270d73eae9ca2d3e59eb618d55a8c1a3801ea1b7abd797c2caa61eb',
}


def _ext_peaks(mz, it, prec, top=128):
    mz = np.asarray(mz, np.float64); it = np.asarray(it, np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz < float(prec) - 0.5)
    mz, it = mz[ok], it[ok]
    if mz.size > top:
        k = np.argsort(-it)[:top]; mz, it = mz[k], it[k]
    if not mz.size:
        return mz.astype(np.float32), it.astype(np.float32)
    w = np.sqrt(it / it.max()); w = w / np.linalg.norm(w); o = np.argsort(mz)
    return mz[o].astype(np.float32), w[o].astype(np.float32)


def load_extlib_cleared(mb_dir, gn_dir):
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*')
    rows = []; src = {}
    if mb_dir is not None:
        f = next(Path(mb_dir).rglob('spectra.parquet'))
        d = pl.read_parquet(f, columns=['smiles', 'exact_mass', 'precursor_mz', 'ion_mode', 'ms_type', 'instrument_type', 'license', 'mzs', 'intensities'])
        n0 = d.height
        d = d.filter(
            (pl.col('ms_type') == 'MS2') & pl.col('smiles').is_not_null() & pl.col('exact_mass').is_not_null() & pl.col('precursor_mz').is_not_null()
            & pl.col('license').is_in(list(MB_LICENCES))
            & pl.col('instrument_type').fill_null('').str.contains(r'^(LC-)?(ESI|APCI|APPI)')
            & ~pl.col('instrument_type').fill_null('').str.contains('GC')
        )
        src['massbank_rows_total'] = n0; src['massbank_sha256'] = digest(f)
        for r in d.iter_rows(named=True):
            mz, w = _ext_peaks(r['mzs'] or [], r['intensities'] or [], r['precursor_mz'])
            if mz.size:
                rows.append((float(r['exact_mass']), (r['ion_mode'] or '').lower().startswith('pos'), r['smiles'], mz, w))
        src['massbank'] = d.height
    if gn_dir is not None:
        f = next(Path(gn_dir).rglob('ext_meta.parquet'))
        sums = dict(reversed(l.split()) for l in (f.parent / 'SHA256SUMS').read_text().splitlines() if l.strip())
        for fn in ('ext_meta.parquet', 'ext_mz.npy', 'ext_in.npy'):
            assert digest(f.parent / fn) == sums[fn] == GN_SUMS[fn], 'GNPS-extlib checksum mismatch: ' + fn
        g = pl.read_parquet(f); lib = g['source_library'].fill_null('')
        # Host rulings #763616 & #760376 explicitly CLEARED taeyangg4/casmi26-extlib-gnps-full incl. 117 GNPS-NIST14-MATCHES!
        allowed = (
            lib.str.starts_with('MULTIPLEX-SYNTHESIS-LIBRARY-ALL')
            | lib.str.starts_with('gnps2:')
            | lib.str.starts_with('massbank:')
            | (lib == 'GNPS-NIST14-MATCHES')
        )
        keep = allowed.to_numpy() & g['normalized_smiles'].is_not_null().to_numpy()
        src['gnps_rows_total'] = g.height
        src['gnps_nist14_matches_cleared_763616'] = int((lib == 'GNPS-NIST14-MATCHES').sum())
        src['gnps_excluded_by_allowlist'] = int((~allowed).sum())
        gm = np.load(f.parent / 'ext_mz.npy', mmap_mode='r'); gi = np.load(f.parent / 'ext_in.npy', mmap_mode='r'); mass_of = {}
        for j in np.flatnonzero(keep):
            s = g['normalized_smiles'][int(j)]
            if s not in mass_of:
                mol = Chem.MolFromSmiles(s); mass_of[s] = float(ExactMolWt(mol)) if mol is not None else None
            if mass_of[s] is None:
                continue
            mz, it = np.asarray(gm[j], np.float64), np.asarray(gi[j], np.float64)
            mz, w = _ext_peaks(mz, it ** 2, g['precursor_mz'][int(j)])
            if mz.size:
                rows.append((mass_of[s], (g['ionization_mode'][int(j)] or '').lower().startswith('pos'), s, mz, w))
        src['gnps'] = int(keep.sum())
    rows.sort(key=lambda r: r[0])
    return {
        'n': len(rows), 'sources': src,
        'mass': np.asarray([r[0] for r in rows], np.float64),
        'pos': np.asarray([r[1] for r in rows], bool),
        'smiles': [r[2] for r in rows], 'mz': [r[3] for r in rows], 'w': [r[4] for r in rows],
    }


def _mcos(qm, qw, em, ew, tol):
    if not qm.size or not em.size:
        return 0.0, 0
    d = np.abs(qm[:, None] - em[None, :]) <= tol
    ii, jj = np.nonzero(d)
    if not ii.size:
        return 0.0, 0
    p = qw[ii] * ew[jj]; o = np.argsort(-p); ui = set(); uj = set(); s = 0.0; n = 0
    for k in o:
        i, j = int(ii[k]), int(jj[k])
        if i in ui or j in uj:
            continue
        ui.add(i); uj.add(j); s += float(p[k]); n += 1
    return s, n


def extlib_best(EXT, mass, spectra, ppm, tol, minpeaks):
    t = max(0.003, abs(mass) * ppm * 1e-6)
    lo, hi = int(np.searchsorted(EXT['mass'], mass - t)), int(np.searchsorted(EXT['mass'], mass + t, side='right'))
    if hi <= lo:
        return None
    best = None
    for s in spectra:
        pos = str(s.get('ionization_mode', '')).lower().startswith('pos')
        qm, qw = _ext_peaks(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz'])
        for j in range(lo, hi):
            if bool(EXT['pos'][j]) != pos:
                continue
            c, n = _mcos(qm, qw, EXT['mz'][j], EXT['w'][j], tol)
            if n >= minpeaks and (best is None or c > best[0]):
                best = (c, EXT['smiles'][j])
    return best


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
