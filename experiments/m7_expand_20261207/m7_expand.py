"""M7-light: rule-based natural-product expansion with molecule characteristics (Claude, 7 December 2026).

Owner, 7 December 21:00 UTC: "maak de molekuul karakter en smile bestanden die we naar kaggle laden, meerdere gb is prima
... snij niet TE veel combinaties weg". Exhaustive per-formula enumeration cannot be stored or used (>= 1e9 constitutional
isomers per formula at ~400 Da, and the hidden-test formulas are unknown before the rerun), so this module expands known
natural-product chemistry instead. Every rule is applied at EVERY matching site: positional isomers are kept, because
constitutional (positional) isomers are exactly what the metric distinguishes (docs/DATAMODEL_V1_2026-12-07.md, section 2).

Subcommands (all Polars/Arrow, no pandas; RDKit 2026.03.3 required):
  seeds   COCONUT catalogue + train structures -> largest neutral fragment, canonical isomeric SMILES, std IK14 and metric
          key; drops every seed whose std IK14 or metric key is in --exclude-keys (the NP-DEV panel), so the recovery
          measurement is not leakage.
  expand  one rule step over the seeds, in shards of --shard-size seeds. Each shard is written to a temporary file, then
          atomically renamed, with a receipt (rows, sha256, seconds). A rerun skips shards whose receipt and sha256 match:
          that is the checkpoint. --limit N restricts to the first N seed shards (pilot).
  measure recovery of the NP-DEV truth keys among products (metric key computed only for products inside the +-10 ppm
          windows of the panel masses) and window inflation against the own PubChem pool.
Output columns follow datamodel v1 T1 names where they overlap (isomeric_smiles, structure_key, exact_mass, formula,
formal_charge, heavy_atoms, rings, rotatable_bonds, tpsa, logp); metric_key is deferred (null) at catalogue scale.
"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

RULES = [   # (name, reaction SMARTS). Unmapped reactant atoms are deleted by RDKit; products are sanitized afterwards.
    ('hydroxylation_arom', '[cH:1]>>[c:1][OH]'),
    ('hydroxylation_aliph', '[CX4;!H0:1]>>[C:1][OH]'),
    ('dehydroxylation', '[#6:1][OX2H1]>>[#6:1]'),
    ('o_methylation', '[OX2H1:1][#6:2]>>[CH3][O:1][#6:2]'),
    ('o_demethylation', '[CH3][OX2:1][#6:2]>>[OH1:1][#6:2]'),
    ('n_methylation', '[NX3;H1,H2;!$(N[C,S]=[O,S,N]):1]>>[CH3][N:1]'),
    ('n_demethylation', '[CH3][NX3:1]>>[N:1]'),
    ('o_hexosylation', '[OX2H1:1][#6:2]>>[#6:2][O:1]C1OC(CO)C(O)C(O)C1O'),
    ('o_deoxyhexosylation', '[OX2H1:1][#6:2]>>[#6:2][O:1]C1OC(C)C(O)C(O)C1O'),
    ('o_pentosylation', '[OX2H1:1][#6:2]>>[#6:2][O:1]C1OCC(O)C(O)C1O'),
    ('o_glucuronidation', '[OX2H1:1][#6:2]>>[#6:2][O:1]C1OC(C(=O)O)C(O)C(O)C1O'),
    ('de_hexosylation', '[#6:1][OX2:2][CH1]1[OX2][CH1]([CH2][OH1])[CH1]([OH1])[CH1]([OH1])[CH1]1[OH1]>>[#6:1][OH1:2]'),
    ('de_deoxyhexosylation', '[#6:1][OX2:2][CH1]1[OX2][CH1]([CH3])[CH1]([OH1])[CH1]([OH1])[CH1]1[OH1]>>[#6:1][OH1:2]'),
    ('de_pentosylation', '[#6:1][OX2:2][CH1]1[OX2][CH2][CH1]([OH1])[CH1]([OH1])[CH1]1[OH1]>>[#6:1][OH1:2]'),
    ('o_acetylation', '[OX2H1:1][#6:2]>>CC(=O)[O:1][#6:2]'),
    ('o_deacetylation', '[CH3][CX3](=O)[OX2:1][#6:2]>>[OH1:1][#6:2]'),
    ('o_malonylation', '[OX2H1:1][CX4:2]>>OC(=O)CC(=O)[O:1][C:2]'),
    ('o_coumaroylation', '[OX2H1:1][CX4:2]>>Oc1ccc(C=CC(=O)[O:1][C:2])cc1'),
    ('o_caffeoylation', '[OX2H1:1][CX4:2]>>Oc1ccc(C=CC(=O)[O:1][C:2])cc1O'),
    ('o_feruloylation', '[OX2H1:1][CX4:2]>>COc1cc(C=CC(=O)[O:1][C:2])ccc1O'),
    ('o_galloylation', '[OX2H1:1][#6:2]>>Oc1cc(C(=O)[O:1][#6:2])cc(O)c1O'),
    ('o_sulfation', '[OX2H1:1][c:2]>>OS(=O)(=O)[O:1][c:2]'),
    ('c_prenylation', '[cH:1]>>[c:1]CC=C(C)C'),
    ('o_prenylation', '[OX2H1:1][c:2]>>CC(C)=CC[O:1][c:2]'),
    ('reduction_cc', '[CX3;!$(C=O):1]=[CX3;!$(C=O):2]>>[C:1][C:2]'),
    ('dehydrogenation_cc', '[CX4;!H0:1][CX4;!H0:2]>>[C:1]=[C:2]'),
    ('reduction_ketone', '[#6][CX3:1](=[OX1:2])[#6]>>[#6][C:1][OH1:2]'),
    ('oxidation_alcohol', '[CX4;H1,H2:1][OX2H1:2]>>[C:1]=[O:2]'),
    ('hydration_cc', '[CX3;!$(C=O):1]=[CX3;!$(C=O):2]>>[C:1]([OH])[C:2]'),
    ('dehydration', '[CX4;!H0:1][CX4:2][OX2H1]>>[C:1]=[C:2]'),
]
MASS_RANGE = (50.0, 1500.0)


def rdkit_check():
    from rdkit import rdBase
    if rdBase.rdkitVersion != '2026.03.3':
        raise RuntimeError(f'RDKit 2026.03.3 required, found {rdBase.rdkitVersion}')


def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def code_sha():
    return sha_file(__file__)


def parent_mol(smiles):
    """Largest fragment, neutral, sanitized; None if not usable."""
    from rdkit import Chem
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None
    frags = Chem.GetMolFrags(m, asMols=True, sanitizeFrags=True)
    m = max(frags, key=lambda x: x.GetNumHeavyAtoms())
    if Chem.GetFormalCharge(m) != 0 or m.GetNumHeavyAtoms() < 3:
        return None
    return m


def metric_key_of(mol):
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    global _TAUT
    try:
        _TAUT
    except NameError:
        _TAUT = rdMolStandardize.TautomerEnumerator()
    m = Chem.Mol(mol)
    Chem.RemoveStereochemistry(m)
    return Chem.MolToInchiKey(_TAUT.Canonicalize(m), options='-W5')[:14]


# ---------------------------------------------------------------- seeds
def _seed_row(args):
    smiles, source = args
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    try:
        m = parent_mol(smiles)
        if m is None:
            return None
        iso = Chem.MolToSmiles(m, isomericSmiles=True)
        key = Chem.MolToInchiKey(m, options='-W5')
        if len(key) != 27:
            return None
        return {'seed_smiles': iso, 'seed_ik14': key[:14], 'seed_metric_key': metric_key_of(m), 'seed_source': source}
    except Exception:
        return None


def cmd_seeds(a):
    import polars as pl
    from multiprocessing import Pool
    rdkit_check()
    excl = set(Path(a.exclude_keys).read_text().split())
    co = pl.read_parquet(a.coconut, columns=['smiles']).with_columns(pl.lit('coconut').alias('src'))
    tr = (pl.scan_parquet(a.train).select(pl.col('normalized_smiles').alias('smiles')).unique().collect()
          .with_columns(pl.lit('train').alias('src')))
    both = pl.concat([co, tr]).unique('smiles', keep='first', maintain_order=True)
    with Pool(a.workers) as p:
        rows = [r for r in p.imap(_seed_row, zip(both['smiles'].to_list(), both['src'].to_list()), chunksize=500) if r]
    s = pl.DataFrame(rows)
    n0 = s.height
    s = s.filter(~pl.col('seed_ik14').is_in(list(excl)) & ~pl.col('seed_metric_key').is_in(list(excl)))
    n1 = s.height
    s = s.unique('seed_ik14', keep='first', maintain_order=True).sort('seed_ik14')
    s.write_parquet(a.out)
    rep = {'inputs': {'coconut': [a.coconut, sha_file(a.coconut)], 'train': [a.train, sha_file(a.train)],
                      'exclude_keys': [a.exclude_keys, sha_file(a.exclude_keys)]},
           'raw_smiles': both.height, 'parsed_neutral': n0, 'excluded_by_panel': n0 - n1, 'seeds': s.height,
           'by_source': s.group_by('seed_source').len().to_dicts(), 'code_sha256': code_sha(), 'out_sha256': sha_file(a.out)}
    Path(str(a.out) + '.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


# ---------------------------------------------------------------- expand
_RXNS = None


def _rxns():
    global _RXNS
    if _RXNS is None:
        from rdkit.Chem import AllChem
        _RXNS = []
        for name, sm in RULES:
            r = AllChem.ReactionFromSmarts(sm)
            r.Initialize()
            _RXNS.append((name, r))
    return _RXNS


def expand_smiles(seed_smiles):
    """All one-step products of one seed: every rule at every matching site; deduplicated per seed on canonical SMILES."""
    from rdkit import Chem
    m = Chem.MolFromSmiles(seed_smiles)
    if m is None:
        return {}
    out = {}
    for name, r in _rxns():
        try:
            prods = r.RunReactants((m,), maxProducts=5000)
        except Exception:
            continue
        for tup in prods:
            p = tup[0]
            try:
                Chem.SanitizeMol(p)
                frags = Chem.GetMolFrags(p, asMols=True, sanitizeFrags=True)
                p = max(frags, key=lambda x: x.GetNumHeavyAtoms())
                smi = Chem.MolToSmiles(p, isomericSmiles=True)
            except Exception:
                continue
            if smi != seed_smiles and smi not in out:
                out[smi] = name
            elif smi in out and name not in out[smi].split('|'):
                out[smi] = out[smi] + '|' + name
    return out


def characterise(smi):
    from rdkit import Chem
    from rdkit.Chem import Crippen, Descriptors, Lipinski, rdMolDescriptors
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    key = Chem.MolToInchiKey(m, options='-W5')
    if len(key) != 27:
        return None
    mass = rdMolDescriptors.CalcExactMolWt(m)
    if not MASS_RANGE[0] <= mass <= MASS_RANGE[1]:
        return None
    try:   # the new CIP labeler can blow up on large symmetric molecules ("Digraph generation failed")
        centres = Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False)
    except Exception:
        centres = Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=True)
    return {'isomeric_smiles': smi, 'structure_key': key, 'ik14_std': key[:14], 'exact_mass': mass,
            'formula': rdMolDescriptors.CalcMolFormula(m), 'formal_charge': Chem.GetFormalCharge(m),
            'heavy_atoms': m.GetNumHeavyAtoms(), 'rings': rdMolDescriptors.CalcNumRings(m),
            'aromatic_rings': rdMolDescriptors.CalcNumAromaticRings(m), 'rotatable_bonds': Lipinski.NumRotatableBonds(m),
            'hbd': rdMolDescriptors.CalcNumHBD(m), 'hba': rdMolDescriptors.CalcNumHBA(m),
            'fraction_csp3': rdMolDescriptors.CalcFractionCSP3(m), 'tpsa': Descriptors.TPSA(m), 'logp': Crippen.MolLogP(m),
            'assigned_atom_centres': sum(l != '?' for _, l in centres),
            'unassigned_atom_centres': sum(l == '?' for _, l in centres)}


SCHEMA = None


def _schema():
    import polars as pl
    return {'isomeric_smiles': pl.String, 'structure_key': pl.String, 'ik14_std': pl.String, 'exact_mass': pl.Float64,
            'formula': pl.String, 'formal_charge': pl.Int8, 'heavy_atoms': pl.Int16, 'rings': pl.Int8,
            'aromatic_rings': pl.Int8, 'rotatable_bonds': pl.Int16, 'hbd': pl.Int16, 'hba': pl.Int16,
            'fraction_csp3': pl.Float32, 'tpsa': pl.Float32, 'logp': pl.Float32, 'assigned_atom_centres': pl.Int16,
            'unassigned_atom_centres': pl.Int16, 'parent_ik14': pl.String, 'rules': pl.String, 'step': pl.Int8,
            'metric_key': pl.String, 'source_id': pl.String}


def _do_shard(job):
    idx, seeds, outdir, step = job
    import polars as pl
    from rdkit import RDLogger
    RDLogger.DisableLog('rdApp.*')
    dest = Path(outdir) / f'shard-{idx:05d}.parquet'
    rec_p = Path(outdir) / f'shard-{idx:05d}.json'
    if dest.exists() and rec_p.exists():
        rec = json.loads(rec_p.read_text())
        if rec.get('sha256') == sha_file(dest):
            return dict(rec, reused=True)
    t = time.monotonic()
    rows, raw = [], 0
    for seed_smiles, seed_ik14 in seeds:
        prods = expand_smiles(seed_smiles)
        raw += len(prods)
        for smi, rules in prods.items():
            try:
                c = characterise(smi)
            except Exception:
                c = None
            if c is None or c['ik14_std'] == seed_ik14:
                continue
            c.update(parent_ik14=seed_ik14, rules=rules, step=step, metric_key=None, source_id='m7_expand_rules_v1')
            rows.append(c)
    df = pl.DataFrame(rows, schema=_schema()) if rows else pl.DataFrame(schema=_schema())
    tmp = dest.with_suffix('.tmp')
    df.write_parquet(tmp, compression='zstd')
    os.replace(tmp, dest)
    rec = {'shard': idx, 'seeds': len(seeds), 'raw_products': raw, 'rows': df.height, 'sha256': sha_file(dest),
           'seconds': round(time.monotonic() - t, 1), 'bytes': dest.stat().st_size}
    tmp_r = rec_p.with_suffix('.jtmp')
    tmp_r.write_text(json.dumps(rec))
    os.replace(tmp_r, rec_p)
    return dict(rec, reused=False)


def cmd_expand(a):
    import polars as pl
    from multiprocessing import get_context
    rdkit_check()
    _rxns()   # fail early on a bad SMARTS
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    s = pl.read_parquet(a.seeds, columns=['seed_smiles', 'seed_ik14'])
    pairs = list(zip(s['seed_smiles'].to_list(), s['seed_ik14'].to_list()))
    shards = [pairs[i:i + a.shard_size] for i in range(0, len(pairs), a.shard_size)]
    if a.limit:
        shards = shards[:a.limit]
    binding = {'seeds': [a.seeds, sha_file(a.seeds)], 'shard_size': a.shard_size, 'step': a.step, 'code_sha256': code_sha(),
               'rules': RULES, 'mass_range': MASS_RANGE}
    bp = out / 'binding.json'
    if bp.exists():
        old = json.loads(bp.read_text())
        if {k: old.get(k) for k in ('seeds', 'shard_size', 'step', 'code_sha256')} != \
           {k: binding[k] for k in ('seeds', 'shard_size', 'step', 'code_sha256')}:
            raise SystemExit('output dir is bound to different seeds/code/shard size; use a new --out')
    else:
        bp.write_text(json.dumps(binding, indent=1))
    t = time.monotonic()
    done = 0
    # spawn, not fork: the parent has started polars' thread pool, and a forked child that writes parquet deadlocks on
    # its inherited locks (07-12 run: all 40 workers in futex_do_wait with 0-byte .tmp shards after ~16 min of compute)
    with get_context('spawn').Pool(a.workers, maxtasksperchild=20) as p:
        for rec in p.imap_unordered(_do_shard, [(i, sh, str(out), a.step) for i, sh in enumerate(shards)]):
            done += 1
            print(json.dumps({'progress': f'{done}/{len(shards)}', **rec, 'elapsed': round(time.monotonic() - t)}), flush=True)
    recs = [json.loads(Path(f).read_text()) for f in sorted(glob.glob(str(out / 'shard-*.json')))]
    man = {'binding': binding, 'shards': len(recs), 'rows': sum(r['rows'] for r in recs),
           'raw_products': sum(r['raw_products'] for r in recs), 'seeds_done': sum(r['seeds'] for r in recs),
           'bytes': sum(r['bytes'] for r in recs), 'cpu_seconds': sum(r['seconds'] for r in recs),
           'wall_seconds': round(time.monotonic() - t), 'shard_receipts': recs}
    (out / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(json.dumps({k: v for k, v in man.items() if k not in ('shard_receipts', 'binding')}))


# ---------------------------------------------------------------- measure
def _mk_of_smiles(smi):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    try:
        return smi, metric_key_of(Chem.MolFromSmiles(smi))
    except Exception:
        return smi, None


def cmd_measure(a):
    import numpy as np, polars as pl
    from multiprocessing import Pool
    panel = pl.read_parquet(a.panel)   # pubchem_coverage_per_identity.parquet: key, query_mass, truth flags, PubChem counts
    prod = pl.scan_parquet(str(Path(a.products) / 'shard-*.parquet')).select('isomeric_smiles', 'ik14_std', 'exact_mass')
    prod = prod.unique('ik14_std').collect().sort('exact_mass')
    m = prod['exact_mass'].to_numpy()
    win = []
    for key, qm in zip(panel['key'].to_list(), panel['query_mass'].to_list()):
        lo, hi = np.searchsorted(m, qm * (1 - 1e-5)), np.searchsorted(m, qm * (1 + 1e-5), 'right')
        win.append((key, lo, hi))
    inwin = pl.concat([prod.slice(lo, hi - lo).with_columns(pl.lit(key).alias('panel_key')) for key, lo, hi in win if hi > lo]) \
        if any(hi > lo for _, lo, hi in win) else prod.clear().with_columns(pl.lit('').alias('panel_key'))
    with Pool(a.workers) as p:
        mk = dict(p.imap_unordered(_mk_of_smiles, inwin['isomeric_smiles'].unique().to_list(), chunksize=200))
    inwin = inwin.with_columns(pl.col('isomeric_smiles').replace_strict(mk, default=None).alias('metric_key'))
    hit = inwin.filter((pl.col('metric_key') == pl.col('panel_key')) | (pl.col('ik14_std') == pl.col('panel_key')))
    hit_keys = set(hit['panel_key'].to_list())
    pc = pl.scan_parquet(a.pubchem).select(pl.col('ik14')).collect()['ik14']
    novel = inwin.filter(~pl.col('ik14_std').is_in(pc))
    counts = inwin.group_by('panel_key').len()
    nov_counts = novel.group_by('panel_key').len()
    cnt = dict(zip(counts['panel_key'].to_list(), counts['len'].to_list()))
    ncnt = dict(zip(nov_counts['panel_key'].to_list(), nov_counts['len'].to_list()))
    absent = panel.filter(pl.col('truth_within_30ppm_floor3mDa') & ~pl.col('pubchem_raw_match_30ppm_floor3mDa'))['key'].to_list()
    q = lambda v: dict(zip(('p25', 'median', 'p75', 'p90', 'max'), np.percentile(v, [25, 50, 75, 90, 100]).round(1).tolist())) if len(v) else None
    allk = panel['key'].to_list()
    rep = {'products_unique_ik14': prod.height, 'panel': panel.height,
           'recovered_all': len(hit_keys), 'recovered_absent_from_pubchem': len(set(absent) & hit_keys),
           'absent_from_pubchem': len(absent), 'recovered_keys_absent': sorted(set(absent) & hit_keys),
           'window10ppm_products': q([cnt.get(k, 0) for k in allk]),
           'window10ppm_products_not_in_pubchem': q([ncnt.get(k, 0) for k in allk]),
           'window10ppm_pubchem_reference': q(panel['pubchem_candidate_count_10ppm'].to_list()),
           'products_dir_manifest_sha256': sha_file(Path(a.products) / 'manifest.json') if (Path(a.products) / 'manifest.json').exists() else None,
           'code_sha256': code_sha()}
    Path(a.out).write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


def cmd_pack(a):
    """Kaggle layout: one row per std IK14 (first route kept, all routes counted), in_pubchem / in_seeds flags, sorted by
    exact mass, written as 50-Da mass-band parquet files (same banding as develuse/casmi26-own-pubchem) plus a manifest."""
    import polars as pl
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src = str(Path(a.products) / 'shard-*.parquet')
    lf = pl.scan_parquet(src)
    cols = [c for c in _schema() if c not in ('rules', 'parent_ik14')]
    agg = (lf.group_by('ik14_std').agg([pl.col(c).first() for c in cols if c != 'ik14_std'] +
                                       [pl.col('parent_ik14').first(), pl.col('parent_ik14').n_unique().alias('n_parents'),
                                        pl.col('rules').str.split('|').flatten().unique().sort().str.join('|').alias('rules')]))
    pc = pl.scan_parquet(a.pubchem).select(pl.col('ik14').alias('ik14_std')).unique().with_columns(pl.lit(True).alias('in_pubchem'))
    sd = pl.scan_parquet(a.seeds).select(pl.col('seed_ik14').alias('ik14_std')).unique().with_columns(pl.lit(True).alias('in_seeds'))
    df = (agg.join(pc, on='ik14_std', how='left').join(sd, on='ik14_std', how='left')
          .with_columns(pl.col('in_pubchem').fill_null(False), pl.col('in_seeds').fill_null(False),
                        ((pl.col('exact_mass') // 50) * 50).cast(pl.Int32).alias('mass_band'))
          .sort('exact_mass').collect())
    files = []
    for (band,), g in df.group_by(['mass_band'], maintain_order=True):
        f = out / f'm7_expand_{int(band):04d}.parquet'
        tmp = f.with_suffix('.tmp')
        g.drop('mass_band').write_parquet(tmp, compression='zstd', row_group_size=200_000)
        os.replace(tmp, f)
        files.append({'file': f.name, 'rows': g.height, 'bytes': f.stat().st_size, 'sha256': sha_file(f),
                      'mass_min': float(g['exact_mass'].min()), 'mass_max': float(g['exact_mass'].max())})
    prod_man = Path(a.products) / 'manifest.json'
    man = {'schema_version': 'casmi-dm/1', 'table': 'structures (m7 expansion sidecar)', 'key_level': 'ik14_std',
           'track_tags': ['A'], 'rows': df.height, 'novel_vs_pubchem': int((~df['in_pubchem']).sum()),
           'files': files, 'columns': df.drop('mass_band').columns,
           'inputs': {'products_manifest': [str(prod_man), sha_file(prod_man)], 'seeds': [a.seeds, sha_file(a.seeds)],
                      'pubchem_ik14': [a.pubchem]},
           'generator': {'code': 'experiments/m7_expand_20261207/m7_expand.py', 'code_sha256': code_sha()},
           'notes': 'metric_key deferred (null): compute at export for the top-25 only; isomeric SMILES keep source stereo'}
    (out / 'manifest.json').write_text(json.dumps(man, indent=1))
    print(json.dumps({k: v for k, v in man.items() if k != 'files'}))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('seeds'); s.add_argument('--coconut', required=True); s.add_argument('--train', required=True)
    s.add_argument('--exclude-keys', required=True); s.add_argument('--out', required=True); s.add_argument('--workers', type=int, default=8)
    e = sp.add_parser('expand'); e.add_argument('--seeds', required=True); e.add_argument('--out', required=True)
    e.add_argument('--shard-size', type=int, default=2000); e.add_argument('--workers', type=int, default=8)
    e.add_argument('--limit', type=int, default=0); e.add_argument('--step', type=int, default=1)
    m = sp.add_parser('measure'); m.add_argument('--products', required=True); m.add_argument('--panel', required=True)
    m.add_argument('--pubchem', required=True); m.add_argument('--out', required=True); m.add_argument('--workers', type=int, default=8)
    k = sp.add_parser('pack'); k.add_argument('--products', required=True); k.add_argument('--seeds', required=True)
    k.add_argument('--pubchem', required=True); k.add_argument('--out', required=True)
    a = ap.parse_args()
    {'seeds': cmd_seeds, 'expand': cmd_expand, 'measure': cmd_measure, 'pack': cmd_pack}[a.cmd](a)


if __name__ == '__main__':
    main()
