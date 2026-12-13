"""Synthetic prepared set in exactly the format of recovered_prepare/prepare.py, for tests on the laptop.

Real small molecules (RDKit), grouped so that isomers share one exact mass. Each spectrum is built from the molecule's own
fingerprint bits: each of the first 16 bit positions (those that separate isomers) puts a peak 2 Da apart, so a small fingerprint model can learn the mapping
and a ranking test has a known right answer. No real spectra, no training data; several hundred identities.
Usage: python make_synth.py <destination>   (then engine2_load_prepared(destination) works)
"""
from pathlib import Path
import hashlib, json, sys
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem
from rdkit.Chem import rdMolDescriptors

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'own_engine2_recovery_20261205'))
from recovered_prepare.common import own_structure, own_peaks, ADDUCTS
sys.path.insert(0, str(HERE.parents[1]/'campaign_20261117'))
from numeric_contract import neutral_mass, ELECTRON

RAW_TRAIN_SHA = '9423f90ec08b941a9646b535bf0606183e86ff0c5a297978f5a70693d41bcd98'   # the constant the loader demands
SALT = 'synthetic-tests-only'
ALKYLS = ['C', 'CC', 'CCC', 'CCCC', 'CCCCC', 'CCCCCC', 'C(C)C', 'CC(C)C', 'C(C)CC', 'CC(C)CC',
          'C(C)(C)C', 'C(C)(C)CC', 'CCC(C)C', 'CCCC(C)C', 'C1CC1', 'C1CCC1', 'C1CCCC1', 'CC(C)C(C)C',
          'C(C)C(C)(C)C', 'CCC(C)(C)C', 'CC(C)CC(C)C', 'C(C)(C)C(C)(C)C', 'CCCC(C)(C)C', 'CC(C)(C)CC']
TEMPLATES = ['ROC(=O)c1ccccc1', 'ROC(=O)Cc1ccccc1', 'RNC(=O)c1ccccc1', 'RNC(=O)Cc1ccccc1', 'ROc1ccccc1', 'Rc1ccc(O)cc1',
             'Rc1ccc(N)cc1', 'ROCc1ccccc1', 'RNC(=O)OCc1ccccc1', 'RCC(=O)c1ccccc1', 'Rc1ccc(OC)cc1', 'Rc1ccc(C(=O)OC)cc1',
             'ROC(=O)c1ccc(C)cc1', 'RNC(=O)c1ccc(C)cc1', 'ROc1ccc(C)cc1', 'Rc1ccccc1C(=O)OC', 'Rc1ccc(F)cc1', 'Rc1ccc(Cl)cc1',
             'ROc1cccc(C)c1', 'Rc1cc(C)c(O)cc1', 'RNC(C)=O', 'RNC(=O)c1ccc(OC)cc1', 'ROc1ccc(Cl)cc1', 'RCC(=O)Oc1ccccc1',
             'Rc1ccc(CC(=O)OC)cc1', 'ROCCc1ccccc1', 'RN(C)C=O', 'Rc1ccc(NC(C)=O)cc1', 'ROc1ccc(N)cc1', 'Rc1ccccc1OC']


def precursor_of(mass, adduct):
    """Inverse of the production neutral_mass for one-charged adducts."""
    if adduct == '[M+H]+':
        return mass + 1.00782503223 - ELECTRON
    if adduct == '[M+Na]+':
        return mass + 22.98976928 - ELECTRON
    if adduct == '[M-H]-':
        return mass - 1.00782503223 + ELECTRON
    raise ValueError(adduct)


SIGNAL_POSITIONS = 16   # only the first positions carry a peak; they sit 2 Da apart, so a tiny model can tell them apart


def mz_of(position):
    return 40. + 2.0*np.asarray(position)


def build(destination):
    destination = Path(destination); destination.mkdir(parents=True, exist_ok=True)
    assert rdkit.__version__ == '2026.03.3'
    smiles = sorted({t.replace('R', r) for t in TEMPLATES for r in ALKYLS})
    records = []
    for s in smiles:
        made = own_structure(s)
        if made is not None and made[2] >= 120.:
            mol = Chem.MolFromSmiles(s)
            records.append((rdMolDescriptors.CalcMolFormula(mol), made[0], made[1], made[2], made[3], s))
    formula_count = {f: sum(1 for r in records if r[0] == f) for f in {r[0] for r in records}}
    by_key = {}; formula_of = {}
    for r in records:                      # two SMILES can canonicalise to one identity; keep the first
        by_key.setdefault(r[1], r); formula_of.setdefault(r[1], r[0])
    keys = sorted(by_key); ni = len(keys)
    packed = np.stack([by_key[k][4] for k in keys])
    full = np.unpackbits(packed, axis=1)
    # roles: deterministic shuffle, then 50 % train, 25 % ranker, 20 % dev, 5 % holdout
    order = np.random.default_rng(7).permutation(ni); roles = np.empty(ni, dtype='<U7')
    cut1, cut2, cut3 = ni*7//10, ni*4//5, ni*19//20      # 70 % train, 10 % ranker, 15 % dev, 5 % holdout
    roles[order[:cut1]] = 'train'; roles[order[cut1:cut2]] = 'ranker'; roles[order[cut2:cut3]] = 'dev'; roles[order[cut3:]] = 'holdout'
    role_ids = np.asarray([['train', 'ranker', 'dev', 'holdout'].index(r) for r in roles], np.uint8)
    frequency = full[role_ids == 0].mean(0)
    ok = (frequency >= .2) & (frequency <= .8)
    # the first bit positions carry the signal peaks, so they must separate isomers: rank bits by how many isomer groups they vary in
    groups = {}
    for i, k in enumerate(keys):
        groups.setdefault(formula_of[k], []).append(i)
    discriminates = np.zeros(full.shape[1], np.int64)
    for members in groups.values():
        if len(members) > 1:
            share = full[members].mean(0); discriminates += ((share > 0) & (share < 1)).astype(np.int64)
    order_bits = sorted(np.flatnonzero(ok), key=lambda b: (-discriminates[b], b))
    signal_bits = [b for b in order_bits if discriminates[b] > 0][:SIGNAL_POSITIONS]
    mask = np.asarray(signal_bits + [b for b in order_bits if b not in signal_bits])[:40]    # 16 signal bits and 24 others: few enough for a tiny test model
    nbits = len(mask)
    fingerprints = np.packbits(full[:, mask], axis=1)
    masses = np.asarray([by_key[k][3] for k in keys], np.float64)
    # spectra: 1-3 views per identity, one adduct/instrument/mode per identity
    rows = []
    for iid in range(ni):
        rng = np.random.default_rng(1000+iid)
        adduct = ['[M+H]+', '[M+H]+', '[M+H]+', '[M+Na]+', '[M-H]-'][iid % 5]
        instrument = iid % 3; mode = 1. if adduct != '[M-H]-' else -1.
        precursor = precursor_of(masses[iid], adduct)
        on = np.flatnonzero(full[iid, mask]); signal = on[on < SIGNAL_POSITIONS]     # positions 0..39: one peak per bit
        for view in range(2 + iid % 2):   # two or three views per identity
            keep = signal[rng.random(len(signal)) < .8]                 # each view shows 80 % of the signal bits
            m = np.concatenate([mz_of(keep) + rng.normal(0, .002, len(keep)), rng.uniform(40, min(precursor*.95, 121.), 10)])
            v = np.concatenate([rng.uniform(.1, 1, len(keep)), rng.uniform(.02, .1, 10)])
            pm, pv = own_peaks(m.tolist(), v.tolist(), precursor)
            rows.append((iid, adduct, instrument, mode, precursor, [10., 20., 40.][view], pm, pv))
    n = len(rows)
    mz = np.lib.format.open_memmap(destination/'mz.npy', mode='w+', dtype=np.float32, shape=(n, 128))
    intensity = np.lib.format.open_memmap(destination/'intensity.npy', mode='w+', dtype=np.float32, shape=(n, 128))
    valid = np.zeros(n, bool)
    for j, r in enumerate(rows):
        mz[j] = 0; intensity[j] = 0; mz[j, :len(r[6])] = r[6]; intensity[j, :len(r[7])] = r[7]; valid[j] = bool(len(r[6]))
    mz.flush(); intensity.flush(); del mz, intensity
    np.save(destination/'fingerprints.npy', fingerprints, allow_pickle=False)
    np.save(destination/'fp_bits.npy', mask, allow_pickle=False)
    np.save(destination/'structure_roles.npy', role_ids, allow_pickle=False)
    np.save(destination/'masses.npy', masses, allow_pickle=False)
    pl.DataFrame({'iid': list(range(ni)), 'metric_key': keys, 'smiles': [by_key[k][2] for k in keys],
                  'mass': masses, 'role': list(roles)}).write_parquet(destination/'structures.parquet')
    ad = {name: i for i, name in enumerate(ADDUCTS)}
    np.savez(destination/'spectrum_meta.npz', iid=np.asarray([r[0] for r in rows], np.int32), raw_row=np.arange(n, dtype=np.int64),
             precursor=np.asarray([r[4] for r in rows], np.float32),
             adduct=np.asarray([ad[r[1]] for r in rows], np.int16), instrument=np.asarray([r[2] for r in rows], np.int8),
             energy=np.asarray([r[5] for r in rows], np.float32), mode=np.asarray([r[3] for r in rows], np.float32), valid=valid)
    (destination/'excluded_keys.json').write_text('[]')
    # the loader checks the source binding against the sealed recovered_prepare files, so the real binding must be present
    binding = HERE.parents[1]/'own_engine2_recovery_20261205/recovered_prepare/source_binding.json'
    (destination/'source_binding.json').write_bytes(binding.read_bytes())
    receipt = {'status': 'PREPARED', 'raw_train_sha256': RAW_TRAIN_SHA, 'rdkit': rdkit.__version__, 'pandas_available': False,
               'raw_rows': n, 'spectra': n, 'usable_spectra': int(valid.sum()), 'invalid_smiles': 0, 'excluded_metric_identities': 0,
               'identities': ni, 'selected_bits': nbits, 'bit_mask_fit_role': 'train only', 'roles': {r: int((roles == r).sum()) for r in ('train', 'ranker', 'dev', 'holdout')},
               'split_salt': SALT, 'role_identity_overlap': 0, 'all_canonical_aliases_share_role': True, 'upstream_checkpoints_loaded': False,
               'upstream_prepared_arrays_loaded': False, 'seconds': 0., 'synthetic': True,
               'files': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(destination.iterdir()) if p.is_file()}}
    (destination/'preparation_receipt.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps({k: receipt[k] for k in ('spectra', 'identities', 'selected_bits', 'roles')} | {'isomer_groups': sum(1 for f in set(r[0] for r in records) if formula_count[f] > 1)}))
    return destination


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else Path('/tmp/zc_tools/synth_prepared'))
