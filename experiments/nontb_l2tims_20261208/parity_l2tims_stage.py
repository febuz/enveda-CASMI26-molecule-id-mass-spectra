"""Parity test of l2tims_stage.py (Claude, 8 December 2026). Runs on node2 CPU.

1. Exactness: on the first K identities, l2tims_stage scores equal the kit's own inference.Scorer on the same raw
   spectra and candidate SMILES (max abs diff reported; must be < 1e-3).
2. Consistency with the registered read: MRR25 (pessimistic ties, truth at index 0) on the kit candidate sets
   (s2_adv/bundle/validation_candidates.npz) over the T stratum (competition spectra, timsTOF, a test adduct), using
   l2_tims best_validation_model.pt, against strata_l2_tims.json strata.T. The stage reads raw train.parquet spectra while
   the registered read used the float16 peaks of peaks.bin, so a small difference is expected (|delta| <= 0.005).
Usage: python3 parity_l2tims_stage.py TB_DIR TRAIN_PARQUET WORKERS K_EXACT OUT_JSON
"""
import json, sys, time
from pathlib import Path

import numpy as np
import polars as pl
import torch

from l2tims_stage import score_candidates

TEST_ADDUCTS = ['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+', '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-']


def main():
    tb, train, workers, k_exact, out = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5])
    t0 = time.monotonic(); torch.set_num_threads(8)
    work = tb / 's2_adv' / 'work'; bundle = tb / 'l2_tims' / 'bundle'
    spec = pl.read_parquet(work / 'spectra.parquet', columns=['source', 'mol_idx'])
    sm = pl.read_parquet(work / 'trackb_spectrum_meta.parquet', columns=['row', 'adduct', 'instrument'])
    tmask = ((spec['source'] == 0) & (sm['instrument'] == 'timsTOF') & sm['adduct'].is_in(TEST_ADDUCTS)).fill_null(False).to_numpy()
    cs = {int(k): v for k, v in np.load(tb / 's2_adv' / 'bundle' / 'validation_candidates.npz').items()}
    mi = spec['mol_idx'].to_numpy(); t_ids = set(mi[tmask].tolist())
    ids = [i for i in cs if i in t_ids]
    mol = pl.read_parquet(work / 'molecules.parquet', columns=['key', 'smiles']); keys = mol['key'].to_list(); smi = mol['smiles'].to_list()
    cands = pl.DataFrame({'molecule_id': [i for i in ids for _ in cs[i]], 'pos': [j for i in ids for j in range(len(cs[i]))],
                          'cand_key': [keys[c] for i in ids for c in cs[i]], 'smiles': [smi[c] for i in ids for c in cs[i]]})
    sel = np.flatnonzero(tmask & np.isin(mi, ids)); rows = sm['row'].to_numpy()[sel]
    tr = (pl.scan_parquet(train).with_row_index('row').filter(pl.col('row').is_in(rows.tolist()))
          .select('row', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'adduct', 'ionization_mode', 'collision_energy_ev').collect())
    spectra = tr.join(pl.DataFrame({'row': rows.astype(np.uint32), 'molecule_id': mi[sel]}), on='row', how='inner')
    assert spectra.height == len(sel), (spectra.height, len(sel))
    print(json.dumps({'identities': len(ids), 'candidates': cands.height, 'spectra': spectra.height, 'seconds': round(time.monotonic() - t0, 1)}), flush=True)
    res = score_candidates(cands, spectra, bundle, checkpoint='best_validation_model.pt', workers=workers, device='cpu')
    sc = res['l2tims_score'].to_numpy(); pos = cands['pos'].to_numpy(); mid = cands['molecule_id'].to_numpy()
    rr = []
    for i in ids:
        s = sc[mid == i]; p = pos[mid == i]; s = s[np.argsort(p)]; s = np.where(np.isfinite(s), s, -np.inf)
        rank = 1 + int(np.sum(s[1:] >= s[0])); rr.append(1 / rank if rank <= 25 else 0.)
    mrr = float(np.mean(rr)); reg = json.loads((tb / 'eval' / 'strata_l2_tims.json').read_text())['strata']['T']
    # exactness against the kit's own Scorer on the first k_exact identities
    sys.path.insert(0, str(bundle)); import inference as KI   # noqa: E402 - the kit's Scorer (features already loaded)
    scorer = KI.Scorer(bundle, checkpoint='best_validation_model.pt', device='cpu'); diffs = []
    for i in ids[:k_exact]:
        g = spectra.filter(pl.col('molecule_id') == i)
        sp = [dict(mzs=r['ms2_mzs'], intensities=r['ms2_normalized_intensities'], precursor_mz=r['precursor_mz'], adduct=r['adduct'],
                   ionization_mode=r['ionization_mode'], collision_energy=r['collision_energy_ev']) for r in g.iter_rows(named=True)]
        c = cands.filter(pl.col('molecule_id') == i).sort('pos'); kit = scorer.score_candidates(sp, c['smiles'].to_list())
        mine = sc[mid == i][np.argsort(pos[mid == i])]
        ok = np.isfinite(kit) & np.isfinite(mine); diffs.append(float(np.max(np.abs(kit[ok] - mine[ok]))) if ok.any() else 0.)
    rep = dict(identities=len(ids), mrr25_stage=mrr, mrr25_registered=reg['mrr25'], registered_identities=reg['identities'],
               delta=mrr - reg['mrr25'], exact_identities=len(diffs), max_abs_diff_vs_kit_scorer=max(diffs) if diffs else None,
               pass_exact=bool(diffs) and max(diffs) < 1e-3, pass_consistency=abs(mrr - reg['mrr25']) <= 0.005,
               seconds=round(time.monotonic() - t0, 1))
    out.write_text(json.dumps(rep, indent=2)); print('PARITY', json.dumps(rep), flush=True)


if __name__ == '__main__':
    main()
