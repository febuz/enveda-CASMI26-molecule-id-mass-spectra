"""Bounded own prototypes, not reproductions of the five published architectures.
All model fitting and evaluation is intended for Kaggle. No pandas dependency.
"""
import argparse
import hashlib
import json
import math
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from rdkit import Chem, rdBase, RDLogger
from rdkit.Chem import rdFingerprintGenerator, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize


class Encoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2048, 128), nn.GELU(), nn.Linear(128, 256))

    def forward(self, spectrum):
        return self.net(spectrum)


class TokenModel(nn.Module):
    def __init__(self, vocabulary, masked=False):
        super().__init__()
        self.emb = nn.Embedding(vocabulary, 48)
        self.condition = nn.Linear(257, 96)
        self.rnn = nn.GRU(48, 96, batch_first=True, bidirectional=masked)
        self.out = nn.Linear(192 if masked else 96, vocabulary)
        self.masked = masked

    def forward(self, tokens, condition):
        h = self.condition(condition).unsqueeze(0)
        if self.masked:
            h = h.repeat(2, 1, 1)
        return self.out(self.rnn(self.emb(tokens), h)[0])


class ActionModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(4, 16), nn.GELU(), nn.Linear(16, 1))

    def forward(self, actions):
        return self.net(actions).squeeze(-1)


def canonical(smiles):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or mol.GetNumHeavyAtoms() == 0:
        return None
    Chem.RemoveStereochemistry(mol)
    mol = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
    key = Chem.MolToInchiKey(mol, options='-W5')
    if not key or len(key) != 27:
        return None
    return {'smiles': Chem.MolToSmiles(mol, isomericSmiles=False),
            'metric_key': key[:14],
            'mass': rdMolDescriptors.CalcExactMolWt(mol)}


ACTION_AUDIT = {'fragment_products': 0, 'unsupported_products': 0}


def actions(smiles):
    """Connected products of single nonaromatic bond cuts, limited prototype."""
    mol = Chem.MolFromSmiles(smiles)
    found = []
    for bond in mol.GetBonds():
        if bond.GetIsAromatic() or bond.IsInRing():
            continue
        cut = Chem.FragmentOnBonds(mol, [bond.GetIdx()], addDummies=False)
        for fragment in Chem.GetMolFrags(cut, asMols=True, sanitizeFrags=False):
            ACTION_AUDIT['fragment_products'] += 1
            status = Chem.SanitizeMol(fragment, catchErrors=True)
            if status != Chem.SanitizeFlags.SANITIZE_NONE:
                ACTION_AUDIT['unsupported_products'] += 1
                continue
            mass = rdMolDescriptors.CalcExactMolWt(fragment) + 1.007276466621
            heavy = fragment.GetNumHeavyAtoms()
            hetero = sum(a.GetAtomicNum() not in (1, 6) for a in fragment.GetAtoms())
            found.append((mass, [mass / 1000, heavy / 50, hetero / max(1, heavy), float(bond.GetBondTypeAsDouble()) / 3]))
    return found


def summary(rows, baseline, seed=37041):
    # Average panel results within identity before confidence intervals.
    grouped = {}
    for row in rows:
        grouped.setdefault(row['metric_key'], []).append(row)
    values = np.array([[np.mean([r[name] for r in group]) for name in
                        ('rr25', 'baseline_rr25', 'covered', 'top1')]
                       for group in grouped.values()])
    if not len(values):
        raise ValueError('No evaluation identities')
    delta = values[:, 0] - values[:, 1]
    rng = np.random.default_rng(seed)
    means = delta[rng.integers(len(delta), size=(2000, len(delta)))].mean(1)
    return {'identities': len(values), 'panels': len(rows), 'mrr25': float(values[:, 0].mean()),
            'baseline_mrr25': float(values[:, 1].mean()), 'candidate_recall': float(values[:, 2].mean()),
            'top1': float(values[:, 3].mean()), 'delta': float(delta.mean()),
            'delta_ci95': np.quantile(means, [.025, .975]).tolist(),
            'baseline': baseline, 'scope': 'exploratory reused R3 identities, conditional FPNet shortlist'}


def run_variant(version, records, output, epochs, budget, teacher_path=None, extra_path=None):
    started = time.monotonic()
    ACTION_AUDIT.update(fragment_products=0, unsupported_products=0)
    random.seed(37)
    np.random.seed(37)
    torch.manual_seed(37)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    train = [r for r in records if r['cohort'] == 'R3TRAIN']
    evaluation = [r for r in records if r['cohort'] != 'R3TRAIN']
    extra = [json.loads(line) for line in Path(extra_path).read_text().splitlines()] if extra_path else []
    extra_keys = {r['metric_key'] for r in extra}
    assert extra_keys.isdisjoint(r['metric_key'] for r in records)
    train_keys = {r['metric_key'] for r in train}
    assert train_keys.isdisjoint(r['metric_key'] for r in evaluation)
    tensor = lambda x: torch.tensor(np.asarray(x), dtype=torch.float32, device=device)
    encoder = Encoder().to(device)
    optimizer = torch.optim.AdamW(encoder.parameters(), lr=.002)
    x = tensor([r['spectrum'] for r in train])
    y = tensor([r['truth_fp'] for r in train])
    losses = []
    teachers = {}
    if teacher_path and Path(teacher_path).exists():
        teachers = {r['metric_key']: r['spectrum'] for r in map(json.loads, Path(teacher_path).read_text().splitlines())}
        assert set(teachers).issubset(train_keys | extra_keys), 'Teacher includes an unapproved identity'
    for epoch in range(epochs):
        if time.monotonic() - started > budget * .45:
            break
        encoder.train()
        optimizer.zero_grad()
        if version == 'V40':
            # Predict full representation from independently masked spectral views.
            mask = torch.rand_like(x) > .25
            z = encoder(x * mask)
            with torch.no_grad():
                target = encoder(x).detach()
            loss = nn.functional.binary_cross_entropy_with_logits(z, y) + .1 * nn.functional.mse_loss(z, target)
            available = [i for i, row in enumerate(train) if row['metric_key'] in teachers]
            if available:
                simulated = tensor([teachers[train[i]['metric_key']] for i in available])
                loss = loss + nn.functional.binary_cross_entropy_with_logits(encoder(simulated), y[available])
            extra_available = [r for r in extra if r['metric_key'] in teachers]
            if extra_available:
                loss = loss + nn.functional.binary_cross_entropy_with_logits(
                    encoder(tensor([teachers[r['metric_key']] for r in extra_available])),
                    tensor([r['truth_fp'] for r in extra_available]))
        else:
            loss = nn.functional.binary_cross_entropy_with_logits(encoder(x), y)
        loss.backward()
        optimizer.step()
        losses.append(float(loss.detach()))
    encoder.eval()
    ranker = None
    token_model = None
    action_model = None
    vocabulary = None
    if version == 'V37':
        # Fragment-aware reranker, first phase of the MS2Forge-inspired branch.
        ranker = nn.Sequential(nn.Linear(264, 48), nn.GELU(), nn.Linear(48, 1)).to(device)
        opt = torch.optim.AdamW(ranker.parameters(), lr=.002)
        examples = []
        with torch.no_grad():
            for row in train:
                predicted = torch.sigmoid(encoder(tensor(row['spectrum']).unsqueeze(0))).squeeze(0)
                for panel in row['panels']:
                    cs = panel['candidates']
                    labels = [i for i, c in enumerate(cs) if c['target']]
                    if not labels:
                        continue
                    fp = tensor([c['fingerprint'] for c in cs])
                    compatibility = -(fp - predicted).square().mean(1, keepdim=True)
                    feats = tensor([c['features'] for c in cs])
                    feats[:, 5] = torch.clamp(feats[:, 5] / 10, -10, 10)
                    examples.append((torch.cat([fp, feats, compatibility, predicted.mean().expand(len(cs), 1)], 1), labels[0]))
        for epoch in range(epochs):
            if time.monotonic() - started > budget * .8:
                break
            for feat, label in examples:
                opt.zero_grad()
                loss = nn.functional.cross_entropy(ranker(feat).T, torch.tensor([label], device=device))
                loss.backward()
                opt.step()
    if version in ('V38', 'V39'):
        # Train vocabulary on TRAIN only. Unknown evaluation characters never enter it.
        vocabulary = ['<pad>', '<bos>', '<eos>', '<mask>'] + sorted(set(''.join(r['truth_smiles'] for r in train)))
        mapping = {token: i for i, token in enumerate(vocabulary)}
        length = min(160, max(len(r['truth_smiles']) for r in train) + 2)
        tokens = torch.zeros((len(train), length), dtype=torch.long, device=device)
        for i, row in enumerate(train):
            sequence = [1] + [mapping[c] for c in row['truth_smiles'][:length-2]] + [2]
            tokens[i, :len(sequence)] = torch.tensor(sequence, device=device)
        condition = torch.cat([y, tensor([[r['mass'] / 1000] for r in train])], 1)
        token_model = TokenModel(len(vocabulary), version == 'V39').to(device)
        opt = torch.optim.AdamW(token_model.parameters(), lr=.003)
        for epoch in range(epochs):
            if time.monotonic() - started > budget * .8:
                break
            opt.zero_grad()
            if version == 'V38':
                logits = token_model(tokens[:, :-1], condition)
                loss = nn.functional.cross_entropy(logits.reshape(-1, len(vocabulary)), tokens[:, 1:].reshape(-1), ignore_index=0)
            else:
                mask = (torch.rand(tokens.shape, device=device) < .5) & (tokens > 3)
                noisy = tokens.clone()
                noisy[mask] = 3
                logits = token_model(noisy, condition)
                loss = nn.functional.cross_entropy(logits[mask], tokens[mask])
            loss.backward()
            opt.step()
        token_model.eval()
    if version == 'V41':
        action_model = ActionModel().to(device)
        pairs = []
        for row in train:
            for mass, features in actions(row['truth_smiles']):
                matched = [intensity for mz, intensity in zip(row['peaks'], row['intensities']) if abs(mz-mass) <= max(.01, mass*10e-6)]
                pairs.append((features, max(matched, default=0.)))
        if not pairs:
            raise ValueError('No training fragment actions')
        ax, ay = tensor([a for a, _ in pairs]), tensor([b for _, b in pairs])
        opt = torch.optim.AdamW(action_model.parameters(), lr=.003)
        for epoch in range(epochs):
            opt.zero_grad()
            loss = nn.functional.binary_cross_entropy_with_logits(action_model(ax), ay)
            loss.backward()
            opt.step()
        action_model.eval()
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    predictions = []
    generation = {'attempted': 0, 'valid': 0, 'mass_accepted': 0, 'new_metric_keys': 0}
    with torch.no_grad():
        for row in evaluation:
            if time.monotonic() - started > budget:
                raise TimeoutError('Variant budget exceeded before complete evaluation')
            predicted = torch.sigmoid(encoder(tensor(row['spectrum']).unsqueeze(0))).squeeze(0)
            generated = {}
            if token_model is not None:
                # Five fingerprint-density hypotheses, stochastic decoding, no truth formula.
                for density in (.8, .9, 1., 1.1, 1.2):
                    fp_hyp = torch.clamp(predicted * density, 0, 1)
                    cond = torch.cat([fp_hyp, tensor([row['mass']/1000])]).unsqueeze(0)
                    if version == 'V38':
                        seq = torch.tensor([[1]], device=device)
                        for _ in range(length-1):
                            logits = token_model(seq, cond)[:, -1]
                            logits[:, [0, 1, 3]] = -1e9
                            nxt = torch.multinomial(logits.softmax(-1), 1)
                            seq = torch.cat([seq, nxt], 1)
                            if int(nxt) == 2:
                                break
                        ids = seq[0, 1:].tolist()
                    else:
                        seq = torch.full((1, length), 3, device=device, dtype=torch.long)
                        seq[0, 0] = 1
                        # Iterative denoising with progressively fewer masked positions.
                        for step in range(6):
                            logits = token_model(seq, cond)
                            logits[:, :, [0, 1, 3]] = -1e9
                            probabilities = logits.softmax(-1)
                            sampled = torch.multinomial(probabilities.reshape(-1, len(vocabulary)), 1).view(1, length)
                            conf = probabilities.max(-1).values
                            count = min(length-1, math.ceil((step+1)*(length-1)/6))
                            positions = conf[0, 1:].topk(count).indices + 1
                            seq[0, positions] = sampled[0, positions]
                        ids = seq[0, 1:].tolist()
                    smile = ''.join(vocabulary[t] for t in ids[:ids.index(2) if 2 in ids else len(ids)] if t > 3)
                    generation['attempted'] += 1
                    item = canonical(smile)
                    if item is None:
                        continue
                    generation['valid'] += 1
                    if abs(item['mass']-row['mass']) > row['mass']*10e-6:
                        continue
                    generation['mass_accepted'] += 1
                    mol = Chem.MolFromSmiles(item['smiles'])
                    item['fingerprint'] = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=256).GetFingerprintAsNumPy(mol).tolist()
                    item['features'] = [0.]*6
                    item['provenance'] = f'{version}:own_decoder'
                    generated[item['metric_key']] = item
            for panel in row['panels']:
                cs = [{**c, 'provenance': 'FPNet64'} for c in panel['candidates']]
                baseline = sorted(cs, key=lambda c: (-c['features'][0], c['metric_key']))
                baseline_keys = {c['metric_key'] for c in cs}
                additions = [c for key, c in generated.items() if key not in baseline_keys]
                generation['new_metric_keys'] += len(additions)
                cs.extend(additions)
                fp = tensor([c['fingerprint'] for c in cs])
                compat = -(fp-predicted).square().mean(1)
                if version == 'V37':
                    features = tensor([c['features'] for c in cs])
                    features[:, 5] = torch.clamp(features[:, 5] / 10, -10, 10)
                    scores = ranker(torch.cat([fp, features, compat.unsqueeze(1), predicted.mean().expand(len(cs), 1)], 1)).squeeze(1)
                elif version == 'V41':
                    scores_list = []
                    for c in cs:
                        fragments = actions(c['smiles'])
                        if not fragments:
                            scores_list.append(0.)
                            continue
                        weights = torch.sigmoid(action_model(tensor([f for _, f in fragments]))).cpu().tolist()
                        matched = [max((iv for mz, iv in zip(row['peaks'], row['intensities']) if abs(mz-mass)<=max(.01,mass*10e-6)), default=0.) for mass, _ in fragments]
                        scores_list.append(sum(w*m for w,m in zip(weights, matched))/max(1.,sum(weights)))
                    scores = tensor(scores_list)
                else:
                    scores = compat
                ordered = sorted(zip(cs, scores.cpu().tolist()), key=lambda pair: (-pair[1], pair[0]['metric_key']))
                truth = row['metric_key']
                rr = lambda candidates: next((1/(i+1) for i, c in enumerate(candidates[:25]) if c['metric_key']==truth), 0.)
                rr25 = rr([c for c, _ in ordered])
                rows.append({'metric_key': truth, 'mid': row['mid'], 'cohort': row['cohort'], 'class': panel['class'],
                             'rr25': rr25, 'baseline_rr25': rr(baseline), 'covered': any(c['metric_key']==truth for c in cs),
                             'top1': ordered[0][0]['metric_key']==truth})
                for rank, (candidate, score) in enumerate(ordered[:25], 1):
                    predictions.append({'query_id': row['mid'], 'class': panel['class'], 'rank': rank,
                                        'metric_key': candidate['metric_key'], 'smiles': candidate['smiles'],
                                        'score': score, 'provenance': candidate['provenance']})
    report = {'version': version, 'status': 'prototype_pilot_completed', 'seed': 37,
              'code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'seconds': time.monotonic()-started, 'device': str(device), 'rdkit': rdBase.rdkitVersion,
              'epochs_requested': epochs, 'encoder_epochs_completed': len(losses),
              'training_identities': len(train_keys), 'generation': generation,
              'fragment_action_audit': dict(ACTION_AUDIT),
              'teacher_training_identities': len(teachers),
              'extra_training_identities': len(extra_keys & set(teachers)),
              'glacier_pretraining_status': 'provided' if teachers else 'not_tested',
              'colab_tested': False, 'official_score': None,
              'results': {cohort: summary([r for r in rows if r['cohort']==cohort], 'FPNet64 original order') for cohort in ('R3DEV','R3HOLD')}}
    # No automatic promotion from reused R3 panels to competition release.
    report['release_status'] = 'research_only_requires_fresh_grouped_confirmation_and_V26e_comparison'
    state = {'encoder': encoder.state_dict(), 'vocabulary': vocabulary}
    for name, model in [('ranker',ranker),('decoder',token_model),('actions',action_model)]:
        if model is not None:
            state[name] = model.state_dict()
    torch.save(state, output/'checkpoint.pt')
    report['checkpoint_sha256'] = hashlib.sha256((output/'checkpoint.pt').read_bytes()).hexdigest()
    (output/'report.json').write_text(json.dumps(report, indent=2))
    for name, values in [('predictions', predictions), ('paired_rows', rows)]:
        (output/f'{name}.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in values))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--variant', default='all', choices=['all','V37','V38','V39','V40','V41'])
    parser.add_argument('--epochs', type=int, default=60)
    parser.add_argument('--budget', type=int, default=7200)
    parser.add_argument('--teacher', type=Path)
    parser.add_argument('--extra', type=Path)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    if args.config:
        config = json.loads(args.config.read_text())
        args.variant = config['version']
        args.epochs = config['epochs']
        args.budget = config['model_budget_seconds']
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/'run_manifest.json').write_text(json.dumps({
        'data_sha256':hashlib.sha256(args.data.read_bytes()).hexdigest(),
        'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'teacher_sha256':hashlib.sha256(args.teacher.read_bytes()).hexdigest() if args.teacher else None,
        'extra_sha256':hashlib.sha256(args.extra.read_bytes()).hexdigest() if args.extra else None,
        'epochs':args.epochs,'budget_seconds':args.budget,'variant':args.variant},indent=2))
    if rdBase.rdkitVersion != '2026.03.3':
        raise RuntimeError(f'RDKit metric version mismatch: {rdBase.rdkitVersion}')
    torch.set_num_threads(2)
    RDLogger.DisableLog('rdApp.*')
    records = [json.loads(line) for line in args.data.read_text().splitlines()]
    if not all(any(r['cohort']==cohort for r in records) for cohort in ('R3TRAIN','R3DEV','R3HOLD')):
        raise ValueError('Missing cohort')
    for version in (['V37','V38','V39','V40','V41'] if args.variant=='all' else [args.variant]):
        try:
            result = run_variant(version, records, args.output/version, args.epochs, args.budget, args.teacher, args.extra)
            print(json.dumps(result), flush=True)
        except Exception as error:
            import traceback
            target = args.output/version
            target.mkdir(parents=True, exist_ok=True)
            (target/'failure.json').write_text(json.dumps({'version':version,'error':str(error),'traceback':traceback.format_exc()}, indent=2))
            traceback.print_exc()
            # Preserve the other independent branches, but fail the overall job.
    failures = list(args.output.glob('*/failure.json'))
    if failures:
        raise RuntimeError(f'{len(failures)} variant(s) failed')


if __name__ == '__main__':
    main()
