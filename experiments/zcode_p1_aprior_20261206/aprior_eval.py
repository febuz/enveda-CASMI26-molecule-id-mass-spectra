"""P1 panel evaluation: does a structure->adduct propensity (APRIOR-style, trained on train-role identities) add ranking
information inside same-mass dev pools, beyond the contract LLR? Read-only; no production training, no holdout, no slots.
"""
from pathlib import Path
import os
import numpy as np

from runtime_contract import engine2_load_prepared, engine2_fp_rows, engine2_candidate_features, ROLE_NAMES
from recovered_prepare.common import ADDUCTS, own_sha
from engine2_mass import neutral_mass_index

INPUT = Path(os.environ.get('P1_INPUT', '/kaggle/input'))
OUTPUT = Path(os.environ.get('P1_OUTPUT', '/kaggle/working'))
SEED = 20261205
PPM, MIN_DA = 10.0, 0.003
MAX_GROUPS = 3000
LAM = 0.5

ACID_BASE_SMARTS = (  # the acid/base count block of the public APRIOR recipe
    '[CX3](=[OX1])[OX2H1]', '[SX4](=[OX1])(=[OX1])[OX2H1]', '[OX2H1][c]', 'c1nnn[nH]1', '[nX2H1]',
    '[NX3;H2,H3;!$(NC=[OX1])]', '[NX3;H1;!$(NC=[OX1])]', '[CX3](=[OX1])[NX3H3]', '[CX3](=[OX1])[NX3H2]',
    '[CX3](=[OX1])[OX2H0]', '[CX3](=[OX1])[OX2][#6]', '[#6][OX2H1]', '[NX3][CX3]=[OX1]', '[OX2H][X4]',
    '[F,Cl,Br,I]', '[NX3;H0;!$(NC=[OX1]);!$(NC=[SX4])]')
DESCRIPTOR_NAMES = ('ExactMolWt', 'MolLogP', 'TPSA', 'HBD', 'HBA', 'NumRings', 'Rotatable', 'FrCSP3',
                    'HeavyAtoms', 'AromRings', 'FormalCharge')


def identity_features(smiles):
    """Morgan count FP (1024, r=2) + acid/base SMARTS counts + 11 RDKit descriptors; None if unparseable."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors, Descriptors, rdFingerprintGenerator
    RDLogger.DisableLog('rdApp.*')
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=1024)
    counts = np.asarray(gen.GetCountFingerprintAsNumPy(mol), np.float32)
    smarts = np.asarray([len(mol.GetSubstructMatches(Chem.MolFromSmarts(p))) for p in ACID_BASE_SMARTS], np.float32)
    desc = np.asarray([Descriptors.ExactMolWt(mol), Descriptors.MolLogP(mol), rdMolDescriptors.CalcTPSA(mol),
                       rdMolDescriptors.CalcNumHBD(mol), rdMolDescriptors.CalcNumHBA(mol),
                       rdMolDescriptors.CalcNumRings(mol), rdMolDescriptors.CalcNumRotatableBonds(mol),
                       rdMolDescriptors.CalcFractionCSP3(mol), mol.GetNumHeavyAtoms(),
                       rdMolDescriptors.CalcNumAromaticRings(mol), Chem.GetFormalCharge(mol)], np.float32)
    return np.concatenate([counts, smarts, desc])


def identity_adduct_sets(data):
    """Identity -> set of observed adduct indices, from usable spectra only (all roles; the label needs no role)."""
    meta = data['meta']
    valid = meta['valid'].astype(bool)
    out = {}
    for iid, a in zip(np.asarray(meta['iid'])[valid], np.asarray(meta['adduct'])[valid]):
        out.setdefault(int(iid), set()).add(int(a))
    return out


def train_aprior_models(data, adduct_sets, min_positives=200):
    """One LightGBM per observed adduct on train-role identities; label = identity shows that adduct."""
    import lightgbm as lgb
    structures = data['structures']
    train_ids = np.flatnonzero(np.asarray(data['structure_roles']) == 0)
    feats, labels, cache, unparseable = {}, {}, {}, 0
    for iid in train_ids:
        smi = structures['smiles'][int(iid)]
        f = cache.get(smi)
        if f is None:
            f = identity_features(smi)
            if f is None:
                unparseable += 1
                continue
            cache[smi] = f
        feats[int(iid)] = f
        labels[int(iid)] = adduct_sets.get(int(iid), set())
    order = sorted(feats)
    X = np.stack([feats[i] for i in order])
    models, table = {}, []
    for a, name in enumerate(ADDUCTS):
        if name == '<unk>':
            continue
        y = np.asarray([1 if a in labels[i] else 0 for i in order], np.int32)
        positives = int(y.sum())
        if positives < min_positives or positives > len(y) - min_positives:
            table.append({'adduct': name, 'positives': positives, 'trained': False})
            continue
        spw = min(10., (len(y) - positives) / max(positives, 1))
        models[a] = lgb.train({'objective': 'binary', 'learning_rate': .05, 'num_leaves': 63, 'seed': SEED,
                               'scale_pos_weight': spw, 'verbose': -1},
                              lgb.Dataset(X, y), num_boost_round=300)
        table.append({'adduct': name, 'positives': positives, 'trained': True, 'scale_pos_weight': round(spw, 2)})
    return models, table, {'train_identities': len(order), 'unparseable': unparseable,
                           'feature_dim': int(X.shape[1]),
                           'feature_names': ('morgan1024',) + tuple(f'smarts{i}' for i in range(len(ACID_BASE_SMARTS))) + DESCRIPTOR_NAMES}


def batch_loglik(models, data, candidate_ids, adduct_sets):
    """Predict once per model on all candidate features, then the Bernoulli LL per candidate (clipped at 1e-3)."""
    structures = data['structures']
    unique_ids = np.asarray(sorted(set(int(c) for c in candidate_ids)))
    cache, X_rows, X_ids, unparseable = {}, [], [], 0
    for iid in unique_ids:
        smi = structures['smiles'][int(iid)]
        f = cache.get(smi)
        if f is None:
            f = identity_features(smi)
            if f is None:
                unparseable += 1
                continue
            cache[smi] = f
        X_rows.append(f)
        X_ids.append(int(iid))
    X = np.stack(X_rows).astype(np.float32)
    eps = 1e-3
    ll = {i: 0. for i in X_ids}
    per_model = {}
    for a, model in models.items():
        per_model[a] = np.clip(model.predict(X, num_threads=4), eps, 1 - eps)
    for row, iid in enumerate(X_ids):
        label_set = adduct_sets.get(iid, set())
        ll[iid] = float(sum(np.log(per_model[a][row]) if a in label_set else np.log1p(-per_model[a][row])
                            for a in models))
    return ll, unparseable


# ranking/metrics follow the engine-2 proof notebook
from engine2_eval import (build_groups, select_groups, rank_metrics, bootstrap_delta, calibration, show,  # noqa: E402
                          rank_groups, bit_metrics, debug_example)
