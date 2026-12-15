"""Reproduceert alle afgeleide getallen in CASPER_1BN_technische_paper.md.

Invoer: ranks.csv en methods.csv uit tanakaai24/casmi26-local-cv-790 (CC BY-SA 4.0).
Overige constanten zijn gemeten op node2 (train.parquet) en staan hieronder met bron.
Alleen standaardbibliotheek:  python3 -I technische_getallen.py DIR
"""
import csv, math, sys
from statistics import NormalDist, mean, pstdev
from pathlib import Path

D = Path(sys.argv[1])
N = NormalDist()

# --- (1) nulverwachting H_n / n
def Hn(n): return sum(1.0 / k for k in range(1, n + 1))
print("== null-MRR bij uniforme rangschikking, truth aanwezig: H_n/n")
for n in (10, 25, 50, 250): print(f"   n={n:4d}  {Hn(n)/n:.4f}")

# --- (2) empirische RR-spreiding uit hun 790 moleculen
ranks = list(csv.DictReader(open(D / "ranks.csv")))
names = [c for c in ranks[0] if c != "molecule_id"]
rr = {m: [(1.0 / int(r[m])) if int(r[m]) > 0 else 0.0 for r in ranks] for m in names}
n_all = len(ranks)
s = {m: pstdev(rr[m]) for m in names}
print(f"\n== RR-spreiding per molecuul (n={n_all}, hun set, niet-timsTOF)")
print(f"   MRR   : {min(mean(v) for v in rr.values()):.3f} .. {max(mean(v) for v in rr.values()):.3f}")
print(f"   s (SD): {min(s.values()):.3f} .. {max(s.values()):.3f}   gemiddeld {mean(s.values()):.3f}")
s_bar = mean(s.values())
print("   SE(MRR) = s/sqrt(n):")
for n in (124, 276, 400, 680, 790):
    print(f"      n={n:4d}  SE = {s_bar/math.sqrt(n):.4f}")

# --- (3) gepaarde verschillen: kleinste detecteerbare verschil (80% power, alpha .05 tweezijdig)
def paired(a, b):
    d = [x - y for x, y in zip(rr[a], rr[b])]
    return mean(d), pstdev(d)
print("\n== gepaarde verschillen tussen varianten (hun zeven 'pairs')")
pairs = [("FC", "FCP"), ("FCP", "F5P"), ("F5P", "ODP"), ("J", "J10"), ("J", "A"), ("C5P", "H"), ("H", "D6")]
sd_pairs = []
for a, b in pairs:
    m, sd = paired(a, b); sd_pairs.append(sd)
    print(f"   {a:>3s}->{b:<3s}  dMRR={m:+.4f}  SD_d={sd:.3f}  SE@790={sd/math.sqrt(n_all):.4f}")
sd_p = mean(sd_pairs); z = N.inv_cdf(0.975) + N.inv_cdf(0.80)
print(f"   gemiddelde SD_d = {sd_p:.3f};  MDD = (1,96+0,84)*SD_d/sqrt(n)")
for n in (124, 276, 680, 790):
    print(f"      n={n:4d}  MDD = {z*sd_p/math.sqrt(n):.4f}")

# --- (4) winner's curse: E[max van K standaardnormalen] door numerieke integratie
def emax(K, lo=-9.0, hi=9.0, steps=60000):
    h = (hi - lo) / steps; tot = 0.0
    for i in range(steps + 1):
        x = lo + i * h; w = 0.5 if i in (0, steps) else 1.0
        tot += w * x * K * N.pdf(x) * N.cdf(x) ** (K - 1)
    return tot * h
print("\n== E[max_K Z] (onafhankelijke, gelijk-goede inzendingen)")
sig_pub = s_bar / math.sqrt(124)
for K in (7, 16, 101, 1000, 262000):
    e = emax(K); print(f"   K={K:7d}  E[max]={e:.3f}   x sigma_pub({sig_pub:.4f}) = +{e*sig_pub:.3f} MRR")

# --- (5) parameters en schaal
def params(L, d, ff=4): return L * (4 * d * d + 2 * ff * d * d)   # attn 4d^2 + mlp 2*ff*d^2
print("\n== parameteraantallen (12 L d^2 bij ff=4)")
alloc = [("spectrumtoren E_s", 12, 1280), ("kandidaattoren E_c", 12, 1280), ("lijst-ranker R", 16, 1536)]
tot = 0
for nm, L, d in alloc:
    p = params(L, d); tot += p; print(f"   {nm:20s} L={L:2d} d={d:4d}  {p/1e6:7.1f} M")
emb = 75e6; print(f"   embeddings/koppen (aanname) {emb/1e6:7.1f} M\n   totaal {(tot+emb)/1e9:.3f} B")
print("\n== data tegenover rekenoptimaal (regel D ~ 20 P, Hoffmann et al. 2022)")
P = tot + emb; D_opt = 20 * P
for lab, toks in (("train.parquet, alle pieken", 4.0181e8), ("idem, max 100 pieken/spectrum", 1.3258e8), ("machalx: 2,54 M spectra x 100", 2.54e8)):
    print(f"   {lab:34s} {toks:.3e} tokens  -> {D_opt/toks:6.1f}x tekort t.o.v. {D_opt:.2e}")

# --- (6) indexgrootte
print("\n== kandidaatindex (90,4 M structuren: Ali en Elias, writeup 768094)")
M = 90.4e6
print(f"   sleutels  (14 B metric_key + 8 B massa + 32 B rep_key) = {M*54/1e9:6.1f} GB")
for d in (256, 512, 1024):
    print(f"   embeddings fp16, d={d:4d}                              = {M*d*2/1e9:6.1f} GB")
print(f"   train.parquet: 3.033 MB/4.0181e8 pieken = {3033.3e6/4.0181e8:.2f} B/piek gecomprimeerd (16 B ruw)")

# --- (7) exacte kritieke waarden Spearman (geen gelijke rangen), permutatieverdeling
from itertools import permutations
def exact_crit(n, alpha=0.05):
    rhos = []
    base = list(range(1, n + 1))
    for p in permutations(base):
        d2 = sum((a - b) ** 2 for a, b in zip(base, p))
        rhos.append(1 - 6 * d2 / (n * (n * n - 1)))
    rhos.sort(reverse=True); tot = len(rhos)
    best = None
    for r in sorted(set(abs(x) for x in rhos)):
        pval = sum(1 for x in rhos if abs(x) >= r - 1e-12) / tot
        if pval <= alpha: best = (r, pval); break
    return best
print("\n== exacte kritieke Spearman-waarden (tweezijdig, alpha=0,05)")
for n in (5, 6, 7, 8):
    r, pv = exact_crit(n); print(f"   n={n}  |rho| >= {r:.3f}  (exacte p = {pv:.4f})")

# --- (8) gevoeligheid van een verwisseling op rang r, en een stand-in voor 1/r-sprongen
print("\n== effect op verwachte reward van een verwisseling van twee buren op rang r en r+1")
for r in (1, 2, 3, 5, 10, 24):
    print(f"   r={r:2d}  gewicht 1/(r(r+1)) = {1/(r*(r+1)):.4f}")
print(f"   Een molecuul van mis naar rang 1 op n=124: +{1/124:.5f}; van rang 2 naar 1: +{0.5/124:.5f}")

# --- (9) float32 en indexvenster
print("\n== getalprecisie en massavenster")
print(f"   float32 relatieve precisie 2^-24 = {2**-24*1e6:.3f} ppm (halve ulp: {2**-25*1e6:.3f} ppm)")
Nidx, lo, hi = 90.4e6, 140.0, 1300.0
for Mz, ppm in ((350, 10), (350, 5), (800, 10)):
    w = 2 * ppm * Mz * 1e-6
    print(f"   venster bij M={Mz} Da, +-{ppm} ppm: breedte {w*1e3:.1f} mDa; uniform: {Nidx/(hi-lo)*w:.0f} kandidaten")
print(f"   zoekdiepte binaire zoek op 90,4 M: log2 = {math.log2(Nidx):.1f} vergelijkingen")
print(f"   per query ~ 250 kandidaten x 50 tokens x 2*235,9M = {250*50*2*235.9e6/1e12:.2f} TFLOP (zonder vooraf berekende embeddings)")

# --- (10) drempel 0,100 en Pearson-p voor onze set V (r=0,944, n=5, df=3: gesloten vorm)
print("\n== nulverwachting en Pearson")
for n in (42, 43, 44, 45): print(f"   H_{n}/{n} = {Hn(n)/n:.4f}")
r_, n_ = 0.944, 5; df = n_ - 2; t = r_ * math.sqrt(df) / math.sqrt(1 - r_ ** 2)
x = t / math.sqrt(3); cdf = 0.5 + (x / (1 + x * x) + math.atan(x)) / math.pi
print(f"   Pearson r={r_} n={n_}: t={t:.3f}, tweezijdige p={2*(1-cdf):.4f}; kritiek |r|={3.182/math.sqrt(3.182**2+df):.3f}")

# --- (11) gap publiek -> privé voor inzendingen afgeleid van de publieke ~0,53-stack
meth = {r["method"]: r for r in csv.DictReader(open(D / "methods.csv"))}
rows = [("japanopendatalab (119e)  [B 768230]", 0.535, 0.399),
        ("wuliaokaola, beste fusie [B 768161]", 0.569, 0.427),
        ("tanakaai24, variant J    [M methods.csv]", float(meth["J"]["public_mrr"]), float(meth["J"]["private_mrr"])),
        ("tanakaai24, variant A    [M methods.csv]", float(meth["A"]["public_mrr"]), float(meth["A"]["private_mrr"])),
        ("dit team, TB531          [M Kaggle]", 0.531, 0.364)]
print("\n== gap publiek->privé, inzendingen afgeleid van de publieke 0,53-stack")
gaps = []
for nm, pu, pr in rows:
    gaps.append(pu - pr); print(f"   {nm:42s} {pu:.3f} -> {pr:.3f}  gap {pu-pr:.3f}")
team_gaps = [gaps[0], gaps[1], (gaps[2] + gaps[3]) / 2, gaps[4]]       # tanakaai24 telt als één team
print(f"   4 onafhankelijke teams: gemiddeld {mean(team_gaps):.3f}, bereik {min(team_gaps):.3f}-{max(team_gaps):.3f}")
print(f"   model (par. 5.5): K=1000 +{emax(1000)*sig_pub:.3f} .. K=262000 +{emax(262000)*sig_pub:.3f}")

# --- (12) boekhouding van de licentie-audit van japanopendatalab (alle cijfers uit hun post, topic 768230)
print("\n== licentie-audit japanopendatalab: optelling van hun eigen cijfers")
raw, nc, spec, post = 9_572_454, 112_767, 2_916_946, 6_346_194
print(f"   {raw:,} ruw = {nc:,} NC + {spec:,} uitgesloten corpus + {post:,} resterend + rest {raw-nc-spec-post:,} ({(raw-nc-spec-post)/raw:.2%}), niet gespecificeerd")
print(f"   aandelen: NC {nc/raw:.2%} | corpus {spec/raw:.2%} | resterend {post/raw:.2%}")
print(f"   laag 1 rijen {2_774_835+1_867_341+43_894:,} (post: 4.686.070)  | laag 2 {444_127+367_816:,} (post: 811.943)")
print(f"   laag 2 t.o.v. train.parquet: spectra {811_943/2_539_608:.1%}; sleutels {139_194/275_810:.1%} (139.194 niet geverifieerd)")
print(f"   laag 2 x 158,2 pieken/spectrum (aanname) = {811_943*158.22:.3e} tokens -> {2.0e10/(811_943*158.22):.0f}x tekort t.o.v. 2,0e10")

# --- (13) 4e plaats: negen configuraties (publiek, privé) uit hun writeup §7; exacte permutatietoets
import itertools
pub9 = [0.524, 0.512, 0.517, 0.526, 0.523, 0.513, 0.505, 0.443, 0.439]
prv9 = [0.476, 0.472, 0.470, 0.465, 0.464, 0.464, 0.454, 0.400, 0.397]
def _rk(v):
    s_ = sorted(v); return [(s_.index(x) + 1 + len(s_) - s_[::-1].index(x)) / 2 for x in v]
def _corr(a, b):
    n = len(a); ma = sum(a) / n; mb = sum(b) / n
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / ((sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) ** .5)
def _perm(a, b):
    ra, rb = _rk(a), _rk(b); r0 = _corr(ra, rb); ge = tot = 0
    for p in itertools.permutations(rb):
        tot += 1; ge += abs(_corr(ra, list(p))) >= abs(r0) - 1e-12
    return r0, ge / tot
print("\n== 4e plaats: gaps en rangcorrelatie publiek-privé")
g9 = [a - b for a, b in zip(pub9, prv9)]
print(f"   gaps {min(g9):.3f}-{max(g9):.3f}, gemiddeld {sum(g9)/9:.3f}")
for lab, a, b in (("alle 9", pub9, prv9), ("7 zonder shift 12/30", pub9[:7], prv9[:7])):
    r, p = _perm(a, b); print(f"   {lab:22s} rho={r:.3f} exacte p={p:.4f}")
