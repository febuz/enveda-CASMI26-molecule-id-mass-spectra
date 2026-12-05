"""Harness T9 (phase 2, pre-registered 22-11): harness_v3 + NP expansion; a real NOVEL condition (truth out of the catalogue,
expansion in; the truth only returns if the expansion regenerates it). Copy of harness_v3 (frozen original untouched).
Plan per group (NP DEV, clean): catv=all -> class1/class2 with catalogue+expansion (dilution); catv=novel -> class3 library
mask, catalogue minus truth + expansion. Panels carry expansion/parent_key/exp_truth for parent-prior and NP-flag variants.

Harness v3: larger class-1 pool, DEV/CONFIRM/TRAIN splits and candidate panels.

Pools (identities the frozen ranker never saw):
  S1  enveda-np-examples (timsTOF NP; also public spectra)          -> DEV/CONFIRM 50/50 (reused from v2)
  S1b enveda-180 with public spectra elsewhere (class-1 capable)    -> DEV 20 / CONFIRM 20 / TRAIN 60 %
  S2  enveda-180 only (no public spectra; class 2/3 only)          -> v2 identities DEV; rest 20/20/60 %
Per group x condition x class, the multi library (V4 basis) yields one candidate panel with
library-hit (binned cosine), entropy-similarity, fragment v1 + v2, descriptor, frozen-ranker
and fusion columns. The cap library only yields the V0 reference rank.
Part 'eval' = DEV+CONFIRM groups, part 'train' = TRAIN groups (separate kernels).
Each part removes its own query identities' timsTOF rows from the library (fold masking).
"""
from pathlib import Path
import argparse, gc, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from scipy import sparse
from rdkit import Chem, DataStructs
from numeric_contract import FEATURES, identity, fp, neutral_mass, spectral_matrix, pair_features, rrf
from fragment_contract import NAMES
from fragment_contract_v2 import NAMES_V2, fragment_chunk_v2, hypotheses_v2
from fragment_contract_v3 import NAMES_V3, fragment_chunk_v3, sample_checks as repeat_sample_checks
from polars_catalogue_inference import FrozenEngine, fragment_chunk, load_structure_cache
import entropy_similarity as es
from harness import perturb, h, rr_of, ENVEDA, CAP

TAU = 0.7
PROTOCOL = None   # harness_v4 sets an NP-protocol group builder
EXTRA = ['dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax', 'emargin', 'n_ehit05']
ENT_ROWS = 32


def t2_products(smi, mass, two_step, ppm=20.):
    """T2 (chapter 88): mass-gated tailoring transforms (t2_regen), 1 step, plus 2 steps for top sources."""
    import t2_regen as T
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
    from rdkit.Chem.Descriptors import ExactMolWt
    m = Chem.MolFromSmiles(smi)
    return None if m is None else float(ExactMolWt(m))


def self_test():
    m, v = es.prepare([50., 77.04, 105.07, 150.1], [10, 100, 40, 5], 200.)
    assert abs(es.similarity(m, v, m, v)-1) < 1e-5, 'entropy self-similarity'
    assert es.similarity(m, v, m+5, v) == 0., 'entropy disjoint'
    one, two, _ = hypotheses_v2('OCCc1ccccc1')
    assert len(one) and len(two), 'fragment v2 cuts'
    return {'entropy_self': 1.0, 'v2_one_cut': len(one), 'v2_two_cut': len(two),
            'repeat_count': repeat_sample_checks()}


def margins(x):
    n = len(x)
    if n == 0:
        return x
    o = np.argsort(-x, kind='stable'); other = np.full(n, x[o[0]])
    other[o[0]] = x[o[1]] if n > 1 else 0.
    return x-other


def build_groups(a, log=lambda **k: None):
    """Pools, splits and query groups exactly as used for the v3 panels (shared with fp scoring)."""
    schema = pq.read_schema(a.train).names
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'ionization_mode', 'adduct', 'precursor_mz']
    has_ce = 'collision_energy_ev' in schema; cols += ['collision_energy_ev'] if has_ce else []
    meta = pl.read_parquet(a.train, columns=cols).with_row_index('row_id')
    meta = meta.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(), pl.col('row_id').cast(pl.Int64))
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    test = pl.read_parquet(a.test, columns=['molecule_id', 'adduct'])
    allowed = set(test['adduct'].drop_nulls().unique().to_list()); per_mol = np.sort(test.group_by('molecule_id').len()['len'].to_numpy()); del test   # sorted: run-independent
    excluded = set(pl.read_parquet(a.validation_manifest, columns=['inchikey14'])['inchikey14'].to_list()) | set(json.loads(a.audit_keys_json))

    # ---------- pools and splits ----------
    libs = meta.group_by('inchikey14').agg(pl.col('ingest_lib').unique().alias('libs'))
    pools = {'S1': [], 'S1b': [], 'S2': []}
    for k, l in libs.iter_rows():
        if k in excluded:
            continue
        l = set(l); public = any(x not in ENVEDA for x in l)
        if 'enveda-np-examples' in l:
            pools['S1'].append(k)
        elif 'enveda-180' in l and public:
            pools['S1b'].append(k)
        elif l == {'enveda-180'}:
            pools['S2'].append(k)
    del libs
    v2_s2 = set(sorted(pools['S2'], key=lambda k: h(k+'s2'))[:200])

    def split_of(k, subset):
        if subset == 'S1':
            return 'DEV' if h(k+'v3')%2 == 0 else 'CONFIRM'
        if subset == 'S2' and k in v2_s2:
            return 'DEV'
        r = h(k+'v3') % 100
        return 'DEV' if r < 20 else 'CONFIRM' if r < 40 else 'TRAIN'

    chosen = []
    for subset, keys in pools.items():
        by = {}
        for k in sorted(keys, key=lambda k: h(k+'order')):
            by.setdefault(split_of(k, subset), []).append(k)
        caps = {'DEV': a.cap_eval, 'CONFIRM': a.cap_eval, 'TRAIN': a.cap_train_s1b if subset == 'S1b' else a.cap_train_s2 if subset == 'S2' else 0}
        for split, ks in by.items():
            if (a.part == 'eval') == (split in ('DEV', 'CONFIRM')):
                chosen += [(k, subset, split) for k in ks[:caps[split]]]
    log(stage='pools', **{k: len(v) for k, v in pools.items()}, chosen=len(chosen),
        by_split={f'{s}/{sp}': sum(1 for _, s2, sp2 in chosen if s2 == s and sp2 == sp) for s in pools for sp in ('DEV', 'CONFIRM', 'TRAIN')})

    # ---------- query groups (timsTOF spectra only) ----------
    evaluated = {k for k, _, _ in chosen}; lib_of = {'S1': 'enveda-np-examples', 'S1b': 'enveda-180', 'S2': 'enveda-180'}
    qrows = meta.filter(pl.col('inchikey14').is_in(list(evaluated)) & pl.col('ingest_lib').is_in(list(ENVEDA)) & pl.col('adduct').is_in(list(allowed)))
    parts = {}
    for lib in ENVEDA:
        for k, g in qrows.filter(pl.col('ingest_lib') == lib).partition_by('inchikey14', as_dict=True).items():
            parts[(lib, k[0] if isinstance(k, tuple) else k)] = g
    groups = []
    for k, subset, split in chosen:
        g = parts.get((lib_of[subset], k))
        if g is None or not g.height:
            continue
        for d in range(2 if subset == 'S1' else 1):
            rng = np.random.default_rng(h(f'{k}|{d}|v3') % 2**32); n = int(min(g.height, rng.choice(per_mol)))
            n = int(getattr(a, 'n_override', {}).get(f'{subset}_{k}_{d}', n))   # exact replay of stored panels
            ids = sorted(rng.choice(g['row_id'].to_numpy(), n, replace=False).tolist())
            groups.append({'mid': f'{subset}_{k}_{d}', 'subset': subset, 'split': split, 'key': k, 'draw': d, 'rows': ids,
                           'smiles': g['normalized_smiles'][0], 'formula': g['molecular_formula'][0]})
    groups.sort(key=lambda x: h(x['mid'])); del parts
    log(stage='queries', groups=len(groups))
    return {'meta': meta, 'groups': groups, 'evaluated': evaluated, 'has_ce': has_ce, 'cols': cols}


PURIFY = None   # set by an entry point (e.g. harness_v4_qec.py); None keeps the harness byte-identical


def main():
    p = argparse.ArgumentParser()
    for n in ['train', 'test', 'assets', 'model', 'cache', 'out', 'validation_manifest']:
        p.add_argument('--'+n.replace('_', '-'), type=Path, required=True)
    p.add_argument('--audit-keys-json', required=True); p.add_argument('--part', choices=['eval', 'train'], required=True)
    p.add_argument('--cap-eval', type=int, default=150); p.add_argument('--cap-train-s1b', type=int, default=500)
    p.add_argument('--cap-train-s2', type=int, default=400); p.add_argument('--budget', type=float, default=39000)
    p.add_argument('--expansion', type=Path, required=True); p.add_argument('--t9-cap', type=int, default=300); p.add_argument('--fpnet', type=Path, required=True)
    p.add_argument('--t9-part', type=int, default=0); p.add_argument('--t9-nparts', type=int, default=1)
    p.add_argument('--t9-split', default='DEV', help='DEV (evaluation) or TRAIN (panels for a ranker retrain with generated/PubChem candidates, H2)')
    p.add_argument('--t2-k', type=int, default=0, help='T2u (pre-registered 23-11): add query-conditioned derivatization products from the top-k analogs (0 = off)')
    p.add_argument('--t2-two-step-top', type=int, default=20); p.add_argument('--t2-ppm', type=float, default=20.)
    p.add_argument('--pubchem-layer', type=Path, default=None, help='H1 (plan 23-11): own PubChem layer shards; adds the FPNet-prefiltered top-K window per group')
    p.add_argument('--pubchem-k', type=int, default=500); p.add_argument('--pubchem-ppm', type=float, default=10.)
    p.add_argument('--pubchem-popw', type=float, default=0., help='H1 amendment: also add the top --pubchem-k2 by z(fp)+w*pop (union with the FP top-K); 0 = off')
    p.add_argument('--pubchem-k2', type=int, default=0)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); (a.out/'panels').mkdir(exist_ok=True); start = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-start, 1), **k}), flush=True)
    log(stage='self_test', **self_test())

    G = (PROTOCOL or build_groups)(a, log); meta, groups, evaluated, has_ce = G['meta'], G['groups'], G['evaluated'], G['has_ce']
    groups = [g for g in groups if g['subset'] == 'NP' and g['split'] == a.t9_split][:a.t9_cap][a.t9_part::a.t9_nparts]   # T9: NP DEV (default) or TRAIN (ranker retrain, H2); split over parallel kernels
    EXP = pl.concat([pl.read_parquet(f, columns=['smiles', 'mass', 'parent_key']) for f in sorted(a.expansion.rglob('np_expansion_*.parquet'))]).sort('mass').with_columns(pl.lit(False).alias('coconut'))
    EXPM = EXP['mass'].to_numpy(); log(stage='t9_expansion', products=EXP.height, groups=len(groups))

    # ---------- libraries (production priority rule) minus this part's query identities' timsTOF rows ----------
    if G.get('exclude_pairs') is not None:   # v4 NP protocol: drop every spectrum of (identity, query library)
        ex = pl.DataFrame(list(G['exclude_pairs']), schema=['inchikey14', 'ingest_lib'], orient='row').with_columns(pl.lit(True).alias('_ex'))
        base = meta.join(ex, on=['inchikey14', 'ingest_lib'], how='left').filter(pl.col('_ex').is_null()).drop('_ex')
    else:
        base = meta.filter(~(pl.col('inchikey14').is_in(list(evaluated)) & pl.col('ingest_lib').is_in(list(ENVEDA))))
    pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
           .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
    dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.)-30).abs() if has_ce else pl.lit(0.)
    base = base.with_columns(pri.alias('priority'), dist.alias('distance')).sort(['priority', 'distance', 'row_id'])
    multi = base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3)
    full_ids = base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(1)['row_id']
    cap_ids = full_ids.sample(min(CAP, len(full_ids)), seed=20261114) if len(full_ids) > CAP else full_ids
    multi = multi.sort('row_id'); del base; gc.collect()
    lib_rows = multi['row_id'].to_numpy(); in_cap = np.isin(lib_rows, cap_ids.to_numpy())
    public_keys = set(meta.filter(~pl.col('ingest_lib').is_in(list(ENVEDA)))['inchikey14'].unique().to_list())

    qids = np.asarray(sorted({r for g in groups for r in g['rows']}), np.int64)
    blocks, em, ev, eoff, qpeaks, offset = [], [], [], [0], {}, 0
    for batch in pq.ParquetFile(a.train).iter_batches(batch_size=8192, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        n = len(batch)
        lo, hi = np.searchsorted(lib_rows, offset), np.searchsorted(lib_rows, offset+n)
        if hi > lo:
            b = batch.take(lib_rows[lo:hi]-offset); M, V, P = b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()
            blocks.append(spectral_matrix(zip(M, V, P)))
            for m_, v_, p_ in zip(M, V, P):
                pm, pv = es.prepare(m_ or [], v_ or [], p_); em.append(pm); ev.append(pv); eoff.append(eoff[-1]+len(pm))
        lo, hi = np.searchsorted(qids, offset), np.searchsorted(qids, offset+n)
        if hi > lo:
            b = batch.take(qids[lo:hi]-offset)
            for rid, m_, v_, p_ in zip(qids[lo:hi], b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
                qpeaks[int(rid)] = (m_, v_, p_)
        offset += n
    LT = sparse.vstack(blocks, format='csr').T.tocsr(); del blocks; gc.collect()
    ent_m = np.concatenate(em) if em else np.zeros(0, np.float32); ent_v = np.concatenate(ev) if ev else np.zeros(0, np.float32)
    ent_off = np.asarray(eoff, np.int64); del em, ev; gc.collect()
    ref_smiles = multi['normalized_smiles'].to_list(); ref_key14 = multi['inchikey14'].to_numpy()
    ref_formula = multi['molecular_formula'].to_numpy(); ref_pol = multi['ionization_mode'].to_numpy()
    qmeta = {r['row_id']: r for r in meta.filter(pl.col('row_id').is_in(qids.tolist())).select(['row_id', 'adduct', 'ionization_mode']+(['collision_energy_ev'] if has_ce else [])).iter_rows(named=True)}
    polmask = {pv: ref_pol == pv for pv in set(ref_pol.tolist())}
    del meta, multi; gc.collect()
    log(stage='libraries', multi=len(lib_rows), cap=int(in_cap.sum()), nnz=int(LT.nnz), entropy_peaks=int(len(ent_m)), query_spectra=len(qpeaks))

    uniq = {}
    for i, k in enumerate(ref_key14):
        uniq.setdefault(k, i)
    raw_fp = fp.__wrapped__; ukeys, ufps = [], []
    for k, i in uniq.items():
        try:
            ufps.append(raw_fp(ref_smiles[i])); ukeys.append(k)
        except Exception:
            pass
    del uniq; log(stage='fingerprints', structures=len(ukeys))

    load_structure_cache(a.cache); engine = FrozenEngine(a.assets, a.model); keycache = {}
    # fold-safe-v4 FPNet scores in-line (same definition as fp_score.py), so expansion candidates get fp features too
    import torch
    from fp_score import cand_fp
    from fpnet_train import MLP, PeakTransformer, SpecCNN, peaks_of, NPEAK
    cfg = json.loads((a.fpnet/'fpnet_config.json').read_text()); ad_index = {x: i for i, x in enumerate(cfg['adducts'])}; fpmodels = {}
    for name, klass in (('mlp', MLP), ('tf', PeakTransformer), ('cnn', SpecCNN)):
        path = a.fpnet/f'fpnet_{name}.pt'
        if path.exists():
            mdl = klass(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {})); mdl.load_state_dict(torch.load(path, map_location='cpu', weights_only=True)); mdl.eval(); fpmodels[name] = mdl
    assert fpmodels, 'no fpnet checkpoints'; torch.set_num_threads(2); fpcache = {}
    fold_safe = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text()))
    leaked = [g['key'] for g in groups if g['key'] not in fold_safe]; assert not leaked, f'fpnet trained on {len(leaked)} T9 identities'

    def fp_cols(spectra, records):
        M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32); MT = np.zeros((len(spectra), cfg['meta_dim']), np.float32)
        for i, s in enumerate(spectra):
            pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv
            P[i] = s['precursor_mz']; ce = s.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
            MT[i, :4] = [P[i]/1000., 1. if str(s['ionization_mode']).lower() == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
            MT[i, 4+ad_index.get(s['adduct'], len(cfg['adducts']))] = 1.
        keep = V.max(1) > 0; C = np.stack([cand_fp(r['smiles'], fpcache) for r in records]); out = {}
        if not keep.any():
            return {'fp_'+n: np.zeros(len(records), np.float32) for n in list(fpmodels)+(['ens'] if len(fpmodels) == 2 else [])}
        probs = {}
        with torch.no_grad():
            for n, mdl in fpmodels.items():
                probs[n] = torch.sigmoid(mdl(*(torch.from_numpy(x[keep]) for x in (M, V, MT, P)))).mean(0).numpy()
        if len(probs) == 2:
            probs['ens'] = (probs['mlp']+probs['tf'])/2
        for n, pr in probs.items():
            inter = C@pr; out['fp_'+n] = (inter/(pr.sum()+C.sum(1)-inter+1e-6)).astype(np.float32)
        return out

    PCL = {}; from rdkit.Chem import rdFingerprintGenerator as _rfg
    PCGEN = _rfg.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)   # same definition as the driver's X7 channel

    def fp_probs(spectra):
        M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32); MT = np.zeros((len(spectra), cfg['meta_dim']), np.float32)
        for i, s in enumerate(spectra):
            pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv
            P[i] = s['precursor_mz']; ce = s.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
            MT[i, :4] = [P[i]/1000., 1. if str(s['ionization_mode']).lower() == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
            MT[i, 4+ad_index.get(s['adduct'], len(cfg['adducts']))] = 1.
        keep = V.max(1) > 0
        if not keep.any():
            return None
        with torch.no_grad():
            pr = [torch.sigmoid(mdl(*(torch.from_numpy(x[keep]) for x in (M, V, MT, P)))).mean(0).numpy() for n, mdl in fpmodels.items() if n in ('mlp', 'tf')]
        return np.mean(pr, 0) if pr else None

    def ref_key(j):
        if j not in keycache:
            keycache[j] = identity(ref_smiles[j])
        return keycache[j]

    frames, summary, chunk = [], [], 0

    def flush():
        nonlocal frames, chunk
        if frames:
            pl.concat(frames, how='vertical_relaxed').write_parquet(a.out/'panels'/f'{a.part}{a.t9_part}-{chunk:04d}.parquet'); chunk += 1; frames = []

    conds = ('clean',)   # T9 phase 2a: clean only
    try:
        for gi, g in enumerate(groups, 1):
            if time.monotonic()-start > a.budget:
                log(stage='budget_stop', done=gi-1); break
            t0 = time.monotonic(); truth = identity(g['smiles']); truth = truth[0] if truth else None
            if truth is None:
                continue
            cand = np.flatnonzero((ref_key14 == g['key']) | (ref_formula == g['formula']))
            truth_rows = np.zeros(len(ref_key14), bool)
            truth_rows[[j for j in cand if ref_key14[j] == g['key'] or (ref_key(int(j)) or (None,))[0] == truth]] = True
            sims = np.asarray(DataStructs.BulkTanimotoSimilarity(raw_fp(g['smiles']), ufps))
            sim_rows = np.isin(ref_key14, [ukeys[i] for i in np.flatnonzero(sims >= .7)]) | truth_rows
            hide = {'class2': truth_rows, 'class3': sim_rows}
            if g.get('class1_ok', g['subset'] in ('S1', 'S1b') and g['key'] in public_keys):
                hide['class1'] = np.zeros(len(ref_key14), bool)
            base_spectra = [{'molecule_id': g['mid'], 'adduct': qmeta[r]['adduct'], 'ionization_mode': qmeta[r]['ionization_mode'],
                             'precursor_mz': float(qpeaks[r][2]), 'ms2_mzs': list(qpeaks[r][0] or []),
                             'ms2_normalized_intensities': list(qpeaks[r][1] or []), 'ce': qmeta[r].get('collision_energy_ev')} for r in g['rows']]
            for cond in conds:
                spectra = base_spectra if cond == 'clean' else perturb(base_spectra, h(g['mid']) % 2**32)
                if PURIFY is not None:   # optional data purification hook (spectral_qec), applied after any perturbation
                    spectra = PURIFY(spectra)
                masses = [neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra]
                if not np.isfinite(masses).any():
                    continue
                mass = float(np.nanmedian(masses)); rec_cat = engine.candidates(engine.catalogue, mass)
                tol = max(.003, abs(mass)*30e-6); lo_, hi_ = int(np.searchsorted(EXPM, mass-tol)), int(np.searchsorted(EXPM, mass+tol, side='right'))
                ewin = EXP.slice(lo_, hi_-lo_); pk = dict(zip(ewin['smiles'].to_list(), ewin['parent_key'].to_list()))
                rec_exp = engine.candidates(ewin, mass) if ewin.height else []
                catkeys = {r['key'] for r in rec_cat}
                for r in rec_cat:
                    r['expansion'] = False; r['parent_key'] = None
                for r in rec_exp:
                    r['expansion'] = True; r['parent_key'] = pk.get(r['output_smiles'])
                exp_truth = any(r['key'] == truth for r in rec_exp)
                truth_parent = next((r['parent_key'] for r in rec_exp if r['key'] == truth), None); truth_src = 'broad' if exp_truth else ''
                records = rec_cat + [r for r in rec_exp if r['key'] not in catkeys]
                if a.t2_k:   # T2u: products of mass-gated tailoring transforms on the query's top-k analogs, per library mask (class 1/2 vs class 3)
                    Qt = spectral_matrix((s_['ms2_mzs'], s_['ms2_normalized_intensities'], s_['precursor_mz']) for s_ in spectra)
                    rawt = [(Qt[i]@LT).toarray().ravel() for i in range(len(spectra))]; t2p = {}
                    for tag, mask in (('c2', hide['class2']), ('c3', hide['class3'])):
                        best = {}
                        for raw, s_ in zip(rawt, spectra):
                            pm_ = polmask.get(s_['ionization_mode'])
                            if pm_ is None:
                                continue
                            sc = np.where(~mask & pm_, raw, 0.); kk = min(4*a.t2_k, len(sc)); ix = np.argpartition(sc, -kk)[-kk:]
                            for j in ix:
                                if sc[j] > 0 and sc[j] > best.get(ref_key14[j], (0., 0))[0]:
                                    best[ref_key14[j]] = (float(sc[j]), int(j))
                        for rank, (_, j) in enumerate(sorted(best.values(), reverse=True)[:a.t2_k]):
                            for smi_, how in t2_products(ref_smiles[j], mass, rank < a.t2_two_step_top):
                                e = t2p.setdefault(smi_, {'tags': set(), 'parent': ref_key14[j], 'rank': rank})
                                e['tags'].add(tag)
                    rec_t2 = []
                    if t2p:
                        tdf = pl.DataFrame({'smiles': list(t2p), 'mass': [t2_mass(x) for x in t2p], 'coconut': [False]*len(t2p)}).drop_nulls('mass').sort('mass')
                        try:
                            rec_t2 = engine.candidates(tdf, mass)
                        except ValueError:
                            rec_t2 = []
                    have = {r['key'] for r in records}
                    for r in rec_t2:
                        e = t2p.get(r['output_smiles']) or t2p.get(r['smiles'])
                        if e is None:
                            continue
                        tg = 'both' if len(e['tags']) == 2 else next(iter(e['tags']))
                        if r['key'] == truth and tg in ('c3', 'both') and not exp_truth:
                            truth_parent, truth_src = e['parent'], 't2'
                        if r['key'] not in have:
                            r['expansion'] = True; r['parent_key'] = e['parent']; r['t2'] = tg; records.append(r); have.add(r['key'])
                    exp_truth = exp_truth or truth_src == 't2'
                truth_pc_pop = None; truth_pc_rank = 0; truth_pc_rank2 = 0
                if a.pubchem_layer is not None:   # H1: own PubChem window (+-ppm), FPNet probability-Tanimoto prefilter, top-K; rank kept for K-subsampling
                    tolp = max(.003, mass*a.pubchem_ppm*1e-6); frames_ = []
                    for lo in sorted({int((mass-tolp)//50*50), int((mass+tolp)//50*50)}):
                        if lo not in PCL:
                            f_ = a.pubchem_layer/f'pubchem_own_{lo:04d}.parquet'
                            if len(PCL) > 1:
                                PCL.pop(next(iter(PCL)))
                            PCL[lo] = pl.read_parquet(f_, columns=['ik14', 'mono_mass', 'pop', 'smiles']) if f_.exists() else None
                        if PCL[lo] is not None:
                            frames_.append(PCL[lo].filter((pl.col('mono_mass')-mass).abs() <= tolp))
                    w_ = pl.concat(frames_) if frames_ else None
                    pr_ = fp_probs(spectra)
                    if w_ is not None and w_.height and pr_ is not None:
                        psum = float(pr_.sum()); sc_ = np.full(w_.height, -1.)
                        for i_, s_ in enumerate(w_['smiles'].to_list()):
                            mm_ = Chem.MolFromSmiles(s_ or '')
                            if mm_ is not None:
                                on_ = list(PCGEN.GetFingerprint(mm_).GetOnBits()); inter_ = float(pr_[on_].sum()); sc_[i_] = inter_/(psum+len(on_)-inter_+1e-6)
                        order_ = np.argsort(-sc_, kind='stable'); rk1_ = np.empty(len(sc_), np.int64); rk1_[order_] = np.arange(1, len(sc_)+1)
                        idx_ = set(order_[:a.pubchem_k].tolist()); rk2_ = np.zeros(len(sc_), np.int64)
                        if a.pubchem_popw > 0 and a.pubchem_k2 > 0:   # H1 amendment (M1): documentation-aware prefilter, union with the FP top-K
                            s2_ = (sc_-sc_.mean())/(sc_.std()+1e-9)+a.pubchem_popw*w_['pop'].fill_null(0.).to_numpy().astype(float)
                            o2_ = np.argsort(-s2_, kind='stable'); rk2_[o2_] = np.arange(1, len(sc_)+1); idx_ |= set(o2_[:a.pubchem_k2].tolist())
                        top_ = np.asarray(sorted(idx_, key=lambda i_: rk1_[i_]), np.int64)
                        sel_ = w_[top_.tolist()].with_columns(pl.Series('pc_rank', rk1_[top_]), pl.Series('pc_rank2', rk2_[top_]), pl.col('mono_mass').alias('mass'), pl.lit(False).alias('coconut'))
                        pcinfo = {r_['smiles']: (r_['pc_rank'], r_['pop'], r_['ik14'], r_['pc_rank2']) for r_ in sel_.iter_rows(named=True)}
                        try:
                            rec_pc = engine.candidates(sel_.select('smiles', 'mass', 'coconut').sort('mass'), mass)
                        except ValueError:
                            rec_pc = []
                        have = {r['key'] for r in records}
                        for r in rec_pc:
                            inf_ = pcinfo.get(r['output_smiles']) or pcinfo.get(r['smiles'])
                            if inf_ is None:
                                continue
                            if r['key'] == truth:
                                truth_pc_pop = float(inf_[1]); truth_pc_rank = int(inf_[0]); truth_pc_rank2 = int(inf_[3])
                                if not exp_truth:
                                    truth_src = 'pubchem'
                            if r['key'] not in have:
                                r['expansion'] = False; r['parent_key'] = None; r['pubchem'] = True; r['pc_rank'] = int(inf_[0]); r['pc_pop'] = float(inf_[1]); r['pc_rank2'] = int(inf_[3])
                                records.append(r); have.add(r['key'])
                        exp_truth = exp_truth or truth_src == 'pubchem'
                if not records:
                    continue
                cfp = []
                for r in records:
                    try:
                        cfp.append(fp(r['smiles']))
                    except Exception:
                        r['smiles'] = r['output_smiles']; cfp.append(fp(r['smiles']))
                keys = [r['key'] for r in records]; keypos = {k: i for i, k in enumerate(keys)}; nc = len(records)
                t2tag = [r.get('t2', '') for r in records]
                all_idx = np.asarray([i for i in range(nc) if t2tag[i] != 'c3'], int)
                novel_idx = np.asarray([i for i, k in enumerate(keys) if (k != truth or exp_truth) and t2tag[i] != 'c2'], int)
                T9PLAN = [('all', c, hide[c], all_idx) for c in ('class1', 'class2') if c in hide] + [('novel', 'class3', hide['class3'], novel_idx)]
                in_cands = truth in keypos; truth_coconut = bool(in_cands and records[keypos[truth]]['coconut'])
                strings = [r['smiles'] for r in records]; chunks = [(strings[i:i+128], spectra) for i in range(0, nc, 128)]
                v1 = np.concatenate(list(engine.pool.map(fragment_chunk, chunks)))
                v2 = np.concatenate(list(engine.pool.map(fragment_chunk_v2, chunks)))
                v3 = np.concatenate(list(engine.pool.map(fragment_chunk_v3, chunks)))
                FPC = fp_cols(spectra, records)
                Q = spectral_matrix((s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra)
                raws = [(Q[i]@LT).toarray().ravel() for i in range(len(spectra))]
                qprep = [es.prepare(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra]
                pols = [s['ionization_mode'] for s in spectra]
                for catv, cls, hidden, t9idx in T9PLAN:
                    for lib, libmask in (('multi', None),):
                        keepbase = ~hidden if libmask is None else (libmask & ~hidden)
                        analog = np.zeros(nc); library = np.zeros(nc); dmax = np.zeros(nc); n05 = np.zeros(nc); n07 = np.zeros(nc)
                        top1 = np.zeros(nc); emax = np.zeros(nc); ne05 = np.zeros(nc)
                        for raw, pol, (qm, qv) in zip(raws, pols, qprep):
                            pm_ = polmask.get(pol)
                            sc = np.where(keepbase & pm_, raw, 0.) if pm_ is not None else np.zeros_like(raw); kk = min(256, len(sc))
                            idx = np.argpartition(sc, -kk)[-kk:]; idx = idx[np.argsort(-sc[idx], kind='stable')]
                            nb, direct, ent, seen, first, erows = [], {}, {}, set(), None, 0
                            for j in idx:
                                if sc[j] <= 0:
                                    break
                                ident = ref_key(int(j))
                                if not ident:
                                    continue
                                if lib == 'multi' and erows < ENT_ROWS:
                                    e = es.similarity(qm, qv, ent_m[ent_off[j]:ent_off[j+1]], ent_v[ent_off[j]:ent_off[j+1]]); erows += 1
                                    if e > ent.get(ident[0], 0.):
                                        ent[ident[0]] = e
                                if ident[0] in seen:
                                    continue
                                seen.add(ident[0]); direct[ident[0]] = float(sc[j]); first = first or ident[0]
                                if len(nb) < 8:
                                    rep = ident[1] if Chem.MolFromSmiles(ident[1]) is not None else ref_smiles[j]
                                    nb.append((rep, float(sc[j])**3))
                            tot = sum(w for _, w in nb)
                            if tot:
                                for smi, w in nb:
                                    analog += w/tot*np.asarray(DataStructs.BulkTanimotoSimilarity(fp(smi), cfp))
                            d = np.asarray([direct.get(k, 0.) for k in keys]); library += d; dmax = np.maximum(dmax, d)
                            n05 += d >= .5; n07 += d >= .7
                            if first in keypos:
                                top1[keypos[first]] += 1
                            e = np.asarray([ent.get(k, 0.) for k in keys]); emax = np.maximum(emax, e); ne05 += e >= .5
                        S = t9idx; recs = [dict(records[i]) for i in S]; keys_s = [keys[i] for i in S]
                        analog, library, dmax, n05, n07, top1, emax, ne05 = (z[S] for z in (analog, library, dmax, n05, n07, top1, emax, ne05))
                        v1s, v2s, v3s = v1[S], v2[S], v3[S]; in_cands_s = truth in set(keys_s)
                        for r, x, y in zip(recs, analog/len(spectra), library/len(spectra)):
                            r['analog'] = float(x); r['library'] = float(y)
                        basef = pair_features(recs, mass); rk = engine.model.predict(np.c_[basef, v1s].astype(np.float32), num_threads=2)
                        fusion = .25*rrf(basef[:, 0])+.75*rrf(rk)
                        row = {'mid': g['mid'], 'key': g['key'], 'subset': g['subset'], 'split': g['split'], 'draw': g['draw'], 'cond': cond,
                               'cls': cls, 'catv': catv, 'exp_truth': exp_truth, 'n_cand': len(S), 'n_spectra': len(spectra), 'truth_in_cands': in_cands_s, 'truth_coconut': truth_coconut}
                        if lib == 'cap':
                            summary.append({**row, 'variant': 'V0', 'rr': rr_of(fusion, keys_s, truth)[0]}); continue
                        summary.append({**row, 'variant': 'V4a', 'rr': rr_of(fusion, keys_s, truth)[0]})
                        summary.append({**row, 'variant': 'V4', 'rr': rr_of(fusion+10.*(dmax >= TAU)*(1.+dmax), keys_s, truth)[0]})
                        panel = {c: np.asarray(basef[:, i], np.float32) for i, c in enumerate(FEATURES)}
                        panel.update({c: v1s[:, i] for i, c in enumerate(NAMES)}); panel.update({c: v2s[:, i] for i, c in enumerate(NAMES_V2)})
                        panel.update({c: v3s[:, i] for i, c in enumerate(NAMES_V3)}); panel.update({c: v[S] for c, v in FPC.items()})
                        panel.update(dmax=dmax.astype(np.float32), dmargin=margins(dmax).astype(np.float32), n_hit05=n05.astype(np.float32),
                                     n_hit07=n07.astype(np.float32), top1cnt=top1.astype(np.float32), emax=emax.astype(np.float32),
                                     emargin=margins(emax).astype(np.float32), n_ehit05=ne05.astype(np.float32),
                                     rk=np.asarray(rk, np.float32), fusion=np.asarray(fusion, np.float32))
                        frames.append(pl.DataFrame({**{k: [v]*len(S) for k, v in row.items()}, 'cand_key': keys_s, 'expansion': [r['expansion'] for r in recs],
                                                    'parent_key': pl.Series([r['parent_key'] for r in recs], dtype=pl.String), 'label': [k == truth for k in keys_s],
                                                    't2': [r.get('t2', '') for r in recs], 'truth_parent_key': pl.Series([truth_parent]*len(S), dtype=pl.String),
                                                    'truth_src': [truth_src]*len(S), 'pubchem': [bool(r.get('pubchem')) for r in recs],
                                                    'pc_rank': [int(r.get('pc_rank', 0)) for r in recs], 'pc_pop': [float(r.get('pc_pop', 0.)) for r in recs],
                                                    'truth_pc_pop': [truth_pc_pop if truth_pc_pop is not None else float('nan')]*len(S), 'truth_pc_rank': [truth_pc_rank]*len(S), 'pc_rank2': [int(r.get('pc_rank2', 0)) for r in recs], 'truth_pc_rank2': [truth_pc_rank2]*len(S), **panel}))
                del v1, v2, raws, records, cfp; gc.collect()
            if gi % 25 == 0:
                flush(); log(stage='progress', groups=gi, of=len(groups), sec_per_group=round(time.monotonic()-t0, 2))
    finally:
        flush(); engine.close()
    s = pl.DataFrame(summary); s.write_parquet(a.out/f'summary_{a.part}.parquet')
    agg = (s.with_columns(top1=(pl.col('rr') == 1).cast(pl.Float64)).group_by(['split', 'subset', 'catv', 'cls', 'cond', 'variant', 'key'])
           .agg(pl.col('rr').mean(), pl.col('top1').mean()).group_by(['split', 'subset', 'catv', 'cls', 'cond', 'variant'])
           .agg(pl.len().alias('n'), pl.col('rr').mean().alias('mrr'), pl.col('top1').mean()).sort(['split', 'subset', 'catv', 'cls', 'cond', 'variant']))
    report = {'part': a.part, 'groups': len(groups), 'seconds': time.monotonic()-start, 'tau': TAU, 'pandas_imported': 'pandas' in sys.modules,
              'panel_chunks': chunk, 'rows': agg.to_dicts()}
    (a.out/f't9_report_{a.part}.json').write_text(json.dumps(report, indent=1)); log(stage='done', chunks=chunk)


if __name__ == '__main__':
    main()
