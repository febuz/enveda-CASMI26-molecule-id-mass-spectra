"""JEV constructor (12-12-2026, Claude 0440f7): from one notebook run to typed case records.

Two modes, one code path:
  * log off (live notebook): `case_features()` returns only what the JEV ranker needs, per candidate of the final list.
  * log on (analysis): `case_core()` adds the input analysis, the model views and every rule's explanation; together with
    the ranker's output that becomes a CaseRecord (records.py), which casepdf.py turns into a document.
The notebook's own candidate channels are read from its Stage-5 dump, its Stage-10 candidate table and the zoo scores.
Labels are used only for evaluation (truth rank, MRR) and are never visible to a rule.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import polars as pl

from . import rules as R
from .explain import explain_peaks
from .records import Peak, SpectrumEvidence
from .ruleset import FEATURES as JEV_FEATURES
from .ruleset import evaluate, ranker_features

# channel in the Stage-5 dump -> (label, role, lineage, kind); kind: 'fpnet' = trained on competition train spectra, 'ranker' = trained on
# the panels, 'lib' = library lookup (test set masked), 'ext' = external evidence, 'blend' = combination of the others.
DUMP_CHANNELS = {
    '_sP': ('LightGBM-ranker (P)', 'basisranker, winnaar R+fp', 'harness v4 NP TRAIN panels op competitie-train', 'ranker'),
    '_sB': ('H2E balanced (B)', 'ranker met gebalanceerde kenmerken', 'h2e-rkfix op competitie-train', 'ranker'),
    '_sS': ('H2E specific (S)', 'ranker op spectrumkenmerken', 'h2e-rkfix op competitie-train', 'ranker'),
    '_sR4b': ('H2G R4 balanced', 'geregulariseerde ranker', 'h2g regularized op competitie-train', 'ranker'),
    '_sR4s': ('H2G R4 specific', 'geregulariseerde ranker', 'h2g regularized op competitie-train', 'ranker'),
    'fp_mlp': ('FPNet v7', 'voorspelde fingerprint tegen kandidaat', 'competitie-train (28-11, A5000)', 'fpnet'),
    'emax': ('Bibliotheek entropie', 'beste spectrale match', 'spectrabibliotheek (testset gemaskeerd)', 'lib'),
    'dmax': ('Bibliotheek dotproduct', 'beste spectrale match', 'spectrabibliotheek (testset gemaskeerd)', 'lib'),
    'analog': ('Analoog-zoeker', 'spectrum van een verwant molecuul', 'spectrabibliotheek (testset gemaskeerd)', 'lib'),
    'pop_e1': ('Populariteitsprior', 'PubChem-literatuur en -patenten', 'extern (PubChem-tellingen)', 'ext'),
    '_e5': ('E5-blend', 'gewogen som P, B, S, R4b, R4s', 'bovenstaande rankers', 'blend'),
}
ZOO_CHANNEL = ('Zoo A2 (xgboost rank:ndcg)', 'herranking van alle kandidaten, Stage 10c', 'R3-replayframe, 3 seeds', 'ranker')
SEEN = 'door FPNet gezien'
EV_LABEL = {'ev_c104_lib_t2_guard': 'bibliotheekbewijs (C104)', 'ev_peel_xlib_consensus': 'consensus tussen bibliotheken', 'ev_bruker_timstof_cal': 'timsTOF-massakalibratie',
            'ev_bit_loglik': 'fingerprint-likelihood', 'ev_neighbor_net': 'buurnetwerk van spectra', 'ev_formula_docs': 'bekendheid van de formule', 'ev_aprior_adduct': 'adduct-prior',
            'ev_vt0_parent': 'VT0-ouder', 'ev_stability_peel': 'stabiliteit bij weglaten', 'ev_bio5_feedback': 'bio5-terugkoppeling'}
# the final list per notebook version; a version without its file in a shard was not run there and is left out
NOTEBOOKS = {'V39cp': 'molecule_detail.jsonl', 'V39cq': 'molecule_detail_v39cq.jsonl', 'V39cu': 'molecule_detail_v39cu.jsonl'}
VERSIONS = (*NOTEBOOKS, 'production')


def split_bucket(ik14):
    """split_v4 (np-v4) bucket of an InChIKey14, as in build_hidden_h5000.py."""
    import hashlib
    v = int.from_bytes(hashlib.sha256((str(ik14) + 'np-v4').encode()).digest()[:8], 'big') % 100
    return 'DEV' if v < 15 else ('HOLDOUT' if v < 30 else 'TRAIN')


def exposure_group(lab):
    """Which part of FPNet v7's split holds the identity. FPNet is a scorer and the pre-selector of the PubChem layer, so this decides
    whether a case is out of sample; the split_v4 bucket (DEV/TRAIN) does not, FPNet v7 trained on both."""
    if not lab:
        return 'onbekend'
    st = lab.get('fpnet_v7')
    if st is None:          # older label files (set H): the hash rule only
        import hashlib
        st = 'fpval' if int.from_bytes(hashlib.sha256((lab['inchikey14_raw'] + 'fpval').encode()).digest()[:8], 'big') % 100 < 3 else 'train'
    return {'fpval': 'ongezien, validatiedeel', 'excluded': 'ongezien, natuurstoflijst'}.get(st, SEEN)


def exposure(kind, group):
    """records.Exposure of one channel. 'ranker' is 'no' only for a set whose molecules are no truth in the rankers' panels (set U, rule 4)."""
    if kind in ('lib', 'ext'):
        return 'masked' if kind == 'lib' else 'no'
    if group == 'onbekend':
        return 'unknown'
    if kind == 'ranker':
        return 'unknown' if group == SEEN else 'no'
    return 'yes' if group == SEEN else 'no'


class MetricKey:
    """The metric key of build_hidden_h5000.py: stereo removed, RDKit canonical tautomer, first InChIKey block (cached)."""

    def __init__(self):
        from rdkit import RDLogger
        from rdkit.Chem.MolStandardize import rdMolStandardize
        RDLogger.DisableLog('rdApp.*')
        self.taut = rdMolStandardize.TautomerEnumerator()
        self.cache = {}

    def __call__(self, smiles):
        if smiles not in self.cache:
            from rdkit import Chem
            m = Chem.MolFromSmiles(smiles) if smiles else None
            key = None
            if m is not None:
                try:
                    Chem.RemoveStereochemistry(m)
                    m = self.taut.Canonicalize(m)
                    ik = Chem.MolToInchiKey(m)
                    key = ik[:14] if ik else None
                except Exception:
                    key = None
            self.cache[smiles] = key
        return self.cache[smiles]


def read_lists(path):
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            r = json.loads(line)
            out[str(r['molecule_id'])] = list(zip(r['smiles'], r['keys']))
    return out


class ShardData:
    """The outputs of one notebook shard, indexed per molecule."""

    def __init__(self, shard_dir, work, labels=None):
        work = Path(work)
        t = pl.read_parquet(Path(shard_dir) / 'test.parquet')
        self.order = [str(m) for m in dict.fromkeys(t['molecule_id'].to_list())]
        self.spectra = {}
        for r in t.iter_rows(named=True):
            ce = r.get('collision_energy_ev')
            ce = float(ce[0]) if isinstance(ce, list) and ce and ce[0] is not None else (float(ce) if isinstance(ce, (int, float)) else None)
            self.spectra.setdefault(str(r['molecule_id']), []).append({
                'spectrum_id': str(r['spectrum_id']), 'precursor_mz': float(r['precursor_mz']), 'adduct': r['adduct'],
                'ionization_mode': r['ionization_mode'] or '', 'mzs': list(r['ms2_mzs'] or []),
                'ints': list(r['ms2_normalized_intensities'] or []), 'base_peak_intensity': r.get('base_peak_intensity'), 'ce': ce})
        self.dump = pl.read_parquet(work / 'e5_dump.parquet')
        self.dump_by = {str(k[0]): g for k, g in self.dump.group_by(['molecule_id'], maintain_order=True)}
        ctx = work / 'ctx_candidates_stage10.parquet'
        self.ctx_by = {}
        if ctx.exists():
            c = pl.read_parquet(ctx)
            ev = [x for x in c.columns if x.startswith('ev_')]
            c = c.select(['molecule_id', 'cand_key', *ev])
            self.ctx_by = {str(k[0]): g for k, g in c.group_by(['molecule_id'], maintain_order=True)}
            self.ev_cols = ev
        else:
            self.ev_cols = []
        z = pl.read_parquet(work / 'zoo' / 'zoo_scores.parquet').select(['molecule_id', 'cand_key', 'zoo_score', 'zoo_rank'])
        self.zoo_by = {str(k[0]): g for k, g in z.group_by(['molecule_id'], maintain_order=True)}
        self.lists = {v: read_lists(work / f) for v, f in {**NOTEBOOKS, 'production': 'pre_compose_lists.jsonl'}.items() if (work / f).exists()}
        self.labels = {}
        if labels is not None:
            lab = pl.read_parquet(labels)
            for r in lab.filter(pl.col('molecule_id').is_in(self.order)).iter_rows(named=True):
                self.labels[str(r['molecule_id'])] = r


def _lookup(g, key_col, val_cols):
    if g is None:
        return {}
    return {k: vals for k, *vals in g.select([key_col, *val_cols]).iter_rows()}


def case_features(sd: ShardData, mid, mk: MetricKey, cache):
    """Rows for the JEV ranker: one per candidate of every version's final list (base rank, rule features, truth flag)."""
    truth_key = sd.labels[mid]['metric_key'] if mid in sd.labels else None
    rows = []
    for ver in sd.lists:
        for i, (smi, key) in enumerate(sd.lists[ver].get(mid, [])):
            f, dem = ranker_features(smi, sd.spectra[mid], cache)
            rows.append({'case_id': mid, 'version': ver, 'rank': i + 1, 'cand_key': key, 'smiles': smi, 'demote': dem,
                         'is_truth': bool(truth_key and mk(smi) == truth_key), **f})
    return rows


def case_core(sd: ShardData, mid, mk: MetricKey, cache):
    """The logged part of a case: inputs, provenance, model views and every rule result per final candidate (JSON-ready dict)."""
    lab = sd.labels.get(mid)
    truth_key = lab['metric_key'] if lab else None
    ik14 = lab['inchikey14_raw'] if lab else None
    bucket = exposure_group(lab)
    spectra = sd.spectra[mid]
    inputs = []
    for s in spectra:
        a = R.ADDUCTS.get(s['adduct'])
        mz, it = np.asarray(s['mzs'], float), np.asarray(s['ints'], float)
        top = np.argsort(-it)[:40] if it.size else []
        inputs.append(SpectrumEvidence(
            spectrum_id=s['spectrum_id'], adduct=s['adduct'], ionization_mode=s['ionization_mode'], precursor_mz=s['precursor_mz'],
            collision_energy_ev=s['ce'], n_peaks=int(mz.size), base_peak_intensity=None if s['base_peak_intensity'] is None else float(s['base_peak_intensity']),
            max_fragment_mz=float(mz.max()) if mz.size else None, peaks_above_precursor_1da=int((mz > s['precursor_mz'] + 1.0).sum()),
            top_peaks=[Peak(float(mz[j]), float(it[j])) for j in top],
            neutral_mass=(s['precursor_mz'] * a['z'] - a['delta']) / a['mult'] if a else None))
    dump = sd.dump_by.get(mid)
    zoo = _lookup(sd.zoo_by.get(mid), 'cand_key', ['zoo_score', 'zoo_rank'])
    ev = _lookup(sd.ctx_by.get(mid), 'cand_key', sd.ev_cols) if sd.ev_cols else {}
    truth_row = None
    if dump is not None and lab:
        keys = [k for k in (truth_key, ik14) if k]
        keys += [k for v in sd.lists for smi, k in sd.lists[v].get(mid, []) if mk(smi) == truth_key]   # a pool row may carry another tautomer's key
        hit = dump.filter(pl.col('cand_key').is_in(keys))
        truth_row = hit.row(0, named=True) if hit.height else None
    models = []
    if dump is not None:
        for col, (label, role, lineage, kind) in DUMP_CHANNELS.items():
            if col not in dump.columns:
                continue
            v = dump[col].fill_nan(None).cast(pl.Float64)
            ts = truth_row[col] if truth_row else None
            tr = int((v > ts).sum()) + 1 if ts is not None and ts == ts else None
            models.append({'model': label, 'channel': col, 'role': role, 'lineage': lineage, 'exposure': exposure(kind, bucket),
                           'truth_score': None if ts is None else float(ts), 'truth_rank': tr, 'top1_score': None if v.null_count() == len(v) else float(v.max())})
        if zoo:
            zs = [x[0] for x in zoo.values() if x[0] is not None]
            tz = zoo.get(truth_row['cand_key']) if truth_row else None
            models.append({'model': ZOO_CHANNEL[0], 'channel': 'zoo_score', 'role': ZOO_CHANNEL[1], 'lineage': ZOO_CHANNEL[2],
                           'exposure': exposure(ZOO_CHANNEL[3], bucket), 'truth_score': tz[0] if tz else None, 'truth_rank': tz[1] if tz else None, 'top1_score': max(zs) if zs else None})
    provenance = {'bibliotheken (cap-3 en alle spectra)': 'gemaskeerd: IK14 en metric key van de testset verwijderd',
                  'referenties en train-catalogus (kandidaatblok 1)': 'gemaskeerd', 'prior train_struct': 'gemaskeerd (populariteit blijft, extern)',
                  'PubChem-laag, COCONUT, NP-expansie': 'niet gemaskeerd: openbare bronnen die er bij de echte test ook zijn',
                  'modelgewichten': 'niet aangepast; blootstelling per model in de tabel',
                  'deel van de testset': bucket, 'split_v4-bucket': split_bucket(ik14) if ik14 else 'onbekend'}
    if truth_row:
        provenance['bron van de waarheid in de pool'] = ', '.join(
            n for n, c in (('NP-expansie', 'expansion'), ('bibliotheek', 'library'), ('COCONUT', 'coconut')) if truth_row.get(c)) or 'PubChem-laag'
    cands = {}
    for ver in (v for v in NOTEBOOKS if v in sd.lists):
        rows = []
        for i, (smi, key) in enumerate(sd.lists[ver].get(mid, [])):
            ctx, rr = evaluate(smi, spectra, cache)
            res = [rr[k] for k in sorted(rr)]
            ch = {}
            if dump is not None:
                h = dump.filter(pl.col('cand_key') == key)
                if h.height:
                    r0 = h.row(0, named=True)
                    ch = {c: r0[c] for c in DUMP_CHANNELS if c in r0}
            for c, x in zip(sd.ev_cols, ev.get(key, [None] * len(sd.ev_cols))):
                ch[c] = x
            z = zoo.get(key)
            rows.append({'rank': i + 1, 'key': key, 'smiles': smi, 'formula': ctx.formula, 'formula_charge': ctx.formula_charge,
                         'exact_mass': ctx.exact_mass, 'rank_zoo': z[1] if z else None, 'zoo_score': z[0] if z else None,
                         'channels': ch, 'rules': [x.__dict__ for x in res], 'demote': any(x.action == 'DEMOTE' and not x.ok for x in res),
                         'is_truth': bool(truth_key and mk(smi) == truth_key)})
        prod_rank = {k: j + 1 for j, (_, k) in enumerate(sd.lists['production'].get(mid, []))}
        for c in rows:
            c['rank_production'] = prod_rank.get(c['key'])
        cands[ver] = rows
    truth = None
    if lab:
        tctx = R.candidate_context(lab['smiles_truth'], spectra, {})
        pool_rank = None
        if truth_row is not None:
            pool_rank = int((dump['_e5'].fill_nan(None) > truth_row['_e5']).sum()) + 1
        truth = {'smiles': lab['smiles_truth'], 'metric_key': truth_key, 'formula': tctx.formula, 'exact_mass': tctx.exact_mass,
                 'in_pool': truth_row is not None, 'pool_rank_e5': pool_rank, 'pool_size': dump.height if dump is not None else None}
    peaks = {}
    for ver, rows in cands.items():
        peaks[ver] = []
        for s in spectra:
            tx = explain_peaks(truth['formula'], s) if truth else {}
            cx = explain_peaks(rows[0]['formula'], s) if rows and rows[0]['formula_charge'] == 0 else {}
            mz, it = np.asarray(s['mzs'], float), np.asarray(s['ints'], float)
            for j in (np.argsort(-it)[:10] if it.size else []):
                x = float(mz[j])
                peaks[ver].append({'spectrum_id': s['spectrum_id'], 'mz': x, 'intensity': float(it[j]), 'truth_ion': tx.get(x, (None, None))[0],
                                   'truth_ppm': tx.get(x, (None, None))[1], 'top1_ion': cx.get(x, (None, None))[0], 'top1_ppm': cx.get(x, (None, None))[1]})
    return {'case_id': mid, 'bucket': bucket, 'inputs': inputs, 'provenance': provenance, 'models': models, 'candidates': cands, 'truth': truth, 'peaks': peaks}


def rank_of_truth(lst, truth_key, mk):
    for i, (smi, _) in enumerate(lst):
        if mk(smi) == truth_key:
            return i + 1
    return None


def confidence(scores):
    """Typed confidence over one final list (scores in list order): softmax mass at rank 1, margin, entropy."""
    s = np.asarray([x for x in scores if x is not None and x == x], float)
    if s.size == 0 or scores[0] is None:
        return None
    p = np.exp(s - s.max())
    p /= p.sum()
    v = float(p[0])
    ent = float(-(p * np.log(np.maximum(p, 1e-12))).sum())
    margin = float(s[0] - s[1]) if s.size > 1 else math.inf
    return {'value': v, 'margin': None if margin == math.inf else margin, 'entropy': ent, 'abstain': v < 0.25}
