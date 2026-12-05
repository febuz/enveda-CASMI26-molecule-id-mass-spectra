#!/usr/bin/env python3
"""Derive the V28b driver from the exact driver embedded in V26e (Claude, 28-11; sprint A2).
Single change: X7 H1 branch gets an optional CAS9 fusion z(v7)+1.0 z(CAS9) on the top-N of the H1 score (flag off = identical to V26e).
Usage: python3 make_driver_v26g.py <embedded_v26e_driver.py> <out.py>"""
import hashlib, sys
src, dst = sys.argv[1], sys.argv[2]; s = open(src).read()
assert hashlib.sha256(s.encode()).hexdigest().startswith('a0436cf7'), 'embedded V26e driver changed'
def once(o, n, what):
    global s
    assert s.count(o) == 1, f'{what}: {s.count(o)}'; s = s.replace(o, n, 1)
FUN = '''


def cas9_init(asset_dir):
    """V28b (Claude 01-12): CAS9 30M ep8 (sha 7687da0f) for the X7 PubChem channel; asset hash-checked against its manifest;
    CUDA autocast if a GPU is visible, else CPU fp32 with the MHA fast path off (cas9_overlay sets it; K1 Pearson 0.99999 vs the training path)."""
    import sys as _sys, torch
    man = json.loads((asset_dir/'cas9_asset_manifest.json').read_text())
    for name, item in man['files'].items():
        assert hashlib.sha256((asset_dir/name).read_bytes()).hexdigest() == item['sha256'], 'CAS9 asset hash mismatch: ' + name
    _sys.path.insert(0, str(asset_dir)); import cas9_overlay as C9
    assert not torch.backends.mha.get_fastpath_enabled(), 'MHA fast path must be off for CAS9'
    dev = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    if dev.type == 'cpu':
        torch.set_num_threads(max(1, min(4, __import__('os').cpu_count() or 1)))
    return {'C': C9, 'model': C9.load(asset_dir/'cas9.pt', dev), 'dev': dev}


def cas9_rescore(M9, smiles, s_fp, h1, pop, popw, spectra, n_top):
    """X7 with CAS9 (V28b, A:5419 design): among the top n_top rows of the H1 score, z(v7 fp) + 1.0 z(CAS9), then z(fused) + popw*pop.
    Rows outside the top n_top get -inf. Raises on failure; the caller falls back to H1."""
    idx = np.argsort(-h1)[:n_top]
    sp = [dict(s, collision_energy_ev=s.get('ce')) for s in spectra]
    c = M9['C'].scores(M9['model'], sp, [smiles[i] for i in idx], M9['dev']); ok = np.isfinite(c)
    if ok.sum() < 2:
        raise ValueError('too few CAS9-scored candidates')
    z = lambda v: (v-v.mean())/(v.std()+1e-9)
    fused = z(s_fp[idx][ok]) + 1.0*z(c[ok])
    out = np.full(len(h1), -np.inf); out[idx[ok]] = z(fused) + popw*pop[idx[ok]]
    return out


def main():'''
once('\n\ndef main():', FUN, 'insert functions before main')
once("    ap.add_argument('--pubchem-k2', type=int, default=0)\n",
     "    ap.add_argument('--pubchem-k2', type=int, default=0)\n"
     "    ap.add_argument('--pubchem-cas9', type=Path, default=None, help='V28b (01-12): CAS9 fusion z(v7)+z(CAS9) on the top-N of the H1 PubChem score (CAS9 asset dir)')\n"
     "    ap.add_argument('--pubchem-cas9-n', type=int, default=2000)\n", 'args')
once("    def pc_window(mass):", "    M9 = cas9_init(a.pubchem_cas9) if a.pubchem_cas9 is not None else None; C9STAT = {'ok': 0, 'fail': 0, 'err': ''}   # V28b\n    def pc_window(mass):", 'init')
once("                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2\n",
     "                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2\n"
     "                        if M9 is not None:   # V28b: CAS9 fusion on the top-N of the H1 score; per-molecule fallback to H1 on any failure\n"
     "                            try:\n"
     "                                sc = cas9_rescore(M9, w['smiles'].to_list(), s64, sc, w['pop'].fill_null(0.).to_numpy().astype(np.float64), a.pubchem_popw, spectra_by_mol[mid], a.pubchem_cas9_n); C9STAT['ok'] += 1\n"
     "                            except Exception as e_:\n"
     "                                C9STAT['fail'] += 1; C9STAT['err'] = repr(e_)[:200]\n", 'H1 branch')
once("              'pandas_imported': 'pandas' in sys.modules}", "              'cas9_x7': (C9STAT if M9 is not None else None), 'pandas_imported': 'pandas' in sys.modules}", 'report')
import ast; ast.parse(s); open(dst, 'w').write(s); print('ok', hashlib.sha256(s.encode()).hexdigest()[:16], len(s))
