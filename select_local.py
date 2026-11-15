from pathlib import Path
import sys,json
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
for p in ['/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages','/Users/develuse/Library/Python/3.12/lib/python/site-packages']:
 if Path(p).exists():sys.path.append(p)
from training import select_ranker
print(json.dumps(select_ranker(ROOT/'assets/candidate_pairs.parquet',ROOT/'assets')),flush=True)
