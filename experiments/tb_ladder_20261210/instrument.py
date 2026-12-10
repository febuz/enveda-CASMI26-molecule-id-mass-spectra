"""Instrumentation pass for TB-ladder notebooks (Claude lane2, 10-12-2026; PREREG_TB_LADDER.md amendment A1.2).

Owner, 10-12: time every cell (Kaggle's 9 h GPU limit), split the logic over many cells so that each part's cost is
visible, and explain at every cell what it is for and whether it is data preparation or ranker methodology.

The pass is non-computational:
* The cell timer (first code cell) and the timing summary (after the audit writer) are the only added executable code.
  Both catch their own errors. The timer does not touch NB_T0 or any stage budget.
* Encoded upstream cells (b85+lzma payload with a sha assert) are split into line-range parts. The payload and its sha
  assert stay byte-identical, every part is compiled with the cell's filename and the body's own future flags, and the
  line numbers are kept (tracebacks point at the same lines as before).
* The K9 driver cell (plain source) is split at five anchor statements.
* Guard contract (submit_own.py trackb_profile, trackb_cells_manifest_bound): unsplit cells stay byte-identical (upstream
  cells keep their sha and stay in external_code_cells; own tb-* cells stay in trackb_cells). The timer finds their label in
  a build table keyed on the cell's sha256. Only the split parts (derived from one upstream cell, listed in
  external_code_cells with a 'derived' note, as the reviewed K9 precedent) and the added own cells carry a first-line
  label '# CELL <tag> | <title> | <category>'. Before every original code cell there is a markdown cell with its purpose,
  input -> output, category and time knobs.
* The audit cell's registry literal is embedded compressed: the same dict in the same key order, sha-checked. This keeps
  the notebook under Kaggle's push limit (10-12: 1,040,000 bytes accepted, 1,049,000 rejected).

equivalence() proves the claim. Per split cell, the parts join to the original body. The executed code sequence minus
the inserted cells equals the original sequence. The registry dict is identical, including key order.
"""
import ast, base64, hashlib, json, lzma, re

VERSION = 'tb-instrument-2'
LIMIT_BYTES = 1_040_000   # largest size proven accepted by kaggle kernels push (json.dumps as the CLI sends it)
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
WRAP = re.compile(
    r"\A(# Upstream V66AG code cell (\d+)(?: \([^)\n]*\))?, stored losslessly to fit the source-size limit\.)\n"
    r"import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
    r"_v66ag_body = _v66ag_lz\.decompress\(_v66ag_b64\.b85decode\('([^']*)'\)\)\n"
    r"assert _v66ag_hash\.sha256\(_v66ag_body\)\.hexdigest\(\) == '([0-9a-f]{64})'\n"
    r"exec\(compile\(_v66ag_body, '(v66ag_source_cell_\d+)', 'exec'\), globals\(\)\)\n?\Z")
LABEL = re.compile(r'\A# CELL [^\n]*\n')
NO_SPLIT_TOKENS = ('inspect', 'getsource', 'linecache', '__file__', 'co_filename', '_v66ag_body', '_getframe', '_tl_', '_TT')
NO_SPLIT_IDS = {'c802e720'}   # pinned sources (one definition statement per module); the output-payload cell is plain
COMPOUND = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.AsyncFor, ast.AsyncWith) + ((ast.TryStar,) if hasattr(ast, 'TryStar') else ())
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
K9_ANCHORS = [   # (statement source prefix, statement that must follow it or None, part title, category)
    ('PIPELINE_DONE = run_public_pipeline()', None, 'public 6-stage pipeline: candidates, features, library, base ranking', 'data preparation + ranker methodology'),
    ('BUNDLE = PUB_BUNDLE', 'PUB_OK = score_final_lists()', 'public neural scorer on the final lists', 'ranker methodology (scoring)'),
    ('def _z_norm(', None, 'own scorer arm(s) on the final lists + stage-2 fusion', 'ranker methodology (scoring + fusion)'),
    ('BUNDLE = OURS_BUNDLE', 'OUTSIDERS_OK = score_outside_candidates(', 'outside candidates: scoring + fusion', 'ranker methodology (scoring + fusion)'),
    ('CONSENSUS_OK, REPORT, MOVES = build_consensus()', None, 'consensus, variant choice, submission.csv', 'ranker methodology (fusion + output)'),
]

TIMER = r'''# CELL T | Cell timer | infrastructure (measurement only)
# ===== Cell timer (Claude lane2, 10-12-2026; owner: time every cell and stay inside Kaggle's 9 h GPU limit) =====
# Registers IPython pre/post_run_cell hooks. After every cell it prints one line: the cell label (the cell's first line if
# it is '# CELL ...'; otherwise looked up by the cell's sha256 in the build table _TT['table']; upstream cells stay
# byte-identical and so carry no label line),
# wall seconds, CPU seconds of this process and of finished child processes (the pipeline stages run as subprocesses),
# and the cumulative wall time against 9 h. Rows go to /kaggle/working/cell_timing.json. It changes no data, no ranking,
# not NB_T0 and no stage budget; every error is caught. Commit runs score the 12 visible molecules; the hidden rerun scores
# about 400, so per-molecule stages take longer there (the stages' own time budgets still apply).
# _tl_split runs an encoded upstream cell in line-range parts: same payload, same sha, same filename and future flags.
import hashlib as _tt_hash, json as _tt_json, re as _tt_re, resource as _tt_res, sys as _tt_sys, time as _tt_time
_TT = {'t0': _tt_time.time(), 'budget_h': 9.0, 'rows': [], 'cur': None, 'pos': 0, 'path': '/kaggle/working/cell_timing.json',
       'table': __TT_TABLE__}   # [sha256(cell source, trailing whitespace stripped)[:16], label] in notebook order
def _tt_cpu():
    a, b = _tt_res.getrusage(_tt_res.RUSAGE_SELF), _tt_res.getrusage(_tt_res.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime, b.ru_utime + b.ru_stime
def _tt_pre(info=None, *_):
    try:
        raw = getattr(info, 'raw_cell', '') or ''; m = _tt_re.match(r'# CELL ([^\n]*)', raw)
        if m:
            label = m.group(1).strip()
        else:
            h = _tt_hash.sha256(raw.rstrip().encode()).hexdigest()[:16]; tab = _TT['table']
            k = next((k for k in range(_TT['pos'], len(tab)) if tab[k][0] == h), None)
            if k is not None:
                _TT['pos'] = k + 1
            else:   # a re-run out of order (interactive session) still finds its label
                k = next((k for k in range(len(tab)) if tab[k][0] == h), None)
            label = tab[k][1] if k is not None else 'cell not in the build table: ' + (raw.strip().split('\n')[0][:70] or '(empty)')
        _TT['cur'] = (label, _tt_time.time(), _tt_cpu())
    except Exception:
        _TT['cur'] = None
def _tt_post(result=None, *_):
    try:
        cur, _TT['cur'] = _TT['cur'], None
        if not cur:
            return
        label, t, (cs, cc) = cur; now = _tt_time.time(); s, c = _tt_cpu()
        err = getattr(result, 'error_in_exec', None) or getattr(result, 'error_before_exec', None)
        row = {'n': len(_TT['rows']) + 1, 'cell': label, 'wall_s': round(now - t, 2), 'cpu_s': round(s - cs, 2),
               'child_cpu_s': round(c - cc, 2), 'elapsed_h': round((now - _TT['t0']) / 3600, 4), 'ok': err is None}
        tm = _tt_sys.modules.get('torch')
        if tm is not None and tm.cuda.is_available() and tm.cuda.is_initialized():
            row['gpu_peak_gb'] = round(tm.cuda.max_memory_allocated() / 1e9, 2); tm.cuda.reset_peak_memory_stats()
        _TT['rows'].append(row)
        print(f"[time] {label}: {row['wall_s']:.1f} s (cpu {row['cpu_s']:.0f} s, subprocesses {row['child_cpu_s']:.0f} s)"
              f" | total {row['elapsed_h']:.2f} h of {_TT['budget_h']:.0f} h", flush=True)
        with open(_TT['path'], 'w') as f:
            _tt_json.dump({'budget_h': _TT['budget_h'], 'rows': _TT['rows']}, f)
    except Exception as e:
        print('cell timer:', type(e).__name__, e, flush=True)
def _tl_split(body, ranges, filename):
    import __future__ as _tl_f
    text = body.decode() if isinstance(body, bytes) else body; lines = text.split('\n')
    assert ranges[0][0] == 1 and ranges[-1][1] == len(lines) and all(b + 1 == a for (_, b), (a, _) in zip(ranges, ranges[1:])), 'TB-ladder: parts must cover the body'
    parts = ['\n'.join(lines[a - 1:b]) for a, b in ranges]; assert '\n'.join(parts) == text, 'TB-ladder: parts must join to the body'
    fut = compile(text, filename, 'exec').co_flags & sum(getattr(_tl_f, n).compiler_flag for n in _tl_f.all_feature_names)
    return [compile('\n' * (a - 1) + p, filename, 'exec', fut) for (a, _), p in zip(ranges, parts)]
try:
    _tt_ip = get_ipython()
    _tt_ip.events.register('pre_run_cell', _tt_pre); _tt_ip.events.register('post_run_cell', _tt_post)
    print('Cell timer on: one [time] line per cell, rows in', _TT['path'], flush=True)
except Exception as _tt_e:
    print('Cell timer off:', type(_tt_e).__name__, _tt_e, flush=True)
'''

SUMMARY = r'''# CELL S | Timing summary | infrastructure (measurement only)
# Where the time went: the slowest cells with their share of the total, the headroom to Kaggle's 9 h limit, and the
# pipeline's own stage times (STAGES, written by run_stage for every subprocess stage). Commit run: 12 visible molecules.
try:
    _ts_rows = sorted(_TT['rows'], key=lambda r: -r['wall_s']); _ts_tot = sum(r['wall_s'] for r in _TT['rows'])
    print(f"TIMING SUMMARY: {len(_TT['rows'])} cells, {_ts_tot / 3600:.2f} h wall = {100 * _ts_tot / 3600 / _TT['budget_h']:.1f}% of"
          f" {_TT['budget_h']:.0f} h, headroom {_TT['budget_h'] - _ts_tot / 3600:.2f} h", flush=True)
    for r in _ts_rows[:15]:
        print(f"  {r['wall_s']:9.1f} s {100 * r['wall_s'] / max(_ts_tot, 1e-9):5.1f}%  {r['cell']}", flush=True)
    for _ts_st in globals().get('STAGES', []):
        print('  stage', '%9.1f s' % float(_ts_st[1]), _ts_st[0], f'({_ts_st[2]})' if len(_ts_st) > 2 else '', flush=True)
except Exception as _ts_e:
    print('timing summary:', type(_ts_e).__name__, _ts_e, flush=True)
'''


def _starts(text, stmts, k):
    """First line of statement k, moved up over decorators and directly preceding comment-only lines."""
    lines = text.split('\n'); n = stmts[k]
    a = min([n.lineno] + [d.lineno for d in getattr(n, 'decorator_list', [])])
    lo = stmts[k - 1].end_lineno + 1 if k > 0 else 1
    while a - 1 >= lo and lines[a - 2].lstrip().startswith('#'):
        a -= 1
    return a


def _ranges(text, starts):
    n = len(text.split('\n')); starts = sorted(set(starts) | {1})
    return [(a, (starts[i + 1] - 1) if i + 1 < len(starts) else n) for i, a in enumerate(starts)]


def wrapper_parts(body):
    """Split points of an encoded stage cell: definitions, then one part per compound run statement."""
    t = ast.parse(body); st = t.body
    if any(tok in body for tok in NO_SPLIT_TOKENS) or '\r' in body:
        return None
    last_def = max([i for i, n in enumerate(st) if isinstance(n, DEFS)], default=-1)
    if last_def < 0 or last_def == len(st) - 1:
        return None
    starts, has_compound = [_starts(body, st, last_def + 1)], False
    for k in range(last_def + 1, len(st)):
        n = st[k]
        if isinstance(n, COMPOUND):
            if has_compound and k > last_def + 1:
                starts.append(_starts(body, st, k))
            has_compound = True
    return _ranges(body, starts)


def _part_note(body, rng):
    """Short, code-derived description of one part: the defined names, or the first run statement."""
    a, b = rng; seg = '\n'.join(body.split('\n')[a - 1:b])
    try:
        st = ast.parse(seg).body
    except SyntaxError:
        return f'lines {a}-{b}'
    defs = [n.name for n in st if isinstance(n, DEFS)]
    runs = [n for n in st if not isinstance(n, DEFS + (ast.Import, ast.ImportFrom))]
    if defs and not any(isinstance(n, COMPOUND) for n in runs):
        return 'definitions: ' + ', '.join(defs[:6]) + (' ...' if len(defs) > 6 else '') + ' (no computation)'
    first = next((n for n in runs if isinstance(n, COMPOUND + (ast.Expr,))), runs[0] if runs else None)
    line = (ast.get_source_segment(seg, first) or '').strip().split('\n') if first is not None else ['']
    txt = ' '.join(x.strip() for x in line[:3])
    return 'runs: ' + (txt[:90] + ('...' if len(txt) > 90 else ''))


def k9_parts(src):
    t = ast.parse(src); st = t.body; seg = [ast.get_source_segment(src, n) or '' for n in st]; starts = []
    for pre, nxt, _, _ in K9_ANCHORS:
        hits = [k for k in range(len(st)) if seg[k].startswith(pre) and (nxt is None or (k + 1 < len(st) and seg[k + 1].startswith(nxt)))]
        assert len(hits) == 1, ('K9 anchor', pre, hits)
        starts.append(_starts(src, st, hits[0]))
    assert starts == sorted(starts), starts
    return _ranges(src, starts)


def compact_registry(audit_src):
    """Replace the TB_REGISTRY repr literal by a compressed, sha-checked JSON embedding of the same dict."""
    m = re.search(r'^TB_REGISTRY = (.*)$', audit_src, re.M); assert m, 'TB_REGISTRY line'
    d = ast.literal_eval(m.group(1)); raw = json.dumps(d).encode()
    pay = base64.b85encode(lzma.compress(raw, format=lzma.FORMAT_XZ, preset=9 | lzma.PRESET_EXTREME)).decode()
    line = ("TB_REGISTRY = (lambda _r: (__import__('json').loads(_r), __import__('hashlib').sha256(_r).hexdigest() == "
            f"'{sha(raw)}' or (_ for _ in ()).throw(AssertionError('TB_REGISTRY payload changed')))[0])"
            f"(__import__('lzma').decompress(__import__('base64').b85decode('{pay}')))"
            "   # same dict as the repr literal, compressed to fit Kaggle's push limit (TB-ladder instrumentation)")
    new = audit_src[:m.start()] + line + audit_src[m.end():]
    g = {}; exec(compile(line, 'reg', 'exec'), g)
    assert g['TB_REGISTRY'] == d and json.dumps(g['TB_REGISTRY']) == json.dumps(d), 'registry differs'
    return new, {'registry_json_sha256': sha(raw), 'literal_bytes': len(m.group(1)), 'embedded_bytes': len(line)}


def _md(cid, text):
    return {'cell_type': 'markdown', 'id': cid, 'metadata': {}, 'source': text}


def _code(cid, text):
    return {'cell_type': 'code', 'execution_count': None, 'id': cid, 'metadata': {}, 'outputs': [], 'source': text}


def instrument(nb, docs):
    """Return (instrumented notebook, report). nb must end with the tb-audit-writer cell (no cleanup cell yet)."""
    cells = nb['cells']; assert cells[-1].get('id') == 'tb-audit-writer', [c.get('id') for c in cells[-2:]]
    for c in cells:
        assert '_tl_' not in src_of(c) and '_TT[' not in src_of(c), 'name clash with the instrumentation'
    out, report, n_code, table = [], {'version': VERSION, 'split': [], 'labels': []}, 0, []
    timer_at = next(i for i, c in enumerate(cells) if c['cell_type'] == 'code')
    for i, c in enumerate(cells):
        if i == timer_at:
            out += [_md('tl-md-timer', docs['__timer__']), _code('tb-cell-timer', TIMER)]; timer_idx = len(out) - 1
        if c['cell_type'] != 'code':
            out.append(c); continue
        n_code += 1; s = src_of(c); cid = c.get('id'); key = cid or s.strip().split('\n')[0][:60]
        doc = docs.get(cid) if cid else next((v for k, v in docs.items() if k.startswith('^') and s.lstrip().startswith(k[1:])), None)
        assert doc, ('no explanation for cell', i, key)
        tag = f'C{n_code:02d}'; title, cat = doc['title'], doc['cat']
        out.append(_md(f'tl-md-{n_code:02d}', f"**{tag} · {title}** · *{cat}*\n\n{doc['text']}"))
        m = WRAP.match(s); parts = None
        if m and cid not in NO_SPLIT_IDS:
            body = lzma.decompress(base64.b85decode(m.group(3))).decode()
            assert sha(body.encode()) == m.group(4)
            parts = wrapper_parts(body)
        if m and parts and len(parts) > 1:
            name, var = m.group(5), f'_tl_p{n_code:02d}'
            head = '\n'.join(s.split('\n')[:4])
            for j, rng in enumerate(parts):
                lab = f'# CELL {tag}.{j + 1} | {title}, part {j + 1}/{len(parts)}: {_part_note(body, rng)} | {cat}\n'
                if j == 0:
                    src = (lab + head + f"\n{var} = _tl_split(_v66ag_body, {parts!r}, {name!r})   # TB-ladder: the body runs in "
                           f"{len(parts)} timed parts (lines a-b); payload and sha unchanged\nexec({var}[0], globals())\n")
                else:
                    src = lab + f'exec({var}[{j}], globals())   # lines {rng[0]}-{rng[1]} of {name}\n'
                out.append(dict(c, id=(cid if j == 0 else f'{cid}-p{j + 1}'), source=src, outputs=[], execution_count=None))
            report['split'].append({'cell': tag, 'id': cid, 'kind': 'encoded', 'filename': name, 'body_sha256': m.group(4), 'ranges': parts})
            continue
        if cid == 'c3e82948':   # K9 driver, plain source
            parts = k9_parts(s); lines = s.split('\n')
            for j, (a, b) in enumerate(parts):
                seg = '\n'.join(lines[a - 1:b]); note = 'bundles and setup' if j == 0 else K9_ANCHORS[j - 1][2]
                pcat = cat if j == 0 else K9_ANCHORS[j - 1][3]
                last = ast.parse(seg).body[-1]
                assert j == len(parts) - 1 or not isinstance(last, ast.Expr), ('K9 part would display a value', j)
                lab = f'# CELL {tag}.{j + 1} | {title}, part {j + 1}/{len(parts)}: {note} | {pcat}\n'
                out.append(dict(c, id=(cid if j == 0 else f'{cid}-p{j + 1}'), source=lab + seg + ('\n' if j < len(parts) - 1 else ''),
                                outputs=[], execution_count=None))
            report['split'].append({'cell': tag, 'id': cid, 'kind': 'plain', 'ranges': parts})
            continue
        src = s   # unsplit: byte-identical (guard), labelled through the timer's sha table
        if cid == 'tb-audit-writer':
            src, report['registry'] = compact_registry(src)
        table.append([sha(src.rstrip())[:16], f'{tag} | {title} | {cat}'])
        out.append(dict(c, source=src))
    assert len({h for h, _ in table}) == len(table), 'two unsplit cells share a sha prefix; the timer resolves them in order'
    out[timer_idx] = _code('tb-cell-timer', TIMER.replace('__TT_TABLE__', json.dumps(table, ensure_ascii=True)))
    out += [_md('tl-md-summary', docs['__summary__']), _code('tb-timing-summary', SUMMARY)]
    nb2 = dict(nb, cells=out)
    report['cells_before'], report['cells_after'] = len(cells), len(out)
    tab = dict(table)
    report['labels'] = [(LABEL.match(src_of(c)).group(0)[7:].strip() if LABEL.match(src_of(c)) else tab[sha(src_of(c).rstrip())[:16]])
                        for c in out if c['cell_type'] == 'code' and c.get('id') != 'tb-cell-timer']
    report['timer_table_entries'] = len(table)
    return nb2, report


GUARD_PANDAS = re.compile(r'^\s*(import\s+pandas\b|from\s+pandas\b)|import\s+[\w ,]*\bpandas\b', re.M)   # = submit_own.PANDAS_IMPORT


def manifest_cells(nb_after, pre_external, report):
    """external_code_cells / trackb_cells for the final notebook, in the guard's terms (trackb_cells_manifest_bound).

    Every non-tb code cell is either byte-identical to a pre-instrument external cell (its entry, incl. any 'derived' note,
    is carried over) or a timed part of one split upstream cell (listed as derived, with its line range). Every tb-* cell
    goes to trackb_cells and must not import pandas. Anything else raises."""
    pre = {}
    for x in pre_external:
        pre.setdefault(x['sha256'], x)
    parts = {}
    for sp in report['split']:
        n = len(sp['ranges'])
        for j, (a, b) in enumerate(sp['ranges']):
            pid = sp['id'] if j == 0 else f"{sp['id']}-p{j + 1}"
            what = (f"upstream cell {sp['id']} ({sp['filename']}) lines {a}-{b}, timed part {j + 1}/{n}; payload and sha assert unchanged"
                    if sp['kind'] == 'encoded' else f"K9 upstream body + Track B lines, lines {a}-{b}, timed part {j + 1}/{n}")
            parts[pid] = what + ' (instrument.py split; equivalence() checks the parts join to the body)'
    ext, tbc = [], []
    for i, c in enumerate(nb_after['cells']):
        if c['cell_type'] != 'code':
            continue
        cid, h = str(c.get('id', '')), sha(src_of(c))
        if cid.startswith('tb-'):
            assert not GUARD_PANDAS.search(src_of(c)), ('own cell imports pandas', cid)
            tbc.append({'index': i, 'id': cid, 'sha256': h}); continue
        if cid in parts:
            ext.append({'index': i, 'id': cid, 'sha256': h, 'derived': parts.pop(cid)}); continue
        assert h in pre, ('code cell is neither verbatim upstream nor a split part', i, cid)
        ext.append({'index': i, 'id': cid, 'sha256': h, **({'derived': pre[h]['derived']} if 'derived' in pre[h] else {})})
    assert not parts, ('split parts missing from the notebook', sorted(parts))
    return ext, tbc


def executed_units(nb, inserted=('tb-cell-timer', 'tb-timing-summary', 'tb-ladder-cleanup')):
    """The code the notebook executes, cell by cell, with the instrumentation removed (labels, part splits, registry form)."""
    units, cells, i = [], nb['cells'], 0
    while i < len(cells):
        c = cells[i]; i += 1
        if c['cell_type'] != 'code' or c.get('id') in inserted:
            continue
        s = LABEL.sub('', src_of(c), count=1); m = WRAP.match(s)
        if m:
            units.append(('enc', m.group(3), m.group(4), m.group(5))); continue
        mm = re.match(r"\A(# Upstream V66AG code cell (\d+)(?: \([^)\n]*\))?, stored losslessly to fit the source-size limit\.\n"
                      r"import base64 as _v66ag_b64, lzma as _v66ag_lz, hashlib as _v66ag_hash\n"
                      r"_v66ag_body = _v66ag_lz\.decompress\(_v66ag_b64\.b85decode\('([^']*)'\)\)\n"
                      r"assert _v66ag_hash\.sha256\(_v66ag_body\)\.hexdigest\(\) == '([0-9a-f]{64})')\n"
                      r"(_tl_p\d+) = _tl_split\(_v66ag_body, (\[[^\]]*\]), '(v66ag_source_cell_\d+)'\)[^\n]*\nexec\(\5\[0\], globals\(\)\)\n\Z", s)
        if mm:
            var, ranges, name = mm.group(5), ast.literal_eval(mm.group(6)), mm.group(7)
            body = lzma.decompress(base64.b85decode(mm.group(3))).decode(); lines = body.split('\n')
            assert ranges[0][0] == 1 and ranges[-1][1] == len(lines) and all(b + 1 == a for (_, b), (a, _) in zip(ranges, ranges[1:]))
            for j in range(1, len(ranges)):
                nxt = LABEL.sub('', src_of(cells[i]), count=1); i += 1
                assert re.match(rf'\Aexec\({var}\[{j}\], globals\(\)\)', nxt), ('part cell out of order', var, j)
            assert '\n'.join('\n'.join(lines[a - 1:b]) for a, b in ranges) == body
            units.append(('enc', mm.group(3), mm.group(4), name)); continue
        if c.get('id') == 'c3e82948':
            segs = [s]
            while i < len(cells) and str(cells[i].get('id', '')).startswith('c3e82948-p'):
                segs.append(LABEL.sub('', src_of(cells[i]), count=1)); i += 1
            units.append(('plain', ''.join(segs))); continue
        if c.get('id') == 'tb-audit-writer':
            s = re.sub(r'^TB_REGISTRY = .*$', lambda mo: 'TB_REGISTRY = ' + repr(_reg_value(mo.group(0))), s, count=1, flags=re.M)
        units.append(('plain', s))
    return units


def _reg_value(line):
    if line.startswith('TB_REGISTRY = (lambda'):
        g = {}; exec(compile(line, 'reg', 'exec'), g); return g['TB_REGISTRY']
    return ast.literal_eval(line[len('TB_REGISTRY = '):])


def equivalence(nb_before, nb_after):
    a, b = executed_units(nb_before), executed_units(nb_after)
    assert len(a) == len(b), (len(a), len(b))
    for k, (x, y) in enumerate(zip(a, b)):
        assert x == y, ('executed code differs at unit', k, x[0], (x[1][:80] if x[0] == 'plain' else x[3]))
    for c in nb_after['cells']:
        if c['cell_type'] == 'code':
            compile(src_of(c), 'cell', 'exec')
    m = re.search(r'^def _tl_split\(.*?(?=^try:)', TIMER, re.M | re.S); g = {}; exec(compile(m.group(0), 'tl_split', 'exec'), g)
    n_parts = 0
    for c in nb_after['cells']:   # compile every part exactly as the notebook will at run time (same flags, same filename)
        mm = re.search(r"b85decode\('([^']*)'\)\)\n.*\n(_tl_p\d+) = _tl_split\(_v66ag_body, (\[[^\]]*\]), '(v66ag_source_cell_\d+)'\)", src_of(c))
        if mm:
            n_parts += len(g['_tl_split'](lzma.decompress(base64.b85decode(mm.group(1))), ast.literal_eval(mm.group(3)), mm.group(4)))
    return {'executed_units': len(a), 'identical': True, 'parts_compiled': n_parts}


def size_bytes(nb):
    nb = json.loads(json.dumps(nb))
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            c['outputs'] = []
    return len(json.dumps(nb))
