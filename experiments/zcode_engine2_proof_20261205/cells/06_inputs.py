# Zoek de invoer en lees de voorbereide data met hashcontrole.
from pathlib import Path
import json, os, time
START = time.monotonic()
receipt_path = find_one('preparation_receipt.json', 'prepare')
data = engine2_load_prepared(receipt_path.parent, verify=True)
receipt = data['receipt']
config = json.loads((SRC/'recovered_prepare/config.json').read_text())
print('Voorbereide data :', receipt_path.parent)
print('Identiteiten     :', f"{receipt['identities']:,}", '| spectra:', f"{receipt['spectra']:,}", '| bruikbaar:', f"{receipt['usable_spectra']:,}", '| bits:', receipt['selected_bits'])
print('Rollen           :', receipt['roles'])
print('Uitgesloten      :', receipt['excluded_metric_identities'], 'identiteiten uit de bibliotheken', config['excluded_libraries'])
MODEL_DIRS = {}
for name in ('single', 'merged'):
    hits = sorted(p.parent for p in INPUT.rglob(name + '.pt'))
    MODEL_DIRS[name] = hits[0] if hits else None
    print(f"Model {name:6s}   :", MODEL_DIRS[name] if MODEL_DIRS[name] else 'niet gevonden (dat deel van stap B wordt overgeslagen)')
print('Versies          : numpy', np.__version__, '| torch', torch.__version__)