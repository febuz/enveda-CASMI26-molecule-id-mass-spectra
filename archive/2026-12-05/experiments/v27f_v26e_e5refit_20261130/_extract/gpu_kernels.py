"""GPU kernels for the CASMI26 pipeline (torch, CUDA), each with a CPU reference and a parity check.

  GpuLibrary.topk      library cosine search: CSR(refs x bins) @ dense(bins x batch), masked, top-k   [fp32]
  entropy_batch        weighted spectral entropy similarity of one query vs K library spectra          [fp64 masses, fp32 sums]
  tanimoto_bits        exact Tanimoto between binary fingerprint matrices via matmul                    [fp32, exact < 2^24]
Precision: masses are compared in float64 (tolerance 0.005-0.01 Da must match numpy decisions exactly);
scores in float32 (same dtype as the scipy reference). RDKit work (parsing, canonicalisation, fragment
hypotheses) stays on CPU processes: it is CPU-only code and dominates fragment cost.
"""
import numpy as np
import torch


class GpuLibrary:
    def __init__(self, LT, ref_pol, device='cuda'):
        L = LT.T.tocsr()                                   # refs x bins
        self.dev = device; self.n = L.shape[0]
        self.L = torch.sparse_csr_tensor(torch.from_numpy(L.indptr.astype(np.int64)), torch.from_numpy(L.indices.astype(np.int64)),
                                         torch.from_numpy(L.data.astype(np.float32)), size=L.shape, device=device)
        self.pol = {p: torch.from_numpy(ref_pol == p).to(device) for p in set(ref_pol.tolist())}

    @torch.no_grad()
    def scores(self, Q):
        """Q: scipy CSR [n, bins] (rows L2-normalised). Returns dense GPU [n, refs] fp32."""
        q = torch.from_numpy(Q.T.toarray().astype(np.float32)).to(self.dev)      # bins x n (dense, small)
        return (self.L @ q).T.contiguous()

    @torch.no_grad()
    def topk(self, Q, pols, keep=None, k=256, batch=128):
        """Per query row: masked scores -> top-k (values desc, indices). Returns numpy arrays [n, k]."""
        vals, idxs = [], []
        for s in range(0, Q.shape[0], batch):
            S = self.scores(Q[s:s+batch])
            for i, p in enumerate(pols[s:s+batch]):
                m = self.pol.get(p)
                if m is None:
                    S[i].zero_(); continue
                S[i].mul_(m if keep is None else (m & keep))
            v, ix = torch.topk(S, min(k, self.n), dim=1, sorted=True)
            vals.append(v.cpu().numpy()); idxs.append(ix.cpu().numpy()); del S
        return np.concatenate(vals), np.concatenate(idxs)


@torch.no_grad()
def entropy_batch(qm, qv, lm, lv, device='cuda'):
    """qm,qv: [P] prepared query (entropy_similarity.prepare); lm,lv: [K, Pmax] prepared library spectra, 0-padded.
    Same matching as entropy_similarity.similarity: nearest library peak per query peak (lower m/z on ties),
    within max(0.01 Da, 10 ppm); one partner per library peak, closest first (lower query index on ties)."""
    if len(qm) == 0:
        return np.zeros(len(lm))
    a = torch.as_tensor(np.asarray(qm, np.float64), device=device); va = torch.as_tensor(np.asarray(qv, np.float64), device=device)
    b = torch.as_tensor(np.asarray(lm, np.float64), device=device); vb = torch.as_tensor(np.asarray(lv, np.float64), device=device)
    K, P = b.shape[0], a.shape[0]
    d = (a[None, :, None]-b[:, None, :]).abs()                                   # K x P x Pmax
    d = torch.where((vb > 0)[:, None, :], d, torch.full_like(d, float('inf')))
    dmin, nn = d.min(dim=2)                                                       # first minimum = lower m/z (sorted)
    ok = dmin <= torch.clamp(a*10e-6, min=.01)[None]
    key = torch.where(ok, dmin+torch.arange(P, device=device, dtype=torch.float64)[None]*1e-12, torch.full_like(dmin, float('inf')))
    best = torch.full((K, b.shape[1]), float('inf'), dtype=torch.float64, device=device).scatter_reduce(1, nn, key, 'amin')
    chosen = ok & (key == best.gather(1, nn))
    x = va[None].expand(K, P); y = vb.gather(1, nn); s = x+y
    f = torch.where(chosen, s*torch.log2(s)-x*torch.log2(x)-torch.where(y > 0, y*torch.log2(y), torch.zeros_like(y)), torch.zeros_like(s))
    return torch.clamp(f.sum(1)/2, 0., 1.).cpu().numpy()


@torch.no_grad()
def tanimoto_bits(A, B, device='cuda'):
    """A [n, bits], B [m, bits] in {0,1} -> exact Tanimoto [n, m] (RDKit definition; 0 when both empty)."""
    a = torch.as_tensor(A, dtype=torch.float32, device=device); b = torch.as_tensor(B, dtype=torch.float32, device=device)
    inter = a@b.T; union = a.sum(1, keepdim=True)+b.sum(1)[None]-inter
    return torch.where(union > 0, inter/union, torch.zeros_like(inter)).cpu().numpy()


def parity_report(LT, ref_pol, Qs, pols, ent_lib, ent_query, fps, device='cuda'):
    """CPU reference vs GPU on given inputs. Returns dict of max deviations / set agreements (no thresholds applied)."""
    import entropy_similarity as es
    g = GpuLibrary(LT, ref_pol, device); out = {}
    v, ix = g.topk(Qs, pols, k=256)
    agree, maxdiff = [], 0.
    for i in range(Qs.shape[0]):
        raw = (Qs[i]@LT).toarray().ravel(); m = ref_pol == pols[i]; sc = np.where(m, raw, 0.)
        ref = np.argpartition(sc, -256)[-256:]; agree.append(len(set(ref[sc[ref] > 0]) & set(ix[i][v[i] > 0]))/max(1, (sc[ref] > 0).sum()))
        maxdiff = max(maxdiff, float(np.abs(sc[ix[i]]-v[i]).max()))
    out['library_topk_set_agreement_min'] = float(min(agree)); out['library_score_max_abs_diff'] = maxdiff
    (qm, qv), (lm, lv) = ent_query, ent_lib
    gpu_e = entropy_batch(qm, qv, lm, lv, device)
    cpu_e = np.array([es.similarity(qm, qv, lm[k][lv[k] > 0], lv[k][lv[k] > 0]) for k in range(len(lm))])
    out['entropy_max_abs_diff'] = float(np.abs(gpu_e-cpu_e).max())
    from rdkit import DataStructs
    A, B, bvA, bvB = fps
    cpu_t = np.array([DataStructs.BulkTanimotoSimilarity(x, bvB) for x in bvA])
    out['tanimoto_max_abs_diff'] = float(np.abs(tanimoto_bits(A, B, device)-cpu_t).max())
    return out
