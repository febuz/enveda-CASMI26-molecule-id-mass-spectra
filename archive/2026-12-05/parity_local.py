from pathlib import Path
import sys,json
ROOT=Path(__file__).parent
for p in ['/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages','/Users/develuse/Library/Python/3.12/lib/python/site-packages']:
 if Path(p).exists():sys.path.append(p)
from platform_parity import run
report=run(ROOT/'assets',ROOT/'reports/local_parity')
print(json.dumps({'platform':report['platform'],'fixture_molecules':len(report['ranked_metric_keys']),'gpu_tested':bool(report['gpu_step'])}))
