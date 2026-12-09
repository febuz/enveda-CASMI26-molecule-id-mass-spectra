"""CASMI26 final inference driver: blocks 0-10 of docs/monografie_20261119/hoofdstukken/45_finale_notebook_architectuur.md.

Config-driven: final_config.json (written by the v3 analysis) names the winning scoring
  {"winner": "V4" | "E0.7" | "D&E0.7" | "R" | "R+fp" | "R+fp+V4" | ..., "features": [...], "gate": {"kind": "dmax"|"emax"|"both", "tau": .7, "te": .7}}
so the driver needs no code change after selection. Same feature code as the harness (query_features.candidate_panel).
Offline, Polars/Arrow, no pandas. Library raw scores on CUDA when available (fp32 sparse CSR), else CPU.
"""
from pathlib import Path
import argparse, csv, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from numeric_contract import neutral_mass, identity, fp, rrf, spectral_matrix
from fragment_contract_v2 import fragment_chunk_v2
from fragment_contract_v3 import fragment_chunk_v3
NEED_V3 = False
POP = {}
from polars_catalogue_inference import fragment_chunk, official_key, load_structure_cache, digest
from competition_safe_inference import SafeEngine, prepare_queries, attach_instrument_metadata, estimate_neutral_mass
from query_features import LibraryContext, candidate_panel


def load_library(libdir):
    """Prebuilt multi library asset: LT.npz (CSR, transposed), refs.parquet (smiles, pol), entropy.npz (m, v, off)."""
    from scipy import sparse
    LT = sparse.load_npz(libdir/'LT.npz').tocsr(); refs = pl.read_parquet(libdir/'refs.parquet')
    e = np.load(libdir/'entropy.npz')
    return LT, refs['normalized_smiles'].to_list(), refs['ionization_mode'].to_numpy(), e['m'], e['v'], e['off']


def fp_probabilities(fpnet_dir, spectra_by_mol):
    import torch
    from fpnet_train import MLP, PeakTransformer, SpecCNN, peaks_of, NPEAK
    cfg = json.loads((fpnet_dir/'fpnet_config.json').read_text()); ad = {x: i for i, x in enumerate(cfg['adducts'])}; models = []
    for name, cls in (('mlp', MLP), ('tf', PeakTransformer), ('cnn', SpecCNN)):
        if (fpnet_dir/f'fpnet_{name}.pt').exists():
            m = cls(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {})); m.load_state_dict(torch.load(fpnet_dir/f'fpnet_{name}.pt', map_location='cpu', weights_only=True)); models.append((name, m.eval()))
    out = {}
    with torch.inference_mode():
        for mid, spectra in spectra_by_mol.items():
            M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32); X = np.zeros((len(spectra), cfg['meta_dim']), np.float32)
            for i, s in enumerate(spectra):
                pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv
                ce = s.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
                P[i] = s['precursor_mz']; X[i, :4] = [P[i]/1000., 1. if s['ionization_mode'] == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
                X[i, 4+ad.get(s['adduct'], len(cfg['adducts']))] = 1.
            keep = V.max(1) > 0
            if keep.any() and models:
                t = [torch.from_numpy(x[keep]) for x in (M, V, X, P)]
                per = {name: torch.sigmoid(m(*t)).mean(0).numpy() for name, m in models}
                if 'mlp' in per and 'tf' in per:
                    per['ens'] = (per['mlp']+per['tf'])/2
                out[mid] = per
    return out


def main():
    ap = argparse.ArgumentParser()
    for n in ['test', 'assets', 'model', 'cache', 'library', 'out']:
        ap.add_argument('--'+n, type=Path, required=True)
    ap.add_argument('--ranker-dir', type=Path); ap.add_argument('--fpnet', type=Path); ap.add_argument('--budget', type=float, default=28000)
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
    ap.add_argument('--t2-k', type=int, default=0, help='T2 (pre-registered 23-11, T2u): query-conditioned bidirectional derivatization from the top-k library analogs (0 = off)')
    ap.add_argument('--t2-two-step-top', type=int, default=20); ap.add_argument('--t2-ppm', type=float, default=20.)
    ap.add_argument('--formula-reorder', action='store_true', help='T4 (pre-registered 23-11): slot-preserving reorder inside same-mass blocks of ranks 2-25 by 1/(3+r)+0.5/(3+r_fp)')
    ap.add_argument('--instrument-mass-anchor', action='store_true', help='Use instrument-precision-weighted precursor mass; widen to +/-0.5 Da only when all usable acquisitions are low-resolution')
    ap.add_argument('--parent-prior-delta', type=float, default=1.0); ap.add_argument('--expansion-gate', type=float, default=None,
                    help='T9-E1c: rank expansion candidates only if the catalogue max dmax is below this value')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    cfg = json.loads((a.ranker_dir/'final_config.json').read_text()) if a.ranker_dir else {'winner': 'V4', 'gate': {'kind': 'dmax', 'tau': .7}}
    if getattr(a, 'winner', None):   # scoring-rule override on the same frozen rankers (e.g. the pre-registered runner-up R+fp+V4)
        assert a.winner.startswith(cfg['winner']), (a.winner, cfg['winner']); cfg['winner'] = a.winner
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    # block 1-2
    q, input_repairs = prepare_queries(a.test)
    if a.instrument_mass_anchor: q = attach_instrument_metadata(a.test, q)
    load_structure_cache(a.cache); engine = SafeEngine(a.assets, a.model)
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
    def pc_window(mass, ppm=None):
        ppm = a.pubchem_ppm if ppm is None else float(ppm)
        tol = max(.003, abs(mass)*ppm*1e-6); out = []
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
            mass_info = None
            if a.instrument_mass_anchor:
                mass_info = estimate_neutral_mass(spectra_by_mol[mid]); mass = mass_info['neutral_mass']
                records = engine.candidates(engine.catalogue, mass, ppm=mass_info['search_ppm'])
            else:
                masses = [m for m in (neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra_by_mol[mid]) if np.isfinite(m) and m > 0]
                mass = float(np.median(masses)); records = engine.candidates(engine.catalogue, mass)
            coarse_search_ppm = (mass_info['search_ppm'] if mass_info and mass_info['low_resolution_only'] else 30.)
            for r in records:
                r['expansion'] = False
            if EXP is not None:   # catalogue wins on duplicate keys; expansion records carry their parent's documentation
                tol = max(.003, abs(mass)*coarse_search_ppm*1e-6); lo_, hi_ = int(np.searchsorted(EXPM, mass-tol)), int(np.searchsorted(EXPM, mass+tol, side='right'))
                ewin = EXP.slice(lo_, hi_-lo_); pk = dict(zip(ewin['smiles'].to_list(), ewin['parent_key'].to_list())); extra = []
                if ewin.height:
                    try:
                        extra = engine.candidates(ewin, mass, ppm=coarse_search_ppm)
                    except ValueError:
                        extra = []
                have = {r['key'] for r in records}
                for r in extra:
                    if r['key'] not in have:
                        r['expansion'] = True; r['parent_pop'] = PPOP.get(pk.get(r['output_smiles']), 0.); records.append(r); have.add(r['key'])
            if a.pubchem_layer is not None and mid in probs:   # X7: PubChem channel, FPNet probability-Tanimoto prefilter, top K
                pc_ppm = max(a.pubchem_ppm, mass_info['search_ppm']) if mass_info and mass_info['low_resolution_only'] else None
                w = pc_window(mass, pc_ppm)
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
                    else:
                        pc_k = a.pubchem_k
                    top = np.argsort(-sc)[:pc_k]; sel = w[top.tolist()].with_columns(pl.col('mono_mass').alias('mass'), pl.lit(False).alias('coconut')).sort('mass')
                    pcpop = dict(zip(sel['smiles'].to_list(), sel['pop'].to_list()))
                    try:
                        extra = engine.candidates(sel.select('smiles', 'mass', 'coconut'), mass, ppm=coarse_search_ppm)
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
                    srckey = next((k for k, v in best.items() if v[1] == smi_), None)
                    t2_ppm = max(a.t2_ppm, mass_info['search_ppm']) if mass_info and mass_info['low_resolution_only'] else a.t2_ppm
                    for s2, _ in t2_products(smi_, mass, rank < a.t2_two_step_top, t2_ppm):
                        t2p.setdefault(s2, srckey)
                if t2p:
                    tdf = pl.DataFrame({'smiles': list(t2p), 'mass': [t2_mass(x) for x in t2p], 'coconut': [False]*len(t2p)}).drop_nulls('mass').sort('mass')
                    try:
                        extra = engine.candidates(tdf, mass, ppm=coarse_search_ppm)
                    except ValueError:
                        extra = []
                    have = {r['key'] for r in records}
                    for r in extra:
                        sk = t2p.get(r['output_smiles']) or t2p.get(r['smiles'])
                        if r['key'] not in have:
                            r['expansion'] = True; r['t2'] = True; r['parent_pop'] = PPOP.get(sk, 0.); records.append(r); have.add(r['key'])
                    nt2.append(sum(1 for r in records if r.get('t2')))
            mol[mid] = {'mass': mass, 'mass_info': mass_info, 'records': records}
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
    probs = fp_probabilities(a.fpnet, spectra_by_mol) if a.fpnet else {}
    models = []
    if cfg['winner'].startswith('R'):
        import lightgbm as lgb
        models = [lgb.Booster(model_file=str(p)) for p in sorted((a.ranker_dir/'rankers'/cfg['ranker_subdir']).glob('classmixed_ranker_seed*.txt'))]
        assert len(models) == 3, 'expected 3 seed models'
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
            detail_row = {'molecule_id': mid, 'smiles': out, 'keys': keys, 'library_lock': lock}
            if m['mass_info'] is not None:
                detail_row.update(candidate_count=len(records), mass_estimate=m['mass_info'])
            detail.write(json.dumps(detail_row) + '\n')
    engine.close(); detail.close()
    reread = pl.read_csv(tmp, schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
    assert reread.height == len(spectra_by_mol) and set(reread['molecule_id']) == set(spectra_by_mol) and not reread['smiles'].null_count()
    tmp.replace(a.out/'submission.csv')
    report = {'status': 'passed', 'molecules': written, 'degraded': degraded, 'full_limit': a.full_limit, 'winner': cfg['winner'], 'w_pop': cfg.get('w_pop', 0.), 'pop_keys': len(POP), 'expansion_products': 0 if EXP is None else EXP.height, 'expansion_median_per_molecule': float(np.median(nexp)) if nexp else 0., 'expansion_gated_molecules': gated, 'pubchem_median_per_molecule': float(np.median(npc)) if npc else 0., 't2_median_per_molecule': float(np.median(nt2)) if nt2 else 0., 'gpu': gpu is not None,
              'input_repairs': len(input_repairs), 'submission_sha256': digest(a.out/'submission.csv'), 'seconds': time.monotonic()-t0,
              'pandas_imported': 'pandas' in sys.modules}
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
