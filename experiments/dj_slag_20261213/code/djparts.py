"""Structure parts of a SMILES: own chemical classes (SMARTS) and Morgan environments of radius 0-3. Same result as jevsim/leer50k.envs."""
import json
from pathlib import Path

import numpy as np

_S = {}


def _load():
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdFingerprintGenerator as FG
    RDLogger.DisableLog('rdApp.*')
    H = Path(__file__).resolve().parent
    z = np.load(H / 'jev_rules.npz')
    classes = [[Chem.MolFromSmarts(x) for x in c[2]] for c in json.loads((H / 'jev_classes.json').read_text())]
    assert all(q is not None for c in classes for q in c)
    need = set((-1 - z['voc'][z['voc'] < 0]).tolist())
    _S.update(voc=z['voc'], cls=[(i, c) for i, c in enumerate(classes) if i in need], gen=FG.GetMorganGenerator(3, includeChirality=False), Chem=Chem)


def parts(smiles):
    """List of index arrays into the part vocabulary."""
    if not _S:
        _load()
    Chem, voc, out = _S['Chem'], _S['voc'], []
    for s in smiles:
        m = Chem.MolFromSmiles(s) if s else None
        if m is None:
            out.append(np.zeros(0, np.int32))
            continue
        Chem.RemoveStereochemistry(m)
        e = np.array([-1 - i for i, c in _S['cls'] if any(m.HasSubstructMatch(q) for q in c)] + list(_S['gen'].GetSparseCountFingerprint(m).GetNonzeroElements()), np.int64)
        j = np.minimum(np.searchsorted(voc, e), len(voc) - 1)
        out.append(np.unique(j[voc[j] == e]).astype(np.int32))
    return out
