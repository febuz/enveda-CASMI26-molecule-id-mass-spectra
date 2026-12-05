"""Polars/Arrow port of the frozen numerical ranking contract, plus catalogue union.

No training and no labels in this module. Pure numerical functions and fragment
heuristics are packaged unchanged from the audited source. Raw output SMILES
are kept separate from feature SMILES for the official tautomer metric.
"""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import collections
import gc
import hashlib
import heapq
import json
import multiprocessing
import os
import time

import numpy as np
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
from scipy import sparse
from rdkit import Chem, DataStructs
import os
from rdkit.Chem.MolStandardize import rdMolStandardize
TAUT = rdMolStandardize.TautomerEnumerator()
from numeric_contract import (
    FEATURES, KNOWN_IDENTITIES, identity, fp, formula_mass, neutral_mass,
    spectral_matrix, pair_features, rrf,
)
from fragment_contract import NAMES, score

MODEL_SHA = 'e82e37753b61d1fc5a9ac1da665a25eac44fb7a97449e93ec30d9f0659a3c5ff'


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


@lru_cache(maxsize=200000)
def official_key(smiles):
    known = KNOWN_IDENTITIES.get(smiles)
    if known is not None:
        return known[0]
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        return None
    Chem.RemoveStereochemistry(molecule)
    return Chem.MolToInchiKey(TAUT.Canonicalize(molecule))[:14]


def load_structure_cache(root):
    """Load checksummed structure-only memoization; no query keys or predictions."""
    root=Path(root);manifest_path=root/'structure_cache_manifest.json'
    manifest=json.loads(manifest_path.read_text())
    assert manifest['status']=='passed_structure_cache' and not manifest['labels_read']
    assert not any(manifest[k] for k in ['query_ids_stored','query_peaks_stored','predictions_stored'])
    count=0;sample=[]
    for item in manifest['files']:
        path=root/item['file'];assert path.resolve().is_relative_to(root.resolve())
        assert digest(path)==item['sha256']
        frame=pl.read_parquet(path);assert frame.columns==['smiles','metric_key','canonical_smiles']
        assert frame.height==item['rows']
        raws=frame['smiles'].to_list();keys_l=frame['metric_key'].to_list();cans_l=frame['canonical_smiles'].to_list()
        if KNOWN_IDENTITIES:
            for raw,key,canonical in zip(raws,keys_l,cans_l):
                value=(key,canonical)
                if raw in KNOWN_IDENTITIES:assert KNOWN_IDENTITIES[raw]==value,'Structural cache conflicts with the original asset'
                KNOWN_IDENTITIES[raw]=value
        else:
            KNOWN_IDENTITIES.update(zip(raws,zip(keys_l,cans_l)))
        rng_s=np.random.default_rng(int.from_bytes(hashlib.sha256(item['sha256'].encode()).digest()[:8],'big'))
        k_s=min(32,len(raws))
        for idx_s in rng_s.choice(len(raws),size=k_s,replace=False):
            raw=raws[int(idx_s)]
            priority=-int.from_bytes(hashlib.sha256(raw.encode()).digest()[:8],'big')
            if len(sample)<32:heapq.heappush(sample,(priority,raw))
            elif priority>sample[0][0]:heapq.heapreplace(sample,(priority,raw))
        count+=frame.height
    for _,raw in sample:
        mol=Chem.MolFromSmiles(raw);assert mol is not None;Chem.RemoveStereochemistry(mol)
        canonical=TAUT.Canonicalize(mol)
        independent=(Chem.MolToInchiKey(canonical)[:14],Chem.MolToSmiles(canonical,isomericSmiles=False))
        assert independent==KNOWN_IDENTITIES[raw],'Independent structure-cache parity failed'
    identity.cache_clear()
    return {'entries':count,'manifest_sha256':digest(manifest_path),'key':'raw structure only','generic_miss_fallback':True,
            'independent_hashed_structure_checks':len(sample)}


_PCGEN_W = None
_GEN2048_W = None


def identity_chunk(strings):
    out = []
    for s in strings:
        v = identity(s)
        if v is not None and Chem.MolFromSmiles(v[1]) is None:
            v = (v[0], s)
        out.append(v)
    return out


def pubchem_fp_chunk(payload):
    global _PCGEN_W
    if _PCGEN_W is None:
        from rdkit.Chem import rdFingerprintGenerator
        _PCGEN_W = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    smiles_chunk, pr_arr, psum = payload
    pr = np.asarray(pr_arr, np.float32)
    sc = np.zeros(len(smiles_chunk), np.float32)
    unparsable = []
    gen = _PCGEN_W
    for i, s in enumerate(smiles_chunk):
        mm = Chem.MolFromSmiles(s)
        if mm is not None:
            on = list(gen.GetFingerprint(mm).GetOnBits())
            inter = float(pr[on].sum())
            sc[i] = inter / (psum + len(on) - inter + 1e-6)
        else:
            unparsable.append(i)
    return sc, unparsable


def candidate_fp_desc_chunk(strings):
    global _PCGEN_W, _GEN2048_W
    from rdkit.Chem import Descriptors, rdMolDescriptors, rdFingerprintGenerator
    if _PCGEN_W is None:
        _PCGEN_W = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=4096, includeChirality=False)
    if _GEN2048_W is None:
        _GEN2048_W = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=False)
    descs = np.zeros((len(strings), 10), np.float32)
    bits4096 = []
    g2, g4 = _GEN2048_W, _PCGEN_W
    for i, s in enumerate(strings):
        feature_smiles, fp_smiles = s if isinstance(s, (tuple, list)) else (s, s)
        m = Chem.MolFromSmiles(feature_smiles)
        if m is None:
            bits4096.append(())
            continue
        fp_m = m if fp_smiles == feature_smiles else (Chem.MolFromSmiles(fp_smiles) if isinstance(fp_smiles, str) else None)
        b2 = g2.GetFingerprint(m)
        bits4096.append(tuple(g4.GetFingerprint(fp_m).GetOnBits()) if fp_m is not None else ())
        descs[i] = [
            Descriptors.ExactMolWt(m), Descriptors.MolLogP(m), rdMolDescriptors.CalcTPSA(m),
            rdMolDescriptors.CalcNumHBD(m), rdMolDescriptors.CalcNumHBA(m), rdMolDescriptors.CalcNumRings(m),
            rdMolDescriptors.CalcNumRotatableBonds(m), rdMolDescriptors.CalcFractionCSP3(m),
            m.GetNumHeavyAtoms(), b2.GetNumOnBits() / 2048.0,
        ]
    return descs, bits4096


def fragment_chunk(payload):
    from fragment_contract import score_prepped, prep_spectra
    strings, spectra = payload
    prepped = prep_spectra(spectra)
    return np.stack([score_prepped(s, prepped) for s in strings]).astype(np.float32)


def reference_exclusion_chunk(payload):
    strings, signatures, excluded = payload
    keep = []
    for smiles in strings:
        molecule = Chem.MolFromSmiles(smiles)
        signature = tuple(sorted(collections.Counter(a.GetSymbol() for a in molecule.GetAtoms()
                                                     if a.GetAtomicNum() != 1).items())) if molecule else None
        value = identity(smiles) if signature is None or signature in signatures else None
        keep.append(not (value and value[0] in excluded))
    return np.asarray(keep, dtype=bool)


def query_groups(frame):
    result = []
    for group in frame.partition_by('molecule_id', maintain_order=True):
        rows = group.to_dicts()
        masses = [neutral_mass(r['precursor_mz'], r['adduct']) for r in rows]
        result.append((rows[0]['molecule_id'], float(np.nanmedian(masses)), rows))
    return sorted(result, key=lambda x: x[0])


def load_baseline_catalogue(assets):
    parts = []
    for name in ('training_candidate_catalog.parquet', 'coconut_catalog.parquet'):
        frame = pl.read_parquet(assets/name)
        if 'mass' not in frame.columns:
            frame = frame.with_columns(pl.Series('mass', [formula_mass(f) for f in frame['formula']]))
        if frame['mass'].null_count() or frame['mass'].is_nan().any():
            frame = frame.with_columns(pl.Series('mass', [m if m is not None and np.isfinite(m) else formula_mass(f)
                                                         for m, f in zip(frame['mass'], frame['formula'])]))
        if 'source' not in frame.columns:
            frame = frame.with_columns(pl.lit('coconut_cc0_2026_11' if 'coconut' in name else 'competition_training').alias('source'))
        parts.append(frame.select('smiles', pl.col('mass').cast(pl.Float64),
                                  (pl.col('source') == 'coconut_cc0_2026_11').alias('coconut')))
    frame = pl.concat(parts).filter(pl.col('mass').is_finite()).sort('mass', maintain_order=True)
    cache = assets/'canonical_candidates.parquet'
    if cache.exists():
        values = pl.read_parquet(cache, columns=['smiles', 'metric_key', 'canonical_smiles'])
        KNOWN_IDENTITIES.update({s: (k, c) for s, k, c in values.iter_rows() if isinstance(k, str)})
        identity.cache_clear()
    return frame


def build_expanded_cache(root, groups, out, ppm=30):
    """One label-blind pass over original shards; never use diagnostic target aliases."""
    out.mkdir(parents=True, exist_ok=True)
    intervals = []
    for _, mass, _ in sorted(groups, key=lambda x: x[1]):
        tol = max(.003, mass*ppm*1e-6)
        if intervals and mass-tol <= intervals[-1][1]:
            intervals[-1][1] = max(intervals[-1][1], mass+tol)
        else:
            intervals.append([mass-tol, mass+tol])
    starts, ends = np.asarray(intervals).T
    manifest = []
    for path in sorted(root.rglob('*_shard_*.parquet')):
        target = out/(path.parent.name+'_'+path.name)
        writer = None
        total = 0
        for batch in pq.ParquetFile(path).iter_batches(batch_size=65536, columns=['smiles', 'exact_mass']):
            frame = pl.from_arrow(batch).rename({'exact_mass': 'mass'})
            masses = frame['mass'].to_numpy()
            pos = np.searchsorted(starts, masses, side='right')-1
            keep = (pos >= 0) & np.isfinite(masses) & (masses <= ends[np.maximum(pos, 0)])
            frame = frame.filter(pl.Series(keep)).with_columns(
                pl.col('mass').cast(pl.Float64), pl.lit(path.parent.name == 'coconut').alias('coconut'))
            if frame.height:
                table = frame.to_arrow()
                if writer is None:
                    writer = pq.ParquetWriter(target, table.schema)
                writer.write_table(table)
                total += frame.height
        if writer is not None:
            writer.close()
            manifest.append({'file': target.name, 'rows': total, 'sha256': digest(target)})
        print(json.dumps({'expanded_shard': path.name, 'rows': total}), flush=True)
    (out/'cache_manifest.json').write_text(json.dumps({'label_inputs': False, 'ppm': ppm, 'files': manifest}, indent=2))
    return pl.concat([pl.read_parquet(out/m['file']) for m in manifest]).sort('mass', maintain_order=True)


class FrozenEngine:
    def __init__(self, assets, model_path, workers=None, load_references=True):
        import lightgbm as lgb
        self.assets = Path(assets)
        assert digest(model_path) == MODEL_SHA
        self.model = lgb.Booster(model_file=str(model_path))
        assert self.model.feature_name() == FEATURES+NAMES
        self.catalogue = load_baseline_catalogue(self.assets)
        if load_references:
            self.references = pl.read_parquet(self.assets/'references.parquet')
            self.library = sparse.load_npz(self.assets/'reference_spectra.npz')
            assert self.library.shape[0] == self.references.height
            self.reference_smiles = self.references['normalized_smiles'].to_list()
            self.polarities = np.array([s.casefold() for s in self.references['ionization_mode']])
            self.keep = np.ones(self.references.height, dtype=bool)
        else:
            self.references = None; self.library = None; self.reference_smiles = []; self.polarities = np.array([]); self.keep = np.ones(0, dtype=bool)
        self.workers = int(workers) if workers is not None else max(3, min(os.cpu_count() or 4, 8))
        self.pool = ProcessPoolExecutor(max_workers=self.workers, mp_context=multiprocessing.get_context('spawn'))

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)

    def exclude_validation(self, labels):
        excluded = set(labels['truth_key'])
        signatures = set()
        for smiles in labels['smiles']:
            mol = Chem.MolFromSmiles(smiles)
            signatures.add(tuple(sorted(collections.Counter(a.GetSymbol() for a in mol.GetAtoms()
                                                           if a.GetAtomicNum() != 1).items())))
        chunks = [(self.reference_smiles[i:i+512], signatures, excluded)
                  for i in range(0, len(self.reference_smiles), 512)]
        self.keep = np.concatenate(list(self.pool.map(reference_exclusion_chunk, chunks)))
        return {'evaluated_metric_identities': len(excluded), 'removed_reference_rows': int((~self.keep).sum()),
                'signature_source': 'Actual RDKit heavy-atom counts, not stored formula text'}

    def candidates(self, catalogue, mass, ppm=30):
        masses = catalogue['mass'].to_numpy()
        tol = max(.003, abs(mass)*ppm*1e-6)
        lo = int(np.searchsorted(masses, mass-tol))
        hi = int(np.searchsorted(masses, mass+tol, side='right'))
        if lo == hi:
            center = int(np.searchsorted(masses, mass))
            frame = catalogue.slice(max(0, center-50), min(100, catalogue.height-max(0, center-50)))
        else:
            frame = catalogue.slice(lo, hi-lo)
        strings = frame['smiles'].to_list()
        if 'metric_key' in frame.columns and 'canonical_smiles' in frame.columns:
            for s, mk, cs in zip(strings, frame['metric_key'].to_list(), frame['canonical_smiles'].to_list()):
                if s not in KNOWN_IDENTITIES and isinstance(mk, str) and isinstance(cs, str):
                    KNOWN_IDENTITIES[s] = (mk, cs)
        unknown = list(dict.fromkeys(s for s in strings if s not in KNOWN_IDENTITIES))
        if unknown:
            chunks = [unknown[i:i+64] for i in range(0, len(unknown), 64)]
            for chunk, values in zip(chunks, self.pool.map(identity_chunk, chunks)):
                for s, value in zip(chunk, values):
                    if value:
                        KNOWN_IDENTITIES[s] = value
        bykey = {}
        for smi, coco in zip(strings, frame['coconut'].to_list()):
            value = KNOWN_IDENTITIES.get(smi)
            if value is None:
                value = identity(smi)
                if value is None:
                    continue
            key, feature_smiles = value
            rec = bykey.get(key)
            if rec is None:
                bykey[key] = {'key': key, 'smiles': feature_smiles,
                              'output_smiles': smi, 'coconut': bool(coco)}
            elif coco:
                rec['coconut'] = True
        return sorted(bykey.values(), key=lambda r: r['key'])

    def neighbours(self, spectra):
        queries = spectral_matrix((r['ms2_mzs'], r['ms2_normalized_intensities'], r['precursor_mz']) for r in spectra)
        summaries = []
        for i, row in enumerate(spectra):
            scores = (queries[i]@self.library.T).toarray().ravel()
            scores[~(self.keep & (self.polarities == row['ionization_mode'].casefold()))] = 0
            k = min(256, len(scores))
            indices = np.argpartition(scores, -k)[-k:]
            indices = indices[np.argsort(-scores[indices], kind='stable')]
            direct = {}
            neighbours = []
            seen = set()
            for j in indices:
                if scores[j] <= 0:
                    break
                ident = identity(self.reference_smiles[j])
                if not ident or ident[0] in seen:
                    continue
                seen.add(ident[0])
                direct[ident[0]] = float(scores[j])
                if len(neighbours) < 8:
                    representation=ident[1]
                    if Chem.MolFromSmiles(representation) is None:
                        representation=self.reference_smiles[j]
                        assert Chem.MolFromSmiles(representation) is not None,'Invalid raw reference structure'
                    neighbours.append((representation, float(scores[j])**3))
            summaries.append((neighbours, direct))
        return summaries

    def rank(self, records, mass, spectra, summaries):
        if not records:
            raise ValueError('No valid candidate structures')
        candidate_fp = []
        for record in records:
            try:
                bits = fp(record['smiles'])
            except Exception:
                # The audited feature serializer omits isomeric information.
                # Rare canonical strings then fail a RDKit parse roundtrip.
                # Use the valid raw representative; retain its metric identity.
                if Chem.MolFromSmiles(record['smiles']) is not None:
                    raise
                record['smiles'] = record['output_smiles']
                record['feature_representation_fallback'] = True
                bits = fp(record['smiles'])
            candidate_fp.append(bits)
        analogue = np.zeros(len(records))
        library = np.zeros(len(records))
        for neighbours, direct in summaries:
            total = sum(w for _, w in neighbours)
            if total:
                for smiles, weight in neighbours:
                    analogue += weight/total*np.asarray(DataStructs.BulkTanimotoSimilarity(fp(smiles), candidate_fp))
            library += [direct.get(r['key'], 0.) for r in records]
        for record, a, b in zip(records, analogue/len(spectra), library/len(spectra)):
            record.update(analog=float(a), library=float(b))
        base = pair_features(records, mass)
        strings = [r['smiles'] for r in records]
        chunks = [(strings[i:i+128], spectra) for i in range(0, len(strings), 128)]
        extra = np.concatenate(list(self.pool.map(fragment_chunk, chunks)))
        X = np.c_[base, extra].astype(np.float32)
        ranker = self.model.predict(X, num_threads=2)
        fusion = .25*rrf(base[:, 0])+.75*rrf(ranker)
        order = np.argsort(-fusion, kind='stable')
        result = []
        seen = set()
        # Retain raw representatives; recompute the independent official metric.
        for index in order:
            record = records[int(index)]
            key = official_key(record['output_smiles'])
            assert key == record['key'], 'Source representative failed independent official metric check'
            if key in seen:
                continue
            seen.add(key)
            result.append(record['output_smiles'])
            if len(result) == 25:
                break
        return result, X, fusion

    def infer(self, queries, out, expanded=None, budget=26000):
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        groups = query_groups(queries)
        catalogues = {'baseline': self.catalogue}
        if expanded is not None:
            catalogues['expanded'] = pl.concat([self.catalogue, expanded]).sort('mass', maintain_order=True)
        predictions = {name: [] for name in catalogues}
        started = time.monotonic()
        audit = []
        for number, (mid, mass, spectra) in enumerate(groups, 1):
            if time.monotonic()-started > budget:
                raise TimeoutError('Research inference budget exceeded; no production file promoted')
            summaries = self.neighbours(spectra)
            row = {'molecule_id': mid}
            for name, catalogue in catalogues.items():
                records = self.candidates(catalogue, mass)
                guesses, features, fusion = self.rank(records, mass, spectra, summaries)
                predictions[name].append({'molecule_id': mid, 'smiles': ';'.join(guesses)})
                row[name+'_candidates'] = len(records)
                row[name+'_feature_roundtrip_fallbacks'] = sum(r.get('feature_representation_fallback',False) for r in records)
                if name == 'expanded':
                    panels = out/'candidate_panels';panels.mkdir(exist_ok=True)
                    panel = pl.DataFrame({'molecule_id': [mid]*len(records),
                        'candidate_key': [r['key'] for r in records],
                        'raw_smiles': [r['output_smiles'] for r in records],
                        'feature_smiles': [r['smiles'] for r in records],
                        'frozen_fusion_score': fusion})
                    panel = panel.with_columns([pl.Series(feature, features[:, i]) for i, feature in enumerate(FEATURES+NAMES)])
                    panel.write_parquet(panels/(mid+'.parquet'))
            audit.append(row)
            if number % 8 == 0:
                print(json.dumps({'molecules': number, 'total': len(groups), 'seconds': time.monotonic()-started}), flush=True)
            gc.collect()
        for name, rows in predictions.items():
            pl.DataFrame(rows).write_csv(out/(name+'_submission.csv'))
        (out/'inference_receipt.json').write_text(json.dumps({'seconds': time.monotonic()-started,
            'molecules': len(groups), 'feature_order': FEATURES+NAMES, 'model_sha256': MODEL_SHA,
            'pandas_imported': 'pandas' in __import__('sys').modules, 'queries': audit}, indent=2))
        return predictions


_FSFP_GENS = None


def fsfp_bits_chunk(payload):
    """Parallel RDKit 2026.03.3 multi-family fingerprint extraction (16551 raw -> 10226 fp_bits indices)."""
    global _FSFP_GENS
    from rdkit import Chem
    from rdkit.Chem import rdFingerprintGenerator as _rfg, MACCSkeys as _maccs
    if _FSFP_GENS is None:
        _FSFP_GENS = (
            _rfg.GetMorganGenerator(radius=2, fpSize=4096),
            _rfg.GetMorganGenerator(radius=3, fpSize=4096),
            _rfg.GetMorganGenerator(radius=2, fpSize=2048, atomInvariantsGenerator=_rfg.GetMorganFeatureAtomInvGen()),
            _rfg.GetRDKitFPGenerator(fpSize=2048, maxPath=6),
            _rfg.GetAtomPairGenerator(fpSize=2048),
            _rfg.GetTopologicalTorsionGenerator(fpSize=2048),
        )
    smiles_list, fp_bits_idx = payload
    idx = np.asarray(fp_bits_idx, dtype=np.int64)
    out = np.zeros((len(smiles_list), len(idx)), dtype=np.float32)
    valid = np.zeros(len(smiles_list), dtype=bool)
    gens = _FSFP_GENS
    for i, s in enumerate(smiles_list):
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            continue
        parts = [g.GetFingerprintAsNumPy(m).astype(np.uint8) for g in gens]
        parts.append(np.array(list(_maccs.GenMACCSKeys(m)), dtype=np.uint8))
        raw = np.concatenate(parts)
        out[i] = raw[idx].astype(np.float32)
        valid[i] = True
    return out, valid
