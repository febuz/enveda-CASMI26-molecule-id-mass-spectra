"""Theory figures for chapter 77 (established physics/chemistry behind MS/MS). Pure computation from textbook formulas, no data."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from math import comb

OUT = Path(__file__).parent/'figuren'
BLUE, ORANGE, GREEN, RED, INK, GREY = '#2a7bd5', '#e8890c', '#188038', '#c5221f', '#202124', '#9aa0a6'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
MASS = {'C': 12.0, 'H': 1.00782503, 'N': 14.00307401, 'O': 15.99491462, 'S': 31.97207117, 'Cl': 34.96885268, 'P': 30.97376199}


def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT/name, dpi=150, facecolor='white'); plt.close(fig); print('wrote', name)


def th1_massadefect():
    fig, ax = plt.subplots(figsize=(7.4, 3.4))
    series = {'alkanen CₙH₂ₙ₊₂': [{'C': n, 'H': 2*n+2} for n in range(3, 40)],
              'suikers (CH₂O)ₙ': [{'C': n, 'H': 2*n, 'O': n} for n in range(3, 30)],
              'polychloor C₆H₆₋ₖClₖ': [{'C': 6, 'H': 6-k, 'Cl': k} for k in range(0, 7)],
              'peptide-achtig (C₅H₇NO₂)ₙ': [{'C': 5*n, 'H': 7*n, 'N': n, 'O': 2*n} for n in range(1, 12)]}
    for (lab, fs), c in zip(series.items(), (BLUE, GREEN, RED, ORANGE)):
        m = np.array([sum(MASS[e]*k for e, k in f.items()) for f in fs]); ax.plot(np.round(m), m-np.round(m), 'o-', ms=3, lw=1, color=c, label=lab)
    ax.axhline(0, color=GREY, lw=.6); ax.set_xlabel('nominale massa (Da)'); ax.set_ylabel('massadefect m − round(m) (Da)'); ax.legend(fontsize=7, frameon=False)
    ax.set_title('Massadefect uit E = mc²: elk element heeft een eigen bindingsenergie per nucleon', fontsize=9); save(fig, 'th01_massadefect.png')


def th2_mathieu():
    """Stability diagram of the Mathieu equation u'' + (a - 2q cos 2ξ) u = 0 via the monodromy matrix (|trace| < 2 = stable)."""
    A, Q = np.linspace(-.6, .4, 220), np.linspace(0, 1.2, 240); S = np.zeros((len(A), len(Q)), bool); n = 240; h = np.pi/n
    for i, a in enumerate(A):
        for j, q in enumerate(Q):
            Y = np.eye(2)
            for k in range(n):   # RK4 on the fundamental matrix over one period [0, π]
                xi = k*h
                f = lambda x, Y: np.array([[0, 1], [-(a-2*q*np.cos(2*x)), 0]])@Y
                k1 = f(xi, Y); k2 = f(xi+h/2, Y+h/2*k1); k3 = f(xi+h/2, Y+h/2*k2); k4 = f(xi+h, Y+h*k3); Y = Y+h/6*(k1+2*k2+2*k3+k4)
            S[i, j] = abs(np.trace(Y)) < 2
    both = np.zeros_like(S)
    for i, a in enumerate(A):
        ii = np.argmin(np.abs(A+a)); both[i] = S[i] & S[ii]
    fig, ax = plt.subplots(figsize=(6.2, 3.6)); ax.contourf(Q, A, both.astype(float), levels=[.5, 1.5], colors=[BLUE], alpha=.55)
    ax.contour(Q, A, S.astype(float), levels=[.5], colors=[GREY], linewidths=.6)
    ax.plot([0, .706], [0, .237], color=ORANGE, lw=1.2); ax.text(.45, .19, 'scanlijn a/q = 2U/V', color=ORANGE, fontsize=8)
    ax.annotate('top ≈ (0,706; 0,237)', xy=(.706, .237), xytext=(.85, .33), arrowprops={'arrowstyle': '->', 'color': INK}, fontsize=8)
    ax.set_xlabel('q = 4eV / (m r₀² Ω²)'); ax.set_ylabel('a = 8eU / (m r₀² Ω²)'); ax.set_title('Stabiliteitsdiagram van de quadrupool (Mathieu-vergelijking, Paul 1953)', fontsize=9)
    save(fig, 'th02_mathieu_stabiliteit.png')


def th3_morse():
    De, a, re = 4.5, 1.9, 1.10   # eV, 1/Å, Å (C–O-achtig, illustratief)
    r = np.linspace(.75, 3.2, 400); V = De*(1-np.exp(-a*(r-re)))**2
    mu = 6.86*1.6605e-27; hbar = 1.0546e-34; eV = 1.602e-19; w = a*1e10*np.sqrt(2*De*eV/mu); hw = hbar*w/eV
    fig, ax = plt.subplots(figsize=(6.6, 3.6)); ax.plot(r, V, color=BLUE, lw=1.6)
    prev = -1.
    for v in range(0, 40):
        E = hw*(v+.5)-(hw*(v+.5))**2/(4*De)
        if E >= De or E <= prev:
            break
        prev = E; x = r[V <= E]; ax.hlines(E, x.min(), x.max(), color=GREY, lw=.5)
    E0 = hw/2-(hw/2)**2/(4*De); ax.axhline(De, color=INK, ls=':', lw=.8)
    ax.annotate('', xy=(2.7, De), xytext=(2.7, E0), arrowprops={'arrowstyle': '<->', 'color': RED}); ax.text(2.75, De/2, 'D₀ (bindingsenergie)', color=RED, fontsize=8)
    ax.annotate('', xy=(1.0, De), xytext=(1.0, 0), arrowprops={'arrowstyle': '<->', 'color': ORANGE}); ax.text(.78, De*.55, 'Dₑ', color=ORANGE, fontsize=9)
    ax.set_ylim(-.2, De*1.25); ax.set_xlabel('bindingslengte r (Å)'); ax.set_ylabel('potentiële energie (eV)')
    ax.set_title('Morsepotentiaal met trillingsniveaus Eᵥ = ħω(v+½) − [ħω(v+½)]²/4Dₑ', fontsize=9); save(fig, 'th03_morse.png')


def th4_rrkm():
    """Classic RRK competition: tight rearrangement (low E0, low nu) vs loose simple cleavage (higher E0, high nu)."""
    E = np.linspace(.5, 10, 500); s = 30
    chans = {'A': (1.5, 1e11, BLUE, 'A: herschikking, E₀ = 1,5 eV, ν = 10¹¹ s⁻¹ (strak)'),
             'B': (2.2, 1e14, ORANGE, 'B: directe breuk, E₀ = 2,2 eV, ν = 10¹⁴ s⁻¹ (los)')}
    k = lambda E0, nu, x: np.where(x > E0, nu*np.clip(1-E0/np.maximum(x, 1e-9), 0, 1)**(s-1), 0.)
    fig, axs = plt.subplots(1, 2, figsize=(8.8, 3.3))
    for E0, nu, c, lab in chans.values():
        axs[0].semilogy(E, np.maximum(k(E0, nu, E), 1e-2), color=c, label=lab)
    axs[0].axhspan(1e5, 1e7, color=GREY, alpha=.25); axs[0].text(6.3, 2.5e5, 'meetvenster (μs)', fontsize=7.5)
    axs[0].set_ylim(1, 1e15); axs[0].set_xlabel('interne energie E (eV)'); axs[0].set_ylabel('k(E) (s⁻¹)'); axs[0].legend(fontsize=6.8, frameon=False, loc='lower right')
    axs[0].set_title('RRK: k(E) = ν (1 − E₀/E)ˢ⁻¹, s = 30 oscillatoren', fontsize=9)
    ecol = np.linspace(0, 80, 160); f = 28/(28+300); t = 1e-5; rng = np.random.default_rng(0); base = rng.gamma(4, 1/4, 6000)
    surv, fa, fb = [], [], []
    for ec in ecol:
        Es = base*(.3+ec*f*.8); ka, kb = k(*chans['A'][:2], Es), k(*chans['B'][:2], Es); kt = ka+kb
        p_dec = 1-np.exp(-kt*t); w = np.divide(p_dec, kt, out=np.zeros_like(kt), where=kt > 0)
        surv.append(1-p_dec.mean()); fa.append((w*ka).mean()); fb.append((w*kb).mean())
    axs[1].plot(ecol, surv, color=INK, label='precursor'); axs[1].plot(ecol, fa, color=BLUE, label='fragment A'); axs[1].plot(ecol, fb, color=ORANGE, label='fragment B')
    axs[1].set_xlabel('botsingsenergie in het lab (eV), N₂ op m/z 300'); axs[1].set_ylabel('fractie van de ionen'); axs[1].legend(fontsize=7, frameon=False)
    axs[1].set_title('Afbraakcurve: A domineert laag, B hoog', fontsize=9); save(fig, 'th04_rrkm_afbraak.png')


def th5_isotopen():
    p13 = .0107
    fig, axs = plt.subplots(1, 3, figsize=(9.0, 2.8), sharey=True)
    for ax, (lab, nC, nN, nO, nS, nCl) in zip(axs, (('C₁₀H₁₂O₂ (164 Da)', 10, 0, 2, 0, 0), ('C₄₀H₅₆O₁₀ (~720 Da)', 40, 0, 10, 0, 0), ('C₉H₈ClNO₂S (~229 Da)', 9, 1, 2, 1, 1))):
        env = np.zeros(8); base = np.zeros(8); base[0] = 1
        pc = np.array([comb(nC, k)*p13**k*(1-p13)**(nC-k) for k in range(8)])
        env = pc.copy()
        if nCl:
            cl = np.zeros(8); cl[0], cl[2] = .7577, .2423; env = np.convolve(env, cl)[:8]
        if nS:
            sp = np.zeros(8); sp[0], sp[1], sp[2] = .9499, .0075, .0425; env = np.convolve(env, sp)[:8]
        env = env/env.max(); ax.bar(range(8), env, color=BLUE, width=.6)
        ax.set_xticks(range(8), ['M']+[f'M+{i}' for i in range(1, 8)], rotation=45, fontsize=7); ax.set_title(lab, fontsize=8)
        ax.text(.98, .9, f'M+1/M ≈ {env[1]/env[0]:.0%}', transform=ax.transAxes, ha='right', fontsize=7.5)
    axs[0].set_ylabel('relatieve abundantie'); fig.suptitle('Isotopenpatronen uit de binomiale verdeling: P(k) = C(n,k) pᵏ (1−p)ⁿ⁻ᵏ', fontsize=9)
    save(fig, 'th05_isotopen.png')


def th6_grover_chsh():
    fig, axs = plt.subplots(1, 2, figsize=(8.8, 3.2)); N = 10000; th = np.arcsin(1/np.sqrt(N)); t = np.arange(0, 160)
    axs[0].plot(t, np.sin((2*t+1)*th)**2, color=BLUE); ts = int(round(np.pi/(4*th)-.5)); axs[0].axvline(ts, color=ORANGE, ls='--', lw=.8)
    axs[0].text(ts+3, .5, f't* ≈ {ts}\n(klassiek ~{N//2})', fontsize=8, color=ORANGE); axs[0].set_xlabel('Grover-iteraties t'); axs[0].set_ylabel('P(juiste kandidaat)')
    axs[0].set_title('Grover bij N = 10⁴ kandidaten: P = sin²((2t+1)θ)', fontsize=9)
    phi = np.linspace(0, np.pi, 300); axs[1].plot(phi, -np.cos(phi), color=BLUE, label='quantum: E = −cos φ'); axs[1].plot(phi, -1+2*phi/np.pi, color=GREY, ls='--', label='lokaal-realistisch (lineair)')
    axs[1].set_xlabel('hoek tussen de meetrichtingen φ'); axs[1].set_ylabel('correlatie E(φ)'); axs[1].legend(fontsize=7, frameon=False)
    axs[1].set_title('Verstrengeling: CHSH |S| ≤ 2 klassiek, 2√2 quantum', fontsize=9); save(fig, 'th06_grover_chsh.png')


if __name__ == '__main__':
    import sys
    todo = sys.argv[1:] or ['th1', 'th2', 'th3', 'th4', 'th5', 'th6']
    for f in (th1_massadefect, th2_mathieu, th3_morse, th4_rrkm, th5_isotopen, th6_grover_chsh):
        if f.__name__[:3] in todo:
            f()
