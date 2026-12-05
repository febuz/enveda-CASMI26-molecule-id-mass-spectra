"""Generate the B7 analysis jobs (zcode, 26-11): three arms (noT2 / T2 / T2_x) on the T2u panels (exact re-analysis of Z4)
and on the Z5 panels (the B7 rule). Same notebook writer, embedded sources and inputs as the Z4 analysis job
(experiments/z4_t2_h2e_20261126/make_jobs.py); only the panel selector, the panel tag and the worker differ.
Usage: python make_jobs.py
"""
import runpy, sys
from pathlib import Path
BASE = Path(__file__).parent
sys.argv = [sys.argv[0]]
ns = runpy.run_path(str(BASE.parent/'z4_t2_h2e_20261126'/'make_jobs.py'))
write, sources, args, kernels = ns['write'], ns['SOURCES'], ns['ARGS'], ns['KERNELS']
write.__globals__['BASE'] = BASE   # the notebooks go to the B7 folder; the embedded sources are resolved paths and do not move

for slug, tag, selector, panels in (('casmi26-b7-t2u-exact', 't2u', 't2u-panels', kernels[:2]), ('casmi26-b7-t2p', 't2p', 't2p-panels', ['develuse/casmi26-t2p-panels-p0', 'develuse/casmi26-t2p-panels-p1'])):
    a = args.replace("'t2u-panels' in str(p)", "%r in str(p)" % selector)
    assert a != args or selector == 't2u-panels'
    a = a.replace("'--out',str(OUT)]\n", "'--panels-tag',%r,'--out',str(OUT)]\n" % tag)
    assert "'--panels-tag'" in a
    write(slug, 'analyze_t2x_h2e.py', {**sources, 'analyze_t2x_h2e.py': BASE/'analyze_t2x_h2e.py'}, a, panels+kernels[2:], 3000,
          'CASMI26 B7: T2 with or without the products of exact-mass analogs on the %s panels (zcode, pre-registered 26-11)' % tag)
