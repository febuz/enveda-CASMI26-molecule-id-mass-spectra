"""Append reviewed evidence to the latest full monograph without rebuilding older prose."""
import argparse
import datetime as dt
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo
from docx import Document
from docx.text.paragraph import Paragraph
from docx.shared import Pt


def publish_appendix():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-docx', type=Path, required=True)
    ap.add_argument('--chapter', type=Path, required=True)
    ap.add_argument('--number', type=int, required=True)
    ap.add_argument('--edition', type=int, required=True)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    assert args.base_docx.resolve() != args.out.resolve() and not args.out.exists(), 'Preserve existing editions'
    builder_path = Path(__file__).resolve().parents[2]/'docs/monografie_20261119/build_monografie.py'
    sys.path.insert(0, str(builder_path.parent))
    spec = importlib.util.spec_from_file_location('frozen_paper_builder', builder_path)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    document = Document(args.base_docx)
    old_paragraphs = [p.text for p in document.paragraphs]
    title = builder.title_of(args.chapter)
    assert not any(p.text.startswith(f'{args.number}   ') for p in document.paragraphs), 'Chapter already present'
    contents = next(i for i,p in enumerate(document.paragraphs) if p.text == 'Inhoud')
    end = next(i for i,p in enumerate(document.paragraphs[contents+1:], contents+1) if p.text == 'Lijst van figuren')
    previous = [p for p in document.paragraphs[contents:end] if re.match(r'^\d+   ', p.text)]
    assert previous, 'Cannot safely locate static contents list'
    toc_xml = deepcopy(previous[-1]._p)
    previous[-1]._p.addnext(toc_xml)
    toc = Paragraph(toc_xml, previous[-1]._parent)
    toc.text = f'{args.number}   {title}'
    for run in toc.runs:
        run.font.size = Pt(10)
    anchor = next((p._p for p in document.paragraphs if p.text == 'Stellingen' and p.style.name == 'Heading 1'), None)
    body = document._element.body
    old_elements = set(body)
    builder.add_chapter(document, args.chapter, args.number)
    new_elements = [el for el in body if el not in old_elements]
    assert new_elements
    first_paragraph = next(el for el in new_elements if el.tag.endswith('}p'))
    Paragraph(first_paragraph, document._body).paragraph_format.page_break_before = True
    if anchor is not None:
        for element in new_elements:
            anchor.addprevious(element)
    cover = document.tables[0]
    assert cover.cell(0,0).text == 'Versie'
    cover.cell(0,1).text = f'Conceptmonografie v{args.edition} (BIO5 MetaCyc en dagelijkse bewijsvoering)'
    cover.cell(1,1).text = dt.datetime.now(ZoneInfo('Europe/Amsterdam')).date().isoformat()
    prior_words = int(re.sub(r'\D', '', cover.cell(2,1).text))
    added_words = builder.word_count([args.chapter])
    cover.cell(2,1).text = f'{prior_words+added_words:,} woorden in deze versie'.replace(',', '.')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    document.save(args.out)
    readback = Document(args.out)
    observed = iter(p.text for p in readback.paragraphs)
    for text in old_paragraphs:
        assert any(p == text for p in observed), 'An original paragraph was removed or reordered'
    assert sum(p.text == f'{args.number}   {title}' for p in readback.paragraphs) == 2
    receipt = {'base_docx':str(args.base_docx), 'base_sha256':hashlib.sha256(args.base_docx.read_bytes()).hexdigest(),
        'output_docx':str(args.out), 'output_sha256':hashlib.sha256(args.out.read_bytes()).hexdigest(),
        'chapter':str(args.chapter), 'chapter_sha256':hashlib.sha256(args.chapter.read_bytes()).hexdigest(),
        'old_paragraphs_preserved_in_order':len(old_paragraphs), 'new_chapter':args.number,
        'edition':args.edition, 'new_words':added_words, 'visual_review':'pending'}
    args.out.with_suffix('.evidence.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    publish_appendix()
