# Waar werkt het wel en waar niet? Top-1 per adduct en per instrumentfamilie (groepen met minstens 2 kandidaten).
INSTRUMENTS = ['timsTOF', 'Orbitrap', 'QTOF', 'IT', 'overig']
for label, codes, names in (('adduct', groups['adduct'][SELECTED], ADDUCTS), ('instrument', groups['instrument'][SELECTED], INSTRUMENTS)):
    print(f'\n== Top-1 per {label} ==')
    for name in ('S1', 'Sv', 'M', 'S1_shuffle', 'M_shuffle', 'S1_zonder_pieken', 'M_zonder_pieken', 'prior'):
        if name in RANKS:
            parts = by_category(RANKS[name]['rank_llr'], n_cand, codes, names)
            print(f"{name:18s}", '  '.join(f"{cat} (n={v['n']}): {v['top1']}" for cat, v in parts.items()))