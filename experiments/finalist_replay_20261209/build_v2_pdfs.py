"""Build the v2s (Safe) and v2r (RiskOn) case PDFs and overviews from the replay evidence (Claude, 9 December 2026).

Input: cases_evidence.json of export_cases.py. Output under OUT_ROOT/v2s and OUT_ROOT/v2r:
* one three-page PDF per case that has a v1 rank diagnosis (file name of v1 + _v2s / _v2r), in the v1 folder layout;
* 00_overzicht_en_performancematrix_<tag>.pdf and 01_alle_casusrapporten_<tag>.pdf;
* cases_evidence.json and manifest.json (SHA-256 per file).
If kaggle_run_stats.json (kaggle_run_stats.py) lies next to this script, the overview adds the label-free facts of the
real Kaggle runs and the file is copied into both folders.
Cases whose cv5 fold model is not finished get no PDF yet; the overview lists them as pending.
Layout follows the v1 rank diagnoses (fonts, colours, table style). No pandas, no polars.
Usage: python3 build_v2_pdfs.py --evidence cases_evidence.json --out-root DIR
"""
import argparse, hashlib, json, statistics
from html import escape
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from rdkit import Chem
from rdkit.Chem import Draw
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK, TEAL, MUTED = map(colors.HexColor, ('#162E3E', '#155B51', '#425D6B'))
PALE, RULE = map(colors.HexColor, ('#ECF4F1', '#CBDBDA'))
FONTS = Path('/System/Library/Fonts/Supplemental')
WIDTH = A4[0] - 88
PAD = 4.5   # vertical cell padding of tables; main() tightens it for the three-page case reports
PROFILE = {'safe': {'tag': 'v2s', 'name': 'Finalist Safe', 'other': 'riskon'}, 'riskon': {'tag': 'v2r', 'name': 'Finalist RiskOn', 'other': 'safe'}}
GROUP = {'fungi': 'Schimmel', 'plant': 'Plant', 'uncertain': 'Onduidelijk'}
CHANNEL = {'e5_unbiased': 'E5-basis', 'ev_dual_neural': 'Neuraal (L2_tims)', 'ev_c104_lib_t2_guard': 'C104-bibliotheekwacht',
           'ev_peel_xlib_consensus': 'Afpel- en bibliotheekconsensus', 'ev_bruker_timstof_cal': 'Bruker-massacorrectie', 'ev_bit_loglik': 'Bit-loglikelihood',
           'ev_neighbor_net': 'Burennetwerk', 'ev_formula_docs': 'Formuleconsensus', 'ev_aprior_adduct': 'Adduct-prior', 'ev_vt0_parent': 'VT0- en ouderbewijs',
           'ev_stability_peel': 'Stabiliteit (afpel)', 'ev_lightrag_msil': 'LightRAG', 'ev_bio5_feedback': 'BIO5-terugkoppeling', 'ev_panel_cascade': 'Panelcascade'}
V1_SINGLE = {'C1-03', 'C1-04', 'C2-02', 'C3-06', 'C3-12'}


def styles():
    pdfmetrics.registerFont(TTFont('Body', str(FONTS / 'Arial Unicode.ttf'))); pdfmetrics.registerFont(TTFont('Head', str(FONTS / 'Arial Bold.ttf')))
    pdfmetrics.registerFontFamily('Body', normal='Body', bold='Head', italic='Body', boldItalic='Head')
    base = ParagraphStyle('base', fontName='Body', fontSize=9.6, leading=13.1, textColor=INK, spaceAfter=7)
    return {'body': base, 'title': ParagraphStyle('title', parent=base, fontName='Head', fontSize=22, leading=26, spaceAfter=12),
            'heading': ParagraphStyle('heading', parent=base, fontName='Head', fontSize=14.5, leading=18, spaceBefore=4, spaceAfter=8),
            'kicker': ParagraphStyle('kicker', parent=base, fontName='Head', textColor=TEAL, fontSize=9.2, leading=12.5, spaceAfter=8),
            'small': ParagraphStyle('small', parent=base, textColor=MUTED, fontSize=8.2, leading=11.4, spaceAfter=6),
            'table': ParagraphStyle('table', parent=base, fontSize=8.1, leading=10.3, spaceAfter=0)}


STYLE = styles()
P = lambda text, kind='body': Paragraph(text, STYLE[kind])
digest = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def grid(rows, widths, bold_rows=()):
    cells = [[Paragraph(('<b>%s</b>' if i in bold_rows else '%s') % escape(str(v)), STYLE['table']) for v in row] for i, row in enumerate(rows)]
    table = Table(cells, colWidths=widths, hAlign='LEFT', repeatRows=1)
    table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), PALE), ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F6F9F9')]),
                               ('LINEABOVE', (0, 0), (-1, 0), .8, TEAL), ('LINEBELOW', (0, 0), (-1, 0), .5, RULE), ('LINEBELOW', (0, -1), (-1, -1), .5, RULE),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), PAD), ('BOTTOMPADDING', (0, 0), (-1, -1), PAD)]))
    return table


def fmt(value, n=3):
    return 'n.b.' if value is None else f'{round(value, n) + 0.:.{n}f}'.replace('.', ',')   # + 0. turns -0.0 into 0.0


def rank(value, in_pool=True):
    return str(value) if value is not None else ('afwezig' if not in_pool else 'n.b.')


def rr(value):
    return 1 / value if value is not None and 1 <= value <= 25 else 0.


def family(name):
    x = (name or '').lower()
    return 'timsTOF' if 'tims' in x else 'Orbitrap/FT' if any(t in x for t in ('orbitrap', 'qft', 'itft', 'qehf')) else 'QTOF/TOF' if 'tof' in x else 'overig of onbekend'


def stats(ranks):
    n = len(ranks)
    return {'n': n, 'mrr': sum(rr(x) for x in ranks) / n if n else None, 'top1': sum(x == 1 for x in ranks) / n if n else None,
            'top25': sum(x is not None and x <= 25 for x in ranks) / n if n else None}


def footer(tag):
    def draw(canvas, doc):
        canvas.setStrokeColor(RULE); canvas.line(44, 44, A4[0] - 44, 44); canvas.setFont('Body', 8); canvas.setFillColor(TEAL)
        canvas.drawString(44, 29, f'CASMI26 | R3DEV | finalistenreplay {tag} | 09-12-2026'); canvas.drawRightString(A4[0] - 44, 29, str(doc.page))
    return draw


def write(path, story, tag):
    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=44, rightMargin=44, topMargin=40, bottomMargin=58, title=path.stem,
                      author='CASMI26 research project').build(story, onFirstPage=footer(tag), onLaterPages=footer(tag))
    reader = PdfReader(str(path))
    return len(reader.pages), min(len(page.extract_text() or '') for page in reader.pages)


def klass(c):
    return c['cls'][-1]


def label(c):
    return GROUP[c['stratum']] if c.get('stratum') else 'Dev-casus'


def movement(c, p):
    old, new = c['v1']['e0']['truth_rank'], c[p]['truth_rank']
    if not c['truth_in_pool']:
        return 'De referentie ontbreekt in de kandidaatpool van deze view. Een andere rangschikking kan haar niet terugbrengen: dit is een pooltekort.'
    if new is None or old is None:
        return f'De referentie zit in de pool (E0 in v1: rang {old}), maar krijgt in de finalist geen rang: zij valt weg in de late ontdubbeling.'
    if new == old:
        return f'De referentierang blijft <b>{new}</b> (E0 in v1: {old}).'
    return f"De referentie {'stijgt' if new < old else 'zakt'} van rang <b>{old}</b> (E0, v1) naar rang <b>{new}</b>."


def rows_of(c, p):
    rows = {r['cand_key']: r for r in c[p]['rows']}
    ordered = sorted(rows.values(), key=lambda r: r['final_rank'])
    truth = next((r for r in ordered if r.get('label') == 1), None)
    return ordered, truth


def contrast(c, p, weights):
    """Reference against the candidate it competes with: the leader, or the runner-up when the reference leads."""
    ordered, truth = rows_of(c, p)
    if truth is None:
        return None, None, []
    rival = next((r for r in ordered if r['final_rank'] == (2 if truth['final_rank'] == 1 else 1)), None)
    if rival is None:
        return truth, None, []
    diff = [(name, w, rival['channels'][name], truth['channels'][name], w * ((truth['channels'][name] or 0.) - (rival['channels'][name] or 0.)))
            for name, w in weights.items() if w]
    return truth, rival, diff


def case_story(c, p, run):
    meta = PROFILE[p]; tag, name = meta['tag'], meta['name']; other = meta['other']; weights = run[p]['evidence_weights']
    ordered, truth = rows_of(c, p); top = ordered[0]; fold = run['l2']['folds_scored'][str(c['fold'])]
    story = [P(f"CASMI26 / KLASSE {klass(c)} / {label(c).upper()} / {tag.upper()} · {name.upper()}", 'kicker'), P(f"{c['case']}: referentie en koploper ({tag})", 'title')]
    story.append(P(f"Versie <b>{tag}</b> van deze rangdiagnose. De kandidaten van v1 zijn opnieuw gerangschikt door <b>{name}</b> "
                   f"(notebook <font face='Courier' size='7.5'>{run[p]['notebook_sha256'][:12]}</font>): fasen 6 tot en met 11 van het notebook zijn letterlijk uitgevoerd op "
                   "het bevroren, fold-veilige R3-kandidatenframe. De kandidaatpool en de E5-kenmerken zijn dus die van v1. De neurale score komt van het cv5-model dat deze "
                   "identiteit niet in zijn training had."))
    ref = c['reference']
    story.append(grid([['Referentieveld', 'Waarde'], ['Metrische identiteit', ref['metric_key']],
                       ['Formule / exacte massa', f"{ref['formula']} / {fmt(ref['exact_mass'], 6)} Da"],
                       ['Klasse / view', f"klasse {klass(c)} / {c['gid']}"],
                       ['Cataloguscategorie', ', '.join(c.get('categories') or []) or ('geen annotatie' if c.get('stratum') else 'niet van toepassing (dev-casus)')],
                       ['Casuslokale alias', f"k{c['truth_alias']}" if c['truth_alias'] else 'afwezig in de pool'],
                       ['Pool', f"{c['pool']} kandidaten; referentie aanwezig: {'ja' if c['truth_in_pool'] else 'nee'}"],
                       ['L2_tims-model', f"cv5-fold {c['fold']}, {fold['checkpoint']} {fold['checkpoint_sha256'][:12]}" +
                        ('' if c['in_l2_training_table'] else ' (identiteit ontbreekt in de trainingstabel van de scorer)')]], [150, WIDTH - 150]))
    story.append(Spacer(1, 8))
    mols, captions = [Chem.MolFromSmiles(ref['smiles'])], ['Referentie (evaluatielabel)']
    if truth is None or top['cand_key'] != truth['cand_key']:
        mols.append(Chem.MolFromSmiles(top['canonical_isomeric_smiles'])); captions.append(f"Koploper {tag}: k{top['alias']}")
    e0_top = next((r for r in ordered if r.get('rank_e0') == 1), None)
    if e0_top and e0_top['cand_key'] not in {top['cand_key'], ref['metric_key']}:
        mols.append(Chem.MolFromSmiles(e0_top['canonical_isomeric_smiles'])); captions.append(f"Koploper E0 (v1): k{e0_top['alias']}")
    options = Draw.MolDrawOptions(); options.legendFontSize = 30
    cell = (1400 // len(mols) if len(mols) > 1 else 700, 400)
    picture = Draw.MolsToGridImage(mols, molsPerRow=len(mols), subImgSize=cell, legends=captions, drawOptions=options)
    stream = BytesIO(); picture.save(stream, format='PNG'); stream.seek(0)
    shown = WIDTH if len(mols) > 1 else WIDTH / 2
    story += [Image(stream, width=shown, height=shown * cell[1] / (cell[0] * len(mols))), P('Uitkomst', 'heading'), P(movement(c, p))]
    mine, theirs = c[p]['top25_keys'], c[other]['top25_keys']
    same = 'dezelfde top 25 in dezelfde volgorde' if mine == theirs else 'dezelfde 25 kandidaten in een andere volgorde' if sorted(mine) == sorted(theirs) else 'een andere top 25'
    story.append(P(f"{PROFILE[other]['name']} geeft in deze replay {same}; referentierang daar: <b>{rank(c[other]['truth_rank'], c['truth_in_pool'])}</b>."))
    story.append(P('De structuur links is het evaluatielabel. Het label is pas na de rangschikking gekoppeld en speelt geen rol in de scores.', 'small'))
    story.append(PageBreak())

    story.append(P(f"{c['case']}: rang en bewijs", 'title'))
    alias = lambda r: f"k{r['alias']}" + (' (ref)' if r.get('label') == 1 else '')
    table = [['Stap', 'Top-1', 'Ref. rang', 'RR@25']]
    for key, text in (('mass', 'Massa'), ('e5', 'E5'), ('e0', 'E0 met BIO (v1)')):
        s = c['v1'][key]; table.append([text, f"k{s['top1_alias']}", rank(s['truth_rank'], c['truth_in_pool']), fmt(rr(s['truth_rank']), 4)])
    lone = c['l2_only']
    table.append([f"Alleen neuraal (L2_tims, cv5-fold {c['fold']})", f"k{lone['top1_alias']}", rank(lone['truth_rank'], c['truth_in_pool']), fmt(rr(lone['truth_rank']), 4)])
    for q in ('safe', 'riskon'):
        table.append([f"{PROFILE[q]['name']} ({PROFILE[q]['tag']})", f"k{c[q]['top1_alias']}", rank(c[q]['truth_rank'], c['truth_in_pool']), fmt(rr(c[q]['truth_rank']), 4)])
    story += [grid(table, [190, 90, 90, WIDTH - 370], bold_rows={5 if p == 'safe' else 6}), Spacer(1, 6)]
    story.append(P(f'Top 10 van {name}', 'heading'))
    table = [['#', 'Kandidaat', 'Formule', 'E5 (z)', 'Neuraal (z)', 'Bewijs (z)', 'RRF', 'E0-rang']]
    shown = [r for r in ordered if r['final_rank'] <= 10] + ([truth] if truth is not None and truth['final_rank'] > 10 else [])
    for r in shown:
        table.append([r['final_rank'], alias(r), r['formula'] or 'n.b.', fmt(r['leader_z'], 2), fmt(r['channels'].get('ev_dual_neural'), 2), fmt(r['total_ev_z'], 2),
                      fmt(r['rrf'], 4), r.get('rank_e0')])
    story.append(grid(table, [30, 78, 104, 58, 66, 62, 56, WIDTH - 454], bold_rows={i for i, r in enumerate(shown, 1) if r.get('label') == 1}))
    story.append(P('De eindvolgorde is een rangfusie: RRF = 1/(3 + rang op E5) + 0,75/(3 + rang op het gewogen bewijs). Plaats 1 blijft bij de E5-koploper, tenzij het '
                   f"bewijs een andere kandidaat minstens {fmt(run[p]['rank1_swap_margin_gate'], 2)} hoger zet. Hier: rang-1-wissel "
                   f"{'toegepast' if c[p]['rank1_swapped'] else 'niet toegepast'}.", 'small'))
    truth_row, rival, diff = contrast(c, p, weights)
    if rival is not None:
        story.append(P(f"Bewijskanalen: referentie tegenover {'nummer 2' if truth_row['final_rank'] == 1 else 'de koploper'} (k{rival['alias']})", 'heading'))
        table = [['Kanaal', 'Gewicht', f"k{rival['alias']}", 'Referentie', 'Gewogen verschil']]
        for key, w, a, b, d in diff:
            table.append([CHANNEL.get(key, key), fmt(w, 2), fmt(a, 2), fmt(b, 2), fmt(d, 3)])
        table.append(['Som', '', '', '', fmt(sum(x[4] for x in diff), 3)])
        story.append(grid(table, [176, 58, 82, 82, WIDTH - 398], bold_rows={len(table) - 1}))
        story.append(P('Waarden zijn z-scores binnen deze view. Een positief gewogen verschil werkt in het voordeel van de referentie.', 'small'))
    story.append(PageBreak())

    story.append(P(f"{c['case']}: diagnose en herkomst", 'title'))
    story.append(P('Wat veranderde ten opzichte van v1', 'heading'))
    items = [movement(c, p)]
    if diff:
        plus = sorted((x for x in diff if x[4] > 0.01), key=lambda x: -x[4])[:3]; minus = sorted((x for x in diff if x[4] < -0.01), key=lambda x: x[4])[:3]
        if plus:
            items.append('Kanalen die de referentie helpen: ' + ', '.join(f"{CHANNEL.get(k, k)} (+{fmt(d, 3)})" for k, _, _, _, d in plus) + '.')
        if minus:
            items.append('Kanalen die de referentie tegenwerken: ' + ', '.join(f"{CHANNEL.get(k, k)} ({fmt(d, 3)})" for k, _, _, _, d in minus) + '.')
    if truth is not None and truth['final_rank'] > 25:
        items.append('De referentie staat buiten de 25 inzendplaatsen: deze casus levert in de wedstrijdmaat nul op, ook al zit de structuur in de pool.')
    if truth is not None:
        items.append(f"Op alleen de neurale score staat de referentie op rang {rank(c['l2_only']['truth_rank'])} (z-score {fmt(truth['channels'].get('ev_dual_neural'), 2)}); "
                     f"dat kanaal weegt {fmt(weights['ev_dual_neural'], 2)} in het bewijs.")
    for item in items:
        story.append(P('• ' + item))
    story.append(P('Acquisities van deze view', 'heading'))
    table = [['TRAIN-rij', 'Bibliotheek', 'Adduct / instrument', 'Precursor m/z', 'Pieken']]
    for q in c['acquisitions'][:6]:
        table.append([q['source_row'], q['ingest_lib'], f"{q['adduct']} / {q['instrument_type'] or 'onbekend'}", fmt(q['precursor_mz'], 4), q['num_peaks']])
    story.append(grid(table, [64, 96, WIDTH - 310, 90, 60]))
    if len(c['acquisitions']) > 6:
        story.append(P(f"Nog {len(c['acquisitions']) - 6} acquisities van deze view staan in cases_evidence.json.", 'small'))
    story.append(P('Wat deze replay wel en niet toont', 'heading'))
    instruments = ', '.join(sorted({q['instrument_type'] or 'onbekend instrument' for q in c['acquisitions']}))
    for item in ('Wel: de beslislaag van de finalist (fasen 6 tot en met 11) op dezelfde kandidaten als v1, met een neurale score die de casus niet kende.',
                 f'L2_tims is een timsTOF-fijnafstemming; deze view bevat spectra van: {escape(instruments)}. De neurale score werkt hier buiten haar domein. De verborgen '
                 'testset is volledig timsTOF: daar kan dit kanaal meer bijdragen dan hier. Het notebook past de Bruker-correctie van +1,2 ppm ook op deze view toe.',
                 'Niet: de kandidaatpool van de aangepaste driver (ontdubbeling die isomeren behoudt, PubChem-reserve voor klasse 3). RiskOn verschilt van Safe vooral door '
                 'een bredere tweede PubChem-stap (600 tegen 300 kandidaten); het bevroren frame bevat er 300, dus dat verschil is hier niet zichtbaar.',
                 'De ingezonden notebooks gebruiken het L2_tims-model dat op alle trainingsidentiteiten is getraind. Op gelabelde casussen zou dat model het antwoord kennen; '
                 'daarom staat hier het cv5-model van dezelfde opzet.',
                 'Dit zijn gelabelde ontwikkelgevallen. Het is geen leaderboardresultaat.'):
        story.append(P('• ' + item))
    story.append(P('Herkomst', 'heading'))
    story.append(P(f"Notebook {name}: <font face='Courier' size='7'>{run[p]['notebook_sha256']}</font>. Kandidatenframe: joint_matrix_20261206/e5full (bron van dataset "
                   "develuse/casmi26-e5full-foldsafe). Scripts: experiments/finalist_replay_20261209 (prepare_inputs.py, score_l2.py, replay.py, export_cases.py, "
                   f"build_v2_pdfs.py). Rekenwerk: node2, model op de RTX A5000. De eindvolgorde is voor alle {run[p]['views']} views gelijk aan die van het notebook zelf.", 'small'))
    return story


def matrix(views, measure):
    table = [['Groep', 'N', 'Pool-recall', 'Massa', 'E5', 'E0 (v1)', 'Alleen L2', 'Safe (v2s)', 'RiskOn (v2r)']]
    for text, part in [('Alle views', views)] + [(f'Klasse {k[-1]}', [v for v in views if v['cls'] == k]) for k in ('class1', 'class2', 'class3')]:
        if part:
            table.append([text, len(part), fmt(sum(bool(v['truth_in_pool']) for v in part) / len(part), 3)] +
                         [fmt(stats([v['truth_rank_' + key] for v in part])[measure], 4) for key in ('mass', 'e5', 'e0', 'l2', 'safe', 'riskon')])
    return grid(table, [74, 30, 62, 50, 50, 56, 58, 62, WIDTH - 442])


def kaggle_section(data, p):
    """Label-free facts of the real run on the visible test (kaggle_run_stats.py)."""
    found = data.get('kaggle') or {}; runs = found.get('runs') or {}; own = runs.get(p); name = PROFILE[p]['name']; other = PROFILE[p]['other']
    story = [P('De echte run op Kaggle', 'title')]
    if not own:
        story.append(P(f'De run van {name} op Kaggle was bij het bouwen van dit overzicht nog niet klaar. Dit deel volgt bij een volgende verversing.'))
        return story
    t, o, sec, n = own['top1'], own['mean_top25_overlap'], own['stage_seconds'], own['molecules']
    story.append(P(f"Het notebook van {name} is op Kaggle volledig gedraaid op de zichtbare testset ({n} moleculen, {own['spectra']} spectra). Die set heeft geen labels: "
                   'de tabel zegt wie de eindlijst volgt, niet wie gelijk heeft.'))
    rows = [['Gegeven', 'Waarde'],
            ['Looptijd', f"{own['runtime_seconds']} s, waarvan pool en E5 (fase 5) {round(sec['5_pool_and_e5'])} s, L2_tims {round(sec['8b_l2tims'])} s en fase 7 {round(sec['7_stability'])} s"],
            ['Kandidaatrijen / sleutels per molecuul (mediaan)', f"{own['candidate_rows']} / {fmt(own['median_keys_per_molecule'], 0)}"],
            ['PubChem-kandidaten per molecuul (mediaan)', fmt(own['pubchem_median_per_molecule'], 0)],
            ['Burennetwerk', f"status {own['neighbor_network']['status']}, {own['neighbor_network']['edges']} randen"],
            ['VT0-invoeging', (own.get('vt0_injection') or {}).get('status', 'n.b.')],
            ['Plaats 1 is de E5-koploper', f"{t['final_is_e5']} van {n} ({own['rank1_margin_swaps']} wissels door de bewijsmarge)"],
            ['E5 en L2_tims kiezen dezelfde plaats 1', f"{t['e5_is_l2']} van {n}"],
            ['Waar ze verschillen: eindlijst volgt E5 / volgt L2_tims', f"{t['differ_final_follows_e5']} / {t['differ_final_follows_l2']} van {t['e5_and_l2_differ']}"],
            ['Gemiddelde overlap van de top 25', f"eindlijst met E5 {fmt(o['final_e5'], 1)}; eindlijst met L2_tims {fmt(o['final_l2'], 1)}; E5 met L2_tims {fmt(o['e5_l2'], 1)}"]]
    board = own.get('leaderboard')
    if board:
        rows.append(['Leaderboard (publiek)', f"{fmt(board['public_score'], 3)} (ref {board['ref']})"])
    story.append(grid(rows, [210, WIDTH - 210]))
    story.append(P(f"<b>Lezing.</b> De eindlijst volgt de E5-volgorde. Het neurale kanaal weegt {fmt(data['run'][p]['evidence_weights']['ev_dual_neural'], 2)} in het bewijs, maar "
                   f"plaats 1 wisselt alleen als het bewijs de E5-koploper met minstens {fmt(data['run'][p]['rank1_swap_margin_gate'], 2)} verslaat. Dat gebeurde in "
                   f"{own['rank1_margin_swaps']} van de {n} moleculen. Waar E5 en L2_tims het oneens zijn over plaats 1, wint E5 dus vrijwel altijd."))
    if not board:
        story.append(P('<b>Verwachting.</b> De score op het leaderboard ligt dicht bij die van de eigen E5-lijn (de basis V39ac scoorde 0,383), tenzij de gewijzigde pool '
                       'iets toevoegt. De inzending is nog niet gescoord.'))
    both = found.get('safe_against_riskon')
    if both:
        story.append(P(f"<b>Safe tegenover RiskOn op Kaggle.</b> Dezelfde plaats 1 in {both['same_top1']} van {both['molecules']} moleculen; identieke lijst in "
                       f"{both['identical_list']}; dezelfde sleutels in een andere volgorde of dezelfde volgorde in {both['same_keys_any_order']}; gemiddelde overlap van de "
                       f"top 25: {fmt(both['mean_top25_overlap'], 1)}."))
    elif other not in runs:
        story.append(P(f"De run van {PROFILE[other]['name']} was nog niet klaar; de vergelijking van de twee eindlijsten volgt.", 'small'))
    return story


def overview(data, p, built):
    run, cases, views = data['run'], data['cases'], data['views']; meta = PROFILE[p]; tag, name = meta['tag'], meta['name']
    replayed = [c for c in cases if c['status'] == 'replayed']; pending = [c for c in cases if c['status'] == 'pending']
    scored, waiting = run['l2']['folds_scored'], run['l2']['folds_pending']; g = run['agreement_safe_riskon']
    head = run[p]['summary']['all']; d = head['finalist_vs_e0']
    story = [P(f'CASMI26 / FINALISTENREPLAY / {tag.upper()}', 'kicker'), P(f'{name} op de casussen: overzicht {tag}', 'title')]
    live = ((data.get('kaggle') or {}).get('runs') or {}).get(p)
    real = f" In de echte run op Kaggle blijft plaats 1 in {live['top1']['final_is_e5']} van de {live['molecules']} moleculen bij de E5-koploper." if live else ''
    if waiting:
        story.append(P(f"<b>Voorlopige stand.</b> De neurale foldmodellen voor fold {', '.join(str(x['fold']) for x in waiting)} trainen nog. Gedraaid: "
                       f"{run[p]['views']} van de 750 views en {len(replayed)} van de {len(cases)} casussen. Deze map wordt vervangen zodra de overige folds klaar zijn."))
    story.append(P(f"<b>Uitkomst.</b> Op {head['e0']['n']} gelabelde R3DEV-views haalt {name} MRR@25 <b>{fmt(head['finalist']['mrr25'], 4)}</b>, tegen "
                   f"{fmt(head['e0']['mrr25'], 4)} voor E0, de eindrang van v1. Het verschil is {fmt(d['delta_mrr25'], 4)} (95%-interval {fmt(d['ci95'][0], 4)} tot "
                   f"{fmt(d['ci95'][1], 4)}). Safe en RiskOn kiezen in {g['identical_top25_set']} van de {g['views']} views dezelfde 25 kandidaten; de rang van de "
                   f"referentie verschilt in {g['reference_rank_differs']} views." + real))
    inst = run['instruments']; share = {}
    for row in inst['counts']:
        share[family(row['instrument_type'])] = share.get(family(row['instrument_type']), 0) + row['len']
    mix = ', '.join(f"{k} {round(100 * n / inst['acquisitions'])}%" for k, n in sorted(share.items(), key=lambda x: -x[1]))
    diag = [f['training_result']['best_diagnostic_mrr25'] for f in scored.values()]; per = next(iter(scored.values()))['config']['val_candidates']
    none = f"Geen van de {inst['acquisitions']} spectra in de {inst['views']} R3DEV-views is een timsTOF-meting" if not inst['timstof_acquisitions'] else \
        f"Van de {inst['acquisitions']} spectra in de {inst['views']} R3DEV-views zijn er {inst['timstof_acquisitions']} timsTOF-metingen"
    story.append(P(f"<b>Let op het domein.</b> L2_tims is een timsTOF-fijnafstemming en de verborgen testset is volledig timsTOF. {none} ({mix}). Op de neurale score "
                   f"alleen is MRR@25 hier {fmt(stats([v['truth_rank_l2'] for v in views])['mrr'], 4)}. De trainer meet op de achtergehouden fold {fmt(min(diag), 3)}"
                   + (f" tot {fmt(max(diag), 3)}" if len(diag) > 1 else '') + f", maar op {per} kandidaten per molecuul; de pools hier tellen mediaan "
                   f"{fmt(statistics.median(v['pool'] for v in views), 0)} kandidaten. Welk deel van het verschil van het instrument komt en welk deel van de zwaardere pool, "
                   "is niet gemeten. Deze replay toont wat de beslislaag met de casussen van v1 doet. Wat het neurale kanaal op de testset bijdraagt, meet ze niet."))
    story.append(P(f"<b>Wat is gedraaid.</b> Fasen 6 tot en met 11 van het notebook (<font face='Courier' size='7.5'>{run[p]['notebook_sha256'][:12]}</font>), letterlijk, op "
                   f"{run[p]['candidates']} kandidaten uit het bevroren fold-veilige kandidatenframe van v1. De neurale score komt van de cv5-foldmodellen van L2_tims "
                   "op node2 (RTX A5000): elke view is gescoord door het model dat haar identiteit niet in de training had. De kandidaatpool (fase 5) is die van v1."))
    story += [P('Performancematrix: MRR@25 per stap', 'heading'), matrix(views, 'mrr'), P('Top-1 per stap', 'heading'), matrix(views, 'top1')]
    story.append(P('Massa = kleinste massafout. E5 = vijf-expertmodel. E0 = E5 met BIO-M1, de eindrang van v1. Alleen L2 = rang op de neurale score alleen. Een referentie '
                   'buiten de pool of buiten de eerste 25 plaatsen telt als nul.', 'small'))
    story.append(P(f'{name} tegenover E0, gepaard per view', 'heading'))
    table = [['Groep', 'N', 'E0', tag, 'Verschil', '95%-interval', 'Beter / slechter', 'Top-1 erbij / eraf']]
    for key, text in (('all', 'Alle views'), ('class1', 'Klasse 1'), ('class2', 'Klasse 2'), ('class3', 'Klasse 3')):
        s = run[p]['summary'].get(key)
        if not s or not s['e0']['n'] or not s.get('finalist_vs_e0'):
            continue
        d = s['finalist_vs_e0']
        table.append([text, s['e0']['n'], fmt(s['e0']['mrr25'], 4), fmt(s['finalist']['mrr25'], 4), fmt(d['delta_mrr25'], 4),
                      f"{fmt(d['ci95'][0], 4)} tot {fmt(d['ci95'][1], 4)}", f"{d['better']} / {d['worse']}", f"{d['top1_gained']} / {d['top1_lost']}"])
    story.append(grid(table, [84, 30, 50, 50, 54, 100, 76, WIDTH - 444]))
    story.append(P('Verschil = gemiddelde van RR@25 finalist min RR@25 E0 per view. Het interval komt uit 10.000 gepaarde bootstraptrekkingen; een interval dat nul bevat, '
                   'toont geen verschil aan.', 'small'))
    story.append(PageBreak())
    story += kaggle_section(data, p) + [PageBreak()]

    story.append(P('Casussen', 'title'))
    story.append(P('Casusselectie: referentierang vóór en na', 'heading'))
    table = [['Selectie', 'N', 'In pool', 'E0 top-1', f'{tag} top-1', 'E0 MRR@25', 'Safe MRR@25', 'RiskOn MRR@25']]
    groups = [('45 dev-casussen, klasse ' + k[-1], [c for c in replayed if c['set'] == 'dev45' and c['cls'] == k]) for k in ('class1', 'class2', 'class3')]
    groups += [(f"Taxonomie {k[-1]} / {GROUP[x]}", [c for c in replayed if c['set'] == 'taxonomy' and c['cls'] == k and c['stratum'] == x])
               for k in ('class2', 'class3') for x in ('fungi', 'plant', 'uncertain')]
    groups.append(('Alle gedraaide casussen', replayed))
    for text, part in groups:
        if not part:
            continue
        e0 = stats([c['v1']['e0']['truth_rank'] for c in part]); own = stats([c[p]['truth_rank'] for c in part])
        safe = stats([c['safe']['truth_rank'] for c in part]); risk = stats([c['riskon']['truth_rank'] for c in part])
        table.append([text, len(part), f"{sum(bool(c['truth_in_pool']) for c in part)}/{len(part)}", fmt(e0['top1'], 2), fmt(own['top1'], 2), fmt(e0['mrr'], 4), fmt(safe['mrr'], 4), fmt(risk['mrr'], 4)])
    story.append(grid(table, [150, 26, 46, 52, 52, 62, 64, WIDTH - 452], bold_rows={len(table) - 1}))
    story.append(P('De casussen zijn gekozen voor foutanalyse, niet als steekproef. Gebruik voor een schatting de performancematrix over alle gedraaide views.', 'small'))
    story.append(P('Per casus', 'heading'))
    table = [['Casus', 'Klasse', 'Pool', 'Massa', 'E5', 'E0 (v1)', 'Safe (v2s)', 'RiskOn (v2r)', 'Stand']]
    for c in cases:
        label_ = c['case'] + (f" (was {c['previous_case']})" if c.get('previous_case') else '')
        if c['status'] == 'replayed':
            old, new = c['v1']['e0']['truth_rank'], c[p]['truth_rank']
            state = 'niet in pool' if not c['truth_in_pool'] else 'geen rang' if new is None or old is None else 'gelijk' if new == old else 'beter' if new < old else 'slechter'
            table.append([label_, klass(c), c['pool'], rank(c['v1']['mass']['truth_rank'], c['truth_in_pool']), rank(c['v1']['e5']['truth_rank'], c['truth_in_pool']),
                          rank(old, c['truth_in_pool']), rank(c['safe']['truth_rank'], c['truth_in_pool']), rank(c['riskon']['truth_rank'], c['truth_in_pool']), state])
        elif c['status'] == 'pending':
            table.append([label_, klass(c), c['pool'], rank(c['v1']['mass']['truth_rank'], c['truth_in_pool']), rank(c['v1']['e5']['truth_rank'], c['truth_in_pool']),
                          rank(c['v1']['e0']['truth_rank'], c['truth_in_pool']), '…', '…', f"wacht op fold {c['fold']}"])
    story.append(grid(table, [124, 36, 34, 44, 44, 46, 52, 58, WIDTH - 438]))
    story.append(P(f"Stand = {tag} tegenover E0 (v1). Rang 26 of hoger telt in de wedstrijdmaat als nul. Een casusrapport bestaat voor de casussen met een v1-rangdiagnose; "
                   f"in deze stand zijn er {len(built)} gebouwd.", 'small'))
    story.append(PageBreak())

    story.append(P('Kanalen, foldmodellen en verschil Safe/RiskOn', 'title'))
    story.append(P('Welke bewijskanalen doen iets', 'heading'))
    table = [['Kanaal', 'Gewicht', 'Views met variatie', 'Aandeel rijen ≠ 0', 'Lezing']]
    for key, a in run[p]['channel_activity'].items():
        if key not in CHANNEL:
            continue
        note = 'gewicht nul' if not a['weight'] else 'geen effect: constant binnen elke view' if not a['views_with_variation'] else \
            'werkt in een deel van de views' if a['views_with_variation'] < run[p]['views'] else 'actief'
        table.append([CHANNEL[key], fmt(a['weight'], 2), f"{a['views_with_variation']} / {run[p]['views']}", fmt(a['nonzero_row_fraction'], 3), note])
    story.append(grid(table, [150, 50, 92, 92, WIDTH - 384]))
    story.append(P('Een kanaal dat binnen elke view constant is, verandert de volgorde niet. Het burennetwerk vindt in deze replay geen piekkolommen: de code zoekt mz en '
                   'intensity, de wedstrijdtabel noemt ze ms2_mzs en ms2_normalized_intensities. De Bruker-correctie behandelt elke view als timsTOF.', 'small'))
    story.append(P('Neurale foldmodellen (L2_tims, cv5)', 'heading'))
    table = [['Fold', 'Views', 'Beste epoch / gedraaid', 'MRR@25 op de achtergehouden fold', 'Checkpoint']]
    for k in sorted(scored):
        r = scored[k]['training_result']
        table.append([k, scored[k]['views'], f"{r.get('best_epoch')} / {r.get('completed_epochs')}", fmt(r.get('best_diagnostic_mrr25'), 4), scored[k]['checkpoint_sha256'][:16]])
    for x in waiting:
        table.append([x['fold'], x['views'], 'in training', '…', '…'])
    story.append(grid(table, [40, 50, 120, 170, WIDTH - 380]))
    story.append(P(f"De MRR@25 is de eigen diagnose van de trainer op de achtergehouden fold (validatie), op {per} kandidaten per molecuul. De trainer legt geen MRR op de "
                   'trainingsfolds vast; het verschil tussen training en validatie is hier dus niet te geven.', 'small'))
    story.append(P('Verschil tussen Safe en RiskOn', 'heading'))
    story.append(P(f"In deze replay: dezelfde top 25 in dezelfde volgorde in <b>{g['identical_top25_order']}</b> van {g['views']} views, dezelfde 25 kandidaten in "
                   f"{g['identical_top25_set']}, dezelfde plaats 1 in {g['identical_top1']}; de referentierang verschilt in {g['reference_rank_differs']} views."))
    story.append(grid([['Instelling', 'Safe', 'RiskOn', 'Gelezen door code'], ['pubchem_k2 (tweede PubChem-stap)', '300', '600', 'ja, fase 5; niet in deze replay'],
                       ['tail_diversity_slots_15_25', 'uit', 'aan', 'ja, fase 11; plaatsen 15–25'], ['vt0_max_inserts', '10', '25', 'ja, fase 6'],
                       ['allow_precomputed_vt0', 'uit', 'aan', 'ja, fase 6; geen VT0-bestand gekoppeld in de replay'],
                       ['allow_third_party_checkpoints', 'uit', 'aan', 'ja, fase 9; geen scorebestand van derden gekoppeld'],
                       ['forward_topk', '50', '150', 'nee'], ['allow_grey_zone_hooks', 'uit', 'aan', 'nee']], [176, 52, 58, WIDTH - 286]))
    story.append(P('De regel voor plaatsen 15–25 kiest kandidaten met een ander begin van de InChIKey (eerste acht tekens). Dat begin is een hash en zegt niets over het '
                   'skelet. Beide notebooks koppelen dezelfde zes datasets.', 'small'))
    story.append(P('Beperkingen', 'heading'))
    for item in ('De kandidaatpool is die van het R3-harnas, niet die van de aangepaste driver. Poolverbeteringen van de finalisten zijn hier niet gemeten.',
                 'De neurale score komt van cv5-foldmodellen; het epochnummer is gekozen op de fold zelf.',
                 'De views zijn fold-veilig achtergehouden trainingsidentiteiten zonder timsTOF-spectra. De verborgen testset is timsTOF met een onbekende klassenmix.',
                 'Dit is geen leaderboardresultaat.'):
        story.append(P('• ' + item))
    story.append(P('Herkomst', 'heading'))
    story.append(P(f"Safe {run['safe']['notebook_sha256'][:16]}… · RiskOn {run['riskon']['notebook_sha256'][:16]}… · l2tims_stage.py {run['l2']['l2tims_stage_sha256'][:16]}… · "
                   f"RDKit {run['rdkit']} · geen pandas. Scripts en casuslijst: experiments/finalist_replay_20261209. Bewijs: cases_evidence.json in deze map.", 'small'))
    return story


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--evidence', type=Path, required=True); ap.add_argument('--out-root', type=Path, required=True); a = ap.parse_args()
    data = json.loads(a.evidence.read_text()); run = data['run']; result = {}
    live = Path(__file__).with_name('kaggle_run_stats.json'); data['kaggle'] = json.loads(live.read_text()) if live.exists() else None
    for p, meta in PROFILE.items():
        tag = meta['tag']; out = a.out_root / tag
        for old in sorted(out.rglob('*')):   # only files this builder made earlier (tagged names, manifest, evidence)
            if old.is_file() and (old.name.endswith(f'_{tag}.pdf') or old.name in ('manifest.json', 'cases_evidence.json', 'kaggle_run_stats.json')):
                old.unlink()
        built = []
        for c in data['cases']:
            if c['status'] != 'replayed' or not c.get('pdf'):
                continue
            if c['set'] == 'taxonomy':
                folder = out / 'taxonomie_klasse2_klasse3' / f"klasse_{klass(c)}" / GROUP[c['stratum']].lower()
            else:
                folder = out / ('rangdiagnoses' if c['case'] in V1_SINGLE else 'vijf_casussen')
            path = folder / f"casmi26_{c['case'].lower()}_rangdiagnose_nl_{tag}.pdf"
            for pad in (3.4, 2.2, 1.4):   # v1 reports are three pages: tighten the table rows until this one is too
                globals()['PAD'] = pad; pages, text = write(path, case_story(c, p, run), tag)
                if pages == 3:
                    break
            built.append((path, pages, text))
        globals()['PAD'] = 4.5
        index = out / f'00_overzicht_en_performancematrix_{tag}.pdf'; index_pages, _ = write(index, overview(data, p, built), tag)
        bundle = out / f'01_alle_casusrapporten_{tag}.pdf'
        if built:
            writer = PdfWriter()
            for path, _, _ in built:
                writer.append(str(path))
            writer.write(str(bundle))
        (out / 'cases_evidence.json').write_bytes(a.evidence.read_bytes())
        if live.exists():
            (out / 'kaggle_run_stats.json').write_bytes(live.read_bytes())
        manifest = {'tag': tag, 'finalist': run[p]['candidate'], 'notebook_sha256': run[p]['notebook_sha256'], 'views_replayed': run[p]['views'],
                    'folds_scored': sorted(run['l2']['folds_scored']), 'folds_pending': [x['fold'] for x in run['l2']['folds_pending']],
                    'status': 'preliminary' if run['l2']['folds_pending'] else 'complete', 'evidence_sha256': digest(a.evidence), 'builder_sha256': digest(__file__),
                    'kaggle_run_stats_sha256': digest(live) if live.exists() else None,
                    'overview': {'path': index.name, 'pages': index_pages, 'sha256': digest(index)},
                    'bundle': {'path': bundle.name, 'sha256': digest(bundle), 'pages': sum(n for _, n, _ in built)} if built else None,
                    'reports': [{'path': str(x.relative_to(out)), 'sha256': digest(x), 'pages': n, 'least_text_on_a_page': t} for x, n, t in built]}
        (out / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n')
        result[tag] = {'reports': len(built), 'overview_pages': index_pages, 'status': manifest['status'],
                       'not_three_pages': [x.name for x, n, _ in built if n != 3], 'thin_page': [x.name for x, _, t in built if t < 150]}
    print(json.dumps(result))


if __name__ == '__main__':
    main()
