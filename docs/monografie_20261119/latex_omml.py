"""LaTeX -> native Word equations (OMML) for build_monografie.py (owner 21-11: much more mathematics, matrix algebra).

All formulas of all chapters go through ONE pandoc run (pypandoc_binary ships pandoc): a markdown file with a marker
paragraph before every formula is converted to docx; the OMML element following each marker is cached by formula text.
Display math: a line (or block of lines) between $$ ... $$. Inline math: $...$ inside a sentence (no space after the
opening or before the closing dollar). Supports amsmath matrices (pmatrix, bmatrix), \\frac, \\sum, \\langle\\rangle, etc.
"""
from __future__ import annotations

import copy
import re
import tempfile
import zipfile
from pathlib import Path

from lxml import etree

INLINE = re.compile(r"(?<![\\$\w])\$(?!\s)([^$\n]+?)(?<!\s)\$(?![\w$])")
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_CACHE: dict[tuple[str, bool], etree._Element] = {}


def display_blocks(text: str) -> list[str]:
    out, buf, inside = [], [], False
    for line in text.splitlines():
        s = line.strip()
        if not inside and s.startswith("$$") and s.endswith("$$") and len(s) > 4:
            out.append(s[2:-2].strip())
        elif s == "$$":
            if inside:
                out.append("\n".join(buf).strip()); buf = []
            inside = not inside
        elif inside:
            buf.append(line)
    return out


def prepare(paths: list[Path]) -> int:
    """Convert every formula of the given chapters in one pandoc call; returns the number of formulas."""
    items: list[tuple[str, bool]] = []
    for p in paths:
        text = p.read_text(encoding="utf-8")
        items += [(f, True) for f in display_blocks(text)]
        body = re.sub(r"\$\$.*?\$\$", " ", text, flags=re.S)
        items += [(m.group(1), False) for line in body.splitlines() if not line.strip().startswith("|") or True
                  for m in INLINE.finditer(line)]
    items = list(dict.fromkeys(items))
    if not items:
        return 0
    import pypandoc
    md = "\n\n".join(f"MATHMARK{i}\n\n" + (f"$${f}$$" if disp else f"x ${f}$ x") for i, (f, disp) in enumerate(items))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "math.docx"
        pypandoc.convert_text(md, "docx", format="markdown+tex_math_dollars", outputfile=str(out))
        root = etree.fromstring(zipfile.ZipFile(out).read("word/document.xml"))
    paras = root.iter(f"{{{W}}}p")
    current = None
    for p in paras:
        txt = "".join(p.itertext())
        m = re.fullmatch(r"MATHMARK(\d+)", txt.strip())
        if m:
            current = int(m.group(1)); continue
        if current is not None:
            f, disp = items[current]
            el = p.find(f".//{{{M}}}oMathPara") if disp else None
            el = el if el is not None else p.find(f".//{{{M}}}oMath")
            if el is not None:
                _CACHE[(f, disp)] = el
            current = None
    return len(items)


def add_display(document, formula: str, label: str | None = None, width_cm: float = 16.1) -> bool:
    """Display equation; with a label it is numbered like a thesis: centred equation, '(74.3)' right-aligned."""
    el = _CACHE.get((formula, True))
    if el is None:
        return False
    para = document.add_paragraph(style="Normal")
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER if not label else WD_ALIGN_PARAGRAPH.LEFT
    if not label:
        para._p.append(copy.deepcopy(el))
        return True
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.shared import Cm
    stops = para.paragraph_format.tab_stops
    stops.add_tab_stop(Cm(width_cm/2), WD_TAB_ALIGNMENT.CENTER); stops.add_tab_stop(Cm(width_cm), WD_TAB_ALIGNMENT.RIGHT)
    para.add_run("\t")
    for m in el.findall(f"{{{M}}}oMath") or [el]:
        para._p.append(copy.deepcopy(m))
    para.add_run(f"\t({label})")
    return True


def append_inline(paragraph, formula: str) -> bool:
    el = _CACHE.get((formula, False))
    if el is None:
        return False
    paragraph._p.append(copy.deepcopy(el))
    return True
