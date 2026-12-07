"""Conservative final-list mass/adduct guard. Reorders, never drops candidates."""
import csv
import hashlib
import json
import math
import time
from collections import defaultdict
from pathlib import Path

from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors

PROTON = 1.007276466621
WATER = 18.010564684030
ADDUCTS = {
    '[M+H]+': (1, PROTON), '[M-H]-': (1, -PROTON),
    '[M+Na]+': (1, 22.989220702), '[M+K]+': (1, 38.9631579064),
    '[M+NH4]+': (1, 18.033825553), '[M+Cl]-': (1, 34.969401262),
    '[M+CH2O2-H]-': (1, 44.9982028514),
    '[M-H2O+H]+': (1, PROTON-WATER),
    '[M-2H2O+H]+': (1, PROTON-2*WATER),
    '[M-H2O-H]-': (1, -PROTON-WATER),
}
PPM = 50.0
ABS_DA = 0.01
ISOTOPE_STEP = 1.00335483507


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def tolerance(mz):
    return max(ABS_DA, abs(mz)*PPM*1e-6)


def query_observations(rows):
    out = []
    for row in rows:
        adduct, mz = row.get('adduct'), row.get('precursor_mz')
        if adduct not in ADDUCTS or mz is None or not math.isfinite(mz) or mz <= 0:
            return None
        charge, delta = ADDUCTS[adduct]
        out.append((float(mz), charge, delta))
    if not out:
        return None
    neutral = [mz*z-delta for mz, z, delta in out]
    if min(neutral) <= 0 or max(neutral)-min(neutral) > 2*tolerance(max(neutral)):
        return None
    return out


def candidate_state(smiles, observations):
    if observations is None:
        return 'unknown', None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None or Chem.GetFormalCharge(mol) != 0 or len(Chem.GetMolFrags(mol)) != 1:
        return 'unknown', None
    mass = rdMolDescriptors.CalcExactMolWt(mol)
    errors, isotope_ambiguous = [], False
    for mz, z, delta in observations:
        predicted = (mass+delta)/z
        if predicted <= 0:
            return 'unknown', None
        diff = mz-predicted
        errors.append(abs(diff)/predicted*1e6)
        if abs(diff) <= tolerance(predicted):
            return 'compatible', min(errors)
        # A broad isotope neighbourhood is deliberately retained, not assigned.
        if any(abs(diff*z-k*ISOTOPE_STEP) <= 0.03 for k in (-2, -1, 1, 2)):
            isotope_ambiguous = True
        # Training metadata contain occasional adduct/cluster misannotations.
        # An alternative common ion state is uncertainty, never extra evidence.
        for n in (1, 2, 3):
            for other_z, other_delta in ADDUCTS.values():
                alternate = (n*mass+other_delta)/other_z
                if alternate > 0 and abs(mz-alternate) <= tolerance(alternate):
                    isotope_ambiguous = True
    return ('unknown' if isotope_ambiguous else 'conflict'), min(errors)


def reorder(smiles, observations):
    states = [candidate_state(s, observations) for s in smiles]
    indices = sorted(range(len(smiles)), key=lambda i: states[i][0] == 'conflict')
    ordered = [smiles[i] for i in indices]
    if len(ordered) != len(smiles) or sorted(ordered) != sorted(smiles):
        raise ValueError('Candidate preservation invariant failed')
    return ordered, [{'index': i, 'state': state, 'min_abs_ppm': error}
                     for i, (state, error) in enumerate(states)]


def run(work='/kaggle/working', inp='/kaggle/input'):
    import polars as pl
    if rdBase.rdkitVersion != '2026.03.3':
        raise RuntimeError('RDKit 2026.03.3 required')
    start = time.monotonic(); work = Path(work); inp = Path(inp)
    comp = 'enveda-CASMI26-molecule-id-mass-spectra'
    choices = [p for p in (inp/'competitions'/comp/'test.parquet', inp/comp/'test.parquet') if p.is_file()]
    if len(choices) != 1:
        raise ValueError('Expected exactly one competition test parquet')
    test = pl.read_parquet(choices[0], columns=['molecule_id', 'adduct', 'precursor_mz'])
    grouped = defaultdict(list)
    for row in test.iter_rows(named=True):
        grouped[str(row['molecule_id'])].append(row)
    source = work/'submission.csv'
    rows = list(csv.DictReader(source.open(newline='', encoding='utf-8-sig')))
    if not rows or len({r['molecule_id'] for r in rows}) != len(rows):
        raise ValueError('Missing or duplicate output query IDs')
    old_sha = sha(source); changed = top1 = conflicts = unknown = 0; details = []
    for row in rows:
        mid = row['molecule_id']
        if mid not in grouped:
            raise ValueError('Submission query missing from test metadata')
        original = row['smiles'].split(';')
        obs = query_observations(grouped[mid])
        ordered, states = reorder(original, obs)
        changed += ordered != original; top1 += ordered[0] != original[0]
        conflicts += sum(s['state'] == 'conflict' for s in states)
        unknown += sum(s['state'] == 'unknown' for s in states)
        row['smiles'] = ';'.join(ordered)
        details.append({'molecule_id': mid, 'changed': ordered != original,
                        'views': len(grouped[mid]), 'states_in_original_order': states})
    # Save the exact incoming CSV and commit the new one atomically. The existing
    # final audit cell rebuilds detail/key/source-policy artefacts afterwards.
    backup = work/'submission.pre_massguard.csv'
    if backup.exists():
        raise ValueError('Mass guard already executed in this working directory')
    backup.write_bytes(source.read_bytes())
    tmp = work/'submission.massguard.pending.csv'
    with tmp.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['molecule_id', 'smiles'], lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    tmp.replace(source)
    (work/'massguard_details.json').write_text(json.dumps(details, indent=1, allow_nan=False)+'\n')
    report = {'stage':'codex_massguard', 'status':'passed', 'queries':len(rows),
              'changed_lists':int(changed), 'top1_changed':int(top1), 'conflicting_candidates':int(conflicts),
              'unknown_candidates':int(unknown), 'candidate_strings_removed':0,
              'input_sha256':old_sha, 'output_sha256':sha(source), 'code_sha256':sha(__file__),
              'test_metadata_sha256':sha(choices[0]), 'ppm':PPM, 'abs_da':ABS_DA,
              'rdkit':rdBase.rdkitVersion, 'seconds':time.monotonic()-start,
              'quality_measured':False, 'labels_used':False}
    (work/'massguard_report.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    print(json.dumps(report),flush=True)
    return report
