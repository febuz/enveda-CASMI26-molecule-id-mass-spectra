"""Run the notebook headless, cell by cell, in ONE namespace (this module's globals), with the cell harness of cell 2.

  python run_cells.py --list                         list the code cells and their titles
  python run_cells.py --to 12                        run cells 2..12, then stop (state kept; use `python -i` to inspect it)
  python -i run_cells.py --to 45 --debug             fast debug pass up to M9, then e.g. m9_peek(SPLIT[1].spectra()[0]) or peek_query(...)
  python run_cells.py --debug --skip-missing-own     end-to-end debug pass; cells that need a missing own asset are SKIPPED and recorded
  python run_cells.py --pdb                          post-mortem debugger in the failing cell

Inputs come from CASMI_INPUT (default /kaggle/input), outputs go to CASMI_WORK; the trace is WORK/trace.jsonl and WORK/cell_trace.csv.
Real data only: without the inputs the run stops in cell 5 and names the missing file."""
import argparse, os, sys, traceback
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--to", type=int, default=60); ap.add_argument("--debug", action="store_true"); ap.add_argument("--skip-missing-own", action="store_true")
ap.add_argument("--pdb", action="store_true"); ap.add_argument("--list", action="store_true"); ap.add_argument("--input"); ap.add_argument("--work")
A = ap.parse_args()
if A.debug: os.environ["CASMI_DEBUG"] = "1"
if A.skip_missing_own: os.environ["CASMI_SKIP_MISSING_OWN"] = "1"
if A.input: os.environ["CASMI_INPUT"] = A.input
if A.work: os.environ["CASMI_WORK"] = A.work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cells import notebook_cells
_CELLS = notebook_cells()
if A.list:
    for _i, (_k, _s) in enumerate(_CELLS, 1):
        if _k == "code": print(f"{_i:>2}  {_s.splitlines()[0][:110]}")
    sys.exit(0)
_failed = None
for _i, (_k, _s) in enumerate(_CELLS, 1):
    if _k != "code" or _i > A.to: continue
    try: exec(compile(_s, f"<cell {_i}>", "exec"), globals())
    except Exception as _e:
        if type(_e).__name__ == "StopNotebook": print(_e); break
        _failed = _i; traceback.print_exc()
        if A.pdb:
            import pdb; pdb.post_mortem(_e.__traceback__)
        break
if "CELL" in globals():
    _t = CELL.table()
    if len(_t): print("\n" + _t[["cell", "title", "status", "seconds", "peak_mb"]].to_string(index=False))
    if CELL.skipped: print("skipped cells:", CELL.skipped)
if _failed and not sys.flags.interactive: sys.exit(1)
