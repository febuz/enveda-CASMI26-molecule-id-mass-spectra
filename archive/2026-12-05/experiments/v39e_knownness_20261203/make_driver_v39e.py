#!/usr/bin/env python3
"""Driver patch V39e/V39f (Claude, 03-12; issue #15; pre-registered AUDIT 705fd28 + bc301d7). Applied to the exact V33a driver (sha 86e9fd54).
After BIO5, within each candidate list: score += knownness_w * z(ln(1 + syn)), z over the full list (numpy std, ddof 0), syn from
knownness_syn_ik14.parquet (PubChem filtered synonyms summed per InChIKey14; missing key = 0). With --knownness-lock (V39e) the term is
not applied when the post-BIO5 top-1 has dmax >= 0.7 (the driver's library_lock definition). Flag-gated: without --knownness-syn the
driver is byte-for-byte V33a in behaviour. Usage: python3 make_driver_v39e.py in.py out.py"""
import hashlib, sys
from pathlib import Path
src = Path(sys.argv[1]).read_text(); assert hashlib.sha256(src.encode()).hexdigest().startswith('86e9fd54'), 'embedded V33a driver changed'


def once(s, o, n, what):
    assert s.count(o) == 1, f'{what}: {s.count(o)} matches'
    return s.replace(o, n, 1)


A = "    ap.add_argument('--bio5-m234-dir', type=Path, default=None, help='BIO5 M2/M3/M4 dir (m2_enzyme_orthology + m3_molecule_alphafold)')\n"
src = once(src, A, A +
    "    ap.add_argument('--knownness-syn', type=Path, default=None, help='V39e/V39f: knownness_syn_ik14.parquet (PubChem filtered synonyms per InChIKey14)')\n"
    "    ap.add_argument('--knownness-w', type=float, default=0.0, help='V39e/V39f: weight of z(ln(1+syn)) added after BIO5 (pre-registered 0.20)')\n"
    "    ap.add_argument('--knownness-lock', action='store_true', help='V39e: no knownness term when the post-BIO5 top-1 has dmax >= 0.7')\n", 'args')
B = "    if a.bio5_m234_dir is not None:\n        _m2df = pl.read_parquet(a.bio5_m234_dir / 'm2_enzyme_orthology.parquet')\n"
src = once(src, B,
    "    kn_tab = None; kn_stats = {'applied': 0, 'locked': 0}\n"
    "    if a.knownness_syn is not None and a.knownness_w > 0.0:   # V39e/V39f\n"
    "        kn_tab = pl.read_parquet(a.knownness_syn, columns=['ik14', 'syn'])\n"
    "        log(stage='knownness_loaded', rows=kn_tab.height, w=a.knownness_w, lock=bool(a.knownness_lock))\n" + B, 'load')
C = "                            score = score + _bdelta\n                    else:\n"
src = once(src, C,
    "                            score = score + _bdelta\n"
    "                        if kn_tab is not None:   # V39e/V39f (AUDIT 705fd28, bc301d7): + w * z(ln(1+syn)) over the full list, after BIO5\n"
    "                            _kk = [k if isinstance(k, str) else '' for k in keys]\n"
    "                            _kd = dict(kn_tab.filter(pl.col('ik14').is_in(list(set(_kk)))).select('ik14', 'syn').iter_rows())\n"
    "                            _f = np.log1p(np.asarray([float(_kd.get(k, 0)) for k in _kk], dtype=np.float64))\n"
    "                            _zk = (_f - _f.mean()) / (_f.std() + 1e-9)\n"
    "                            _top = int(np.argsort(-np.asarray(score, dtype=np.float64), kind='stable')[0])\n"
    "                            _locked = bool(a.knownness_lock and dm is not None and float(dm[_top]) >= .7)\n"
    "                            if not _locked:\n"
    "                                score = score + a.knownness_w * _zk\n"
    "                            kn_stats['locked' if _locked else 'applied'] += 1\n"
    "                    else:\n", 'term')
D = "    report = {'status': 'passed', "
src = once(src, D, "    report = {'knownness_w': a.knownness_w, 'knownness_lock': bool(a.knownness_lock), 'knownness_rows': (0 if kn_tab is None else kn_tab.height), 'knownness_applied': kn_stats['applied'], 'knownness_locked': kn_stats['locked'], 'status': 'passed', ", 'audit')
compile(src, 'casmi_final', 'exec'); Path(sys.argv[2]).write_text(src); print('patched', hashlib.sha256(src.encode()).hexdigest()[:8])
