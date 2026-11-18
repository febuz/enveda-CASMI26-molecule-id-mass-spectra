"""Raw measured spectra -> candidate-derived formula hypotheses -> MIST tensors.

No true formula, structure label or target fingerprint is opened. This probe is
an input-contract test, not identification accuracy or a chosen ensemble.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import sys
import time
import collections

assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors
from mist.data.featurizers import assign_subformulae
from mist.utils import chem_utils
from polars_catalogue_inference import load_baseline_catalogue, query_groups


def main():
    parser = argparse.ArgumentParser()
    for name in ('queries', 'assets', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    a = parser.parse_args();a.out.mkdir(exist_ok=True);start = time.monotonic()
    queries = pl.read_parquet(a.queries)
    catalogue = load_baseline_catalogue(a.assets)
    groups = [g for g in query_groups(queries) if any(r['adduct'] in chem_utils.ION_LST for r in g[2])][:8]
    masses = catalogue['mass'].to_numpy()
    rows = [];meta = []
    for mid, mass, spectra in groups:
        tolerance = max(.003, mass*30e-6)
        lo = int(np.searchsorted(masses, mass-tolerance));hi = int(np.searchsorted(masses, mass+tolerance, side='right'))
        formulas = collections.Counter();errors = {}
        for smiles in catalogue.slice(lo, hi-lo)['smiles']:
            molecule = Chem.MolFromSmiles(smiles)
            if molecule is None or any(atom.GetIsotope() for atom in molecule.GetAtoms()):
                continue
            formula = rdMolDescriptors.CalcMolFormula(molecule)
            try:
                dense = chem_utils.formula_to_dense(formula)
            except (ValueError, KeyError):
                continue
            combinations = int(np.prod([int(count)+1 for index, count in enumerate(dense)
                                        if chem_utils.VALID_ELEMENTS[index] != 'H'], dtype=np.int64))
            if combinations > 200000:
                continue
            formulas[formula] += 1
            errors[formula] = min(errors.get(formula, float('inf')), abs(Descriptors.ExactMolWt(molecule)-mass))
        hypotheses = sorted(formulas, key=lambda f: (errors[f], -formulas[f], f))[:4]
        for spectrum in spectra:
            ion = spectrum['adduct']
            if ion not in chem_utils.ION_LST:
                continue
            mz = np.asarray(spectrum['ms2_mzs'], float);intensity = np.asarray(spectrum['ms2_normalized_intensities'], float)
            keep = np.isfinite(mz)&np.isfinite(intensity)&(mz > 0)&(mz <= spectrum['precursor_mz']+1)&(intensity > 0)
            mz = mz[keep];intensity = intensity[keep]
            if not len(mz):
                continue
            intensity = np.sqrt(intensity/max(float(intensity.max()), 1e-12))
            top = np.argsort(-intensity, kind='stable')[:60];mz = mz[top];intensity = intensity[top]
            for formula in hypotheses:
                assigned = assign_subformulae({'cand_form': formula, 'cand_ion': ion,
                    'output_tbl': {'mz': mz.tolist(), 'ms2_inten': intensity.tolist()}}, 20.)['output_tbl']
                top = np.argsort(-np.asarray(assigned['ms2_inten']), kind='stable')[:10] if assigned else []
                fragments = [assigned['formula'][i] for i in top] if assigned else []
                values = [assigned['ms2_inten'][i] for i in top] if assigned else []
                length = len(fragments)+1
                form = np.zeros((11, 18), np.int16);ions = np.zeros(11, np.uint8)
                intens = np.zeros(11, np.float32);types = np.zeros(11, np.uint8)
                form[:length] = [chem_utils.formula_to_dense(f) for f in fragments+[formula]]
                ions[:length] = chem_utils.get_ion_idx(ion);intens[:length] = values+[1.];types[length-1] = 3
                instrument = chem_utils.get_instr_idx(spectrum.get('instrument_type', 'unknown'))
                rows.append((form, ions, intens, types, length, instrument))
                meta.append({'molecule_id': mid, 'formula_hypothesis': formula, 'assigned_fragments': length-1,
                             'adduct': ion, 'formula_source': 'mass-compatible catalogue structures', 'true_formula_read': False})
    assert rows, 'No supported raw inputs'
    np.savez_compressed(a.out/'mist_raw_features.npz', form_vec=np.stack([r[0] for r in rows]),
        ion_vec=np.stack([r[1] for r in rows]), intens=np.stack([r[2] for r in rows]),
        types=np.stack([r[3] for r in rows]), num_peaks=np.asarray([r[4] for r in rows]),
        instruments=np.asarray([r[5] for r in rows]))
    pl.DataFrame(meta).write_csv(a.out/'raw_feature_rows.csv')
    report = {'status': 'passed_raw_feature_contract', 'feature_rows': len(rows), 'molecules': len(groups),
        'formula_hypotheses_per_molecule_max': 4, 'true_formula_or_label_read': False,
        'target_fingerprints_read': False, 'pandas_imported': 'pandas' in sys.modules,
        'seconds': time.monotonic()-start, 'identification_accuracy_measured': False}
    assert not report['pandas_imported']
    (a.out/'raw_feature_report.json').write_text(json.dumps(report, indent=2));print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
