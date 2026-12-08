"""Five-case trace for the step-by-step PDF (Claude, 8 December 2026). Read-only; writes only JSON to stdout.

Generalises Codex's C1-04 trace (experiments/c104_context_ranking_20261208/case_trace.py, issue #148) to any paper case.
* Selection: collect_cases.choose_cases, with one `used` set shared across the classes, on the prepared R3DEV clean
  universe.
* k-numbers: 1-based position of cand_key in the sorted replay pool.
* Mass order: mass_error_ppm ascending, ties by cand_key.
* E0: the stored `baseline`.

Per case it adds:
* the view's acquisitions with neutral mass (numeric_contract) and the theoretical ion m/z of the truth;
* the pipeline median mass and the catalogue window;
* training spectra of the same structure (inchikey14) outside the view;
* candidate rows: SMILES, channels, evidence features, physico-chemistry;
* kingdom bits from the quantized NP library (bit0 plant, bit1 fungi, bit2 bacteria, bit3 animal, bit4 COCONUT,
  bit5 LOTUS, bit6 NPAtlas), looked up by cand_key exactly as add_m1 does;
* RDKit SVG drawings;
* Codex's guarded reranker decision. predict_swaps is copied unchanged from apply_ranking.py and applied with
  panel.lgb.txt (sha256 87e7d0fa...) at threshold 0.5.

Usage (no files written on the host):
  ssh node2 'cd /tmp && PYTHONDONTWRITEBYTECODE=1 python3 -B - CASES...' < (CE_B64 line + this file) > trace.json
"""
import base64, glob, hashlib, json, math, sys, time
from pathlib import Path

import numpy as np
import polars as pl
from rdkit import Chem, rdBase
from rdkit.Chem import rdMolDescriptors
from rdkit.Chem.Draw import rdMolDraw2D

R3 = Path('/mnt/pmem1/casmi26/runs/r3')
PREP = Path('/mnt/pmem1/casmi26/runs/c1_residual_20261201/prepared')
TRAIN = Path('/home/knight2/casmi26/data/train.parquet')
NPLIB = Path('/mnt/pmem1/casmi26/runs/rt/input/casmi26-quantized-np-library/out')
CODEX = Path('/mnt/pmem1/casmi26/runs/c104_context_20261208')
sys.path.insert(0, str(R3 / 'src'))
import numeric_contract as NC  # noqa: E402

T0 = time.monotonic()
SEED = 'casmi26-paper-r3dev-cases-20261208'
WANT = sys.argv[1:] or ['C1-04', 'C1-10', 'C1-01', 'C2-08', 'C3-04']
CE = json.loads(base64.b64decode(CE_B64))  # noqa: F821  (prepended by the launcher)
EVID = {c['case']: c for c in CE['cases']}
LOCK = 0.70
FEATS = ('mass_error_ppm', 'dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax', 'emargin', 'n_ehit05', 'library', 'analog',
         'fp_mlp', 'v2_int12w', 'v2_precision', 'v2_parsimony', 'v2_loss', 'rep_weighted_evidence', 'cut_peak_coverage',
         'cut_intensity_coverage', 'mass', 'logp', 'tpsa', 'hbd', 'hba', 'rings', 'heavy', 'pc_rank', 'pc_pop')
FLAGS = ('expansion', 'parent_key', 'pubchem', 'coconut', 't2', 'analog', 'library')
KBITS = ('plant', 'fungi', 'bacteria', 'animal', 'coconut', 'lotus', 'npatlas')


def log(**k):
    print(json.dumps({'t': round(time.monotonic() - T0, 1), **k}), file=sys.stderr, flush=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fnum(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


# 1. selection (choose_cases) on the prepared universe
uni = (pl.scan_parquet(sorted(PREP.glob('p??_universe.parquet')))
       .filter((pl.col('cohort') == 'R3DEV') & (pl.col('cond') == 'clean'))
       .select('gid', 'key', 'cls', 'mid', 'catv').collect().unique())
used, chosen = set(), {}
for kind in ('class1', 'class2', 'class3'):
    el = uni.filter(pl.col('cls') == kind).to_dicts()
    el.sort(key=lambda r: (hashlib.sha256(f"{SEED}|{r['key']}".encode()).hexdigest(), r['gid']))
    n = 0
    for r in el:
        if r['key'] in used:
            continue
        used.add(r['key']); n += 1
        chosen[f"C{kind[-1]}-{n:02d}"] = r
        if n == 15:
            break
log(stage='selection', universe=uni.height, cases=len(chosen))

# 2. shared lookups
meta = pl.read_parquet(NPLIB / 'meta.parquet', columns=['ik14'])
kmask = np.load(NPLIB / 'kingdom_mask.npy').astype(np.uint8)
npl = np.load(NPLIB / 'np_likeness_q.npy')
KM = dict(zip(meta['ik14'].to_list(), kmask.tolist()))
NPL = dict(zip(meta['ik14'].to_list(), npl.tolist()))
log(stage='nplib', molecules=meta.height)


def kingdom(bits):
    return [n for b, n in enumerate(KBITS) if bits & (1 << b)]


def draw(smiles, w=330, h=230):
    m = Chem.MolFromSmiles(smiles) if smiles else None
    if m is None:
        return None
    d = rdMolDraw2D.MolDraw2DSVG(w, h); o = d.drawOptions(); o.clearBackground = False; o.bondLineWidth = 1.2
    rdMolDraw2D.PrepareAndDrawMolecule(d, m); d.FinishDrawing()
    return d.GetDrawingText().replace("<?xml version='1.0' encoding='iso-8859-1'?>\n", '')


def mol_info(smiles):
    m = Chem.MolFromSmiles(smiles) if smiles else None
    if m is None:
        return {}
    ident = NC.identity(smiles)
    return {'smiles_rdkit': Chem.MolToSmiles(m, isomericSmiles=True), 'formula': rdMolDescriptors.CalcMolFormula(m),
            'exact_mass': rdMolDescriptors.CalcExactMolWt(m), 'metric_key': ident[0] if ident else None,
            'stereo_centres': len(Chem.FindMolChiralCenters(m, includeUnassigned=True)),
            'rings': rdMolDescriptors.CalcNumRings(m), 'heavy_atoms': m.GetNumHeavyAtoms()}


# 3. Codex's reranker: predict_swaps copied from apply_ranking.py (unchanged logic)
def predict_swaps(shortlist, model, threshold):
    PAIR = ('_group', 'cand_key')
    features = model.feature_name()
    scores = model.predict(shortlist.select(features).to_numpy(), num_threads=4)
    scored = shortlist.select(*PAIR, 'baseline_rank', 'dmax').with_columns(pl.Series('score', scores))
    leaders = scored.filter(pl.col('baseline_rank') == 1).select(
        '_group', pl.col('cand_key').alias('previous_top'), pl.col('score').alias('previous_score'), pl.col('dmax').alias('previous_direct'))
    challengers = (scored.sort(['_group', 'score', 'baseline_rank', 'cand_key'], descending=[False, True, False, False])
                   .group_by('_group', maintain_order=True).first()
                   .select('_group', pl.col('cand_key').alias('new_top'), pl.col('baseline_rank').alias('challenger_rank'), pl.col('score').alias('new_score')))
    allrows = (challengers.join(leaders, on='_group', validate='1:1')
               .with_columns((pl.col('new_score') - pl.col('previous_score')).alias('advantage')))
    swaps = allrows.filter((pl.col('new_top') != pl.col('previous_top')) & (pl.col('previous_direct') < LOCK) & (pl.col('advantage') >= threshold))
    return scored, allrows, swaps


import lightgbm as lgb  # noqa: E402
MODEL_PATH = CODEX / 'inference_bundle' / 'panel.lgb.txt'
MODEL = lgb.Booster(model_file=str(MODEL_PATH))
SHORT = pl.read_parquet(CODEX / 'inference_bundle' / 'r3dev_shortlist.parquet')
log(stage='codex_model', sha256=sha(MODEL_PATH)[:16], shortlist_rows=SHORT.height, groups=SHORT['_group'].n_unique())

# 4. batched reads for the wanted cases
SEL = {cid: chosen[cid] for cid in WANT}
GIDS = [v['gid'] for v in SEL.values()]; MIDS = [v['mid'] for v in SEL.values()]
PREPROWS = (pl.scan_parquet(sorted(PREP.glob('p??.parquet'))).filter(pl.col('_group').is_in(GIDS))
            .select('_group', 'cand_key', 'label', 'baseline', 'dmax').collect())
RAWROWS = (pl.scan_parquet(sorted(R3.glob('panels/p*/panels/*.parquet')))
           .filter(pl.col('mid').is_in(MIDS) & (pl.col('cond') == 'clean')).collect())
GROUPROWS = (pl.scan_parquet(sorted(R3.glob('panels/p*/groups_train*.parquet'))).filter(pl.col('mid').is_in(MIDS))
             .select('mid', 'rows').collect())
ROWIDS = {m: sorted({int(x) for r in GROUPROWS.filter(pl.col('mid') == m)['rows'].to_list() for x in r}) for m in MIDS}
TCOLS = ['source_row', 'normalized_smiles', 'inchikey14', 'adduct', 'instrument_type', 'ionization_mode', 'ingest_lib', 'precursor_mz',
         'precursor_error_ppm', 'collision_energy_ev', 'num_peaks', 'ms2_mzs', 'ms2_normalized_intensities']
ALLROWS = sorted({x for r in ROWIDS.values() for x in r})
TROWS = pl.scan_parquet(TRAIN, row_index_name='source_row').filter(pl.col('source_row').is_in(ALLROWS)).select(TCOLS).collect()
TIKS = sorted(set(TROWS['inchikey14'].drop_nulls().to_list()))
LIBROWS = (pl.scan_parquet(TRAIN, row_index_name='source_row').filter(pl.col('inchikey14').is_in(TIKS))
           .select('source_row', 'inchikey14', 'adduct', 'instrument_type', 'ingest_lib', 'precursor_mz').collect())
CF = pl.read_parquet(CODEX / 'model' / 'candidate_features.parquet')
log(stage='batched_reads', prep=PREPROWS.height, raw=RAWROWS.height, train=TROWS.height, same_structure=LIBROWS.height)

# 5. per case
out = {'rdkit': rdBase.rdkitVersion, 'train_sha256': sha(TRAIN), 'numeric_contract_sha256': sha(R3 / 'src' / 'numeric_contract.py'),
       'codex_model_sha256': sha(MODEL_PATH), 'kingdom_bits': list(KBITS), 'cases': {}}
for cid in WANT:
    v = chosen[cid]; ev = EVID[cid]
    prep = PREPROWS.filter(pl.col('_group') == v['gid']).drop('_group').unique('cand_key', keep='first').sort('cand_key')
    kn = {k: i for i, k in enumerate(prep['cand_key'].to_list(), 1)}
    truth = prep.filter(pl.col('label') == 1)['cand_key'].to_list()
    truth = truth[0] if truth else None
    raw = RAWROWS.filter((pl.col('mid') == v['mid']) & (pl.col('cls') == v['cls']))
    raw_dupes = raw.height - raw['cand_key'].n_unique()
    rawk = raw.filter(pl.col('cand_key').is_in(prep['cand_key'].to_list())).sort(['cand_key', 'mass_error_ppm']).unique('cand_key', keep='first')
    by = {r['cand_key']: r for r in rawk.to_dicts()}
    # orders
    e0 = prep.sort(['baseline', 'cand_key'], descending=[True, False])['cand_key'].to_list()
    ms = rawk.sort(['mass_error_ppm', 'cand_key'])['cand_key'].to_list()
    rank_e0 = (e0.index(truth) + 1) if truth else None
    rank_ms = (ms.index(truth) + 1) if truth else None
    st = ev.get('stages') or {}
    check = {'pool': prep.height == ev['replay_pool_candidates'], 'e0_rank': (st.get('e0') or {}).get('truth_rank') == rank_e0 if truth else True,
             'mass_rank': (st.get('mass') or {}).get('truth_rank') == rank_ms if truth else True,
             'truth_k': (st.get('e0') or {}).get('truth', {}).get('candidate') == kn.get(truth) if truth else True,
             'e0_top_k': (st.get('e0') or {}).get('top', {}).get('candidate') == kn[e0[0]] if st.get('e0') else True}
    # acquisitions of the view
    rowids = ROWIDS[v['mid']]
    acq = TROWS.filter(pl.col('source_row').is_in(rowids)).sort('source_row').to_dicts()
    truth_smiles = sorted({a['normalized_smiles'] for a in acq})
    tinfo = mol_info(truth_smiles[0]) if truth_smiles else {}
    acqs = []
    for a in acq:
        nm = None
        try:
            nm = fnum(NC.neutral_mass(float(a['precursor_mz']), a['adduct']))
        except Exception:
            nm = None
        try:
            mult, delta, charge = NC.adduct(a['adduct'])
        except Exception:
            mult, delta, charge = None, None, None
        theo = ((mult * tinfo['exact_mass'] + delta - charge * NC.ELECTRON) / abs(charge)) if (tinfo and mult) else None
        peaks = sorted(zip(a['ms2_mzs'] or [], a['ms2_normalized_intensities'] or []), key=lambda t: -t[1])[:80]
        acqs.append({'source_row': a['source_row'], 'adduct': a['adduct'], 'instrument': a['instrument_type'], 'mode': a['ionization_mode'],
                     'library_source': a['ingest_lib'], 'precursor_mz': a['precursor_mz'], 'stored_precursor_error_ppm': fnum(a['precursor_error_ppm']),
                     'collision_energy_ev': a['collision_energy_ev'], 'num_peaks': a['num_peaks'], 'neutral_mass': nm,
                     'adduct_multiplier': mult, 'adduct_delta': delta, 'charge': charge, 'theoretical_mz': theo,
                     'signed_ppm': (1e6 * (a['precursor_mz'] / theo - 1)) if theo else None,
                     'neutral_err_ppm': (1e6 * (nm / tinfo['exact_mass'] - 1)) if (nm and tinfo) else None,
                     'peaks': [[round(m, 4), round(i, 4)] for m, i in sorted(peaks)]})
    nms = [a['neutral_mass'] for a in acqs if a['neutral_mass'] is not None]
    pm = float(np.median(nms)) if nms else None
    mass = {'neutral_masses': nms, 'pipeline_mass': pm, 'window_da': max(0.003, abs(pm) * 30e-6) if pm else None,
            'pubchem_window_da': max(0.003, abs(pm) * 10e-6) if pm else None, 'truth_exact_mass': tinfo.get('exact_mass'),
            'pipeline_err_ppm': (1e6 * (pm / tinfo['exact_mass'] - 1)) if (pm and tinfo) else None}
    # same-structure training spectra outside the view (what a class-1 library can hold)
    tik = acq[0]['inchikey14'] if acq else None
    lib = LIBROWS.filter((pl.col('inchikey14') == tik) & ~pl.col('source_row').is_in(rowids)).drop('inchikey14') if tik else pl.DataFrame()
    libsum = {'same_structure_spectra_outside_view': lib.height,
              'by_adduct': dict(sorted((str(k), n) for k, n in lib.group_by('adduct').len().iter_rows())) if lib.height else {},
              'by_instrument': dict(sorted((str(k), n) for k, n in lib.group_by('instrument_type').len().iter_rows())) if lib.height else {},
              'by_library': dict(sorted((str(k), n) for k, n in lib.group_by('ingest_lib').len().iter_rows())) if lib.height else {},
              'examples': lib.head(6).to_dicts() if lib.height else []}
    # candidates to describe
    want = {}
    def add(role, key):
        if key is not None:
            want.setdefault(key, []).append(role)
    add('truth', truth)
    for i, k in enumerate(e0[:6], 1):
        add(f'E0 #{i}', k)
    add('mass #1', ms[0] if ms else None)
    inv = {i: k for k, i in kn.items()}
    for s in ('e5', 'e1u'):
        if st.get(s):
            add(f'{s.upper()} #1', inv.get(st[s]['top']['candidate']))
    # Codex reranker on this view
    sl = SHORT.filter(pl.col('_group') == v['gid']); src = 'inference_bundle/r3dev_shortlist.parquet'
    if sl.height == 0:
        sl = CF.filter(pl.col('_group') == v['gid']); src = 'model/candidate_features.parquet'
    codex = {'in_bundle': sl.height > 0, 'source': src}
    if sl.height:
        scored, allrows, swaps = predict_swaps(sl, MODEL, 0.5)
        a = allrows.to_dicts()[0]
        codex.update({'shortlist': [{'k': kn.get(r['cand_key']), 'cand_key': r['cand_key'], 'baseline_rank': r['baseline_rank'], 'dmax': r['dmax'], 'score': r['score']}
                                    for r in scored.sort('baseline_rank').to_dicts()],
                      'leader': a['previous_top'], 'leader_score': a['previous_score'], 'leader_direct': a['previous_direct'],
                      'challenger': a['new_top'], 'challenger_rank': a['challenger_rank'], 'challenger_score': a['new_score'],
                      'advantage': a['advantage'], 'swap': swaps.height > 0})
        new = list(e0)
        if swaps.height:
            s = swaps.to_dicts()[0]; i = new.index(s['new_top']); new[0], new[i] = new[i], new[0]
            add('Codex #1', s['new_top'])
        codex['truth_rank_after'] = (new.index(truth) + 1) if truth else None
    cands = {}
    for k, roles in want.items():
        r = by.get(k, {})
        smi = r.get('cand_smiles')
        bits = int(KM.get(k, 0))
        par = r.get('parent_key')
        cands[k] = {'k': kn.get(k), 'roles': roles, 'cand_key': k, 'cand_smiles': smi, **mol_info(smi),
                    'rank_e0': e0.index(k) + 1, 'rank_mass': (ms.index(k) + 1) if k in ms else None,
                    'baseline': fnum(prep.filter(pl.col('cand_key') == k)['baseline'].item()),
                    'flags': {f: (r.get(f) if not isinstance(r.get(f), float) else fnum(r.get(f))) for f in FLAGS},
                    'parent_smiles': by.get(par, {}).get('cand_smiles') if par else None,
                    'features': {f: fnum(r.get(f)) for f in FEATS},
                    'kingdom_bits': bits, 'kingdom': kingdom(bits), 'np_likeness_q': NPL.get(k), 'svg': draw(smi)}
    if truth is None and truth_smiles:   # absent reference: describe it from the training SMILES
        cands['TRUTH_ABSENT'] = {'k': None, 'roles': ['truth (not in pool)'], 'cand_smiles': truth_smiles[0], **tinfo,
                                 'kingdom_bits': int(KM.get(tinfo.get('metric_key'), 0)), 'kingdom': kingdom(int(KM.get(tinfo.get('metric_key'), 0))),
                                 'svg': draw(truth_smiles[0])}
    # pool composition and kingdom bits of every pool key (the PDF replays add_m1 with _e5 from e5full)
    comp = {'n': prep.height, 'expansion': int(rawk['expansion'].cast(pl.Boolean).sum()), 'pubchem': int(rawk['pubchem'].cast(pl.Boolean).sum()),
            'coconut': int(rawk['coconut'].cast(pl.Boolean).sum()),
            't2': int((rawk['t2'].fill_null('').cast(pl.String) != '').sum()), 'raw_rows': raw.height, 'raw_duplicate_keys': raw_dupes}
    out['cases'][cid] = {'case': cid, 'cls': v['cls'], 'gid': v['gid'], 'mid': v['mid'], 'key': v['key'], 'catv': v['catv'],
                         'truth_key': truth, 'truth_k': kn.get(truth), 'truth_smiles_train': truth_smiles, 'truth_info': tinfo,
                         'pool': prep.height, 'checks': check, 'rank_e0': rank_e0, 'rank_mass': rank_ms,
                         'e0_top15': [{'k': kn[k], 'cand_key': k, 'baseline': fnum(prep.filter(pl.col('cand_key') == k)['baseline'].item()),
                                       'kingdom_bits': int(KM.get(k, 0))} for k in e0[:15]],
                         'acquisitions': acqs, 'mass': mass, 'library': libsum, 'composition': comp,
                         'kingdom_of_pool': {k: int(KM.get(k, 0)) for k in prep['cand_key'].to_list() if KM.get(k, 0)},
                         'codex': codex, 'candidates': cands}
    log(stage='case', case=cid, pool=prep.height, rank_e0=rank_e0, rank_mass=rank_ms, checks=check, codex_swap=codex.get('swap'),
        codex_after=codex.get('truth_rank_after'))
json.dump(out, sys.stdout, default=str)
log(stage='done')
