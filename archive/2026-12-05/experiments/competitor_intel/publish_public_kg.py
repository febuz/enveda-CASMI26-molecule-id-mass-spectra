"""Public CASMI26 method knowledge graph for Knitweb/chemfield (owner 22-11: publish, all public-derived data, P2P with a
separate public key). Built ONLY from public Kaggle notebook metadata (title, slug, votes, public score claims, attached
public datasets, fork parent) and method components detected in the public notebook text. NOT included: author tokens,
the token tracker, research notes, inferences about people, names, full notebook texts.
Signed with a separate public key (~/.casmi26_private/kg_public_key), unlinkable to the private competitor fabric.
Usage: python publish_public_kg.py --root "<Drive>/CASMI26_Competitor_Intel" --repo ~/repo/knitweb-chemfield
Attribution: Claude (Opus 5.5), 22-11.
"""
from pathlib import Path
import argparse, collections, json, re, sys, time

from knitweb.core import crypto
from knitweb.fabric.attest import attest
from knitweb.fabric.web import Web
from weave_kg import COMPONENTS

PRIV = Path.home()/'.casmi26_private'
FAMILY = {'spectral similarity & library': ['cosine similarity', 'modified cosine', 'entropy similarity', 'MS2DeepScore', 'Spec2Vec', 'faiss/kNN', 'external library', 'lib_max gate', 'analog/network propagation'],
          'candidate sources & generation': ['PubChem', 'COCONUT', 'LOTUS', 'NPAtlas', 'BRICS / generation'],
          'forward models (structure → spectrum)': ['ICEBERG', 'GLACIER', 'FIORA', 'CFM-ID', 'MAGMa', 'MetFrag', 'fragment rescoring'],
          'inverse models & embeddings (spectrum → structure)': ['fingerprint net', 'DreaMS', 'MIST', 'SIRIUS/CSI:FingerID', 'JESTR', 'FOAM', 'transformer', 'GNN', 'Morgan/ECFP', 'MassSpecGym'],
          'priors': ['documentation prior', 'NP prior', 'APRIOR'],
          'learning to rank': ['LightGBM', 'LambdaRank', 'XGBoost', 'CatBoost', 'pseudo-label'],
          'fusion & assignment': ['RRF', 'ensemble/blend', 'rank-1 lock', 'UNIQ'],
          'data hygiene': ['adduct handling', 'collision energy', 'tautomer canonical key']}
FAM_OF = {c: f for f, cs in FAMILY.items() for c in cs}
GROUPS = [('G1', 'top 10', 1, 10), ('G2', '11–100', 11, 100), ('G3', '101–500', 101, 500), ('G4', '501–1,437 (rest of top 25%)', 501, 1437),
          ('G5', '1,438–2,000', 1438, 2000), ('G6', '2,001 and lower', 2001, 10**7)]
BG = {'chem': 'academic, chemistry/bio', 'cs': 'academic, computing/ML', 'acad': 'academic, other', 'pro': 'Kaggle competition professional',
      'ds': 'experienced data scientist / programmer', 'dom': 'chemistry/bio competition experience', 'new': 'new account', 'low': 'little public signal'}
TIER = {'4': 'Grandmaster', '3': 'Master', '2': 'Expert', '1': 'Contributor', '0': 'Novice'}


def group_of(rank):
    return next((g for g in GROUPS if g[2] <= rank <= g[3]), None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, required=True); ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--lb', type=Path, default=None, help='public leaderboard CSV (TeamMemberUserNames) for leaderboard-group nodes')
    ap.add_argument('--bg-rows', type=Path, default=None, help='private background_rows.json; only AGGREGATE counts per group are published'); a = ap.parse_args()
    src = a.root/'writeups'; data = a.repo/'ms-identification'/'casmi26'; web_dir = a.repo/'web'/'casmi26'
    data.mkdir(parents=True, exist_ok=True); web_dir.mkdir(parents=True, exist_ok=True)
    keyf = PRIV/'kg_public_key'
    if not keyf.exists():
        keyf.write_text(crypto.generate_keypair()[0]); keyf.chmod(0o600)
    priv = keyf.read_text().strip(); pub = crypto.public_from_private(priv); addr = crypto.address(pub)
    idx = [json.loads(l) for l in (src/'index.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    texts = {p.name.split('_', 1)[0]: p for p in (src/'notebooks').glob('*.md')}
    web = Web(); recs, edges, cid = [], [], {}

    def weave(key, rec):
        if key in cid:
            return cid[key]
        att = attest({**rec, 'author': addr}, priv, author_field='author'); c = web.weave(att.record); cid[key] = c
        recs.append({'record': att.record, 'sig': att.sig, 'author_pub': att.author_pub}); return c

    def link(s, d, rel, w=1):
        web.link(s, d, rel, weight=w); edges.append({'src': s, 'dst': d, 'rel': rel, 'weight': w})
    for name in COMPONENTS:
        weave(('comp', name), {'kind': 'casmi-kg-component', 'name': name})
    for fam in FAMILY:
        weave(('fam', fam), {'kind': 'casmi-kg-family', 'name': fam})
    for name in COMPONENTS:
        if name in FAM_OF:
            link(cid[('comp', name)], cid[('fam', FAM_OF[name])], 'inFamily')
    lbrank, lbteam = {}, {}
    if a.lb:   # public leaderboard: member username -> team rank (groups are coarse rank bands)
        import csv
        for r in csv.DictReader(a.lb.open(encoding='utf-8-sig')):
            lbteam[r['TeamId']] = (int(r['Rank']), float(r['Score']), int(r['SubmissionCount']))
            for u in (r['TeamMemberUserNames'] or '').split(','):
                if u:
                    lbrank[u.lower()] = int(r['Rank'])
    gnb = collections.defaultdict(list)
    usage = collections.Counter(); co = collections.Counter(); comp_scores = collections.defaultdict(list); nbs = []
    slug2id = {str(r.get('slug')): str(r['kernel_id']) for r in idx}
    for r in idx:
        kid = str(r['kernel_id']); text = texts[kid].read_text(encoding='utf-8', errors='ignore') if kid in texts else ''
        low = (r.get('title') or '').lower()+'\n'+text.lower(); comps = sorted(n for n, rx in COMPONENTS.items() if re.search(rx, low))
        score = max([int(round(float(s)*1000)) for s in r.get('score_claims') or []] or [0])
        url = f"https://www.kaggle.com/code/{r['author']}/{r['slug']}"   # public attribution link to the original notebook
        nrec = {'kind': 'casmi-kg-notebook', 'kernel_id': int(kid), 'slug': str(r.get('slug') or ''), 'title': str(r.get('title') or '')[:200], 'url': url,
                'votes': int(r.get('votes') or 0), 'score_claim_milli': score, 'n_components': len(comps), 'has_code': 1 if r.get('has_code') else 0}
        c = weave(('nb', kid), nrec)
        for comp in comps:
            link(c, cid[('comp', comp)], 'usesMethod'); usage[comp] += 1
            if score:
                comp_scores[comp].append(score)
        for i, x in enumerate(comps):
            for y in comps[i+1:]:
                co[(x, y)] += 1
        dss = sorted({str(ds).split('/', 1)[-1] for ds in r.get('datasets') or []})   # dataset slug only (owners are usernames)
        for ds in dss:
            d = weave(('ds', ds), {'kind': 'casmi-kg-dataset', 'slug': ds}); link(c, d, 'usesDataset')
        par = r.get('fork_parent'); pk = slug2id.get(str(par).split('/', 1)[-1]) if par and str(par) != 'None' else None
        g = group_of(lbrank[str(r['author']).lower()]) if str(r['author']).lower() in lbrank else None
        if g:
            gnb[g[0]].append((c, comps))
        nbs.append({'id': int(kid), 't': nrec['title'], 's': nrec['slug'], 'u': url, 'v': nrec['votes'], 'sc': score, 'c': comps, 'd': dss, 'p': int(pk) if pk else None,
                    'g': g[0] if g else None})
    for n in nbs:
        if n['p'] and ('nb', str(n['p'])) in cid:
            link(cid[('nb', str(n['id']))], cid[('nb', str(n['p']))], 'forkOf')
    for (x, y), w in co.items():
        if w >= 3:
            link(cid[('comp', x)], cid[('comp', y)], 'coOccurs', w)
    groups_out = []
    if lbteam:
        bg = {str(r['tid']): r for r in json.loads(a.bg_rows.read_text())} if a.bg_rows and a.bg_rows.exists() else {}
        for gid, name, lo, hi in GROUPS:
            teams = [(tid, v) for tid, v in lbteam.items() if lo <= v[0] <= hi]
            if not teams:
                continue
            sc = sorted(v[1] for _, v in teams); sb = sorted(v[2] for _, v in teams)
            grec = {'kind': 'casmi-kg-lbgroup', 'gid': gid, 'name': name, 'rank_from': lo, 'rank_to': min(hi, max(v[0] for _, v in teams)), 'teams': len(teams),
                    'median_score_milli': int(round(1000*sc[len(sc)//2])), 'median_submissions': sb[len(sb)//2], 'notebooks': len(gnb[gid]), 'snapshot_lb': a.lb.stem[-19:]}
            gc = weave(('grp', gid), grec)
            for nbc, _ in gnb[gid]:
                link(nbc, gc, 'authorTeamIn')
            cnt = collections.Counter(x for _, cs in gnb[gid] for x in cs)
            for comp, w in cnt.items():
                link(gc, cid[('comp', comp)], 'groupUsesMethod', w)
            bgc = collections.Counter(bg[t]['cat'] for t, _ in teams if t in bg); tc = collections.Counter(bg[t]['ctier'] for t, _ in teams if t in bg)
            for k, w in bgc.items():
                link(gc, weave(('bg', k), {'kind': 'casmi-kg-background', 'name': BG[k]}), 'groupBackground', w)
            for k, w in tc.items():
                if k in TIER:
                    link(gc, weave(('tier', k), {'kind': 'casmi-kg-kaggle-tier', 'name': TIER[k]}), 'groupKaggleTier', w)
            groups_out.append({**{k: grec[k] for k in ('gid', 'name', 'rank_from', 'rank_to', 'teams', 'median_score_milli', 'median_submissions', 'notebooks')},
                               'components': dict(cnt), 'background': {BG[k]: w for k, w in bgc.items()}, 'tiers': {TIER[k]: w for k, w in tc.items() if k in TIER},
                               'teams_with_background': sum(bgc.values())})
    med = {k: sorted(v)[len(v)//2] for k, v in comp_scores.items() if len(v) >= 5}
    snap = time.strftime('%Y-%m-%d', time.gmtime())
    summary = {'name': 'casmi26-public-method-kg', 'snapshot': snap, 'notebooks': len(idx), 'records': len(recs), 'edges': len(edges), 'fabric_author': addr,
               'fabric_pub': pub, 'top_components': usage.most_common(), 'median_score_claim_milli_by_component': sorted(med.items(), key=lambda x: -x[1]),
               'cooccurrence': [[x, y, w] for (x, y), w in co.most_common() if w >= 3],
               'source': 'public Kaggle notebooks of the CASMI 2026 competition (metadata + detected method components; links to the originals)',
               'families': FAMILY, 'groups': groups_out,
               'node_kinds': dict(collections.Counter(r['record']['kind'] for r in recs)), 'edge_kinds': dict(collections.Counter(e['rel'] for e in edges))}
    root = crypto.merkle_root([crypto.sha256(json.dumps(x, sort_keys=True).encode()) for x in recs]).hex()   # leaves = sha256 of each signed record line
    summary['records_merkle_root'] = root
    (data/'records.jsonl').write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in recs))
    (data/'edges.jsonl').write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in edges))
    (data/'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    (web_dir/'graph.json').write_text(json.dumps({'summary': summary, 'notebooks': nbs}, separators=(',', ':'), ensure_ascii=False))
    print(json.dumps({k: summary[k] for k in ('notebooks', 'records', 'edges', 'fabric_author', 'records_merkle_root')}))


if __name__ == '__main__':
    sys.exit(main())
