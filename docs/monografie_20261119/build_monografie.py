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

import latex_omml


ROOT = Path(__file__).resolve().parent
CHAPTERS = ROOT / "hoofdstukken"
OUTPUT = ROOT / "CASPER_Molecuulidentificatie_CASMI2026_Monografie_2026-12-15_v77.docx"
COVER_FIG = ROOT / "figuren" / "cover_trajectory.png"


def chapter_key(path: Path) -> tuple[int, str]:
    match = re.match(r"(\d+)_", path.name)
    return (int(match.group(1)) if match else 999, path.name)


PARTS = [(1, 29, "Deel I", "Grondslagen: chemie, fysica en het probleem"),
         (30, 48, "Deel II", "Methode, validatie en systeem"),
         (49, 58, "Deel III", "Resultaten en attributie"),
         (59, 89, "Deel IV", "Theorie en verdieping"),
         (90, 99, "Deel V", "Vooruitblik, bronnen en verder onderzoek"),
         (100, 115, "Deel VI", "Causaliteit en technische procesuitwerking"),
         (116, 139, "Deel VII", "Finalefase: modelontwikkeling, kalibratie van het klassement en notatie"),
         (140, 149, "Deel VIII", "Slotfase: private uitslag, toetsing en verantwoording")]
FRONT = ROOT / "voorwerk"


def number_of(path: Path):
    n = chapter_key(path)[0]
    return None if n in (0, 999) or path.parent == FRONT else n


def part_of(n):
    return next((p for p in PARTS if n is not None and p[0] <= n <= p[1]), None)


def title_of(path: Path) -> str:
    return next((line[2:].strip() for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("# ")), path.stem)


def figures_of(paths: list[Path]):
    out = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            t = line.strip()
            if t.startswith("![") and "](" in t:
                cap = t[2:].split("](", 1)[0]
                out.append((number_of(path), cap.split(". ")[0] + ". " + cap.split(". ")[1].split(".")[0] if cap.count(". ") >= 1 else cap))
    return out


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
    # inline LaTeX first (Claude 21-11): $...$ becomes a native Word equation between the text runs
    pieces = latex_omml.INLINE.split(text)
    if len(pieces) > 1:
        for k, piece in enumerate(pieces):
            if k % 2:
                if not latex_omml.append_inline(paragraph, piece):
                    paragraph.add_run(piece).italic = True
            elif piece:
                add_inline(paragraph, piece)
        return
    parts = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[[^\]]+\]\([^)]+\))", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            paragraph.add_run(part[2:-2]).bold = True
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
    normal.font.name = "Palatino Linotype"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    for name, size in [("Title", 25), ("Subtitle", 13), ("Heading 1", 18), ("Heading 2", 13), ("Heading 3", 11.5)]:
        style = document.styles[name]
        style.font.name = "Palatino Linotype"; style.font.bold = name.startswith("Heading")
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
    for _ in range(2):
        document.add_paragraph()
    kicker = document.add_paragraph(); kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = kicker.add_run("ENVEDA CASMI 2026  /  MONOGRAFIE"); r.font.size = Pt(9); r.bold = True; r.font.color.rgb = RGBColor(0x25, 0x7D, 0xE0)
    title = document.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("CASPER: a neural network for molecule identification from mass spectrometry")
    subtitle = document.add_paragraph(style="Subtitle")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Molecuulidentificatie uit tandemmassaspectra: een academische monografie over chemie, fysica, quantumrekenen, biologie en lerende systemen")
    if COVER_FIG.exists():
        fig = document.add_paragraph(); fig.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fig.add_run().add_picture(str(COVER_FIG), width=Cm(15.5))
        cap = document.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = cap.add_run("Alle 96 gescoorde inzendingen: publieke score (blauw) en private score (oranje) per inzending; ruiten zijn kopieen van openbare notebookstacks.")
        rc.font.size = Pt(8.5); rc.italic = True
    author = document.add_paragraph()
    author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    author.add_run("Edwin Hauwert\n").bold = True
    author.add_run("Kaggle: develuse  /  CASMI 2026 onderzoeksprogramma")
    metadata = document.add_table(rows=2, cols=4)
    metadata.style = "Table Grid"
    tiles = [("0,340", "private MRR@25, telt"), ("4.832 / 7.425", "plaats, voorlopig"), ("102", "inzendingen"), (f"{total_words:,}".replace(",", "."), "woorden")]
    for i, (value, label) in enumerate(tiles):
        c0 = metadata.cell(0, i); c0.text = ""; rv = c0.paragraphs[0].add_run(value); rv.bold = True; rv.font.size = Pt(14)
        c0.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; set_cell_shading(c0, "EAF2FC")
        c1 = metadata.cell(1, i); c1.text = ""; rl = c1.paragraphs[0].add_run(label); rl.font.size = Pt(8.5)
        c1.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    status = document.add_paragraph(); status.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = status.add_run("Versie 77, 15 december 2026, na de voorlopige private uitslag en na verwerking van de externe review van 15 december. Slothoofdstuk 141 bevat de uitslag, de toetsing en de verantwoording.")
    rs.font.size = Pt(9)
    document.add_page_break()


def add_contents(document: Document, paths: list[Path]) -> None:
    heading = document.add_paragraph("Inhoud", style="Heading 1")
    heading.paragraph_format.space_before = Pt(0)
    seen = set()
    for path in paths:
        n = number_of(path); part = part_of(n)
        if part and part[2] not in seen:
            seen.add(part[2]); ph = document.add_paragraph(style="Normal"); ph.paragraph_format.space_before = Pt(8)
            run = ph.add_run(f"{part[2]}  {part[3]}"); run.bold = True; run.font.size = Pt(10.5)
        paragraph = document.add_paragraph(style="Normal")
        paragraph.paragraph_format.left_indent = Cm(0.5)
        paragraph.paragraph_format.space_after = Pt(1)
        paragraph.paragraph_format.line_spacing = 1.0
        paragraph.add_run((f"{n}   " if n is not None else "") + title_of(path)).font.size = Pt(10)
    document.add_page_break()
    figs = figures_of(paths)
    if figs:
        document.add_paragraph("Lijst van figuren", style="Heading 1")
        for n, cap in figs:
            para = document.add_paragraph(style="Normal"); para.paragraph_format.space_after = Pt(1); para.paragraph_format.line_spacing = 1.0
            para.add_run(cap).font.size = Pt(9)
        document.add_page_break()


def add_part_page(document: Document, part) -> None:
    for _ in range(8):
        document.add_paragraph()
    p1 = document.add_paragraph(style="Title"); p1.alignment = WD_ALIGN_PARAGRAPH.CENTER; p1.add_run(part[2])
    p2 = document.add_paragraph(style="Subtitle"); p2.alignment = WD_ALIGN_PARAGRAPH.CENTER; p2.add_run(part[3])
    document.add_page_break()


def add_chapter(document: Document, path: Path, number=None) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    first_content = True
    section_no = 0; eq_no = 0
    index = 0
    while index < len(lines):
        raw = lines[index]
        text = raw.strip()
        index += 1
        if not text or text.startswith("<!--"):
            continue
        if text.startswith("```"):
            # Preserve literal indentation and avoid interpreting code as headings/tables.
            while index < len(lines) and not lines[index].strip().startswith("```"):
                paragraph = document.add_paragraph(style="Normal")
                paragraph.paragraph_format.left_indent = Cm(0.25)
                paragraph.paragraph_format.right_indent = Cm(0.25)
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0
                run = paragraph.add_run(lines[index] or " ")
                run.font.name = "Courier New"
                run.font.size = Pt(8.5)
                index += 1
            if index < len(lines):
                index += 1
            document.add_paragraph().paragraph_format.space_after = Pt(3)
            continue
        if text.startswith("$$"):   # display LaTeX (Claude 21-11): $$...$$ on one line or a $$ ... $$ block
            if text == "$$":
                block = []
                while index < len(lines) and lines[index].strip() != "$$":
                    block.append(lines[index]); index += 1
                index += 1; formula = "\n".join(block).strip()
            else:
                formula = text[2:-2].strip()
            eq_no += 1
            if not latex_omml.add_display(document, formula, f"{number}.{eq_no}" if number is not None else None):
                document.add_paragraph(formula, style="Normal")
            continue
        if text.startswith("# "):
            if not first_content:
                document.add_page_break()
            chapter_title = text[2:].strip()
            if number is not None:
                chapter_title = re.sub(rf"^{number}[.)]?\s+", "", chapter_title)
            paragraph = document.add_paragraph((f"{number}   " if number is not None else "") + chapter_title, style="Heading 1")
            paragraph.paragraph_format.page_break_before = not first_content
            first_content = False
        elif text.startswith("### "):   # subsections (Claude 22-11): previously rendered literally
            sub = text[4:].strip()
            if number is not None and re.match(r"^\d+\.\d+\s", sub):   # '### 8.1 Titel' -> '89.8.1 Titel' (Claude 23-11)
                sub = f"{number}." + sub
            paragraph = document.add_paragraph(sub, style="Heading 3")
        elif text.startswith("## "):
            section_no += 1
            title = re.sub(r"^\d+[a-z]?\.\s+", "", text[3:].strip()) if number is not None else text[3:].strip()   # no double numbering (Claude 22-11)
            paragraph = document.add_paragraph((f"{number}.{section_no}   " if number is not None else "") + title, style="Heading 2")
            if text[3:].strip() == "Resultaten per foutklasse":
                paragraph.paragraph_format.page_break_before = True
        elif text.startswith("![") and "](" in text and text.endswith(")"):
            # figure (Claude 21-11): ![caption](figuren/file.png), path relative to the chapter or the monograph folder
            caption, source = text[2:-1].split("](", 1)
            image = next((c for c in (path.parent / source, path.parent.parent / source) if c.exists()), None)
            if image is not None:
                document.add_picture(str(image), width=Cm(15.5))
                document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                label = document.add_paragraph(style="Normal")
                label.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = label.add_run(caption)
                run.italic = True
                run.font.size = Pt(9)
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
    print('formulas', latex_omml.prepare(paths))
    front = sorted(FRONT.glob("*.md")) if FRONT.exists() else []
    print('formulas (front)', latex_omml.prepare(front))
    add_cover(document, total_words)
    statements = [path for path in front if 'stellingen' in path.name]
    for path in front:
        if "symbolen" not in path.name and path not in statements:
            add_chapter(document, path); document.add_page_break()
    add_contents(document, paths)
    for path in front:
        if "symbolen" in path.name:
            add_chapter(document, path); document.add_page_break()
    current = None
    for path in paths:
        n = number_of(path); part = part_of(n)
        if part and part is not current:
            document.add_page_break(); add_part_page(document, part); current = part
        add_chapter(document, path, n)
    for path in statements:
        document.add_page_break()
        add_chapter(document, path)
    document.core_properties.title = "CASPER: a neural network for molecule identification from mass spectrometry"
    document.core_properties.author = "Edwin Hauwert"
    document.core_properties.subject = "CASMI 2026 conceptmonografie"
    document.save(OUTPUT)
    print(OUTPUT)
    print(total_words)


if __name__ == "__main__":
    main()
