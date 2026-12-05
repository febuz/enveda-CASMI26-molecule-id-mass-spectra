#!/usr/bin/env python3
"""Paper ↔ theory ↔ code knowledge-graph export (Claude, 02-12; issues #27/#15).

Builds everything from one source of truth (metadata/definitions.json + metadata/lint_report.json + metadata/official_scores.json
+ the chapters + the ChemField casmi-theory records):

  metadata/kg/lightrag_custom_kg.json   LightRAG `insert_custom_kg` payload: chunks (chapter sections), entities
                                        (definition, chapter, version, code_symbol, theory), relationships
                                        (defines, implementedBy, scored, mentions, citesTheory, formalises). Ingest: lightrag_ingest.py.
  metadata/kg/chemfield/theory-code/    ChemField/Knitweb fabric in the same schema as ms-identification/casmi26/theory-facts:
                                        signed records.jsonl (knitweb.fabric.attest, ~/.casmi26_private/kg_public_key, integer
                                        milli-points), CID edges.jsonl, lightrag_documents.jsonl, summary.json (Merkle root).
                                        STAGING ONLY: publishing to the public Knitweb/chemfield repo needs the owner's OK.
  metadata/kg/theory_crosscheck.json    numbers in ChemField theory formulas that should equal registry constants.

Code symbols carry their GitNexus uid (repo alias casmi26-wt-v32) when --gitnexus is given, so `gitnexus context -u <uid>`
jumps from a formula in the paper to its callers/callees.
Usage: python3 kg_export.py [--gitnexus] [--no-sign]"""
from __future__ import annotations
import argparse, collections, datetime as dt, hashlib, json, re, subprocess
from pathlib import Path

PAPER = Path(__file__).resolve().parent; ROOT = PAPER.parents[1]; CH = PAPER/'hoofdstukken'; META = PAPER/'metadata'; OUT = META/'kg'
CHEMFIELD_THEORY = Path.home()/'repo/knitweb-chemfield/ms-identification/casmi26/theory-facts/lightrag_documents.jsonl'
import os
GN_REPO = os.environ.get('GN_REPO') or re.sub(r'^casmi2026-wt-', 'casmi26-wt-', ROOT.name.lower().replace('_', '-'))   # same rule as refresh_paper_graph.sh
SEP = '<SEP>'   # LightRAG GRAPH_FIELD_SEP
VREF = re.compile(r'(?<![+/\w])(V\d{1,2}[a-z]?)\b')
THEORY_FOR = {'W_COMP': ['T-coverage-factor'], 'RR25': ['T-rank1-asymmetry'], 'MRR25': ['T-bayes-rank', 'T-rank1-asymmetry'],
              'LB_RES': ['T-winners-curse'], 'BOOT_STRAT': ['T-winners-curse'], 'E5': ['T-prior-factorization'], 'BIO5': ['T-prior-factorization'],
              'ICEGL_FUSION': ['T-generative-forward'], 'CAS9_X7': ['T-contrastive-infonce'], 'MSP_COS': ['T-generative-forward']}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sections(path):
    """Split a chapter into (heading, text) sections on ##-headings; the part before the first ## is the chapter intro."""
    text = path.read_text(); title = next((l[2:].strip() for l in text.splitlines() if l.startswith('# ')), path.stem)
    parts, cur, buf = [], title, []
    for line in text.splitlines():
        if line.startswith('## '):
            parts.append((cur, '\n'.join(buf).strip())); cur, buf = line[3:].strip(), []
        else:
            buf.append(line)
    parts.append((cur, '\n'.join(buf).strip()))
    return title, [(h, t) for h, t in parts if t]


def gitnexus_uid(file, symbol):
    r = subprocess.run(['gitnexus', 'context', symbol, '-r', GN_REPO, '-f', file], capture_output=True, text=True, timeout=120, cwd=ROOT)
    m = re.search(r'\{.*\}', r.stdout, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        return None
    s = d.get('symbol') or {}
    return {'uid': s.get('uid'), 'start': (s.get('startLine') or 0) + 1, 'end': (s.get('endLine') or 0) + 1,   # GitNexus lines are 0-based
            'callers': len(d.get('incoming') or {}), 'callees': len(d.get('outgoing') or {})} if s.get('uid') else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--gitnexus', action='store_true'); ap.add_argument('--no-sign', action='store_true'); a = ap.parse_args()
    reg = json.loads((META/'definitions.json').read_text()); lint = json.loads((META/'lint_report.json').read_text())
    scores = json.loads((META/'official_scores.json').read_text())
    off = {}
    for r in scores['submissions']:
        if r['status'] == 'COMPLETE' and r['public_score'] not in (None, '') and r['version']:
            off.setdefault(r['version'], r)   # newest first in the API readback
    theory = {}
    if CHEMFIELD_THEORY.exists():
        for l in CHEMFIELD_THEORY.open():
            d = json.loads(l)
            if d['kind'] == 'casmi-theory':
                theory[d['id']] = d
    chunks, ents, rels, rels_later, formal_later = [], {}, [], [], []
    chunk_ids = set()
    def chunk(cid, content, path, k=0):
        if cid not in chunk_ids:
            chunk_ids.add(cid); chunks.append({'content': content, 'source_id': cid, 'chunk_order_index': k, 'file_path': path})
        return cid
    def ent(name, typ, desc, src):
        assert src in chunk_ids, (name, src)
        ents.setdefault(name, {'entity_name': name, 'entity_type': typ, 'description': desc, 'source_id': src})
    def rel(s, t, kw, desc, src, w=1.0):
        assert src in chunk_ids, (s, t, src)
        rels.append({'src_id': s, 'tgt_id': t, 'keywords': kw, 'description': desc, 'source_id': src, 'weight': w})
    # chapters + sections (chunks), version mentions
    chap_name, sec_chunks = {}, collections.defaultdict(list)
    for p in sorted(CH.glob('*.md')):
        num = p.name.split('_')[0]; title, secs = sections(p); cname = f'H{num} {title}'; chap_name[num] = cname
        for k, (h, t) in enumerate(secs):
            cid = f'ch{num}#{k:02d}'
            chunk(cid, f'{cname} — {h}\n\n{t}', str(p.relative_to(ROOT)), k)
            sec_chunks[num].append((cid, h, t))
        ent(cname, 'chapter', f'Hoofdstuk {num} van de monografie: {title}. Bron: {p.relative_to(ROOT)} (sha256 {sha(p.read_bytes())[:12]}).', sec_chunks[num][0][0])
        seen_v = collections.defaultdict(set)
        for cid, h, t in sec_chunks[num]:
            for v in set(VREF.findall(t)):
                if v in off:
                    seen_v[v].add(cid)
        for v, cids in seen_v.items():
            rel(cname, v, 'mentions', f'{cname} bespreekt {v} (secties {", ".join(sorted(cids))}).', sorted(cids)[0], w=float(len(cids)))
    # versions with official scores (one chunk each, so the entity has a real source)
    for v, r in off.items():
        vc = chunk(f'ver:{v}', f"Officiële inzending {v}: {r['label']}, Kaggle-ref {r['ref']}, {r['date'][:16]} UTC, publieke MRR@25 {r['public_score']} (geauthenticeerde uitlezing, metadata/official_scores.json).", 'docs/monografie_20261119/metadata/official_scores.json')
        ent(v, 'version', f"Inzending {r['label']} (Kaggle-ref {r['ref']}, {r['date'][:16]} UTC): publieke MRR@25 {r['public_score']}.", vc)
        rels_later.append((v, 'MRR25', 'scored', f"{v} scoorde publiek {r['public_score']} (MRR@25, ref {r['ref']}).", vc, float(r['public_score'])))
    # definitions, code anchors, theory links
    anchors = lint.get('anchors', {}); xcheck = []
    for d in reg['definitions']:
        did = d['id']; src = set()
        dc = chunk(f'def:{did}', f"Definitie {did} — {d['name']}\n\nFormule: {d['latex']}\n\n{d['plain']}\n\nBereik: {d['scope']}; eenheid: {d['unit']}; parameters: {json.dumps(d.get('params', {}), ensure_ascii=False)}.", 'docs/monografie_20261119/metadata/definitions.json')
        for ref in d.get('defined_in', []):
            num = ref['chapter']; cands = sec_chunks.get(num, [])
            hit = [c for c, h, _ in cands if ref.get('heading') and h == ref['heading']] or [c for c, _, t in cands if any(k in t for k in d.get('keywords', []) + [did])] or [c for c, _, _ in cands[:1]]
            src.update(hit)
            if num in chap_name:
                rel(chap_name[num], did, 'defines', f"{chap_name[num]} definieert {d['name']} (secties {', '.join(sorted(hit))}).", sorted(hit)[0] if hit else dc)
        desc = (f"{d['name']}. Formule (LaTeX): {d['latex']}. {d['plain']} Bereik: {d['scope']} ({reg['scopes'][d['scope']]}). Eenheid: {d['unit']}. "
                f"Parameters: {json.dumps(d.get('params', {}), ensure_ascii=False)}." + (f" Status: {d['status']}." if d.get('status') else ''))
        ent(did, 'definition', desc, dc)
        for c, res in zip(d.get('code', []), anchors.get(did, [])):
            sym = f"code:{c['file']}:{res.get('line')}::{c['symbol']}"
            gn = gitnexus_uid(c['file'], c['symbol']) if a.gitnexus else None
            line = res.get('line'); blob = res.get('blob_sha')
            cdesc = (f"{c['symbol']} in {c['file']}" + (f", regel {line}" if line else '') + (f", blob {blob[:12]}" if blob else ', niet gecommit')
                     + (f"; GitNexus-uid {gn['uid']} (regels {gn['start']}–{gn['end']}, {gn['callers']} aanroepers, {gn['callees']} aangeroepen)" if gn else '') + '.')
            cc = chunk(sym, f"Code-anker van {did}: {cdesc}\nPatroon: {c['pattern']}", c['file'])
            ent(sym, 'code_symbol', cdesc, cc)
            rel(did, sym, 'implementedBy', f"{did} is geïmplementeerd in {c['file']}:{line} (patroon '{c['pattern'][:80]}').", cc)
        for t in THEORY_FOR.get(did, []):
            if t in theory:
                formal_later.append((did, t, dc))
        # cross-check: numbers in a linked ChemField formula that should equal registry params
        for t in THEORY_FOR.get(did, []):
            if t in theory and d.get('params'):
                f = next((x[9:] for x in theory[t]['text'].splitlines() if x.startswith('Formula:')), '')
                nums = {round(float(x), 4) for x in re.findall(r'\d+\.\d+', f)}; mine = {round(float(v), 4) for v in d['params'].values() if isinstance(v, (int, float))}
                if nums:
                    xcheck.append({'definition': did, 'theory': t, 'theory_formula': f, 'theory_numbers': sorted(nums), 'registry_numbers': sorted(mine),
                                   'consistent': nums <= mine or not (nums & {0.25, 0.2, 0.55, 0.28, 0.52, 0.9, 0.4, 0.15, 0.1})})
    for t, d in theory.items():
        txt = d['text']; tc = chunk(f'theory:{t}', txt, 'chemfield:ms-identification/casmi26/theory-facts/lightrag_documents.jsonl'); ent(t, 'theory', txt[:1500], tc)
        refs = next((x[13:] for x in txt.splitlines() if x.startswith('Chapter/Ref:')), '')
        for num in set(re.findall(r'H(\d{1,3})', refs)):
            num = f'{int(num):02d}' if int(num) < 10 else str(int(num))
            if num in chap_name:
                rel(chap_name[num], t, 'citesTheory', f'{chap_name[num]} onderbouwt of gebruikt {t}.', sec_chunks[num][0][0] if sec_chunks[num] else tc)
    for did, t, dc in formal_later:
        rel(did, t, 'formalises', f'{did} is een operationele vorm van de ChemField-theorie {t}.', dc)
    for v, tgt, kw, desc, vc, w in rels_later:   # targets (MRR25) exist only after the definitions pass
        rel(v, tgt, kw, desc, vc, w)
    names = set(ents)
    dangling = [r for r in rels if r['src_id'] not in names or r['tgt_id'] not in names]
    assert not dangling, dangling[:3]
    kg = {'chunks': chunks, 'entities': list(ents.values()), 'relationships': rels}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'lightrag_custom_kg.json').write_text(json.dumps(kg, ensure_ascii=False) + '\n')
    # numeric check of the dilution law M(N, q) = (1 - (1-q)^(N+1)) / ((N+1) q) wherever a theory record quotes a value
    for t, d in theory.items():
        for N, q, val in re.findall(r'M\((\d+),\s*([\d.]+)\)\s*=\s*([\d.]+)', d['text']):
            N, q, val = int(N), float(q), float(val); exact = (1 - (1 - q)**(N + 1)) / ((N + 1) * q); dec = len(str(val).split('.')[1])
            xcheck.append({'theory': t, 'check': f'M({N}, {q})', 'quoted': val, 'exact': round(exact, 4), 'consistent': round(exact, dec) == val})
    (OUT/'theory_crosscheck.json').write_text(json.dumps(xcheck, indent=1, ensure_ascii=False) + '\n')
    # ChemField fabric (definitions, code symbols, versions; theory links by slug) — staging only
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    nodes = []
    for e in ents.values():
        if e['entity_type'] in ('definition', 'code_symbol', 'version'):
            rec = {'kind': {'definition': 'casmi-definition', 'code_symbol': 'casmi-code-anchor', 'version': 'casmi-official-fact'}[e['entity_type']],
                   'slug': e['entity_name'], 'text': e['description'][:2000]}
            if e['entity_type'] == 'version':
                rec['score_milli'] = int(round(float(off[e['entity_name']]['public_score']) * 1000)); rec['evidence_status'] = 'official_lb'
            elif e['entity_type'] == 'definition':
                d = next(x for x in reg['definitions'] if x['id'] == e['entity_name']); rec.update(scope=d['scope'], unit=d['unit'], latex=d['latex'], evidence_status='registry_definition')
            else:
                rec['evidence_status'] = 'code_anchor'
            nodes.append(rec)
    fab = OUT/'chemfield/theory-code'; fab.mkdir(parents=True, exist_ok=True)
    slugs = {n['slug'] for n in nodes}
    edges = [(r['src_id'], r['tgt_id'], r['keywords'], r['description'][:300]) for r in rels if r['src_id'] in slugs and (r['tgt_id'] in slugs or r['tgt_id'] in theory)]
    if a.no_sign:
        recs = [{'cid': None, 'record': dict(n), 'sig': None, 'author_pub': None} for n in nodes]; merkle = None; author = None
        cid_of = {n['slug']: n['slug'] for n in nodes}
    else:
        from knitweb.core import crypto
        from knitweb.fabric.attest import attest, verify_record
        from knitweb.fabric.web import Web
        priv = (Path.home()/'.casmi26_private/kg_public_key').read_text().strip(); author = crypto.address(crypto.public_from_private(priv)); web = Web(); recs = []; cid_of = {}
        for n in nodes:
            att = attest({**n, 'author': author}, priv, author_field='author')   # no timestamp in the signed payload: CIDs change only when content changes
            assert verify_record(att.record, att.author_pub, att.sig), n['slug']
            cid = web.weave(att.record); cid_of[n['slug']] = cid
            recs.append({'cid': cid, 'record': att.record, 'sig': att.sig, 'author_pub': att.author_pub})
        merkle = crypto.merkle_root([crypto.sha256(json.dumps({'record': r['record'], 'sig': r['sig'], 'author_pub': r['author_pub']}, sort_keys=True).encode()) for r in recs]).hex()
    theory_cid = {t: d.get('cid') for t, d in theory.items()}
    with (fab/'records.jsonl').open('w') as f:
        for r in recs:
            f.write(json.dumps(r, sort_keys=True, ensure_ascii=False) + '\n')
    with (fab/'edges.jsonl').open('w') as f:
        for s, t, k, note in edges:
            f.write(json.dumps({'src': cid_of[s], 'dst': cid_of.get(t) or theory_cid.get(t), 'rel': k, 'note': note, 'src_slug': s, 'dst_slug': t}, sort_keys=True, ensure_ascii=False) + '\n')
    with (fab/'lightrag_documents.jsonl').open('w') as f:
        for r in recs:
            rr = r['record']; f.write(json.dumps({'id': rr['slug'], 'cid': r['cid'], 'kind': rr['kind'], 'evidence_status': rr['evidence_status'], 'text': f"[{rr['kind']}] {rr['slug']}\n{rr['text']}"}, ensure_ascii=False) + '\n')
    summ = {'name': 'CASMI 2026 — paper definitions ↔ code ↔ official facts (theory-code)', 'snapshot_utc': now, 'records': len(recs), 'edges': len(edges),
            'counts_by_kind': dict(collections.Counter(n['kind'] for n in nodes)), 'counts_by_rel': dict(collections.Counter(e[2] for e in edges)),
            'fabric_author': author, 'merkle_root': merkle, 'signed_records_verified': not a.no_sign,
            'lightrag': {'chunks': len(chunks), 'entities': len(ents), 'relationships': len(rels)}, 'git_head': lint.get('git_head'),
            'publication': 'staging only; publishing to the public Knitweb/chemfield repo requires the owner\'s OK (competition runs until 14-12)'}
    bad = [x for x in xcheck if not x['consistent']]
    summ['theory_crosscheck_mismatches'] = len(bad)
    (fab/'summary.json').write_text(json.dumps(summ, indent=1, ensure_ascii=False) + '\n'); print(json.dumps(summ, ensure_ascii=False))
    if bad:
        print('THEORY CROSS-CHECK MISMATCH:', json.dumps(bad, ensure_ascii=False)[:800])


if __name__ == '__main__':
    main()
