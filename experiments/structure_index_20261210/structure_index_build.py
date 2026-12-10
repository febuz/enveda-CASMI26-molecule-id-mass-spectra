#!/usr/bin/env python3
"""T1 `structure_index` + L4 `structure_embeddings` for the own PubChem layer (DATAMODEL_V1 §3 T1, §6 L4, §7 item 2).

Claude, 10 December 2026 (owner: "GPU's benutten voor grotere en betere dataset, volgens het datamodel van de paper").
node2: RDKit in a CPU process pool, the L2_tims structure tower on GPU. No pandas.

Per source row of casmi26-own-pubchem (pubchem_own_XXXX.parquet, 50-Da mass bands):
* identity (DATAMODEL_V1 §1): representation_key = sha256(canonical isomeric SMILES), metric_key = IK14 after
  RemoveStereochemistry -> canonical tautomer (the metric's order, identical to the scorer's features.structure),
  ik14_std = the layer's ik14, formula, exact_mass (of the standardised parent);
* the scorer's candidate fingerprint (Morgan r2, 2048 bits, packed to 256 bytes) and its structure embedding
  emb = encode_molecules(fp) (256-d, L2-normalised, float16) from tb_scorer.pt; model_sha256 in every shard;
* provenance: source_id, source_sha256 (of the shard file), source_row_id; status / error per row (failed rows stay).
Atomic per-shard checkpoints (write tmp, rename, then a .done.json with sha256 and counts); a rerun skips finished shards.
The run manifest (T7) lists every shard with its sha256, the inputs, the code sha256 and the software versions.

Usage: structure_index_build.py --layer DIR --bundle TB_SCORER_DIR --out DIR [--workers 48] [--device cuda:0]
                                [--limit N (smoke: first N rows of the first shard)] [--shards 0050,0100]
"""
import argparse, hashlib, importlib.util, json, os, platform, sys, time
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq

T0 = time.monotonic()


def log(**k):
    print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), flush=True)


def sha_file(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _work(chunk):
    """chunk: list of (row_id, smiles). Returns parallel lists. RDKit is imported per worker (spawn)."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    g = globals()
    if '_TE' not in g:
        g['_TE'] = rdMolStandardize.TautomerEnumerator(); g['_GEN'] = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    out = []
    for rid, s in chunk:
        try:
            mol = Chem.MolFromSmiles(str(s))
            if mol is None:
                raise ValueError('Invalid structure')
            iso = Chem.MolToSmiles(mol)   # canonical isomeric SMILES (stereo kept) -> representation_key
            rep = hashlib.sha256(iso.encode()).hexdigest()
            Chem.RemoveStereochemistry(mol)
            mol = g['_TE'].Canonicalize(mol)
            key = Chem.MolToInchiKey(mol)[:14]
            if not key:
                raise ValueError('No InChIKey')
            fp = g['_GEN'].GetFingerprintAsNumPy(mol).astype(np.uint8)
            out.append((rid, rep, key, Chem.MolToSmiles(mol), rdMolDescriptors.CalcMolFormula(mol), float(rdMolDescriptors.CalcExactMolWt(mol)),
                        np.packbits(fp).tobytes(), 'ok', None))
        except Exception as e:   # the row stays, with its error (T1: one row per source record, also on failure)
            out.append((rid, None, None, None, None, None, None, 'error', f'{type(e).__name__}: {str(e)[:120]}'))
    return out


def load_tower(bundle, device):
    import torch
    d = Path(bundle)
    for name, mod in (('tb_features.py', 'features'), ('tb_model.py', 'l2tims_model')):
        spec = importlib.util.spec_from_file_location(mod, d / name); m = importlib.util.module_from_spec(spec); sys.modules[mod] = m; spec.loader.exec_module(m)
    cfg = json.loads((d / 'tb_config.json').read_text())
    model = sys.modules['l2tims_model'].SpectrumCandidateModel(cfg).to(device)
    model.load_state_dict(torch.load(d / 'tb_scorer.pt', map_location=device, weights_only=True)['state_dict']); model.eval()
    return model, cfg


def encode(model, packed, device, batch=65536):
    import torch
    embs = []
    with torch.inference_mode():
        for i in range(0, len(packed), batch):
            fp = np.unpackbits(np.frombuffer(b''.join(packed[i:i + batch]), np.uint8).reshape(-1, 256), axis=1)
            embs.append(model.encode_molecules(torch.as_tensor(fp, device=device, dtype=torch.float32)).half().cpu().numpy())
    return np.concatenate(embs) if embs else np.zeros((0, 256), np.float16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layer', type=Path, required=True); ap.add_argument('--bundle', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=48); ap.add_argument('--device', default='cuda:0'); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--shards', default=''); ap.add_argument('--chunk', type=int, default=2000)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    import rdkit, torch
    model, cfg = load_tower(a.bundle, a.device); model_sha = sha_file(a.bundle / 'tb_scorer.pt')
    shards = sorted(a.layer.glob('pubchem_own_*.parquet'))
    if a.shards:
        keep = set(a.shards.split(',')); shards = [s for s in shards if s.stem.split('_')[-1] in keep]
    if a.limit:
        shards = shards[:1]
    man = {'table': 'structure_index', 'datamodel': 'docs/DATAMODEL_V1_2026-12-07.md §3 T1 + §6 L4', 'key_level': 'representation_key',
           'track_tags': ['A'], 'source_id': 'source:casmi26-own-pubchem', 'layer': str(a.layer), 'bundle': str(a.bundle), 'model_sha256': model_sha,
           'code_sha256': sha_file(__file__), 'versions': {'python': platform.python_version(), 'rdkit': rdkit.__version__, 'torch': torch.__version__,
           'polars': pl.__version__, 'pyarrow': pa.__version__}, 'fingerprint': 'Morgan r2 2048 after RemoveStereochemistry + canonical tautomer (tb_features.structure)',
           'embedding': f'encode_molecules, {cfg["embedding"]}-d, L2-normalised, float16', 'limit': a.limit, 'shards': []}
    log(stage='start', shards=len(shards), workers=a.workers, rdkit=rdkit.__version__, device=a.device, model_sha256=model_sha[:16])
    with get_context('spawn').Pool(a.workers) as pool:
        for sp in shards:
            tag = sp.stem.split('_')[-1]; dst = a.out / f'structure_index_{tag}.parquet'; done = a.out / f'structure_index_{tag}.done.json'
            if done.exists() and not a.limit:
                man['shards'].append(json.loads(done.read_text())); log(stage='skip', shard=tag); continue
            t1 = time.monotonic(); src_sha = sha_file(sp)
            src = pl.read_parquet(sp, columns=['cid', 'ik14', 'mono_mass', 'n_cids', 'pop', 'smiles'])
            if a.limit:
                src = src.head(a.limit)
            smi = src['smiles'].to_list(); items = list(enumerate(smi))
            res = []
            for part in pool.imap(_work, [items[i:i + a.chunk] for i in range(0, len(items), a.chunk)], chunksize=1):
                res.extend(part)
            res.sort(key=lambda r: r[0])
            ok = [i for i, r in enumerate(res) if r[7] == 'ok']
            emb = encode(model, [res[i][6] for i in ok], a.device)
            E = np.zeros((len(res), emb.shape[1] if len(emb) else 256), np.float16); E[ok] = emb
            t = pa.table({
                'representation_key': [r[1] for r in res], 'metric_key': [r[2] for r in res], 'ik14_std': src['ik14'].to_list(),
                'standard_smiles': [r[3] for r in res], 'source_smiles': smi, 'formula': [r[4] for r in res], 'exact_mass': pa.array([r[5] for r in res], pa.float64()),
                'layer_mono_mass': src['mono_mass'].cast(pl.Float64).to_list(), 'cid': src['cid'].to_list(), 'n_cids': src['n_cids'].to_list(), 'pop': src['pop'].to_list(),
                'fp2048_packed': pa.array([r[6] for r in res], pa.binary(256)),
                'emb': pa.FixedSizeListArray.from_arrays(pa.array(E.reshape(-1), pa.float16()), E.shape[1]),
                'status': [r[7] for r in res], 'error': [r[8] for r in res],
                'source_id': ['source:casmi26-own-pubchem'] * len(res), 'source_sha256': [src_sha] * len(res), 'source_row_id': pa.array(range(len(res)), pa.uint64()),
                'mass_band': [tag] * len(res), 'model_sha256': [model_sha] * len(res)})
            tmp = dst.with_suffix('.parquet.tmp'); pq.write_table(t, tmp, compression='zstd'); os.replace(tmp, dst)
            rec = {'shard': tag, 'file': dst.name, 'sha256': sha_file(dst), 'rows': len(res), 'ok': len(ok), 'errors': len(res) - len(ok),
                   'unique_metric_keys': len({r[2] for r in res if r[2]}), 'source_file': sp.name, 'source_sha256': src_sha, 'seconds': round(time.monotonic() - t1, 1)}
            if not a.limit:
                tmpd = done.with_suffix('.tmp'); tmpd.write_text(json.dumps(rec)); os.replace(tmpd, done)
            man['shards'].append(rec); log(stage='shard', **rec)
    man['rows'] = sum(s['rows'] for s in man['shards']); man['ok'] = sum(s['ok'] for s in man['shards']); man['seconds'] = round(time.monotonic() - T0, 1)
    (a.out / ('manifest_smoke.json' if a.limit else 'manifest.json')).write_text(json.dumps(man, indent=1))
    log(stage='done', rows=man['rows'], ok=man['ok'], seconds=man['seconds'])


if __name__ == '__main__':
    main()
