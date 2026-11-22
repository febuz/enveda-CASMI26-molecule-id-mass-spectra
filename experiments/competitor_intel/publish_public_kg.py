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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, required=True); ap.add_argument('--repo', type=Path, required=True); a = ap.parse_args()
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
        nbs.append({'id': int(kid), 't': nrec['title'], 's': nrec['slug'], 'u': url, 'v': nrec['votes'], 'sc': score, 'c': comps, 'd': dss, 'p': int(pk) if pk else None})
    for n in nbs:
        if n['p'] and ('nb', str(n['p'])) in cid:
            link(cid[('nb', str(n['id']))], cid[('nb', str(n['p']))], 'forkOf')
    for (x, y), w in co.items():
        if w >= 3:
            link(cid[('comp', x)], cid[('comp', y)], 'coOccurs', w)
    med = {k: sorted(v)[len(v)//2] for k, v in comp_scores.items() if len(v) >= 5}
    snap = time.strftime('%Y-%m-%d', time.gmtime())
    summary = {'name': 'casmi26-public-method-kg', 'snapshot': snap, 'notebooks': len(idx), 'records': len(recs), 'edges': len(edges), 'fabric_author': addr,
               'fabric_pub': pub, 'top_components': usage.most_common(), 'median_score_claim_milli_by_component': sorted(med.items(), key=lambda x: -x[1]),
               'cooccurrence': [[x, y, w] for (x, y), w in co.most_common() if w >= 3],
               'source': 'public Kaggle notebooks of the CASMI 2026 competition (metadata + detected method components; links to the originals)'}
    root = crypto.merkle_root([crypto.sha256(json.dumps(x, sort_keys=True).encode()) for x in recs]).hex()   # leaves = sha256 of each signed record line
    summary['records_merkle_root'] = root
    (data/'records.jsonl').write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in recs))
    (data/'edges.jsonl').write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in edges))
    (data/'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    (web_dir/'graph.json').write_text(json.dumps({'summary': summary, 'notebooks': nbs}, separators=(',', ':'), ensure_ascii=False))
    print(json.dumps({k: summary[k] for k in ('notebooks', 'records', 'edges', 'fabric_author', 'records_merkle_root')}))


if __name__ == '__main__':
    sys.exit(main())
