"""V5b candidate = V4 + public final-layer prior bundle: z(fusion) + 0.15*pop + 0.12*spectral-library-depositor + 0.12*natural-product flag.
(src_mask bit 1 = PubChem spectral-library depositor; np bits COCONUT/LOTUS/NPAtlas; pool_* arrays aligned with pool_popularity.csv rows.)
Based on V5: score = z(fusion) + W_POP*pop, library-hit override on top.

pop = ln(1+PubChem substance records)+ln(1+PubMed articles) from dmitriigluzdov/casmi26-pubchem-popularity-prior
(pool_popularity.csv, training structures + COCONUT keyed by the scorer InChIKey14). W_POP = 0.15 as in the public pipeline.
The prior is biased towards documented library molecules, so it is decided by the leaderboard (pre-registered window).

V4 description follows.

Pre-registered from the class harness (docs/AUDIT_2026-11-19.rst): library =
up to 3 spectra per (identity, polarity) built at runtime from train.parquet with
the production priority rule; override promotes in-window candidates whose best
direct library cosine >= 0.7. Execution safety comes from competition_safe_inference
(key recomputation, dedup, degraded path). Optional --parity runs the original
120k engine on the first molecules and checks the LT-neighbour code path
reproduces it exactly before the V4 run.
"""
from pathlib import Path
import argparse, csv, gc, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from scipy import sparse
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors
from numeric_contract import identity, spectral_matrix, neutral_mass
from polars_catalogue_inference import official_key, load_structure_cache, digest
from competition_safe_inference import SafeEngine, prepare_queries

TAU = 0.7
W_POP = 0.15
W_SPEC = 0.12
W_NP = 0.12
POP = {}
SPEC = {}
NPF = {}


def build_multi_library(train, per_group=3):
    cols = ['ingest_lib', 'normalized_smiles', 'inchikey14', 'ionization_mode']
    schema = pq.read_schema(train).names
    has_ce = 'collision_energy_ev' in schema
    meta = pl.read_parquet(train, columns=cols+(['collision_energy_ev'] if has_ce else [])).with_row_index('row_id')
    meta = meta.with_columns(pl.col('row_id').cast(pl.Int64), pl.col('ionization_mode').cast(pl.String).str.to_lowercase())
    if has_ce and isinstance(meta.schema['collision_energy_ev'], (pl.List, pl.Array)):
        meta = meta.with_columns(pl.col('collision_energy_ev').list.mean())
    pri = (pl.when(pl.col('ingest_lib') == 'enveda-np-examples').then(0).when(pl.col('ingest_lib') == 'enveda-180').then(1)
           .when(pl.col('ingest_lib') == 'pluskal_ms2').then(2).otherwise(3))
    dist = (pl.col('collision_energy_ev').cast(pl.Float64, strict=False).fill_null(30.)-30).abs() if has_ce else pl.lit(0.)
    lib = (meta.with_columns(pri.alias('p'), dist.alias('d')).sort(['p', 'd', 'row_id'])
           .group_by(['inchikey14', 'ionization_mode'], maintain_order=True).head(per_group).sort('row_id'))
    del meta; gc.collect()
    rows = lib['row_id'].to_numpy(); blocks = []; offset = 0
    for batch in pq.ParquetFile(train).iter_batches(batch_size=8192, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
        lo, hi = np.searchsorted(rows, offset), np.searchsorted(rows, offset+len(batch))
        if hi > lo:
            b = batch.take(rows[lo:hi]-offset)
            blocks.append(spectral_matrix(zip(b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist())))
        offset += len(batch)
    L = sparse.vstack(blocks, format='csr'); assert L.shape[0] == lib.height
    return lib['normalized_smiles'].to_list(), np.array([s.casefold() for s in lib['ionization_mode'].to_list()]), L.T.tocsr()


class V4Engine(SafeEngine):
    """Same candidates/ranker as production; neighbours over a transposed library; optional override."""

    def use_library(self, smiles, polarities, LT, tau):
        self.reference_smiles = smiles; self.polarities = polarities; self.LT = LT
        self.keep = np.ones(len(smiles), bool); self.tau = tau

    def neighbours(self, spectra):  # verbatim FrozenEngine.neighbours, but q @ LT (precomputed CSR)
        queries = spectral_matrix((r['ms2_mzs'], r['ms2_normalized_intensities'], r['precursor_mz']) for r in spectra)
        summaries = []
        for i, row in enumerate(spectra):
            scores = (queries[i]@self.LT).toarray().ravel()
            scores[~(self.keep & (self.polarities == row['ionization_mode'].casefold()))] = 0
            k = min(256, len(scores)); indices = np.argpartition(scores, -k)[-k:]
            indices = indices[np.argsort(-scores[indices], kind='stable')]
            direct = {}; nb = []; seen = set()
            for j in indices:
                if scores[j] <= 0:
                    break
                ident = identity(self.reference_smiles[j])
                if not ident or ident[0] in seen:
                    continue
                seen.add(ident[0]); direct[ident[0]] = float(scores[j])
                if len(nb) < 8:
                    rep = ident[1]
                    if Chem.MolFromSmiles(rep) is None:
                        rep = self.reference_smiles[j]; assert Chem.MolFromSmiles(rep) is not None
                    nb.append((rep, float(scores[j])**3))
            summaries.append((nb, direct))
        return summaries

    def rank(self, records, mass, spectra, summaries):
        result, X, fusion = super().rank(records, mass, spectra, summaries)
        if not np.isfinite(self.tau):
            return result, X, fusion
        dmax = np.zeros(len(records))
        for _, direct in summaries:
            dmax = np.maximum(dmax, [direct.get(r['key'], 0.) for r in records])
        z = (fusion-fusion.mean())/(fusion.std()+1e-9)
        pop = np.asarray([POP.get(r['key'], 0.) for r in records])
        spec = np.asarray([SPEC.get(r['key'], 0.) for r in records]); npf = np.asarray([NPF.get(r['key'], 0.) for r in records])
        score = z + W_POP*pop + W_SPEC*spec + W_NP*npf + 10.*(dmax >= self.tau)*(1.+dmax)   # bundle <= ~3.3 < 10: override stays on top
        self.pop_hits = getattr(self, 'pop_hits', 0) + int((pop > 0).sum()); self.pop_cands = getattr(self, 'pop_cands', 0) + len(pop)
        out = []; seen = set()
        for index in np.argsort(-score, kind='stable'):
            record = records[int(index)]; key = official_key(record['output_smiles'])
            assert key == record['key']
            if key in seen:
                continue
            seen.add(key); out.append(record['output_smiles'])
            if len(out) == 25:
                break
        self.overrides = getattr(self, 'overrides', 0) + int((dmax >= self.tau).any())
        return out, X, score


def main():
    p = argparse.ArgumentParser()
    for n in ['train', 'test', 'assets', 'model', 'cache', 'out']:
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--parity', type=int, default=0); p.add_argument('--budget', type=float, default=28000)
    p.add_argument('--pop', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); start = time.monotonic()
    q, input_repairs = prepare_queries(a.test); expected = set(q['molecule_id']); load_structure_cache(a.cache)
    pt = pl.read_csv(a.pop, columns=['inchikey14', 'pop'], schema_overrides={'inchikey14': pl.String, 'pop': pl.Float64})
    POP.update({k: float(v) for k, v in pt.drop_nulls().group_by('inchikey14').agg(pl.col('pop').max()).iter_rows()})
    mask = np.load(a.pop.parent/'pool_src_mask.npy', mmap_mode='r'); npb = np.load(a.pop.parent/'pool_np.npy', mmap_mode='r')
    assert len(mask) == len(npb) == pt.height, f'pool arrays not aligned with pool_popularity.csv: {len(mask)} {len(npb)} {pt.height}'
    keys = pt['inchikey14'].to_list()
    for k, m_, n_ in zip(keys, np.asarray(mask), np.asarray(npb)):
        if k is None:
            continue
        if int(m_) & 1:
            SPEC[k] = 1.
        if int(n_) != 0:
            NPF[k] = 1.
    engine = V4Engine(a.assets, a.model); report = {'parity': None}
    groups = sorted(q.partition_by('molecule_id', maintain_order=True), key=lambda g: g['molecule_id'][0])
    try:
        if a.parity:  # original 120k engine vs LT code path on the same library, override off
            original = []
            for g in groups[:a.parity]:
                spectra = g.to_dicts(); mass = float(np.median([neutral_mass(r['precursor_mz'], r['adduct']) for r in spectra]))
                recs = engine.candidates(engine.catalogue, mass); original.append(SafeEngine.rank(engine, recs, mass, spectra, SafeEngine.neighbours(engine, spectra))[0])
            engine.use_library(engine.reference_smiles, engine.polarities, engine.library.T.tocsr(), float('inf'))
            same = []
            for g, ref in zip(groups[:a.parity], original):
                spectra = g.to_dicts(); mass = float(np.median([neutral_mass(r['precursor_mz'], r['adduct']) for r in spectra]))
                recs = engine.candidates(engine.catalogue, mass); same.append(engine.rank(recs, mass, spectra, engine.neighbours(spectra))[0] == ref)
            report['parity'] = {'molecules': len(same), 'identical_top25': int(sum(same)),
                                'passed': len(same) == a.parity and all(same)}
            print(json.dumps(report['parity']), flush=True)
            if not report['parity']['passed']:
                raise RuntimeError('Frozen production parity failed; refusing to generate V4 output')
        smiles, pols, LT = build_multi_library(a.train); engine.use_library(smiles, pols, LT, TAU); gc.collect()
        print(json.dumps({'library_rows': len(smiles), 'nnz': int(LT.nnz), 'seconds': time.monotonic()-start}), flush=True)
        tmp = a.out/'submission.pending.csv'; rows = []; degraded_n = 0
        with tmp.open('w', newline='') as stream:
            w = csv.DictWriter(stream, fieldnames=['molecule_id', 'smiles']); w.writeheader()
            for g in groups:
                mid = g['molecule_id'][0]; spectra = g.to_dicts()
                masses = [neutral_mass(r['precursor_mz'], r['adduct']) for r in spectra]; valid = [v for v in masses if np.isfinite(v) and v > 0]
                if not valid:
                    raise ValueError('All adducts unparseable for '+mid)
                mass = float(np.median(valid)); records = engine.candidates(engine.catalogue, mass); summaries = engine.neighbours(spectra)
                if time.monotonic()-start > a.budget:  # degraded path mirrors production fallback
                    degraded_n += 1; score = np.zeros(len(records))
                    for _, direct in summaries:
                        score += [direct.get(r['key'], 0.) for r in records]
                    exact_mass = np.asarray([abs(float(rdMolDescriptors.CalcExactMolWt(
                        Chem.MolFromSmiles(r['output_smiles']))) - mass) for r in records])
                    order = sorted(range(len(records)), key=lambda i: (-score[i], exact_mass[i], i))
                    guesses = [records[i]['output_smiles'] for i in order[:25]]
                else:
                    guesses = engine.rank(records, mass, spectra, summaries)[0]
                keys = [official_key(s) for s in guesses]
                assert None not in keys and len(keys) == len(set(keys)) and 1 <= len(keys) <= 25
                w.writerow({'molecule_id': mid, 'smiles': ';'.join(guesses)}); stream.flush(); rows.append(mid)
                if len(rows) % 25 == 0:
                    print(json.dumps({'molecules': len(rows), 'seconds': time.monotonic()-start}), flush=True)
                del records, summaries; gc.collect()
        reread = pl.read_csv(tmp, schema_overrides={'molecule_id': pl.String, 'smiles': pl.String})
        assert reread.height == len(expected) and set(reread['molecule_id']) == expected and not reread['smiles'].null_count()
        tmp.replace(a.out/'submission.csv')
        report.update({'status': 'passed', 'version': '2026-11-19.v5b_v4_plus_prior_bundle.v1', 'w_pop': W_POP, 'w_spec': W_SPEC, 'w_np': W_NP, 'spec_keys': len(SPEC), 'np_keys': len(NPF), 'pop_table_keys': len(POP), 'pop_coverage_candidates': getattr(engine, 'pop_hits', 0)/max(1, getattr(engine, 'pop_cands', 1)), 'molecules': len(expected), 'spectra': q.height,
                       'library_rows': len(smiles), 'tau': TAU, 'molecules_with_override': getattr(engine, 'overrides', 0),
                       'degraded_molecules': degraded_n, 'input_repairs': input_repairs, 'chemistry_repairs': len(engine.repairs),
                       'parity_passed': bool(report['parity'] and report['parity']['passed']),
                       'frozen_model_sha256': digest(a.model), 'submission_sha256': digest(a.out/'submission.csv'),
                       'pandas_imported': 'pandas' in sys.modules, 'seconds': time.monotonic()-start,
                       'predicted_public_lb_window': [0.243, 0.403], 'hidden_rerun_passed': False})
        (a.out/'submission_audit.json').write_text(json.dumps(report, indent=2)); print(json.dumps(report, indent=2), flush=True)
    finally:
        engine.close()


if __name__ == '__main__':
    main()
