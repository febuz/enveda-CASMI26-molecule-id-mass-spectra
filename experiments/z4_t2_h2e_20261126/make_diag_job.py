"""Generate the Kaggle CPU job for the Z4 diagnostics (zcode, 26-11): per-candidate scores and ranks, T2 on and off.
Same embedded sources, inputs and arguments as make_jobs.py (imported for its write(), SOURCES, ARGS and KERNELS).
Usage: python make_diag_job.py
"""
import runpy, sys
from pathlib import Path
BASE = Path(__file__).parent
sys.argv = [sys.argv[0]]
ns = runpy.run_path(str(BASE/'make_jobs.py'))
ns['write']('casmi26-t2-diag', 'dump_t2_diag.py', {**ns['SOURCES'], 'dump_t2_diag.py': BASE/'dump_t2_diag.py'}, ns['ARGS'], ns['KERNELS'], 3000,
            'CASMI26 Z4 diagnostics: per-candidate scores and ranks with and without T2 on the T2u DEV panels (zcode)')
