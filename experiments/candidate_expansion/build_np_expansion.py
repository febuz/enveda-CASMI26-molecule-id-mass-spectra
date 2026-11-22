"""In-silico expansion of known natural products with one biochemical tailoring step (owner 21-11: datasets for the
1-billion route). Candidates for NOVEL natural products (class 3), which no database contains.

Input: COCONUT catalogue (smiles). One step per product, at most --max-sites sites per reaction:
  aromatic hydroxylation, O-methylation, O-demethylation, O-glucosylation, O-sulfation, O-acetylation.
Products: stereo-free canonical SMILES, neutral monoisotopic mass, formula, parent index, reaction; deduplicated; products
identical to a catalogue structure are dropped; written as mass-sorted zstd parquet shards.
Validation (built in): a hash-selected hold-out of parents is removed before enumeration; the regeneration rate is the share
of held-out NPs that reappear as a product of the remaining NPs. That rate is the upper bound of what this layer can add
for 'known-scaffold' novel compounds. Also reports products per 5 ppm window (decoy pressure).
"""
from pathlib import Path
import argparse, hashlib, json, time, importlib.util
from multiprocessing import Pool
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl

RXN = {'hydroxylation_ar': '[cH:1]>>[c:1]O',
       'o_methylation': '[OX2H:1][#6:2]>>[#6:2][O:1]C',
       'o_demethylation': '[CH3][OX2:1][c:2]>>[c:2][OX2H:1]',
       'o_glucosylation': '[OX2H:1][#6:2]>>[#6:2][O:1]C1OC(CO)C(O)C(O)C1O',
       'o_sulfation': '[OX2H:1][c:2]>>[c:2][O:1]S(=O)(=O)O',
       'o_acetylation': '[OX2H:1][#6:2]>>[#6:2][O:1]C(C)=O'}
_R = None


def h(s):
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


def _init():
    global _R
    from rdkit import RDLogger
    from rdkit.Chem import AllChem
    RDLogger.DisableLog('rdApp.*'); _R = {k: AllChem.ReactionFromSmarts(v) for k, v in RXN.items()}


def canon(smi):
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    Chem.RemoveStereochemistry(m); return Chem.MolToSmiles(m, isomericSmiles=False)


def expand(args):
    from rdkit import Chem
    from rdkit.Chem import rdMolDescriptors as D
    chunk, max_sites, names = (args+(None,))[:3]; out = []
    for idx, smi in chunk:
        m = Chem.MolFromSmiles(smi)
        if m is None or m.GetNumHeavyAtoms() > 120:
            continue
        Chem.RemoveStereochemistry(m)
        for name, rxn in _R.items():
            if names and name not in names:
                continue
            seen = set()
            for prods in rxn.RunReactants((m,), maxProducts=4*max_sites):
                p = prods[0]
                try:
                    Chem.SanitizeMol(p); s = Chem.MolToSmiles(p, isomericSmiles=False)
                except Exception:
                    continue
                if s in seen:
                    continue
                seen.add(s); out.append((s, D.CalcExactMolWt(p), D.CalcMolFormula(p), idx, name))
                if len(seen) >= max_sites:
                    break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalog', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--holdout-permille', type=int, default=5); ap.add_argument('--max-sites', type=int, default=3)
    ap.add_argument('--chunk', type=int, default=4000); ap.add_argument('--workers', type=int, default=4); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--extra-parents', type=Path, action='append', default=[], help='extra parquet files with a smiles column (e.g. LOTUS/NPAtlas)')
    ap.add_argument('--step2', action='store_true', help='bounded second step on step-1 products (separate shards and regeneration test)')
    ap.add_argument('--step2-reactions', default='hydroxylation_ar,o_methylation,o_glucosylation'); ap.add_argument('--step2-sites', type=int, default=1)
    ap.add_argument('--max-mass', type=float, default=900.)
    ap.add_argument('--holdout-keys', type=Path, default=None, help='JSON list of InChIKey14 (catalogue raw_key) to hold out instead of the hash hold-out (T9: NP DEV as class 3)')
    ap.add_argument('--prior', type=Path, default=None, help='own_pool_popularity.parquet (std_ik14, pop) for parent documentation of regenerated products')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    log = lambda **k: print(json.dumps({'t': round(time.monotonic()-t0), **k}), flush=True)
    hk = set(json.loads(a.holdout_keys.read_text())) if a.holdout_keys else None
    has_rk = 'raw_key' in pl.read_parquet_schema(a.catalog)
    main_cols = ['smiles', 'raw_key'] if has_rk else ['smiles']
    def _extra(f):   # X8 (22-11): keep the extra file's own raw_key (RDKit InChIKey14) so T9 hold-outs also leave LOTUS/NPAtlas
        cols = pl.read_parquet_schema(f)
        d = pl.read_parquet(f, columns=['smiles']+(['raw_key'] if has_rk and 'raw_key' in cols else []))
        if has_rk and 'raw_key' not in d.columns:
            d = d.with_columns(pl.lit(None, pl.String).alias('raw_key'))
        return d.with_columns(pl.lit(Path(f).stem).alias('src'))
    cat = pl.concat([pl.read_parquet(a.catalog, columns=main_cols).with_columns(pl.lit('main').alias('src'))] + [_extra(f) for f in a.extra_parents],
                    how='vertical').drop_nulls('smiles').unique(subset=['smiles'], maintain_order=True)
    if a.limit:
        cat = cat.head(a.limit)
    n_main = int((cat['src'] == 'main').sum()); assert (cat['src'][:n_main] == 'main').all()   # main rows first: parent < n_main = main-only baseline
    smiles = cat['smiles'].to_list(); log(stage='catalog', parents=len(smiles), main=n_main)
    with Pool(a.workers, initializer=_init) as pool:
        can = pool.map(canon, smiles, chunksize=2000)
    known = {c for c in can if c}
    closure = 0
    if hk is not None:   # T9: hold out the given identities (all their catalogue SMILES variants)
        rk = cat['raw_key'].to_list(); hold = {i for i, c in enumerate(can) if c and rk[i] in hk}
        if a.extra_parents:   # X8: also every row (any source) with the same stereo-free canonical SMILES as a held-out identity
            hc = {can[i] for i in hold}; extra_hold = {i for i, c in enumerate(can) if c in hc} - hold; closure = len(extra_hold); hold |= extra_hold
    else:
        hold = {i for i, c in enumerate(can) if c and h(c+'np-expand-holdout') % 1000 < a.holdout_permille}
    parents = [(i, can[i]) for i in range(len(can)) if can[i] and i not in hold]
    log(stage='canonical', known=len(known), holdout=len(hold), parents=len(parents))
    chunks = [(parents[i:i+a.chunk], a.max_sites) for i in range(0, len(parents), a.chunk)]; rows = []
    with Pool(a.workers, initializer=_init) as pool:
        for k, part in enumerate(pool.imap_unordered(expand, chunks)):
            rows += part
            if k % 20 == 0:
                log(stage='expand', chunks_done=k+1, of=len(chunks), products=len(rows))
    prod = pl.DataFrame(rows, schema={'smiles': pl.String, 'mass': pl.Float64, 'formula': pl.String, 'parent': pl.Int64, 'reaction': pl.String}, orient='row')
    n_raw = prod.height
    hold_set = {can[i] for i in hold}
    regenerated = prod.filter(pl.col('smiles').is_in(list(hold_set)))
    if hk is not None:   # per-identity T9 report: which held-out keys come back, by which reaction, and the parent's documentation
        rk = cat['raw_key'].to_list(); can2key = {can[i]: rk[i] for i in hold if rk[i] in hk}
        keys_present = {rk[i] for i in hold if rk[i] in hk}
        reg = regenerated.with_columns(pl.col('smiles').replace_strict(can2key, default=None).alias('raw_key'))
        par = pl.DataFrame({'parent': list(range(len(can))), 'parent_key': rk}, schema={'parent': pl.Int64, 'parent_key': pl.String})
        reg = reg.join(par, on='parent', how='left')
        if a.prior is not None:
            pr = pl.read_parquet(a.prior, columns=['std_ik14', 'pop']).group_by('std_ik14').agg(pl.col('pop').max())
            reg = reg.join(pr.rename({'std_ik14': 'parent_key', 'pop': 'parent_pop'}), on='parent_key', how='left')
        reg.write_parquet(a.out/'t9_regenerated.parquet')
        from rdkit.Chem import Descriptors, MolFromSmiles
        hmass = [mm for mm in (Descriptors.ExactMolWt(m) if m else None for m in (MolFromSmiles(c) for c in hold_set)) if mm]

        def t9_stats(p, r):   # unique products (as at test time) for the window, regenerated keys for coverage
            allm = p.filter(~pl.col('smiles').is_in(list(known-hold_set))).unique('smiles')['mass'].sort().to_numpy()
            win = [int(np.searchsorted(allm, mm*(1+30e-6))-np.searchsorted(allm, mm*(1-30e-6))) for mm in hmass]
            rr = r.drop_nulls('raw_key')
            return {'regenerated_keys': int(rr['raw_key'].n_unique()), 'regeneration_rate_keys': rr['raw_key'].n_unique()/max(1, len(keys_present)),
                    'expansion_candidates_per_30ppm_window_at_truth_mass': {'median': float(np.median(win)) if win else None, 'p90': float(np.percentile(win, 90)) if win else None},
                    'parent_pop_median': float(rr['parent_pop'].median()) if 'parent_pop' in rr.columns and rr.height else None}
        t9 = {'holdout_keys_given': len(hk), 'holdout_keys_present': len(keys_present), 'held_out_smiles': len(hold_set), 'canonical_closure_rows': closure,
              **t9_stats(prod, reg)}
        if a.extra_parents:   # X8: same run, main-catalogue parents only = exact baseline (pre-registered comparison)
            t9['main_parents_only'] = t9_stats(prod.filter(pl.col('parent') < n_main), reg.filter(pl.col('parent') < n_main))
            t9['parents_by_source'] = {s: int(n) for s, n in cat.group_by('src').len().iter_rows()}
        (a.out/'t9_report.json').write_text(json.dumps(t9, indent=1)); log(stage='t9', **t9)
    regen = {'holdout': len(hold_set), 'regenerated': regenerated['smiles'].n_unique(),
             'rate': regenerated['smiles'].n_unique()/max(1, len(hold_set)),
             'by_reaction': {r: int(n) for r, n in regenerated.group_by('reaction').agg(pl.col('smiles').n_unique()).iter_rows()}}
    prod = prod.filter(~pl.col('smiles').is_in(list(known-hold_set))).unique(subset=['smiles'], keep='first').sort('mass')
    if has_rk:   # parent identity per product (parent prior; T9 and the test-time expansion)
        rk_all = cat['raw_key'].to_list(); prod = prod.with_columns(pl.Series('parent_key', [rk_all[i] for i in prod['parent'].to_list()], pl.String))
    masses = prod['mass'].to_numpy(); probe = np.linspace(250, 650, 41)
    window = [int(np.searchsorted(masses, x*(1+5e-6))-np.searchsorted(masses, x*(1-5e-6))) for x in probe]
    shards = []
    for lo in range(0, 2000, 100):
        part = prod.filter((pl.col('mass') >= lo) & (pl.col('mass') < lo+100))
        if part.height:
            f = f'np_expansion_{lo:04d}.parquet'; part.write_parquet(a.out/f, compression='zstd'); shards.append({'file': f, 'rows': part.height, 'mass_from': lo})
    rep = {'reactions': RXN, 'parents': len(parents), 'products_raw': n_raw, 'products_new_unique': prod.height,
           'regeneration_test': regen, 'products_per_5ppm_window_250_650': {'median': float(np.median(window)), 'max': int(max(window))},
           'shards': shards, 'seconds': round(time.monotonic()-t0), 'source': 'COCONUT (CC0) via casmi26-ensemble-assets'}
    if a.step2:   # bounded second step: only on step-1 products from the chosen reactions, mass-limited, max sites per reaction
        names = set(a.step2_reactions.split(',')); p2 = prod.filter(pl.col('reaction').is_in(list(names)) & (pl.col('mass') < a.max_mass))
        par2 = list(enumerate(p2['smiles'].to_list())); rows2 = []
        chunks2 = [(par2[i:i+a.chunk], a.step2_sites, names) for i in range(0, len(par2), a.chunk)]
        with Pool(a.workers, initializer=_init) as pool:
            for k, part in enumerate(pool.imap_unordered(expand, chunks2)):
                rows2 += [r for r in part if r[1] < a.max_mass]
                if k % 50 == 0:
                    log(stage='expand_step2', chunks_done=k+1, of=len(chunks2), products=len(rows2))
        prod2 = pl.DataFrame(rows2, schema={'smiles': pl.String, 'mass': pl.Float64, 'formula': pl.String, 'parent': pl.Int64, 'reaction': pl.String}, orient='row')
        regen2 = prod2.filter(pl.col('smiles').is_in(list(hold_set)))['smiles'].unique().to_list()
        step1_hits = set(regenerated['smiles'].unique().to_list())
        known1 = set(prod['smiles'].to_list()) | (known-hold_set)
        prod2 = prod2.filter(~pl.col('smiles').is_in(list(known1))).unique(subset=['smiles'], keep='first').sort('mass')
        m2 = prod2['mass'].to_numpy(); w2 = [int(np.searchsorted(m2, x*(1+5e-6))-np.searchsorted(m2, x*(1-5e-6))) for x in probe]
        shards2 = []
        for lo in range(0, 2000, 100):
            part = prod2.filter((pl.col('mass') >= lo) & (pl.col('mass') < lo+100))
            if part.height:
                f = f'np_expansion2_{lo:04d}.parquet'; part.write_parquet(a.out/f, compression='zstd'); shards2.append({'file': f, 'rows': part.height, 'mass_from': lo})
        rep['step2'] = {'reactions': sorted(names), 'sites': a.step2_sites, 'parents': len(par2), 'products_new_unique': prod2.height,
                        'regenerated_by_step2_only': len(set(regen2)-step1_hits), 'regeneration_rate_within_2_steps': len(set(regen2) | step1_hits)/max(1, len(hold_set)),
                        'products_per_5ppm_window_250_650': {'median': float(np.median(w2)), 'max': int(max(w2))}, 'shards': shards2}
    (a.out/'np_expansion_manifest.json').write_text(json.dumps(rep, indent=1)); log(stage='done', **{k: v for k, v in rep.items() if k not in ('shards', 'reactions')})


if __name__ == '__main__':
    main()
