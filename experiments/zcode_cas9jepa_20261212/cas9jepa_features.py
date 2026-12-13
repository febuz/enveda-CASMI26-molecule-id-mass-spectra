"""cas9_jepa feature computation on the U class-0 panel (zcode, 12-12; route corrected 13-12). CPU only; runs on node2.

Reads: shard test.parquet (spectra), the shard e5_dump (E5 top-100, reconstructed), U_labels (truth, class).
The model classes are extracted from the sha-pinned trainer source and must load the checkpoint strictly.
Route: MHA fastpath off and list-mean collision energy, exactly as the trainer evaluates (hoofdstuk 124,
preregistration amendment 3); parity_k1.py measures these same functions against an independent implementation.
Writes per-shard parquet: molecule_id, cand_key, cas9_bi, cas9_jepa, cas9_fwd, n_spectra.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import polars as pl
import torch

OUT = Path('/media/knight2/claude-data/knight1/cas9jepa_20261212')
sys.path.insert(0, str(OUT))
from cas9jepa_common import bin_spec, h64, load_cas9, load_forward, mol_feat, peaks_of, sha, spec_row, spectrum_inputs  # noqa: E402

TRAINER = Path('/mnt/pmem1/casmi26/src/cas9_pilot_ddp_lr1e4.py')
CKPT = Path('/media/knight2/claude-data/knight1/casmi26_cas9/cas9_100M_s2_lr1e4_20261211/out/cas9.pt')
FWD = Path('/media/knight2/claude-data/knight1/casmi26_cas9/cas9_100M_s2_lr1e4_20261211/out/forward_ms2.pt')
BASE = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
INP = Path('/mnt/pmem1/casmi26/tc15k_inputs/V39cp_v2_U')
RUNS = Path('/media/knight2/claude-data/knight1/testcases15k_20261212/runs/V39cp_v2_U')
SHARDS = range(35)                 # 00-34 only
TOPK = 100
torch.set_num_threads(8)

# ---- data ----
ul = pl.read_parquet(BASE / 'U' / 'U_labels.parquet')
ul = ul.with_columns(pl.col('inchikey14_raw').map_elements(lambda ik: h64(ik + 'fpval') % 100,
                                                         return_dtype=pl.Int64).alias('hcls'))
class0 = set(ul.filter(pl.col('hcls') == 0)['molecule_id'].to_list())
print('klasse 0 moleculen:', len(class0), flush=True)

model = load_cas9(TRAINER, CKPT, OUT)
fwd = load_forward(FWD)
print('model geladen | ckpt sha16', sha(CKPT)[:16], '| fwd sha16', sha(FWD)[:16],
      '| fastpath', torch.backends.mha.get_fastpath_enabled(), '| torch', torch.__version__, flush=True)


@torch.no_grad()
def molecule_features(rows, X_rows, bins):
    """Kenmerken van alle kandidaten van één molecuul: gemiddelde over de spectra met pieken."""
    M, V, META, PREC = spectrum_inputs(rows)
    z = model.encode_spec(torch.from_numpy(M), torch.from_numpy(V), torch.from_numpy(META), torch.from_numpy(PREC))
    has = V.max(1) > 0
    if not has.any():
        n = len(X_rows)
        return np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan), 0
    z = z[torch.from_numpy(has)]
    mt = torch.from_numpy(META[has])
    bv = torch.from_numpy(np.stack([b for b, h in zip(bins, has) if h]))
    Zm = model.encode_mol(torch.from_numpy(X_rows))
    bi = (Zm @ z.T).mean(1)
    jp = torch.zeros(len(X_rows))
    fw = torch.zeros(len(X_rows))
    for j in range(z.shape[0]):
        cond = mt[j:j + 1].expand(len(X_rows), -1)
        jp += (model.predict_jepa(Zm, cond) * z[j:j + 1]).sum(-1)
        fw += (fwd(torch.from_numpy(X_rows), cond) * bv[j:j + 1]).sum(-1)
    return bi.numpy(), (jp / z.shape[0]).numpy(), (fw / z.shape[0]).numpy(), int(z.shape[0])


t0 = time.monotonic()
n_rows_total = 0
for s in SHARDS:
    zp = RUNS / f'shard_{s:02d}' / 'work' / 'e5_dump.parquet'
    if not zp.exists():
        print('geen e5_dump voor shard', s, flush=True)
        continue
    raw = pl.read_parquet(zp)
    # top-100 per molecule volgens de E5-score (dichtheid, gelijkspel op ci), deterministische vervanger van de
    # gewiste /dev/shm-z4-metas; zelfde inhoud (cand_key, cand_smiles, rank_e5)
    raw = raw.filter(pl.col('molecule_id').is_in(sorted(class0)))
    raw = (raw.sort(['molecule_id', '_e5', 'ci'], descending=[False, True, False])
              .with_row_index('_r')
              .with_columns(pl.col('_r').rank('dense').over('molecule_id').alias('rank_e5')))
    meta = raw.filter(pl.col('rank_e5') <= TOPK)
    if meta.is_empty():
        continue
    spec_p = INP / f'shard_{s:02d}' / 'competitions' / 'enveda-CASMI26-molecule-id-mass-spectra' / 'test.parquet'
    sp = pl.read_parquet(spec_p).filter(pl.col('molecule_id').is_in(meta['molecule_id'].unique().to_list()))
    # unique candidate structures
    smis = meta['cand_smiles'].to_list()
    uniq = sorted(set(smis))
    cache_path = OUT / f'molfp_{s:02d}.npy'
    side_path = OUT / f'molfp_{s:02d}.txt'
    if cache_path.exists():
        X = np.load(cache_path)
        assert X.shape == (len(uniq), 6323), (X.shape, len(uniq))
        if not side_path.exists():
            # cache van vóór 13-12: controleer 8 rijen tegen de receptuur voordat hij wordt hergebruikt
            chk = np.random.default_rng(s).choice(len(uniq), size=min(8, len(uniq)), replace=False)
            for i in chk:
                exp = mol_feat(uniq[i])
                assert (exp is None and not X[i].any()) or np.array_equal(X[i], exp), ('cache wijkt af', s, i)
            side_path.write_text('\n'.join(uniq))
        else:
            assert side_path.read_text() == '\n'.join(uniq), ('cache hoort bij andere kandidaten', s)
    else:
        X = np.zeros((len(uniq), 6323), np.float32)
        for i, smi in enumerate(uniq):
            f = mol_feat(smi)
            if f is not None:
                X[i] = f
        np.save(cache_path, X)
        side_path.write_text('\n'.join(uniq))
    uidx = {smi: i for i, smi in enumerate(uniq)}
    # per molecule
    out_mid, out_key, out_bi, out_jp, out_fw, out_n = [], [], [], [], [], []
    for mid, spg in sp.group_by('molecule_id', maintain_order=True):
        if isinstance(mid, tuple):
            mid = mid[0]
        if mid not in class0:
            continue
        rows = [spec_row(r) for r in spg.iter_rows(named=True)]
        bins = []
        for mzs, its, prec, _pol, _ce, _ad in rows:
            m, v = peaks_of(mzs, its, prec)
            bins.append(bin_spec(m, v, prec))
        mg = meta.filter(pl.col('molecule_id') == mid)
        if mg.is_empty():
            continue
        X_rows = X[[uidx[x] for x in mg['cand_smiles'].to_list()]]
        bi, jp, fw, n_sp = molecule_features(rows, X_rows, bins)
        out_mid += mg['molecule_id'].to_list()
        out_key += mg['cand_key'].to_list()
        out_bi.append(bi); out_jp.append(jp); out_fw.append(fw); out_n.append(n_sp)
    if not out_mid:
        continue
    pl.DataFrame({'molecule_id': out_mid, 'cand_key': out_key,
                  'cas9_bi': np.concatenate(out_bi), 'cas9_jepa': np.concatenate(out_jp),
                  'cas9_fwd': np.concatenate(out_fw), 'n_spectra': np.repeat(out_n, [len(b) for b in out_bi]).astype(np.int16)}) \
        .write_parquet(OUT / f'cas9feat_{s:02d}.parquet')
    n_rows_total += len(out_mid)
    print('shard', s, 'rijen', len(out_mid), 'uniek', len(uniq), '|', round(time.monotonic() - t0), 's', flush=True)

print(json.dumps({'rows': n_rows_total, 'seconds': round(time.monotonic() - t0)}))
