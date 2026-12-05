"""Figures for chapters 81 (biosynthetic candidate generation) and 82 (leaderboard statistics). Aggregated data only
(T9 counts, our LB points, leaderboard bins without names). Attribution: Claude (Opus 5.5), 22-11."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import integrate, optimize, stats

OUT = Path(__file__).parent/'figuren'
BLUE, ORANGE, GREEN, RED, INK, GREY = '#2a7bd5', '#e8890c', '#188038', '#c5221f', '#202124', '#9aa0a6'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})


def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT/name, dpi=150, facecolor='white'); plt.close(fig); print('wrote', name)


def wilson(k, n, z=1.96):
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return c, c-h, c+h


def mrr_cond(n_decoy, q, cut=25):   # E[1/R * 1(R<=cut)], R = 1 + Bin(n_decoy, q)
    j = np.arange(0, min(cut, n_decoy+1)); return float(np.sum(stats.binom.pmf(j, n_decoy, q)/(1+j)))


def fig81():
    rx = {'O-demethylering': 31, 'O-methylering': 26, 'arom. hydroxylering': 19, 'O-acetylering': 15, 'O-glucosylering': 13, 'totaal (uniek)': 79}
    n = 324; fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.4))
    ys = list(rx); vals = [wilson(rx[k], n) for k in ys]
    axs[0].barh(range(len(ys)), [v[0] for v in vals], xerr=[[v[0]-v[1] for v in vals], [v[2]-v[0] for v in vals]], color=[BLUE]*5+[GREEN], capsize=3)
    axs[0].set_yticks(range(len(ys)), ys); axs[0].invert_yaxis(); axs[0].set_xlabel('aandeel teruggevonden (Wilson 95%)')
    axs[0].set_title('Regeneratie per reactie (n = 324)', fontsize=9)
    N = np.arange(1, 1201)
    q_hat = optimize.brentq(lambda q: mrr_cond(300, q)-0.54, 1e-5, .5)
    for q, c in ((q_hat/2, GREEN), (q_hat, BLUE), (2*q_hat, ORANGE), (4*q_hat, RED)):
        axs[1].plot(N, [mrr_cond(int(x), q) for x in N], color=c, label=f'q = {q:.4f}'.replace('.', ','))
    axs[1].plot([300], [0.54], 'o', color=INK); axs[1].annotate('gemeten: ≈ 300 kandidaten,\nMRR | teruggevonden ≈ 0,54', (300, .54), (520, .72), fontsize=7.5, arrowprops={'arrowstyle': '->'})
    axs[1].set_xlabel('aantal concurrerende kandidaten N'); axs[1].set_ylabel('E[1/R · 1(R ≤ 25)]'); axs[1].legend(fontsize=7, frameon=False)
    axs[1].set_title('Verdunning: R = 1 + Bin(N, q)', fontsize=9)
    save(fig, 'phd81_regeneratie_verdunning.png'); return q_hat


def fig82(bins):
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.3))
    Ns = np.unique(np.round(np.logspace(0, 3, 60)).astype(int))
    def emax(n):
        f = lambda x: x*n*stats.norm.pdf(x)*stats.norm.cdf(x)**(n-1)
        return integrate.quad(f, -10, 10)[0]
    axs[0].plot(Ns, [emax(int(n)) for n in Ns], color=BLUE, label='exact E[max]/σ')
    axs[0].plot(Ns, np.sqrt(2*np.log(np.maximum(Ns, 1))), color=GREY, ls='--', label='√(2 ln N)')
    for n, lab in ((10, 'wij'), (100, ''), (300, 'top-1-team')):
        axs[0].plot([n], [emax(n)], 'o', color=ORANGE); axs[0].text(n*1.08, emax(n)-.25, lab, fontsize=7.5)
    axs[0].set_xscale('log'); axs[0].set_xlabel('aantal inzendingen N'); axs[0].set_ylabel('verwachte opwaartse vertekening / σ'); axs[0].legend(fontsize=7, frameon=False)
    axs[0].set_title('Vloek van de winnaar', fontsize=9)
    b = bins['top2000']; x = [f"{lo}–{hi-1}" for lo, hi, *_ in b]
    axs[1].plot(range(len(b)), [r[3] for r in b], 'o-', color=BLUE, label='gemiddelde'); axs[1].plot(range(len(b)), [r[4] for r in b], 's--', color=ORANGE, label='90e percentiel')
    axs[1].set_xticks(range(len(b)), x, rotation=40, fontsize=7); axs[1].set_ylabel('publieke score'); axs[1].legend(fontsize=7, frameon=False)
    axs[1].set_title('Top 2.000: score per aantal inzendingen', fontsize=9)
    pts = [('productie', .177, .177), ('V4', .262, .263), ('V6', .29, .298), ('V7', .293, .303), ('V8', .315, .294), ('V9', .317, .313)]
    xs = np.linspace(.15, .34, 10); axs[2].fill_between(xs, xs-.02, xs+.02, color='#e8e8e4'); axs[2].plot(xs, xs, color=GREY, lw=.8)
    for lab, pr, lbv in pts:
        axs[2].plot(pr, lbv, 'o', color=BLUE); axs[2].text(pr+.003, lbv-.009, lab, fontsize=7)
    res = np.array([l-p for _, p, l in pts]); axs[2].set_xlabel('vooraf vastgelegde voorspelling'); axs[2].set_ylabel('publieke score')
    axs[2].set_title(f'Kalibratie: gem. |fout| {np.mean(np.abs(res)):.3f}'.replace('.', ','), fontsize=9)
    save(fig, 'phd82_klassement_statistiek.png'); return float(np.mean(res)), float(np.std(res, ddof=1))


if __name__ == '__main__':
    q = fig81(); bins = json.load(open('/private/tmp/claude-501/-Users-develuse/29d9c449-c681-4877-a7c6-4ebdd3e9d6b6/scratchpad/lb_bins.json'))
    mu, sd = fig82(bins); print(json.dumps({'q_hat': q, 'calib_mean_residual': mu, 'calib_sd': sd}))
