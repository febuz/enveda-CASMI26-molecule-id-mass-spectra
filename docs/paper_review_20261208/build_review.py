"""Build the paired critical paper revision; no model/data experiments."""

from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import re
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
OUTPUT = REPO / 'output' / 'pdf'
OUTPUT.mkdir(parents=True, exist_ok=True)
FONT_ROOT = Path('/System/Library/Fonts/Supplemental')
pdfmetrics.registerFont(TTFont('Paper', str(FONT_ROOT / 'Arial Unicode.ttf')))
pdfmetrics.registerFont(TTFont('PaperBold', str(FONT_ROOT / 'Arial Bold.ttf')))
BODY = ParagraphStyle('Body', fontName='Paper', fontSize=10.2, leading=13.5,
                      spaceAfter=7, alignment=TA_LEFT, splitLongWords=True)
HEADING = ParagraphStyle('Heading', parent=BODY, fontName='PaperBold',
                         fontSize=14, leading=18, spaceBefore=7, spaceAfter=12,
                         keepWithNext=True)
SUBHEADING = ParagraphStyle('Subheading', parent=HEADING, fontSize=11.4,
                            leading=15, spaceBefore=13, spaceAfter=7)
TITLE = ParagraphStyle('Title', parent=HEADING, fontSize=24, leading=30)
SMALL = ParagraphStyle('Small', parent=BODY, fontSize=8.5, leading=12)

files = {lang: sorted((ROOT / lang).glob('*.md')) for lang in ('nl', 'en')}
assert len(files['nl']) == len(files['en']) == 10
report = {'chapters': [], 'automated_checks': 'PASS',
          'semantic_review': 'Authored paired revision compared by reviewer; structural checks are not a semantic proof.',
          'visual_review': 'PENDING separate page inspection', 'pdfs': {}}
for nl, en in zip(files['nl'], files['en']):
    left, right = nl.read_text(), en.read_text()
    assert nl.name[:2] == en.name[:2]
    left_sections = re.findall(r'^## (\d+\.\d+)', left, re.M)
    right_sections = re.findall(r'^## (\d+\.\d+)', right, re.M)
    assert left_sections == right_sections, (nl.name, 'sections')
    left_claims = re.findall(r'Claim (C\d+)', left)
    right_claims = re.findall(r'Claim (C\d+)', right)
    assert left_claims == right_claims, (nl.name, 'claims')
    number_counts = []
    for language, text in [('nl', left), ('en', right)]:
        normalized_numbers = []
        for value in re.findall(r'\d+(?:[.,]\d+)*', text):
            if language == 'nl':
                if ',' in value:
                    value = value.replace('.', '').replace(',', '.')
                elif re.fullmatch(r'\d{1,3}(?:\.\d{3})+', value):
                    value = value.replace('.', '')
            elif ',' in value:
                value = value.replace(',', '')
            normalized_numbers.append(value)
        number_counts.append(Counter(normalized_numbers))
    assert number_counts[0] == number_counts[1], (nl.name, 'numeric parity',
        number_counts[0] - number_counts[1], number_counts[1] - number_counts[0])
    left_refs = re.findall(r'\[R\d+\]', left)
    right_refs = re.findall(r'\[R\d+\]', right)
    assert Counter(left_refs) == Counter(right_refs), (nl.name, 'references')
    report['chapters'].append({'chapter': int(nl.name[:2]),
        'nl': str(nl.relative_to(ROOT)), 'en': str(en.relative_to(ROOT)),
        'sections': left_sections, 'claims': left_claims, 'numeric_parity': 'PASS',
        'nl_sha256': hashlib.sha256(left.encode()).hexdigest(),
        'en_sha256': hashlib.sha256(right.encode()).hexdigest(),
        'nl_words': len(left.split()), 'en_words': len(right.split())})

roadmap_nl = next(path for path in files['nl'] if path.name.startswith('09_')).read_text()
roadmap_en = next(path for path in files['en'] if path.name.startswith('09_')).read_text()
for number in ('0.842105', '0.79375', '0.92169', '0.867971', '0.67831', '0.737', '0.61'):
    assert number in roadmap_en and number.replace('.', ',') in roadmap_nl
r25 = .95 * .98 * .99
assert math.isclose(r25, .92169)
assert round(.8 / .95, 6) == .842105
assert round(.8 / r25, 6) == .867971
assert math.isclose(2 * .8 - r25, .67831)
assert math.isclose((25 * .8 - .95) / 24, .79375)
assert math.isclose(.30 * .99 + .40 * .80 + .30 * .40, .737)
assert math.isclose((.80 - .30 * .99 - .40 * .80) / .30, .61)
assert round(100 * (1 - 188932 / 378182), 3) == 50.042
n, p, z = 400, 380/400, 1.959963984540054
wilson_lower = (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
assert round(wilson_lower, 3) == .924
report['arithmetic'] = {'r25_after_selection': r25,
    'required_conditional_rr': .8/.95,
    'wilson_95_lower_380_of_400': wilson_lower}

metro_root = REPO / 'experiments' / 'timstof_metrology_20261208'
metro_path = metro_root / 'metrology_result.json'
metro = json.loads(metro_path.read_text())
assert metro['status'] == 'measured_train_export_diagnostic'
assert hashlib.sha256((metro_root / 'audit.py').read_bytes()).hexdigest() == metro['source_sha256']
assert metro['included_metric_overlap'] == 0
assert sum(ion['test_rows'] for ion in metro['adducts'].values()) == metro['diagnostic_rows']
for lang, chapters in files.items():
    chapter = next(path for path in chapters if path.name.startswith('10_')).read_text()
    for adduct, result in metro['adducts'].items():
        models = result['models']
        cells = [f"{result['test_rows']:,}", f"{models['zero']['median_signed_ppm']:.2f}"]
        cells.extend(f"{100 * models[name]['row_coverage']:.2f}%" for name in (
            'zero', 'fixed_0p80_ppm', 'positive_electron_mass', 'fit_mda_and_scale'
        ))
        if lang == 'nl':
            cells = [cell.translate(str.maketrans(',.', '.,')) for cell in cells]
        assert '| ' + ' | '.join([adduct, *cells]) + ' |' in chapter, (lang, adduct, 'metrology table')
report['metrology'] = {'aggregate_sha256': hashlib.sha256(metro_path.read_bytes()).hexdigest(),
    'diagnostic_rows': metro['diagnostic_rows'], 'identity_overlap': metro['included_metric_overlap'],
    'bilingual_table_matches_aggregate': True}

for lang in ('nl', 'en'):
    title = 'CASMI26: kritische paperreview' if lang == 'nl' else 'CASMI26: critical paper review'
    subtitle = ('Tien hoofdstukken | 8 december 2026 | Onderzoeksdoel 0,80' if lang == 'nl'
                else 'Ten chapters | 8 December 2026 | Research target 0.80')
    scope = ('Gereviewde editie van het actuele manuscript, aangevuld met een empirische timsTOF-audit. De hoofdstukken behandelen meting, kandidaatdekking, rangschikking en de bewijsvoering voor iedere stap.' if lang == 'nl'
             else 'Reviewed edition of the current manuscript with an empirical timsTOF audit. The chapters cover measurement, candidate coverage, ranking and evidence for each step.')
    full_text = '# ' + title + '\n\n' + subtitle + '\n\n' + scope + '\n\n' + '\n\n'.join(p.read_text() for p in files[lang])
    combined = ROOT / ('CASMI26_review_' + lang.upper() + '.md')
    combined.write_text(full_text)
    story = [Paragraph(escape(title), TITLE), Spacer(1, 18),
             Paragraph(escape(subtitle), HEADING), Spacer(1, 14), Paragraph(escape(scope), BODY),
             Spacer(1, 16)]
    for path in files[lang]:
        first_heading = path.read_text().splitlines()[0].removeprefix('# ')
        story.append(Paragraph(escape(first_heading), SMALL))
    for path in files[lang]:
        story.append(PageBreak())
        for block in re.split(r'\n\s*\n', path.read_text().strip()):
            if block.startswith('|'):
                cells = [line.strip().strip('|').split('|') for line in block.splitlines()]
                rows = [[Paragraph(escape(cell.strip()), SMALL) for cell in row]
                        for row in [cells[0], *cells[2:]]]
                widths = [120] + [(A4[0] - 228) / (len(rows[0]) - 1)] * (len(rows[0]) - 1)
                table = Table(rows, colWidths=widths, repeatRows=1, hAlign='LEFT')
                table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dce7f1')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f5f8')]),
                    ('LINEBELOW', (0, 0), (-1, 0), .5, colors.HexColor('#64748b')),
                    ('TOPPADDING', (0, 0), (-1, -1), 5),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ]))
                story.extend([table, Spacer(1, 9)])
                continue
            block = ' '.join(block.splitlines())
            if ((path.name.startswith('04_') and block.startswith('## 4.4 '))
                or (path.name.startswith('08_') and block.startswith('## 8.4 '))
                or (path.name.startswith('09_') and block.startswith(('## 9.4 ', '## 9.6 ')))
                or (path.name.startswith('10_') and block.startswith(('## 10.3 ', '## 10.4 ', '## 10.5 ', '## 10.7 ')))):
                story.append(PageBreak())
            if block.startswith('## '):
                story.append(Paragraph(escape(block[3:]), SUBHEADING))
            elif block.startswith('# '):
                story.append(Paragraph(escape(block[2:]), HEADING))
            else:
                story.append(Paragraph(escape(block), BODY))
    pdf = OUTPUT / ('CASMI26_review_' + lang.upper() + '.pdf')
    page_number = lambda canvas, document: (canvas.saveState(),
        canvas.setFont('Paper', 8),
        canvas.drawRightString(A4[0] - 48, 25, str(document.page)),
        canvas.restoreState())
    SimpleDocTemplate(str(pdf), pagesize=A4, rightMargin=48, leftMargin=48,
                      topMargin=46, bottomMargin=46, title=title,
                      author='CASMI26 research project - critical review').build(
                          story, onFirstPage=page_number, onLaterPages=page_number)
    reader = PdfReader(str(pdf))
    extracted = '\n'.join(page.extract_text() or '' for page in reader.pages)
    assert '\ufffd' not in extracted
    for claim in [f'C{i:02}' for i in range(1, 23)]:
        assert claim in extracted, (lang, claim)
    report['pdfs'][lang] = {'path': str(pdf.relative_to(REPO)),
        'pages': len(reader.pages), 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(),
        'text_extraction': 'PASS', 'bytes': pdf.stat().st_size}

(ROOT / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report['pdfs'], indent=2))
