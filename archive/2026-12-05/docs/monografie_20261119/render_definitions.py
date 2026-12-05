#!/usr/bin/env python3
"""Render the managed blocks of chapter 128 from metadata/definitions.json + metadata/lint_report.json + the KG export
(Claude, 02-12; issues #27/#15). Only the text between the DEFINITIONS/THEORY_CODE markers is rewritten; the rest of the
chapter is ordinary hand-written text. Run after paper_lint.py and kg_export.py (refresh_paper_graph.sh does this)."""
from __future__ import annotations
import json, re
from pathlib import Path

PAPER = Path(__file__).resolve().parent; META = PAPER/'metadata'
CHAPTER = PAPER/'hoofdstukken/128_notatie_definities_en_de_koppeling_theorie_code.md'
FRONT_SYMBOLS = PAPER/'voorwerk/05_symbolen.md'
SCOPE_NL = {'official_public': 'publiek klassement', 'end_to_end_freshdev': 'end-to-end FRESHDEV', 'pool': 'vaste pool',
            'offline_stratum': 'offline stratum', 'decision_rule': 'beslisregel', 'production_score': 'productiescore', 'theory': 'theorie'}


def fmt(v):
    return str(v).replace('.', ',') if isinstance(v, float) else str(v)


def block(name, body):
    return f'<!-- {name}:START registry -->\n{body.rstrip()}\n<!-- {name}:END registry -->'


def main():
    reg = json.loads((META/'definitions.json').read_text()); lint = json.loads((META/'lint_report.json').read_text())
    kg = json.loads((META/'kg/lightrag_custom_kg.json').read_text()) if (META/'kg/lightrag_custom_kg.json').exists() else {'relationships': [], 'entities': []}
    gn = {}
    for e in kg['entities']:
        if e['entity_type'] == 'code_symbol':
            m = re.search(r'GitNexus-uid (\S+)', e['description']); gn[e['entity_name']] = m.group(1) if m else None
    theo = {}
    for r in kg['relationships']:
        if r['keywords'] == 'formalises':
            theo.setdefault(r['src_id'], []).append(r['tgt_id'])
    defs = []
    for d in reg['definitions']:
        anchors = lint['anchors'].get(d['id'], [])
        where = ', '.join(f"H{x['chapter']}" + (f" §‘{x['heading']}’" if x.get('heading') else '') for x in d.get('defined_in', [])) or '—'
        params = '; '.join(f'{k} = {fmt(v)}' for k, v in d.get('params', {}).items()) or '—'
        code = '; '.join(f"`{a['file']}:{a['line']}`" if a.get('line') else f"`{a['file']}` (onopgelost)" for a in anchors) or '— (geen code; zie externe bron)' + (f": `{d['external_ref']}`" if d.get('external_ref') else '')
        defs.append(f"### {d['id']}: {d['name']}\n\n$${d['latex']}$$\n\n{d['plain']}\n\n"
                    f"- **Bereik:** {SCOPE_NL[d['scope']]}. **Eenheid:** {d['unit']}." + (f" **Status:** {d['status']}." if d.get('status') else '') + "\n"
                    f"- **Parameters:** {params}." + (f" **Voorwaarden:** {', '.join(d['constraints'])}." if d.get('constraints') else '') + "\n"
                    f"- **Gedefinieerd in:** {where}. **Code:** {code}.\n")
    rows = ['| Definitie | Bereik | Code (bestand:regel) | GitNexus-uid | ChemField-theorie |', '|---|---|---|---|---|']
    for d in reg['definitions']:
        anchors = lint['anchors'].get(d['id'], [])
        if not anchors:
            rows.append(f"| {d['id']} | {SCOPE_NL[d['scope']]} | — | — | {', '.join(theo.get(d['id'], [])) or '—'} |"); continue
        for i, a in enumerate(anchors):
            key = f"code:{a['file']}:{a.get('line')}::" + d['code'][i]['symbol']
            rows.append(f"| {d['id'] if i == 0 else ''} | {SCOPE_NL[d['scope']] if i == 0 else ''} | `{a['file']}:{a.get('line')}` | "
                        f"{('`' + gn[key] + '`') if gn.get(key) else '— (in een notebookstring)'} | {', '.join(theo.get(d['id'], [])) if i == 0 else ''} |")
    stamp = f"_Gegenereerd uit `metadata/definitions.json` ({len(reg['definitions'])} definities) en `metadata/lint_report.json` (git {lint['git_head'][:10]}, {lint['utc'][:16]} UTC). Lint: {lint['counts']['error']} fouten, {lint['counts']['warn']} waarschuwingen, {lint['score_claims_checked']} scoreclaims en {lint['commit_refs_checked']} commitverwijzingen gecontroleerd._"
    b1 = block('DEFINITIONS', stamp + '\n\n' + '\n'.join(defs)); b2 = block('THEORY_CODE', '\n'.join(rows))
    s = CHAPTER.read_text()
    for name, b in (('DEFINITIONS', b1), ('THEORY_CODE', b2)):
        s, n = re.subn(rf'<!-- {name}:START registry -->.*?<!-- {name}:END registry -->', lambda _: b, s, flags=re.S)
        assert n == 1, f'{name} markers missing in {CHAPTER.name}'
    CHAPTER.write_text(s); print('rendered', CHAPTER.name, len(s))
    srows = ['| Symbool | Betekenis | Register | Zie ook |', '|---|---|---|---|']
    for d in reg['definitions']:
        for y in d.get('symbols', []):
            srows.append(f"| ${y['tex']}$ | {y['betekenis']} | {d['id']} (H128) | {('$' + y['zie'] + '$') if y.get('zie') else '—'} |")
    f = FRONT_SYMBOLS.read_text()
    f, n = re.subn(r'<!-- SYMBOLS:START registry -->.*?<!-- SYMBOLS:END registry -->', lambda _: block('SYMBOLS', '\n'.join(srows)), f, flags=re.S)
    assert n == 1, 'SYMBOLS markers missing in voorwerk/05_symbolen.md'
    FRONT_SYMBOLS.write_text(f); print('rendered', FRONT_SYMBOLS.name, len(srows) - 2, 'symbols')


if __name__ == '__main__':
    main()
