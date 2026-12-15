"""Rekenkundige onderbouwing van het trainingsplan voor CASPER op 4x RTX 4000 Ada + EPYC 9254.

Alleen rekenwerk (stdlib). Alles hangt van de aannames bovenaan af en is [A]; er is niets gemeten.
Gebruik: python3 -I compute_4x4000ada.py
Bronnen voor de hardware: NVIDIA-datasheet (20 GB GDDR6, 360 GB/s, FP32 26,7 TFLOPS, PCIe 4.0 x16,
130 W; tensor-piek 327,6 of 427,6 TFLOPS in twee bronnen, ongespecificeerd) en AMD/WikiChip/technical.city
(EPYC 9254: 24 kernen, 48 threads, 2,9 GHz basis, PCIe 5.0 met 128 banen, 460,8 GB/s geheugenbandbreedte).
"""
GPUS, VRAM = 4, 20e9
USABLE = 0.90 * VRAM                    # CUDA-context en fragmentatie
PCIE_GBS = 20e9                         # effectieve PCIe 4.0 x16 per richting (aanname; meten met nccl-tests)
# 327,6 TFLOPS is waarschijnlijk FP8 met sparsity (niet bevestigd): dicht FP8 = 163,8, dicht BF16 = 81,9 ("hoog").
# "laag" is de helft daarvan (bijvoorbeeld halve snelheid bij FP32-accumulatie). Meten met een matmul-benchmark.
PEAK = {"laag": 41e12, "hoog": 82e12}
MFU = (0.25, 0.40)
GRID = [(pk, m, PEAK[pk] * m) for pk in PEAK for m in MFU]      # effectieve FLOP/s per GPU

def P(L, d): return 12 * L * d * d     # parameters per transformer (ff-factor 4), zonder embeddings

print("== 1. parameterbudget (hoofdstuk 8.1)")
towers = {"E_s": (12, 1280), "E_c": (12, 1280), "R": (16, 1536)}
tot = 75e6
for k, (L, d) in towers.items():
    print(f"   {k}: L={L} d={d} -> {P(L,d)/1e6:7.1f} M"); tot += P(L, d)
print(f"   totaal incl. 75 M embeddings/koppen: {tot/1e9:.3f} B")

print("\n== 2. geheugen per GPU (AdamW, bf16 + fp32 master: 16 B/parameter)")
for nm, p in (("E_s (236 M)", P(12,1280)), ("E_c (236 M)", P(12,1280)), ("E_s+E_c", 2*P(12,1280)),
              ("R (453 M)", P(16,1536)), ("alles 1,0 B", 1.0e9)):
    st = 16 * p
    print(f"   {nm:12s} toestanden {st/1e9:5.2f} GB | DDP past ({st/1e9:5.2f} < {USABLE/1e9:.0f} GB, rest voor activaties): "
          f"{'ja' if st < 0.6 * USABLE else 'nee'} | FSDP over 4 GPU: {st/GPUS/1e9:4.2f} GB per GPU")
def act_bytes(S, b, d, L):             # FlashAttention, volledige checkpointing: 2*S*b*d per laag + 1 laag herberekend (34*S*b*d)
    return L * 2 * S * b * d + 34 * S * b * d
print("   maximale micro-batch (sequenties) per GPU bij checkpointing, na aftrek van toestanden:")
for nm, p, L, d, S in (("E_s S=64", P(12,1280), 12, 1280, 64), ("E_s S=128", P(12,1280), 12, 1280, 128),
                       ("E_c S=64", P(12,1280), 12, 1280, 64), ("R K=250", P(16,1536), 16, 1536, 250)):
    free = USABLE - 16 * p
    b = int(free // act_bytes(S, 1, d, L))
    print(f"   {nm:10s} vrij {free/1e9:5.1f} GB -> ~{b:6d} sequenties per GPU ({b*S:8d} tokens)")

print("\n== 3. rekenkracht: tokens/s en tokens per epoch")
print("   F_eff per GPU (piek x MFU):", ", ".join(f"{f/1e12:.1f}" for _, _, f in GRID), "TFLOPS")
N_TRAIN, MEAN_PEAKS_CAP100, MEAN_PEAKS = 2_539_608, 1.326e8 / 2_539_608, 4.018e8 / 2_539_608
D_ALL, D_CAP = 4.018e8, 1.326e8
print(f"   gemiddeld {MEAN_PEAKS:.1f} pieken/spectrum, met cap 100: {MEAN_PEAKS_CAP100:.1f}")
for _, m, f in GRID[:4]:
    pass
print("   doorvoer 236 M-toren (6*P FLOP/token) per GPU en voor 4 GPU's:")
for pk, m, f in GRID:
    r = f / (6 * P(12,1280)); print(f"     {pk[:5]:5s} MFU {m:.2f}: {r:8.0f} tok/s/GPU -> {GPUS*r:9.0f} tok/s totaal -> {GPUS*r/64:7.0f} spectra/s (64 tok)")

print("\n== 4. trainingstijd (6*P*D FLOP; checkpointing +33 %: 8*P*D). Eén toren of het geheel")
def days(flops, f): return flops / (GPUS * f) / 86400
rows = [("20 M (L6 d512)", P(6,512)), ("60 M (L8 d768)", P(8,768)), ("236 M (L12 d1280)", P(12,1280)),
        ("1,0 B (alles)", 1.0e9)]
print("   (a) schaalladder: 4 epochs over alle pieken (D=1,6e9 token-passes), zonder/met checkpointing")
for nm, p in rows:
    D = 4 * D_ALL
    lo = days(6 * p * D, GRID[3][2]); hi = days(8 * p * D, GRID[0][2])
    print(f"     {nm:18s} {6*p*D:9.2e} FLOP: {lo*24:7.1f} h (best case) .. {hi*24:7.1f} h (worst case)")
print("   (b) Chinchilla D=20P voor 1 B (2,0e10 tokens), 6*P*D:")
fl = 6 * 1.0e9 * 2.0e10
for pk, m, f in GRID: print(f"     {pk[:5]:5s} MFU {m:.2f}: {fl:.2e} FLOP = {days(fl,f):6.1f} dagen")
print("   (c) beschikbare data x herhalingen voor 1 B: dagen (6*P*D, MFU 0,40 hoog / 0,25 laag)")
for src, D in (("train, alle pieken 4,0e8", D_ALL), ("train, cap 100: 1,3e8", D_CAP), ("witte open: 1,3e8 (aanname)", 1.28e8)):
    for ep in (4, 10):
        fl = 6 * 1.0e9 * D * ep
        print(f"     {src:30s} {ep:2d} epochs: {fl:.2e} FLOP = {days(fl,GRID[3][2]):5.1f} .. {days(fl,GRID[0][2]):5.1f} dagen")

print("\n== 5. data-gedreven grootte (Chinchilla omgekeerd: P_opt = D/20)")
for src, D in (("alle pieken", D_ALL), ("cap 100", D_CAP), ("witte open (aanname)", 1.28e8)):
    print(f"   {src:22s} D={D:.2e} -> P_opt = {D/20/1e6:5.1f} M parameters (1 B is {1e9/(D/20):5.0f}x te groot)")

print("\n== 6. communicatie (FSDP: 3 x 2 B x P per stap, (n-1)/n; DDP: alleen gradient-allreduce 2 x 2 B x P)")
for nm, p, mode in (("1,0 B FSDP", 1.0e9, "fsdp"), ("453 M DDP", P(16,1536), "ddp"), ("236 M DDP", P(12,1280), "ddp")):
    byt = (3 * 2 * p if mode == "fsdp" else 2 * 2 * p) * (GPUS - 1) / GPUS
    print(f"   {nm:11s} {byt/1e9:5.2f} GB per GPU per stap -> {byt/PCIE_GBS:5.2f} s bij {PCIE_GBS/1e9:.0f} GB/s")
tok_step = 262_144
f_lo, f_hi = GRID[0][2], GRID[3][2]
print(f"   rekentijd per stap bij {tok_step} tokens, 1 B: {6*1.0e9*tok_step/(GPUS*f_hi):5.1f} .. {6*1.0e9*tok_step/(GPUS*f_lo):5.1f} s")
print("   => met gradient-accumulatie (communicatie 1x per stap) is PCIe-verkeer < 10 % van de staptijd,")
print("      mits P2P over PCIe werkt: meten met `nccl-tests all_reduce_perf` en `p2pBandwidthLatencyTest`.")

print("\n== 7. host (EPYC 9254, 24 kernen)")
spectra_s = GPUS * GRID[3][2] / (6 * P(12,1280)) / 64
print(f"   benodigde voorverwerking: tot {spectra_s:,.0f} spectra/s; per kern {spectra_s/24:,.0f}/s over 24 kernen (voorgetokeniseerd).")
for nm, n_peaks, per in (("train alle pieken (mz f32 + int f16)", D_ALL, 6), ("train cap 100", D_CAP, 6)):
    print(f"   {nm}: {n_peaks*per/1e9:4.2f} GB in RAM")
print("   structuurzijde: 90,4 M-structuur-index met sleutels 4,9 GB; fp16-inbeddingen 46,3 / 92,6 / 185,1 GB bij d=256/512/1024")

print("\n== 8. totaal per fase van het plan (best = 6*P*D bij hoog/MFU 0,40; slecht = 8*P*D bij laag/MFU 0,25)")
def span(flops): return days(flops, GRID[3][2]) * 24, days(flops * 8 / 6, GRID[0][2]) * 24      # uren
LISTS, K = 275_810, 250
ladder = sum(6 * p * 4 * D_ALL for _, p in rows[:3])
print(f"   F1 schaalladder 20/60/236 M, 4 epochs, 1 run elk:       {ladder:.2e} FLOP = {span(ladder)[0]:6.1f} .. {span(ladder)[1]:6.1f} u")
tw = 6 * P(12,1280) * 4 * D_ALL * 4
print(f"   F2 E_s en E_c elk 5-voudig out-of-fold (x4 = 5 x 0,8):  {2*tw:.2e} FLOP = {span(2*tw)[0]:6.1f} .. {span(2*tw)[1]:6.1f} u")
rk = 6 * P(16,1536) * LISTS * K * 10
print(f"   F3 ranker R, {LISTS:,} lijsten x {K} kandidaten, 10 ep:  {rk:.2e} FLOP = {span(rk)[0]:6.1f} .. {span(rk)[1]:6.1f} u (eenmalig, op OOF-kenmerken)")
for ep in (4, 10):
    j = 6 * 1.0e9 * D_ALL * ep
    print(f"   F4 gezamenlijke 1 B-training (FSDP), {ep:2d} epochs alle pieken: {j:.2e} FLOP = {span(j)[0]:6.1f} .. {span(j)[1]:6.1f} u")
tot = ladder + 2 * tw + rk + 6 * 1.0e9 * D_ALL * 4
print(f"   F1-F4 samen (met 4 epochs voor F4):                      {tot:.2e} FLOP = {span(tot)[0]/24:5.1f} .. {span(tot)[1]/24:5.1f} dagen")
sd, n = 0.111, 4499
print(f"\n== 9. kleinste detecteerbare MRR-verschil (MDD, 80 % power, tweezijdig alfa 0,05: 2,80*SD_d/sqrt(n), SD_d {sd}) n=276: {2.8*sd/276**.5:.4f}, n={n}: {2.8*sd/n**.5:.4f}, n=20000: {2.8*sd/20000**.5:.4f}")
print("\n== 10. wat 0,80 vraagt per klasse: vereiste MRR in klasse 3 = (0,80 - f12*m12)/(1 - f12)")
print("   f12 (aandeel klasse 1+2)   m12=0,80  m12=0,90  m12=1,00")
for f in (0.60, 0.65, 0.70):
    print(f"   {f:.2f}                       " + "   ".join(f"{(0.80 - f*m)/(1-f):7.3f}" for m in (0.80, 0.90, 1.00)))
