"""Figures for chapters 85-87 (players, methods, knowledge graph). Inputs: the PUBLIC graph (Knitweb/chemfield
web/casmi26/graph.json) and, for figure 85, aggregate counts from the private profiles (inferred method per team, counted per
leaderboard group; no names, no tokens). Attribution: Claude (Opus 5.5), 22-11.
"""
from pathlib import Path
import collections, csv, json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx

OUT = Path(__file__).parent/'figuren'; G = json.load(open(Path.home()/'repo/knitweb-chemfield/web/casmi26/graph.json'))
S, NB = G['summary'], G['notebooks']; FAM = S['families']; FAMS = list(FAM); famOf = {c: i for i, f in enumerate(FAMS) for c in FAM[f]}
CAT = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#6250d6', '#e34948']
INK, INK2, GRID, NODATA = '#1d1d1c', '#5c5c58', '#e3e2dd', '#b9b8b2'
NL = {'spectral similarity & library': 'spectrale gelijkenis & bibliotheek', 'candidate sources & generation': 'kandidaatbronnen & generatie',
      'forward models (structure → spectrum)': 'voorwaartse modellen (structuur → spectrum)', 'inverse models & embeddings (spectrum → structure)': 'inverse modellen & embeddings (spectrum → structuur)',
      'priors': 'priors', 'learning to rank': 'leren rangschikken', 'fusion & assignment': 'fusie & toewijzing', 'data hygiene': 'datahygiëne'}
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': INK2, 'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2})
use = dict(S['top_components']); N = S['notebooks']; GR = S['groups']


def save(fig, name):
    fig.savefig(OUT/name, dpi=170, facecolor='white', bbox_inches='tight'); plt.close(fig); print('wrote', name)


def fig_graph():
    comps = [c for c, u in S['top_components'] if u > 0]
    g = nx.Graph()
    for c in comps:
        g.add_node(c)
    E = [(a, b, w*N/(use[a]*use[b]), w) for a, b, w in S['cooccurrence'] if a in use and b in use and w >= 4]
    E = sorted([e for e in E if e[2] >= 1.25], key=lambda e: -e[2])[:120]
    for a, b, l, w in E:
        g.add_edge(a, b, weight=math.log(l))
    # leaderboard groups with notebooks: link to components used clearly more often than by all notebooks
    grp_nodes = []
    for gr in GR:
        if gr['notebooks'] < 10:
            continue
        gid = gr['gid']; grp_nodes.append(gid); g.add_node(gid)
        for c, k in gr['components'].items():
            share, base = k/gr['notebooks'], use[c]/N
            if share >= .1 and share/base >= 1.15:
                g.add_edge(gid, c, weight=math.log(share/base), grp=True)
    # radial layout: components on the outer circle grouped by family (gap between families), groups on an inner ring
    order = sorted(comps, key=lambda c: (famOf.get(c, 99), -use[c])); slots = []; prev = None
    for c in order:
        if prev is not None and famOf.get(c) != prev:
            slots.append(None)
        slots.append(c); prev = famOf.get(c)
    pos = {}
    for i, c in enumerate(slots):
        if c:
            t = 2*math.pi*i/len(slots); pos[c] = (math.cos(t), math.sin(t))
    for j, gid in enumerate(grp_nodes):
        t = 2*math.pi*j/len(grp_nodes)+.3; pos[gid] = (.38*math.cos(t), .38*math.sin(t))
    from matplotlib.path import Path as MPath
    from matplotlib.patches import PathPatch
    fig, ax = plt.subplots(figsize=(10.5, 9.2)); ax.axis('off'); ax.set_aspect('equal'); ax.set_xlim(-1.55, 1.55); ax.set_ylim(-1.62, 1.62)
    for a_, b_, d in g.edges(data=True):
        grp = d.get('grp'); p0, p1 = pos[a_], pos[b_]
        ctrl = ((p0[0]+p1[0])*.25, (p0[1]+p1[1])*.25) if not grp else ((p0[0]+p1[0])*.5, (p0[1]+p1[1])*.5)
        path = MPath([p0, ctrl, p1], [MPath.MOVETO, MPath.CURVE3, MPath.CURVE3])
        ax.add_patch(PathPatch(path, fill=False, edgecolor=INK if grp else (CAT[famOf[a_]] if a_ in famOf else INK2), alpha=.6 if grp else .28,
                               lw=1.0 if grp else (.5+1.8*min(1, d['weight']/2.5)), ls='--' if grp else '-', zorder=1))
    umax = max(use.values())
    for c in comps:
        x, y = pos[c]; col = CAT[famOf[c]] if c in famOf else NODATA
        ax.scatter([x], [y], s=30+520*use[c]/umax, color=col, edgecolor='white', linewidth=1.5, zorder=3)
        t = math.degrees(math.atan2(y, x)); r = 1.07+.05*math.sqrt(use[c]/umax); flip = 90 < t % 360 < 270
        ax.text(r*x, r*y, f"{c} ({use[c]})", rotation=t+180 if flip else t, rotation_mode='anchor', ha='right' if flip else 'left', va='center', fontsize=7, color=INK, zorder=4)
    for gid in grp_nodes:
        x, y = pos[gid]; gr = next(r for r in GR if r['gid'] == gid)
        ax.scatter([x], [y], s=1150, marker='s', color='white', edgecolor=INK, linewidth=1.6, zorder=5)
        ax.annotate(f"{gid}\n{gr['name'].split(' (')[0]}", (x, y), ha='center', va='center', fontsize=6.5, fontweight='bold', color=INK, zorder=6)
    hand = [plt.Line2D([], [], marker='o', ls='', color=CAT[i], markersize=8, label=NL[f]) for i, f in enumerate(FAMS)]
    hand += [plt.Line2D([], [], marker='s', ls='', markerfacecolor='white', markeredgecolor=INK, markersize=9, label='klassementsgroep (rangband)'),
             plt.Line2D([], [], color=INK2, alpha=.5, label='componenten vaker samen dan toeval (lift ≥ 1,25)'),
             plt.Line2D([], [], color=INK, ls='--', label='groep gebruikt component ≥ 1,15× vaker dan alle notebooks')]
    ax.legend(handles=hand, loc='upper left', bbox_to_anchor=(1.02, 1.0), frameon=False, fontsize=7.5, title='Knooppunten en verbindingen', title_fontsize=8)
    ax.set_title(f"Kennisgraaf CASMI 2026: {len(comps)} methodecomponenten, {len(grp_nodes)} klassementsgroepen, {len(E)} associaties (grootte = aantal notebooks)", fontsize=9, loc='left', pad=34)
    save(fig, 'kg87_kennisgraaf.png')


def fam_share(nbs):
    return [sum(1 for n in nbs if any(c in FAM[f] for c in n['c']))/max(1, len(nbs)) for f in FAMS]


def fig_heat():
    rows = [g for g in GR if g['notebooks'] >= 10]; allsh = fam_share(NB)
    M = np.array([fam_share([n for n in NB if n.get('g') == g['gid']]) for g in rows]); L = np.log2(M/np.array(allsh))
    fig, axs = plt.subplots(1, 2, figsize=(11.5, 3.6), gridspec_kw={'width_ratios': [1.15, 1]})
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list('div', ['#2a78d6', '#f0efec', '#e34948'])
    axs[0].imshow(L, cmap=cmap, vmin=-.6, vmax=.6, aspect='auto')
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            axs[0].text(j, i, f"{100*M[i, j]:.0f}%", ha='center', va='center', fontsize=7.5, color=INK)
    axs[0].set_xticks(range(len(FAMS)), [NL[f].replace(' (', '\n(').replace(' & ', ' &\n') for f in FAMS], fontsize=6.5, rotation=0)
    axs[0].set_yticks(range(len(rows)), [f"{g['gid']} {g['name'].split(' (')[0]} ({g['notebooks']})" for g in rows], fontsize=7.5)
    axs[0].set_title('Aandeel notebooks per familie (kleur: log₂ t.o.v. alle notebooks)', fontsize=8.5, loc='left')
    for s in axs[0].spines.values():
        s.set_visible(False)
    # components most over/under-represented in the top-500 notebooks (G2+G3) vs all notebooks
    top = [n for n in NB if n.get('g') in ('G2', 'G3')]; tot = len(top)
    lifts = []
    for c, u in S['top_components']:
        if u >= 30:
            k = sum(1 for n in top if c in n['c']); lifts.append((math.log2(max(k, .5)/tot/(u/N)), c, k))
    lifts.sort(); sel = lifts[:8]+lifts[-8:]
    axs[1].barh(range(len(sel)), [x[0] for x in sel], color=['#2a78d6' if x[0] < 0 else '#e34948' for x in sel], height=.7)
    axs[1].set_yticks(range(len(sel)), [f"{x[1]} ({x[2]})" for x in sel], fontsize=7); axs[1].axvline(0, color=INK2, lw=.8)
    axs[1].set_xlabel('log₂(aandeel in notebooks van rang 11–500 / aandeel in alle notebooks)'); axs[1].set_title(f'Componenten: rang 11–500 ({tot} notebooks) tegen alle', fontsize=8.5, loc='left')
    axs[1].grid(axis='x', color=GRID, lw=.6)
    fig.tight_layout(); save(fig, 'kg87_groepen_heatmap.png')


TR = {'Kaggle competition professional': 'Kaggle-competitieprofessional', 'experienced data scientist / programmer': 'ervaren data scientist / programmeur',
      'chemistry/bio competition experience': 'ervaring met chemie/bio-wedstrijden', 'new account': 'nieuw account', 'little public signal': 'weinig publiek signaal'}


def fig_players():
    P = Path.home()/'.casmi26_private'; meta = json.loads((P/'meta_profiles.json').read_text())
    lb = next(Path('/private/tmp/claude-501/-Users-develuse/29d9c449-c681-4877-a7c6-4ebdd3e9d6b6/scratchpad/lb').glob('*.csv'))
    rank = {r['TeamId']: int(r['Rank']) for r in csv.DictReader(lb.open(encoding='utf-8-sig'))}
    def fam(s):
        if s.startswith('eigen componenten'): return 'eigen componenten op de publieke lijn'
        if s.startswith('privé'): return 'privé-methode boven de publieke lijn'
        if s.startswith('publieke forklijn'): return 'publieke forklijn (≥ 0,492) + afstemming'
        if s.startswith('oudere'): return 'oudere publieke variant (0,46–0,49)'
        return 'basislijn of eenvoudige eigen pijplijn'
    order = ['privé-methode boven de publieke lijn', 'eigen componenten op de publieke lijn', 'publieke forklijn (≥ 0,492) + afstemming', 'oudere publieke variant (0,46–0,49)', 'basislijn of eenvoudige eigen pijplijn']
    rows = [g for g in GR if g['teams_with_background']]
    cnt = {g['gid']: collections.Counter(fam(v['inferred_method']) for t, v in meta.items() if t in rank and g['rank_from'] <= rank[t] <= g['rank_to']) for g in rows}
    fig, axs = plt.subplots(2, 2, figsize=(11, 6.4))
    ax = axs[0, 0]; x = np.arange(len(GR))
    ax.bar(x, [g['median_submissions'] for g in GR], color='#2a78d6', width=.6)
    for i, g in enumerate(GR):
        ax.text(i, g['median_submissions']+4, f"{g['median_submissions']}", ha='center', fontsize=7.5, color=INK)
    ax.set_xticks(x, [f"{g['gid']}\n{g['rank_from']:,}–{g['rank_to']:,}".replace(',', '.') for g in GR], fontsize=6.5); ax.set_ylabel('mediaan aantal inzendingen'); ax.grid(axis='y', color=GRID, lw=.6)
    ax.set_title('Inzet per klassementsgroep', fontsize=9, loc='left')
    def stack(ax, key, keys, title, cols):
        y = np.arange(len(rows)); left = np.zeros(len(rows))
        for i, k in enumerate(keys):
            v = np.array([(g[key].get(k, 0) if isinstance(g[key], dict) else 0)/g['teams_with_background'] for g in rows])
            ax.barh(y, v, left=left, color=cols[i], height=.62, edgecolor='white', linewidth=1.5, label=k); left += v
        ax.set_yticks(y, [f"{g['gid']} {g['name'].split(' (')[0]}" for g in rows], fontsize=7.5); ax.invert_yaxis(); ax.set_xlim(0, 1)
        ax.set_xticks([0, .25, .5, .75, 1], ['0%', '25%', '50%', '75%', '100%']); ax.set_title(title, fontsize=9, loc='left')
        h, l = ax.get_legend_handles_labels(); ax.legend(h, [TR.get(x, x) for x in l], fontsize=6.5, frameon=False, loc='upper left', bbox_to_anchor=(1.0, 1.0))
    bgk = ['Kaggle competition professional', 'experienced data scientist / programmer', 'chemistry/bio competition experience', 'new account', 'little public signal']
    stack(axs[0, 1], 'background', bgk, 'Achtergrond van teams (sterkste signaal)', CAT)
    stack(axs[1, 0], 'tiers', ['Grandmaster', 'Master', 'Expert', 'Contributor', 'Novice'], 'Kaggle-competitietier (hoogste lid)', CAT)
    for g in rows:
        g['_m'] = dict(cnt[g['gid']]); g['_mt'] = sum(cnt[g['gid']].values())
    ax = axs[1, 1]; y = np.arange(len(rows)); left = np.zeros(len(rows))
    for i, k in enumerate(order):
        v = np.array([g['_m'].get(k, 0)/max(1, g['_mt']) for g in rows]); ax.barh(y, v, left=left, color=CAT[i], height=.62, edgecolor='white', linewidth=1.5, label=k); left += v
    ax.set_yticks(y, [f"{g['gid']} {g['name'].split(' (')[0]}" for g in rows], fontsize=7.5); ax.invert_yaxis(); ax.set_xlim(0, 1)
    ax.set_xticks([0, .25, .5, .75, 1], ['0%', '25%', '50%', '75%', '100%']); ax.set_title('Afgeleide methode (inferentie, geaggregeerd)', fontsize=9, loc='left')
    ax.legend(fontsize=6.5, frameon=False, loc='upper left', bbox_to_anchor=(1.0, 1.0))
    fig.tight_layout(); save(fig, 'kg85_spelers.png')
    return {g['gid']: g['_m'] for g in rows}


if __name__ == '__main__':
    fig_graph(); fig_heat(); m = fig_players()
    (OUT/'kg_stats.json').write_text(json.dumps({'inferred_by_group': m, 'groups': [{k: v for k, v in g.items() if k not in ('components', '_m', '_mt')} for g in GR]}, ensure_ascii=False, indent=1))
