# Rangschikking: op welke plek komt het eigen molecuul tussen alle identiteiten in het massavenster?
# Gescoordd wordt met de twee log-likelihood-kenmerken uit het contract; ties gaan naar de laagste metric key.
RANKS = {name: rank_groups(data, groups, SELECTED, probs, MASS_PPM, MASS_MIN_DA) for name, probs in PRED.items()}
n_cand = RANKS['prior']['n_cand']; in_pool = RANKS['prior']['truth_in_pool']
print('kandidaten per groep:', {int(k): int(v) for k, v in zip(*np.unique(n_cand, return_counts=True))})
print('eigen molecuul niet in het venster:', int((~in_pool).sum()), 'van', len(SELECTED))
def rank_row(name):
    r = RANKS[name]
    two, three, six = (rank_metrics(r['rank_llr'], n_cand, k) for k in (2, 3, 6))
    return {'voorspeller': name, 'top1 >=2': two.get('top1'), 'top1 >=3': three.get('top1'), 'top1 >=6': six.get('top1'),
            'MRR >=2': two.get('mrr'), 'toeval >=2': two.get('chance_top1'), 'n >=2': two.get('n'), 'n >=6': six.get('n'),
            'top1 loglik >=2': rank_metrics(r['rank_ll'], n_cand, 2).get('top1')}
show([rank_row(name) for name in RANKS], title='Top-1: eigen molecuul op plaats 1 tussen zelfde-massa-kandidaten (LLR = vooraf gecorrigeerde log-likelihood)')