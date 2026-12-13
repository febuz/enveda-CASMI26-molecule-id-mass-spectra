"""Stereo invariance of the metric key on the 15k documented cases (node2).

Metric key = InChIKey14 (connectivity block). For every candidate in the top-25 lists of the
14,164 usable cases, all stereoisomers are enumerated (up to 32) and their InChIKey14 compared
with the legacy SMILES key. Then MRR@25 is computed with (a) legacy keys, (b) keys of the
enumerated variants (a candidate matches if any variant matches), and (c) a negative control
with the full InChIKey (stereo included), which must change the result if the test is sensitive.
"""
import hashlib, json, sys
from multiprocessing import Pool
import numpy as np
import polars as pl
from rdkit import Chem, RDLogger
from rdkit.Chem.EnumerateStereoisomers import EnumerateStereoisomers, StereoEnumerationOptions

RDLogger.DisableLog('rdApp.*')
D = '/media/knight2/claude-data/knight1/jevsim_20261212/'
OUT = D + 'uit/invariantie15k_20261213.json'


def probe(s):
    m = Chem.MolFromSmiles(s) if s else None
    if m is None:
        return s, None, [], None
    base = Chem.MolToInchiKey(m)
    opt = StereoEnumerationOptions(onlyUnassigned=True, maxIsomers=32, unique=True)
    vs = [Chem.MolToInchiKey(x) for x in EnumerateStereoisomers(m, options=opt)]
    return s, base[:14], [v[:14] for v in vs], base


def main():
    cases = pl.read_parquet(D + 'uit/r4/cases.parquet').select('iid').unique()
    ids = pl.read_parquet(D + 'dom3/ids.parquet').filter(pl.col('iid').is_in(cases['iid'].to_list()))
    truth = ids.select('iid', 'inchikey14', 'smiles').unique(subset=['iid'], keep='first')
    top = pl.read_parquet(D + 'dom3/top.parquet').filter(pl.col('iid').is_in(cases['iid'].to_list())).filter(pl.col('rang') <= 25)
    uniq = top['smiles'].unique().to_list()
    print('cases', cases.height, 'truth rows', truth.height, 'candidates', top.height, 'unique smiles', len(uniq), flush=True)
    with Pool(8) as pool:
        res = list(pool.imap(probe, uniq, chunksize=2000))
    info = {s: (k, v, full) for s, k, v, full in res}
    ok = [s for s, k, v, full in res if k is not None]
    n_var = sum(len(v) for s, k, v, full in res if k is not None)
    all_equal = sum(1 for s, k, v, full in res if k is not None and all(x == k for x in v))
    mism = [s for s, k, v, full in res if k is not None and any(x != k for x in v)]
    # per-candidate match under the three keys
    tk = dict(truth.select('iid', 'inchikey14').iter_rows())
    tfull = {}
    for iid, sm in truth.select('iid', 'smiles').iter_rows():
        m = Chem.MolFromSmiles(sm) if sm else None
        tfull[iid] = Chem.MolToInchiKey(m) if m is not None else None
    rows = top.sort(['iid', 'rang']).select('iid', 'rang', 'smiles').iter_rows()
    by = {}
    for iid, rang, s in rows:
        by.setdefault(iid, []).append(s)

    def mrr_full():
        tot = 0.0
        for iid in cases['iid'].to_list():
            t = tfull.get(iid)
            r = 0.0
            for i, s in enumerate(by.get(iid, [])[:25]):
                if t is not None and info.get(s) and info[s][2] == t:
                    r = 1.0 / (i + 1)
                    break
            tot += r
        return tot / cases.height

    def mrr(key_fn):
        tot = 0.0
        for iid in cases['iid'].to_list():
            t = tk.get(iid)
            r = 0.0
            for i, s in enumerate(by.get(iid, [])[:25]):
                if key_fn(s, t):
                    r = 1.0 / (i + 1)
                    break
            tot += r
        return tot / cases.height

    legacy = mrr(lambda s, t: info.get(s, (None,))[0] == t)
    variants = mrr(lambda s, t: t in set(info[s][1]) | {info[s][0]} if info.get(s, (None,))[0] is not None else False)
    full_ctrl = mrr_full()
    out = {
        'cases': cases.height, 'candidates_top25': top.height, 'unique_smiles': len(uniq),
        'smiles_parsed': len(ok), 'stereo_variants_enumerated': n_var,
        'smiles_all_variants_same_key': all_equal, 'smiles_with_a_different_variant_key': len(mism),
        'mrr25_legacy_key': round(legacy, 6), 'mrr25_any_variant_key': round(variants, 6),
        'mrr25_difference': round(variants - legacy, 6),
        'control_full_inchikey_mrr25': round(full_ctrl, 6),
        'script_sha256': hashlib.sha256(open(__file__, 'rb').read()).hexdigest(),
    }
    json.dump(out, open(OUT, 'w'), indent=1)
    print(json.dumps(out, indent=1), flush=True)


if __name__ == '__main__':
    main()
