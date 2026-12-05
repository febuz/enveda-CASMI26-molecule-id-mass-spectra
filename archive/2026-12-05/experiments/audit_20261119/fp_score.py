"""Fingerprint-network scores for every harness-v3 panel candidate (CPU, fp32 inference).

Reproduces the v3 query groups with harness_v3.build_groups and hard-checks them against the panel
summaries (mid set and spectra per mid). Candidates are re-derived with FrozenEngine.candidates (same
records as the panels). Per group x condition: mean predicted bit probabilities over the group's spectra
(MLP, transformer, ensemble) -> probability-Tanimoto to each candidate's 4096-bit Morgan fingerprint.
fpnet excluded all enveda identities from training, so these scores are fold-safe for both parts.
"""
from pathlib import Path
import argparse, json, sys, time, importlib.util
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
import pyarrow.parquet as pq
import torch
from rdkit import Chem, RDLogger
from rdkit.Chem import rdFingerprintGenerator
from polars_catalogue_inference import FrozenEngine, load_structure_cache
from numeric_contract import neutral_mass
from harness import perturb, h
from harness_v3 import build_groups
from fpnet_train import MLP, PeakTransformer, SpecCNN, peaks_of, NPEAK, NBITS

RDLogger.DisableLog('rdApp.*')
GEN = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=NBITS, includeChirality=False)


def cand_fp(smiles, cache):
    if smiles not in cache:
        m = Chem.MolFromSmiles(smiles); bits = np.zeros(NBITS, np.float32)
        if m is not None:
            bits[list(GEN.GetFingerprint(m).GetOnBits())] = 1
        cache[smiles] = bits
    return cache[smiles]


def main():
    p = argparse.ArgumentParser()
    for n in ['train', 'test', 'assets', 'model', 'cache', 'out', 'validation_manifest', 'fpnet', 'eval_panels', 'train_panels']:
        p.add_argument('--'+n.replace('_', '-'), type=Path, required=True)
    p.add_argument('--audit-keys-json', required=True); p.add_argument('--protocol', choices=['v3', 'v4'], default='v3')
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    cfg = json.loads((a.fpnet/'fpnet_config.json').read_text()); ad_index = {x: i for i, x in enumerate(cfg['adducts'])}
    models = {}
    for name, cls in (('mlp', MLP), ('tf', PeakTransformer), ('cnn', SpecCNN)):
        path = a.fpnet/f'fpnet_{name}.pt'
        if path.exists():
            m = cls(cfg['meta_dim'], **(cfg.get('arch') or {}).get(name, {})); m.load_state_dict(torch.load(path, map_location='cpu', weights_only=True)); m.eval(); models[name] = m
    assert models, 'no fpnet checkpoints'
    torch.set_num_threads(4)
    load_structure_cache(a.cache); engine = FrozenEngine(a.assets, a.model); fpcache = {}; report = {'models': list(models)}
    try:
        for part, panels in (('eval', a.eval_panels), ('train', a.train_panels)):
            args = argparse.Namespace(train=a.train, test=a.test, validation_manifest=a.validation_manifest, audit_keys_json=a.audit_keys_json,
                                      part=part, cap_eval=150, cap_train_s1b=500, cap_train_s2=400, assets=a.assets)
            summ = pl.read_parquet(next(Path(panels).rglob(f'summary_{part}.parquet')))
            ns = dict(summ.filter(pl.col('cond') == 'clean').group_by('mid').agg(pl.col('n_spectra').first()).iter_rows())
            args.n_override = ns     # the draw of n from per_mol advances the RNG identically; rows then follow from the stored n
            if a.protocol == 'v4':
                from harness_v4 import build_groups_np
                G = build_groups_np(args)
            else:
                G = build_groups(args)
            meta, groups = G['meta'], G['groups']
            gmap = {g['mid']: g for g in groups}
            missing = [m for m in ns if m not in gmap]; bad = [m for m in ns if m in gmap and len(gmap[m]['rows']) != ns[m]]
            assert not missing and not bad, f'group reproduction failed: missing={len(missing)} spectra_mismatch={len(bad)}'
            groups = [gmap[m] for m in sorted(ns)]
            fold_safe = set(json.loads((a.fpnet/'fpnet_excluded_identities.json').read_text()))
            leaked = [g['key'] for g in groups if g['key'] not in fold_safe]
            assert not leaked, f'fpnet trained on {len(leaked)} harness identities: not fold-safe'
            log(stage='groups_verified', part=part, groups=len(groups))
            rowmeta = {r['row_id']: r for r in meta.filter(pl.col('row_id').is_in(sorted({x for g in groups for x in g['rows']})))
                       .select(['row_id', 'adduct', 'ionization_mode']+(['collision_energy_ev'] if G['has_ce'] else [])).iter_rows(named=True)}
            qids = np.asarray(sorted(rowmeta), np.int64); qpeaks = {}; off = 0
            for batch in pq.ParquetFile(a.train).iter_batches(batch_size=8192, columns=['ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']):
                lo, hi = np.searchsorted(qids, off), np.searchsorted(qids, off+len(batch))
                if hi > lo:
                    b = batch.take(qids[lo:hi]-off)
                    for rid, m_, v_, p_ in zip(qids[lo:hi], b.column(0).to_pylist(), b.column(1).to_pylist(), b.column(2).to_pylist()):
                        qpeaks[int(rid)] = (m_ or [], v_ or [], p_)
                off += len(batch)
            del meta; out = []
            conds = ('clean', 'perturbed') if part == 'eval' else ('clean',)
            for gi, g in enumerate(groups, 1):
                base = [{'molecule_id': g['mid'], 'adduct': rowmeta[r]['adduct'], 'ionization_mode': rowmeta[r]['ionization_mode'],
                         'precursor_mz': float(qpeaks[r][2]), 'ms2_mzs': list(qpeaks[r][0]), 'ms2_normalized_intensities': list(qpeaks[r][1]),
                         'ce': rowmeta[r].get('collision_energy_ev')} for r in g['rows']]
                for cond in conds:
                    spectra = base if cond == 'clean' else perturb(base, h(g['mid']) % 2**32)
                    masses = [neutral_mass(s['precursor_mz'], s['adduct']) for s in spectra]
                    if not np.isfinite(masses).any():
                        continue
                    records = engine.candidates(engine.catalogue, float(np.nanmedian(masses)))
                    if not records:
                        continue
                    M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32)
                    META = np.zeros((len(spectra), cfg['meta_dim']), np.float32)
                    for i, s in enumerate(spectra):
                        pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv
                        P[i] = s['precursor_mz']; ce = s.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else np.nan
                        META[i, :4] = [P[i]/1000., 1. if str(s['ionization_mode']).lower() == 'positive' else -1., 0. if np.isnan(ce) else ce/100., float(np.isnan(ce))]
                        META[i, 4+ad_index.get(s['adduct'], len(cfg['adducts']))] = 1.
                    keep = V.max(1) > 0
                    if not keep.any():
                        continue
                    probs = {}
                    with torch.no_grad():
                        for name, mdl in models.items():
                            probs[name] = torch.sigmoid(mdl(*(torch.from_numpy(x[keep]) for x in (M, V, META, P)))).mean(0).numpy()
                    if len(probs) == 2:
                        probs['ens'] = (probs['mlp']+probs['tf'])/2
                    C = np.stack([cand_fp(r['smiles'], fpcache) for r in records]); row = {'mid': g['mid'], 'cond': cond}
                    cols = {}
                    for name, pr in probs.items():
                        inter = C@pr; cols['fp_'+name] = (inter/(pr.sum()+C.sum(1)-inter+1e-6)).astype(np.float32)
                    out.append(pl.DataFrame({'mid': [row['mid']]*len(records), 'cond': [cond]*len(records),
                                             'cand_key': [r['key'] for r in records], **cols}))
                if gi % 50 == 0:
                    log(stage='progress', part=part, groups=gi, of=len(groups))
                    if len(fpcache) > 400000:
                        fpcache.clear()
            df = pl.concat(out); df.write_parquet(a.out/f'fp_features_{part}.parquet')
            report[part] = {'groups': len(groups), 'rows': df.height}
            log(stage='part_done', part=part, rows=df.height)
    finally:
        engine.close()
    report.update(seconds=time.monotonic()-t0, pandas_imported='pandas' in sys.modules, precision='fp32 CPU inference')
    (a.out/'fp_score_report.json').write_text(json.dumps(report, indent=1))


if __name__ == '__main__':
    main()
