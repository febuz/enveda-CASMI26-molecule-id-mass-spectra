# Pak voorbeelden: het drukste venster waarin het goed ging, het drukste waarin het misging, en verder at random.
MAIN = 'S1' if 'S1' in RANKS else ('M' if 'M' in RANKS else None)
DEBUG = []
if MAIN:
    main_rank = RANKS[MAIN]['rank_llr']
    busy = np.flatnonzero((n_cand >= 2) & in_pool)
    good = busy[main_rank[busy] == 1]; wrong = busy[main_rank[busy] > 1]
    pick = [good[np.argmax(n_cand[good])]] if len(good) else []
    pick += [wrong[np.argmax(n_cand[wrong])]] if len(wrong) else []
    rest = np.random.default_rng(SEED).choice([j for j in busy if j not in pick], size=min(N_DEBUG-len(pick), max(0, len(busy)-len(pick))), replace=False) if len(busy) > len(pick) else []
    for j in list(pick) + [int(x) for x in rest]:
        DEBUG.append(debug_example(data, groups, SELECTED, int(j), PRED, main=MAIN, ppm=MASS_PPM, min_da=MASS_MIN_DA))
    for example in DEBUG[:2]:
        print(f"\n{example['smiles']}  [{example['adduct']}, {example['views']} weergaven, {example['n_candidates']} kandidaten]  rang per voorspeller: {example['rank_by_predictor']}")
        for c in example['candidates']:
            print(f"   {c['rank_of_main']:3d}  {c['abs_ppm']:7.2f} ppm  {c['metric_key']}  {'<-- eigen molecuul' if c['is_truth'] else ''}  " + '  '.join(f"{k}={v}" for k, v in c.items() if k in PRED))
    print(f"\n{len(DEBUG)} voorbeelden naar debug_voorbeelden.json")