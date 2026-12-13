"""K1-pariteit van de cas9jepa-CPU-route tegen een onafhankelijke implementatie (zcode, 13-12).

Referentie: claude cas9_rerank_20261212/cas9_rerank.py -> scores_U0.parquet (zelfde checkpoint ep18, dezelfde
moleculen en kandidaten). Gebruikt de functies van cas9jepa_common.py, dus de toets geldt voor de kenmerkroute
zelf. Leest geen labels. Eis: cas9_bi en cas9_jepa gelijk binnen 1e-3 met de fastpath uit.
"""
import sys
from pathlib import Path

import numpy as np
import polars as pl
import torch

OUT = Path('/media/knight2/claude-data/knight1/cas9jepa_20261212')
sys.path.insert(0, str(OUT))
from cas9jepa_common import load_cas9, mol_feat, spec_row, spectrum_inputs  # noqa: E402

B = Path('/media/knight2/claude-data/knight1')
TRAINER = Path('/mnt/pmem1/casmi26/src/cas9_pilot_ddp_lr1e4.py')
CK = B / 'cas9_rerank_20261212' / 'cas9_ep18.pt'
torch.set_num_threads(4)
model = load_cas9(TRAINER, CK, OUT)

ref_all = pl.read_parquet(B / 'cas9_rerank_20261212' / 'scores_U0.parquet')
mols = ref_all['molecule_id'].unique(maintain_order=True).to_list()
pick = mols[::max(1, len(mols) // 6)][:6]
ref = ref_all.filter(pl.col('molecule_id').is_in(pick))
sp = pl.read_parquet(B / 'testcases15k_20261212' / 'U' / 'U_test.parquet').filter(pl.col('molecule_id').is_in(pick))
uniq = sorted(set(ref['cand_smiles'].to_list()))
X = np.zeros((len(uniq), 6323), np.float32)
for i, s in enumerate(uniq):
    f = mol_feat(s)
    if f is not None:
        X[i] = f
uidx = {s: i for i, s in enumerate(uniq)}
print('moleculen', pick, '| kandidaat-structuren', len(uniq), flush=True)


def scores(mid, fastpath):
    torch.backends.mha.set_fastpath_enabled(fastpath)
    rows = [spec_row(r) for r in sp.filter(pl.col('molecule_id') == mid).iter_rows(named=True)]
    M, V, META, PREC = spectrum_inputs(rows)
    r = ref.filter(pl.col('molecule_id') == mid)
    X_rows = X[[uidx[s] for s in r['cand_smiles'].to_list()]]
    with torch.no_grad():
        Zm = model.encode_mol(torch.from_numpy(X_rows))                      # C x d
        z = model.encode_spec(torch.from_numpy(M), torch.from_numpy(V), torch.from_numpy(META), torch.from_numpy(PREC))
        mt = torch.from_numpy(META)
        bi = (Zm @ z.T).mean(1)
        jp = torch.zeros(len(X_rows))
        for j in range(z.shape[0]):
            jp += (model.predict_jepa(Zm, mt[j:j + 1].expand(len(X_rows), -1)) * z[j:j + 1]).sum(-1)
        jp /= z.shape[0]
    torch.backends.mha.set_fastpath_enabled(False)
    return bi.numpy(), jp.numpy()


worst = 0.0
for mid in pick:
    bi, jp = scores(mid, False)
    r = ref.filter(pl.col('molecule_id') == mid)
    db = float(np.abs(bi - r['cas9_bi'].to_numpy()).max())
    dj = float(np.abs(jp - r['cas9_jepa'].to_numpy()).max())
    worst = max(worst, db, dj)
    print(f"{mid}: spectra {int(sp.filter(pl.col('molecule_id') == mid).height)} rijen {len(bi)} | "
          f"max|bi-ref| {db:.2e} | max|jepa-ref| {dj:.2e}", flush=True)
bi_on, jp_on = scores(pick[0], True)
r = ref.filter(pl.col('molecule_id') == pick[0])
print(f"met fastpath AAN ({pick[0]}): max|bi-ref| {float(np.abs(bi_on - r['cas9_bi'].to_numpy()).max()):.3f} | "
      f"max|jepa-ref| {float(np.abs(jp_on - r['cas9_jepa'].to_numpy()).max()):.3f}")
print('K1-PARITEIT fastpath uit: grootste afwijking %.3e -> %s' % (worst, 'GESLAAGD' if worst < 1e-3 else 'NIET GESLAAGD'))
