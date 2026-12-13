"""JEV typed records (TypeSafe Choice/Confidence, PROTOCOL 01-12), 12-12-2026, Claude 0440f7.

Every record is a frozen dataclass with plain JSON types, so one definition serves Python (runtime checks), JSON
(case logs) and TypeScript (`typescript_definitions()` writes jev_types.d.ts for viewers and reviewers).
Rule actions never delete a candidate: DEMOTE moves it below the non-demoted ones, SOFT adds a weighted feature,
FLAG and INFO only annotate.
"""
from __future__ import annotations

import dataclasses as dc
import json
import typing as t

Action = t.Literal['DEMOTE', 'SOFT', 'FLAG', 'INFO']
Exposure = t.Literal['yes', 'no', 'presumed', 'unknown', 'masked']
ACTIONS = ('DEMOTE', 'SOFT', 'FLAG', 'INFO')


@dc.dataclass(frozen=True)
class RuleResult:
    rule_id: str            # e.g. 'R1_mass_consistency'
    version: str            # rule version, bumped when the formula or tolerance changes
    action: str             # Action
    ok: bool                # False = the rule's condition is violated
    value: float | None     # the measured quantity (ppm, DBE, explained fraction, ...)
    tolerance: str          # the tolerance in words, e.g. 'abs(ppm) <= 10'
    feature: float          # the ranker feature (penalty >= 0 or score); 0 when the rule does not apply
    explanation: str        # one sentence in plain language

    def __post_init__(self):
        assert self.action in ACTIONS, self.action


@dc.dataclass(frozen=True)
class Peak:
    mz: float
    intensity: float


@dc.dataclass(frozen=True)
class SpectrumEvidence:
    spectrum_id: str
    adduct: str
    ionization_mode: str
    precursor_mz: float
    collision_energy_ev: float | None
    n_peaks: int
    base_peak_intensity: float | None
    max_fragment_mz: float | None
    peaks_above_precursor_1da: int
    top_peaks: list            # list[Peak], by intensity (at most 40)
    neutral_mass: float | None  # implied by precursor_mz and adduct


@dc.dataclass(frozen=True)
class PeakExplanation:
    spectrum_id: str
    mz: float
    intensity: float
    truth_ion: str | None      # sub-formula (ion) of the truth's formula that explains the peak; None = not explained or no label
    truth_ppm: float | None
    top1_ion: str | None       # the same for the candidate at rank 1
    top1_ppm: float | None


@dc.dataclass(frozen=True)
class ModelView:
    model: str                 # channel name in the notebook (e.g. '_e5', 'ev_bit_loglik', 'zoo_score')
    role: str                  # what the model or channel does
    lineage: str               # training data in one line
    exposure: str              # Exposure: was this case's identity in its training data?
    truth_score: float | None
    truth_rank: int | None     # rank of the truth by this channel alone (1 = best), None when the truth is not in the pool
    top1_score: float | None
    channel: str = ''          # column in the notebook's Stage-5 dump, Stage-10 table or zoo scores


@dc.dataclass(frozen=True)
class Confidence:
    value: float               # in [0, 1]; softmax mass on the chosen candidate over the final list
    margin: float              # score(rank 1) - score(rank 2) on the leader channel
    entropy: float             # of the softmax over the final list (nats)
    basis: str                 # which scores the confidence comes from
    abstain: bool              # True when value < the abstention threshold


@dc.dataclass(frozen=True)
class Choice:
    case_id: str
    chosen_key: str
    chosen_smiles: str
    alternatives: list         # list[str]: keys of ranks 2..5
    confidence: Confidence


@dc.dataclass(frozen=True)
class CandidateRecord:
    rank: int                  # final rank in the notebook's list (1..25)
    key: str
    smiles: str
    formula: str | None
    exact_mass: float | None
    rank_production: int | None   # before the zoo composition (V39co-equivalent order)
    rank_zoo: int | None          # zoo order among scored candidates
    zoo_score: float | None
    formula_charge: int           # formal charge of the structure (0 = neutral)
    channels: dict             # channel -> value (the notebook's scores for this candidate)
    rules: list                # list[RuleResult]
    demote: bool
    jev_features: dict         # feature name -> value used by the JEV ranker
    jev_score: float | None
    jev_rank: int | None
    is_truth: bool
    reason: str


@dc.dataclass(frozen=True)
class TruthInfo:
    smiles: str
    metric_key: str
    formula: str | None
    exact_mass: float | None
    rank: dict                 # version -> rank of the truth in that version's top-25 (None = not in it)
    mrr: dict                  # version -> 1/rank or 0
    in_pool: bool | None       # truth among all candidates the notebook scored
    pool_rank_e5: int | None   # rank of the truth among all candidates by the e5 base score
    pool_size: int | None


@dc.dataclass(frozen=True)
class CaseRecord:
    schema: str                # 'jev.case/1'
    case_id: str
    test_set: str              # e.g. 'H (GOAL040 amendment 3), regenerated 12-12, sha256 c1655ce5…'
    notebook: str
    notebook_sha256: str
    bucket: str                # part of the test set, by FPNet v7's split (constructor.exposure_group)
    inputs: list               # list[SpectrumEvidence]
    provenance: dict           # source -> Exposure + note
    models: list               # list[ModelView]
    candidates: list           # list[CandidateRecord]
    choice: Choice
    truth: TruthInfo | None    # None on the real test (no labels)
    peaks: list                # list[PeakExplanation]: the ten strongest peaks per spectrum
    jev_ranker: dict | None    # fold, weights, rank of the truth before and after the JEV ranker, new top-5 keys
    why: list                  # list[str]: data-derived explanation of the truth's rank
    notes: list                # list[str]


def to_jsonable(x):
    if dc.is_dataclass(x):
        return {f.name: to_jsonable(getattr(x, f.name)) for f in dc.fields(x)}
    if isinstance(x, dict):
        return {str(k): to_jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [to_jsonable(v) for v in x]
    if isinstance(x, float):
        return None if x != x else round(x, 6)
    return x


def dumps(x) -> str:
    return json.dumps(to_jsonable(x), ensure_ascii=False)


_TS = {'str': 'string', 'float': 'number', 'int': 'number', 'bool': 'boolean', 'dict': 'Record<string, unknown>',
       'list': 'unknown[]', 'None': 'null'}
_LIST_ITEM = {'top_peaks': 'Peak', 'inputs': 'SpectrumEvidence', 'models': 'ModelView', 'candidates': 'CandidateRecord',
              'rules': 'RuleResult', 'alternatives': 'string', 'notes': 'string'}
_FIELD_TYPE = {'action': 'Action', 'exposure': 'Exposure'}
_LIST_ITEM['why'] = 'string'
_LIST_ITEM['peaks'] = 'PeakExplanation'
_RECORDS = (RuleResult, Peak, SpectrumEvidence, PeakExplanation, ModelView, Confidence, Choice, CandidateRecord, TruthInfo, CaseRecord)


def validate(obj, cls, path='record'):
    """Raise when a JSON record does not have exactly the fields of its dataclass (nested records included)."""
    names = {f.name for f in dc.fields(cls)}
    assert isinstance(obj, dict) and set(obj) == names, f'{path}: {sorted(set(obj) ^ names) if isinstance(obj, dict) else type(obj)}'
    by_name = {c.__name__: c for c in _RECORDS}
    hints = t.get_type_hints(cls)
    for f in dc.fields(cls):
        v = obj[f.name]
        if v is None:
            continue
        item = by_name.get(_LIST_ITEM.get(f.name, ''))
        if item is not None and isinstance(v, list):
            for i, x in enumerate(v):
                validate(x, item, f'{path}.{f.name}[{i}]')
            continue
        target = next((c for c in (hints[f.name], *t.get_args(hints[f.name])) if dc.is_dataclass(c)), None)
        if target is not None:
            validate(v, target, f'{path}.{f.name}')


def typescript_definitions() -> str:
    """TypeScript interfaces for every record (jev_types.d.ts)."""
    out = ['// Generated by jev.records.typescript_definitions(); do not edit by hand.',
           "export type Action = 'DEMOTE' | 'SOFT' | 'FLAG' | 'INFO';",
           "export type Exposure = 'yes' | 'no' | 'presumed' | 'unknown' | 'masked';"]
    for cls in _RECORDS:
        out.append(f'export interface {cls.__name__} {{')
        hints = t.get_type_hints(cls)
        for f in dc.fields(cls):
            if f.name in _FIELD_TYPE:
                ts = _FIELD_TYPE[f.name]
            elif f.name in _LIST_ITEM:
                ts = f'{_LIST_ITEM[f.name]}[]'
            else:
                h = hints[f.name]
                args = [a for a in t.get_args(h) if a is not type(None)] or [h]
                base = args[0]
                ts = base.__name__ if dc.is_dataclass(base) else _TS.get(getattr(base, '__name__', str(base)), 'unknown')
                if type(None) in t.get_args(h):
                    ts += ' | null'
            out.append(f'  {f.name}: {ts};')
        out.append('}')
    return '\n'.join(out) + '\n'
