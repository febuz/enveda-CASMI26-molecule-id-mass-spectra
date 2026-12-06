"""UltraMS v2 channel (copy of experiments/ultrams_v39z_20261206/ums_channel.py; adds the optional fine-tuned top-layer overlay and
UMS_DEVICE=cuda for a Kaggle T4). V39z UltraMS channel (Claude 06-12; PREREGISTRATION.md). Runs after the main driver wrote WORK/{submission.csv,
molecule_detail.jsonl, submission_audit.json}.

Per molecule: every test spectrum the UltraMS package accepts (>= 3 peaks with m/z > 0, precursor finite and > 0) is embedded by
frozen UltraMS-Unsupervised (model.pt byte-identical, weights_only, fp32, CPU) and mapped by the U-head spectrum side with the
CAS9 META rule; each main candidate is embedded by the U-head molecule tower on build_pc_index.feats features. Candidate score =
sum_i w_i cos(z_i, e_c), w = log1p(n_peaks) normalised (n_peaks = UltraMS-prepared count, <= 150), as in ums_pool_test.py.
Main top-1 frozen: scored candidates at main ranks 2-25 reorder by (-score, main rank) within their own slots (the V39x
atlas_rerank.reorder rule); unparsable SMILES keep their slot; < 2 scored -> abstain. Then fusion_cell.fuse_bundle (fixed RRF
7804457); asserted that no top-1 moved. No pandas.
Usage: python ums_channel.py --test T --work W --ultrams DIR(model.pt, ultrams-*.whl) --head DIR(uhead.pt, head_config.json)
       --bpi build_pc_index.py --fusion DIR(fusion_cell.py)
"""
from __future__ import annotations
import argparse, csv, hashlib, importlib.util, json, math, os, sys, time
from pathlib import Path
import numpy as np

UMS_SHA = '33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36'
WHEEL_SHA = 'ae28da50427bf805ae6327742cc1ca8fdd0f2fc75c6ace1d08b070ff2712640e'
HERE = Path(__file__).resolve().parent


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def reorder(main, scores):
    """Identical to experiments/v39x_atlas_20261205/atlas_rerank.reorder (rank 0 frozen; < 2 scored -> None)."""
    slots = sorted(r for r in scores if r >= 1)
    if len(slots) < 2:
        return None
    new = list(main)
    for slot, r in zip(slots, sorted(slots, key=lambda r: (-scores[r], r))):
        new[slot] = main[r]
    return new


def load_ultrams(udir: Path):
    import torch
    model_pt, wheel = udir / 'model.pt', next(udir.glob('ultrams-*.whl'))
    assert sha(model_pt) == UMS_SHA and sha(wheel) == WHEEL_SHA, 'UltraMS asset hash mismatch'
    sys.path.insert(0, str(wheel))   # pure-Python wheel, imported via zipimport; no pip, no network
    from ultrams.inference import UltraMS
    payload = torch.load(model_pt, map_location='cpu', weights_only=True); orig = torch.load
    try:
        torch.load = lambda *a, **k: payload   # the package's builder calls torch.load(weights_only=False); give it the safe payload
        m = UltraMS.from_checkpoint(str(model_pt), device='cpu')
    finally:
        torch.load = orig
    return m.eval()


def clean(mz, it):
    mz = np.asarray(mz if mz is not None else [], np.float32); it = np.asarray(it if it is not None else [], np.float32)
    k = np.isfinite(mz) & np.isfinite(it)
    return mz[k], it[k]


def read_test(test_path, adducts):
    import polars as pl   # pyarrow.parquet.read_table imports pandas on these files; polars does not (checked 06-12)
    sch = pl.read_parquet_schema(test_path)
    cols = ['molecule_id', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz', 'ionization_mode', 'adduct'] + (['collision_energy_ev'] if 'collision_energy_ev' in sch else [])
    t = pl.read_parquet(test_path, columns=cols).to_dict(as_series=False); n = len(t['molecule_id']); ad_index = {a: i for i, a in enumerate(adducts)}
    ce = np.full(n, np.nan)
    if 'collision_energy_ev' in t:
        for j, v in enumerate(t['collision_energy_ev']):
            if isinstance(v, (list, tuple)):
                vals = [float(x) for x in v if x is not None]; ce[j] = float(np.mean(vals)) if vals else np.nan   # list mean, as the CAS9 META rule
            elif v is not None:
                try:
                    ce[j] = float(v)
                except (TypeError, ValueError):
                    pass
    P = np.asarray([float(p) if p is not None else np.nan for p in t['precursor_mz']], np.float32)
    pol = np.asarray([(str(x).lower() == 'positive') for x in t['ionization_mode']], np.float32) * 2 - 1
    ad = np.zeros((n, len(adducts) + 1), np.float32); ad[np.arange(n), [ad_index.get(x, len(adducts)) for x in t['adduct']]] = 1.0
    META = np.c_[P / 1000., pol, np.nan_to_num(ce / 100.), np.isnan(ce).astype(np.float32), ad].astype(np.float32)
    spectra, npk, ok = [], np.zeros(n, np.float32), np.zeros(n, bool)
    for j in range(n):
        mz, it = clean(t['ms2_mzs'][j], t['ms2_normalized_intensities'][j]); spectra.append((mz, it, P[j]))
        cnt = int((mz > 0).sum()); npk[j] = min(150, cnt); ok[j] = cnt >= 3 and bool(np.isfinite(P[j])) and P[j] > 0
    return t['molecule_id'], spectra, META, npk, ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ('test', 'work', 'ultrams', 'head', 'bpi', 'fusion'):
        ap.add_argument('--' + k, required=True)
    a = ap.parse_args(argv); t0 = time.monotonic(); work = Path(a.work)
    import torch
    torch.set_num_threads(max(1, os.cpu_count() or 1)); torch.backends.cuda.matmul.allow_tf32 = False
    sys.path[:0] = [str(HERE), str(HERE / 'src')]   # Kaggle: embedded next to this file; repo: src/
    from ums_head_model import make_uhead
    hdir = Path(a.head); cfg = json.loads((hdir / 'head_config.json').read_text())
    assert sha(hdir / 'uhead.pt') == cfg['uhead_sha256'], 'U-head hash mismatch'

    class ResBlock(torch.nn.Module):   # the CAS9 ResBlock (cas9_pilot.py), so the state dict keys match
        def __init__(self, d, dropout=0.15):
            super().__init__()
            self.net = torch.nn.Sequential(torch.nn.LayerNorm(d), torch.nn.Linear(d, d), torch.nn.GELU(), torch.nn.Dropout(dropout), torch.nn.Linear(d, d), torch.nn.Dropout(dropout))

        def forward(self, x):
            return x + self.net(x)
    head = make_uhead(cfg['meta_dim'], cfg['mol_dim'], cfg['nbits_fp'], ResBlock)
    head.load_state_dict(torch.load(hdir / 'uhead.pt', map_location='cpu', weights_only=True)); head.eval()
    spec = importlib.util.spec_from_file_location('build_pc_index', a.bpi); BPI = importlib.util.module_from_spec(spec); spec.loader.exec_module(BPI)
    # transformers -> sklearn -> sklearn.utils.fixes imports pandas optionally (Kaggle dry-run v1, 06-12). Block it after build_pc_index (which asserts
    # pandas is absent) so the optional import falls back; a hard pandas dependency would fail loudly instead of passing silently.
    sys.modules.setdefault('pandas', None)
    ums = load_ultrams(Path(a.ultrams)); col = ums.batch_converter()
    n_ft = 0
    if cfg.get('ft_backbone_sha256'):   # UltraMS v2 (experiments/ultrams_v2_ft_20261206): top-K layers fine-tuned, overlaid on the byte-identical model.pt
        assert sha(hdir / 'ft_backbone.pt') == cfg['ft_backbone_sha256'], 'v2 backbone hash mismatch'
        top = torch.load(hdir / 'ft_backbone.pt', map_location='cpu', weights_only=True); sd = dict(ums.named_parameters())
        assert set(top) == set(cfg['ft_tensor_names']) and set(top) <= set(sd), 'v2 tensor names mismatch'
        with torch.no_grad():
            for n, v in top.items():
                assert sd[n].shape == v.shape, n
                sd[n].copy_(v.to(sd[n].dtype))
        n_ft = len(top); ums.eval()
    dev = 'cuda' if os.environ.get('UMS_DEVICE') == 'cuda' and torch.cuda.is_available() else 'cpu'
    ums = ums.to(dev); head = head.to(dev)
    import transformers
    mids, spectra, META, npk, ok = read_test(a.test, cfg['adducts']); assert META.shape[1] == cfg['meta_dim']
    Z = np.zeros((len(spectra), 512), np.float32); idx = np.flatnonzero(ok)
    with torch.inference_mode():
        for s in range(0, len(idx), 32):
            ii = idx[s:s + 32]; b = col([{'mz': spectra[i][0], 'intensity': spectra[i][1], 'precursor_mz': float(spectra[i][2])} for i in ii])
            e = ums(b['peaks'].to(dev), b['attention_mask'].to(dev), b['precursor_mz'].to(dev))
            Z[ii] = head.encode_uspec(e, torch.from_numpy(META[ii]).to(dev)).cpu().numpy()
    by_mol = {}
    for j, mid in enumerate(mids):
        if ok[j]:
            by_mol.setdefault(mid, []).append(j)
    detail = [json.loads(l) for l in (work / 'molecule_detail.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    allsmi = sorted({s for d in detail for s in d['smiles']})
    _, _, r2, r3, mc, de, fok = BPI.feats(allsmi)
    X = np.c_[np.unpackbits(r2, axis=1)[:, :4096], np.unpackbits(r3, axis=1)[:, :2048], np.unpackbits(mc, axis=1)[:, :167], de.astype(np.float32)].astype(np.float32)
    assert X.shape[1] == cfg['mol_dim']
    with torch.inference_mode():
        EM = np.concatenate([head.encode_mol(torch.from_numpy(X[s:s + 4096]).to(dev)).cpu().numpy() for s in range(0, len(X), 4096)]) if len(X) else np.zeros((0, 512), np.float32)
    emb = {s: EM[i] for i, s in enumerate(allsmi) if fok[i]}
    st = {'molecules': len(detail), 'spectra': len(spectra), 'spectra_embedded': int(ok.sum()), 'reranked': 0, 'abstain_no_spectrum': 0,
          'abstain_lt2_scored': 0, 'candidates': 0, 'candidates_scored': 0, 'order_changed': 0, 'u_top1_differs': 0, 'top1_frozen': True}
    rows = []
    for d in detail:
        mid, main = d['molecule_id'], list(d['smiles']); js = by_mol.get(mid)
        st['candidates'] += len(main)
        if not js:
            st['abstain_no_spectrum'] += 1; rows.append((mid, main)); continue
        w = np.log1p(np.maximum(npk[js], 1.)); w = w / w.sum(); zq = w @ Z[js]
        scores = {r: float(zq @ emb[s]) for r, s in enumerate(main) if s in emb}
        st['candidates_scored'] += len(scores); new = reorder(main, scores)
        if new is None:
            st['abstain_lt2_scored'] += 1; rows.append((mid, main)); continue
        st['reranked'] += 1; st['order_changed'] += int(new != main)
        if 0 in scores:   # descriptive only (frozen, never applied)
            st['u_top1_differs'] += int(max(scores, key=lambda r: (scores[r], -r)) != 0)
        rows.append((mid, new))
    eng_csv = work / 'ums_engine.csv'
    with eng_csv.open('w', newline='', encoding='utf-8') as fh:
        wtr = csv.writer(fh); wtr.writerow(['molecule_id', 'smiles'])
        for mid, smiles in rows:
            wtr.writerow([mid, ';'.join(smiles)])
    audit = {**st, 'seconds': round(time.monotonic() - t0, 1), 'transformers': transformers.__version__, 'torch': torch.__version__,
             'rule': 'PREREGISTRATION.md (ultrams_v39z_20261206): U-head cosine, log1p(n_peaks) weights, reorder within scored slots of ranks 2-25, main top-1 frozen, fixed RRF 7804457',
             'hashes': {'model.pt': UMS_SHA, 'wheel': WHEEL_SHA, 'uhead.pt': cfg['uhead_sha256'], 'ums_channel.py': sha(Path(__file__)),
                        'ums_head_model.py': sha(HERE / 'ums_head_model.py'), 'build_pc_index.py': sha(Path(a.bpi)), 'ums_engine.csv': sha(eng_csv)},
             'ft_tensors_overlaid': n_ft, 'device': dev, 'pandas_imported': sys.modules.get('pandas') is not None, 'pandas_blocked': 'pandas' in sys.modules and sys.modules['pandas'] is None}
    print(json.dumps({'stage': 'ultrams', **{k: v for k, v in audit.items() if k != 'hashes'}}), flush=True)
    assert not audit['pandas_imported']
    sys.path.insert(0, str(Path(a.fusion)))
    import fusion_cell
    fusion = fusion_cell.fuse_bundle(work, eng_csv, audit)
    assert fusion['molecules'] == len(detail)
    fused = {r['molecule_id']: r for r in map(json.loads, (work / 'molecule_detail.jsonl').read_text(encoding='utf-8').splitlines()) if r}
    moved = [d['molecule_id'] for d in detail if fused[d['molecule_id']]['smiles'][0] != d['smiles'][0]]
    assert not moved, f'main top-1 not frozen for {len(moved)} molecules'
    return audit, fusion


if __name__ == '__main__':
    main()
