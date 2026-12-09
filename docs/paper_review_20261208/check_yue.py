"""Structural parity check of the Cantonese (yue) chapters against the English chapters.

Usage: python3 check_yue.py [NN ...]   (chapter prefixes; default: every yue/*.md)
Checks per chapter: section numbers, claim order, identical code fences, identical
https links in the same order, numeric parity (English number format) and [Rn] references.
"""
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LINK = re.compile(r'\[([^\[\]]+)\]\((https://[^\s)]+)\)')
FENCE = re.compile(r'(```[^\n]*\n[\s\S]*?\n```)')
MONTH = re.compile(r'(\d{1,2})\s*月')


def numbers(text, lang):
    if lang == 'yue':
        text = MONTH.sub('月', text)  # English writes month names, so month digits are dropped
    out = []
    for value in re.findall(r'\d+(?:[.,]\d+)*', text):
        if ',' in value:
            value = value.replace(',', '')
        out.append(value)
    return Counter(out)


def check(prefix):
    en = next((ROOT / 'en').glob(prefix + '_*.md'))
    yue_files = list((ROOT / 'yue').glob(prefix + '_*.md'))
    assert yue_files, (prefix, 'missing yue file')
    left, right = en.read_text(), yue_files[0].read_text()
    problems = []
    if re.findall(r'^## (\d+\.\d+)', left, re.M) != re.findall(r'^## (\d+\.\d+)', right, re.M):
        problems.append('section numbers differ')
    if not right.startswith('# '):
        problems.append('first line must be the chapter title (# ...)')
    if re.findall(r'Claim (C\d+)', left) != re.findall(r'論點 (C\d+)', right):
        problems.append('claims: write each "Claim Cxx" as "論點 Cxx", same order')
    if FENCE.findall(left) != FENCE.findall(right):
        problems.append('code fence must be byte-identical to English')
    if [u for _, u in LINK.findall(left)] != [u for _, u in LINK.findall(right)]:
        problems.append('links: same https URLs in the same order, as [label](url)')
    a, b = numbers(left, 'en'), numbers(right, 'yue')
    if a != b:
        problems.append(f'numeric parity: missing in yue {dict(a - b)}, extra in yue {dict(b - a)}')
    if Counter(re.findall(r'\[R\d+\]', left)) != Counter(re.findall(r'\[R\d+\]', right)):
        problems.append('[Rn] references differ')
    en_tables = [l.count('|') for l in left.splitlines() if l.startswith('|')]
    yue_tables = [l.count('|') for l in right.splitlines() if l.startswith('|')]
    if en_tables != yue_tables:
        problems.append('table rows or columns differ')
    return en.name, yue_files[0].name, problems


if __name__ == '__main__':
    prefixes = sys.argv[1:] or sorted(p.name[:2] for p in (ROOT / 'yue').glob('*.md'))
    failed = False
    for prefix in prefixes:
        en_name, yue_name, problems = check(prefix)
        print(('PASS ' if not problems else 'FAIL ') + yue_name)
        for problem in problems:
            print('   - ' + problem)
        failed |= bool(problems)
    sys.exit(1 if failed else 0)
