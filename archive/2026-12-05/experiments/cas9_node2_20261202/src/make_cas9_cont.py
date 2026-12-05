"""Generate cas9_pilot_cont.py (continuation / reinforcement round) from cas9_pilot_ddp.py by anchored string replacement (Claude 30-11).
The live training scripts are never edited. Every anchor must occur EXACTLY once, otherwise generation aborts.
Added behaviour (all env-driven; the generated script is for continuation rounds only):
  CAS9_CONT_FROM=<dir>   start from the finished main run: CAS9_CONT_SRC=last (resume_bienc.pt 'model', default) or best (out/cas9.pt)
  CAS9_CONT_LR=0.3       peak-LR factor of the fresh cosine (800/1000-step re-ramp, then cosine over CAS9_EPOCHS extra epochs)
  CAS9_EMA_DECAY=0.9995  EMA of the weights (rank 0); every epoch BOTH raw and EMA are scored on dev_sel, the better one is kept
  CAS9_MINE=1 / CAS9_MINE_EVERY=2   hard blocks mined from the CURRENT encoder (same-formula molecules that sit closest in embedding space)
  CAS9_LW_W=0.3 / CAS9_LW_K=31      listwise loss over [truth + K same-formula candidates] (closes the train/eval gap)
Stops after the BiEnc stage: writes out/cas9.pt (best of raw/EMA by dev_sel), cas9_last.pt, cas9_ema.pt and cont_history.json.
It does NOT run the forward-MS2 stage and does NOT touch blind_test: out-of-sample gates run separately (cas9_pool_test.py + gate_round.py).
"""
import sys
from pathlib import Path
S = Path(__file__).resolve().parent
src = (S / 'cas9_pilot_ddp.py').read_text()


def rep(old, new, where):
    global src
    n = src.count(old)
    assert n == 1, f'anchor [{where}] occurs {n}x (expected 1)'
    src = src.replace(old, new)


rep("assert 'pandas' not in sys.modules\n# ---- data-parallel",
    "assert 'pandas' not in sys.modules\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\nimport cas9_cont_lib as CL\n# ---- data-parallel", 'import')

rep("opt_b = torch.optim.AdamW(bienc.parameters(), lr=CAS9_CFG['lr'], weight_decay=0.05, betas=(0.9, 0.98))",
    "opt_b = torch.optim.AdamW(bienc.parameters(), lr=CAS9_CFG['lr'] * float(os.environ.get('CAS9_CONT_LR', '1.0')), weight_decay=float(os.environ.get('CAS9_WD', '0.05')), betas=(0.9, 0.98))", 'lr')

CONT_BLOCK = '''
# ---------------- CONTINUATION (30-11): start weights, EMA, mined hard blocks, listwise loss ----------------
from collections import defaultdict
CONT_FROM = os.environ.get('CAS9_CONT_FROM'); assert CONT_FROM, 'cas9_pilot_cont.py needs CAS9_CONT_FROM=<finished main run dir>'
LW_W = float(os.environ.get('CAS9_LW_W', '0.3')); LW_K = int(os.environ.get('CAS9_LW_K', '31'))
MINE_ON = os.environ.get('CAS9_MINE', '1') == '1'; MINE_EVERY = int(os.environ.get('CAS9_MINE_EVERY', '2'))
ID_POW = float(os.environ.get('CAS9_ID_POW', '1.0')); LS = float(os.environ.get('CAS9_LS', '0.0')); FPDROP = float(os.environ.get('CAS9_FPDROP', '0.0')); PEAKDROP = float(os.environ.get('CAS9_PEAKDROP', '0.0'))
print(f'[CONT] regularisation: id_pow={ID_POW} label_smooth={LS} fp_bit_dropout={FPDROP} peak_dropout={PEAKDROP} wd={os.environ.get("CAS9_WD", "0.05")}', flush=True)
ema = CL.EMA(bienc, float(os.environ.get('CAS9_EMA_DECAY', '0.9995')))
if _ck is None:   # fresh continuation (a crash of THIS run resumes through the ordinary per-epoch checkpoint above)
    _src = os.environ.get('CAS9_CONT_SRC', 'last')
    if _src == 'last':
        _w = load_ckpt(Path(CONT_FROM) / 'resume_bienc.pt'); assert _w is not None and 'model' in _w, f'no resume_bienc.pt in {CONT_FROM}'; _wsd = _w['model']; _wsrc = f"resume_bienc.pt ep {_w['ep']}"
    else:
        _wsd = torch.load(Path(CONT_FROM) / 'out' / 'cas9.pt', map_location='cpu', weights_only=True); _wsrc = 'out/cas9.pt (best dev_sel)'
    bienc.load_state_dict(_wsd)
    best_b_mrr = quick_eval_bienc(bienc, dev_mon); best_b_sd = {k: v.detach().float().cpu().clone() for k, v in bienc.state_dict().items()}; START_B = 1
    WARM_S0 = 0   # re-ramp the LR from zero: AdamW moments start empty
    ema = CL.EMA(bienc, ema.decay)
    print(f'[CONT] start weights {_wsrc} dev_sel={best_b_mrr:.5f} | lr x{os.environ.get("CAS9_CONT_LR", "1.0")} | EMA {ema.decay} | mine={MINE_ON}/{MINE_EVERY} | listwise W={LW_W} K={LW_K}', flush=True)
elif 'ema' in _ck:
    ema.load_state_dict(_ck['ema'])
_tm = target[tr_idx]; _o = np.argsort(_tm, kind='stable'); _u, _st = np.unique(_tm[_o], return_index=True)
TR_ROWS_BY_MOL = dict(zip(_u.tolist(), np.split(tr_idx[_o], _st[1:])))
HARD_SET = set(hard_formulas); MINED_FLAT = None

@torch.inference_mode()
def mine_hard_flat(seed_ep):
    """Rank 0 only. Embed the train molecules of the hard formulas with the CURRENT encoder, build blocks of the 8 nearest same-formula
    molecules (the isomers the model confuses), and take one random spectrum per molecule -> flat row list (blocks of 8 consecutive)."""
    bienc.eval(); rng = np.random.default_rng(seed_ep)
    mols = np.array([m for m in TR_ROWS_BY_MOL if formula[m] in HARD_SET], np.int64)
    Z = []
    for s_ in range(0, len(mols), 4096):
        with torch.autocast('cuda', dtype=AMP_DTYPE):
            Z.append(F.normalize(bienc.encode_mol(mol_vec_gpu(torch.from_numpy(mols[s_:s_ + 4096]).to(DEV))).float(), dim=-1).cpu())
    Z = torch.cat(Z); by_f = defaultdict(list)
    for i, m in enumerate(mols):
        by_f[formula[m]].append(i)
    blocks = []
    for f_, ix_ in by_f.items():
        if len(ix_) >= 2:
            blocks += CL.confuser_blocks(mols[ix_], Z[ix_], block=8, rng=rng)
    rng.shuffle(blocks)
    flat = np.concatenate([np.array([rng.choice(TR_ROWS_BY_MOL[int(m)]) for m in b_], np.int64) for b_ in blocks if len(b_) >= 2])
    print(f'[MINE] {len(mols)} hard-formula train molecules -> {len(blocks)} confuser blocks, {len(flat)} spectra', flush=True)
    return flat
'''
rep("MAX_STEPS = int(os.environ.get('CAS9_MAX_STEPS', '0'))\n", CONT_BLOCK + "MAX_STEPS = int(os.environ.get('CAS9_MAX_STEPS', '0'))\n", 'cont-block')

rep("    hard_flat = np.concatenate(hard_blocks) if hard_blocks else np.array([], dtype=np.int64)",
    "    hard_flat = MINED_FLAT if MINED_FLAT is not None else (np.concatenate(hard_blocks) if hard_blocks else np.array([], dtype=np.int64))", 'sampler')

rep("    bienc.train()\n    batches = sample_hard_isomer_epoch(",
    """    if MINE_ON and (MINED_FLAT is None or (ep - 1) % MINE_EVERY == 0):   # rank 0 mines, everybody receives the SAME list (bf16 numerics differ per GPU -> never mine per rank)
        _mf = mine_hard_flat(777 + ep) if RANK == 0 else None
        if WORLD > 1:
            _ob = [_mf]; dist.broadcast_object_list(_ob, src=0); _mf = _ob[0]
        MINED_FLAT = _mf
    bienc.train()
    batches = sample_hard_isomer_epoch(""", 'mine-call')

rep("            loss = loss_clip / WORLD + 0.30 * loss_jepa + W_FP * loss_fp   # CLIP is identical on every rank -> 1/W; grads are then all_reduce(SUM)\n",
    """            if LW_W > 0:   # listwise CE over [truth + K same-formula candidates]; shard-local like jepa -> weight n_l/n_tot
                _rl = np.random.default_rng((ep * 100003 + nb) * 8 + RANK)
                _cl = [CL.sample_group_cands(groups[formula[int(t_)]], int(t_), LW_K, _rl) for t_ in target[ixl]]
                _ci = np.zeros((n_l, LW_K + 1), np.int64); _vl = np.zeros((n_l, LW_K + 1), bool)
                for _r_, _c_ in enumerate(_cl):
                    _ci[_r_, :len(_c_)] = _c_; _vl[_r_, :len(_c_)] = True
                _u2, _inv2 = torch.unique(torch.from_numpy(_ci).to(DEV).reshape(-1), return_inverse=True)
                _zc = bienc.encode_mol(mol_vec_gpu(_u2))[_inv2].view(n_l, LW_K + 1, -1)
                loss_lw = CL.listwise_loss(z_s_loc, _zc, torch.from_numpy(_vl).to(DEV), scale) * (n_l / n_tot)
            else:
                loss_lw = z_s_loc.new_zeros(())
            loss = loss_clip / WORLD + 0.30 * loss_jepa + W_FP * loss_fp + LW_W * loss_lw   # CLIP is identical on every rank -> 1/W; grads are then all_reduce(SUM)
""", 'loss')

rep("        sched_b.step()\n        loss_sum += ", "        sched_b.step()\n        if RANK == 0:\n            ema.update(bienc)\n        loss_sum += ", 'ema-update')

rep("    dev_mrr = quick_eval_bienc(bienc, dev_mon)\n    tr_mrr = quick_eval_bienc(bienc, tr_mon)\n",
    """    dev_raw = quick_eval_bienc(bienc, dev_mon)
    with ema.swap(bienc):
        dev_ema = quick_eval_bienc(bienc, dev_mon)
    _use_ema = dev_ema > dev_raw; dev_mrr = max(dev_raw, dev_ema)
    tr_mrr = quick_eval_bienc(bienc, tr_mon)   # raw model
""", 'eval')

rep("    b_hist.append(rec)\n", "    rec.update({'dev_raw': round(dev_raw, 5), 'dev_ema': round(dev_ema, 5), 'sel': 'ema' if _use_ema else 'raw'}); b_hist.append(rec)\n    print(f'[CONT] ep={ep} dev_raw={dev_raw:.5f} dev_ema={dev_ema:.5f} -> candidate {rec[\"sel\"]}', flush=True)\n", 'hist')

rep("        best_b_sd = {k: v.detach().float().cpu().clone() for k, v in bienc.state_dict().items()}\n        OUT.mkdir",
    "        best_b_sd = ema.weights() if _use_ema else {k: v.detach().float().cpu().clone() for k, v in bienc.state_dict().items()}\n        OUT.mkdir", 'best-sd')

rep("'scaler': scaler_b.state_dict(), 'best_mrr': best_b_mrr,", "'scaler': scaler_b.state_dict(), 'ema': ema.state_dict(), 'best_mrr': best_b_mrr,", 'ckpt-ema')

rep("torch.save(best_b_sd, OUT / 'cas9.pt')\n",
    """torch.save(best_b_sd, OUT / 'cas9.pt')
torch.save({k: v.detach().float().cpu() for k, v in bienc.state_dict().items()}, OUT / 'cas9_last.pt'); torch.save(ema.weights(), OUT / 'cas9_ema.pt')
(OUT / 'cont_history.json').write_text(json.dumps({'hist': b_hist, 'best_dev_sel': best_b_mrr, 'env': {k: v for k, v in os.environ.items() if k.startswith(('CAS9_', 'P57T_'))}}, indent=1))
print(f'[CONT] done: best dev_sel={best_b_mrr:.5f}; wrote cas9.pt (best raw/EMA), cas9_last.pt, cas9_ema.pt, cont_history.json. Forward/blind stages skipped by design.', flush=True)
sys.exit(0)
""", 'final')

rep("perm_rand = rng.permutation(np.r_[tr_idx, np.repeat(tr_tims, max(TIMS_W - 1, 0))])[:len(tr_idx)]",
    "_pool = np.r_[tr_idx, np.repeat(tr_tims, max(TIMS_W - 1, 0))]; perm_rand = CL.balanced_draw(rng, _pool, target[_pool], ID_POW, len(tr_idx)) if ID_POW < 1.0 else rng.permutation(_pool)[:len(tr_idx)]", 'id-balanced')
rep("loss_clip = F.cross_entropy(logits_s2m, inv_idx)", "loss_clip = F.cross_entropy(logits_s2m, inv_idx, label_smoothing=LS)", 'label-smoothing')
rep("z_m_u = bienc.encode_mol(mol_vec_gpu(u_t))", "z_m_u = bienc.encode_mol(CL.fp_bit_dropout(mol_vec_gpu(u_t), FPDROP, NBITS_R2 + NBITS_R3 + NBITS_MACCS, ep * 100003 + nb))", 'fp-dropout')
rep("        m_b, v_b = bruker_aug(m_b, v_b, p_b, torch.from_numpy(TIMS[ixl]).to(DEV))   # P57T\n",
    "        m_b, v_b = bruker_aug(m_b, v_b, p_b, torch.from_numpy(TIMS[ixl]).to(DEV))   # P57T\n        v_b = CL.peak_dropout(v_b, PEAKDROP)\n", 'peak-dropout')

out = S / 'cas9_pilot_cont.py'
out.write_text('# GENERATED by make_cas9_cont.py from cas9_pilot_ddp.py - do not edit; edit the generator.\n' + src)
print('wrote', out, len(src.splitlines()), 'lines')
