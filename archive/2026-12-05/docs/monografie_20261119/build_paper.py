"""Build a stand-alone paper (one markdown file) with the monograph's layout and native LaTeX equations.
Usage: python build_paper.py <file.md> <out.docx> "<subtitle>"
"""
import sys
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
import build_monografie as B
import latex_omml


def main():
    src, out, subtitle = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    print('formulas', latex_omml.prepare([src]))
    doc = Document(); B.configure_document(doc)
    hp = doc.sections[0].header.paragraphs[0]
    for r in hp.runs:
        r.text = ''
    hp.runs[0].text = 'Staalslak ≤ 10 µm · MS-monstervoorbereiding' if hp.runs else hp.add_run('Staalslak ≤ 10 µm · MS-monstervoorbereiding')
    title = next(l[2:].strip() for l in src.read_text(encoding='utf-8').splitlines() if l.startswith('# '))
    for _ in range(5):
        doc.add_paragraph()
    t = doc.add_paragraph(style='Title'); t.alignment = WD_ALIGN_PARAGRAPH.CENTER; t.add_run(title)
    s = doc.add_paragraph(style='Subtitle'); s.alignment = WD_ALIGN_PARAGRAPH.CENTER; s.add_run(subtitle)
    a = doc.add_paragraph(); a.alignment = WD_ALIGN_PARAGRAPH.CENTER; a.add_run('Edwin Hauwert\n').bold = True; a.add_run('Slag B.V. / VirtualV · 22 november 2026')
    doc.add_page_break()
    text = src.read_text(encoding='utf-8'); body = text.split('\n', 1)[1]   # drop the title line; chapter numbering off
    tmp = out.with_suffix('.body.md'); tmp.write_text('# Inhoud en uitwerking\n' + body, encoding='utf-8')
    B.add_chapter(doc, tmp); tmp.unlink()
    doc.core_properties.title = title; doc.core_properties.author = 'Edwin Hauwert'
    doc.save(out); print(out)


if __name__ == '__main__':
    main()
