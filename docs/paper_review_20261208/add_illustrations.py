"""Append two localized vector-figure pages to the verified review PDFs."""

import argparse
import hashlib
import io
import json
from pathlib import Path
from xml.sax.saxutils import escape

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence_snapshot_20261210.json'
PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 48
BODY_WIDTH = PAGE_WIDTH - 2 * MARGIN
INK = colors.HexColor('#17293b')
BLUE = colors.HexColor('#286a91')
TEAL = colors.HexColor('#148071')
ORANGE = colors.HexColor('#af5226')
MUTED = colors.HexColor('#4a5e72')
RULE = colors.HexColor('#dce5ed')
PALE = colors.HexColor('#eff5f9')
WHITE = colors.white

COPY = {
    'en': {
        'figure': 'Figure', 'title1': 'From spectrum to rank', 'title2': 'Two different kinds of evidence',
        'subtitle1': 'Pipeline diagnosis and the fixed-pool L2 comparison',
        'subtitle2': 'Structure-side matching and measured candidate recovery',
        'flow': 'Follow the reference through every selection step',
        'flow_sub': 'Proposed audit. Carry the same reference key across all four steps.',
        'steps': ['Mass and adduct', 'Candidate union', 'Preselection', 'Final ranking'],
        'pool': 'Missing from the candidate pool',
        'pool_text': 'Check ion conversion, source coverage and early caps. A final ranker can only order structures still present.',
        'rank': 'Present but ranked too low',
        'rank_text': 'Check matched spectra, score joins and same-formula distractors. Preserve alternative stereoisomers in the evidence.',
        'l2': 'E5 led the comparison on identical candidates',
        'l2_sub': '{views} R3DEV views from {identities} identities',
        'l2_names': ['E5 alone', 'E5 first, L2 tail', 'L2 alone'],
        'l2_caption': 'Development MRR@25. Changing the first-place leader and changing the remaining ranks are separate interventions.',
        'cat': 'Cat27 used the true structure and category',
        'cat_sub': 'Counts from the structure-side procedure. Card widths do not encode counts.',
        'cat_labels': ['Known identities', 'Exactly one leaf match', 'Correct unique match'],
        'cat_caption': '{unique_pct}% had a unique match. Of those, {conditional_pct}% matched the correct leaf. The correct unique match rate across all cases was {all_pct}%.',
        'alpha': 'AlphaFill did not recover missing references',
        'alpha_sub': 'Same {total}-case panel before and after the add-only union',
        'alpha_rows': ['Archived E0 pool', 'E0 plus AlphaFill'],
        'found': 'Reference present', 'missing': 'Reference missing',
        'alpha_caption': 'The net gain was {added} of {missing} missing references. The {first} first places within AlphaFill-only lists measure a separate ranking outcome.',
        'footer': 'CASMI26 internal review  •  10 December 2026  •  Chapter 12',
        'bookmark': 'Figures | Candidate coverage and ranking',
    },
    'nl': {
        'figure': 'Figuur', 'title1': 'Van spectrum naar rang', 'title2': 'Twee verschillende soorten bewijs',
        'subtitle1': 'Pijplijndiagnose en de L2-vergelijking op een vaste pool',
        'subtitle2': 'Structuurkoppeling en gemeten kandidaatherstel',
        'flow': 'Volg de referentie door elke selectiestap',
        'flow_sub': 'Voorgestelde audit. Volg in alle vier de stappen dezelfde referentiesleutel.',
        'steps': ['Massa en adduct', 'Kandidaatvereniging', 'Voorselectie', 'Eindrangschikking'],
        'pool': 'Ontbreekt in de kandidaatpool',
        'pool_text': 'Controleer ionconversie, brondekking en vroege afkapping. Een rangschikker kan alleen aanwezige structuren ordenen.',
        'rank': 'Aanwezig maar te laag gerangschikt',
        'rank_text': 'Controleer passende spectra, scorekoppelingen en afleiders met dezelfde formule. Bewaar alternatieve stereoisomeren.',
        'l2': 'E5 scoorde hoger op dezelfde kandidaten',
        'l2_sub': '{views} R3DEV-views van {identities} identiteiten',
        'l2_names': ['Alleen E5', 'E5 eerst, L2 erna', 'Alleen L2'],
        'l2_caption': 'MRR@25 op ontwikkeldata. De leider op rang 1 vervangen en de resterende posities herschikken zijn afzonderlijke ingrepen.',
        'cat': 'Cat27 gebruikte de ware structuur en categorie',
        'cat_sub': 'Tellingen uit de structuurprocedure. De kaartbreedtes geven de aantallen niet weer.',
        'cat_labels': ['Bekende identiteiten', 'Precies één bladtreffer', 'Juiste unieke treffer'],
        'cat_caption': '{unique_pct}% had een unieke treffer. Daarvan wees {conditional_pct}% naar het juiste blad. Over alle casussen bedroeg het aandeel juiste unieke treffers {all_pct}%.',
        'alpha': 'AlphaFill herstelde geen ontbrekende referenties',
        'alpha_sub': 'Hetzelfde panel van {total} casussen vóór en na toevoeging van AlphaFill',
        'alpha_rows': ['Gearchiveerde E0-pool', 'E0 plus AlphaFill'],
        'found': 'Referentie aanwezig', 'missing': 'Referentie ontbreekt',
        'alpha_caption': 'De nettowinst was {added} van {missing} ontbrekende referenties. De {first} eerste plaatsen binnen AlphaFill-lijsten meten een afzonderlijke ranguitkomst.',
        'footer': 'CASMI26 interne review  •  10 december 2026  •  Hoofdstuk 12',
        'bookmark': 'Figuren | Kandidaatdekking en rangschikking',
    },
    'yue': {
        'figure': '圖', 'title1': '由質譜到排名', 'title2': '兩種唔同嘅證據',
        'subtitle1': '流程診斷同固定候選池嘅 L2 比較',
        'subtitle2': '由結構出發嘅配對，同實測候選恢復',
        'flow': '逐步追蹤參考答案有冇保留',
        'flow_sub': '建議審核方法。四個步驟用同一個參考評分鍵。',
        'steps': ['質量同加合離子', '候選聯集', '預先篩選', '最終排名'],
        'pool': '參考答案唔喺候選池',
        'pool_text': '檢查離子換算、來源覆蓋同過早截斷。排名只可以處理仲喺池入面嘅結構。',
        'rank': '有參考答案但排名太低',
        'rank_text': '檢查質譜配對、分數合併同同分子式嘅干擾候選。保留其他立體異構體嘅證據。',
        'l2': '用同一批候選時，E5 分數較高',
        'l2_sub': '{identities} 個身份嘅 {views} 個 R3DEV 視圖',
        'l2_names': ['單用 E5', 'E5 排首位，其餘用 L2', '單用 L2'],
        'l2_caption': '開發數據嘅 MRR@25。改第一名同重排其餘名次係兩個唔同嘅改動。',
        'cat': 'Cat27 用咗真實結構同真實類別',
        'cat_sub': '由結構出發嘅配對計數。方框寬度唔代表數量。',
        'cat_labels': ['已知身份', '只配對到一個葉節點', '正確而唯一嘅配對'],
        'cat_caption': '{unique_pct}% 嘅個案有唯一配對，當中 {conditional_pct}% 指向正確葉節點。以全部個案計，正確而唯一嘅配對率係 {all_pct}%。',
        'alpha': 'AlphaFill 冇補返缺失嘅參考答案',
        'alpha_sub': '加入 AlphaFill 前後都用同一批 {total} 個個案',
        'alpha_rows': ['已存檔嘅 E0 候選池', 'E0 加 AlphaFill'],
        'found': '有參考答案', 'missing': '缺失參考答案',
        'alpha_caption': '{missing} 個缺失參考答案入面補返 {added} 個。單用 AlphaFill 候選時有 {first} 個參考排第一，呢個係另一個排名結果。',
        'footer': 'CASMI26 內部評審  •  2026 年 12 月 10 日  •  第 12 章',
        'bookmark': '插圖｜候選覆蓋同排名',
    },
}


def value(number, lang, decimals=None):
    text = f'{number:,}' if decimals is None else f'{number:,.{decimals}f}'
    return text.translate(str.maketrans(',.', '.,')) if lang == 'nl' else text


def paragraph(canvas, text, x, top, width, font, size=10, color=INK):
    style = ParagraphStyle('Figure text', fontName=font, fontSize=size, leading=size * 1.32,
                           textColor=color, wordWrap='CJK' if font == 'Yue' else None)
    block = Paragraph(escape(text), style)
    _, height = block.wrap(width, PAGE_HEIGHT)
    block.drawOn(canvas, x, top - height)


def heading(canvas, number, title, subtitle, top, font, label):
    paragraph(canvas, f'{label} {number}   {title}', MARGIN, top, BODY_WIDTH, font, 14)
    paragraph(canvas, subtitle, MARGIN, top - 25, BODY_WIDTH, font, 10, MUTED)


def page(canvas, title, subtitle, footer, font, page_number):
    canvas.setFillColor(TEAL)
    canvas.rect(MARGIN, PAGE_HEIGHT - 50, 38, 4, stroke=0, fill=1)
    paragraph(canvas, title, MARGIN, PAGE_HEIGHT - 67, BODY_WIDTH, font, 24)
    paragraph(canvas, subtitle, MARGIN, PAGE_HEIGHT - 107, BODY_WIDTH, font, 11, MUTED)
    canvas.setStrokeColor(RULE)
    canvas.line(MARGIN, 47, PAGE_WIDTH - MARGIN, 47)
    paragraph(canvas, footer, MARGIN, 36, BODY_WIDTH - 50, font, 8, MUTED)
    canvas.setFont(font, 9)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(PAGE_WIDTH - MARGIN, 28, str(page_number))


def pipeline(canvas, labels, font):
    width = (BODY_WIDTH - 45) / 4
    for index, name in enumerate(labels['steps']):
        x = MARGIN + index * (width + 15)
        canvas.setFillColor(PALE)
        canvas.roundRect(x, 579, width, 59, 5, stroke=0, fill=1)
        paragraph(canvas, str(index + 1), x + 8, 632, width - 16, font, 10, TEAL)
        paragraph(canvas, name, x + 8, 614, width - 16, font, 10)
        if index < 3:
            arrow = x + width + 3
            canvas.setStrokeColor(BLUE)
            canvas.line(arrow, 609, arrow + 8, 609)
            canvas.line(arrow + 5, 612, arrow + 8, 609)
            canvas.line(arrow + 5, 606, arrow + 8, 609)
    width = (BODY_WIDTH - 18) / 2
    for index, key in enumerate(('pool', 'rank')):
        x = MARGIN + index * (width + 18)
        paragraph(canvas, labels[key], x, 556, width, font, 11, TEAL if index == 0 else BLUE)
        paragraph(canvas, labels[key + '_text'], x, 535, width, font, 10)


def rank_bars(canvas, labels, l2, lang, font):
    origin = MARGIN + 145
    width = BODY_WIDTH - 208
    spectrum = ('e5', 'e5_top1_l2_tail', 'l2')
    bar_colors = (TEAL, BLUE, ORANGE)
    for index, (model, name, fill) in enumerate(zip(spectrum, labels['l2_names'], bar_colors)):
        y = 371 - index * 52
        score = l2['models'][model]['mrr25']
        paragraph(canvas, name, MARGIN, y + 13, origin - MARGIN - 10, font)
        canvas.setFillColor(PALE)
        canvas.roundRect(origin, y - 5, width, 22, 4, stroke=0, fill=1)
        canvas.setFillColor(fill)
        canvas.roundRect(origin, y - 5, width * score / 0.5, 22, 4, stroke=0, fill=1)
        paragraph(canvas, value(score, lang, 5), origin + width + 9, y + 13, 61, font, 10)
    for tick in range(6):
        label = f'{tick / 10:.1f}'.replace('.', ',' if lang == 'nl' else '.')
        x = origin + tick * width / 5
        canvas.setStrokeColor(RULE)
        canvas.line(x, 231, x, 237)
        paragraph(canvas, label, x - 8, 226, 28, font, 8, MUTED)
    paragraph(canvas, labels['l2_caption'], MARGIN, 178, BODY_WIDTH, font, 10, MUTED)


def category_cards(canvas, labels, data, lang, font):
    keys = ('all_cases', 'unique_link', 'correct_unique_link_from_source_report')
    width = (BODY_WIDTH - 28) / 3
    for index, (name, key) in enumerate(zip(labels['cat_labels'], keys)):
        x = MARGIN + index * (width + 14)
        canvas.setFillColor(PALE)
        canvas.roundRect(x, 565, width, 78, 5, stroke=0, fill=1)
        paragraph(canvas, value(data[key], lang), x + 12, 634, width - 24, font, 23, TEAL)
        paragraph(canvas, name, x + 12, 600, width - 24, font, 10)
    ratios = {'unique_pct': value(100 * data['unique_link'] / data['all_cases'], lang, 2),
              'conditional_pct': value(100 * data[keys[2]] / data['unique_link'], lang, 1),
              'all_pct': value(100 * data[keys[2]] / data['all_cases'], lang, 2)}
    paragraph(canvas, labels['cat_caption'].format(**ratios), MARGIN, 543, BODY_WIDTH, font, 10, MUTED)


def alpha_bars(canvas, labels, data, lang, font):
    origin = MARGIN + 153
    width = BODY_WIDTH - 153
    for index, (label, key) in enumerate(zip(labels['alpha_rows'], ('E0_pool_recall_n', 'E0_union_AlphaFill_mass_recall_n'))):
        y = 351 - index * 57
        present = data[key]
        present_width = width * present / data['cases']
        paragraph(canvas, label, MARGIN, y + 14, origin - MARGIN - 10, font, 10)
        canvas.setFillColor(PALE)
        canvas.rect(origin, y - 8, width, 28, stroke=0, fill=1)
        canvas.setFillColor(TEAL)
        canvas.rect(origin, y - 8, present_width, 28, stroke=0, fill=1)
        paragraph(canvas, value(present, lang), origin + 12, y + 13, present_width - 24, font, 10, WHITE)
        paragraph(canvas, value(data['cases'] - present, lang), origin + present_width + 12, y + 13,
                  width - present_width - 18, font, 10)
    paragraph(canvas, labels['found'], origin, 263, width / 2, font, 9, TEAL)
    paragraph(canvas, labels['missing'], origin + width / 2, 263, width / 2, font, 9, MUTED)
    paragraph(canvas, labels['alpha_caption'].format(added=data['AlphaFill_correct_new_E0_key'],
              missing=data['E0_missing'], first=data['AlphaFill_only_fragment_reference_at_1']),
              MARGIN, 199, BODY_WIDTH, font, 10, MUTED)


def illustrations(evidence, lang, base_pages):
    labels = COPY[lang]
    font = 'Yue' if lang == 'yue' else 'Paper'
    output = io.BytesIO()
    canvas = Canvas(output, pagesize=A4, invariant=True, pageCompression=True)
    l2 = evidence['l2_fixed_pool']['summary']['all']
    page(canvas, labels['title1'], labels['subtitle1'], labels['footer'], font, base_pages + 1)
    heading(canvas, 1, labels['flow'], labels['flow_sub'], 695, font, labels['figure'])
    pipeline(canvas, labels, font)
    heading(canvas, 2, labels['l2'], labels['l2_sub'].format(views=l2['views'], identities=l2['identities']),
            455, font, labels['figure'])
    rank_bars(canvas, labels, l2, lang, font)
    canvas.showPage()
    page(canvas, labels['title2'], labels['subtitle2'], labels['footer'], font, base_pages + 2)
    heading(canvas, 3, labels['cat'], labels['cat_sub'], 695, font, labels['figure'])
    category_cards(canvas, labels, evidence['cat27'], lang, font)
    alpha = evidence['alphafill_455']
    heading(canvas, 4, labels['alpha'], labels['alpha_sub'].format(total=alpha['cases']),
            455, font, labels['figure'])
    alpha_bars(canvas, labels, alpha, lang, font)
    canvas.showPage()
    canvas.save()
    output.seek(0)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    fonts = Path('/System/Library/Fonts/Supplemental')
    pdfmetrics.registerFont(TTFont('Paper', str(fonts / 'Arial.ttf')))
    pdfmetrics.registerFont(TTFont('Yue', str(fonts / 'Arial Unicode.ttf')))
    evidence = json.loads(EVIDENCE.read_text())
    base_dir = ROOT.parents[1] / 'output' / 'pdf'
    validation = json.loads((ROOT / 'validation.json').read_text())['pdfs']
    validation['yue'] = json.loads((ROOT / 'validation_yue.json').read_text())['pdf']
    report = {'source_evidence_sha256': hashlib.sha256(EVIDENCE.read_bytes()).hexdigest(), 'editions': {}}
    for lang in COPY:
        source = base_dir / f'CASMI26_review_{lang.upper()}.pdf'
        sha = hashlib.sha256(source.read_bytes()).hexdigest()
        if sha != validation[lang]['sha256']:
            raise ValueError(f'{source.name} differs from its validation receipt')
        reader = PdfReader(source)
        writer = PdfWriter(clone_from=reader)
        pages = len(reader.pages)
        appendix = illustrations(evidence, lang, pages)
        writer.append(appendix, outline_item=COPY[lang]['bookmark'], import_outline=False)
        out = args.out / f'CASMI26_review_{lang.upper()}_illustrated.pdf'
        writer.write(out)
        final = PdfReader(out)
        assert len(final.pages) == pages + 2
        for base, new in zip(reader.pages, final.pages):
            assert base.extract_text() == new.extract_text()
            assert len(base.get('/Annots', ())) == len(new.get('/Annots', ()))
        excerpt = '\n'.join(p.extract_text() for p in final.pages[-2:])
        assert '\ufffd' not in excerpt and all(x in excerpt for x in ('596', '239', '312', '249', '379', '76'))
        report['editions'][lang] = {'file': out.name, 'base_sha256': sha, 'pages': len(final.pages),
                                   'sha256': hashlib.sha256(out.read_bytes()).hexdigest(), 'figures': 4}
    (args.out / 'illustration_receipt.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
