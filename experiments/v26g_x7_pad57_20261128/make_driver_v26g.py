#!/usr/bin/env python3
"""Derive the V26g driver from the exact driver embedded in V26e (Claude, 28-11; sprint A2).
Single change: X7 H1 branch gets an optional Pad57 TriModal fusion on the top-N of the H1 score (flag off = identical to V26e).
Usage: python3 make_driver_v26g.py <embedded_v26e_driver.py> <out.py>"""
import hashlib, sys
src, dst = sys.argv[1], sys.argv[2]; s = open(src).read()
assert hashlib.sha256(s.encode()).hexdigest().startswith('a0436cf7'), 'embedded V26e driver changed'
def once(o, n, what):
    global s
    assert s.count(o) == 1, f'{what}: {s.count(o)}'; s = s.replace(o, n, 1)
FUN = '''

def pad57_init(asset_dir):
    """V26g (A2, 28-11): load the locked Pad57 TriModal checkpoints, hash-checked against the asset manifest; CPU inference."""
    import torch, pad57_overlay as P57
    from rdkit import Chem
    from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
    man = json.loads((asset_dir/'pad57_asset_manifest.json').read_text())
    for name, item in man['files'].items():
        assert hashlib.sha256((asset_dir/name).read_bytes()).hexdigest() == item['sha256'], 'Pad57 asset hash mismatch: ' + name
    torch.set_num_threads(max(1, min(4, __import__('os').cpu_count() or 1)))
    bi = P57.BiEncJEPA(17); bi.load_state_dict(torch.load(asset_dir/'bienc_jepa.pt', map_location='cpu', weights_only=True), strict=True); bi.eval()
    fw = P57.ForwardMS2Net(17); fw.load_state_dict(torch.load(asset_dir/'forward_ms2.pt', map_location='cpu', weights_only=True), strict=True); fw.eval()
    gens = (Chem, Descriptors, MACCSkeys, rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=P57.NBITS_R2, includeChirality=False),
            rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=P57.NBITS_R3, includeChirality=False), rdMolDescriptors)
    return {'P57': P57, 'torch': torch, 'bi': bi, 'fw': fw, 'gens': gens, 'cache': {}}


def pad57_rescore(M57, smiles, s_fp, h1, pop, popw, spectra, n_top):
    """Fused PubChem prefilter (A2): among the top n_top rows of the H1 score h1, z(fp) + 0.6 z(bi) + 0.3 z(jepa) + 0.4 z(fw)
    (the V26f weights), then z(fused) + popw*pop. Rows outside the top n_top get -inf. Raises on failure; caller falls back to h1."""
    P57, torch = M57['P57'], M57['torch']; C, D, MK, g2, g3, RD = M57['gens']
    idx = np.argsort(-h1)[:n_top]; X = np.zeros((len(idx), 6323), np.float32); ok = np.zeros(len(idx), bool)
    for j, i in enumerate(idx):
        smi = smiles[i]; f = M57['cache'].get(smi)
        if f is None:
            f = P57.make_mol_feature(smi, C, D, MK, g2, g3, RD)
            if len(M57['cache']) < 200000:
                M57['cache'][smi] = f if f is not None else False
        if f is not None and f is not False:
            X[j] = f; ok[j] = True
    if ok.sum() < 2:
        raise ValueError('too few featurised candidates')
    specs = []
    for sp in spectra:
        prec = float(sp['precursor_mz']); mz, it, npk = P57.peaks_of(sp['ms2_mzs'], sp['ms2_normalized_intensities'], prec)
        if npk == 0 or not np.isfinite(prec) or prec <= 0:
            continue
        ce = sp.get('ce'); ce = float(ce) if ce is not None and np.isfinite(ce) else float('nan')
        ad = np.zeros(len(P57.ADDUCTS)+1, np.float32); ad[P57.ADDUCTS.index(sp['adduct']) if sp['adduct'] in P57.ADDUCTS else len(P57.ADDUCTS)] = 1.
        meta = np.concatenate([np.asarray([prec/1000., 1. if sp['ionization_mode'] == 'positive' else -1., 0. if not np.isfinite(ce) else ce/100., float(not np.isfinite(ce))], np.float32), ad])
        specs.append((mz, it, prec, meta, math.log1p(npk)))
    if not specs:
        raise ValueError('no usable spectra')
    xm = torch.from_numpy(X[ok]); k = len(xm); sb = np.zeros(k); sj = np.zeros(k); sf = np.zeros(k); tw = 0.
    with torch.inference_mode():
        zm = M57['bi'].encode_mol(xm)
        for mz, it, prec, meta, wgt in specs:
            mt = torch.from_numpy(meta)[None]
            zq = M57['bi'].encode_spec(torch.from_numpy(mz)[None], torch.from_numpy(it)[None], mt, torch.tensor([prec], dtype=torch.float32))[0]
            qb = P57.bin_spec(mz, it, prec, torch.device('cpu'))[0]
            sb += wgt*(zm @ zq).float().numpy(); sj += wgt*(M57['bi'].predict_jepa(zm, mt.expand(k, -1)) @ zq).float().numpy()
            sf += wgt*(M57['fw'](xm, mt.expand(k, -1)) @ qb).float().numpy(); tw += wgt
    z = lambda v: (v-v.mean())/(v.std()+1e-9)
    fused = z(s_fp[idx][ok]) + 0.6*z(sb/tw) + 0.3*z(sj/tw) + 0.4*z(sf/tw)
    out = np.full(len(h1), -np.inf); out[idx[ok]] = z(fused) + popw*pop[idx[ok]]
    return out


def main():'''
once('\n\ndef main():', FUN, 'insert functions before main')
once("    ap.add_argument('--pubchem-k2', type=int, default=0)\n",
     "    ap.add_argument('--pubchem-k2', type=int, default=0)\n"
     "    ap.add_argument('--pubchem-pad57', type=Path, default=None, help='V26g (A2, 28-11): Pad57 TriModal fusion on the top-N of the H1 PubChem score (Pad57 asset dir)')\n"
     "    ap.add_argument('--pubchem-pad57-n', type=int, default=2000)\n", 'args')
once("    def pc_window(mass):", "    M57 = pad57_init(a.pubchem_pad57) if a.pubchem_pad57 is not None else None; PADSTAT = {'ok': 0, 'fail': 0, 'err': ''}   # V26g (A2)\n    def pc_window(mass):", 'init')
once("                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2\n",
     "                        sc = (s64-s64.mean())/(s64.std()+1e-9)+a.pubchem_popw*w['pop'].fill_null(0.).to_numpy().astype(np.float64); pc_k = a.pubchem_k2\n"
     "                        if M57 is not None:   # V26g (A2): Pad57 fusion on the top-N of the H1 score; per-molecule fallback to H1 on any failure\n"
     "                            try:\n"
     "                                sc = pad57_rescore(M57, w['smiles'].to_list(), s64, sc, w['pop'].fill_null(0.).to_numpy().astype(np.float64), a.pubchem_popw, spectra_by_mol[mid], a.pubchem_pad57_n); PADSTAT['ok'] += 1\n"
     "                            except Exception as e_:\n"
     "                                PADSTAT['fail'] += 1; PADSTAT['err'] = repr(e_)[:200]\n", 'H1 branch')
once("              'pandas_imported': 'pandas' in sys.modules}", "              'pad57_x7': (PADSTAT if M57 is not None else None), 'pandas_imported': 'pandas' in sys.modules}", 'report')
import ast; ast.parse(s); open(dst, 'w').write(s); print('ok', hashlib.sha256(s.encode()).hexdigest()[:16], len(s))
