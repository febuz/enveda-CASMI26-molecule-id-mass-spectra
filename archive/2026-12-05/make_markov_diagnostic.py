from pathlib import Path
import json, hashlib
ROOT=Path(__file__).parent
source_folder=ROOT/'kaggle/casmi26-spectrum-categories-markov-confidence'
nb=json.loads((source_folder/'notebook.ipynb').read_text())
code=''.join(nb['cells'][1]['source'])
marker="PROJECT=WORK/'project';PROJECT.mkdir(exist_ok=True)\n"
code=code.replace(marker,marker+f"(PROJECT/'markov_eligibility.py').write_text({(ROOT/'markov_eligibility.py').read_text()!r})\n",1)
code=code.replace("str(PROJECT/'categorization_experiment.py')","str(PROJECT/'markov_eligibility.py')")
code=code.replace("str(WORK/'categorization')","str(WORK/'markov_eligibility')")
code=code.replace("WORK/'categorization/categorization_report.json'","WORK/'markov_eligibility/markov_eligibility_report.json'")
nb['cells'][1]['source']=code.splitlines(True)
nb['cells'][1]['id']=hashlib.sha256(code.encode()).hexdigest()[:12]
nb['cells'][0]['source']=['# Markov energy-sequence eligibility audit\n\nNo training or label reading. Count valid within-molecule, same-ion/instrument energy series and measure whether Markov smoothing actually changes regime weights. Frozen parameters come from completed category experiment version 2.\n']
meta=json.loads((source_folder/'kernel-metadata.json').read_text())
meta['id']='develuse/casmi26-markov-energy-eligibility-audit';meta['title']='CASMI26 Markov energy eligibility audit'
meta['kernel_sources'].append('develuse/casmi26-spectrum-categories-markov-confidence')
out=ROOT/'kaggle/casmi26-markov-energy-eligibility';out.mkdir(parents=True,exist_ok=True)
(out/'notebook.ipynb').write_text(json.dumps(nb,indent=1));(out/'kernel-metadata.json').write_text(json.dumps(meta,indent=2))
print(out)
