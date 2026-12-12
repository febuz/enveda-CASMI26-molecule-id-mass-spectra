"""Single source of the 60 notebook cells, shared by build.py, test_unified.py and run_cells.py.
Every code cell from 3 on is wrapped in `with CELL(n, title):` (harness defined in cell 2): header, intermediate output, timing,
peak memory and a clear failure message per cell. The cell body is only indented, never rewritten."""
import importlib, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

def raw_cells():
    out = []
    for p in ("part1", "part2", "part3", "part4", "part5"): out += importlib.import_module(p).CELLS
    assert len(out) == 60, f"expected 60 cells, got {len(out)}"
    return out

def wrap(n, src):
    lines = src.split("\n"); m = re.match(r"# Cell \d+:\s*(.*)", lines[0])
    head = f"# Cell {n}: {m.group(1)}" if m else f"# Cell {n}"
    title = (m.group(1) if m else f"cell {n}").split(". ")[0].split(" (")[0][:80].replace("\\", "/").replace('"', "'")
    body = lines[1:] if m else lines
    if not any(l.strip() for l in body): body = ["pass"]
    return "\n".join([head, f'with CELL({n}, "{title}"):'] + [("    " + l) if l.strip() else l for l in body])

def notebook_cells():
    out = []
    for i, (kind, src) in enumerate(raw_cells(), 1):
        if kind == "code":
            src = re.sub(r"^# Cell \d+:", f"# Cell {i}:", src, count=1)          # keep the cell numbers truthful
            if i >= 3: src = wrap(i, src)
        out.append((kind, src))
    return out
