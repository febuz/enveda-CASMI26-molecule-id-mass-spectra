"""Spectral matching from the reviewed V27a build, retained byte-for-byte below imports."""
from pathlib import Path
import numpy as np
import polars as pl
from polars_catalogue_inference import digest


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
