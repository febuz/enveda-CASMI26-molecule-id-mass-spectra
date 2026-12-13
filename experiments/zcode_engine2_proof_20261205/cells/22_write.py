# Schrijf de uitvoer weg en druk de samenvatting.
import polars as pl
OUTPUT.mkdir(parents=True, exist_ok=True)
frame = pl.DataFrame({'group': SELECTED, 'iid': groups['iid'][SELECTED], 'adduct': [ADDUCTS[int(a)] for a in groups['adduct'][SELECTED]],
                      'views': groups['views'][SELECTED], 'n_cand': n_cand, 'truth_in_window': in_pool,
                      **{f'rank_{name}': RANKS[name]['rank_llr'] for name in RANKS}})
frame.write_parquet(OUTPUT/'per_query.parquet')
(OUTPUT/'debug_voorbeelden.json').write_text(json.dumps(DEBUG, indent=1))
summary = {'builder': 'zcode', 'design': 'PREREGISTRATION.md', 'config': {'seed': SEED, 'mass_ppm': MASS_PPM, 'mass_min_da': MASS_MIN_DA, 'max_groups': MAX_GROUPS, 'max_views': MAX_VIEWS, 'boot': BOOT},
           'source_hashes': SOURCE_HASHES, 'prepared_receipt': {k: receipt[k] for k in ('identities', 'spectra', 'usable_spectra', 'selected_bits', 'roles', 'raw_train_sha256', 'split_salt')},
           'models': {name: (None if MODELS[name] is None else {'folder': str(MODEL_DIRS[name])}) for name in MODELS},
           'stage_a': {'data': table, 'adducts': adducts, 'pools': pools},
           'stage_b': {'groups_selected': int(len(SELECTED)), 'predictors': {name: {'rank': rank_metrics(RANKS[name]['rank_llr'], n_cand, 2), 'rank_min3': rank_metrics(RANKS[name]['rank_llr'], n_cand, 3),
                                                                                     'rank_min6': rank_metrics(RANKS[name]['rank_llr'], n_cand, 6), 'rank_loglik': rank_metrics(RANKS[name]['rank_ll'], n_cand, 2),
                                                                                     **BITS.get(name, {})} for name in RANKS},
                       'per_adduct': {name: by_category(RANKS[name]['rank_llr'], n_cand, groups['adduct'][SELECTED], ADDUCTS) for name in RANKS},
                       'per_instrument': {name: by_category(RANKS[name]['rank_llr'], n_cand, groups['instrument'][SELECTED], INSTRUMENTS) for name in RANKS},
                       'reading_rule': RULE},
           'holdout_evaluated': False, 'model_selection': False, 'official_submission': False,
           'pandas_imported': 'pandas' in sys.modules, 'seconds': round(time.monotonic()-START, 1)}
(OUTPUT/'engine2_proof_summary.json').write_text(json.dumps(summary, indent=1, default=float))
print('Klaar in', summary['seconds'], 's. Uitvoer:', *[str(OUTPUT/n) for n in ('engine2_proof_summary.json', 'per_query.parquet', 'debug_voorbeelden.json')], sep='\n  ')