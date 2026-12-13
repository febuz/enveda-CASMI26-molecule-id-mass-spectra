"""Case document (PDF) from one typed CaseRecord (12-12-2026, Claude 0440f7).

Order: result and cause first, then structures, input data (tables, spectra, explained peaks), the pretrained models' view,
the candidates with the JEV verdict, choice and confidence, the JEV ranker; appendices: logic per candidate, tokens, rules.

Follows the adjusted construction of WERKDOCUMENT_case_pdf_constructie.md (the PDF only shows logged results, nothing is
recomputed; appendices: logic per SMILES candidate and per token of the top-1) and adds the case analysis: input data, the
pretrained models' view, JEV verdict per candidate, typed choice/confidence, the JEV ranker and where the truth landed.
File name carries the case's MRR: MRR011_<case>_<version>.pdf is MRR 0.11. bin_of() gives the MRR folder.
"""
from __future__ import annotations

import io
import os
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Line, String
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BINS = (('MRR0-02', 0.0, 0.2), ('MRR02-04', 0.2, 0.4), ('MRR04-06', 0.4, 0.6), ('MRR06-08', 0.6, 0.8), ('MRR08-10', 0.8, 1.01))
_FONT = None


def bin_of(mrr):
    return next(n for n, lo, hi in BINS if lo <= mrr < hi)


def file_name(mrr, case_id, version):
    return f'MRR{int(round(100 * mrr)):03d}_{case_id}_{version}.pdf'


def _fonts():
    global _FONT
    if _FONT:
        return _FONT
    for reg, bold in (('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
                      ('/System/Library/Fonts/Supplemental/Arial Unicode.ttf', '/System/Library/Fonts/Supplemental/Arial Unicode.ttf')):
        if os.path.exists(reg):
            pdfmetrics.registerFont(TTFont('Case', reg))
            pdfmetrics.registerFont(TTFont('CaseB', bold if os.path.exists(bold) else reg))
            from reportlab.lib.fonts import addMapping
            for b, i, f in ((0, 0, 'Case'), (1, 0, 'CaseB'), (0, 1, 'Case'), (1, 1, 'CaseB')):
                addMapping('Case', b, i, f)
            _FONT = ('Case', 'CaseB')
            return _FONT
    _FONT = ('Helvetica', 'Helvetica-Bold')
    return _FONT


def _styles():
    f, fb = _fonts()
    return {'h1': ParagraphStyle('h1', fontName=fb, fontSize=14, leading=18, spaceAfter=4),
            'h2': ParagraphStyle('h2', fontName=fb, fontSize=10.5, leading=14, spaceBefore=8, spaceAfter=3, textColor=colors.HexColor('#1f3a5f')),
            'b': ParagraphStyle('b', fontName=f, fontSize=8.2, leading=11, spaceAfter=3),
            'c': ParagraphStyle('c', fontName=f, fontSize=6.6, leading=8, alignment=TA_LEFT),
            'ch': ParagraphStyle('ch', fontName=fb, fontSize=6.6, leading=8)}


def nl(x, d=3):
    if x is None or (isinstance(x, float) and x != x):
        return '–'
    if isinstance(x, bool):
        return 'ja' if x else 'nee'
    if isinstance(x, int):
        return str(x)
    return f'{x:.{d}f}'.replace('.', ',')


def dec(s):
    """Decimal commas in running text; numbers only (identifiers and SMILES are never passed here)."""
    return re.sub(r'(?<=\d)\.(?=\d)', ',', str(s))


def _structures(S, rec):
    """One row of drawings: the truth and the candidates at ranks 1-3 (RDKit, PNG). Empty list when RDKit cannot draw."""
    try:
        from rdkit import Chem
        from rdkit.Chem.Draw import rdMolDraw2D
    except Exception:
        return []
    v, t = rec['notebook'], rec['truth']
    items = []
    if t:
        r = t['rank'].get(v)
        items.append((t['smiles'], f'waarheid ({"rang " + str(r) if r else "niet in de top-25"}), {t["formula"]}'))
    items += [(c['smiles'], f'rang {c["rank"]}{" = waarheid" if c["is_truth"] else ""}, {c["formula"]}') for c in rec['candidates'][:3]]
    cells, caps = [], []
    for smi, cap in items:
        m = Chem.MolFromSmiles(smi)
        if m is None:
            continue
        d = rdMolDraw2D.MolDraw2DCairo(360, 270)
        d.drawOptions().bondLineWidth = 1.4
        d.drawOptions().padding = 0.06
        rdMolDraw2D.PrepareAndDrawMolecule(d, m)
        d.FinishDrawing()
        cells.append(Image(io.BytesIO(d.GetDrawingText()), width=44 * mm, height=33 * mm))
        caps.append(Paragraph(escape(cap), S['c']))
    if not cells:
        return []
    tb = Table([cells, caps], colWidths=[46 * mm] * len(cells))
    tb.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOX', (0, 0), (-1, -1), 0.25, colors.HexColor('#b8c2cc'))]))
    return [tb, Spacer(1, 3)]


C_TRUTH, C_TOP1, C_BOTH, C_NONE = (colors.HexColor(x) for x in ('#2e7d32', '#d9822b', '#1f3a5f', '#9aa5b1'))


def _spectrum(sp, peaks, fonts):
    """Stick plot of the (at most 40) logged peaks; the ten strongest are coloured by which formula explains them."""
    w, h, x0, y0 = 180 * mm, 32 * mm, 8 * mm, 5 * mm
    d = Drawing(w, h)
    hi = max([p['mz'] for p in sp['top_peaks']] + [sp['precursor_mz']]) * 1.04
    top = max((p['intensity'] for p in sp['top_peaks']), default=1.0) or 1.0
    X = lambda m: x0 + m / hi * (w - x0 - 2 * mm)
    Y = lambda i: y0 + i / top * (h - y0 - 9 * mm)
    d.add(Line(x0, y0, w - 2 * mm, y0, strokeWidth=0.5, strokeColor=colors.HexColor('#5f6b76')))
    ex = {round(p['mz'], 4): p for p in peaks if p['spectrum_id'] == sp['spectrum_id']}
    for p in sorted(sp['top_peaks'], key=lambda p: p['intensity']):
        e = ex.get(round(p['mz'], 4))
        c = C_NONE if e is None or not (e['truth_ion'] or e['top1_ion']) else C_BOTH if e['truth_ion'] and e['top1_ion'] else C_TRUTH if e['truth_ion'] else C_TOP1
        d.add(Line(X(p['mz']), y0, X(p['mz']), Y(p['intensity']), strokeWidth=1.1 if e else 0.6, strokeColor=c))
    for p in sp['top_peaks'][:4]:
        d.add(String(X(p['mz']), Y(p['intensity']) + 2, nl(p['mz'], 3), fontName=fonts[0], fontSize=5.5, textAnchor='middle'))
    d.add(Line(X(sp['precursor_mz']), y0, X(sp['precursor_mz']), h - 6 * mm, strokeWidth=0.4, strokeColor=C_NONE, strokeDashArray=[2, 2]))
    d.add(String(x0, h - 3.5 * mm, f"{sp['spectrum_id']}  {sp['adduct']}  CE {nl(sp['collision_energy_ev'], 0)} eV  (stippellijn: precursor {nl(sp['precursor_mz'], 4)})", fontName=fonts[1], fontSize=6.2))
    for k in range(0, 6):
        m = hi * k / 5
        d.add(String(X(m), 1 * mm, f'{m:.0f}', fontName=fonts[0], fontSize=5.2, textAnchor='middle'))
    return d


def _table(S, head, rows, widths, hl=()):
    data = [[Paragraph(escape(str(h)), S['ch']) for h in head]]
    for r in rows:
        data.append([Paragraph(escape(str(c)), S['c']) for c in r])
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    st = [('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#b8c2cc')), ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8eef5')),
          ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 1), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
          ('LEFTPADDING', (0, 0), (-1, -1), 2), ('RIGHTPADDING', (0, 0), (-1, -1), 2)]
    for i in hl:
        st.append(('BACKGROUND', (0, i + 1), (-1, i + 1), colors.HexColor('#e2f0d9')))
    t.setStyle(TableStyle(st))
    return t


def build(rec, out_path, spec_rows=None, tokens=None):
    """rec: the JSON-ready CaseRecord dict (see driver); spec_rows: registry.describe(); tokens: annotate_smiles rows of top-1."""
    S = _styles()
    P = lambda s, k='b': Paragraph(s, S[k])
    v = rec['notebook']
    tr = rec['truth'] or {}
    mrr = (tr.get('mrr') or {}).get(v, 0.0)
    st = []
    st.append(P(f'Case {escape(rec["case_id"])} · {escape(v)} · MRR {nl(mrr, 2)}', 'h1'))
    st.append(P(f'Testset: {escape(rec["test_set"])}. Notebook: {escape(v)} (sha256 {escape(rec["notebook_sha256"][:16])}). '
                f'Deel van de testset: {escape(rec["bucket"])}. Schema {escape(rec["schema"])}.'))
    rows = []
    for ver, r in (tr.get('rank') or {}).items():
        rows.append((ver, 'niet in de top-25' if r is None else f'rang {r}', nl((tr.get('mrr') or {}).get(ver), 2)))
    if rows:
        st.append(_table(S, ['versie', 'waarheid', 'MRR'], rows, [60, 60, 30]))
    if tr:
        src = rec['provenance'].get('bron van de waarheid in de pool', '')
        st.append(P(f'Waarheid: {escape(tr.get("formula") or "–")}, metric key {escape(str(tr.get("metric_key")))}. '
                    + (f'In de kandidatenpool op rang {tr["pool_rank_e5"]} van {tr["pool_size"]} (E5-blend), bron: {escape(src)}.' if tr.get('in_pool')
                       else f'Niet in de kandidatenpool ({tr.get("pool_size")} kandidaten): geen enkele ranker kan deze case nog goed krijgen.')))
    if rec.get('why'):
        st.append(P('1. Waarom staat de waarheid hier?', 'h2'))
        for w in rec['why']:
            st.append(P('• ' + escape(dec(w))))
    st += _structures(S, rec)
    # 2. input data
    st.append(P('2. Invoer: spectra', 'h2'))
    st.append(_table(S, ['spectrum', 'adduct', 'polariteit', 'precursor m/z', 'CE (eV)', 'pieken', 'max fragment', '> prec.+1 Da', 'neutrale massa'],
                     [(s['spectrum_id'], s['adduct'], s['ionization_mode'], nl(s['precursor_mz'], 4), nl(s['collision_energy_ev'], 1), s['n_peaks'],
                       nl(s['max_fragment_mz'], 4), s['peaks_above_precursor_1da'], nl(s['neutral_mass'], 4)) for s in rec['inputs']],
                     [24, 24, 18, 24, 14, 12, 22, 18, 24]))
    st.append(Spacer(1, 3))
    st.append(_table(S, ['spectrum', 'sterkste pieken: m/z (relatieve intensiteit)'],
                     [(s['spectrum_id'], '; '.join(f"{nl(p['mz'], 4)} ({nl(p['intensity'], 2)})" for p in s['top_peaks'][:10])) for s in rec['inputs']],
                     [24, 156]))
    st.append(Spacer(1, 3))
    for s in rec['inputs'][:6]:
        st.append(_spectrum(s, rec['peaks'], _fonts()))
    st.append(P('Kleur van de tien sterkste pieken: blauw = verklaard door de formule van de waarheid én van rang 1, groen = alleen waarheid, '
                'oranje = alleen rang 1, grijs = niet verklaard of niet bij de tien sterkste.'))
    if rec['peaks']:
        same = bool(tr) and bool(rec['candidates']) and tr.get('formula') == rec['candidates'][0]['formula']
        rows = [(p['spectrum_id'], nl(p['mz'], 4), nl(p['intensity'], 2), p['truth_ion'] or '–', nl(p['truth_ppm'], 1), p['top1_ion'] or '–', nl(p['top1_ppm'], 1)) for p in rec['peaks']]
        st.append(P('Piekverklaring met subformules', 'h2'))
        if tr:
            st.append(P('De waarheid en rang 1 hebben dezelfde formule: subformules kunnen ze niet scheiden, het verschil moet uit de structuur of de intensiteiten komen.'
                        if same else 'De waarheid en rang 1 hebben verschillende formules: pieken die maar door één van beide verklaard worden, zijn bewijs.'))
        st.append(_table(S, ['spectrum', 'm/z', 'intensiteit', 'ion (waarheid)', 'ppm', 'ion (rang 1)', 'ppm'], rows, [26, 24, 20, 38, 14, 38, 14]))
    data_rules = [r for r in (rec['candidates'][0]['rules'] if rec['candidates'] else []) if r['rule_id'] in ('R5_precursor_bound', 'R9_polarity', 'R13_precursor_consistency')]
    if data_rules:
        st.append(P('Datacontroles (gelijk voor alle kandidaten): ' + '; '.join(escape(dec(f"{r['rule_id']} {'ok' if r['ok'] else 'let op'}: {r['explanation']}")) for r in data_rules) + '.'))
    # 3. pretrained models
    st.append(P('3. Voorgetrainde modellen en kanalen', 'h2'))
    st.append(_table(S, ['model', 'rol', 'herkomst', 'zag deze identiteit', 'score waarheid', 'rang waarheid', 'beste score'],
                     [(m['model'], m['role'], m['lineage'], {'yes': 'ja', 'no': 'nee', 'masked': 'gemaskeerd', 'presumed': 'vermoedelijk', 'unknown': 'onbekend'}.get(m['exposure'], m['exposure']), nl(m['truth_score']), nl(m['truth_rank']), nl(m['top1_score'])) for m in rec['models']],
                     [34, 34, 46, 22, 17, 15, 15]))
    best = [m['model'] for m in rec['models'] if m['truth_rank'] == 1]
    bad = [m['model'] for m in rec['models'] if m['truth_rank'] and m['truth_rank'] > 25]
    if tr:
        st.append(P('Rang waarheid = positie van de waarheid als alleen dit kanaal zou sorteren. '
                    + (f'Op rang 1 volgens: {escape(", ".join(best))}. ' if best else 'Geen enkel kanaal zet de waarheid op rang 1. ')
                    + (f'Buiten de top-25 volgens: {escape(", ".join(bad))}.' if bad else '')))
    st.append(P('Zag deze identiteit: "nee" = het molecuul zat niet in de training van dit model; "ja" = wel; "gemaskeerd" = de spectra en de '
                'structuur van dit molecuul zijn uit bibliotheek en catalogus gehaald; "onbekend" = niet vastgesteld. FPNet koos zijn beste epoch op '
                'het validatiedeel; die kleine rest-invloed geldt voor alle ongeziene cases.'))
    # 4. candidates and JEV verdict
    st.append(P('4. Kandidaten en JEV-oordeel', 'h2'))
    cand_rows, hl = [], []
    for i, c in enumerate(rec['candidates']):
        rr = {r['rule_id']: r for r in c['rules']}
        g = lambda k: rr[k]['value'] if k in rr else None
        cand_rows.append((c['rank'], nl(c['rank_production']), nl(c['rank_zoo']), c['formula'] or '–', nl(c['channels'].get('_e5'), 3), nl(c['zoo_score'], 2),
                          nl(g('R1_mass'), 1), nl(g('R3_dbe'), 1),
                          '–' if g('R6_fragment_coverage') is None else f"{100 * g('R6_fragment_coverage'):.0f}%", nl(g('R7_bond_energy'), 3), 'ja' if c['demote'] else '',
                          nl(c['jev_score'], 3), nl(c['jev_rank']), 'WAARHEID' if c['is_truth'] else ''))
        if c['is_truth']:
            hl.append(i)
    st.append(_table(S, ['rang', 'rang prod.', 'rang zoo', 'formule', 'E5', 'zoo', 'ppm', 'DBE', 'R6 dekking', 'R7 energie', 'demote', 'JEV score', 'JEV rang', ''],
                     cand_rows, [9, 11, 10, 27, 12, 11, 10, 10, 14, 14, 13, 13, 12, 17], hl))
    st.append(P('ppm = grootste massafout over de spectra; R6 = aandeel van de top-10-intensiteit dat subformules van de kandidaat verklaren (gelijk bij gelijke formule); R7 = hoe goed pieken passen bij '
                'fragmenten die door het breken van zwakke bindingen ontstaan (verschilt wel tussen isomeren); '
                'rang prod. = volgorde vóór de zoo-stap; rang zoo = volgorde van de zoo-ranker over alle kandidaten.'))
    # 4. typed choice and confidence
    ch = rec['choice']
    if ch:
        co = ch['confidence'] or {}
        st.append(P('5. Keuze en zekerheid (typen Choice en Confidence)', 'h2'))
        st.append(_table(S, ['gekozen key', 'alternatieven (rang 2–5)', 'zekerheid', 'marge rang 1–2', 'entropie', 'onthouden', 'basis'],
                         [(ch['chosen_key'], ', '.join(ch['alternatives']), nl(co.get('value'), 3), nl(co.get('margin'), 3), nl(co.get('entropy'), 3),
                           nl(co.get('abstain')), co.get('basis', ''))], [28, 50, 18, 20, 16, 16, 32]))
    # 5. JEV ranker
    j = rec['jev_ranker']
    if j:
        st.append(P('6. JEV-ranker (extra kanaal naast het ensemble)', 'h2'))
        src = (f'Gewichten gefit op {nl(j.get("n_fit"))} andere cases: ' if j['fold'] is None else
               f'Gewichten van fold {j["fold"]}, gefit op de andere vier folds ({nl(j.get("n_fit"))} cases, deze case zat er niet in): ')
        st.append(P(src
                    + ', '.join(f'{k} {nl(x, 2)}' for k, x in j['weights'].items()) + '. '
                    + f'Waarheid: rang {nl(j["truth_rank_before"])} → {nl(j["truth_rank_after"])}. '
                    + f'Nieuwe top-5: {escape(", ".join(j["top5_keys"]))}.'))
    # Appendix A: logic per candidate
    st.append(P('Bijlage A: logica per SMILES-kandidaat', 'h2'))
    st.append(_table(S, ['rang', 'SMILES', 'regels'],
                     [(c['rank'], c['smiles'], '; '.join(f"{r['rule_id']}{'' if r['ok'] else ' ✗'}: {dec(r['explanation'])}" for r in c['rules']
                                                        if r['rule_id'] not in ('R5_precursor_bound', 'R9_polarity', 'R13_precursor_consistency')))
                      for c in rec['candidates']], [10, 70, 100], hl))
    # Appendix B: tokens of the top-1
    if tokens:
        st.append(P(f'Bijlage B: top-1 per token en positie ({len(tokens)} tokens)', 'h2'))
        st.append(_table(S, ['pos', 'token', 'soort', 'atoom', 'element', 'aromatisch', 'lading', 'H', 'in ring'],
                         [(t.get('pos'), t.get('token'), t.get('kind'), nl(t.get('atom_idx')), t.get('element') or '', '' if t.get('aromatic') is None else nl(t['aromatic']),
                           nl(t.get('formal_charge')), nl(t.get('total_H')), '' if t.get('in_ring') is None else nl(t['in_ring'])) for t in tokens],
                         [14, 18, 22, 16, 18, 22, 16, 14, 18]))
    if spec_rows:
        st.append(P('Bijlage C: JEV-regels in deze run', 'h2'))
        st.append(_table(S, ['id', 'versie', 'actie', 'invoer', 'tolerantie', 'rankerkenmerk'],
                         [(r['id'], r['version'], r['action'], r['inputs'], dec(r['tolerance']), r['feature']) for r in spec_rows], [34, 12, 16, 38, 56, 24]))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(_fonts()[0], 6.5)
        canvas.drawString(14 * mm, 8 * mm, f'INTERN. Testset {rec["test_set"].split(":")[0].split(" ")[0]}: eigen set uit de trainingsdata, geen competitietest. Niet publiceren.')
        canvas.drawRightString(196 * mm, 8 * mm, f'{rec["case_id"]} · {v} · pagina {doc.page}')
        canvas.restoreState()

    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=13 * mm,
                            title=f'Case {rec["case_id"]} {v} MRR {mrr:.2f}', author='CASMI26 JEV')
    doc.build(st, onFirstPage=footer, onLaterPages=footer)
