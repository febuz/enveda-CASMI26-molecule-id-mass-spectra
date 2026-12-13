"""JEV rule registry: one place where rules are declared, versioned and looked up (12-12-2026, Claude 0440f7).

A rule is a class with an id, a version, an action, its inputs and tolerance, and `apply(ctx) -> RuleResult`.
New rules live in their own module and register with `@register`; the constructor and the ranker see every
registered rule without code changes elsewhere (ruleset.py imports the rule modules and derives the ranker features).
"""
from __future__ import annotations

import dataclasses as dc

from .records import RuleResult

_RULES: dict = {}


@dc.dataclass
class CandidateContext:
    """Everything a rule may read about one candidate. Labels are never part of it."""
    smiles: str
    formula: str | None              # neutral formula without charge sign (None: RDKit could not parse)
    formula_charge: int              # formal charge of the candidate structure
    exact_mass: float | None
    mol: object | None               # RDKit Mol (None when RDKit failed)
    spectra: list                    # list[dict]: precursor_mz, adduct, ionization_mode, mzs, ints (the case's spectra)
    cache: dict                      # per-case cache shared by the rules (e.g. sub-formula tables)


class Rule:
    rule_id = 'R?'
    version = '1'
    action = 'INFO'
    inputs = ()
    tolerance = ''
    feature_name = None              # ranker feature this rule feeds (None: none)
    feature_sign = -1                # -1: the feature is a penalty, +1: it is support (the ranker only learns the size)

    def apply(self, ctx: CandidateContext) -> RuleResult:   # pragma: no cover - interface
        raise NotImplementedError

    def result(self, ok, value, feature, explanation):
        return RuleResult(rule_id=self.rule_id, version=self.version, action=self.action, ok=bool(ok),
                          value=None if value is None else float(value), tolerance=self.tolerance,
                          feature=float(feature), explanation=explanation)


def register(cls):
    assert issubclass(cls, Rule) and cls.rule_id not in _RULES, cls.rule_id
    _RULES[cls.rule_id] = cls
    return cls


def rules(selection=None):
    """Instances of the registered rules, in id order; `selection` = iterable of rule ids (None: all)."""
    ids = sorted(_RULES) if selection is None else list(selection)
    missing = [i for i in ids if i not in _RULES]
    assert not missing, f'unknown JEV rules: {missing}'
    return [_RULES[i]() for i in ids]


def describe(selection=None):
    """Rows for the spec table in the case document."""
    return [{'id': r.rule_id, 'version': r.version, 'action': r.action, 'inputs': ', '.join(r.inputs), 'tolerance': r.tolerance,
             'feature': r.feature_name or '', 'doc': (type(r).__doc__ or '').strip().split('\n')[0]} for r in rules(selection)]
