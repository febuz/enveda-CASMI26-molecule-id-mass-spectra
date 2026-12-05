"""V39w engine-2 step (Claude, 05-12; issue #56/#61; owner 05-12: "Dien de volgende serie submissies in om boven 0,4 te scoren").

Pre-registered in PREREGISTRATION_V39W.md before any engine-2 LB number. After the main driver has written WORK/submission.csv,
molecule_detail.jsonl and submission_audit.json, this script:
  1. reads the CURRENT test parquet (hidden-rerun safe);
  2. per molecule takes the first spectrum's (adduct, instrument, mode) view group, at most 4 views in file order, and the
     own engine-2 single FPNet (single.pt, random init, own official-train data; step 18,000) -> logits averaged over the
     views -> bit probabilities ("Sv", the exact definition of zcode's proof kernel: dev top-1 0.53 vs chance 0.16);
  3. scores each of the main driver's 25 candidates by the contract's prior-corrected log-likelihood (feature 4 of
     runtime_contract.engine2_candidate_features with p_single = p_merged = Sv), fingerprints recomputed via own_structure;
  4. writes the engine-2 order of the same 25 candidates (ties: main rank) and calls fusion_cell.fuse_bundle
     (fixed RRF 1/(3+r_main) + 0.6/(3+r_eng2), rule 7804457). The candidate SET is unchanged; only the order moves.
Abstention (engine-2 list = main list, so fusion leaves the order unchanged): no usable spectrum or no query mass.
fp32, no autocast, CPU. No pandas. Any schema mismatch raises.
Usage: python engine2_single_rerank.py --test TEST --work WORK --models DIR_WITH_single.pt
"""
from __future__ import annotations
import argparse, csv, hashlib, json, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runtime_contract import engine2_candidate_features
from recovered_prepare.common import ADDUCTS, own_instrument, own_energy, own_peaks, own_sha, own_structure

ELECTRON = .000548579909065
MAX_VIEWS = 4


def formula_mass(f):
    import re
    from rdkit import Chem
    parts = re.findall(r'([A-Z][a-z]?)(\d*)', f)
    if ''.join(e+n for e, n in parts) != f:
        return float('nan')
    try:
        return sum(Chem.GetPeriodicTable().GetMostCommonIsotopeMass(e)*int(n or 1) for e, n in parts)
    except RuntimeError:
        return float('nan')


def neutral_mass(mz, adduct):
    """numeric_contract.neutral_mass (parity tested in tests_claude/test_ranker_inference.py)."""
    import re
    p = re.fullmatch(r'\[(\d*)M([^\]]*)\](\d*)([+-])', adduct or '')
    if not p or mz is None or not np.isfinite(mz):
        return float('nan')
    parts = re.findall(r'([+-])(\d*)([A-Z][A-Za-z0-9]*)', p[2])
    if ''.join(s+n+f for s, n, f in parts) != p[2]:
        return float('nan')
    delta = sum((1 if s == '+' else -1)*int(n or 1)*formula_mass(f) for s, n, f in parts)
    n, z = int(p[1] or 1), int(p[3] or 1)*(1 if p[4] == '+' else -1)
    return (float(mz)*abs(z) - delta + z*ELECTRON)/n


def read_queries(test_path):
    import pyarrow.parquet as pq
    names = pq.read_schema(test_path).names
    need = ['molecule_id', 'precursor_mz', 'adduct', 'ionization_mode', 'ms2_mzs', 'ms2_normalized_intensities']
    missing = [c for c in need if c not in names]
    if missing:
        raise ValueError(f'test parquet lacks {missing}')
    inst = 'instrument_type' if 'instrument_type' in names else 'instrument' if 'instrument' in names else None
    cols = need + ([inst] if inst else []) + (['collision_energy_ev'] if 'collision_energy_ev' in names else [])
    t = pq.read_table(test_path, columns=cols).to_pydict(); ad = {a: i for i, a in enumerate(ADDUCTS)}
    per = {}
    for j in range(len(t['molecule_id'])):   # file order
        prec = t['precursor_mz'][j]; prec = float(prec) if prec is not None else float('nan')
        m, v = own_peaks(t['ms2_mzs'][j], t['ms2_normalized_intensities'][j], prec)
        if not len(m):
            continue
        mz = np.zeros(128, np.float32); it = np.zeros(128, np.float32); mz[:len(m)] = m; it[:len(v)] = v
        adduct = t['adduct'][j] or ''
        view = {'mz': mz, 'it': it, 'prec': np.float32(prec), 'ad': ad.get(adduct, ad['<unk>']),
                'ins': own_instrument(t[inst][j]) if inst else 4,
                'ce': np.float32(own_energy(t['collision_energy_ev'][j]) if 'collision_energy_ev' in t else 25.0),
                'mode': np.float32(1.0 if str(t['ionization_mode'][j]).lower() == 'positive' else -1.0), 'adduct': adduct}
        per.setdefault(t['molecule_id'][j], []).append(view)
    out = {}
    for mid, views in per.items():
        v0 = views[0]
        group = [v for v in views if v['adduct'] == v0['adduct'] and v['ins'] == v0['ins'] and v['mode'] == v0['mode']][:MAX_VIEWS]
        out[mid] = {'views': group, 'mass': neutral_mass(float(v0['prec']), v0['adduct']), 'other_views': len(views) - len(group)}
    return out


def main(argv=None):
    import torch
    from vendor.fpmodel import FPNet
    ap = argparse.ArgumentParser()
    for k in ('test', 'work', 'models'):
        ap.add_argument('--'+k, required=True)
    a = ap.parse_args(argv); t0 = time.monotonic(); work = Path(a.work); models = Path(a.models)
    torch.set_num_threads(4)
    mask = np.load(models/'fp_bits.npy', allow_pickle=False); prior = np.load(models/'bit_prior.npy', allow_pickle=False).astype(np.float64)
    ck = torch.load(models/'single.pt', map_location='cpu', weights_only=True); arch = ck['architecture']
    if (ck.get('schema_version') != 1 or ck.get('phase') != 'single' or ck.get('fp_bits_sha256') != own_sha(models/'fp_bits.npy')
            or arch['nbits'] != len(mask) or prior.shape != (len(mask),)):
        raise ValueError('single.pt / fp_bits / bit_prior do not belong together')
    model = FPNet(arch['nbits'], d=arch['d'], layers=arch['layers'], heads=arch['heads'])
    model.load_state_dict(ck['state_dict'], strict=True); model.eval()
    detail = [json.loads(l) for l in (work/'molecule_detail.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    queries = read_queries(a.test)
    stats = {'molecules': len(detail), 'reranked': 0, 'abstain_no_spectrum': 0, 'abstain_no_query_mass': 0,
             'candidates_unparsed': 0, 'key_mismatch_vs_main': 0, 'other_views_not_used': 0, 'engine2_top1_differs': 0}
    rows = []
    for d in detail:
        mid, main = d['molecule_id'], list(d['smiles'])
        q = queries.get(mid)
        if q is None:
            stats['abstain_no_spectrum'] += 1; rows.append((mid, main)); continue
        if not np.isfinite(q['mass']) or q['mass'] <= 0:
            stats['abstain_no_query_mass'] += 1; rows.append((mid, main)); continue
        stats['other_views_not_used'] += q['other_views']
        V = q['views']
        args = [torch.as_tensor(np.stack([v['mz'] for v in V])), torch.as_tensor(np.stack([v['it'] for v in V]))]
        args.append(args[1] <= 0)
        args += [torch.as_tensor(np.asarray([v[k] for v in V], dt)) for k, dt in (('prec', np.float32), ('ad', np.int64), ('ins', np.int64), ('ce', np.float32), ('mode', np.float32))]
        with torch.inference_mode():
            logits = model(*args).float().numpy().astype(np.float64)
        if not np.isfinite(logits).all():
            raise FloatingPointError(f'{mid}: non-finite engine-2 logits')
        p = 1/(1+np.exp(-logits.mean(axis=0)))
        cand = []
        for rank, (smi, key) in enumerate(zip(d['smiles'], d['keys'])):
            made = own_structure(smi)
            if made is None:
                stats['candidates_unparsed'] += 1; continue
            stats['key_mismatch_vs_main'] += int(made[0] != key)
            cand.append((rank, smi, np.unpackbits(made[3])[mask].astype(np.float64), made[2]))
        if not cand:
            rows.append((mid, main)); continue
        llr = engine2_candidate_features(p, p, np.stack([c[2] for c in cand]), np.asarray([c[3] for c in cand]), q['mass'], prior)[:, 4]
        order = sorted(range(len(cand)), key=lambda j: (-float(llr[j]), cand[j][0]))
        eng = [cand[j][1] for j in order] + [s for s in main if s not in {c[1] for c in cand}]   # unparsed keep their main slots at the end
        stats['engine2_top1_differs'] += int(eng[0] != main[0]); stats['reranked'] += 1
        rows.append((mid, eng))
    eng_csv = work/'engine2_single.csv'
    with eng_csv.open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(['molecule_id', 'smiles'])
        for mid, smiles in rows:
            w.writerow([mid, ';'.join(smiles)])
    audit = {**stats, 'seconds': round(time.monotonic()-t0, 1), 'definition': 'Sv: mean logits over <=4 views of the first view group; score = contract feature 4 (prior-corrected LLR) with p_single=p_merged',
             'single_step': int(ck['optimizer_step']), 'hashes': {'single.pt': own_sha(models/'single.pt'), 'fp_bits.npy': own_sha(models/'fp_bits.npy'),
             'bit_prior.npy': own_sha(models/'bit_prior.npy'), 'engine2_single_rerank.py': own_sha(Path(__file__)),
             'runtime_contract.py': own_sha(HERE/'runtime_contract.py'), 'vendor/fpmodel.py': own_sha(HERE/'vendor/fpmodel.py'),
             'engine2_single.csv': own_sha(eng_csv)}}
    print(json.dumps({'stage': 'engine2_single', **{k: v for k, v in audit.items() if k != 'hashes'}}), flush=True)
    sys.path.insert(0, str(HERE/'fusion'))
    import fusion_cell
    fusion = fusion_cell.fuse_bundle(work, eng_csv, audit)
    assert fusion['short_lists'] == 0 and fusion['molecules'] == len(detail)
    return audit, fusion


if __name__ == '__main__':
    main()
