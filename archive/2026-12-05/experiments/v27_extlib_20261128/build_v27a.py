#!/usr/bin/env python3
"""V27a = the scored V26a (0.377, nb 97fbd740) plus an external-library rank-1 overlay in our own code (Claude, 28-11).

Owner rule 28-11 (AUDIT 70885da): well-described datasets with non-commercial licences are trusted; undescribed ones are not.
Libraries (both pass V1-V3; host thread 748270 also allows GNPS, MassBank, MoNA and GNPS-NIST14-MATCHES):
  - samartalwar/casmi-2026-spectral-library-massbankharmonized: MassBank-data, licence per record, ND records removed.
    Only MS2 rows with an approved record licence and an LC/ESI/APCI/APPI instrument are kept (positive allowlist).
  - taeyangg4/casmi26-extlib-gnps-full: GNPS accession per row, BUILD.json + SHA256SUMS. Fail closed: files must match the pinned
    SHA256SUMS; only MULTIPLEX-SYNTHESIS, gnps2: and massbank: source libraries are admitted, GNPS-NIST14-MATCHES excluded.
Overlay (public delta +0.006 at TAU 0.80 in the public chain; mechanism re-implemented here, no public code):
  per molecule, external spectra whose STRUCTURE mass is within --extlib-ppm of the molecule's neutral mass (so every adduct
  counts), same polarity, matched-peak cosine on sqrt intensities (top 128 peaks, peaks at or above precursor - 0.5 removed,
  tolerance --extlib-mz-tol). If the best cosine >= --extlib-tau with >= --extlib-minpeaks matched peaks, and our current
  rank 1 has no train-library score at least as high (dmax), that structure moves to rank 1 (or is inserted there; the list
  is cut back to 25). Nothing else changes. With --extlib-tau unset the driver is byte-identical in behaviour to V26a.
Window (pre-registered in AUDIT before the run): V27a - V26a in [-0.004, +0.012].
Usage: python3 build_v27a.py [--push]"""
from __future__ import annotations
import ast, copy, hashlib, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_DIR = ROOT/'experiments/s1_bayesian_scoring_20261127/kaggle/casmi26-v26a-v25c-csi-logodds-blend'
OUT_DIR = ROOT/'experiments/v27_extlib_20261128/kaggle/casmi26-v27a-v26a-extlib-overlay'
SLUG = 'casmi26-v27a-v26a-extlib-overlay'
CAND = 'V27a-V26a-CSIBayesLogOdds50-ExtLibOverlay-MassBank-GNPS'
MB = 'samartalwar/casmi-2026-spectral-library-massbankharmonized'; GN = 'taeyangg4/casmi26-extlib-gnps-full'
POLICY_DIR = ROOT/'experiments/final_notebook'

CLI_OLD = "ap.add_argument('--csi-logodds-blend', type=float, default=0.0,"
CLI_NEW = ("ap.add_argument('--extlib-massbank', type=Path); ap.add_argument('--extlib-gnps', type=Path); "
           "ap.add_argument('--extlib-tau', type=float); ap.add_argument('--extlib-ppm', type=float, default=10.); "
           "ap.add_argument('--extlib-mz-tol', type=float, default=.01); ap.add_argument('--extlib-minpeaks', type=int, default=4); "
           "ap.add_argument('--csi-logodds-blend', type=float, default=0.0,")
LOAD_ANCHOR = "    LT, ref_smiles, ref_pol, em, ev, eo = load_library(a.library); ctx = LibraryContext(LT, ref_smiles, ref_pol, em, ev, eo, identity)\n"
LOAD_ADD = '''    EXT = None; ext_stats = {'fired': 0, 'moved': 0, 'inserted': 0, 'already_rank1': 0, 'protected': 0, 'no_key': 0}
    if a.extlib_tau is not None:   # V27a (28-11): external-library rank-1 overlay; own code, trusted libraries only
        EXT = load_extlib(a.extlib_massbank, a.extlib_gnps); ext_stats['loaded'] = EXT['n']; ext_stats['sources'] = EXT['sources']
        log(stage='extlib_loaded', n=EXT['n'], sources=EXT['sources'], tau=a.extlib_tau, ppm=a.extlib_ppm)
'''
WRITE_OLD = ("            for i in idx:\n"
             "                out.append(records[i]['output_smiles']); keys.append(official_key(records[i]['output_smiles']))\n"
             "            w.writerow({'molecule_id': mid, 'smiles': ';'.join(out)}); written += 1\n")
WRITE_NEW = ("            for i in idx:\n"
             "                out.append(records[i]['output_smiles']); keys.append(official_key(records[i]['output_smiles']))\n"
             "            if EXT is not None and out:   # V27a overlay: a strong external-library identity takes rank 1\n"
             "                hit = extlib_best(EXT, m['mass'], spectra, a.extlib_ppm, a.extlib_mz_tol, a.extlib_minpeaks)\n"
             "                if hit is not None and hit[0] >= a.extlib_tau:\n"
             "                    ext_stats['fired'] += 1; hk = official_key(hit[1])\n"
             "                    if hk is None:\n"
             "                        ext_stats['no_key'] += 1\n"
             "                    elif keys[0] == hk:\n"
             "                        ext_stats['already_rank1'] += 1\n"
             "                    elif dm is not None and first is not None and float(dm[first]) >= hit[0]:\n"
             "                        ext_stats['protected'] += 1\n"
             "                    elif hk in keys:\n"
             "                        p_ = keys.index(hk); out.insert(0, out.pop(p_)); keys.insert(0, keys.pop(p_)); ext_stats['moved'] += 1\n"
             "                    else:\n"
             "                        out.insert(0, hit[1]); keys.insert(0, hk); out = out[:25]; keys = keys[:25]; ext_stats['inserted'] += 1\n"
             "            w.writerow({'molecule_id': mid, 'smiles': ';'.join(out)}); written += 1\n")
AUDIT_OLD = "'csi_logodds_blend': float(a.csi_logodds_blend),"
AUDIT_NEW = "'csi_logodds_blend': float(a.csi_logodds_blend), 'extlib': ext_stats if EXT is not None else None,"
FUNCS = '''

MB_LICENCES = ('CC0', 'CC BY', 'CC BY-SA', 'CC BY-NC', 'CC BY-NC-SA', 'dl-de/by-2-0')   # V27a: approved MassBank record licences (ND records are absent upstream)
GN_SUMS = {'ext_meta.parquet': '617e14729dfb7eeca9ea4c4f27d4d7616b280d218ea281ba139ec09bbeb04de6', 'ext_mz.npy': 'ff0e5fd070320793721b3c2457e9f4e76ad42115f5d53730195021671b7be481',
           'ext_in.npy': 'a47fe1d8f270d73eae9ca2d3e59eb618d55a8c1a3801ea1b7abd797c2caa61eb'}   # V27a: pinned to the reviewed dataset version


def _ext_peaks(mz, it, prec, top=128):
    """Top-`top` peaks below precursor - 0.5, sqrt intensities, L2-normalised (V27a)."""
    mz = np.asarray(mz, np.float64); it = np.asarray(it, np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz < float(prec) - .5)
    mz, it = mz[ok], it[ok]
    if mz.size > top:
        k = np.argsort(-it)[:top]; mz, it = mz[k], it[k]
    if not mz.size:
        return mz.astype(np.float32), it.astype(np.float32)
    w = np.sqrt(it/it.max()); w = w/np.linalg.norm(w); o = np.argsort(mz)
    return mz[o].astype(np.float32), w[o].astype(np.float32)


def load_extlib(mb_dir, gn_dir):
    """V27a: trusted external libraries -> structure-mass-sorted arrays. GNPS-NIST14-MATCHES rows and EI/GC rows are dropped."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog('rdApp.*')
    rows = []; src = {}
    if mb_dir is not None:
        f = next(Path(mb_dir).rglob('spectra.parquet'))
        d = pl.read_parquet(f, columns=['smiles', 'exact_mass', 'precursor_mz', 'ion_mode', 'ms_type', 'instrument_type', 'license', 'mzs', 'intensities'])
        n0 = d.height
        d = d.filter((pl.col('ms_type') == 'MS2') & pl.col('smiles').is_not_null() & pl.col('exact_mass').is_not_null() & pl.col('precursor_mz').is_not_null()
                     & pl.col('license').is_in(list(MB_LICENCES))
                     & pl.col('instrument_type').fill_null('').str.contains(r'^(LC-)?(ESI|APCI|APPI)') & ~pl.col('instrument_type').fill_null('').str.contains('GC'))
        src['massbank_rows_total'] = n0; src['massbank_sha256'] = digest(f)
        for r in d.iter_rows(named=True):
            mz, w = _ext_peaks(r['mzs'] or [], r['intensities'] or [], r['precursor_mz'])
            if mz.size:
                rows.append((float(r['exact_mass']), (r['ion_mode'] or '').lower().startswith('pos'), r['smiles'], mz, w))
        src['massbank'] = d.height
    if gn_dir is not None:
        f = next(Path(gn_dir).rglob('ext_meta.parquet'))
        sums = dict(reversed(l.split()) for l in (f.parent/'SHA256SUMS').read_text().splitlines() if l.strip())
        for fn in ('ext_meta.parquet', 'ext_mz.npy', 'ext_in.npy'):   # fail closed: the files must match the dataset's own SHA256SUMS
            assert digest(f.parent/fn) == sums[fn] == GN_SUMS[fn], 'GNPS-extlib checksum mismatch: ' + fn
        g = pl.read_parquet(f); lib = g['source_library'].fill_null('')
        allowed = (lib.str.starts_with('MULTIPLEX-SYNTHESIS-LIBRARY-ALL') | lib.str.starts_with('gnps2:') | lib.str.starts_with('massbank:')) & ~lib.str.contains('NIST')
        keep = allowed.to_numpy() & g['normalized_smiles'].is_not_null().to_numpy()
        src['gnps_rows_total'] = g.height; src['gnps_excluded_by_source_allowlist'] = int((~allowed).sum())
        gm = np.load(f.parent/'ext_mz.npy', mmap_mode='r'); gi = np.load(f.parent/'ext_in.npy', mmap_mode='r'); mass_of = {}
        for j in np.flatnonzero(keep):
            s = g['normalized_smiles'][int(j)]
            if s not in mass_of:
                mol = Chem.MolFromSmiles(s); mass_of[s] = float(ExactMolWt(mol)) if mol is not None else None
            if mass_of[s] is None:
                continue
            mz, it = np.asarray(gm[j], np.float64), np.asarray(gi[j], np.float64)   # sqrt(intensity/max), zero padded
            mz, w = _ext_peaks(mz, it**2, g['precursor_mz'][int(j)])
            if mz.size:
                rows.append((mass_of[s], (g['ionization_mode'][int(j)] or '').lower().startswith('pos'), s, mz, w))
        src['gnps'] = int(keep.sum())
    rows.sort(key=lambda r: r[0])
    return {'n': len(rows), 'sources': src, 'mass': np.asarray([r[0] for r in rows], np.float64), 'pos': np.asarray([r[1] for r in rows], bool),
            'smiles': [r[2] for r in rows], 'mz': [r[3] for r in rows], 'w': [r[4] for r in rows]}


def _mcos(qm, qw, em, ew, tol):
    """Greedy matched-peak cosine (both sides L2-normalised); returns (score, matched peaks)."""
    if not qm.size or not em.size:
        return 0., 0
    d = np.abs(qm[:, None] - em[None, :]) <= tol
    ii, jj = np.nonzero(d)
    if not ii.size:
        return 0., 0
    p = qw[ii]*ew[jj]; o = np.argsort(-p); ui = set(); uj = set(); s = 0.; n = 0
    for k in o:
        i, j = int(ii[k]), int(jj[k])
        if i in ui or j in uj:
            continue
        ui.add(i); uj.add(j); s += float(p[k]); n += 1
    return s, n


def extlib_best(EXT, mass, spectra, ppm, tol, minpeaks):
    """Best (cosine, smiles) over the molecule's spectra and the external spectra of structures at the molecule's mass."""
    t = max(.003, abs(mass)*ppm*1e-6); lo, hi = int(np.searchsorted(EXT['mass'], mass-t)), int(np.searchsorted(EXT['mass'], mass+t, side='right'))
    if hi <= lo:
        return None
    best = None
    for s in spectra:
        pos = str(s.get('ionization_mode', '')).lower().startswith('pos')
        qm, qw = _ext_peaks(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz'])
        for j in range(lo, hi):
            if bool(EXT['pos'][j]) != pos:
                continue
            c, n = _mcos(qm, qw, EXT['mz'][j], EXT['w'][j], tol)
            if n >= minpeaks and (best is None or c > best[0]):
                best = (c, EXT['smiles'][j])
    return best
'''
ARGS_OLD = "'--fpnet',str(FPNET_V6),'--fpnet-use-tf-mlp-mean','--csi-logodds-blend','0.5',"
ARGS_NEW = ("'--fpnet',str(FPNET_V6),'--fpnet-use-tf-mlp-mean','--csi-logodds-blend','0.5',"
            "'--extlib-massbank',str(EXTLIB_MB),'--extlib-gnps',str(EXTLIB_GN),'--extlib-tau','0.80',")


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


def reg_span(src):
    t = ast.parse(src); m = [n for n in t.body if isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == 'source_registry' for x in n.targets)]
    assert len(m) == 1; return m[0].lineno-1, m[0].end_lineno


def main():
    raw = (BASE_DIR/'notebook.ipynb').read_bytes(); assert hashlib.sha256(raw).hexdigest().startswith('97fbd740'), 'V26a source changed'
    base = json.loads(raw); nb = copy.deepcopy(base); meta = json.loads((BASE_DIR/'kernel-metadata.json').read_text())
    assert 'FULL_LIMIT_COMMIT=0' in ''.join(nb['cells'][2]['source']).replace(' ', '')
    c1 = ''.join(nb['cells'][1]['source'])
    m = re.search(r"\(PROJECT/'casmi_final\.py'\)\.write_text\(('(?:\\.|[^'])*')\)", c1); drv = ast.literal_eval(m.group(1)); old_sha = hashlib.sha256(drv.encode()).hexdigest()
    drv = once(drv, CLI_OLD, CLI_NEW, 'cli'); drv = once(drv, LOAD_ANCHOR, LOAD_ANCHOR + LOAD_ADD, 'load'); drv = once(drv, WRITE_OLD, WRITE_NEW, 'write')
    drv = once(drv, AUDIT_OLD, AUDIT_NEW, 'audit'); drv = once(drv, "\n\ndef t2_products(", FUNCS + "\n\ndef t2_products(", 'funcs')
    compile(drv, 'casmi_final_v27a.py', 'exec'); new_sha = hashlib.sha256(drv.encode()).hexdigest()
    nb['cells'][1]['source'] = (c1[:m.start(1)] + repr(drv) + c1[m.end(1):]).splitlines(True)
    c3 = ''.join(nb['cells'][3]['source'])
    c3 = once(c3, "FPNET_V6=", "EXTLIB_MB=next(p.parent for p in INPUT.rglob('spectra.parquet') if 'massbankharmonized' in str(p))\n"
              "EXTLIB_GN=next(p.parent for p in INPUT.rglob('ext_meta.parquet') if 'extlib-gnps' in str(p))\nFPNET_V6=", 'mounts')
    c3 = once(c3, "    foreign=sorted({str(p) for p in INPUT.glob('*/*') if p.is_dir() and p.parent.name in ('datasets','notebooks','models') and p.name!='develuse'})\n",
              f"    TRUSTED_EXT={{'{MB}','{GN}'}}   # owner rule 28-11 (AUDIT 70885da): exactly these well-described external datasets\n"
              "    foreign=sorted({str(p) for p in INPUT.glob('*/*') if p.is_dir() and p.parent.name in ('notebooks','models') and p.name!='develuse'})\n"
              "    foreign+=sorted(f'{p.parent.name}/{p.name}' for p in INPUT.glob('datasets/*/*') if p.is_dir() and p.parent.name!='develuse' and f'{p.parent.name}/{p.name}' not in TRUSTED_EXT)\n",
              'zero-trust allowlist')
    c3 = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", c3, count=1); nb['cells'][3]['source'] = c3.splitlines(True)
    c2 = re.sub(r"'candidate':'[^']*'", f"'candidate':'{CAND}'", ''.join(nb['cells'][2]['source']), count=1); nb['cells'][2]['source'] = c2.splitlines(True)
    c5 = once(''.join(nb['cells'][5]['source']), ARGS_OLD, ARGS_NEW, 'args'); c5 = once(c5, old_sha, new_sha, 'manifest sha'); nb['cells'][5]['source'] = c5.splitlines(True)
    # registry: V26a's embedded registry plus the two trusted libraries and their primary sources
    c4 = ''.join(nb['cells'][4]['source']); a0, a1 = reg_span(c4); ns = {}; exec(compile(''.join(c4.splitlines(True)[a0:a1]), 'reg', 'exec'), {}, ns); reg = ns['source_registry']
    reg['source:massbank'] = {'dependencies': [], 'evidence': 'MassBank-data public GitHub release (MassBank consortium), licence per record (CC0/CC BY/CC BY-SA/CC BY-NC/CC BY-NC-SA/dl-de); no NIST content; host thread 748270 allows MassBank releases', 'nist_status': 'excluded_by_documented_lineage'}
    reg['source:gnps'] = {'dependencies': [], 'evidence': 'GNPS public spectral libraries (gnps-external.ucsd.edu), CC0 for deposited spectra; host thread 748270 allows GNPS releases incl. GNPS-NIST14-MATCHES; V27a still drops NIST14-MATCHES rows', 'nist_status': 'excluded_by_documented_lineage'}
    reg[MB] = {'dependencies': ['source:massbank'], 'evidence': 'Harmonized MassBank compilation; documented build (MassBank-data clone, parse, RDKit canonicalisation, ND records removed), per-record licence column; owner rule 28-11 (AUDIT 70885da) trusts well-described non-commercial datasets; V27a keeps MS2 LC rows only', 'nist_status': 'excluded_by_documented_lineage'}
    reg[GN] = {'dependencies': ['source:gnps', 'source:massbank'], 'evidence': 'GNPS-extlib rebuild with GNPS accession per row, BUILD.json and SHA256SUMS; 194,652 rows MULTIPLEX-SYNTHESIS (CC0); 117 GNPS-NIST14-MATCHES rows dropped at runtime by V27a; owner rule 28-11 (AUDIT 70885da)', 'nist_status': 'excluded_by_documented_lineage'}
    lines = c4.splitlines(True); lines[a0:a1] = ['source_registry = ' + repr(reg) + '\n']; c4 = ''.join(lines)
    vs = re.search(r"sp\.validate_sources\(\[", c4); assert vs, 'validate_sources call'
    c4 = c4[:vs.end()] + f"'{MB}', '{GN}', " + c4[vs.end():]; nb['cells'][4]['source'] = c4.splitlines(True)
    nb['cells'][0]['source'] = [f'# CASMI26 {CAND}\n', '\n',
        'V26a (public 0.377, nb 97fbd740) plus one change: an external-library rank-1 overlay (own code) on two trusted, '
        'well-described libraries (MassBank-harmonized; GNPS-extlib without NIST14-MATCHES rows). Cross-adduct by structure mass, '
        'matched-peak cosine >= 0.80, rank 1 replaced only when our rank 1 has no train-library score at least as high. '
        'Pre-registered window V27a - V26a in [-0.004, +0.012].\n']
    for i, c in enumerate(nb['cells']):
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), f'cell{i}', 'exec')
    meta.update(id=f'develuse/{SLUG}', title='CASMI26 V27a V26a ExtLib Overlay', is_private=True, enable_gpu=False, enable_internet=False)
    meta['dataset_sources'] = list(dict.fromkeys([*meta.get('dataset_sources', []), MB, GN]))
    OUT_DIR.mkdir(parents=True, exist_ok=True); p = OUT_DIR/'notebook.ipynb'
    p.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + '\n', encoding='utf-8'); (OUT_DIR/'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
    (OUT_DIR/'source_registry.json').write_text(json.dumps(reg, indent=2, sort_keys=True) + '\n')
    refs = list(meta['dataset_sources']) + list(meta.get('kernel_sources', [])) + [f'competition:{s}' for s in meta.get('competition_sources', [])]
    sys.path.insert(0, str(POLICY_DIR)); import source_policy as sp, submission_policy_snapshot as sps
    pol = sp.validate_sources(refs, reg); st = pol.get('status') or pol.get('source_policy'); assert st == 'passed', pol
    snap = sps.validate_snapshot_policy(p, refs, reg, pol)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    man = {'candidate': CAND, 'kernel_slug': SLUG, 'notebook_sha256': sha, 'generated_notebook_sha256': sha, 'driver_sha256': new_sha, 'base_driver_sha256': old_sha,
           'base': 'V26a nb 97fbd740 (public 0.377, ref 59019327; scored run nb 30b3fadb differs in audit fields only)', 'added_sources': [MB, GN],
           'registry_path': str((OUT_DIR/'source_registry.json').relative_to(ROOT)), 'registry_sha256': hashlib.sha256((OUT_DIR/'source_registry.json').read_bytes()).hexdigest(),
           'source_policy': st, 'snapshot_guard': snap, 'builder': 'claude', 'owner_rule': 'AUDIT 70885da (28-11)'}
    (OUT_DIR/'build_manifest.json').write_text(json.dumps(man, indent=2) + '\n'); print(json.dumps({k: man[k] for k in ('notebook_sha256', 'driver_sha256', 'source_policy', 'snapshot_guard')}, indent=1))
    if '--push' in sys.argv:
        tok = Path.home()/'.kaggle/access_token'
        if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
            os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
        from kaggle.api.kaggle_api_extended import KaggleApi
        a = KaggleApi(); a.authenticate(); r = a.kernels_push(str(OUT_DIR)); print('PUSHED', getattr(r, 'ref', None), getattr(r, 'version_number', None), getattr(r, 'error', None))


if __name__ == '__main__':
    main()
