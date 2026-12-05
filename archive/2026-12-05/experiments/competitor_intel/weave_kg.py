"""Weave the collected CASMI26 writeups into a private Knitweb knowledge graph + a LightRAG corpus (owner 22-11).

Data lives on ehhauwert's Google Drive (CASMI26_Competitor_Intel/), not on this computer; only the signing key and the
token salt stay local in ~/.casmi26_private. Authors appear as pseudonymous member tokens (vbm1...), never as names.
Records are signed, content-addressed Knitweb fibers (integers only; scores as milli-points). The fabric is NOT announced
on any relay (competitive intelligence, private).
Entities: notebook, author-token, method component, dataset asset. Relations: authoredBy, forkOf, usesDataset, usesMethod,
claimsScore (on the record), coOccurs (component x component, weighted).
Usage: python weave_kg.py --root "<Drive>/CASMI26_Competitor_Intel"
"""
from pathlib import Path
import argparse, collections, hashlib, hmac, json, re, sys

from knitweb.core import crypto
from knitweb.fabric.attest import attest
from knitweb.fabric.web import Web

PRIV = Path.home()/'.casmi26_private'
COMPONENTS = {
    'DreaMS': r'\bdreams\b', 'MIST': r'\bmist\b', 'ICEBERG': r'iceberg', 'GLACIER': r'glacier', 'FIORA': r'fiora', 'CFM-ID': r'cfm[-_ ]?id|\bcfm\b',
    'SIRIUS/CSI:FingerID': r'sirius|csi[:\- ]?fingerid', 'MetFrag': r'metfrag', 'MAGMa': r'\bmagma\b', 'MassSpecGym': r'massspecgym', 'Spec2Vec': r'spec2vec',
    'MS2DeepScore': r'ms2deepscore', 'JESTR': r'jestr', 'FOAM': r'\bfoam\b', 'PubChem': r'pubchem', 'COCONUT': r'coconut', 'LOTUS': r'\blotus\b',
    'NPAtlas': r'npatlas', 'documentation prior': r'popularity|doc(umentation)?[_ ]prior|\blsid\b|pmid', 'NP prior': r'np[_ ]?prior|natural[- ]product prior',
    'APRIOR': r'\baprior\b', 'UNIQ': r'\buniq\b', 'rank-1 lock': r'rank[-_ ]?1[-_ ]?lock|lock(ed)? rank', 'lib_max gate': r'lib_max|lib[_ ]hit[_ ]gate',
    'RRF': r'\brrf\b|reciprocal rank', 'LightGBM': r'lightgbm|\blgbm\b', 'LambdaRank': r'lambdarank|lambda[_ ]rank', 'XGBoost': r'xgboost', 'CatBoost': r'catboost',
    'transformer': r'transformer', 'GNN': r'\bgnn\b|graph neural', 'fingerprint net': r'fpnet|fingerprint (net|model|predict)', 'Morgan/ECFP': r'morgan|ecfp',
    'cosine similarity': r'cosine', 'entropy similarity': r'entropy[_ ]sim|spectral entropy', 'modified cosine': r'modified[_ ]cosine',
    'analog/network propagation': r'analog|neighbo(u)?r[_ ]network|propagat', 'fragment rescoring': r'fragment', 'tautomer canonical key': r'tautomer',
    'adduct handling': r'adduct', 'collision energy': r'collision[_ ]energy|\bce\b', 'BRICS / generation': r'brics|de ?novo|generat', 'faiss/kNN': r'faiss|\bknn\b',
    'ensemble/blend': r'ensemble|blend|stack', 'pseudo-label': r'pseudo[-_ ]?label', 'external library': r'ext(ernal)?[_ ]?lib',
}


def token_member(user, key):
    d = hmac.new(key, f'member:{user}'.encode(), hashlib.sha256).digest()[:15]
    b32 = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'; bits = int.from_bytes(d, 'big')
    return 'vbm1' + ''.join(b32[(bits >> (5*i)) & 31] for i in range(24))[::-1]


def anon_ref(ref, key):   # "owner/slug" -> "vbm1.../slug" (owners are usernames)
    if not ref or '/' not in str(ref):
        return ref
    o, s = str(ref).split('/', 1); return f'{token_member(o, key)[:14]}/{s}'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--root', type=Path, required=True); a = ap.parse_args()
    src = a.root/'writeups'; fab = a.root/'knitweb_fabric'; rag = a.root/'lightrag_corpus'; fab.mkdir(parents=True, exist_ok=True); rag.mkdir(exist_ok=True)
    salt = (PRIV/'tracker_salt.bin').read_bytes(); keyf = PRIV/'kg_key'
    if not keyf.exists():
        keyf.write_text(crypto.generate_keypair()[0]); keyf.chmod(0o600)
    priv = keyf.read_text().strip(); addr = crypto.address(crypto.public_from_private(priv))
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
    usage = collections.Counter(); co = collections.Counter(); comp_scores = collections.defaultdict(list); n_text = 0
    for r in idx:
        kid = str(r['kernel_id']); text = texts[kid].read_text(encoding='utf-8', errors='ignore') if kid in texts else ''
        low = (r.get('title') or '').lower()+'\n'+text.lower(); comps = sorted(n for n, rx in COMPONENTS.items() if re.search(rx, low))
        score = max([int(round(float(s)*1000)) for s in r.get('score_claims') or []] or [0])
        author = token_member(str(r['author']), salt)
        nrec = {'kind': 'casmi-kg-notebook', 'kernel_id': int(r['kernel_id']), 'slug': str(r.get('slug') or ''), 'votes': int(r.get('votes') or 0),
                'score_claim_milli': score, 'n_components': len(comps), 'has_code': 1 if r.get('has_code') else 0}
        c = weave(('nb', kid), nrec); a_ = weave(('author', author), {'kind': 'casmi-kg-author', 'token': author}); link(c, a_, 'authoredBy')
        for comp in comps:
            link(c, cid[('comp', comp)], 'usesMethod'); usage[comp] += 1
            if score:
                comp_scores[comp].append(score)
        for i, x in enumerate(comps):
            for y in comps[i+1:]:
                co[(x, y)] += 1
        for ds in r.get('datasets') or []:
            d = weave(('ds', anon_ref(ds, salt)), {'kind': 'casmi-kg-dataset', 'ref': anon_ref(ds, salt)}); link(c, d, 'usesDataset')
        if text:
            n_text += 1
            (rag/f'{kid}.txt').write_text(f"Notebook {r.get('slug')} (auteur {author[:14]}, stemmen {r.get('votes')}, scoreclaim {score/1000 if score else 'geen'})\n"
                                          f"Componenten: {', '.join(comps)}\n\n{text[:60000]}", encoding='utf-8')
    for r in idx:   # fork lineage (only when the parent is also a CASMI notebook in the set)
        par = r.get('fork_parent')
        if par:
            slug = str(par).split('/', 1)[-1]; pk = next((str(x['kernel_id']) for x in idx if x.get('slug') == slug), None)
            if pk and ('nb', pk) in cid:
                link(cid[('nb', str(r['kernel_id']))], cid[('nb', pk)], 'forkOf')
    for (x, y), w in co.items():
        if w >= 3:
            link(cid[('comp', x)], cid[('comp', y)], 'coOccurs', w)
    (fab/'records.jsonl').write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in recs))
    (fab/'edges.jsonl').write_text(''.join(json.dumps(x, sort_keys=True)+'\n' for x in edges))
    # explorer graph + summary for the paper / tracker
    nodes = [{'id': c, 'label': (k[1] if k[0] in ('comp', 'author', 'ds') else k[1]), 'type': k[0]} for k, c in cid.items()]
    (fab/'explorer-graph.json').write_text(json.dumps({'nodes': nodes, 'edges': edges}))
    med = {k: sorted(v)[len(v)//2] for k, v in comp_scores.items() if len(v) >= 5}
    summary = {'notebooks': len(idx), 'with_text': n_text, 'records': len(recs), 'edges': len(edges), 'fabric_author': addr,
               'top_components': usage.most_common(25), 'median_score_claim_milli_by_component': sorted(med.items(), key=lambda x: -x[1])[:25],
               'top_cooccurrence': [[f'{x}+{y}', w] for (x, y), w in co.most_common(15)]}
    (fab/'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False)); print(json.dumps({k: summary[k] for k in ('notebooks', 'with_text', 'records', 'edges')}))


if __name__ == '__main__':
    sys.exit(main())
