from pathlib import Path
import sys,json
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
for p in ['/Library/Frameworks/Python.framework/Versions/3.12/lib/python3.12/site-packages','/Users/develuse/Library/Python/3.12/lib/python/site-packages']:
 if Path(p).exists():sys.path.append(p)
from training import train_neural
print(json.dumps(train_neural('/Users/develuse/Downloads/CASMI2026/train.parquet',ROOT/'assets',ROOT/'reports/neural_cpu_sample',max_structures=64,epochs=1,budget_seconds=120,require_gpu=False)),flush=True)
