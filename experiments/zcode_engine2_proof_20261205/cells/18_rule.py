# De vooraf vastgelegde leesregel.
# Informatief = top-1 boven de shuffle- én de zonder-pieken-controle, met een ondergrens van het 90 %-interval boven 0
# (opnieuw trekken van identiteiten). Alleen gerapporteerd, niet beslist: dit is geen selectie en geen inzending.
iid = groups['iid'][SELECTED]
RULE = {}
for name in ('S1', 'Sv', 'M'):
    if name not in RANKS:
        continue
    base = 'M' if name == 'M' else 'S1'
    RULE[name] = {'tegen shuffle': bootstrap_delta(RANKS[name]['rank_llr'], RANKS[base + '_shuffle']['rank_llr'], n_cand, iid, BOOT, SEED),
                  'tegen zonder pieken': bootstrap_delta(RANKS[name]['rank_llr'], RANKS[base + '_zonder_pieken']['rank_llr'], n_cand, iid, BOOT, SEED)}
    RULE[name]['informatief'] = all(v['lo90'] > 0 for v in RULE[name].values() if isinstance(v, dict))
    print(f"{name}: tegen shuffle {RULE[name]['tegen shuffle']['delta_top1']:+.4f} [{RULE[name]['tegen shuffle']['lo90']:+.4f}, {RULE[name]['tegen shuffle']['hi90']:+.4f}], "
          f"tegen zonder pieken {RULE[name]['tegen zonder pieken']['delta_top1']:+.4f} [{RULE[name]['tegen zonder pieken']['lo90']:+.4f}, {RULE[name]['tegen zonder pieken']['hi90']:+.4f}] "
          f"-> {'informatief' if RULE[name]['informatief'] else 'niet aantoonbaar informatief'} (n = {RULE[name]['tegen shuffle']['n']})")
if 'S1' in RANKS and 'Sv' in RANKS:
    d = bootstrap_delta(RANKS['Sv']['rank_llr'], RANKS['S1']['rank_llr'], n_cand, iid, BOOT, SEED)
    print(f"Sv tegen S1 (alleen rapportage): {d.get('delta_top1', float('nan')):+.4f} [{d.get('lo90', float('nan')):+.4f}, {d.get('hi90', float('nan')):+.4f}]")
if 'S1' in RANKS and 'M' in RANKS:
    d = bootstrap_delta(RANKS['M']['rank_llr'], RANKS['Sv']['rank_llr'], n_cand, iid, BOOT, SEED)
    print(f"M tegen Sv (alleen rapportage): {d.get('delta_top1', float('nan')):+.4f} [{d.get('lo90', float('nan')):+.4f}, {d.get('hi90', float('nan')):+.4f}]")