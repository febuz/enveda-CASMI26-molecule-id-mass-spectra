"""Record existing remote evidence only; no training or evaluation happens here."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from tracking import record,code_hash

def main():
 for row in json.loads((ROOT/'experiment_records.json').read_text()):
  record({**row,'code_sha256':code_hash(),
    'source_note':'Executable evidence refers to the pinned Kaggle notebook version and report hashes in reports/run_index.json.'})
 print('Remote experiment records updated; no official scores or medal probabilities invented.')

if __name__=='__main__':main()
