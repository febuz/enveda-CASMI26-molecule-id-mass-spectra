from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
CHAPTERS = ROOT / "hoofdstukken"
OUTPUT = ROOT / "Molecuulidentificatie_CASMI2026_Conceptmonografie_2026-11-21_v10.docx"


def chapter_key(path: Path) -> tuple[int, str]:
    match = re.match(r"(\d+)_", path.name)
    return (int(match.group(1)) if match else 999, path.name)


def word_count(paths: list[Path]) -> int:
    return sum(len(re.findall(r"\b[\wÀ-ÿ'-]+\b", path.read_text(encoding="utf-8"))) for path in paths)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    tc_pr.append(shading)


def set_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("Pagina ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def add_inline(paragraph, text: str) -> None:
    parts = re.split(r"(\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("["):
            match = re.match(r"\[([^\]]+)\]\(([^)]+)\)", part)
            if match:
                paragraph.add_run(match.group(1))
                paragraph.add_run(f" ({match.group(2)})").italic = True
                continue
        if part.startswith("*") and part.endswith("*"):
            paragraph.add_run(part[1:-1]).italic = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = "Courier New"
        else:
            paragraph.add_run(part)


def configure_document(document: Document) -> None:
    section = document.sections[0]
    section.top_margin = Cm(2.3)
    section.bottom_margin = Cm(2.1)
    section.left_margin = Cm(2.45)
    section.right_margin = Cm(2.45)

    normal = document.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.18

    for name, size in [("Title", 25), ("Subtitle", 13), ("Heading 1", 18), ("Heading 2", 13)]:
        style = document.styles[name]
        style.font.name = "Aptos Display" if name != "Normal" else "Aptos"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(18 if name.startswith("Heading") else 0)
        style.paragraph_format.space_after = Pt(9)
    title_ppr = document.styles["Title"]._element.pPr
    if title_ppr is not None:
        title_border = title_ppr.find(qn("w:pBdr"))
        if title_border is not None:
            title_ppr.remove(title_border)

    if "Citation" not in document.styles:
        citation = document.styles.add_style("Citation", WD_STYLE_TYPE.PARAGRAPH)
        citation.font.name = "Aptos"
        citation.font.size = Pt(9)
        citation.font.color.rgb = RGBColor(80, 80, 80)
        citation.paragraph_format.space_after = Pt(6)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    header.add_run("Molecuulidentificatie en CASMI 2026").font.size = Pt(8)
    footer = section.footer.paragraphs[0]
    set_page_number(footer)


def add_cover(document: Document, total_words: int) -> None:
    for _ in range(6):
        document.add_paragraph()
    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("Molecuulidentificatie uit tandemmassaspectra")
    subtitle = document.add_paragraph(style="Subtitle")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Een academische conceptmonografie over chemie, fysica, quantumrekenen, biologie en lerende systemen")
    document.add_paragraph()
    author = document.add_paragraph()
    author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    author.add_run("Edwin Hauwert\n").bold = True
    author.add_run("CASMI 2026 onderzoeksprogramma")
    document.add_paragraph()
    metadata = document.add_table(rows=4, cols=2)
    metadata.style = "Table Grid"
    entries = [
        ("Versie", "Conceptmonografie 10"),
        ("Datum", date(2026, 11, 21).isoformat()),
        ("Omvang", f"{total_words:,} woorden in deze versie".replace(",", ".")),
        ("Status", "Onderzoek in uitvoering; resultaten en voorstellen zijn gescheiden"),
    ]
    for row, (label, value) in zip(metadata.rows, entries):
        row.cells[0].text = label
        row.cells[1].text = value
        set_cell_shading(row.cells[0], "D9E2F3")
        for paragraph in row.cells[0].paragraphs:
            paragraph.runs[0].bold = True
    document.add_page_break()


def add_contents(document: Document, paths: list[Path]) -> None:
    heading = document.add_paragraph("Inhoud", style="Heading 1")
    heading.paragraph_format.space_before = Pt(0)
    for path in paths:
        title = next((line[2:].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("# ")), path.stem)
        paragraph = document.add_paragraph(style="Normal")
        paragraph.paragraph_format.left_indent = Cm(0.4)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.add_run(title).font.size = Pt(10)
    document.add_page_break()


def add_chapter(document: Document, path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    first_content = True
    index = 0
    while index < len(lines):
        raw = lines[index]
        text = raw.strip()
        index += 1
        if not text:
            continue
        if text.startswith("# "):
            if not first_content:
                document.add_page_break()
            paragraph = document.add_paragraph(text[2:].strip(), style="Heading 1")
            paragraph.paragraph_format.page_break_before = not first_content
            first_content = False
        elif text.startswith("## "):
            paragraph = document.add_paragraph(text[3:].strip(), style="Heading 2")
            if text[3:].strip() == "Resultaten per foutklasse":
                paragraph.paragraph_format.page_break_before = True
        elif text.startswith("- "):
            paragraph = document.add_paragraph(style="List Bullet")
            add_inline(paragraph, text[2:])
        elif text.startswith("|"):
            markdown_rows = [text]
            while index < len(lines) and lines[index].strip().startswith("|"):
                markdown_rows.append(lines[index].strip())
                index += 1
            rows = []
            for row in markdown_rows:
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                if cells and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
                    continue
                rows.append(cells)
            if not rows:
                continue
            col_count = max(map(len, rows))
            table = document.add_table(rows=len(rows), cols=col_count)
            table.style = "Table Grid"
            table.autofit = True
            for row_i, cells in enumerate(rows):
                tr_pr = table.rows[row_i]._tr.get_or_add_trPr()
                cant_split = OxmlElement("w:cantSplit")
                tr_pr.append(cant_split)
                if row_i == 0:
                    repeat = OxmlElement("w:tblHeader")
                    repeat.set(qn("w:val"), "true")
                    tr_pr.append(repeat)
                for col_i in range(col_count):
                    cell = table.cell(row_i, col_i)
                    cell.text = ""
                    if col_i < len(cells):
                        add_inline(cell.paragraphs[0], cells[col_i])
                    for run in cell.paragraphs[0].runs:
                        run.font.size = Pt(9)
                    if row_i == 0:
                        set_cell_shading(cell, "D9E2F3")
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
        else:
            paragraph = document.add_paragraph(style="Normal")
            add_inline(paragraph, text)


def main() -> None:
    paths = sorted(CHAPTERS.glob("*.md"), key=chapter_key)
    if not paths:
        raise RuntimeError("Geen hoofdstukken gevonden")
    document = Document()
    configure_document(document)
    total_words = word_count(paths)
    add_cover(document, total_words)
    add_contents(document, paths)
    for path in paths:
        add_chapter(document, path)
    document.core_properties.title = "Molecuulidentificatie uit tandemmassaspectra"
    document.core_properties.author = "Edwin Hauwert"
    document.core_properties.subject = "CASMI 2026 conceptmonografie"
    document.save(OUTPUT)
    print(OUTPUT)
    print(total_words)


if __name__ == "__main__":
    main()
