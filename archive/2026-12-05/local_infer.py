from pathlib import Path
import sys,json,time
import pandas as pd
ROOT=Path(__file__).parent;sys.path.insert(0,str(ROOT/'src'))
from pipeline import predict
if __name__=='__main__':
 result,_=predict(pd.read_parquet('/Users/develuse/Downloads/CASMI2026/test.parquet'),ROOT/'assets',ROOT/'reports'/str(sys.argv[1] if len(sys.argv)>1 else 'local_inference'))
 print(json.dumps({'molecules':len(result),'status':'Example-file smoke test only; no leaderboard metric'}),flush=True)
