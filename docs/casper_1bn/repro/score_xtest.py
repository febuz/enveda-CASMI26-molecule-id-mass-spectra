"""Score a CASMI submission.csv on the 680-molecule clean subset of tanakaai24's local-CV set.

Scoring logic is taken from tanakaai24/casmi26-local-cv-and-private-scores (Apache 2.0):
stereo stripped, RDKit tautomer canonicalisation, InChIKey first 14 characters, with the
same composition pre-filter. Only difference: it scores a subset instead of all 790.
Needs rdkit==2026.3.3 for bit-exact agreement with their archived keys.

    python3 score_xtest.py SUBMISSION.csv ANSWERS.csv IDS.csv
"""
import csv, sys
from collections import Counter
from functools import lru_cache
from rdkit import Chem, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize

ENUM = rdMolStandardize.TautomerEnumerator()

@lru_cache(maxsize=100000)
def canonical_key(smiles):
    with rdBase.BlockLogs():
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return ""
            Chem.RemoveStereochemistry(mol)
            mol = ENUM.Canonicalize(mol)
            return Chem.MolToInchiKey(mol)[:14]
        except (RuntimeError, ValueError, OverflowError):
            return ""

@lru_cache(maxsize=100000)
def composition(smiles):
    with rdBase.BlockLogs():
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is not None:
                return Counter(a.GetSymbol() for a in mol.GetAtoms() if a.GetAtomicNum() != 1)
        except (RuntimeError, ValueError, OverflowError):
            pass
    return None

def load_answers(path, ids):
    keep = set(ids)
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if r["molecule_id"] in keep]
    bad = sum(canonical_key(r["smiles"]) != r["ik14"] for r in rows)
    if bad:
        raise ValueError(f"{bad} answer keys differ from RDKit output; check the RDKit version")
    return {r["molecule_id"]: (r["smiles"], r["ik14"]) for r in rows}

def score(sub_path, answers):
    pred = {r["molecule_id"]: r["smiles"] for r in csv.DictReader(open(sub_path, encoding="utf-8"))}
    missing = set(answers) - set(pred)
    if missing:
        raise ValueError(f"{len(missing)} molecules missing from the submission")
    ranks = {}
    for mid, (ans_smi, ik14) in answers.items():
        want = composition(ans_smi)
        pos = 0
        for i, g in enumerate([v.strip() for v in pred[mid].split(";") if v.strip()][:25], 1):
            if composition(g) != want:
                continue
            if canonical_key(g) == ik14:
                pos = i
                break
        ranks[mid] = pos
    n = len(ranks)
    mrr = sum(1.0 / p for p in ranks.values() if p) / n
    return {"molecules": n, "mrr": mrr, "top1": sum(p == 1 for p in ranks.values()),
            "hit_at_25": sum(p > 0 for p in ranks.values())}, ranks

if __name__ == "__main__":
    ids = [r["molecule_id"] for r in csv.DictReader(open(sys.argv[3]))]
    summary, _ = score(sys.argv[1], load_answers(sys.argv[2], ids))
    print(summary)
