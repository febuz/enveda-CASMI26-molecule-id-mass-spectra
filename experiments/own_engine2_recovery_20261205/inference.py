"""Engine-2 inference (Claude, 05-12; issue #56; takes over gemini's contract part after gemini closed out at bus #1709).

run_engine2(test_parquet, out_csv, assets) -> dict reads the CURRENT test file at run time (hidden rerun safe) and reranks the
main driver's own deployable candidate panel (molecule_detail.jsonl: smiles60/keys60, i.e. permitted catalogue/PubChem
candidates of this run) with the frozen engine-2 ranker. Pre-registered in PREREGISTRATION_ENGINE2_INFERENCE.md:
  * candidates = the main panel's top 60 (no new sources); fingerprints are recomputed from SMILES with
    recovered_prepare.common.own_structure and the prepared fp_bits mask (no competitor arrays, bounded per query);
  * library-locked molecules: engine 2 abstains (its list = the main top 25), as does a query whose adduct has no mass;
  * output: >= 25 (up to 40) unique metric keys when the panel has them, ties by main rank, deterministic;
  * the query view group, merge and query mass are ranker.py's definitions (same functions imported).
Assets: models (dir with single.pt, merged.pt, bit_prior.npy), ranker (ranker.txt), fp_bits (fp_bits.npy),
main_detail (molecule_detail.jsonl of the main driver). Any invalid/missing asset or schema is an error. No pandas.
"""
from __future__ import annotations
import csv, json, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runtime_contract import FEATURE_NAMES, engine2_candidate_features
from recovered_prepare.common import ADDUCTS, own_instrument, own_energy, own_peaks, own_sha, own_structure
import ranker as R

KEEP, MIN_KEYS = 40, 25
REQUIRED = ('molecule_id', 'precursor_mz', 'adduct', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities')


def _read_test(path):
    import pyarrow.parquet as pq
    names = pq.read_schema(path).names
    missing = [c for c in REQUIRED if c not in names]
    if missing:
        raise ValueError(f'test parquet lacks {missing}')
    inst = 'instrument_type' if 'instrument_type' in names else 'instrument' if 'instrument' in names else None
    cols = list(REQUIRED) + ([inst] if inst else []) + (['collision_energy_ev'] if 'collision_energy_ev' in names else [])
    t = pq.read_table(path, columns=cols).to_pydict(); n = len(t['molecule_id']); ad = {a: i for i, a in enumerate(ADDUCTS)}
    groups = {}
    for j in range(n):    # row order is the file order
        prec = float(t['precursor_mz'][j]) if t['precursor_mz'][j] is not None else float('nan')
        m, v = own_peaks(t['ms2_mzs'][j], t['ms2_normalized_intensities'][j], prec)
        if not len(m):
            continue
        mz = np.zeros(128, np.float32); it = np.zeros(128, np.float32); mz[:len(m)] = m; it[:len(v)] = v
        adduct = t['adduct'][j] or ''
        view = (mz, it, prec, ad.get(adduct, ad['<unk>']), own_instrument(t[inst][j]) if inst else 4,
                own_energy(t['collision_energy_ev'][j]) if 'collision_energy_ev' in t else 25.0,
                1.0 if str(t['ionization_mode'][j]).lower() == 'positive' else -1.0)
        groups.setdefault(t['molecule_id'][j], []).append((adduct, view))
    return groups


def _query(views_with_adduct):
    """First view's (adduct, instrument, mode) group = the query; other groups are not merged in (counted)."""
    a0, v0 = views_with_adduct[0]
    same = [v for a, v in views_with_adduct if a == a0 and v[4] == v0[4] and v[6] == v0[6]]
    return a0, same, len(views_with_adduct) - len(same)


def run_engine2(test_parquet: Path, out_csv: Path, assets: dict) -> dict:
    import lightgbm as lgb, torch
    t0 = time.monotonic()
    for k in ('models', 'ranker', 'fp_bits', 'main_detail'):
        if k not in assets or not Path(assets[k]).exists():
            raise FileNotFoundError(f'engine-2 asset {k!r} missing')
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    mask = np.load(assets['fp_bits'], allow_pickle=False); prior = np.load(Path(assets['models'])/'bit_prior.npy', allow_pickle=False)
    if mask.ndim != 1 or prior.shape != (len(mask),):
        raise ValueError('fp_bits / bit_prior schema mismatch')
    models, model_sha = R.load_models(assets['models'], assets['fp_bits'], len(mask), device)
    booster = lgb.Booster(model_file=str(assets['ranker']))
    if booster.feature_name() != list(FEATURE_NAMES):
        raise ValueError('ranker feature schema differs from FEATURE_NAMES')
    main = {}
    for line in Path(assets['main_detail']).read_text(encoding='utf-8').splitlines():
        if line.strip():
            row = json.loads(line); main[row['molecule_id']] = row
    groups = _read_test(test_parquet)
    order = list(main)                                 # the main submission's molecule order
    stats = {'molecules': len(order), 'abstain_library_lock': 0, 'abstain_no_query_mass': 0, 'abstain_no_spectrum': 0,
             'other_view_groups_not_merged': 0, 'candidates_unparsed': 0, 'key_mismatch_vs_main': 0, 'reranked': 0}
    todo, inputs_s, inputs_m = [], [], []
    for mid in order:
        row = main[mid]
        if row.get('library_lock'):
            stats['abstain_library_lock'] += 1; continue
        if mid not in groups:
            stats['abstain_no_spectrum'] += 1; continue
        adduct, views, other = _query(groups[mid]); stats['other_view_groups_not_merged'] += other
        qm = R.neutral_mass(views[0][2], adduct)
        if not np.isfinite(qm) or qm <= 0:
            stats['abstain_no_query_mass'] += 1; continue
        s, m = R.query_tensors(views, device); todo.append((mid, qm)); inputs_s.append(s); inputs_m.append(m)
    ps, pm = R.predict(models, inputs_s, inputs_m, device) if todo else (None, None)
    lists = {}
    for i, (mid, qm) in enumerate(todo):
        row = main[mid]; cand = []
        for rank, (smi, key) in enumerate(zip(row['smiles60'], row['keys60'])):
            made = own_structure(smi)
            if made is None:
                stats['candidates_unparsed'] += 1; continue
            stats['key_mismatch_vs_main'] += int(made[0] != key)
            bits = np.unpackbits(made[3])[mask].astype(np.float64)
            cand.append((rank, key, smi, bits, made[2]))
        if not cand:
            raise ValueError(f'{mid}: no parseable candidate in the main panel')
        X = engine2_candidate_features(ps[i], pm[i], np.stack([c[3] for c in cand]), np.asarray([c[4] for c in cand]), qm, prior)
        sc = booster.predict(X)
        seen, out = set(), []
        for j in sorted(range(len(cand)), key=lambda j: (-sc[j], cand[j][0])):     # ties: main rank
            if cand[j][1] not in seen:
                seen.add(cand[j][1]); out.append(cand[j][2])
            if len(out) == KEEP:
                break
        lists[mid] = out; stats['reranked'] += 1
    rows = []
    for mid in order:
        smiles = lists.get(mid) or list(main[mid]['smiles'])     # abstention: the main top 25, unchanged
        if not smiles:
            raise ValueError(f'{mid}: empty engine-2 list')
        rows.append((mid, smiles))
    out_csv = Path(out_csv); tmp = out_csv.with_suffix('.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(['molecule_id', 'smiles'])
        for mid, smiles in rows:
            w.writerow([mid, ';'.join(smiles)])
    tmp.replace(out_csv)
    lens = [len(s) for _, s in rows]
    audit = {**stats, 'min_keys': min(lens), 'max_keys': max(lens), 'short_of_25': sum(1 for n in lens if n < MIN_KEYS),
             'device': device, 'seconds': round(time.monotonic() - t0, 1), 'feature_schema_sha256': R.FEATURE_SCHEMA_SHA256,
             'hashes': {'single.pt': model_sha['single'], 'merged.pt': model_sha['merged'], 'ranker.txt': own_sha(assets['ranker']),
                        'bit_prior.npy': own_sha(Path(assets['models'])/'bit_prior.npy'), 'fp_bits.npy': own_sha(assets['fp_bits']),
                        'main_detail': own_sha(assets['main_detail']), 'inference.py': own_sha(Path(__file__)),
                        'ranker.py': own_sha(HERE/'ranker.py'), 'runtime_contract.py': own_sha(HERE/'runtime_contract.py'),
                        'vendor/fpmodel.py': own_sha(HERE/'vendor/fpmodel.py'), 'engine2_csv': own_sha(out_csv)}}
    print(json.dumps({'stage': 'engine2_inference', **{k: v for k, v in audit.items() if k != 'hashes'}}), flush=True)
    return audit
