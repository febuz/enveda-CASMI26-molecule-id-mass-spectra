"""Test-like, class-simulated evaluation of the production rule and four fixes.

Why: the production model scored 0.177 public LB while internal panels said
0.40-0.61. Those panels never simulated class 1 (truth has a cross-instrument
library spectrum) and always contained the truth in the catalogue. This harness
measures every variant per class on identities the frozen ranker never saw.

Labels come only from competition train. The hidden/visible test file is read
for adduct and spectra-per-molecule metadata only (no peaks, no IDs kept).
Remote only (Kaggle CPU). Polars/Arrow, no pandas.
"""
from pathlib import Path
import argparse, gc, hashlib, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from scipy import sparse
from rdkit import Chem, DataStructs
from numeric_contract import identity, fp, neutral_mass, spectral_matrix, pair_features, rrf
from polars_catalogue_inference import FrozenEngine, fragment_chunk, load_structure_cache

ENVEDA = ('enveda-np-examples', 'enveda-180')
TAU = 0.7                      # pre-registered library-hit override threshold
SENS = (0.5, 0.6, 0.8, 0.9)    # diagnostics only, never used for selection
CAP = 120000
SEED = 20261120
SHARES = {'class1': .28, 'class2': .20, 'class3': .52}  # forum estimate, uncalibrated


def h(text):
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], 'big')


def perturb(spectra, seed):
    """Moderate combined perturbation: 20% peak dropout, 3 ppm m/z jitter,
    lognormal(0.3) intensity noise, +10% spurious peaks, 2 ppm precursor jitter."""
    rng = np.random.default_rng(seed); out = []
    for r in spectra:
        m = np.asarray(r['ms2_mzs'], float); v = np.asarray(r['ms2_normalized_intensities'], float)
        keep = rng.random(len(m)) >= .2
        if len(m) and not keep.any():
            keep[int(np.argmax(v))] = True
        m, v = m[keep], v[keep]
        m = m*(1+rng.normal(0, 3e-6, len(m))); v = v*np.exp(rng.normal(0, .3, len(v)))
        p = float(r['precursor_mz'])*(1+rng.normal(0, 2e-6))
        n = int(np.ceil(.1*len(m)))
        if n:
            m = np.r_[m, rng.uniform(50, max(51., p-1), n)]
            v = np.r_[v, rng.uniform(0, .05, n)*(v.max() if len(v) else 1.)]
        o = np.argsort(m); top = v.max() if len(v) else 1.
        out.append({**r, 'ms2_mzs': m[o].tolist(), 'ms2_normalized_intensities': (v[o]/top).tolist(), 'precursor_mz': p})
    return out


def rr_of(score, keys, truth):
    order = np.argsort(-np.asarray(score), kind='stable')[:25]
    for rank, i in enumerate(order, 1):
        if keys[int(i)] == truth:
            return 1./rank, rank
    return 0., None


def main():
    p = argparse.ArgumentParser()
    for n in ['train', 'test', 'assets', 'model', 'cache', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--validation-manifest', type=Path, required=True)
    p.add_argument('--audit-keys-json', required=True)
    p.add_argument('--s1', type=int, default=130); p.add_argument('--s2', type=int, default=200)
    p.add_argument('--s1-draws', type=int, default=2); p.add_argument('--budget', type=float, default=36000)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); start = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-start, 1), **k}), flush=True)

    # ---------- metadata ----------
    schema = pq.read_schema(a.train).names
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'molecular_formula', 'ionization_mode', 'adduct', 'precursor_mz']
    cols += [c for c in ['collision_energy_ev'] if c in schema]
    meta = pl.read_parquet(a.train, columns=cols).with_row_index('row_id')
    meta = meta.with_columns(pl.col('ionization_mode').cast(pl.String).str.to_lowercase(),
                             pl.col('row_id').cast(pl.Int64))
    if 'collision_energy_ev' in cols and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())   # stepped/multi-CE spectra -> mean eV
    test = pl.read_parquet(a.test, columns=['molecule_id', 'adduct'])
    allowed = set(test['adduct'].drop_nulls().unique().to_list())
    per_mol = test.group_by('molecule_id').len()['len'].to_numpy(); del test
    # identities the frozen ranker was trained/selected on (156 dev) or audited on (120)
    excluded = set(pl.read_parquet(a.validation_manifest, columns=['inchikey14'])['inchikey14'].to_list()) | set(json.loads(a.audit_keys_json))
    log(stage='meta', rows=meta.height, allowed_adducts=sorted(allowed), test_spectra_per_molecule=float(per_mol.mean()), excluded=len(excluded))

    libs = meta.group_by('inchikey14').agg(pl.col('ingest_lib').unique().alias('libs'))
    # New identities: alternate precommitted hash salts, still excluding the
    # ranker-development and 19-Nov audit identities.
    s1 = sorted((k for k, l in libs.iter_rows() if 'enveda-np-examples' in l and k not in excluded), key=lambda k: h(k+'s1-seed20261120'))[:a.s1]
    s2 = sorted((k for k, l in libs.iter_rows() if set(l) == {'enveda-180'} and k not in excluded), key=lambda k: h(k+'s2-seed20261120'))[:a.s2]
    public = {k for k, l in libs.iter_rows() if any(x not in ENVEDA for x in l)}
    del libs
    evaluated = set(s1) | set(s2)

    # ---------- query groups ----------
    qrows = meta.filter(pl.col('inchikey14').is_in(list(evaluated)) & pl.col('ingest_lib').is_in(list(ENVEDA)) & pl.col('adduct').is_in(list(allowed)))
    groups = []
    for subset, keys, lib, draws in [('S1', s1, 'enveda-np-examples', a.s1_draws), ('S2', s2, 'enveda-180', 1)]:
        by = {(k[0] if isinstance(k, tuple) else k): g for k, g in qrows.filter(pl.col('ingest_lib') == lib).partition_by('inchikey14', as_dict=True).items()}
        for k in keys:
            g = by.get(k)
            if g is None or not g.height:
                continue
            for d in range(draws):
                rng = np.random.default_rng(h(f'{k}|{d}') % 2**32)
                n = int(min(g.height, rng.choice(per_mol)))
                ids = sorted(rng.choice(g['row_id'].to_numpy(), n, replace=False).tolist())
                groups.append({'mid': f'{subset}_{k}_{d}', 'subset': subset, 'key': k, 'draw': d, 'rows': ids,
                               'smiles': g['normalized_smiles'][0], 'formula': g['molecular_formula'][0],
                               'polarities': sorted(set(g.filter(pl.col('row_id').is_in(ids))['ionization_mode'].to_list()))})
    groups.sort(key=lambda x: h(x['mid']))
    log(stage='queries', S1=len(s1), S2=len(s2), groups=len(groups))

    # ---------- libraries: production rule, minus evaluated identities' timsTOF rows ----------
    base = meta.filter(~(pl.col('inchikey14').is_in(list(evaluated)) & pl.col('ingest_lib').is_in(list(ENVEDA))))
    pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
           .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
    dist = ((pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.) - 30).abs()) if 'collision_energy_ev' in cols else pl.lit(0.)
    base = base.with_columns(pri.alias('priority'), dist.alias('distance')).sort(['priority', 'distance', 'row_id'])
    multi = base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(3)
    full_ids = base.group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(1)['row_id']
    cap_ids = full_ids.sample(min(CAP, len(full_ids)), seed=20261114) if len(full_ids) > CAP else full_ids
    multi = multi.sort('row_id'); del base; gc.collect()
    lib_rows = multi['row_id'].to_numpy()
    in_full = np.isin(lib_rows, full_ids.to_numpy()); in_cap = np.isin(lib_rows, cap_ids.to_numpy())
    log(stage='libraries', multi=len(lib_rows), full=int(in_full.sum()), cap=int(in_cap.sum()))

    # ---------- stream peaks for library rows and query rows ----------
    qids = np.asarray(sorted({r for g in groups for r in g['rows']}), np.int64)
    blocks = []; qpeaks = {}; offset = 0; pf = pq.ParquetFile(a.train)
    for batch in pf.iter_batches(batch_size=8192, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        n = len(batch)
        lo, hi = np.searchsorted(lib_rows, offset), np.searchsorted(lib_rows, offset+n)
        if hi > lo:
            b = batch.take(lib_rows[lo:hi]-offset)
            blocks.append(spectral_matrix(zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist())))
        lo, hi = np.searchsorted(qids, offset), np.searchsorted(qids, offset+n)
        if hi > lo:
            b = batch.take(qids[lo:hi]-offset)
            for rid, m, v, pm in zip(qids[lo:hi], b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
                qpeaks[int(rid)] = (m, v, pm)
        offset += n
    L = sparse.vstack(blocks, format='csr'); del blocks; gc.collect()
    assert L.shape[0] == len(lib_rows)
    LT = L.T.tocsr(); del L; gc.collect()
    ref_smiles = multi['normalized_smiles'].to_list(); ref_key14 = multi['inchikey14'].to_numpy()
    ref_formula = multi['molecular_formula'].to_numpy(); ref_pol = multi['ionization_mode'].to_numpy()
    ref_public = ~multi['ingest_lib'].is_in(list(ENVEDA)).to_numpy()
    qmeta = {r['row_id']: r for r in meta.filter(pl.col('row_id').is_in(qids.tolist())).select('row_id', 'adduct', 'ionization_mode').iter_rows(named=True)}
    del meta, multi; gc.collect()
    log(stage='peaks', library_nnz=int(LT.nnz), query_spectra=len(qpeaks))

    # ---------- class-3 support: fingerprints of library structures ----------
    uniq = {}
    for i, k in enumerate(ref_key14):
        uniq.setdefault(k, i)
    ukeys = list(uniq); ufps = []; ok = []
    raw_fp = fp.__wrapped__
    for k in ukeys:
        try:
            ufps.append(raw_fp(ref_smiles[uniq[k]])); ok.append(True)
        except Exception:
            ok.append(False)
    ukeys = [k for k, good in zip(ukeys, ok) if good]
    log(stage='fingerprints', structures=len(ukeys))

    load_structure_cache(a.cache)
    engine = FrozenEngine(a.assets, a.model)
    keycache = {}

    def ref_key(j):
        if j not in keycache:
            v = identity(ref_smiles[j]); keycache[j] = v
        return keycache[j]

    def neighbours(raw, keep):
        s = np.where(keep, raw, 0.); k = min(256, len(s))
        idx = np.argpartition(s, -k)[-k:]; idx = idx[np.argsort(-s[idx], kind='stable')]
        direct = {}; nb = []; seen = set()
        for j in idx:
            if s[j] <= 0:
                break
            ident = ref_key(int(j))
            if not ident or ident[0] in seen:
                continue
            seen.add(ident[0]); direct[ident[0]] = float(s[j])
            if len(nb) < 8:
                rep = ident[1] if Chem.MolFromSmiles(ident[1]) is not None else ref_smiles[j]
                nb.append((rep, float(s[j])**3))
        return nb, direct

    rows_out = []; partial = a.out/'harness_rows.partial.jsonl'; stream = partial.open('w')
    try:
        for gi, g in enumerate(groups, 1):
            if time.monotonic()-start > a.budget:
                log(stage='budget_stop', done=gi-1); break
            t0 = time.monotonic()
            truth = identity(g['smiles']); truth = truth[0] if truth else None
            if truth is None:
                continue
            # rows of the truth identity (raw key or metric alias with same formula)
            cand = np.flatnonzero((ref_key14 == g['key']) | (ref_formula == g['formula']))
            truth_rows = np.zeros(len(ref_key14), bool)
            truth_rows[[j for j in cand if ref_key14[j] == g['key'] or (ref_key(int(j)) or (None,))[0] == truth]] = True
            sims = np.asarray(DataStructs.BulkTanimotoSimilarity(raw_fp(g['smiles']), ufps)) if ufps else np.zeros(0)
            similar = {ukeys[i] for i in np.flatnonzero(sims >= .7)}
            sim_rows = np.isin(ref_key14, list(similar)) | truth_rows
            hide = {'class2': truth_rows, 'class3': sim_rows}
            eligible1 = g['subset'] == 'S1' and g['key'] in public
            if eligible1:
                hide['class1'] = np.zeros(len(ref_key14), bool)
            base_spectra = [{'molecule_id': g['mid'], 'adduct': qmeta[r]['adduct'], 'ionization_mode': qmeta[r]['ionization_mode'],
                             'precursor_mz': float(qpeaks[r][2]), 'ms2_mzs': list(qpeaks[r][0]), 'ms2_normalized_intensities': list(qpeaks[r][1])}
                            for r in g['rows']]
            for cond in ('clean', 'perturbed'):
                spectra = base_spectra if cond == 'clean' else perturb(base_spectra, h(g['mid']) % 2**32)
                masses = [neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra]
                mass = float(np.nanmedian(masses)) if np.isfinite(masses).any() else float('nan')
                if not np.isfinite(mass):
                    continue
                records = engine.candidates(engine.catalogue, mass)
                if not records:
                    continue
                cfp = []
                for r in records:
                    try:
                        cfp.append(fp(r['smiles']))
                    except Exception:
                        r['smiles'] = r['output_smiles']; cfp.append(fp(r['smiles']))
                keys = [r['key'] for r in records]
                in_cands = truth in keys
                truth_coconut = bool(in_cands and records[keys.index(truth)]['coconut'])
                strings = [r['smiles'] for r in records]
                extra = np.concatenate(list(engine.pool.map(fragment_chunk, [(strings[i:i+128], spectra) for i in range(0, len(strings), 128)])))
                Q = spectral_matrix((s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']) for s in spectra)
                raws = [(Q[i]@LT).toarray().ravel() for i in range(len(spectra))]
                pols = [s['ionization_mode'] for s in spectra]
                for lib, libmask in (('cap', in_cap), ('full', in_full), ('multi', np.ones(len(ref_key14), bool))):
                    for cls, hidden in hide.items():
                        keepbase = libmask & ~hidden
                        truth_in_lib = bool((libmask & truth_rows & ref_public).any()) if cls == 'class1' else False
                        analog = np.zeros(len(records)); library = np.zeros(len(records)); dmax = np.zeros(len(records)); direct_rows = []
                        for raw, pol in zip(raws, pols):
                            nb, direct = neighbours(raw, keepbase & (ref_pol == pol))
                            total = sum(w for _, w in nb)
                            if total:
                                for smi, w in nb:
                                    analog += w/total*np.asarray(DataStructs.BulkTanimotoSimilarity(fp(smi), cfp))
                            d = np.asarray([direct.get(k, 0.) for k in keys])
                            direct_rows.append(d); library += d; dmax = np.maximum(dmax, d)
                        for r, x, y in zip(records, analog/len(spectra), library/len(spectra)):
                            r['analog'] = float(x); r['library'] = float(y)
                        basef = pair_features(records, mass); X = np.c_[basef, extra].astype(np.float32)
                        rk = engine.model.predict(X, num_threads=2)
                        fusion = .25*rrf(basef[:, 0]) + .75*rrf(rk)
                        scorings = {'prod': fusion, 'override': fusion + 10.*(dmax >= TAU)*(1.+dmax)}
                        # Frozen consensus gate: require >=0.70 similarity in
                        # two query spectra. For a single spectrum, require a
                        # >=0.90 best hit and >=0.10 gap to the second hit.
                        # This rule is fixed before the new identity panel runs.
                        dmat = np.vstack(direct_rows) if direct_rows else np.zeros((0, len(records)))
                        support = (dmat >= .70).sum(axis=0)
                        single_strong = np.zeros(len(records), dtype=bool)
                        if dmat.shape[0] == 1 and len(records) > 1:
                            best = np.argsort(-dmax, kind='stable')
                            single_strong[best[0]] = dmax[best[0]] >= .90 and dmax[best[0]]-dmax[best[1]] >= .10
                        consensus = (support >= 2) | single_strong
                        scorings['consensus'] = fusion + 10.*consensus*(1.+dmax)
                        if lib == 'cap':
                            scorings.update(analog_only=basef[:, 0], ranker_only=rk)
                        if lib == 'full':
                            scorings.update({f'override_{t}': fusion + 10.*(dmax >= t)*(1.+dmax) for t in SENS})
                        for name, sc in scorings.items():
                            rr, rank = rr_of(sc, keys, truth)
                            row = {'mid': g['mid'], 'key': g['key'], 'subset': g['subset'], 'draw': g['draw'], 'cond': cond, 'cls': cls,
                                   'lib': lib, 'scoring': name, 'rr': rr, 'rank': rank, 'n_cand': len(records), 'n_spectra': len(spectra),
                                   'truth_in_cands': in_cands, 'truth_coconut': truth_coconut, 'truth_in_lib': truth_in_lib,
                                   'top_hit': float(dmax.max()) if len(dmax) else 0.}
                            rows_out.append(row); stream.write(json.dumps(row)+'\n')
                del extra, raws, records, cfp; gc.collect()
            stream.flush()
            if gi % 10 == 0:
                log(stage='progress', groups=gi, of=len(groups), sec_per_group=round(time.monotonic()-t0, 2))
    finally:
        stream.close(); engine.close()
    frame = pl.DataFrame(rows_out); frame.write_parquet(a.out/'harness_rows.parquet')
    summary = summarize(frame)
    summary.update({'seconds': time.monotonic()-start, 'groups': len(groups), 'S1_identities': len(s1), 'S2_identities': len(s2),
                    'library_sizes': {'multi': int(len(lib_rows)), 'full': int(in_full.sum()), 'cap': int(in_cap.sum())},
                    'tau_preregistered': TAU, 'pandas_imported': 'pandas' in sys.modules, 'test_labels_read': False})
    (a.out/'harness_summary.json').write_text(json.dumps(summary, indent=2)); log(stage='done')


def summarize(frame, boot=4000):
    """Identity-level means (draws averaged), paired bootstrap vs production V0."""
    out = {'variants': {}, 'deltas_vs_V0': {}, 'lb_proxy': {}}
    frame = frame.with_columns(rr_cov=pl.when(pl.col('cls') == 'class1').then(pl.col('rr')).otherwise(pl.col('rr')*pl.col('truth_coconut').cast(pl.Float64)),
                               top1=(pl.col('rank') == 1).fill_null(False).cast(pl.Float64),
                               top5=(pl.col('rank') <= 5).fill_null(False).cast(pl.Float64),
                               top25=pl.col('rank').is_not_null().cast(pl.Float64))
    ident = frame.group_by(['cond', 'subset', 'cls', 'lib', 'scoring', 'key']).agg(
        pl.col('rr').mean(), pl.col('rr_cov').mean(), pl.col('top1').mean(), pl.col('top5').mean(), pl.col('top25').mean(),
        pl.col('truth_in_cands').cast(pl.Float64).mean().alias('in_cands'), pl.col('truth_coconut').cast(pl.Float64).mean().alias('coconut'),
        pl.col('truth_in_lib').cast(pl.Float64).mean().alias('in_lib'))
    rng = np.random.default_rng(SEED)
    for (cond, subset, cls), part in ident.partition_by(['cond', 'subset', 'cls'], as_dict=True).items():
        base = part.filter((pl.col('lib') == 'cap') & (pl.col('scoring') == 'prod')).sort('key')
        if not base.height:
            continue
        bkeys = base['key'].to_list(); b = base['rr'].to_numpy(); n = len(b)
        draws = rng.integers(0, n, (boot, n))
        for (lib, scoring), v in part.partition_by(['lib', 'scoring'], as_dict=True).items():
            v = v.sort('key'); name = f'{cond}|{subset}|{cls}|{lib}|{scoring}'
            out['variants'][name] = {'n': v.height, **{c: float(v[c].mean()) for c in ['rr', 'rr_cov', 'top1', 'top5', 'top25', 'in_cands', 'coconut', 'in_lib']}}
            if v['key'].to_list() == bkeys and not (lib == 'cap' and scoring == 'prod'):
                d = v['rr'].to_numpy()-b; bs = d[draws].mean(1)
                out['deltas_vs_V0'][name] = {'delta_mrr': float(d.mean()), 'ci95': [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))],
                                             'top1_delta': float(v['top1'].mean()-base['top1'].mean()), 'wins': int((d > 0).sum()), 'losses': int((d < 0).sum())}
    for cond in ('clean', 'perturbed'):
        for lib, scoring in [('cap', 'prod'), ('cap', 'override'), ('full', 'prod'), ('full', 'override'), ('multi', 'override'), ('multi', 'prod'), ('multi', 'consensus')]:
            vals = {}
            for cls in SHARES:
                subset = 'S1' if cls == 'class1' else 'S2'   # class 2/3 test molecules lack public spectra, like S2
                sel = ident.filter((pl.col('cond') == cond) & (pl.col('subset') == subset) & (pl.col('cls') == cls) & (pl.col('lib') == lib) & (pl.col('scoring') == scoring))
                vals[cls] = float(sel['rr_cov'].mean()) if sel.height else None
            if all(v is not None for v in vals.values()):
                out['lb_proxy'][f'{cond}|{lib}|{scoring}'] = {'per_class_cov_adjusted': vals, 'mixture_28_20_52': sum(SHARES[c]*vals[c] for c in SHARES)}
    return out


if __name__ == '__main__':
    main()
