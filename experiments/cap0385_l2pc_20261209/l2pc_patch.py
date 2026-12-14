"""cap-0385 L2-PubChem prefilter: exact-once text patches for the embedded casmi_final.py (Claude, 09-12-2026).

Single change versus Finalist-1-Safe-L2Lead v1: inside the X7 PubChem channel the prefilter score `sc` becomes the
L2_tims score (deploy checkpoint, the same model Stage 8b uses) instead of z(FPNet probability-Tanimoto) + 0.1 z(pop).
Everything else is kept: the +-10 ppm window, the 30k rule, K2 = 300 rows, the 75 slots for undocumented rows, the
engine.candidates call and the downstream stages. The L2 fingerprint is the E1b "fast" variant: stereo removed, no
tautomer canonicalisation, Morgan r2 2048 (E1b fold 0: MRR@25 0.4939 vs 0.4921 with the kit's tautomer step).

Spectrum side follows Stage 8b (l2tims_stage.score_candidates): raw test.parquet rows per molecule_id, features.peaks /
features.metadata from the bundle, z and p averaged over the molecule's spectra, score = E.z / T + W (fp.p) / B.
Each PATCHES entry is (old, new); `old` must occur exactly once in the module, else the build stops.
"""

ARG_OLD = "    ap.add_argument('--pubchem-k2', type=int, default=0)\n"
ARG_NEW = ARG_OLD + (
    "    ap.add_argument('--pubchem-l2-bundle', type=Path, default=None, help='cap-0385: L2_tims bundle (tb_* dataset or kit layout); "
    "the PubChem prefilter ranks the window by the L2 score instead of z(fp)+popw*z(pop)')\n")

HELPERS_OLD = "    PCL = {}   # X7: own PubChem layer, 50-Da shards loaded lazily (LRU of 2)\n"
HELPERS_NEW = HELPERS_OLD + '''    L2PC = None   # cap-0385: L2_tims prefilter state (model, per-molecule z/p, fingerprint generator), built lazily below
    def l2pc_setup():
        import importlib.util as _ilu
        import torch as _torch
        from rdkit.Chem import rdFingerprintGenerator as _rfg
        d = Path(a.pubchem_l2_bundle); ds = (d/'tb_scorer.pt').exists()
        names = ('tb_model.py', 'tb_features.py', 'tb_config.json', 'tb_scorer.pt') if ds else ('model.py', 'features.py', 'config.json', 'final_model.pt')
        def _load(path, name):
            spec = _ilu.spec_from_file_location(name, path); mod = _ilu.module_from_spec(spec); sys.modules[name] = mod; spec.loader.exec_module(mod); return mod
        feat = _load(d/names[1], 'features'); mdl = _load(d/names[0], 'l2tims_model')
        cfg_ = json.loads((d/names[2]).read_text()); dev = 'cuda' if _torch.cuda.is_available() else 'cpu'
        model = mdl.SpectrumCandidateModel(cfg_).to(dev)
        model.load_state_dict(_torch.load(d/names[3], map_location=dev, weights_only=True)['state_dict']); model.eval()
        raw = pl.read_parquet(a.test).with_columns(pl.col('molecule_id').cast(pl.String))
        zp = {}
        with _torch.inference_mode():
            for g in raw.partition_by('molecule_id', maintain_order=True):
                rec = []
                for s in g.iter_rows(named=True):
                    pk, n_ = feat.peaks(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz'], cfg_['max_peaks'])
                    md, ad = feat.metadata(s['precursor_mz'], s.get('adduct', ''), s.get('ionization_mode', ''), s.get('collision_energy_ev'))
                    rec.append((pk, n_, md, ad))
                zs, ps = [], []
                for st in range(0, len(rec), 64):
                    b = rec[st:st+64]; t = [_torch.as_tensor(np.array([r[j] for r in b]), device=dev) for j in range(4)]
                    z, p = model.encode_spectra(t[0].float(), t[1].long(), t[2].float(), t[3].long()); zs.append(z); ps.append(p)
                zp[str(g['molecule_id'][0])] = (_torch.cat(zs).mean(0), _torch.cat(ps).mean(0))
        log(stage='pubchem_l2_setup', bundle=str(d), layout='dataset' if ds else 'kit', device=dev, molecules=len(zp),
            fp_bits=int(cfg_['fp_bits']), temperature=float(cfg_['temperature']), fp_score_weight=float(cfg_['fp_score_weight']))
        return dict(torch=_torch, model=model, zp=zp, dev=dev, T=float(cfg_['temperature']), W=float(cfg_['fp_score_weight']),
                    B=int(cfg_['fp_bits']), gen=_rfg.GetMorganGenerator(radius=2, fpSize=int(cfg_['fp_bits'])), n=0, rows=0)
    def l2pc_scores(mid, fps):
        """fps: uint8 [n, B] fast fingerprints of the window rows -> float64 L2 scores (Stage 8b rule)."""
        tc = L2PC['torch']; z, p = L2PC['zp'][str(mid)]; out = np.empty(len(fps), np.float64)
        with tc.inference_mode():
            for i in range(0, len(fps), 8192):
                f = tc.as_tensor(fps[i:i+8192], device=L2PC['dev'], dtype=tc.float32)
                out[i:i+8192] = ((L2PC['model'].encode_molecules(f) @ z) / L2PC['T'] + L2PC['W'] * (f @ p) / L2PC['B']).double().cpu().numpy()
        L2PC['n'] += 1; L2PC['rows'] += len(fps)
        return out
'''

LOOP_OLD = '''                    sc = np.zeros(w.height, np.float32)   # probability-Tanimoto from on-bit indices: no dense matrix, no cache (OOM fix 22-11)
                    unparsable = []
                    for i, s in enumerate(w['smiles'].to_list()):
                        mm = Chem.MolFromSmiles(s)
                        if mm is not None:
                            on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)
                        else:
                            unparsable.append(i)
                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:'''
LOOP_NEW = '''                    sc = np.zeros(w.height, np.float32)   # probability-Tanimoto from on-bit indices: no dense matrix, no cache (OOM fix 22-11)
                    unparsable = []
                    l2on = L2PC is not None and str(mid) in L2PC['zp']; l2fp = np.zeros((w.height, L2PC['B']), np.uint8) if l2on else None
                    for i, s in enumerate(w['smiles'].to_list()):
                        mm = Chem.MolFromSmiles(s)
                        if mm is not None:
                            on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)
                            if l2on:   # cap-0385 fast L2 fingerprint (E1b): stereo removed after the PCGEN bits, no tautomer step
                                Chem.RemoveStereochemistry(mm); l2fp[i] = L2PC['gen'].GetFingerprintAsNumPy(mm)
                        else:
                            unparsable.append(i)
                    if l2on:   # cap-0385: prefilter = L2_tims score; K2, the 75 undocumented slots and the 30k rule unchanged
                        sc = l2pc_scores(mid, l2fp); sc[unparsable] = -1e30
                        pc_k = a.pubchem_k2 if a.pubchem_k2 > 0 else a.pubchem_k
                    elif a.pubchem_popw > 0 and a.pubchem_k2 > 0:'''

SETUP_OLD = "    mol = {}; order = list(spectra_by_mol); LOOKAHEAD = 6\n"
SETUP_NEW = SETUP_OLD + '''    if a.pubchem_l2_bundle is not None and a.pubchem_layer is not None:
        _t_l2 = time.monotonic(); L2PC = l2pc_setup(); log(stage='pubchem_l2_ready', seconds=round(time.monotonic()-_t_l2, 1))
'''

PATCHES = [(ARG_OLD, ARG_NEW), (HELPERS_OLD, HELPERS_NEW), (LOOP_OLD, LOOP_NEW), (SETUP_OLD, SETUP_NEW)]


def apply(src):
    for old, new in PATCHES:
        n = src.count(old)
        if n != 1:
            raise SystemExit(f'patch anchor found {n} times (need 1): {old[:80]!r}')
        src = src.replace(old, new)
    return src
