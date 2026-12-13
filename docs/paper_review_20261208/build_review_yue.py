"""Build the Cantonese (yue) edition of the paper review from yue/*.md.

The Cantonese chapters are translations of the English chapters. Before rendering, every chapter must pass the
structural parity checks in check_yue.py against its English source. The PDF uses the same layout as
build_review.py, with Arial Unicode for CJK glyphs and CJK line breaking.
"""

from pathlib import Path
import hashlib
import json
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

from check_yue import check

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
OUTPUT = REPO / 'output' / 'pdf'
OUTPUT.mkdir(parents=True, exist_ok=True)
FONT = Path('/System/Library/Fonts/Supplemental/Arial Unicode.ttf')
pdfmetrics.registerFont(TTFont('PaperCJK', str(FONT)))
BODY = ParagraphStyle('Body', fontName='PaperCJK', fontSize=10.2, leading=14.5, spaceAfter=6.5,
                      alignment=TA_LEFT, wordWrap='CJK')
HEADING = ParagraphStyle('Heading', parent=BODY, fontSize=14.5, leading=19, spaceBefore=7, spaceAfter=12,
                         keepWithNext=True)
SUBHEADING = ParagraphStyle('Subheading', parent=HEADING, fontSize=11.8, leading=16, spaceBefore=13, spaceAfter=7)
TITLE = ParagraphStyle('Title', parent=HEADING, fontSize=24, leading=31)
SMALL = ParagraphStyle('Small', parent=BODY, fontSize=8.5, leading=12.5)
CODE = ParagraphStyle('Code', parent=BODY, fontName='Courier', fontSize=8.2, leading=11, wordWrap=None,
                      backColor=colors.HexColor('#f0f4f8'), borderPadding=6, spaceBefore=4, spaceAfter=11)
LINK = re.compile(r'\[([^\[\]]+)\]\((https://[^\s)]+)\)')
FENCE = re.compile(r'(```[^\n]*\n[\s\S]*?\n```)')
GLYPHS = pdfmetrics.getFont('PaperCJK').face.charToGlyph


def markup(line):
    """Render inline code and source links."""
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


CJK = re.compile(r'[　-〿㐀-鿿＀-￯]')


def join_lines(lines):
    """Join soft-wrapped lines: no space at a CJK boundary, one space between Latin words."""
    text = ''
    for line in (part.strip() for part in lines):
        if text and line and not (CJK.match(text[-1]) or CJK.match(line[0])):
            text += ' '
        text += line
    return text


files = sorted((ROOT / 'yue').glob('*.md'))
english = sorted((ROOT / 'en').glob('*.md'))
assert len(files) == len(english) == 12, (len(files), len(english))
report = {'source_language': 'en', 'chapters': [], 'automated_checks': 'PASS',
          'semantic_review': 'Translation of the English edition; structural checks are not a semantic proof.'}
for path, source in zip(files, english):
    assert path.name == source.name, (path.name, source.name)
    _, _, problems = check(path.name[:2])
    assert not problems, (path.name, problems)
    text = path.read_text()
    missing = sorted({ch for ch in text if ord(ch) > 127 and ord(ch) not in GLYPHS})
    assert not missing, (path.name, 'characters without a glyph in Arial Unicode', missing)
    report['chapters'].append({'chapter': int(path.name[:2]), 'yue': str(path.relative_to(ROOT)),
        'en': str(source.relative_to(ROOT)), 'claims': re.findall(r'論點 (C\d+)', text),
        'yue_sha256': hashlib.sha256(text.encode()).hexdigest(),
        'en_sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'parity_with_en': 'PASS'})

title = 'CASMI26：批判性論文評審（粵語版）'
subtitle = '十二章 | 2026 年 12 月 10 日 | 研究目標 0.80'
scope = ('各章將量度、候選覆蓋同排名，連返原始碼、數據模型同證據。配套嘅 notebook 逐個計算 45 個有標籤嘅 DEV 個案，'
         '並且逐個代碼塊評審初稿。呢個粵語版譯自英文版；如有出入，以英文版為準。')
full_text = '# ' + title + '\n\n' + subtitle + '\n\n' + scope + '\n\n' + '\n\n'.join(p.read_text() for p in files)
(ROOT / 'CASMI26_review_YUE.md').write_text(full_text)
story = [Paragraph(escape(title), TITLE), Spacer(1, 18), Paragraph(escape(subtitle), HEADING), Spacer(1, 14),
         Paragraph(escape(scope), BODY), Spacer(1, 16)]
for path in files:
    story.append(Paragraph(escape(path.read_text().splitlines()[0].removeprefix('# ')), SMALL))
story.append(PageBreak())
for path in files:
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
            rows = [[Paragraph(markup(cell.strip()), SMALL) for cell in row] for row in [cells[0], *cells[2:]]]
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
        block = join_lines(block.splitlines())
        if block.startswith('## '):
            story.append(Paragraph(escape(block[3:]), SUBHEADING))
        elif block.startswith('# '):
            story.append(Paragraph(escape(block[2:]), HEADING))
        else:
            story.append(Paragraph(markup(block), BODY))
pdf = OUTPUT / 'CASMI26_review_YUE.pdf'
page_number = lambda canvas, document: (canvas.saveState(), canvas.setFont('PaperCJK', 8),
    canvas.drawRightString(A4[0] - 48, 25, str(document.page)), canvas.restoreState())
SimpleDocTemplate(str(pdf), pagesize=A4, rightMargin=48, leftMargin=48, topMargin=46, bottomMargin=46,
                  title=title, author='CASMI26 research project - critical review').build(
                      story, onFirstPage=page_number, onLaterPages=page_number)
reader = PdfReader(str(pdf))
extracted = '\n'.join(page.extract_text() or '' for page in reader.pages)
assert '�' not in extracted
for claim in [f'C{i:02}' for i in range(1, 33)]:
    assert claim in extracted, claim
expected_links = {url for _, url in LINK.findall(full_text)}
actual_links = {action['/URI'] for page in reader.pages for annotation in page.get('/Annots', [])
                if (action := annotation.get_object().get('/A')) and '/URI' in action}
assert expected_links <= actual_links, expected_links - actual_links
report['pdf'] = {'path': str(pdf.relative_to(REPO)), 'pages': len(reader.pages),
                 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(), 'text_extraction': 'PASS',
                 'distinct_clickable_source_links': len(actual_links), 'bytes': pdf.stat().st_size}
(ROOT / 'validation_yue.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
print(json.dumps(report['pdf'], indent=2))
