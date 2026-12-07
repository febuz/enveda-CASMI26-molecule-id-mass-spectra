#!/usr/bin/env python3
"""Paper integrity linter (Claude, 02-12; issues #27/#15). Reports, never rewrites.

Checks the monograph chapters against one source of truth:
  1. registry   metadata/definitions.json is self-consistent: weights sum to 1, scopes known, chapters/headings exist,
                every code anchor resolves at HEAD (file + exact pattern) and its blob sha is recorded (staleness).
  2b. version_rule  from 02-12 18:45Z: V(N+1) only after a scored VN-series submission >= 0.N; names never reused.
  2. scores     every "V.. scoorde/LB .. 0,xxx" claim matches the authenticated Kaggle readback (metadata/official_scores.json).
  3. constants  W_COMP / R_F / R_c2 / E5 numbers written in chapters match the registry (historical sets are allowed if registered).
  4. refs       every "AUDIT <sha>" / "commit <sha>" resolves to a commit in git.
Historical forecasts are never flagged as wrong just for differing from a later score; only claims phrased as a result are.

Usage: python3 paper_lint.py [--refresh-scores] [--strict]
Output: metadata/lint_report.json (+ a short summary on stdout). --strict exits 1 on errors."""
from __future__ import annotations
import argparse, json, re, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

PAPER = Path(__file__).resolve().parent; ROOT = PAPER.parents[1]; CH = PAPER/'hoofdstukken'; META = PAPER/'metadata'
COMP = 'enveda-casmi26-molecule-id-mass-spectra'
NUM = r'0[.,]\d{2,4}'


def git(*a):
    return subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True)


def fnum(s):
    return float(s.replace(',', '.'))


def chapters():
    return sorted(p for p in CH.glob('*.md'))


def chapter_file(num):
    hits = [p for p in chapters() if p.name.split('_')[0] == num]
    return hits[0] if hits else None


# ---------------------------------------------------------------- 1 registry
def check_registry(reg, out):
    nums = [c.name.split('_')[0] for c in chapters()]
    for n in sorted({x for x in nums if nums.count(x) > 1}):
        out.append(('warn', 'registry', 'CHAPTER_NUMBERS', f'chapter number {n} is used by {nums.count(n)} files; reference them with an explicit file'))
    for d in reg['definitions']:
        did = d['id']
        if d.get('scope') not in reg['scopes']:
            out.append(('error', 'registry', did, f"unknown scope {d.get('scope')!r}"))
        if not d.get('unit'):
            out.append(('error', 'registry', did, 'unit missing (mandatory)'))
        for c in d.get('constraints', []):
            if c == 'sum == 1' or c.endswith('== 1'):
                keys = [k.strip() for k in c.split('==')[0].split('+')] if '+' in c else [k for k in d['params'] if k.startswith('class')]
                tot = sum(d['params'][k] for k in keys)
                if abs(tot - 1) > 1e-9:
                    out.append(('error', 'registry', did, f'constraint {c!r} violated: sum = {tot}'))
        for ref in d.get('defined_in', []):
            # an explicit 'file' disambiguates duplicate chapter numbers (two chapters 128 and 120 exist; Claude 05-12)
            p = (CH/ref['file']) if ref.get('file') and (CH/ref['file']).is_file() else chapter_file(ref['chapter'])
            if p is None:
                out.append(('error', 'registry', did, f"chapter {ref['chapter']} not found"))
            elif ref.get('heading') and not re.search(r'^#+\s+' + re.escape(ref['heading']) + r'\s*$', p.read_text(), re.M):
                out.append(('error', 'registry', did, f"heading {ref['heading']!r} not in {p.name}"))
        for c in d.get('code', []):
            f = ROOT/c['file']
            if not f.exists():
                out.append(('error', 'code_anchor', did, f"{c['file']} missing")); continue
            lines = f.read_text().splitlines()
            ln = next((i + 1 for i, l in enumerate(lines) if c['pattern'] in l), None)
            if ln is None:
                out.append(('error', 'code_anchor', did, f"pattern not found in {c['file']}: {c['pattern'][:60]}")); continue
            blob = git('rev-parse', f"HEAD:{c['file']}").stdout.strip() or None
            c['resolved'] = {'line': ln, 'blob_sha': blob, 'committed': blob is not None}
            if blob is None:
                out.append(('warn', 'code_anchor', did, f"{c['file']} not committed at HEAD"))


# ---------------------------------------------------------------- 2 scores
def refresh_scores():
    import os
    tok = Path.home()/'.kaggle/access_token'
    if tok.exists() and not os.environ.get('KAGGLE_API_TOKEN'):
        os.environ['KAGGLE_API_TOKEN'] = tok.read_text().strip()
    from kaggle.api.kaggle_api_extended import KaggleApi
    a = KaggleApi(); a.authenticate(); rows = []; page = None
    subs = a.competition_submissions(COMP, page_size=200) if 'page_size' in a.competition_submissions.__code__.co_varnames else a.competition_submissions(COMP)
    for s in subs:
        desc = (s.description or '').strip(); label = desc.split(':')[0].split()[0] if desc else ''
        rows.append({'ref': str(s.ref), 'date': str(s.date), 'status': str(s.status).split('.')[-1], 'public_score': s.public_score, 'label': label,
                     'version': label.split('-')[0] if label else None})
    snap = {'source': 'Authenticated Kaggle competition submissions API readback', 'observed_utc': datetime.now(timezone.utc).isoformat(), 'submissions': rows}
    (META/'official_scores.json').write_text(json.dumps(snap, indent=1) + '\n'); return snap


def official_map():
    p = META/'official_scores.json'
    if not p.exists():
        return {}
    m = {}
    for r in json.loads(p.read_text())['submissions']:
        if r['status'] == 'COMPLETE' and r['public_score'] not in (None, '') and r['version']:
            m.setdefault(r['version'], set()).add(round(float(r['public_score']), 3))
    return m


VTOK = r'(?<![+/\w])(V\d{1,2}[a-z]?)\b(?:\s+v\d+)?'
NOV = r'(?:(?!\bV\d{1,2}[a-z]?\b)[^.;\n|])'   # any char except a sentence/table break, and no other version token in between
VALUE = r'(?<![+\-−±\d.,])(0[.,][1-9]\d{1,3})(?![\d]|\s*(?:[+×·*]|hoger|lager|boven|onder|punt|tegen|ten opzichte|higher|lower|above|below))'   # LB scores lie in [0.1, 1); smaller numbers are deltas
SCORE_RES = [re.compile(r'\b' + VTOK + NOV + r'{0,40}?\b(?:scoorde|scoort|scoorden|scored|haalde|kwam uit op|eindigde op)\b[^\d.;\n|]{0,25}?' + VALUE),
             re.compile(r'\b' + VTOK + r'\s*(?:=|\(|:)\s*(?:LB\s*|public\s*)?\**' + VALUE + r'\**\s*\)?')]
LB_COL = re.compile(r'klassement|\bLB\b|publiek|public|officieel|official|score', re.I)
NOT_LB_COL = re.compile(r'Δ|delta|voorspel|verwacht|venster|window|DEV|offline|pool|prior|R_F|R_c2|punt|tegen|vs', re.I)


def check_scores(off, out):
    n = 0
    for p in chapters():
        lines = p.read_text().splitlines(); col = None
        for i, line in enumerate(lines, 1):
            for rx in SCORE_RES:
                for m in rx.finditer(line):
                    v, val = m.group(1), round(fnum(m.group(2)), 3); n += 1
                    if v in off and val not in off[v]:
                        out.append(('error', 'score', f'{p.name}:{i}', f'{v} written as {val}, official {sorted(off[v])}: …{line[max(0, m.start()-20):m.end()+20]}…'))
            # markdown tables: find the leaderboard column from the header row, then check rows that start with a version token
            if line.startswith('|') and i < len(lines) and re.match(r'^\|\s*:?-{3,}', lines[i] if i < len(lines) else ''):
                hdr = [c.strip() for c in line.strip('|').split('|')]
                cands = [j for j, h in enumerate(hdr) if LB_COL.search(h) and not NOT_LB_COL.search(h)]
                col = cands[0] if len(cands) == 1 else None
            elif not line.startswith('|'):
                col = None
            elif col is not None:
                cells = [c.strip() for c in line.strip('|').split('|')]
                mv = re.match(r'^\**' + VTOK, cells[0]) if cells else None
                if mv and col < len(cells):
                    mval = re.search(VALUE, cells[col].replace('*', ''))
                    if mval:
                        v, val = mv.group(1), round(fnum(mval.group(1)), 3); n += 1
                        if v in off and val not in off[v]:
                            out.append(('error', 'score', f'{p.name}:{i}', f'{v} table value {val} in column {hdr[col]!r}, official {sorted(off[v])}'))
    return n


# ---------------------------------------------------------------- 3 constants
def check_constants(reg, out):
    D = {d['id']: d for d in reg['definitions']}
    allowed_sets = [tuple(round(D[k]['params'][c], 2) for c in ('class1', 'class2', 'class3')) for k in ('W_COMP', 'W_C2', 'W_MIX_V1')]
    kF = D['R_F']['params']['kappa_F']; tau = D['R_C2']['params']['tau']
    e5 = tuple(D['E5']['params'][k] for k in ('PROD', 'E_bal', 'E_spec', 'R4_bal', 'R4_spec'))
    rf_re = re.compile(r'R_F[^.\n]{0,80}?(\d[.,]\d+)\s*[·x×*]\s*Δ')
    rc_re = re.compile(r'R_c2[^\n]{0,120}?[≥>]=?\s*(' + NUM + r')')
    five = re.compile(r'(' + NUM + r')\s*/\s*(' + NUM + r')\s*/\s*(' + NUM + r')\s*/\s*(' + NUM + r')\s*/\s*(' + NUM + r')')
    for p in chapters():
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if 'W_COMP' in line or 'W_{COMP}' in line or 'W_C2' in line:
                nums = [round(fnum(x), 2) for x in re.findall(NUM, line)]
                for j in range(len(nums) - 2):
                    t = tuple(nums[j:j+3])
                    if abs(sum(t) - 1) < 1e-6 and t not in allowed_sets:
                        out.append(('error', 'constant', f'{p.name}:{i}', f'class weights {t} sum to 1 but match no registered set (W_COMP/W_C2/W_MIX_V1)'))
            for m in rf_re.finditer(line):
                k = fnum(m.group(1))
                if abs(k - kF) > 1e-9:
                    out.append(('warn', 'constant', f'{p.name}:{i}', f'R_F written with coefficient {k}; registry kappa_F = {kF} (KAPPA_BIO is a separate quantity)'))
            for m in rc_re.finditer(line):
                if abs(fnum(m.group(1)) - tau) > 1e-9 and fnum(m.group(1)) < 0.01:
                    out.append(('warn', 'constant', f'{p.name}:{i}', f'R_c2 threshold {m.group(1)}; registry tau = {tau}'))
            if 'E5' in line:
                for m in five.finditer(line):
                    w = tuple(fnum(x) for x in m.groups())
                    if abs(sum(w) - 1) < 1e-6 and w != e5:
                        out.append(('info', 'constant', f'{p.name}:{i}', f'E5 weight set {w} differs from production {e5} (a re-fit variant? name it)'))


# ---------------------------------------------------------------- 4 refs
REF_RE = re.compile(r'\b(?:AUDIT|commit|Commit|correctie|vastgelegd in)\s+((?:[0-9a-f]{7,40}(?:\s*(?:,|en|\()\s*)?)+)')
SHA_RE = re.compile(r'\b[0-9a-f]{7,40}\b')


def check_refs(out):
    seen = {}; n = 0
    for p in chapters():
        for i, line in enumerate(p.read_text().splitlines(), 1):
            for m in REF_RE.finditer(line):
                for sha in SHA_RE.findall(m.group(1)):
                    if not re.search(r'[a-f]', sha):
                        continue   # a pure number, not a sha
                    n += 1
                    if sha not in seen:
                        seen[sha] = git('cat-file', '-e', f'{sha}^{{commit}}').returncode == 0
                    if not seen[sha]:
                        out.append(('error', 'ref', f'{p.name}:{i}', f'commit {sha} not found in git'))
    return n


POLICY = PAPER.parents[1]/'experiments/registry/model_version_policy.json'   # single source of the version rule (Codex, PR #40)
_pol = json.loads(POLICY.read_text()) if POLICY.exists() else {}
VERSION_RULE_FROM = (_pol.get('effective_utc') or '2026-12-02T18:45:00Z').replace('T', ' ')[:16]   # owner rule 02-12: V(N+1) only after a scored VN-series submission >= 0.N
VERSION_RULE_BASE = int((_pol.get('current_family_at_adoption') or 'V39').lstrip('V'))


def check_version_rule(out):
    """Owner rule 02-12: no higher version number before the previous number has reached its score; within a number, letters only go up."""
    p = META/'official_scores.json'
    if not p.exists():
        return
    subs = sorted(json.loads(p.read_text()).get('submissions', []), key=lambda r: r.get('date') or '')
    seen = set()
    for i, r in enumerate(subs):
        m = re.match(r'^V(\d+)([a-z]*)', r.get('version') or r.get('label') or '')   # two-letter suffixes (V39aa, V39ab) are distinct names
        if not m or (r.get('date') or '') < VERSION_RULE_FROM:
            continue
        n, letter, name = int(m.group(1)), m.group(2), m.group(0)
        if name in seen:
            out.append(('error', 'version_rule', name, f'version name {name} reused (ref {r.get("ref")})'))
        seen.add(name)
        if n > VERSION_RULE_BASE:
            prev = [q for q in subs[:i] if re.match(rf'^V{n-1}[a-z]?(?![0-9])', q.get('version') or '') and q.get('public_score') not in (None, '', 'None')
                    and float(q['public_score']) >= (n - 1) / 100]
            if not prev:
                out.append(('error', 'version_rule', name, f'V{n} used (ref {r.get("ref")}) before any scored V{n-1}x reached {(n-1)/100:.2f}; owner rule 02-12: use the next V{n-1} letter'))


INDEX_SUBS = set('ijklmnbcx') | {'(l)'}


def sym_base(tex):
    """Normalise a symbol for clash detection: bold stays distinct, index-like sub/superscripts and arguments are dropped."""
    t = tex.replace(' ', '').replace('\\,', '')
    bold = t.startswith(('\\mathbf', '\\boldsymbol'))
    t = re.sub(r'\\(?:mathbf|boldsymbol|mathrm|operatorname)\{([^{}]*)\}', r'\1', t)
    t = re.sub(r'\(.*\)$', '', t)                                   # function arguments
    def sub(m):
        x = m.group(2).strip('{}')
        return '' if x in INDEX_SUBS else f'{m.group(1)}{x}'
    t = re.sub(r'([_^])(\{[^{}]*\}|\\?[A-Za-z0-9*]+|\([a-z]\))', sub, t)
    return ('bf:' if bold else '') + t


def split_symbols(cell):
    out = []
    for seg in re.findall(r'\$([^$]+)\$', cell):
        depth, cur = 0, ''
        for ch in seg:
            depth += ch in '({'; depth -= ch in ')}'
            if ch == ',' and depth == 0:
                out.append(cur.strip()); cur = ''
            else:
                cur += ch
        out.append(cur.strip())
    return [x for x in out if x]


def check_symbols(reg, out):
    """Front-matter symbol list vs registry symbols: one symbol, one meaning. A registry symbol whose base is already in the
    hand-written list must name that symbol in 'zie' (same meaning, stated explicitly); otherwise it is a clash."""
    f = PAPER/'voorwerk/05_symbolen.md'
    if not f.exists():
        return
    manual = f.read_text().split('<!-- SYMBOLS:START')[0]
    front = {}
    for row in manual.splitlines():
        cells = [c.strip() for c in row.strip().strip('|').split('|')]
        if len(cells) >= 2 and '$' in cells[0]:
            for s in split_symbols(cells[0]):
                front[s] = (sym_base(s), cells[1])
    bases = {}
    for s, (b, m) in front.items():
        bases.setdefault(b, []).append((s, m))
    for b, lst in bases.items():
        if len(lst) > 1 and len({m for _, m in lst}) > 1:
            out.append(('error', 'symbols', 'voorwerk/05_symbolen.md', f'symbol base {b} has {len(lst)} meanings: ' + '; '.join(f'{s} = {m}' for s, m in lst)))
    seen = {}
    for d in reg['definitions']:
        for y in d.get('symbols', []):
            b = sym_base(y['tex'])
            if y.get('zie'):
                if y['zie'] not in front:
                    out.append(('error', 'symbols', d['id'], f"zie {y['zie']!r} is not in the symbol list"))
                continue
            if b in bases:
                out.append(('error', 'symbols', d['id'], f"{y['tex']} ({y['betekenis']}) clashes with the symbol list: " + '; '.join(f'{s} = {m}' for s, m in bases[b])))
            if b in seen and seen[b][1] != y['betekenis']:
                out.append(('warn', 'symbols', d['id'], f"{y['tex']} also defined in {seen[b][0]} as {seen[b][1]!r}"))
            seen.setdefault(b, (d['id'], y['betekenis']))


def check_chapter_refs(out):
    """Every 'hoofdstuk N' must point at an existing chapter file."""
    nums = {int(m.group(1)) for p in chapters() for m in [re.match(r'(\d+)', p.name)] if m}
    n = 0
    for p in chapters():
        for k, line in enumerate(p.read_text().splitlines(), 1):
            for m in re.finditer(r'[Hh]oofdstuk(?:ken)?\s+(\d{1,3}(?:\s*(?:,|en|t/m|–|-)\s*\d{1,3})*)\b', line):
                for x in re.findall(r'\d{1,3}', m.group(1)):
                    n += 1
                    if int(x) not in nums:
                        out.append(('error', 'chapter_refs', f'{p.name[:40]}:{k}', f'hoofdstuk {x} does not exist in hoofdstukken/'))
    return n


def check_deltas(off, out):
    """'+0,004 tegen/boven V26e' must equal LB(subject) - LB(V26e) for some officially scored version named earlier on the same line."""
    V = r'V\d+[a-z]?'
    pat = re.compile(rf'([+−-])\s?(0,0\d{{1,3}})\s*(?:punt(?:en)?\s*)?(?:boven|tegen|t\.o\.v\.|ten opzichte van|vs\.?|onder)\s+({V})\b')
    n = 0
    for p in chapters():
        for k, line in enumerate(p.read_text().splitlines(), 1):
            for m in pat.finditer(line):
                ref = m.group(3)
                subj = [x for x in re.findall(rf'\b({V})\b', line[:m.start()]) if x in off and x != ref]
                if ref not in off or not subj:
                    continue
                d = float(m.group(2).replace(',', '.')) * (-1 if m.group(1) in '−-' or 'onder' in m.group(0) else 1)
                n += 1
                if not any(abs(a - b - d) < 0.0006 for x in subj for a in off[x] for b in off[ref]):
                    out.append(('error', 'deltas', f'{p.name[:40]}:{k}', f'{m.group(0)}: no official pair among {subj[-3:]} vs {ref} gives {d:+.3f}'))
    return n

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--refresh-scores', action='store_true'); ap.add_argument('--strict', action='store_true'); a = ap.parse_args()
    reg = json.loads((META/'definitions.json').read_text()); out = []
    if a.refresh_scores:
        refresh_scores()
    check_registry(reg, out)
    off = official_map(); n_scores = check_scores(off, out); n_deltas = check_deltas(off, out)
    check_constants(reg, out); n_refs = check_refs(out)
    check_version_rule(out); check_symbols(reg, out); n_chrefs = check_chapter_refs(out)
    vf = META/'version_facts.json'   # second score source (version_sync.py -> ch.47 + figure 1): must not drift from the readback
    if vf.exists() and off:
        for r in json.loads(vf.read_text()).get('versions', []):
            v, sc = r.get('version'), r.get('public_mrr25')
            if v in off and sc is not None and round(float(sc), 3) not in off[v]:
                out.append(('warn', 'score_source', 'version_facts.json', f'{v}: version_facts {sc} vs official readback {sorted(off[v])}'))
    git_head = git('rev-parse', 'HEAD').stdout.strip()
    rep = {'what': 'paper_lint report (report only; nothing rewritten)', 'utc': datetime.now(timezone.utc).isoformat(), 'git_head': git_head,
           'chapters': len(chapters()), 'definitions': len(reg['definitions']), 'score_claims_checked': n_scores, 'delta_claims_checked': n_deltas, 'official_versions': len(off),
           'commit_refs_checked': n_refs, 'chapter_refs_checked': n_chrefs,
           'counts': {lvl: sum(1 for f in out if f[0] == lvl) for lvl in ('error', 'warn', 'info')},
           'findings': [{'level': l, 'check': c, 'where': w, 'msg': m} for l, c, w, m in out],
           'anchors': {d['id']: [c.get('resolved') | {'file': c['file']} if c.get('resolved') else {'file': c['file'], 'unresolved': True} for c in d.get('code', [])] for d in reg['definitions']}}
    (META/'lint_report.json').write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: rep[k] for k in ('chapters', 'definitions', 'score_claims_checked', 'official_versions', 'commit_refs_checked', 'counts')}))
    for f in rep['findings']:
        if f['level'] != 'info':
            print(f"{f['level']:5} {f['check']:11} {f['where']:45} {f['msg'][:170]}")
    sys.exit(1 if a.strict and rep['counts']['error'] else 0)


if __name__ == '__main__':
    main()
