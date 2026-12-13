# Welke dev-groepen doen mee?
groups = build_groups(data)
SELECTED = select_groups(groups, 'dev', MAX_GROUPS, SEED)
rows_of = [groups['rows'][g] for g in SELECTED]
print(f"dev-groepen: {int((groups['role'] == 2).sum())} in totaal, {len(SELECTED)} meedoend, {len(set(groups['iid'][SELECTED].tolist()))} unieke identiteiten")
print('weergaven per groep:', {int(k): int(v) for k, v in zip(*np.unique(groups['views'][SELECTED], return_counts=True))})
print('adduct:', {ADDUCTS[int(a)]: int(c) for a, c in zip(*np.unique(groups['adduct'][SELECTED], return_counts=True))})