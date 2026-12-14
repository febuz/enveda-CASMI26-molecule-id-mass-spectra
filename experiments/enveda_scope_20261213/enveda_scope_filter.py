"""Hard filter for the Enveda Therapeutics chemistry scope (zcode, 13-12).

Enveda's own materials describe one chemistry space: small organic molecules from
life - dominated by plant natural products - organised into a searchable library,
read by mass spectrometry (PRISM: 1.2B spectra) and screened for human medicines
(oral small molecules: ENV-294, ENV-308, ENV-6946). Nothing in their public
materials covers metallurgical or mineral chemistry.

This module is the HARD filter on what Enveda does not do:
  * no carbon at all           -> mineral/industrial matter (steel slag: CaO, SiO2,
                                  CaSiO3, Fe2O3, MgO, Al2O3, ...)
  * any element outside the
    organic set {C,H,N,O,S,P,F,Cl,Br,I}
                               -> metals and metalloids (vanadium, iron, titanium,
                                  silicon, boron, selenium, ...), including every
                                  organometallic and metal-salt form
Everything else passes. The filter is deliberately conservative: a molecule that
passes is merely "within Enveda's scope", not "drug-like".

CLI:  python3 enveda_scope_filter.py <input.parquet> <smiles_column> [output.json]
"""
import json
import sys
from collections import Counter

from rdkit import Chem, RDLogger

RDLogger.DisableLog('rdApp.*')

ALLOWED_ELEMENTS = frozenset({'C', 'H', 'N', 'O', 'S', 'P', 'F', 'Cl', 'Br', 'I'})

# canonical names for the denial message, so the report can group rejections
ELEMENT_FAMILY = {
    'V': 'vanadium',
    'Fe': 'ijzer',
    'Si': 'silicium',
    'Ca': 'calcium',
    'Al': 'aluminium',
    'Mg': 'magnesium',
    'Na': 'natrium',
    'K': 'kalium',
    'Ti': 'titanium',
    'Cr': 'chromium',
    'Mn': 'mangaan',
    'Zn': 'zink',
    'Cu': 'koper',
    'Li': 'lithium',
    'B': 'boor',
    'Se': 'selenium',
    'As': 'arseen',
}


def enveda_scope_ok(smiles):
    """Return (ok, reason). reason is 'pass' when ok, else a short Dutch denial."""
    m = Chem.MolFromSmiles(smiles) if isinstance(smiles, str) and smiles else None
    if m is None:
        return False, 'unparseable'
    els = set()
    for a in m.GetAtoms():
        sym = a.GetSymbol()
        if sym == 'H':
            continue
        if sym not in ALLOWED_ELEMENTS:
            fam = ELEMENT_FAMILY.get(sym, 'metaal/mineraal')
            return False, f'element {sym} ({fam}): buiten de organische chemie van Enveda'
        els.add(sym)
    if 'C' not in els:
        return False, 'geen koolstof: mineraal/industrieel materiaal (bijv. staalslak-oxiden)'
    return True, 'pass'


def scan_parquet(path, column, limit=None):
    """Scan a parquet column of SMILES; return a report dict (no per-row dumps)."""
    import polars as pl
    df = pl.read_parquet(path, columns=[column])
    if limit:
        df = df.head(limit)
    ok_n = 0
    reasons = Counter()
    rejects = []
    for smi in df[column].to_list():
        ok, why = enveda_scope_ok(smi)
        if ok:
            ok_n += 1
        else:
            reasons[why.split(':')[0].split(' (')[0]] += 1
            if len(rejects) < 40:
                rejects.append({'smiles': smi, 'reason': why})
    return {'rows': df.height, 'pass': ok_n, 'reject': df.height - ok_n,
            'reject_reasons': dict(reasons.most_common()), 'reject_examples': rejects}


if __name__ == '__main__':
    path, col = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else None
    rep = scan_parquet(path, col)
    print(json.dumps({k: v for k, v in rep.items() if k != 'reject_examples'}, indent=1))
    for r in rep['reject_examples'][:12]:
        print('  REJECT', r['reason'][:60], '|', (r['smiles'] or '')[:80])
    if out:
        json.dump(rep, open(out, 'w'), indent=1)
