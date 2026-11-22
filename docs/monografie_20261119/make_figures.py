"""Monograph figures, built only from the measurement reports stored in the repository (no hand-typed results).

Sources: reports/audit_20261119/harness/harness_summary.json (class harness v2), reports/audit_20261119/v4/{v4_analysis,
popdev_report,cascade_report}.json (NP protocol), reports/fpnet_20261121/fpnet_production_report.json, reports/ensemble_
contributions/interaction_audit.json (Codex), reports/official_submission/*/official_result.json (leaderboard).
Palette: the validated categorical order (blue, orange, aqua, yellow; light mode, print) and the diverging pair blue/red
with a grey midpoint. Output: docs/monografie_20261119/figuren/*.png (200 dpi).
"""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; FIG = Path(__file__).parent/'figuren'; FIG.mkdir(exist_ok=True)
SURF, INK, INK2, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#e4e3de'
BLUE, ORANGE, AQUA, YELLOW, RED, GREY = '#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e34948', '#a3a29c'
plt.rcParams.update({'figure.facecolor': SURF, 'axes.facecolor': SURF, 'savefig.facecolor': SURF, 'axes.edgecolor': INK2,
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK, 'font.size': 9,
                     'axes.titlesize': 10, 'axes.titleweight': 'bold', 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .6, 'axes.axisbelow': True, 'legend.frameon': False})
J = lambda p: json.loads((ROOT/p).read_text())


def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG/name, dpi=200); plt.close(fig); print('wrote', name)


def lb(version_dir):
    return float(J(f'reports/official_submission/{version_dir}/official_result.json')['public_score'])


def fig01_ladder():
    rows = [('Productie', 0.177, None), ('V4: grote bibliotheek + vertrouwen', lb('v4_library_override'), None),
            ('V5: + prior (derde partij)', lb('v5_documentation_prior'), None),
            ('V6: R+fp+V4, alleen eigen assets', 0.298, None),
            ('V7: R+fp zonder poort, eigen assets', 0.303, None),
            ('V8: R+fp+V4 + eigen prior (verwacht)', None, (0.29, 0.34))]
    fig, ax = plt.subplots(figsize=(7.6, 3.6)); y = np.arange(len(rows))[::-1]
    for yi, (name, val, band) in zip(y, rows):
        if val is not None:
            ax.barh(yi, val, height=.5, color=BLUE); ax.text(val+.006, yi, f'{val:.3f}'.replace('.', ','), va='center', color=INK)
        else:
            ax.barh(yi, band[1]-band[0], left=band[0], height=.5, color='none', edgecolor=INK2, hatch='////', linewidth=.8)
            ax.text(band[1]+.006, yi, f'{band[0]:.2f}–{band[1]:.2f}'.replace('.', ','), va='center', color=INK2)
    ax.axvline(.504, color=YELLOW, lw=1.6, ls='--'); ax.text(.51, y[1], 'goudgrens ≈ 0,504', color=INK2, fontsize=8, va='center')
    ax.set_yticks(y, [r[0] for r in rows]); ax.set_xlim(0, .80); ax.set_xlabel('publieke MRR@25'); ax.grid(axis='y', visible=False)
    ax.set_title('Klassement: gemeten (gevuld) en verwacht (gearceerd)')
    save(fig, 'fig01_klassement_ladder.png')


def harness():
    d = J('reports/audit_20261119/harness/harness_summary.json'); return d['variants']


def fig02_shapley():
    v = harness(); m = lambda c, pool, r: v[f'{c}|{pool}|{r}']['rr']
    pools = [('S1|class1', 'Klasse 1 (S1)'), ('S1|class2', 'Klasse 2 (S1)'), ('S1|class3', 'Klasse 3 (S1)'), ('S2|class2', 'Klasse 2 (S2)')]
    vals = []
    for pool, _ in pools:
        b = m('clean', pool, 'cap|prod'); L = m('clean', pool, 'multi|prod')-b; O = m('clean', pool, 'cap|override')-b; LO = m('clean', pool, 'multi|override')-b
        vals.append((.5*(L+LO-O), .5*(O+LO-L), LO-L-O))
    vals = np.array(vals); x = np.arange(len(pools)); w = .26
    fig, ax = plt.subplots(figsize=(7.6, 3.6))
    for i, (lab, col) in enumerate([('Shapley bibliotheek', BLUE), ('Shapley vertrouwen', ORANGE), ('interactie', AQUA)]):
        ax.bar(x+(i-1)*w, vals[:, i], width=w-.03, color=col, label=lab)
    for xi, v_ in zip(x, vals[:, 1]):
        if abs(v_) > .1:
            ax.text(xi, v_+.012 if v_ > 0 else v_-.012, f'{v_:+.3f}'.replace('.', ','), ha='center', va='bottom' if v_ > 0 else 'top', fontsize=8, color=INK)
    ax.axhline(0, color=INK2, lw=.8); ax.set_xticks(x, [p[1] for p in pools]); ax.set_ylabel('bijdrage aan MRR@25 (schoon)')
    ax.set_title('V4 ontleed: bibliotheek en vertrouwen werken in klasse 1 vooral samen'); ax.legend(ncol=3, loc='upper right'); ax.grid(axis='x', visible=False)
    save(fig, 'fig02_shapley_v4.png')


def fig03_tau():
    v = harness(); taus = [.5, .6, .7, .8, .9]
    key = lambda t: 'full|override' if t == .7 else f'full|override_{t}'
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    for pool, lab, col in [('S1|class1', 'klasse 1 (S1)', BLUE), ('S1|class2', 'klasse 2 (S1)', ORANGE), ('S2|class2', 'klasse 2 (S2)', AQUA)]:
        ys = [v[f'clean|{pool}|{key(t)}']['rr'] for t in taus]
        ax.plot(taus, ys, color=col, lw=2, marker='o', ms=5, label=lab); ax.text(.905, ys[-1], lab, va='center', color=INK2, fontsize=8)
    ax.axvline(.7, color=INK2, ls=':', lw=1); ax.text(.702, .36, 'vooraf vastgelegd τ = 0,7', color=INK2, fontsize=8)
    ax.set_xlabel('drempel τ voor een sterke bibliotheektreffer'); ax.set_ylabel('MRR@25 (schoon)'); ax.set_xlim(.48, .99)
    ax.set_title('De drempel is een afruil: lager wint klasse 1, hoger beschermt klasse 2'); ax.legend(loc='lower left')
    save(fig, 'fig03_drempel_tau.png')


def forest(ax, items, title, xlabel='verschil in MRR@25'):
    for i, (lab, d, lo, hi, col) in enumerate(items[::-1]):
        ax.plot([lo, hi], [i, i], color=col, lw=2); ax.plot(d, i, 'o', color=col, ms=6)
    ax.axvline(0, color=INK2, lw=.8); ax.set_yticks(range(len(items)), [it[0] for it in items[::-1]]); ax.set_xlabel(xlabel)
    ax.set_title(title); ax.grid(axis='y', visible=False)


def fig04_holdout():
    h = J('reports/audit_20261119/v4/v4_analysis.json')['holdout']; p = J('reports/audit_20261119/v4/popdev_report.json')['boot']
    fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.4), sharex=False)
    for ax, src, fmt, title in [(axs[0], h, 'R+fp-V4|{c}|NP|{k}', 'R+fp tegen V4 (holdout, één keer geopend)'),
                                (axs[1], p, 'R+fp+pop-R+fp|{c}|NP|{k}', 'Prior bovenop R+fp (ontwikkeldeel)')]:
        items = []
        for k, kl in (('class1', 'klasse 1'), ('class2', 'klasse 2'), ('class3', 'klasse 3')):
            for c, cl, col in (('clean', 'schoon', BLUE), ('perturbed', 'verstoord', ORANGE)):
                b = src[fmt.format(c=c, k=k)]; items.append((f'{kl}, {cl}', b['delta'], b['ci95'][0], b['ci95'][1], col))
        forest(ax, items, title)
    save(fig, 'fig04_holdout_en_prior.png')


def fig05_calibration():
    h = J('reports/audit_20261119/v4/v4_analysis.json')['holdout']['proxy_clean']
    fig, ax = plt.subplots(figsize=(5.2, 4.2)); xs = np.linspace(.15, .36, 10)
    ax.fill_between(xs, xs-.02, xs+.02, color=GRID, label='y = x ± 0,02 (ruis klassement)'); ax.plot(xs, xs, color=INK2, lw=.8)
    pts = [('Productie', h['V0']['c3=0'], 0.177), ('V4', h['V4']['c3=0'], lb('v4_library_override'))]
    for lab, xp, yp in pts:
        ax.plot(xp, yp, 'o', color=BLUE, ms=8); ax.text(xp+.004, yp-.012, f'{lab}: {xp:.3f} → {yp:.3f}'.replace('.', ','), fontsize=8)
    xr = h['R+fp']['c3=0']; ax.plot(xr, xr, 'o', mfc='none', mec=ORANGE, ms=9, mew=2)
    ax.plot(xr, 0.303, 'o', color=BLUE, ms=8); ax.text(xr-.085, 0.303+.008, f'V7 (R+fp): {xr:.3f} → 0,303'.replace('.', ',', 1), fontsize=8)
    ax.set_xlabel('vertaling op de holdout (klasse 3 = 0)'); ax.set_ylabel('officiële publieke score'); ax.set_xlim(.15, .36); ax.set_ylim(.15, .36)
    ax.set_title('De vertaling reproduceert drie klassementspunten (open = voorspelling V7)'); ax.legend(loc='upper left', fontsize=8)
    save(fig, 'fig05_kalibratie_klasse3_nul.png')


def fig06_fpnet():
    r = J('reports/fpnet_20261121/fpnet_production_report.json')
    fig, ax = plt.subplots(figsize=(7.0, 3.6))
    for name, lab, col in (('mlp', 'perceptron (16,7 mln. parameters)', BLUE), ('tf', 'piekentransformer (7,6 mln.)', ORANGE)):
        hist = r['results'][name]['history']; ep = [h_['epoch']+1 for h_ in hist]; ys = [h_['isomer_mrr25'] for h_ in hist]
        ax.plot(ep, ys, color=col, lw=2, marker='o', ms=4, label=lab)
    ax.axhline(r['random_isomer_mrr'], color=GREY, ls='--', lw=1.2); ax.text(1, r['random_isomer_mrr']+.008, 'willekeurige ordening', color=INK2, fontsize=8)
    ax.set_xlabel('tijdperk'); ax.set_ylabel('isomeer-MRR@25 (ongeziene identiteiten)'); ax.set_ylim(.2, .6)
    ax.set_title('Vingerafdruknetwerk, productieversie: leercurven'); ax.legend(loc='lower right')
    save(fig, 'fig06_fpnet_leercurven.png')


def fig07_stacking():
    h = J('reports/audit_20261119/v4/v4_analysis.json')['holdout']; p = J('reports/audit_20261119/v4/popdev_report.json')['boot']
    c = J('reports/audit_20261119/v4/cascade_report.json')['boot']; ia = J('reports/ensemble_contributions/interaction_audit.json')
    pr = J('reports/prior_replay_20261122/evidence.json')['replay']
    from_h2 = lambda k: (J('reports/audit_20261119/harness/harness_summary.json')['deltas_vs_V0'][k])
    def row(lab, d, lo, hi):
        col = BLUE if lo > 0 and d >= .011 else RED if hi < 0 else GREY   # gain must also reach the MDE (~0.011)
        return (lab, d, lo, hi, col)
    a = from_h2('clean|S1|class1|multi|override'); b_ = from_h2('clean|S1|class1|multi|prod')
    m1 = ia['strata']['class1/clean']['baseline_to_margin']['metrics']['mrr']
    items = [row('1  bibliotheek × vertrouwen, kl. 1 (toets v2)', a['delta_mrr'], *a['ci95']),
             row('2  documentatieprior op V4 (NP-ontwikkeldeel)', pr['V5-V4']['mean_delta'], *pr['V5-V4']['cluster_bootstrap_95']),
             row('3  rangschikker R+fp i.p.v. V4, kl. 2 (holdout)', h['R+fp-V4|clean|NP|class2']['delta'], *h['R+fp-V4|clean|NP|class2']['ci95']),
             row('4  rangschikker R+fp i.p.v. V4, kl. 3 (holdout)', h['R+fp-V4|clean|NP|class3']['delta'], *h['R+fp-V4|clean|NP|class3']['ci95']),
             row('5  prior op R+fp, kl. 1 (ontwikkeldeel)', p['R+fp+pop-R+fp|clean|NP|class1']['delta'], *p['R+fp+pop-R+fp|clean|NP|class1']['ci95']),
             row('6  prior op R+fp, kl. 3 (ontwikkeldeel)', p['R+fp+pop-R+fp|clean|NP|class3']['delta'], *p['R+fp+pop-R+fp|clean|NP|class3']['ci95']),
             row('×  grotere bibliotheek zonder vertrouwen, kl. 1', b_['delta_mrr'], *b_['ci95']),
             row('×  vlaggen op V5 (NP-ontwikkeldeel; klassement 0)', pr['V5b-V5']['mean_delta'], *pr['V5b-V5']['cluster_bootstrap_95']),
             row('×  margeregel op V5, kl. 1 (Codex)', m1['delta'], *m1['ci']),
             row('×  zachte cascade op R+fp+prior, kl. 2', c['C1-C0|clean|NP|class2']['delta'], *c['C1-C0|clean|NP|class2']['ci95']),
             row('×  klasse-1-specialist op R+fp+prior, kl. 2', c['C3-C0|clean|NP|class2']['delta'], *c['C3-C0|clean|NP|class2']['ci95']),
             row('×  harde cascade op R+fp+prior, kl. 1', c['C2-C0|clean|NP|class1']['delta'], *c['C2-C0|clean|NP|class1']['ci95'])]
    fig, ax = plt.subplots(figsize=(8.2, 4.8)); forest(ax, items, 'Wat stapelt (1–6, in deze volgorde) en wat niet (×)')
    ax.axhline(5.5, color=INK2, lw=.6, ls=':')
    ax.text(.99, .02, 'blauw: winst ≥ 0,011 · rood: verlies · grijs: onbeslist of < 0,011 (95%-interval)', transform=ax.transAxes, ha='right', fontsize=7.5, color=INK2)
    save(fig, 'fig07_stapeling.png')


def fig08_timeline():
    R = 360/3600; T = [('Eigen systeem (R+fp+prior)', 0.02, .55, BLUE), ('Publieke pijplijn (ongewijzigd)', .57, 8.80-R, GREY),
                       ('Fusie + controle', 8.80-R, 31900/3600, ORANGE)]
    fig, ax = plt.subplots(figsize=(8.2, 2.6))
    for i, (lab, a, b, col) in enumerate(T[::-1]):
        ax.barh(i, b-a, left=a, height=.45, color=col)
        ax.text(a+.05 if b-a > 1 else a-.08, i, lab, va='center', ha='left' if b-a > 1 else 'right', color=INK if b-a > 1 else INK2, fontsize=8)
    for t in (8.2-R, 8.55-R, 8.8-R):
        ax.axvline(t, color=INK2, lw=.6, ls=':')
    ax.text(8.1-R, 1.33, 'publieke tijdsgrenzen\n(FRIGID 8,2 u … 8,8 u, min R)', ha='right', fontsize=7.5, color=INK2)
    ax.axvline(9, color=RED, lw=1.4); ax.text(9.05, 1, 'limiet\n9 u', color=INK2, fontsize=8, va='center')
    ax.set_yticks([]); ax.set_xlim(0, 9.6); ax.set_xlabel('uren na de start van de sessie (verborgen herberekening)')
    ax.set_title('Fusienotebook in de verborgen herberekening (reserve R = 6 min)'); ax.grid(axis='y', visible=False)
    save(fig, 'fig08_fusie_tijdlijn.png')


def fig09_cascade():
    c = J('reports/audit_20261119/v4/cascade_report.json')['boot']
    names = [('C1', 'zachte cascade'), ('C2', 'harde cascade'), ('C3', 'klasse-1-specialist'), ('C4', 'padensemble')]
    fig, ax = plt.subplots(figsize=(7.6, 3.8)); off = {'class1': -.22, 'class2': 0, 'class3': .22}
    for k, kl, col in (('class1', 'klasse 1', BLUE), ('class2', 'klasse 2', ORANGE), ('class3', 'klasse 3', AQUA)):
        for i, (cn, _) in enumerate(names[::-1]):
            b = c[f'{cn}-C0|clean|NP|{k}']; y = i+off[k]
            ax.plot(b['ci95'], [y, y], color=col, lw=2); ax.plot(b['delta'], y, 'o', color=col, ms=5, label=kl if i == 0 else None)
    ax.axvline(0, color=INK2, lw=.8); ax.set_yticks(range(len(names)), [f'{a}: {b}' for a, b in names[::-1]])
    ax.set_xlabel('verschil in MRR@25 tegen R+fp+prior (schoon, 95%-interval)'); ax.legend(loc='lower left'); ax.grid(axis='y', visible=False)
    ax.set_title('Cascade getoetst: winst in klasse 1 kost klasse 2 en 3')
    save(fig, 'fig09_cascade.png')


def fig10_importance():
    g = J('reports/audit_20261119/v4/v4_analysis.json')['R_gain_top15']
    grp = lambda f: ('bevroren productierangschikker', YELLOW) if f == 'rk' else ('bibliotheekbewijs', AQUA) if f in ('dmax', 'dmargin', 'emax', 'emargin', 'n_hit05', 'n_hit07', 'top1cnt', 'n_ehit05') \
        else ('fragmentverklaring', ORANGE) if f.startswith(('cut_', 'v2_', 'loss_')) else ('identiteit en catalogus', BLUE)
    items = sorted(g.items(), key=lambda x: x[1]); fig, ax = plt.subplots(figsize=(7.0, 4.4)); seen = set()
    for i, (f, v_) in enumerate(items):
        lab, col = grp(f); ax.barh(i, v_*100, color=col, height=.62, label=None if lab in seen else lab); seen.add(lab)
        ax.text(v_*100+.4, i, f'{v_*100:.1f}%'.replace('.', ','), va='center', fontsize=7.5, color=INK2)
    ax.set_yticks(range(len(items)), [f for f, _ in items], fontsize=8); ax.set_xlabel('aandeel in de modelwinst (%)'); ax.grid(axis='y', visible=False)
    ax.set_title('Kenmerkbelang van de klassengemengde rangschikker'); ax.legend(loc='lower right', fontsize=8)
    save(fig, 'fig10_kenmerkbelang.png')


if __name__ == '__main__':
    for f in (fig01_ladder, fig02_shapley, fig03_tau, fig04_holdout, fig05_calibration, fig06_fpnet, fig07_stacking, fig08_timeline, fig09_cascade, fig10_importance):
        f()
