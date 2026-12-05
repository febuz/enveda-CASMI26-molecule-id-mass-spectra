"""Does BIO5 mostly reorder same-formula candidates (which the ICE/GL same-formula re-rank then overwrites)?
Claude, 02-12, issue #27/#15 (ch.127 hypothesis test, AUDIT). Inputs: scored submission CSVs (V26e, V33a, V35a v4, V36d output).
Outputs JSON: for the BIO5 change V26e -> V33a, the share of (a) rank-1 changes and (b) discordant top-25 pairs whose two
candidates have the same molecular formula; and how much of the V26e -> V33a change survives ICE+GL (V36d) at output level.
Pure readback; no scores used. Run with an RDKit Python: python3 formula_overlap.py V26e.csv V33a.csv V35a4.csv V36d.csv out.json"""
import csv, json, sys, itertools
from rdkit import Chem, RDLogger
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
RDLogger.DisableLog('rdApp.*')
_f = {}
def formula(s):
    if s not in _f:
        m = Chem.MolFromSmiles(s); _f[s] = CalcMolFormula(m) if m else None
    return _f[s]
def load(p):
    with open(p) as fh: return {r['molecule_id']: r['smiles'].split(';')[:25] for r in csv.DictReader(fh)}
v26e, v33a, v35a, v36d = (load(p) for p in sys.argv[1:5])
r1 = r1_same = pairs = pairs_same = 0; mols_changed = 0; surv = surv_r1 = 0
for mid in sorted(v26e.keys() & v33a.keys()):
    A, B = v26e[mid], v33a[mid]
    if A != B: mols_changed += 1
    if A[0] != B[0]:
        r1 += 1; r1_same += formula(A[0]) is not None and formula(A[0]) == formula(B[0])
        surv_r1 += v36d[mid][0] == B[0]   # does the BIO5 rank-1 choice survive ICE+GL?
    ra = {c: k for k, c in enumerate(A)}; rb = {c: k for k, c in enumerate(B)}
    common = [c for c in A if c in rb]
    for x, y in itertools.combinations(common, 2):
        if (ra[x] - ra[y]) * (rb[x] - rb[y]) < 0:
            pairs += 1; pairs_same += formula(x) is not None and formula(x) == formula(y)
# baseline: share of same-formula pairs among all top-25 pairs of V26e (what a random reorder would give)
allp = alls = 0
for mid, A in v26e.items():
    for x, y in itertools.combinations(A, 2):
        allp += 1; alls += formula(x) is not None and formula(x) == formula(y)
out = {'molecules': len(v26e), 'molecules_changed_by_bio5': mols_changed, 'rank1_changes': r1, 'rank1_changes_same_formula': r1_same,
       'discordant_pairs': pairs, 'discordant_pairs_same_formula': pairs_same, 'share_discordant_same_formula': round(pairs_same / max(pairs, 1), 4),
       'baseline_share_same_formula_all_top25_pairs_v26e': round(alls / max(allp, 1), 4),
       'bio5_rank1_choice_kept_after_icegl_v36d': surv_r1, 'v36d_rank1_equals_v35a4': sum(v36d[m][0] == v35a[m][0] for m in v36d)}
json.dump(out, open(sys.argv[5], 'w'), indent=1); print(json.dumps(out))
