"""Remote CPU chemical regression checks; no competition labels used."""
import json
from pathlib import Path
import tempfile

from production import *


def verify_production():
    checks = {}

    def make(smiles, legacy_smiles=None):
        legacy = None
        if legacy_smiles is not None:
            old = Chem.MolFromSmiles(legacy_smiles)
            legacy = dict(smiles=legacy_smiles, mono_mass=rdMolDescriptors.CalcExactMolWt(old), ik14=None)
        return production_structure_record(('fixture', 0, '123', smiles, 'a'*64, legacy, {}, 'fixture'))

    r = make('CC[C@H](O)C(=O)O')
    s = make('CC[C@@H](O)C(=O)O')
    u = make('CCC(O)C(=O)O')
    checks['valid_stereo_molecule'] = r['link']['status'] == 'accepted'
    checks['enantiomers_remain_distinct'] = r['structure']['structure_id'] != s['structure']['structure_id']
    checks['unspecified_is_distinct'] = u['structure']['structure_id'] not in (r['structure']['structure_id'], s['structure']['structure_id'])
    checks['stereo_status_complete'] = r['structure']['stereo_status'] == 'complete'
    checks['unspecified_preserved'] = u['structure']['stereo_status'] == 'unspecified'
    reorder = make('O=C(O)[C@@H](O)CC')
    checks['atom_order_invariance'] = reorder['structure']['structure_id'] == r['structure']['structure_id']
    recovery = make('CC[C@H](O)C(=O)O', 'CCC(O)C(=O)O')
    checks['same_cid_verified_recovery'] = recovery['audit']['recovery_status'] == 'restored_from_same_cid'
    unknown = make('CCC(O)C(=O)O', 'CCC(O)C(=O)O')
    checks['unknown_not_claimed_restored'] = unknown['audit']['recovery_status'] == 'source_stereo_unspecified'
    mismatch = make('CC[C@H](O)C(=O)O', 'CCCOCC(=O)O')
    checks['mismatched_connectivity_quarantined'] = mismatch['link']['status'] == 'quarantined'
    checks['mismatch_not_published'] = mismatch['structure'] is None
    e, z = make('CC/C=C/CCCCCCO'), make('CC/C=C\\CCCCCCO')
    checks['ez_distinct'] = e['structure']['structure_id'] != z['structure']['structure_id']
    checks['ez_recovery'] = make('CC/C=C/CCCCCCO', 'CCC=CCCCCCCO')['audit']['recovery_status'] == 'restored_from_same_cid'
    relative = make('C[C@H](O)[C@H](O)CCCC |&1:1,3|')
    checks['relative_stereo_preserved'] = (relative['structure']['stereo_status'] == 'relative_only'
                                          and 'STEREO_AND' in relative['structure']['enhanced_stereo_json'])
    checks['isotopes_preserved'] = make('[13CH3]C[C@H](O)C(=O)O')['structure']['isotope_atom_count'] == 1
    checks['salt_excluded'] = make('CC[C@H](O)C(=O)O.Cl')['link']['status'] == 'excluded'
    checks['metal_excluded'] = make('[Ru]CCCCCCCCCC')['link']['status'] == 'excluded'
    checks['invalid_quarantined'] = make('invalid')['link']['status'] == 'invalid'
    checks['full_smiles_roundtrip'] = Chem.MolToSmiles(Chem.MolFromSmiles(r['structure']['isomeric_smiles'])) == r['structure']['isomeric_smiles']
    checks['fingerprint_distinguishes_chirality'] = r['fps'][1]['packed_bits'] != s['fps'][1]['packed_bits']
    checks['nonchiral_fingerprint_equal'] = r['fps'][0]['packed_bits'] == s['fps'][0]['packed_bits']
    checks['fingerprint_popcounts'] = all(sum(b.bit_count() for b in f['packed_bits']) == f['on_bit_count'] for f in r['fps'])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for table, records in [('chemical_structure', [r['structure']]), ('fingerprints_sparse', r['fps']),
                               ('production_source_links', [r['link']]), ('stereo_recovery_audit', [recovery['audit']])]:
            out = production_write(root, table, records, 'fixture')
            checks['arrow_roundtrip_' + table] = pl.read_parquet(root / out['path']).height == len(records)
    checks['no_pandas'] = 'pandas' not in sys.modules
    report = dict(passed=all(checks.values()), checks=checks, rdkit=rdBase.rdkitVersion,
                  code_sha256=production_digest(HERE / 'production.py'))
    print(json.dumps(report, indent=2))
    if not report['passed']:
        raise AssertionError('Chemical regression failure')
    return report


if __name__ == '__main__':
    verify_production()
