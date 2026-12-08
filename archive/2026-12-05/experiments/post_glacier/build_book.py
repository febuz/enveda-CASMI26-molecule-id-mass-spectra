"""Append chapter 132 to the preserved complete v73 book without rebuilding older chapters."""
import hashlib
import json
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
MONOGRAPH = HERE.parents[1]/'docs/monografie_20261119'
sys.path.insert(0,str(MONOGRAPH))
from build_monografie import add_chapter

base = Path('/Users/develuse/Kaggle/CASMI/CASMI2026/docs/monografie_20261119/Molecuulidentificatie_CASMI2026_Conceptmonografie_2026-12-01_v73.docx')
chapter = MONOGRAPH/'hoofdstukken/132_vijf_eigen_modellen_na_glacier.md'
out = MONOGRAPH/'Molecuulidentificatie_CASMI2026_Conceptmonografie_2026-12-01_v74.docx'
document = Document(base)
# Reconcile specifically identified stale summary facts from the inherited v73.
front_replacements = {}
for prefix, source in [
    ('Completed submissions improved', '02_summary.md'),
    ('De openbare MRR@25 steeg', '03_samenvatting.md'),
    ('Enkele opeenvolgende stappen', '03_samenvatting.md'),
]:
    replacement = next(block.strip() for block in (MONOGRAPH/'voorwerk'/source).read_text().split('\n\n') if block.strip().startswith(prefix))
    matches = [p for p in document.paragraphs if p.text.startswith(prefix)]
    assert len(matches)==1, (prefix,len(matches))
    paragraph = matches[0]
    front_replacements[paragraph.text] = replacement
    paragraph.text = replacement
body = document._element.body
anchor = next(p._p for p in document.paragraphs if p.text.strip()=='Stellingen')
old_nodes = set(body)
add_chapter(document,chapter,132)
new_nodes = [node for node in body if node not in old_nodes and node.tag!=qn('w:sectPr')]
for node in new_nodes:
    anchor.addprevious(node)
heading = next(p for p in document.paragraphs if p.text.startswith('132   Vijf'))
heading.paragraph_format.page_break_before = True
# Extend the existing manually maintained table of contents.
contents_end = next(p for p in document.paragraphs if p.text=='Lijst van figuren')
contents_end.insert_paragraph_before('132   Vijf eigen modelvarianten na GLACIER', style='Normal')
# Preserve existing front matter and add a precise edition note.
paragraph = document.paragraphs[10]
paragraph.add_run('Editie v74 · 1 december 2026\nVijf eigen post-GLACIER-prototypes, hoofdstuk 132')
# Synchronize the inherited cover table with this edition.
import re
for table in document.tables:
    for row in table.rows:
        if len(row.cells)<2:
            continue
        label=row.cells[0].text.strip()
        if label=='Versie':
            row.cells[1].text='Conceptmonografie v74 (vijf eigen modellen na GLACIER)'
        elif label=='Datum':
            row.cells[1].text='2026-12-01'
        elif label=='Omvang':
            count=sum(len(re.findall(r"\b[\wÀ-ÿ'-]+\b",p.text)) for p in document.paragraphs)
            row.cells[1].text=f'{count:,}'.replace(',', '.')+' woorden in de hoofdtekst'
document.core_properties.version = '74'
document.core_properties.comments = 'v73 preserved except three corrected summary paragraphs; chapter132 added. Prototype implementation, no claimed official score gain.'
settings = document.settings.element
field = OxmlElement('w:updateFields')
field.set(qn('w:val'),'true')
settings.append(field)
document.save(out)
# Verify old body paragraphs remain in sequence, excluding the explicit edition note.
old = [front_replacements.get(p.text,p.text) for i,p in enumerate(Document(base).paragraphs) if i!=10]
new = [p.text for p in Document(out).paragraphs]
position=0
for text in old:
    while position<len(new) and new[position]!=text:
        position+=1
    assert position<len(new), text[:80]
    position+=1
proof={'base':base.name,'base_sha256':hashlib.sha256(base.read_bytes()).hexdigest(),
       'chapter_sha256':hashlib.sha256(chapter.read_bytes()).hexdigest(),
       'output':out.name,'output_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
       'original_paragraphs_preserved_except_recorded_summary_corrections':True,
       'summary_corrections':[{'old':old,'new':new} for old,new in front_replacements.items()],
       'added_chapter':132,
       'claims':'implemented small prototypes; remote validation reported separately'}
out.with_suffix('.evidence.json').write_text(json.dumps(proof,indent=2))
print(out)
