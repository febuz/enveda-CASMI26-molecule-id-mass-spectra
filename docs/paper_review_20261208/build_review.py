"""Build the paired critical paper revision; no model/data experiments."""

from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import re
import textwrap
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, XPreformatted,
)
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
OUTPUT = REPO / 'output' / 'pdf'
OUTPUT.mkdir(parents=True, exist_ok=True)
FONT_ROOT = Path('/System/Library/Fonts/Supplemental')
pdfmetrics.registerFont(TTFont('Paper', str(FONT_ROOT / 'Arial Unicode.ttf')))
pdfmetrics.registerFont(TTFont('PaperBold', str(FONT_ROOT / 'Arial Bold.ttf')))
BODY = ParagraphStyle('Body', fontName='Paper', fontSize=10.2, leading=13.25,
                      spaceAfter=6.5, alignment=TA_LEFT, splitLongWords=True)
HEADING = ParagraphStyle('Heading', parent=BODY, fontName='PaperBold',
                         fontSize=14, leading=18, spaceBefore=7, spaceAfter=12,
                         keepWithNext=True)
SUBHEADING = ParagraphStyle('Subheading', parent=HEADING, fontSize=11.4,
                            leading=15, spaceBefore=13, spaceAfter=7)
TITLE = ParagraphStyle('Title', parent=HEADING, fontSize=24, leading=30)
SMALL = ParagraphStyle('Small', parent=BODY, fontSize=8.5, leading=12)
CODE = ParagraphStyle('Code', parent=BODY, fontName='Courier', fontSize=8.2, leading=11,
                      backColor=colors.HexColor('#f0f4f8'), borderPadding=6, spaceBefore=4, spaceAfter=11)
LINK = re.compile(r'\[([^\[\]]+)\]\((https://[^\s)]+)\)')
FENCE = re.compile(r'(```[^\n]*\n[\s\S]*?\n```)')


def markup(line):
    """Render the manuscript's inline code and source links."""
    formatted = []
    end = 0
    for link in LINK.finditer(line):
        formatted.append(escape(line[end:link.start()]))
        label, url = link.groups()
        safe_url = escape(url, {'"': '&quot;'})
        formatted.append(f'<link href="{safe_url}" color="#17466b"><u>{escape(label)}</u></link>')
        end = link.end()
    formatted.append(escape(line[end:]))
    return re.sub(r'`([^`]+)`', r'<font name="Courier" size="8.6">\1</font>', ''.join(formatted))

files = {lang: sorted((ROOT / lang).glob('*.md')) for lang in ('nl', 'en')}
assert len(files['nl']) == len(files['en']) == 12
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
    assert FENCE.findall(left) == FENCE.findall(right), (nl.name, 'code excerpts')
    assert len(FENCE.findall(left)) == 1, (nl.name, 'missing code excerpt')
    left_links = [url for _, url in LINK.findall(left)]
    right_links = [url for _, url in LINK.findall(right)]
    assert left_links == right_links and len(left_links) >= 3, (nl.name, 'evidence links')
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
        'nl_words': len(left.split()), 'en_words': len(right.split()),
        'code_excerpt_parity': 'PASS', 'source_links': len(left_links)})


evidence_path = ROOT / 'evidence_snapshot_20261210.json'
evidence = json.loads(evidence_path.read_text())
for lang, chapters in files.items():
    current = next(path for path in chapters if path.name.startswith('12_')).read_text()
    for official in evidence['official_selected']:
        assert official['status'] == 'COMPLETE' and official['public_score'] is not None
        score = official['public_score'].replace('.', ',') if lang == 'nl' else official['public_score']
        if official['ref'] == '59513718':
            historic = next(path for path in chapters if path.name.startswith('06_')).read_text()
            assert all(value in historic for value in (official['ref'], score))
        else:
            row = f"| {official['label']} | {official['ref']} | {score} |"
            assert row in current, (lang, official['ref'], 'official score row')
    l2 = evidence['l2_fixed_pool']['summary']['all']
    for model in ('e5', 'l2', 'e5_top1_l2_tail'):
        value = f"{l2['models'][model]['mrr25']:.5f}"
        assert (value.replace('.', ',') if lang == 'nl' else value) in current

cat27 = evidence['cat27']
assert round(100 * cat27['unique_link'] / cat27['all_cases'], 2) == 2.15
assert round(100 * cat27['correct_unique_link_from_source_report'] / cat27['all_cases'], 2) == 1.72
assert round(100 * cat27['correct_unique_link_from_source_report'] / cat27['unique_link'], 1) == 79.8
case_counts = evidence['old500_counts']
assert sum(case_counts['cohort'].values()) == sum(case_counts['classes'].values()) == case_counts['unique_metric_keys'] == 500
assert case_counts['protected_holdout_cases'] == 0
alpha = evidence['alphafill_455']
assert alpha['E0_pool_recall_n'] + alpha['E0_missing'] == alpha['cases'] == 455
assert alpha['E0_pool_recall_n'] == alpha['E0_union_AlphaFill_mass_recall_n']
assert alpha['AlphaFill_stereo_only_addition'] == alpha['AlphaFill_correct_new_E0_key'] == 0
report['current_evidence'] = {
    'snapshot_sha256': hashlib.sha256(evidence_path.read_bytes()).hexdigest(),
    'official_rows_checked': len(evidence['official_selected']),
    'registered_case_counts_and_cat27_denominators': 'PASS',
}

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

case_path = ROOT / 'case_evidence.json'
case_bytes = case_path.read_bytes()
cases_sha = hashlib.sha256(case_bytes).hexdigest()
case_data = json.loads(case_bytes)
cases = case_data['cases']
assert Counter(row['class'] for row in cases) == {'class1': 15, 'class2': 15, 'class3': 15}
assert sum(row['replay_pool_hit'] for row in cases) == 41
assert sum(len(row['acquisition_summary']['precursor_residuals_ppm']) for row in cases) == 105
nb_path = ROOT / 'CASMI26_code_review.ipynb'
notebook = json.loads(nb_path.read_text())
assert notebook['metadata']['case_evidence_sha256'] == cases_sha
case_outputs = []
for cell in notebook['cells']:
    for output in cell.get('outputs', []):
        assert output['output_type'] != 'error'
        case_outputs.extend(re.findall(r'^### (C[123]-\d\d)$', ''.join(
            output.get('data', {}).get('text/markdown', [])), re.M))
assert case_outputs == [row['case'] for row in cases]
for number in (1, 2, 3):
    sample = [row for row in cases if row['class'] == f'class{number}']
    cells = [f'{sum(row["replay_pool_hit"] for row in sample)}/15']
    for stage in ('mass', 'e0', 'e1u'):
        values = [row['stages'][stage] for row in sample]
        ranks = [s['truth_rank'] for s in values]
        rr = sum(1 / rank for rank in ranks if rank is not None and rank <= 25) / len(ranks)
        rmse = math.sqrt(sum(s['top']['abs_error_ppm'] ** 2 for s in values) / len(values))
        cells.extend([f'{rr:.4f}', f'{rmse:.3f}'])
    line = '| ' + ' | '.join([str(number), *cells]) + ' |'
    assert line in roadmap_en and line.replace('.', ',') in roadmap_nl, (number, 'case ranking table')
report['case_review'] = {
    'cases_per_class': dict(Counter(row['class'] for row in cases)),
    'evidence_sha256': cases_sha,
    'notebook_sha256': hashlib.sha256(nb_path.read_bytes()).hexdigest(),
    'executed_case_outputs': len(case_outputs),
    'bilingual_table_matches_case_evidence': True,
}

for lang in ('nl', 'en'):
    title = 'CASMI26: kritische paperreview' if lang == 'nl' else 'CASMI26: critical paper review'
    subtitle = ('Twaalf hoofdstukken | 10 december 2026 | Onderzoeksdoel 0,80' if lang == 'nl'
                else 'Twelve chapters | 10 December 2026 | Research target 0.80')
    scope = ('De hoofdstukken koppelen meting, kandidaatdekking en rangschikking aan broncode, datamodel en bewijs. Het bijbehorende notebook rekent 45 gelabelde DEV-cases door en beoordeelt het concept per codeblok.' if lang == 'nl'
             else 'The chapters connect measurement, candidate coverage and ranking to source code, the data model and evidence. The companion notebook works through 45 labelled DEV cases and reviews the draft code block by block.')
    full_text = '# ' + title + '\n\n' + subtitle + '\n\n' + scope + '\n\n' + '\n\n'.join(p.read_text() for p in files[lang])
    combined = ROOT / ('CASMI26_review_' + lang.upper() + '.md')
    combined.write_text(full_text)
    story = [Paragraph(escape(title), TITLE), Spacer(1, 18),
             Paragraph(escape(subtitle), HEADING), Spacer(1, 14), Paragraph(escape(scope), BODY),
             Spacer(1, 16)]
    for path in files[lang]:
        first_heading = path.read_text().splitlines()[0].removeprefix('# ')
        story.append(Paragraph(escape(first_heading), SMALL))
    story.append(PageBreak())
    for path in files[lang]:
        story.append(Spacer(1, 12))
        chunks = FENCE.split(path.read_text().strip())
        blocks = [block for part in chunks if part.strip() for block in (
            [part] if part.startswith('```') else re.split(r'\n\s*\n', part.strip()))]
        for index, block in enumerate(blocks):
            if index and blocks[index - 1].startswith('```') and LINK.match(block):
                continue
            if block.startswith('```'):
                display_lines = []
                for line in block.splitlines()[1:-1]:
                    display_lines.extend(textwrap.wrap(line, width=97, subsequent_indent='        ',
                        break_long_words=False, break_on_hyphens=False) or [''])
                snippet = XPreformatted(escape('\n'.join(display_lines)), CODE)
                links = blocks[index + 1]
                assert LINK.match(links), (path, 'source links must follow each excerpt')
                story.append(KeepTogether([snippet, Paragraph(markup(links), BODY)]))
                continue
            if block.startswith('|'):
                cells = [line.strip().strip('|').split('|') for line in block.splitlines()]
                rows = [[Paragraph(markup(cell.strip()), SMALL) for cell in row]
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
            if block.startswith('## '):
                story.append(Paragraph(escape(block[3:]), SUBHEADING))
            elif block.startswith('# '):
                story.append(Paragraph(escape(block[2:]), HEADING))
            else:
                story.append(Paragraph(markup(block), BODY))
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
    for claim in [f'C{i:02}' for i in range(1, 33)]:
        assert claim in extracted, (lang, claim)
    expected_links = {url for _, url in LINK.findall(full_text)}
    actual_links = {action['/URI'] for page in reader.pages for annotation in page.get('/Annots', [])
                    if (action := annotation.get_object().get('/A')) and '/URI' in action}
    assert expected_links <= actual_links, (lang, expected_links - actual_links)
    report['pdfs'][lang] = {'path': str(pdf.relative_to(REPO)),
        'pages': len(reader.pages), 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(),
        'text_extraction': 'PASS', 'distinct_clickable_source_links': len(actual_links),
        'bytes': pdf.stat().st_size}

(ROOT / 'validation.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report['pdfs'], indent=2))
