#!/usr/bin/env python3
"""500 new candidate features, computed from what the notebook has at runtime (Claude, 10 December 2026).

Owner 10-12: "Stel ook 500 nieuwe features voor die in het notebook tot stand komen en worden gebruikt, denk ook aan
interactie en hogere orde afgeleiden".

Runtime inputs only (identical in the notebook and in this replay, so train = inference, no c104-type contract gap):
* the Stage-5 candidate matrix (e5_dump / CTX.candidates: molecule_id, cand_key, cand_smiles, 70+ numeric columns);
* the query spectra (test.parquet: ms2_mzs, intensities, precursor_mz, adduct, ionization_mode, instrument_type, CE);
* RDKit 2026.03.3 on the candidate SMILES.
Families (exactly 500): A structure 64 | B spectrum x structure 60 | C window transforms 100 | D isomer/scaffold groups 43 |
E pairwise interactions 100 | F higher order 62 | G derivatives 38 | H context x candidate 25 | I ring/stereo 8.

Evaluation on the frozen fold-safe R3DEV replay frame (labels joined only for evaluation):
* univariate: direction chosen on folds 0-2, reported on folds 3-4: truth percentile within the window, and the flip
  rate = share of views where E5's top-1 is wrong and the feature puts the truth above that leader;
* multivariate: LightGBM LambdaRank, 5-fold over the view folds: base (existing e5_dump columns) vs base + 500;
  MRR@25 on the held-out fold, train/val gap reported.
No pandas. Usage: feature_factory_500.py --frame DIR (e5_dump, labels, views, dev_test parquet) --out DIR [--workers 48] [--no-cv]
"""
import argparse, hashlib, itertools, json, math, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import polars as pl

T0 = time.monotonic()
ELEM = ['C', 'H', 'N', 'O', 'S', 'P', 'F', 'Cl', 'Br', 'I']
FG = {   # 40 functional groups (SMARTS)
    'alcohol': '[CX4][OX2H]', 'phenol': 'c[OX2H]', 'carboxylic_acid': 'C(=O)[OX2H1]', 'ester': '[#6]C(=O)O[#6]', 'lactone': '[#6;R]C(=O)[O;R]',
    'amide': 'C(=O)[NX3]', 'amine_primary': '[NX3;H2][CX4]', 'amine_secondary': '[NX3;H1]([CX4])[CX4]', 'amine_tertiary': '[NX3;H0]([CX4])([CX4])[CX4]',
    'arom_n': 'n', 'nitro': '[N+](=O)[O-]', 'nitrile': 'C#N', 'ketone': '[#6][CX3](=O)[#6]', 'aldehyde': '[CX3H1](=O)[#6]', 'ether': '[OD2]([#6])[#6]',
    'methoxy': '[CH3][OX2][#6]', 'acetal': '[OX2][CX4][OX2]', 'hexose_like': 'OC1C(O)C(O)C(CO)OC1', 'pentose_like': 'OC1C(O)C(O)CO1',
    'sulfonamide': 'S(=O)(=O)N', 'sulfate': 'OS(=O)(=O)[OX2H1,OX1-]', 'phosphate': 'P(=O)(O)O', 'thioether': '[#6][SX2][#6]', 'aryl_halide': 'c[F,Cl,Br,I]',
    'alkene': '[CX3]=[CX3]', 'alkyne': 'C#C', 'epoxide': 'C1OC1', 'catechol': 'c([OX2H])c[OX2H]', 'quinone': 'O=C1C=CC(=O)C=C1',
    'indole': 'c1ccc2[nH]ccc2c1', 'purine': 'c1ncc2nc[nH]c2n1', 'steroid': 'C1CCC2C(C1)CCC1C2CCC2CCCC12', 'flavone': 'O=c1cc(-c2ccccc2)oc2ccccc12',
    'coumarin': 'O=c1ccc2ccccc2o1', 'isoprenyl': 'CC(C)=CC', 'long_chain': 'CCCCCCCC', 'n_acetyl': 'CC(=O)N', 'guanidine': 'NC(N)=N',
    'carbonyl_any': '[CX3]=O', 'benzene': 'c1ccccc1'}
LOSS = {   # 20 diagnostic neutral losses (Da) -> functional groups that explain them
    'H2O': (18.010565, ['alcohol', 'phenol', 'carboxylic_acid']), 'NH3': (17.026549, ['amine_primary', 'amide']), 'CO': (27.994915, ['ketone', 'aldehyde', 'phenol']),
    'CO2': (43.989829, ['carboxylic_acid', 'ester', 'lactone']), 'HCOOH': (46.005479, ['carboxylic_acid']), 'CH3': (15.023475, ['methoxy']),
    'CH3OH': (32.026215, ['methoxy', 'ester']), 'C2H4': (28.031300, ['long_chain']), 'hexose': (162.052824, ['hexose_like', 'acetal']),
    'deoxyhexose': (146.057909, ['acetal']), 'pentose': (132.042259, ['pentose_like', 'acetal']), 'glucuronic': (176.032088, ['acetal', 'carboxylic_acid']),
    'malonyl': (86.000394, ['ester']), 'acetyl': (42.010565, ['n_acetyl', 'ester']), 'coumaroyl': (146.036779, ['ester', 'phenol']),
    'caffeoyl': (162.031694, ['ester', 'catechol']), 'galloyl': (152.010959, ['ester', 'phenol']), 'SO3': (79.956815, ['sulfate', 'sulfonamide']),
    'HPO3': (79.966331, ['phosphate']), 'HCN': (27.010899, ['arom_n', 'nitrile'])}
TOLS = [0.002, 0.005, 0.01, 0.02]
C_FEATS = ['v2_parsimony', 'v2_int1', 'v2_loss', 'v2_peak12w', 'v2_top10w', 'cut_intensity_coverage', 'cut_match_precision', 'cut_peak_coverage',
           'cut_top10_coverage', 'loss_intensity_coverage', 'fp_density', 'fp_mlp_gap', 'n_hit05', 'n_hit07', 'n_ehit05', 'library', 'pop_e1',
           'abs_ppm', '_zP', '_zB', '_zS', '_zR4b', '_zR4s', '_e5', 'baseline']
D_FEATS = ['_e5', 'fp_mlp', 'v2_int12w', 'dmax', 'pop_e1', 'analog', 'emax', 'cut_intensity_coverage']
KEYS = ['fp_mlp', 'v2_int12w', 'v2_precision', 'dmax', 'emax', 'analog', 'pop_e1', 'neg_abs_ppm', 'cut_intensity_coverage', 'loss_intensity_coverage',
        '_zP', '_zS', '_zR4b', 'nat']   # nat = coconut or expansion


def log(**k):
    print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), flush=True)


_PAT = None


def _struct(smi):
    global _PAT
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors as D
    from rdkit.Chem.Scaffolds import MurckoScaffold
    RDLogger.DisableLog('rdApp.*')
    if _PAT is None:
        _PAT = {k: Chem.MolFromSmarts(v) for k, v in FG.items()}
    m = Chem.MolFromSmiles(smi or '')
    if m is None:
        return None
    mh = Chem.AddHs(m); cnt = {e: 0 for e in ELEM}
    for a in mh.GetAtoms():
        s = a.GetSymbol()
        if s in cnt:
            cnt[s] += 1
    ri = m.GetRingInfo(); sizes = [len(r) for r in ri.AtomRings()]
    try:
        scaf = MurckoScaffold.MurckoScaffoldSmiles(mol=MurckoScaffold.MakeScaffoldGeneric(MurckoScaffold.GetScaffoldForMol(m)))
    except Exception:
        scaf = ''
    heavy = m.GetNumHeavyAtoms() or 1; C = cnt['C'] or 1; X = cnt['F'] + cnt['Cl'] + cnt['Br'] + cnt['I']
    arom = sum(1 for a in m.GetAtoms() if a.GetIsAromatic())
    stereo = Chem.FindMolChiralCenters(m, includeUnassigned=True, useLegacyImplementation=False)
    r = {f'A_n_{e}': float(cnt[e]) for e in ELEM}
    r.update({'A_dbe': cnt['C'] - cnt['H'] / 2 - X / 2 + cnt['N'] / 2 + 1, 'A_o_c': cnt['O'] / C, 'A_n_c': cnt['N'] / C, 'A_h_c': cnt['H'] / C,
              'A_hetero_frac': (heavy - cnt['C']) / heavy, 'A_arom_rings': float(D.CalcNumAromaticRings(m)), 'A_arom_atom_frac': arom / heavy,
              'A_stereocentres': float(len(stereo)), 'A_ring_systems': float(len(Chem.GetSymmSSSR(m))), 'A_max_ring': float(max(sizes) if sizes else 0),
              'A_spiro': float(D.CalcNumSpiroAtoms(m)), 'A_bridgehead': float(D.CalcNumBridgeheadAtoms(m)), 'A_formal_charge': float(Chem.GetFormalCharge(m)),
              'A_hetero_mass_frac': 1.0 - (12.0 * cnt['C'] + 1.007825 * cnt['H']) / max(D.CalcExactMolWt(m), 1.0)})
    for k, p in _PAT.items():
        r[f'A_fg_{k}'] = float(len(m.GetSubstructMatches(p))) if p is not None else 0.0
    for s in (3, 5, 6, 7):
        r[f'I_ring{s}'] = float(sum(1 for x in sizes if x == s))
    r['I_ring8p'] = float(sum(1 for x in sizes if x >= 8))
    r['I_undef_stereo'] = float(sum(1 for _, t in stereo if t == '?'))
    r['I_isotope'] = float(any(a.GetIsotope() for a in m.GetAtoms()))
    r['I_components'] = float(len(Chem.GetMolFrags(m)))
    r['formula'] = D.CalcMolFormula(m); r['scaffold'] = hashlib.sha1(scaf.encode()).hexdigest()[:12]
    return r


def struct_table(smiles, workers):
    with Pool(workers) as p:
        res = p.map(_struct, smiles, chunksize=512)
    rows = [{'cand_smiles': s, **r} for s, r in zip(smiles, res) if r is not None]
    return pl.from_dicts(rows, infer_schema_length=None)


def query_table(spec):
    """Per molecule_id: intensity of peaks at precursor - loss (max over spectra), per tolerance; CE stats; context flags."""
    out = []
    for mid, g in spec.group_by('molecule_id'):
        mid = mid[0] if isinstance(mid, tuple) else mid
        r = {'molecule_id': mid}; ces = []
        acc = {(k, t): 0.0 for k in LOSS for t in TOLS}
        for s in g.iter_rows(named=True):
            mz = np.asarray(s['ms2_mzs'] or [], float); it = np.asarray(s['ms2_normalized_intensities'] or [], float)
            if len(it):
                it = it / max(it.max(), 1e-12)
            P = float(s['precursor_mz'] or 0)
            for k, (L, _) in LOSS.items():
                dd = np.abs(mz - (P - L))
                for t in TOLS:
                    acc[(k, t)] = max(acc[(k, t)], float(it[dd <= t].sum()) if len(it) else 0.0)
            ce = s['collision_energy_ev']
            if isinstance(ce, list):
                ces += [x for x in ce if x is not None]
        for (k, t), v in acc.items():
            r[f'q_{k}_{t}'] = v
        inst = ' '.join(str(x).lower() for x in g['instrument_type'].to_list()); mode = str(g['ionization_mode'][0]).lower(); add = ' '.join(g['adduct'].to_list())
        r.update({'G_n_spectra': float(g.height), 'G_ce_mean': float(np.mean(ces)) if ces else 0.0, 'G_ce_range': float(np.ptp(ces)) if ces else 0.0,
                  'ctx_tims': float('tims' in inst), 'ctx_qtof': float('tof' in inst and 'tims' not in inst), 'ctx_orbi': float('orbitrap' in inst or 'ft' in inst),
                  'ctx_lowres': float(any(x in inst for x in ('qqq', 'trap', 'ion trap', ' it'))), 'ctx_pos': float(mode.startswith('pos')),
                  'ctx_naK': float('Na' in add or '[M+K]' in add), 'ctx_nh4': float('NH4' in add), 'ctx_prec': float(g['precursor_mz'].mean() or 0)})
        out.append(r)
    return pl.from_dicts(out, infer_schema_length=None)


def build(e5, st, qt):
    """Returns (frame with 500 F_ columns, catalogue list). All expressions are polars and run identically in the notebook."""
    cat = []
    def add(name, fam, order, expr, definition, lever):
        cat.append({'name': name, 'family': fam, 'order': order, 'definition': definition, 'lever': lever}); return expr.cast(pl.Float32).alias(name)
    df = e5.join(st, on='cand_smiles', how='left').join(qt, on='molecule_id', how='left')
    df = df.with_columns((pl.col('mass_error_ppm').abs()).alias('abs_ppm'), (-pl.col('mass_error_ppm').abs()).alias('neg_abs_ppm'),
                         (pl.col('coconut').fill_null(0).gt(0) | pl.col('expansion').fill_null(False)).cast(pl.Float32).alias('nat'))
    g, gf, gs = 'molecule_id', ['molecule_id', 'formula'], ['molecule_id', 'scaffold']
    ZG = ['_e5', 'fp_mlp', 'v2_int12w', 'dmax', 'emax', 'analog', 'pop_e1', 'v2_precision', 'cut_intensity_coverage', 'loss_intensity_coverage']
    num = lambda c: pl.col(c).cast(pl.Float64).fill_null(0)
    # helper columns first, so that no window expression is nested inside another one
    df = df.with_columns([num(c).max().over(g).alias(f'_mx_{c}') for c in C_FEATS] + [num('_e5').max().over(gf).alias('_fbest_e5')]
                         + [((num(c) - num(c).mean().over(g)) / (num(c).std().over(g) + 1e-9)).alias(f'_zw_{c}') for c in ZG])
    df = df.with_columns([(num(c) == pl.col(f'_mx_{c}')).cast(pl.Int32).sum().over(g).alias(f'_nmx_{c}') for c in C_FEATS]
                         + [pl.when(num(c) == pl.col(f'_mx_{c}')).then(None).otherwise(num(c)).max().over(g).alias(f'_mx2raw_{c}') for c in C_FEATS])
    ex = []
    # A structure (64)
    for c in [f'A_n_{e}' for e in ELEM] + ['A_dbe', 'A_o_c', 'A_n_c', 'A_h_c', 'A_hetero_frac', 'A_arom_rings', 'A_arom_atom_frac', 'A_stereocentres', 'A_ring_systems',
                                          'A_max_ring', 'A_spiro', 'A_bridgehead', 'A_formal_charge', 'A_hetero_mass_frac'] + [f'A_fg_{k}' for k in FG]:
        ex.append(add('F_' + c, 'A_structure', 1, pl.col(c).fill_null(0), f'RDKit {c[2:]} of the candidate', 'K1/N5 isomer discrimination; S2 class'))
    # B spectrum x structure (60): query loss signal, explained, unexplained
    for k, (L, grp) in LOSS.items():
        has = sum(pl.col(f'A_fg_{x}').fill_null(0) for x in grp).gt(0).cast(pl.Float32); q = pl.col(f'q_{k}_0.01').fill_null(0)
        ex.append(add(f'F_B_q_{k}', 'B_spectrum_structure', 1, q, f'query intensity at precursor-{L:.4f} Da (±0.01, max over spectra)', 'L6/N4 fragment evidence'))
        ex.append(add(f'F_B_expl_{k}', 'B_spectrum_structure', 2, q * has, f'q_{k} x candidate has {"/".join(grp)}', 'N4 explain loss by substructure'))
        ex.append(add(f'F_B_unexpl_{k}', 'B_spectrum_structure', 2, q * (1 - has), f'q_{k} x candidate lacks {"/".join(grp)} (penalty)', 'N4/D1 isomer exclusion'))
    # C window transforms (100)
    for c in C_FEATS:
        x = num(c); mx = pl.col(f'_mx_{c}'); n_mx = pl.col(f'_nmx_{c}')
        mx2 = pl.when(n_mx > 1).then(mx).otherwise(pl.col(f'_mx2raw_{c}'))
        ex.append(add(f'F_C_z_{c}', 'C_window', 2, ((x - x.mean().over(g)) / (x.std().over(g) + 1e-9)), f'z-score of {c} within the query window', 'ranker normalisation'))
        ex.append(add(f'F_C_pct_{c}', 'C_window', 2, x.rank('average').over(g) / pl.len().over(g), f'percentile of {c} within the window', 'ranker normalisation'))
        ex.append(add(f'F_C_gapmax_{c}', 'C_window', 2, x - mx, f'{c} minus window max', 'K5 near-ties'))
        ex.append(add(f'F_C_gapother_{c}', 'C_window', 2, pl.when(x == mx).then(x - mx2.fill_null(x)).otherwise(x - mx), f'{c} minus best other candidate', 'K7 rank-1 margin'))
    # D isomer / scaffold groups (43)
    ex.append(add('F_D_isomer_pressure', 'D_isomer_group', 2, pl.len().over(gf).cast(pl.Float64), 'number of candidates with the same formula in the window', 'K1'))
    ex.append(add('F_D_log_isomer_pressure', 'D_isomer_group', 2, pl.len().over(gf).cast(pl.Float64).log1p(), 'log1p isomer pressure', 'K1'))
    ex.append(add('F_D_n_formulas', 'D_isomer_group', 2, pl.col('formula').n_unique().over(g).cast(pl.Float64), 'distinct formulas in the window', 'K1'))
    ex.append(add('F_D_scaffold_pressure', 'D_isomer_group', 2, pl.len().over(gs).cast(pl.Float64), 'candidates sharing the generic Murcko scaffold', 'N5'))
    for c in D_FEATS:
        x = pl.col(c).cast(pl.Float64).fill_null(0)
        ex.append(add(f'F_D_frank_{c}', 'D_isomer_group', 2, x.rank('average', descending=True).over(gf), f'rank of {c} within the same-formula group', 'D1/K1'))
        ex.append(add(f'F_D_fz_{c}', 'D_isomer_group', 2, (x - x.mean().over(gf)) / (x.std().over(gf).fill_null(0) + 1e-9), f'z of {c} within the same-formula group', 'D1/K1'))
        ex.append(add(f'F_D_fgap_{c}', 'D_isomer_group', 2, x - x.max().over(gf), f'{c} minus best in the same-formula group', 'D1/K1'))
    e5x = pl.col('_e5').cast(pl.Float64).fill_null(0)
    ex.append(add('F_D_is_formula_leader', 'D_isomer_group', 3, (e5x == e5x.max().over(gf)).cast(pl.Float64), 'candidate leads its formula group on E5', 'D1'))
    ex.append(add('F_D_formula_rank_window', 'D_isomer_group', 3, pl.col('_fbest_e5').rank('dense', descending=True).over(g), 'rank of the formula group (by its best E5) in the window', 'K1'))
    ex.append(add('F_D_formula_lib_share', 'D_isomer_group', 3, (pl.col('dmax').fill_null(0) > 0.7).cast(pl.Float64).mean().over(gf), 'share of the formula group with a library hit', 'L1/K3'))
    for c in ['_e5', 'fp_mlp', 'v2_int12w', 'dmax']:
        x = pl.col(c).cast(pl.Float64).fill_null(0)
        ex.append(add(f'F_D_srank_{c}', 'D_isomer_group', 2, x.rank('average', descending=True).over(gs), f'rank of {c} within the scaffold group', 'N5'))
        ex.append(add(f'F_D_sz_{c}', 'D_isomer_group', 2, (x - x.mean().over(gs)) / (x.std().over(gs).fill_null(0) + 1e-9), f'z of {c} within the scaffold group', 'N5'))
        ex.append(add(f'F_D_sgap_{c}', 'D_isomer_group', 2, x - x.max().over(gs), f'{c} minus best in the scaffold group', 'N5'))
    # E pairwise interactions (91 + 9)
    for a, b in itertools.combinations(KEYS, 2):
        ex.append(add(f'F_E_{a}_x_{b}', 'E_interaction', 2, pl.col(a).cast(pl.Float64).fill_null(0) * pl.col(b).cast(pl.Float64).fill_null(0), f'{a} * {b}', 'ranker interactions'))
    exp_ = pl.col('expansion').cast(pl.Float64).fill_null(0); coc = (pl.col('coconut').fill_null(0) > 0).cast(pl.Float64)
    for nm, e_, d_ in [('dmax_x_coconut', pl.col('dmax').fill_null(0) * coc, 'dmax * coconut'), ('dmax_x_expansion', pl.col('dmax').fill_null(0) * exp_, 'dmax * expansion'),
                       ('pop_x_coconut', pl.col('pop_e1').fill_null(0) * coc, 'pop * coconut'), ('pop_x_expansion', pl.col('pop_e1').fill_null(0) * exp_, 'pop * expansion'),
                       ('analog_x_expansion', pl.col('analog').fill_null(0) * exp_, 'analog * expansion'), ('fp_x_expansion', pl.col('fp_mlp').fill_null(0) * exp_, 'fp_mlp * expansion'),
                       ('v2_x_expansion', pl.col('v2_int12w').fill_null(0) * exp_, 'v2_int12w * expansion'),
                       ('isoP_x_fpz', pl.len().over(gf).cast(pl.Float64).log1p() * pl.col('st_fp_mlp_z').fill_null(0), 'log isomer pressure * fp_mlp z'),
                       ('isoP_x_v2z', pl.len().over(gf).cast(pl.Float64).log1p() * pl.col('st_v2_int12w_z').fill_null(0), 'log isomer pressure * v2 z')]:
        ex.append(add(f'F_E2_{nm}', 'E_interaction', 2, e_, d_, 'K1/K3 context'))
    # F higher order (62)
    for a in KEYS:
        ex.append(add(f'F_F_sq_{a}', 'F_higher_order', 2, pl.col(a).cast(pl.Float64).fill_null(0) ** 2, f'{a}^2', 'non-linearity'))
    for a in KEYS[:4]:
        ex.append(add(f'F_F_cube_{a}', 'F_higher_order', 3, pl.col(a).cast(pl.Float64).fill_null(0) ** 3, f'{a}^3', 'non-linearity'))
    for a, b, c in itertools.combinations(KEYS[:6], 3):
        ex.append(add(f'F_F_{a}_x_{b}_x_{c}', 'F_higher_order', 3, pl.col(a).cast(pl.Float64).fill_null(0) * pl.col(b).cast(pl.Float64).fill_null(0) * pl.col(c).cast(pl.Float64).fill_null(0), f'{a}*{b}*{c}', 'third-order interaction'))
    for a, b in [('fp_mlp', 'v2_parsimony'), ('dmax', 'emax'), ('v2_int12w', 'v2_peak12w'), ('analog', 'dmax'), ('fp_mlp', 'fp_density'), ('cut_intensity_coverage', 'cut_peak_coverage'),
                 ('loss_intensity_coverage', 'cut_intensity_coverage'), ('v2_precision', 'v2_parsimony'), ('pop_e1', 'fp_mlp'), ('_zP', '_zS')]:
        ex.append(add(f'F_F_ratio_{a}_{b}', 'F_higher_order', 2, pl.col(a).cast(pl.Float64).fill_null(0) / (pl.col(b).cast(pl.Float64).fill_null(0).abs() + 1e-3), f'{a} / (|{b}|+1e-3)', 'scale-free ratio'))
    for a in ['dmax', 'emax', 'analog', 'pop_e1', 'v2_int12w', 'v2_loghyp', 'cut_log_hypotheses', 'top1cnt', 'n_hit05', 'log_candidate_count']:
        ex.append(add(f'F_F_log_{a}', 'F_higher_order', 2, pl.col(a).cast(pl.Float64).fill_null(0).abs().log1p(), f'log1p|{a}|', 'monotone transform'))
    for a in ['fp_mlp', 'v2_int12w', 'dmax', 'emax']:
        ex.append(add(f'F_F_sqrt_{a}', 'F_higher_order', 2, pl.col(a).cast(pl.Float64).fill_null(0).clip(0, None).sqrt(), f'sqrt {a}', 'monotone transform'))
    # G derivatives (38)
    def expl(t):
        return sum(pl.col(f'q_{k}_{t}').fill_null(0) * sum(pl.col(f'A_fg_{x}').fill_null(0) for x in grp).gt(0).cast(pl.Float64) for k, (L, grp) in LOSS.items())
    E = {t: expl(t) for t in TOLS}
    for t in TOLS:
        ex.append(add(f'F_G_expl_tol{t}', 'G_derivative', 1, E[t], f'explained loss intensity at ±{t} Da', 'tolerance curve'))
    for t1, t2 in zip(TOLS, TOLS[1:]):
        ex.append(add(f'F_G_d1_{t1}_{t2}', 'G_derivative', 2, (E[t2] - E[t1]) / (t2 - t1), f'first derivative of explained intensity between ±{t1} and ±{t2} Da', 'mass accuracy of fragments'))
    for a, b, c in zip(TOLS, TOLS[1:], TOLS[2:]):
        ex.append(add(f'F_G_d2_{a}_{c}', 'G_derivative', 3, (E[c] - E[b]) / (c - b) - (E[b] - E[a]) / (b - a), f'second derivative of explained intensity around ±{b} Da', 'curvature: exact vs. accidental matches'))
    for c in ZG:
        zw = pl.col(f'_zw_{c}')
        ex.append(add(f'F_G_zgrad_{c}', 'G_derivative', 3, zw - zw.max().over(gf), f'window-z of {c} minus that of the formula-group leader (group gradient)', 'D1 isomer gradient'))
    re5 = e5x.rank('average', descending=True).over(g)
    rdis = {}
    for c in ['fp_mlp', 'v2_int12w', 'dmax', 'emax', 'analog', 'pop_e1', 'cut_intensity_coverage', '_zS']:
        rdis[c] = re5 - pl.col(c).cast(pl.Float64).fill_null(0).rank('average', descending=True).over(g)
        ex.append(add(f'F_G_rankdis_{c}', 'G_derivative', 2, rdis[c], f'rank(E5) - rank({c}) in the window (disagreement)', 'complementary evidence'))
    for a, b in [('fp_mlp', 'v2_int12w'), ('fp_mlp', 'dmax'), ('v2_int12w', 'dmax')]:
        ex.append(add(f'F_G_rankdis_{a}_x_{b}', 'G_derivative', 3, rdis[a] * rdis[b], f'rank disagreement {a} x {b}', 'agreeing alternative evidence'))
    heavy = pl.col('heavy').cast(pl.Float64).fill_null(0); rot = pl.col('rotatable').cast(pl.Float64).fill_null(0)
    for nm, e_, d_ in [('n_spectra', pl.col('G_n_spectra').fill_null(1), 'spectra per query'), ('ce_mean', pl.col('G_ce_mean').fill_null(0), 'mean collision energy'),
                       ('ce_range', pl.col('G_ce_range').fill_null(0), 'CE range'), ('ce_range_x_heavy', pl.col('G_ce_range').fill_null(0) * heavy, 'CE range * heavy atoms'),
                       ('ce_mean_x_rot', pl.col('G_ce_mean').fill_null(0) * rot, 'mean CE * rotatable bonds')]:
        ex.append(add(f'F_G_{nm}', 'G_derivative', 2, e_, d_, 'D6 CE'))
    ap_ = pl.col('abs_ppm').cast(pl.Float64).fill_null(0)
    ex.append(add('F_G_ppm_minus_min', 'G_derivative', 2, ap_ - ap_.min().over(g), '|ppm| minus window minimum', 'P1/R7'))
    ex.append(add('F_G_ppm_minus_med', 'G_derivative', 2, ap_ - ap_.median().over(g), '|ppm| minus window median', 'P1/R7'))
    ex.append(add('F_G_ppm_rank_d2', 'G_derivative', 3, (ap_.rank('average').over(g) / pl.len().over(g)) ** 2 - (ap_.rank('average').over(g) / pl.len().over(g)), 'curvature of the ppm percentile', 'P1/R7'))
    # H context x candidate (25)
    for ctx in ['ctx_tims', 'ctx_qtof', 'ctx_orbi', 'ctx_lowres']:
        for c in ['abs_ppm', 'dmax', 'v2_int12w', 'fp_mlp']:
            ex.append(add(f'F_H_{ctx}_x_{c}', 'H_context', 2, pl.col(ctx).fill_null(0) * pl.col(c).cast(pl.Float64).fill_null(0), f'{ctx} * {c}', 'D2/P4 instrument domain'))
    pos = pl.col('ctx_pos').fill_null(1)
    acid = pl.col('A_fg_carboxylic_acid').fill_null(0); amine = (pl.col('A_fg_amine_primary') + pl.col('A_fg_amine_secondary') + pl.col('A_fg_amine_tertiary') + pl.col('A_fg_arom_n')).fill_null(0)
    for nm, e_, d_ in [('pos_x_amine', pos * amine, 'positive mode * basic N'), ('neg_x_acid', (1 - pos) * acid, 'negative mode * acid'), ('pos_x_acid', pos * acid, 'positive * acid'),
                       ('neg_x_amine', (1 - pos) * amine, 'negative * basic N'), ('naK_x_O', pl.col('ctx_naK').fill_null(0) * pl.col('A_n_O').fill_null(0), 'Na/K adduct * O count'),
                       ('nh4_x_O', pl.col('ctx_nh4').fill_null(0) * pl.col('A_n_O').fill_null(0), 'NH4 adduct * O count'),
                       ('lcc_x_fpz', pl.col('log_candidate_count').fill_null(0) * pl.col('st_fp_mlp_z').fill_null(0), 'log candidates * fp z'),
                       ('lcc_x_v2z', pl.col('log_candidate_count').fill_null(0) * pl.col('st_v2_int12w_z').fill_null(0), 'log candidates * v2 z'),
                       ('prec_x_heavy', pl.col('ctx_prec').fill_null(0) * heavy / 1000, 'precursor m/z * heavy atoms')]:
        ex.append(add(f'F_H_{nm}', 'H_context', 2, e_, d_, 'R6/D3 ion chemistry'))
    # I ring / stereo (8)
    for c in ['I_ring3', 'I_ring5', 'I_ring6', 'I_ring7', 'I_ring8p', 'I_undef_stereo', 'I_isotope', 'I_components']:
        ex.append(add('F_' + c, 'I_ring_stereo', 1, pl.col(c).fill_null(0), f'RDKit {c[2:]}', 'I1/N5'))
    assert len(ex) == 500 and len({c['name'] for c in cat}) == 500, (len(ex), len({c['name'] for c in cat}))
    out = df.select('molecule_id', 'cand_key', '_e5', *[c for c in e5.columns if c not in ('molecule_id', 'cand_key', '_e5')], *ex)
    return out, cat


def mrr25(scores, labels, groups):
    rr = []
    for s, l in zip(np.split(scores, np.cumsum(groups)[:-1]), np.split(labels, np.cumsum(groups)[:-1])):
        if l.max() <= 0:
            rr.append(0.0); continue
        t = s[l > 0].max(); r = int((s > t).sum()) + 1
        rr.append(1.0 / r if r <= 25 else 0.0)
    return float(np.mean(rr)), len(rr)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--frame', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=48); ap.add_argument('--no-cv', action='store_true'); ap.add_argument('--no-screen', action='store_true')
    ap.add_argument('--drop-regex', default='', help='drop base and new features whose name matches (e.g. simulation artefacts: expansion|coconut|nat)')
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    import re; DROP = re.compile(a.drop_regex) if a.drop_regex else None
    e5 = pl.read_parquet(a.frame / 'e5_dump.parquet'); spec = pl.read_parquet(a.frame / 'dev_test.parquet')
    smiles = e5['cand_smiles'].unique().drop_nulls().to_list(); log(stage='inputs', rows=e5.height, smiles=len(smiles))
    st = struct_table(smiles, a.workers); log(stage='rdkit', rows=st.height)
    qt = query_table(spec); log(stage='query', rows=qt.height)
    F, cat = build(e5, st, qt); log(stage='features', rows=F.height, cols=F.width)
    (a.out / 'features_500_catalogue.json').write_text(json.dumps(cat, indent=1))
    lab = pl.read_parquet(a.frame / 'labels.parquet').select('molecule_id', 'cand_key', 'label')
    views = pl.read_parquet(a.frame / 'views.parquet').select(pl.col('_group').alias('molecule_id'), 'fold', 'cls')
    D = F.join(lab, on=['molecule_id', 'cand_key'], how='left').with_columns(pl.col('label').fill_null(0)).join(views, on='molecule_id', how='left')
    D = D.filter(pl.col('fold').is_not_null()).sort('molecule_id')
    names = [c['name'] for c in cat if not (DROP and DROP.search(c['name']))]
    # univariate screen
    pos_views = D.group_by('molecule_id').agg(pl.col('label').max().alias('has')).filter(pl.col('has') > 0)['molecule_id']
    U = D.filter(pl.col('molecule_id').is_in(pos_views))
    lead = U.sort('_e5', descending=True).group_by('molecule_id', maintain_order=True).first().select('molecule_id', pl.col('label').alias('lead_is_truth'), *[pl.col(n).alias(n + '__lead') for n in names])
    tru = U.filter(pl.col('label') > 0).group_by('molecule_id').agg(*[pl.col(n).max() for n in names], pl.col('fold').first())
    pct = U.select('molecule_id', 'label', *[(pl.col(n).rank('average').over('molecule_id') / pl.len().over('molecule_id')).alias(n) for n in names]).filter(pl.col('label') > 0).group_by('molecule_id').agg(*[pl.col(n).max() for n in names])
    W = tru.join(lead, on='molecule_id').join(pct.rename({n: n + '__pct' for n in names}), on='molecule_id')
    tr, te = W.filter(pl.col('fold') <= 2), W.filter(pl.col('fold') >= 3)
    rows = []
    for c in ([] if a.no_screen else [c for c in cat if c['name'] in set(names)]):
        n = c['name']
        def stats(X, sign):
            wrong = X.filter(pl.col('lead_is_truth') == 0)
            d = (pl.col(n) - pl.col(n + '__lead')) * sign
            flip = wrong.select(((d > 0).cast(pl.Float64) + 0.5 * (d == 0).cast(pl.Float64)).mean()).item() if wrong.height else None
            p = X.select(pl.col(n + '__pct')).to_series().mean(); p = p if sign > 0 else 1 - p
            return flip, p
        f_p, p_p = stats(tr, 1); f_n, p_n = stats(tr, -1)
        sign = 1 if (p_p or 0) >= (p_n or 0) else -1
        f_tr, p_tr = (f_p, p_p) if sign > 0 else (f_n, p_n); f_te, p_te = stats(te, sign)
        rows.append({**c, 'direction': '+' if sign > 0 else '-', 'pct_train': p_tr, 'pct_test': p_te, 'flip_train': f_tr, 'flip_test': f_te,
                     'nonnull': float(D.select(pl.col(n).is_not_null().mean()).item()), 'nonzero': float(D.select((pl.col(n).fill_null(0) != 0).mean()).item())})
    S = pl.from_dicts(rows).sort('flip_test', descending=True, nulls_last=True) if rows else pl.DataFrame({'name': [], 'family': [], 'order': [], 'direction': [], 'pct_test': [], 'flip_test': [], 'flip_train': []})
    if rows:
        S.write_csv(a.out / 'screen_500.csv')
    log(stage='screen', views_train=tr.height, views_test=te.height, wrong_lead_test=te.filter(pl.col('lead_is_truth') == 0).height)
    res = {'univariate_top20': S.head(20).select('name', 'family', 'order', 'direction', 'pct_test', 'flip_test', 'flip_train').to_dicts()}
    if not a.no_cv:
        import lightgbm as lgb
        base = [c for c in e5.columns if c not in ('molecule_id', 'cand_key', 'cand_smiles', 'output_smiles', 'ci') and e5[c].dtype.is_numeric()] + ['expansion']
        base = [c for c in base if not (DROP and DROP.search(c))]; res['n_base'] = len(base); res['n_new'] = len(names); res['drop_regex'] = a.drop_regex
        D2 = D.with_columns(pl.col('expansion').cast(pl.Float32))
        cv = []
        for k in range(5):
            trn, tst = D2.filter(pl.col('fold') != k).sort('molecule_id'), D2.filter(pl.col('fold') == k).sort('molecule_id')
            gtr = trn.group_by('molecule_id', maintain_order=True).len()['len'].to_numpy(); gte = tst.group_by('molecule_id', maintain_order=True).len()['len'].to_numpy()
            ytr, yte = trn['label'].to_numpy(), tst['label'].to_numpy()
            r = {'fold': k, 'e5_test': mrr25(tst['_e5'].to_numpy(), yte, gte)[0]}
            for tag, cols in (('base', base), ('base_plus_500', base + names)):
                m = lgb.LGBMRanker(objective='lambdarank', n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50, subsample=0.8, subsample_freq=1,
                                   colsample_bytree=0.5, lambdarank_truncation_level=25, verbose=-1, n_jobs=32)
                m.fit(trn.select(cols).to_numpy().astype(np.float32), ytr, group=gtr)
                r[f'{tag}_train'] = mrr25(m.predict(trn.select(cols).to_numpy().astype(np.float32)), ytr, gtr)[0]
                r[f'{tag}_test'] = mrr25(m.predict(tst.select(cols).to_numpy().astype(np.float32)), yte, gte)[0]
                if tag == 'base_plus_500':
                    imp = sorted(zip(cols, m.booster_.feature_importance('gain')), key=lambda x: -x[1])
                    r['top_gain'] = [(c, round(float(v), 1)) for c, v in imp[:25]]
            r['delta_test'] = r['base_plus_500_test'] - r['base_test']; cv.append(r); log(stage='cv', **{k2: (round(v, 4) if isinstance(v, float) else v) for k2, v in r.items() if k2 != 'top_gain'})
        res['cv'] = cv
        res['cv_mean'] = {k2: float(np.mean([r[k2] for r in cv])) for k2 in ('e5_test', 'base_train', 'base_test', 'base_plus_500_train', 'base_plus_500_test', 'delta_test')}
        res['cv_sd_delta'] = float(np.std([r['delta_test'] for r in cv]))
    (a.out / 'features_500_result.json').write_text(json.dumps(res, indent=1)); log(stage='done', **(res.get('cv_mean') or {}))


if __name__ == '__main__':
    main()
