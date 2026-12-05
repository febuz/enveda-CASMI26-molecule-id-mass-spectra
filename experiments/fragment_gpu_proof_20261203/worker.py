"""Remote GPU exploratory isomer diagnostic. Never evaluates fresh confirmation.

Bond-cut masses are heuristic structural evidence, not learned fragmentation
barriers, validated atom mappings, or a full implementation of the six proposals.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import time

os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize
import torch
from torch import nn

SEED = 20261203
H = 1.00782503223
PROTON = 1.007276466621
FEATURES = ['one_peak', 'two_peak', 'one_loss', 'two_loss',
            'combined_peak', 'top10_peak', 'fragment_precision', 'mass_closeness']
FEATURES = [s + '_' + n for s in ('mean', 'max') for n in FEATURES]
EXPECTED_BASE = 'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba'
RDLogger.DisableLog('rdApp.*')


@lru_cache(maxsize=30000)
def fragment_gpu_features(smiles):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or any(a.GetAtomicNum() not in (1, 6, 7, 8, 15, 16) for a in mol.GetAtoms()):
        return ((), (), 0.)
    table = Chem.GetPeriodicTable()
    masses = [table.GetMostCommonIsotopeMass(a.GetAtomicNum()) + H * a.GetTotalNumHs()
              if not a.GetIsotope() else a.GetMass() + H * a.GetTotalNumHs() for a in mol.GetAtoms()]
    edges = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in mol.GetBonds()]
    adjacency = defaultdict(list)
    for i, (u, v) in enumerate(edges):
        adjacency[u].append((v, i)); adjacency[v].append((u, i))
    eligible = list(range(min(len(edges), 24)))
    result = []
    for count in (1, 2):
        seen = set()
        for cut in itertools.combinations(eligible, count):
            remaining = set(range(len(masses)))
            while remaining:
                start = min(remaining); component = {start}; stack = [start]
                remaining.remove(start)
                while stack:
                    u = stack.pop()
                    for v, edge in adjacency[u]:
                        if edge not in cut and v in remaining:
                            remaining.remove(v); component.add(v); stack.append(v)
                if 1 < len(component) < len(masses):
                    seen.add(round(sum(masses[j] for j in component), 7))
        values = sorted(seen)
        if len(values) > 256:
            values = [values[int(i)] for i in np.linspace(0, len(values)-1, 256)]
        result.append(tuple(values))
    return (*result, sum(masses))


def fragment_gpu_match(fragment_sets, spectrum, device):
    """Batched float64 mass matching on the requested device, no labels as inputs."""
    adduct = spectrum['adduct']
    if adduct not in ('[M+H]+', '[M-H]-'):
        return np.zeros((len(fragment_sets), 8), np.float32), False
    prec = spectrum['precursor_mz']
    pairs = [(float(m), float(v)) for m, v in zip(spectrum['ms2_mzs'] or [],
              spectrum['ms2_normalized_intensities'] or [])
              if m is not None and v is not None and math.isfinite(m) and math.isfinite(v)
              and v > 0 and 5 < m < prec - 1.5]
    pairs = sorted(pairs, key=lambda x: -x[1])[:64]
    if not pairs:
        return np.zeros((len(fragment_sets), 8), np.float32), False
    mz = torch.tensor([p[0] for p in pairs], device=device, dtype=torch.float64)
    intens = torch.tensor([p[1] for p in pairs], device=device, dtype=torch.float64)
    intens = intens / intens.sum()
    tolerance = torch.maximum(mz * 20e-6, torch.full_like(mz, .003))
    sign = 1 if adduct == '[M+H]+' else -1
    hit_arrays, coverages, precisions, closeness = [], [], [], []
    with torch.inference_mode():
        for cut in (0, 1):
            # Hydrogen offsets model uncertain rearrangements; no hard chemical claim.
            predictions = [sorted({m + sign * PROTON + shift * H
                                   for m in fragments[cut] for shift in (-1, 0, 1)})
                           for fragments in fragment_sets]
            width = max(1, max(map(len, predictions), default=0))
            array = np.full((len(predictions), width), -1e5, np.float64)
            for i, values in enumerate(predictions):
                array[i, :len(values)] = values
            masses = torch.tensor(array, device=device)
            distances = (mz[None, :, None] - masses[:, None, :]).abs()
            valid = masses > 0
            matched = (distances <= tolerance[None, :, None]) & valid[:, None, :]
            hits = matched.any(2)
            hit_arrays.append(hits)
            coverages.append((hits * intens).sum(1))
            precisions.append(matched.any(1).sum(1) / valid.sum(1).clamp(min=1))
            closeness.append((torch.exp(-distances.min(2).values / tolerance) * intens).sum(1))
            # Neutral losses are based on retained parent atom inventories, no capping H.
            losses = [[fragments[2] - m for m in fragments[cut]] for fragments in fragment_sets]
            lw = max(1, max(map(len, losses), default=0))
            la = np.full((len(losses), lw), -1e5, np.float64)
            for i, values in enumerate(losses):
                la[i, :len(values)] = values
            observed = prec - mz
            delta = (observed[None, :, None] - torch.tensor(la, device=device)[:, None, :]).abs()
            coverages.append(((delta <= tolerance[None, :, None]).any(2) * intens).sum(1))
        # coverages ordering: one_peak, one_loss, two_peak, two_loss
        combined = hit_arrays[0] | hit_arrays[1]
        output = torch.stack([coverages[0], coverages[2], coverages[1], coverages[3],
                              (combined * intens).sum(1), combined[:, :10].double().mean(1),
                              (precisions[0]+precisions[1])/2,
                              torch.maximum(closeness[0], closeness[1])], 1)
    return output.cpu().numpy().astype(np.float32), True


def fragment_gpu_identity(smiles):
    mol = Chem.MolFromSmiles(smiles)
    assert mol is not None
    Chem.RemoveStereochemistry(mol)
    mol = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
    return Chem.MolToInchiKey(mol).split('-')[0]


def fragment_gpu_train(groups, fold, shuffled, device, out):
    torch.manual_seed(SEED + fold)
    network = nn.Sequential(nn.Linear(16, 16), nn.Tanh(), nn.Linear(16, 1)).to(device)
    nn.init.zeros_(network[-1].weight); nn.init.zeros_(network[-1].bias)
    train = [g for g in groups if g['fold'] != fold and g['pairs']]
    assert train
    all_x, pi, ni, offsets, weights, cursor = [], [], [], [], [], 0
    for g in train:
        x = g['shuffled'] if shuffled else g['x']
        all_x.extend(x)
        for a, b in g['pairs']:
            pi.append(cursor+a); ni.append(cursor+b)
            offsets.append(g['base_z'][a]-g['base_z'][b])
            weights.append(1/len(g['pairs'])/len(train))
        cursor += len(x)
    tx = torch.tensor(np.asarray(all_x), device=device, dtype=torch.float32)
    p = torch.tensor(pi, device=device); n = torch.tensor(ni, device=device)
    off = torch.tensor(offsets, device=device, dtype=torch.float32)
    q = torch.tensor(weights, device=device, dtype=torch.float32)
    opt = torch.optim.Adam(network.parameters(), lr=.003)
    for _ in range(60):
        opt.zero_grad(set_to_none=True)
        score = network(tx).flatten()
        loss = (torch.nn.functional.softplus(-(off + score[p]-score[n])) * q).sum()
        loss = loss + .01 * sum(v.square().sum() for v in network.parameters())
        assert torch.isfinite(loss)
        loss.backward(); opt.step()
    network.eval()
    name = f'fold{fold}_{"shuffled" if shuffled else "spectral"}.pt'
    torch.save({k: v.detach().cpu() for k, v in network.state_dict().items()}, out/name)
    return network, {'fold': fold, 'shuffled': shuffled, 'train_groups': len(train),
                     'train_pairs': len(pi), 'loss': float(loss.detach().cpu()),
                     'checkpoint': name, 'sha256': hashlib.sha256((out/name).read_bytes()).hexdigest()}


def fragment_gpu_evaluate(records, arm, scope, seed=SEED):
    selected = [r for r in records if r['cls'] == scope and not r['truth_in_msg']]
    assert selected
    differences = np.array([r[arm]-r['base'] for r in selected])
    # One row per canonical identity and class; aliases are grouped before bootstrap.
    by_identity = defaultdict(list)
    for r, d in zip(selected, differences):
        by_identity[r['canonical']].append(d)
    values = np.array([np.mean(v) for _, v in sorted(by_identity.items())])
    rng = np.random.default_rng(seed)
    draws = rng.choice(values, (10000, len(values)), replace=True).mean(1)
    return {'groups': len(selected), 'canonical_identities': len(values),
            'base_mrr25': float(np.mean([r['base'] for r in selected])),
            'candidate_mrr25': float(np.mean([r[arm] for r in selected])),
            'delta': float(differences.mean()), 'ci95': np.quantile(draws, [.025,.975]).tolist(),
            'wins': int((differences > 1e-12).sum()), 'losses': int((differences < -1e-12).sum()),
            'new_top1': sum(r[arm] == 1 and r['base'] != 1 for r in selected),
            'lost_top1': sum(r[arm] != 1 and r['base'] == 1 for r in selected)}


def fragment_gpu_fixtures(device):
    pieces = [fragment_gpu_features('CCOC(=O)C'), fragment_gpu_features('CCCC(=O)O')]
    spectrum = dict(adduct='[M+H]+', precursor_mz=89.0597,
                    ms2_mzs=[43.0184, 45.0335, 61.0284], ms2_normalized_intensities=[1.,.5,.25])
    cpu, ok = fragment_gpu_match(pieces, spectrum, 'cpu')
    gpu, gok = fragment_gpu_match(pieces, spectrum, device)
    assert ok and gok and np.isfinite(gpu).all()
    assert np.max(np.abs(cpu-gpu)) < 1e-6
    assert fragment_gpu_identity('C[C@H](O)C(=O)O') == fragment_gpu_identity('C[C@@H](O)C(=O)O')
    assert fragment_gpu_identity('CC(=O)C') == fragment_gpu_identity('C=C(O)C')
    empty, supported = fragment_gpu_match(pieces, {**spectrum, 'ms2_mzs': [], 'ms2_normalized_intensities': []}, device)
    assert not supported and np.count_nonzero(empty) == 0
    assert fragment_gpu_features('[Fe]') == ((), (), 0.)
    return {'mass_match_cpu_gpu_max_abs': float(np.max(np.abs(cpu-gpu))),
            'stereo_alias': True, 'tautomer_alias': True, 'empty_spectrum': True,
            'unsupported_chemistry': True}


def fragment_gpu_main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--fixtures-only', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
    assert torch.cuda.is_available() or args.fixtures_only, 'GPU run must actually use CUDA'
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    fixtures = fragment_gpu_fixtures(device)
    if args.fixtures_only:
        (args.out/'fixtures.json').write_text(json.dumps({'fixtures': fixtures, 'device': device}, indent=2))
        print(json.dumps({'fixtures': fixtures, 'device': device}), flush=True)
        return
    bp = next(args.inputs.rglob('v35_base.parquet'))
    qp = next(args.inputs.rglob('queries.parquet'))
    gp = next(args.inputs.rglob('groups.json'))
    assert hashlib.sha256(bp.read_bytes()).hexdigest() == EXPECTED_BASE
    base = pl.read_parquet(bp).sort('gid', 'rank')
    assert base.height == 35974 and base['gid'].n_unique() == 600
    queries = {int(r['row']): r for r in pl.read_parquet(qp).iter_rows(named=True)}
    lookup = json.loads(gp.read_text())
    query_rows = {}; canonical = {}
    for gid, raw in base.partition_by('gid', as_dict=True, maintain_order=True).items():
        gid = gid[0]; mid = gid.split('|')[0]
        # Explicit deterministic aggregate: up to four source-row-ordered spectra.
        rows = [queries[int(i)] for i in sorted(lookup[mid])[:4]]
        assert rows and {r['inchikey14'] for r in rows} == {raw['key'][0]}
        cids = {fragment_gpu_identity(r['normalized_smiles']) for r in rows}
        assert len(cids) == 1
        query_rows[gid] = rows; canonical[gid] = next(iter(cids))
    ckeys = sorted(set(canonical.values()))
    shuffled_keys = np.random.default_rng(SEED).permutation(ckeys)
    folds = {str(k): i % 5 for i, k in enumerate(shuffled_keys)}
    groups = []; parity_max = 0.; unsupported = 0; cache = {}; feature_digest = hashlib.sha256()
    for number, (gid_tuple, frame) in enumerate(base.partition_by('gid', as_dict=True, maintain_order=True).items()):
        gid = gid_tuple[0]; rows = frame.to_dicts(); mid = gid.split('|')[0]
        frags = [fragment_gpu_features(r['smiles']) for r in rows]
        matrices = []
        for spectrum in query_rows[gid]:
            key = (mid, int(spectrum['row']), tuple(r['smiles'] for r in rows))
            if key not in cache:
                values, supported = fragment_gpu_match(frags, spectrum, device)
                cache[key] = (values, supported)
            values, supported = cache[key]
            if supported:
                matrices.append(values)
            if number < 2:
                cpu, _ = fragment_gpu_match(frags, spectrum, 'cpu')
                parity_max = max(parity_max, float(np.max(np.abs(cpu-values))))
        if matrices:
            values = np.stack(matrices)
            x = np.concatenate([values.mean(0), values.max(0)], 1)
        else:
            x = np.zeros((len(rows),16), np.float32); unsupported += 1
        feature_digest.update(x.astype('<f4').tobytes())
        formula_groups = defaultdict(list)
        for i, r in enumerate(rows):
            if r['formula']:
                formula_groups[r['formula']].append(i)
        base_z = np.zeros(len(rows), np.float32)
        sx = np.zeros_like(x)
        # Standardization uses candidate features, never labels, separately per formula.
        for formula, indices in formula_groups.items():
            if len(indices) < 2:
                x[indices] = 0; continue
            bx = np.array([rows[i]['sc'] for i in indices], np.float32)
            base_z[indices] = (bx-bx.mean())/max(float(bx.std(ddof=1)), 1e-6)
            block = x[indices]; std = block.std(0, ddof=1)
            x[indices] = (block-block.mean(0))/np.maximum(std, 1e-6)
            seed = int(hashlib.sha256((gid+'|'+formula+'|20261203').encode()).hexdigest()[:16],16)
            sx[indices] = x[indices][np.random.default_rng(seed).permutation(len(indices))]
        truth = [i for i, r in enumerate(rows) if r['label'] == 1]
        assert len(truth) <= 1
        pairs = []
        if truth:
            ti = truth[0]
            pairs = [(ti,j) for j in formula_groups.get(rows[ti]['formula'],[]) if j != ti]
        groups.append(dict(gid=gid, key=rows[0]['key'], canonical=canonical[gid],
                           cls=rows[0]['cls'], truth_in_msg=rows[0]['truth_in_msg'],
                           fold=folds[canonical[gid]], rows=rows, x=x, shuffled=sx,
                           base_z=base_z, formulas=list(formula_groups.values()), pairs=pairs,
                           supported=bool(matrices)))
        if number % 50 == 0:
            print(json.dumps({'stage':'features', 'groups':number, 'elapsed_s':time.monotonic()-start}), flush=True)
    assert parity_max < 1e-6
    records = []; training = []; parity_vectors = {}
    for fold in range(5):
        train_ids = {g['canonical'] for g in groups if g['fold'] != fold}
        test = [g for g in groups if g['fold'] == fold]
        assert not train_ids & {g['canonical'] for g in test}
        models = {}
        for arm, shuffled in [('learned',False), ('shuffled',True)]:
            network, info = fragment_gpu_train(groups, fold, shuffled, device, args.out)
            models[arm] = network; training.append(info)
        for g in test:
            record = {k:g[k] for k in ('gid','key','canonical','cls','fold','truth_in_msg')}
            for arm in ('base','learned','shuffled'):
                order = list(range(len(g['rows'])))
                if arm != 'base' and g['supported']:
                    xx = g['x'] if arm == 'learned' else g['shuffled']
                    with torch.inference_mode():
                        residual = models[arm](torch.tensor(xx,device=device)).flatten().cpu().numpy()
                    if fold == 0 and arm == 'learned' and len(parity_vectors) < 2:
                        parity_vectors[g['gid']] = residual.tolist()
                    score = g['base_z'] + residual
                    for indices in g['formulas']:
                        moved = sorted(indices, key=lambda j: (-float(score[j]),j))
                        for slot, replacement in zip(indices,moved): order[slot] = replacement
                assert sorted(order) == list(range(len(order)))
                assert all(g['rows'][i]['formula'] == g['rows'][j]['formula'] for i,j in enumerate(order))
                rank = next((k for k,j in enumerate(order,1) if g['rows'][j]['label']==1),0)
                record[arm] = 1/rank if 0 < rank <= 25 else 0.
            records.append(record)
        print(json.dumps({'stage':'fold_complete','fold':fold}), flush=True)
    results = {cls:{arm:fragment_gpu_evaluate(records,arm,cls) for arm in ('learned','shuffled')}
               for cls in ('class2','class3')}
    primary = results['class3']['learned']; control = results['class3']['shuffled']
    passed = (primary['delta'] >= .01 and primary['ci95'][0] > 0
              and primary['candidate_mrr25'] > control['candidate_mrr25']
              and results['class2']['learned']['ci95'][0] >= -.005)
    report = dict(experiment='fragment_gpu_proof_20261203',
                  status='DEV_GATE_PASS_REQUIRES_FRESH_CONFIRMATION' if passed else 'NO_GO_DEV',
                  platform=os.environ.get('CASMI_PLATFORM','unspecified'),
                  gpu=torch.cuda.get_device_name(0), cuda_version=torch.version.cuda,
                  torch_version=torch.__version__, rdkit_version=rdkit.__version__,
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (bp,qp,gp)},
                  groups=len(groups), canonical_identities=len(ckeys), results=results,
                  features=FEATURES, feature_sha256=feature_digest.hexdigest(),
                  fixtures=fixtures, actual_feature_cpu_gpu_max_abs=parity_max,
                  unsupported_groups=unsupported, training=training,
                  parity_vectors=parity_vectors, elapsed_s=time.monotonic()-start,
                  model_scope='new heuristic peak/neutral-loss residual only; no new generation',
                  query_aggregation='first four source-row-ordered spectra; energy unavailable',
                  evidence_scope='reused fixed DEV; OOF applies to new ranker only',
                  baseline='fixed V26e top60 replay; not full V33a production',
                  fresh_confirmation_opened=False, official_submission=False,
                  pretrained_base_provenance_fully_verified=False,
                  pandas_imported=__import__('sys').modules.get('pandas') is not None)
    assert not report['pandas_imported']
    (args.out/'result.json').write_text(json.dumps(report,indent=2))
    pl.DataFrame(records).write_parquet(args.out/'oof_predictions.parquet')
    print(json.dumps({k:v for k,v in report.items() if k not in ('training','parity_vectors')}), flush=True)


if __name__ == '__main__':
    fragment_gpu_main()
