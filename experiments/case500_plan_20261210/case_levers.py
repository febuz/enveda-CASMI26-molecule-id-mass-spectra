#!/usr/bin/env python3
"""Per-case improvement points for the old 500 CASMI26 cases (owner 10-12) and a ranked improvement plan.

Claude lane 1, 10 December 2026. Deterministic and reproducible: no labels enter any model; the labels only say where
the reference stood (as in the case PDFs). For every case the evidence (casusbewijs schema: selection, anchors with
features/ranks/source fields/library readback, stages Massa/E0/C104, counts) is turned into signals; ~45 levers
(retrieval, mass/precision, library, augmentation, datasets, neural, ranker, identity/keys, fusion, compute) are scored
on those signals with case-specific numbers; the 20 highest form the case's list. Cases already at rank 1 get the
levers that protect or widen their margin.

Attribution: the case's potential gain g = 1 - RR(E0) (RR = 1/rank within 25, else 0; 1 if the reference is not in the
pool) is split over its 20 points in proportion to their scores. Summed over cases this gives each lever's potential
ΔMRR share. It is an upper-bound attribution for prioritisation, not a forecast: levers overlap and are not additive.

Usage: case_levers.py --evidence A.json.gz [--evidence B.json.gz] --out DIR [--workers 8]
"""
import argparse, csv, gzip, json, math
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

LOWRES = ('qqq', 'qq', 'ion trap', 'it-', 'lit', 'qit', 'triple', 'q-trap', 'qtrap')
FEAT = ('dmax', 'emax', 'library', 'analog', 'fp_mlp', 'v2_int12w', 'v2_precision', 'v2_parsimony', 'mass_error_ppm', 'n_hit07')

# id: (category, title, weight)
LEVERS = {
    'R1': ('retrieval', 'PubChem selection score PopW: z(fp)+1.0·z(pop) instead of min(popw,0.10)', 1.0),
    'R2': ('retrieval', 'Lift the candidate cap between raw pool and prepared/E0 pool', 1.0),
    'R3': ('retrieval', 'PubChem K2 larger (K1000 with l200 ≈ full window)', 0.8),
    'R4': ('retrieval', 'Extend catalogue coverage (full COCONUT, LOTUS, NPAtlas, ChEBI)', 0.8),
    'R5': ('retrieval', 'One-step biotransformation expansion around catalogue parents', 0.6),
    'R6': ('retrieval', 'Adduct hypotheses: all 10 plus ranked alternatives per query', 0.5),
    'R7': ('retrieval', 'Neutral-mass anchor and mass window per instrument (C1-01)', 0.7),
    'P1': ('precision', 'Signed-ppm calibration per instrument (prior −2.0 ppm timsTOF)', 0.6),
    'P2': ('precision', 'Treat rounded / nominal precursors (QQ) as an interval', 0.6),
    'P3': ('precision', 'Float64 mass arithmetic + deterministic tie-breaking', 0.3),
    'P4': ('precision', 'Resolution-aware window for low-resolution instruments', 0.5),
    'L1': ('library', 'Damp an isomer library hit (same formula) against a masked/absent reference', 1.0),
    'L2': ('library', 'Library coverage: in-silico/external spectrum for truth without a library spectrum', 0.8),
    'L3': ('library', 'Analog search with modified cosine and correct peak assignment', 0.6),
    'L4': ('library', 'Real entropy similarity (ENT_ROWS 32→128) with retrain', 0.5),
    'L5': ('library', 'Instrument-matched library weighting (query vs reference instrument)', 0.5),
    'L6': ('library', 'Treat the precursor peak separately in fragment matching', 0.4),
    'L7': ('library', 'Lift library cap 3 per host key for analog/CSI', 0.5),
    'D1': ('augmentation', 'Same-formula hard negatives in ranker/FPNet training', 1.0),
    'D2': ('augmentation', 'Instrument-domain augmentation (timsTOF/Orbitrap/QTOF/QQ)', 0.6),
    'D3': ('augmentation', 'Adduct augmentation for rare adducts', 0.5),
    'D4': ('augmentation', 'In-silico spectra (ICEBERG/GLACIER) for candidates without reference', 0.8),
    'D5': ('augmentation', 'More class-3 novel simulations (novel-hide) in training', 0.7),
    'D6': ('augmentation', 'Collision-energy augmentation for single acquisitions', 0.4),
    'S1': ('datasets', 'External spectral libraries (MassBank/MoNA/GNPS-ExtLib, allowlisted)', 0.7),
    'S2': ('datasets', 'Taxonomic / NP prior from BIO annotation (calibrated, soft)', 0.4),
    'S3': ('datasets', 'Popularity and priors per metric_key (key audit D1, 4.8% mismatch)', 0.5),
    'S4': ('datasets', 'structure_index + structure embeddings (L4) as feature/cache', 0.5),
    'N1': ('neural', 'FPNet isomer discrimination (position-aware fingerprint bits)', 0.9),
    'N2': ('neural', 'Better/calibrated FPNet for the truth fingerprint', 0.7),
    'N3': ('neural', 'Two-tower L2 / DreaMS embedding as E5 feature (not as leader)', 0.6),
    'N4': ('neural', 'Forward spectrum prediction for top-K (L6) to separate isomers', 0.9),
    'N5': ('neural', 'Atom-pair/torsion fingerprint (F3) for positional isomers', 0.7),
    'K1': ('ranker', 'isomer_pressure feature (number of same-formula candidates)', 0.6),
    'K2': ('ranker', 'Class routing: separate ranker/weights per inferred class', 0.6),
    'K3': ('ranker', 'Damp library dominance when the reference is masked (class 2)', 0.8),
    'K4': ('ranker', 'C104 context ranker with a repaired feature contract (fp_mlp/coconut)', 0.7),
    'K5': ('ranker', 'Tie-breaking on fragment explanation in near-ties', 0.5),
    'K6': ('ranker', 'Mass-error weight in E5 (truth has a smaller error yet loses)', 0.5),
    'K7': ('ranker', 'Rank-1 margin guard (fragile rank 1)', 0.4),
    'I1': ('identity', 'Normalise tautomer/stereo aliases before ranking and dedup', 0.6),
    'I2': ('identity', 'Key-level audit ik14_std vs metric_key on every join', 0.4),
    'F1': ('fusion', 'Lower the L2_tims weight in fusion of ranks 2–25 (R3DEV: fusion +0.000)', 0.3),
    'F2': ('fusion', 'Repair dead channels (neighbor network 0 edges)', 0.2),
    'C1': ('compute', 'Runtime budget (cache/fragment once per SMILES) for larger K', 0.4),
}


# Mapping to the owner's 50-point list (CASMI_50_verbeteringen_geprioriteerd.csv) and DATAMODEL_V1 sections.
LIST50 = {'R1': '8, 19', 'R2': '8, 9', 'R3': '8', 'R4': '7', 'R5': '47', 'R6': '15', 'R7': '10, 11, 14', 'P1': '10, 16', 'P2': '12', 'P3': '10',
          'P4': '11', 'L1': '24, 31', 'L2': '48', 'L3': '24', 'L4': '20', 'L5': '23', 'L6': '21', 'L7': '8', 'D1': '28', 'D2': '23', 'D3': '15',
          'D4': '48', 'D5': '1, 28', 'D6': '22', 'S1': '18', 'S2': '18, 27', 'S3': '6', 'S4': '36, 37', 'N1': '29', 'N2': '29', 'N3': '30', 'N4': '48',
          'N5': '28 (DATAMODEL §2 atompair)', 'K1': 'DATAMODEL §2 isomer_pressure', 'K2': '23, 27', 'K3': '31', 'K4': '5, 31', 'K5': '-', 'K6': '10',
          'K7': '31', 'I1': '6', 'I2': '5, 6', 'F1': '30', 'F2': '5', 'C1': '35, 36'}


def fv(a, k):
    v = ((a or {}).get('features') or {}).get(k)
    return float(v) if isinstance(v, (int, float)) and not (isinstance(v, float) and math.isnan(v)) else None


def signals(r):
    sel = r['selection']; key = sel['key']; an = r.get('anchors') or {}; T = an.get(key) or {}
    e0 = (r.get('stages') or {}).get('E0') or {}; ms = (r.get('stages') or {}).get('Massa') or {}; cnt = r.get('counts') or {}
    rank = e0.get('truth_rank') if cnt.get('reference_in_e0') else None
    comp_key = e0.get('top_key') if e0.get('top_key') != key else None
    if comp_key is None:   # truth is rank 1: nearest challenger = best-ranked other anchor
        others = [(a.get('ranks', {}).get('E0') or 10**9, k) for k, a in an.items() if k != key]
        comp_key = min(others)[1] if others else None
    C = an.get(comp_key) or {}
    gap = None
    if e0.get('top_score') is not None and e0.get('reference_score') is not None:
        gap = float(e0['top_score']) - float(e0['reference_score'])
    margin = e0.get('margin_top2') if rank == 1 else None
    rr = (1.0 / rank) if rank and rank <= 25 else 0.0
    lib_rows = (C.get('library_readback') or {}).get('sample_rows') or []
    s = {
        'case': sel.get('case'), 'gid': sel.get('gid'), 'key': key, 'cls': sel.get('cls'), 'cohort': sel.get('cohort'), 'rank_band': sel.get('rank_band'),
        'taxon': sel.get('taxon'), 'instruments': sel.get('instruments') or [], 'adducts': sel.get('formal_adducts') or [], 'acq': sel.get('acquisitions') or 0,
        'rank': rank, 'rr': rr, 'g': (1.0 - rr) if rank else 1.0, 'gap': gap, 'margin': margin,
        'in_raw': bool(cnt.get('reference_in_raw')), 'in_e0': bool(cnt.get('reference_in_e0')), 'raw_rows': cnt.get('raw_rows'), 'prepared': cnt.get('prepared'),
        'mass_rank': ms.get('truth_rank'), 'comp_key': comp_key, 'same_formula': bool(C) and T.get('formula') == C.get('formula'),
        't_tags': T.get('source_tags') or [], 'c_tags': C.get('source_tags') or [], 'truth_src': (T.get('source_fields') or {}).get('truth_src'),
        'pc_rank': (T.get('source_fields') or {}).get('pc_rank'), 'iso_ok': T.get('isomeric_matches_a_source_label'),
        'undef_stereo': ((r.get('reference') or {}).get('undefined_stereo') or 0), 'variants': len((r.get('reference') or {}).get('variants') or []),
        'rmse_ppm': r.get('rmse_ppm'), 'qq': r.get('qq_nominal_count') or 0, 'formula': T.get('formula') or (r.get('reference') or {}).get('formula'),
        'comp_lib_instruments': sorted({x.get('instrument_type') for x in lib_rows if x.get('instrument_type')}),
        'c104_top': [c[0] for c in ((r.get('C104_decision') or {}).get('top_contributions') or [])[:3]],
        'c104_swapped': (r.get('C104_decision') or {}).get('swapped'),
    }
    for k in FEAT:
        s['t_' + k] = fv(T, k); s['c_' + k] = fv(C, k)
    return s


def d(s, k):
    t, c = s.get('t_' + k), s.get('c_' + k)
    return None if t is None or c is None else t - c


def rules(s):
    """Return {lever: (strength 0..1, case-specific detail)} for the applicable levers."""
    out = {}; rank = s['rank']; cls = s['cls']; inst = ', '.join(s['instruments']) or '?'; add = ', '.join(s['adducts']) or '?'
    lowres = any(any(x in i.lower() for x in LOWRES) for i in s['instruments'])
    # Retrieval: reference not in the ranked pool
    if not s['in_e0']:
        if s['in_raw']:
            out['R2'] = (1.0, f"reference in raw pool ({s['raw_rows']} rows) but not in prepared/E0 ({s['prepared']}): cap/filter drops it")
        else:
            out['R4'] = (0.9 if cls == 'class3' else 0.6, f"reference absent from raw pool ({s['raw_rows']} rows); sources: {s['t_tags'] or 'none'}")
            out['R1'] = (0.8 if s['truth_src'] == 'pubchem' or 'pubchem' in s['t_tags'] else 0.4, f"truth_src={s['truth_src']}; PubChem retention K300 84%→95% with PopW (V5)")
            out['R5'] = (0.6 if cls == 'class3' else 0.3, 'class-3 novel: one-step expansion around a catalogue parent')
            out['C1'] = (0.5, 'a larger pool needs runtime room (fragment once per unique SMILES)')
        if (s['pc_rank'] or 0) > 300:
            out['R3'] = (min(1.0, s['pc_rank'] / 1000), f"PubChem rank of the truth {s['pc_rank']} > K2 300")
    if (s['rmse_ppm'] or 0) > 3 or (s.get('t_mass_error_ppm') or 0) > 5 or s['qq']:   # a real mass deviation, not isobaric crowding
        out['R7'] = (min(1.0, max((s['rmse_ppm'] or 0) / 10, (s.get('t_mass_error_ppm') or 0) / 15) + 0.3),
                     f"rmse {s['rmse_ppm'] and round(s['rmse_ppm'], 2)} ppm, truth error {s.get('t_mass_error_ppm') and round(s['t_mass_error_ppm'], 2)} ppm, QQ {s['qq']}")
    if any(a not in ('[M+H]+', '[M-H]-') for a in s['adducts']) or len(s['adducts']) > 1:
        out['R6'] = (0.5, f'adducts: {add}')
        out['D3'] = (0.5, f'rare adduct in training: {add}')
    # Precision
    dm = d(s, 'mass_error_ppm')
    if dm is not None and dm > 0.5:
        out['P1'] = (min(1.0, dm / 5), f"truth mass error {s['t_mass_error_ppm']:.2f} ppm > competitor {s['c_mass_error_ppm']:.2f}: unsigned ppm masks the direction")
    if dm is not None and dm < -0.5 and rank and rank > 1:
        out['K6'] = (min(1.0, -dm / 5), f"truth better on mass ({s['t_mass_error_ppm']:.2f} vs {s['c_mass_error_ppm']:.2f} ppm) yet rank {rank}")
    if s['qq']:
        out['P2'] = (0.9, f"{s['qq']} nominal/rounded QQ precursor(s)")
    if lowres:
        out['P4'] = (0.7, f'low-resolution instrument: {inst}')
    if s['gap'] is not None and rank and rank > 1 and s['gap'] < 0.1:
        out['K5'] = (1.0 - s['gap'] / 0.1, f"near-tie: E0 gap {s['gap']:.3f}")
        out['P3'] = (0.5, f"near-tie (gap {s['gap']:.3f}): numeric precision/tie order decides")
    # Library / spectral
    tdm, cdm = s.get('t_dmax'), s.get('c_dmax')
    if cdm is not None and tdm is not None and cdm >= 0.7 and cdm - tdm >= 0.2 and rank and rank > 1:
        if s['same_formula']:
            out['L1'] = (min(1.0, cdm - tdm), f"competitor {s['comp_key']} (same formula {s['formula']}) library dmax {cdm:.2f} vs truth {tdm:.2f}")
        if cls == 'class2':
            out['K3'] = (min(1.0, cdm - tdm), f"class 2 (masked reference): library hit {cdm:.2f} of another structure dominates")
    if tdm is not None and tdm == 0 and (s.get('t_library') or 0) == 0:
        out['L2'] = (0.8 if rank != 1 else 0.3, 'truth has no library spectrum match (dmax 0)')
        if cdm and cdm > 0:
            out['D4'] = (min(1.0, cdm + 0.2), f"asymmetry: competitor library dmax {cdm:.2f}, truth none → in-silico spectrum for candidates")
        if cls in ('class1', 'class2'):
            out['S1'] = (0.6, f'{cls}: no library match for the truth; extra allowlisted libraries')
    da = d(s, 'analog')
    if da is not None and da < -0.02:
        out['L3'] = (min(1.0, -da * 5), f"analog {s['t_analog']:.2f} vs competitor {s['c_analog']:.2f}")
    de = d(s, 'emax')
    if de is not None and de < -0.1:
        out['L4'] = (min(1.0, -de), f"entropy emax {s['t_emax']:.2f} vs {s['c_emax']:.2f}")
    if s['comp_lib_instruments'] and not any(i in s['comp_lib_instruments'] for i in s['instruments']) and cdm and cdm > 0.5:
        out['L5'] = (0.6, f"query {inst} vs competitor library {', '.join(s['comp_lib_instruments'][:3])}")
    dp = d(s, 'v2_precision')
    if dp is not None and dp < -0.01:
        out['L6'] = (min(1.0, -dp * 10), f"fragment precision {s['t_v2_precision']:.3f} vs {s['c_v2_precision']:.3f}")
    if cls == 'class1' and tdm is not None and 0 < tdm < 0.9:
        out['L7'] = (0.6, f'class 1 with library dmax {tdm:.2f} < 0.9: more reference rows per key')
    # Augmentation / neural for isomers
    if s['same_formula'] and rank and rank > 1:
        out['D1'] = (1.0, f"competitor {s['comp_key']} is a same-formula isomer ({s['formula']})")
        out['K1'] = (0.8, 'same-formula competition in the window')
        dfp = d(s, 'fp_mlp')
        if dfp is not None and abs(dfp) < 0.03:
            out['N1'] = (1.0 - abs(dfp) / 0.03, f"fp_mlp indistinguishable ({s['t_fp_mlp']:.3f} vs {s['c_fp_mlp']:.3f})")
            out['N5'] = (0.8, 'positional isomer: Morgan-r2 local environments are the same')
        if all((d(s, k) is not None and abs(d(s, k)) < 1e-6) for k in ('v2_int12w', 'v2_precision', 'v2_parsimony')):
            out['N4'] = (1.0, 'fragment features (v2) identical: only forward spectra/intensities separate them')
    dfp = d(s, 'fp_mlp')
    if dfp is not None and dfp < -0.03 and rank and rank > 1:
        out['N2'] = (min(1.0, -dfp * 5), f"FPNet favours competitor ({s['t_fp_mlp']:.3f} vs {s['c_fp_mlp']:.3f})")
    if cls in ('class2', 'class3') and rank and rank > 1:
        out['N3'] = (0.3, f'{cls}: spectrum-structure embedding as an extra feature')
        out['K2'] = (0.3, f'{cls}-specific weights (less library reliance)')
    if cls == 'class3' and rank and rank > 1:
        out['D5'] = (0.7, 'class-3 ranking weak: more novel simulations')
    if not any('tims' in i.lower() or 'timstof' in i.lower() for i in s['instruments']):
        out['D2'] = (0.25, f"query instrument {inst} (hidden test = timsTOF): domain augmentation")
    if s['acq'] == 1:
        out['D6'] = (0.4, 'single acquisition: CE augmentation/robust aggregation')
    if s['taxon'] and s['taxon'] not in ('onduidelijk',) and rank and rank > 1:
        out['S2'] = (0.4, f"catalogue taxon: {s['taxon']}")
    if s['iso_ok'] is False or (s['undef_stereo'] and s['variants'] > 1):
        out['I1'] = (0.8, f"identity: isomeric match {s['iso_ok']}, undefined stereo {s['undef_stereo']}, variants {s['variants']}")
        out['I2'] = (0.5, 'key-level mismatch in the case')
    if s['truth_src'] == 'pubchem' or 'pubchem' in s['t_tags']:
        out['S4'] = (0.4, 'PubChem candidate: structure embedding/fp cache from structure_index')
        out['S3'] = (0.4, 'pop/prior lookup on metric_key instead of ik14_std')
    if rank and 2 <= rank <= 5 and not s['c104_swapped']:
        out['K4'] = (0.7, f"rank {rank}; C104 drivers: {', '.join(s['c104_top']) or '-'}")
    if rank and 2 <= rank <= 25:
        out['F1'] = (0.3, f'rank {rank}: fusion of ranks 2–25')
    if rank == 1 and s['margin'] is not None and s['margin'] < 0.5:
        out['K7'] = (1.0 - s['margin'] / 0.5, f"rank 1 with a small margin {s['margin']:.3f}")
    return out


def case_list(r):
    s = signals(r); app = rules(s)
    base = s['g'] if s['rank'] != 1 else 0.0
    scored = []
    for lid, (cat, title, w) in LEVERS.items():
        if lid in app:
            st, det = app[lid]; scored.append((w * st, lid, det, True))
        else:
            scored.append((w * 0.02, lid, 'generic (no case-specific signal)', False))
    scored.sort(key=lambda x: (-x[0], x[1])); top = scored[:20]
    tot = sum(x[0] for x in top if x[3]) or 1.0
    items = [{'n': i + 1, 'lever': lid, 'category': LEVERS[lid][0], 'title': LEVERS[lid][1], 'detail': det, 'score': round(sc, 4), 'case_specific': spec,
              'attributed_gain': round(base * sc / tot, 5) if spec else 0.0}
             for i, (sc, lid, det, spec) in enumerate(top)]
    return {'case': s['case'], 'gid': s['gid'], 'key': s['key'], 'cls': s['cls'], 'cohort': s['cohort'], 'rank_band': s['rank_band'], 'e0_rank': s['rank'], 'rr': s['rr'],
            'potential_gain': round(base, 4), 'signals': {k: v for k, v in s.items() if k not in ('case', 'gid', 'key')}, 'points': items}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--evidence', type=Path, action='append', required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--workers', type=int, default=8); a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    recs, src = [], {}
    for p in a.evidence:
        d0 = json.load(gzip.open(p) if p.suffix == '.gz' else open(p)); recs += d0['records']; src[p.name] = len(d0['records'])
    with Pool(a.workers) as pool:
        cases = pool.map(case_list, recs, chunksize=16)
    with open(a.out / 'per_case_top20.jsonl', 'w') as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + '\n')
    N = len(cases); agg = defaultdict(lambda: {'top20': 0, 'top3': 0, 'top1': 0, 'gain': 0.0, 'gain_by_cls': Counter(), 'cases_by_cls': Counter()})
    cls_n = Counter(c['cls'] for c in cases)
    for c in cases:
        for p in c['points']:
            if not p['case_specific']:
                continue
            A = agg[p['lever']]; A['top20'] += 1; A['top3'] += p['n'] <= 3; A['top1'] += p['n'] == 1
            A['gain'] += p['attributed_gain']; A['gain_by_cls'][c['cls']] += p['attributed_gain']; A['cases_by_cls'][c['cls']] += 1
    rows = []
    for lid, A in agg.items():
        eq = sum(A['gain_by_cls'][k] / cls_n[k] for k in cls_n) / len(cls_n)
        rows.append({'lever': lid, 'category': LEVERS[lid][0], 'title': LEVERS[lid][1], 'list50': LIST50.get(lid, '-'), 'cases_case_specific': A['top20'], 'top3': A['top3'], 'top1': A['top1'],
                     'potential_dMRR_share': round(A['gain'] / N, 4), 'potential_dMRR_class_equal': round(eq, 4),
                     **{f'gain_{k}': round(A['gain_by_cls'][k] / cls_n[k], 4) for k in sorted(cls_n)}})
    rows.sort(key=lambda x: -x['potential_dMRR_class_equal'])
    for i, r in enumerate(rows, 1):
        r['plan_rank'] = i
    with open(a.out / 'plan_ranked.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    summ = {'cases': N, 'sources': src, 'classes': dict(cls_n), 'rank_bands': dict(Counter(c['rank_band'] for c in cases)),
            'mrr_e0_cases': round(sum(c['rr'] for c in cases) / N, 4), 'mrr_e0_by_class': {k: round(sum(c['rr'] for c in cases if c['cls'] == k) / cls_n[k], 4) for k in sorted(cls_n)},
            'potential_total': round(sum(c['potential_gain'] for c in cases) / N, 4), 'levers': len(LEVERS)}
    (a.out / 'summary.json').write_text(json.dumps({'summary': summ, 'plan': rows}, indent=1, ensure_ascii=False))
    print(json.dumps(summ))


if __name__ == '__main__':
    main()
