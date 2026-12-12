"""The active JEV rule set (12-12-2026, Claude 0440f7): imports every rule module and derives the ranker's features from the rules.

To add a rule: write a class with @register in a module (existing or new), give it `feature_name` and `feature_sign` when the ranker
should use it, and add the module to the import line below. Nothing else changes: constructor, ranker, case document, TypeScript
types and the notebook stage read the rules from the registry.
"""
from __future__ import annotations

from . import rules, rules_adduct, rules_fragments            # noqa: F401  (each import registers its rules)
from .registry import describe, rules as active_rules          # noqa: F401

_soft = [r for r in active_rules() if r.feature_name]
FEATURES = tuple(r.feature_name for r in _soft)                 # in rule-id order
SIGN = tuple(float(r.feature_sign) for r in _soft)              # -1 = penalty, +1 = support
assert len(set(FEATURES)) == len(FEATURES) and set(SIGN) <= {-1.0, 1.0}


def weight_vector(w):
    """Weights in FEATURES order from None (zeros), a {feature: weight} dict (unknown names are an error) or a list."""
    if w is None:
        return [0.0] * len(FEATURES)
    if isinstance(w, dict):
        unknown = sorted(set(w) - set(FEATURES))
        assert not unknown, f'onbekende JEV-kenmerken: {unknown}'
        return [float(w.get(f, 0.0)) for f in FEATURES]
    assert len(w) == len(FEATURES), (len(w), len(FEATURES))
    return [float(x) for x in w]


def evaluate(smiles, spectra, cache, ids=None):
    """{rule_id: RuleResult} and the context of one candidate, computed once per case (`cache` is the case's dict)."""
    store = cache.setdefault('_eval', {})
    ctx, res = store.setdefault(smiles, (rules.candidate_context(smiles, spectra, cache.setdefault('_shared', {})), {}))
    for r in active_rules(ids):
        if r.rule_id not in res:
            res[r.rule_id] = r.apply(ctx)
    return ctx, res


RANKER_IDS = tuple(r.rule_id for r in active_rules() if r.feature_name or r.action == 'DEMOTE')


def ranker_features(smiles, spectra, cache):
    """({feature: value}, demote) of one candidate: all the ranker needs, no text kept."""
    _, res = evaluate(smiles, spectra, cache, RANKER_IDS)
    f = {r.feature_name: float(res[r.rule_id].feature) for r in _soft}
    return f, any(x.action == 'DEMOTE' and not x.ok for x in res.values())
