"""A2b (Claude, 28-11; sprint "0,50 doorbreken"): fine-tune the Pad57 BiEnc on the test task itself - pick the truth among
same-mass PubChem candidates (+-10 ppm window of the truth mass, L350-F layer src == 1).
Data: train.parquet identities, excluding the 3,110 exclusions (all FRESHDEV keys are in it), the FRESHDEV/NP-DEV hold-out keys
and the fpval cohort (h64(ik14+'fpval') % 100 < 3). Up to 2 spectra per identity, enveda-180 timsTOF spectra preferred.
Loss: InfoNCE over [truth + K window decoys] per spectrum plus in-batch negatives, temperature 0.05; start from bienc_jepa.pt.
Molecule features (6323 = Morgan r2 4096 + r3 2048 + MACCS + 12 descriptors) are built on the fly in DataLoader workers.
Output: runs/pad57_a2b/bienc_jepa_ft.pt. Evaluation: a2_pad57_window.py with --pad57 pointing at a dir holding the fine-tuned
BiEnc and the original ForwardMS2. Pre-registered gate (AUDIT): A2 fus MRR@25 >= A2 baseline fus + 0.01 with paired lo90 > 0.
Usage: CUDA_VISIBLE_DEVICES=0 python3 a2b_pad57_window_ft.py --ids 80000 --k 31 --epochs 2"""
from __future__ import annotations
import argparse, hashlib, json, math, random, shutil, sys, time
from pathlib import Path
import numpy as np
import polars as pl
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pad57_overlay as P57
assert 'pandas' not in sys.modules
T0 = time.monotonic(); OUT = Path('/mnt/pmem1/casmi26/runs/pad57_a2b'); OUT.mkdir(parents=True, exist_ok=True)


def log(**k):
    line = json.dumps({'t': round(time.monotonic()-T0), **k}, default=float); print(line, flush=True); open(OUT/'train.log', 'a').write(line+'\n')


def h64(s):
    return int.from_bytes(hashlib.sha256(s.encode()).digest()[:8], 'big')


_G = {}


def _feat(smi):
    if not _G:
        from rdkit import Chem, RDLogger
        from rdkit.Chem import Descriptors, MACCSkeys, rdFingerprintGenerator, rdMolDescriptors
        RDLogger.DisableLog('rdApp.*')
        _G.update(a=(Chem, Descriptors, MACCSkeys, rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=P57.NBITS_R2, includeChirality=False),
                     rdFingerprintGenerator.GetMorganGenerator(radius=3, fpSize=P57.NBITS_R3, includeChirality=False), rdMolDescriptors))
    C, D, MK, g2, g3, RD = _G['a']; return P57.make_mol_feature(smi, C, D, MK, g2, g3, RD)


def build_table(a):
    from rdkit import Chem
    excl = set(json.loads(Path('/home/knight2/casmi26/runs/fpnet_v7/out/fpnet_excluded_identities.json').read_text()))
    hold = set(json.loads(Path('/mnt/pmem1/casmi26/src/holdout_freshdev_npdev.json').read_text()))
    tr = pl.read_parquet(a.train, columns=['inchikey14', 'normalized_smiles', 'ingest_lib', 'precursor_mz', 'adduct', 'ionization_mode',
                                           'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities']).with_row_index('row')
    tr = tr.filter(~pl.col('inchikey14').is_in(list(excl | hold)))
    tr = tr.filter(pl.col('inchikey14').map_elements(lambda k: h64(k+'fpval') % 100 >= 3, return_dtype=pl.Boolean))
    tr = tr.with_columns((pl.col('ingest_lib') == 'enveda-180').alias('e180')).sort(['inchikey14', 'e180'], descending=[False, True])
    per = tr.group_by('inchikey14', maintain_order=True).head(2)
    ids = per['inchikey14'].unique().to_list(); random.Random(7).shuffle(ids); ids = set(ids[:a.ids]); per = per.filter(pl.col('inchikey14').is_in(list(ids)))
    lay = pl.read_ipc(Path('/mnt/pmem1/casmi26/runs/L350F/layer_sorted.arrow'), memory_map=True); M = lay['mass'].to_numpy(); SM = lay['smiles']; SRC = lay['src'].to_numpy()
    from rdkit.Chem.Descriptors import ExactMolWt
    rng = np.random.default_rng(11); truth_can, decoys = {}, {}
    for k, smi in zip(*per.unique('inchikey14').select('inchikey14', 'normalized_smiles').to_dict(as_series=False).values()):
        m = Chem.MolFromSmiles(smi)
        if m is None:
            continue
        Chem.RemoveStereochemistry(m); can = Chem.MolToSmiles(m, isomericSmiles=False); mass = ExactMolWt(m)
        lo, hi = np.searchsorted(M, mass*(1-10e-6)), np.searchsorted(M, mass*(1+10e-6)); idx = lo + np.flatnonzero(SRC[lo:hi] == 1)
        if len(idx) < 4:
            continue
        pick = rng.choice(idx, min(a.k*3, len(idx)), replace=False); cand = [s for s in SM.gather(pick).to_list() if s != can][:a.k]
        if len(cand) >= 4:
            truth_can[k] = can; decoys[k] = cand
    per = per.filter(pl.col('inchikey14').is_in(list(truth_can)))
    log(stage='table', spectra=per.height, identities=len(truth_can), e180_share=float(per['e180'].mean()))
    return per, truth_can, decoys


class DS:
    def __init__(self, rows, truth, dec, k):
        self.rows, self.truth, self.dec, self.k = rows, truth, dec, k

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        import torch
        r = self.rows[i]; prec = float(r['precursor_mz'] or 0); mz, it, npk = P57.peaks_of(r['ms2_mzs'], r['ms2_normalized_intensities'], prec)
        ce = r['collision_energy_ev']; ce = float(np.mean(ce)) if ce else float('nan')
        ad = np.zeros(len(P57.ADDUCTS)+1, np.float32); ad[P57.ADDUCTS.index(r['adduct']) if r['adduct'] in P57.ADDUCTS else len(P57.ADDUCTS)] = 1.
        meta = np.concatenate([np.asarray([prec/1000., 1. if str(r['ionization_mode']).lower() == 'positive' else -1., 0. if not np.isfinite(ce) else ce/100., float(not np.isfinite(ce))], np.float32), ad])
        smis = [self.truth[r['inchikey14']]] + (self.dec[r['inchikey14']] + self.dec[r['inchikey14']])[:self.k]
        X = np.zeros((self.k+1, 6323), np.float32); ok = np.zeros(self.k+1, bool)   # fixed size: small windows are padded (ok=False rows are masked)
        for j, s in enumerate(smis):
            f = _feat(s)
            if f is not None:
                X[j] = f; ok[j] = True
        m = np.zeros(P57.NPEAK, np.float32); v = np.zeros(P57.NPEAK, np.float32); n = min(len(mz), P57.NPEAK); m[:n] = mz[:n]; v[:n] = it[:n]
        return torch.from_numpy(m), torch.from_numpy(v), torch.from_numpy(meta), torch.tensor(prec, dtype=torch.float32), torch.from_numpy(X), torch.from_numpy(ok), bool(npk > 0 and ok[0])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ids', type=int, default=80000); ap.add_argument('--k', type=int, default=31)
    ap.add_argument('--epochs', type=int, default=2); ap.add_argument('--bs', type=int, default=48); ap.add_argument('--lr', type=float, default=5e-5)
    ap.add_argument('--tau', type=float, default=0.05); ap.add_argument('--workers', type=int, default=40)
    ap.add_argument('--train', type=Path, default=Path('/home/knight2/casmi26/data/train.parquet')); ap.add_argument('--pad57', type=Path, default=Path('/home/knight2/casmi26/runs/pad57_a6000/out'))
    a = ap.parse_args()
    import torch
    import torch.nn.functional as F
    per, truth, dec = build_table(a); rows = per.to_dicts()
    dev = torch.device('cuda'); bi = P57.BiEncJEPA(17); bi.load_state_dict(torch.load(a.pad57/'bienc_jepa.pt', map_location='cpu', weights_only=True), strict=True); bi.to(dev).train()
    dl = torch.utils.data.DataLoader(DS(rows, truth, dec, a.k), batch_size=a.bs, shuffle=True, num_workers=a.workers, drop_last=True, persistent_workers=True, prefetch_factor=4)
    opt = torch.optim.AdamW(bi.parameters(), lr=a.lr, weight_decay=1e-4); steps = a.epochs*len(dl); step = 0
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.05)
    log(stage='start', steps=steps, batch=a.bs, k=a.k, gpu=torch.cuda.get_device_name(0))
    for ep in range(a.epochs):
        tot = n = 0
        for m, v, meta, prec, X, ok, good in dl:
            keep = good.bool()
            if keep.sum() < 4:
                continue
            m, v, meta, prec, X, ok = [x[keep].to(dev, non_blocking=True) for x in (m, v, meta, prec, X, ok)]
            B, K1, _ = X.shape
            with torch.autocast('cuda', dtype=torch.bfloat16):
                zq = F.normalize(bi.encode_spec(m, v, meta, prec).float(), dim=-1)
                zm = F.normalize(bi.encode_mol(X.reshape(B*K1, -1)).float(), dim=-1).reshape(B, K1, -1)
            own = torch.einsum('bd,bkd->bk', zq, zm)/a.tau; own = own.masked_fill(~ok, -1e4)   # truth at index 0, window decoys after
            other = (zq @ zm[:, 0].T)/a.tau; other = other.masked_fill(torch.eye(B, dtype=torch.bool, device=dev), -1e4)   # in-batch truths of other spectra
            loss = F.cross_entropy(torch.cat([own, other], 1), torch.zeros(B, dtype=torch.long, device=dev))
            opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(bi.parameters(), 1.0); opt.step(); sched.step(); step += 1
            tot += float(loss); n += 1
            if step % 100 == 0:
                log(stage='step', ep=ep, step=step, of=steps, loss=round(tot/max(n, 1), 4))
        torch.save({k: v.detach().cpu() for k, v in bi.state_dict().items()}, OUT/'bienc_jepa_ft.pt'); log(stage='epoch', ep=ep, loss=round(tot/max(n, 1), 4))
    ev = OUT/'eval_asset'; ev.mkdir(exist_ok=True); shutil.copy(OUT/'bienc_jepa_ft.pt', ev/'bienc_jepa.pt')
    (ev/'forward_ms2.pt').unlink(missing_ok=True); (ev/'forward_ms2.pt').symlink_to(a.pad57/'forward_ms2.pt'); log(stage='done', eval_dir=str(ev))


if __name__ == '__main__':
    main()
