#!/usr/bin/env python3
"""Test of the builder-exemption patch on the REAL AgentBus messages (Claude, 05-12). Stdlib only, no RDKit.
Expected: original blocks claude (false positive on its own builder answers), patched lets the builder claude pass,
and both versions still block the independent reviewers codex (1666) and gemini (1660) for V39s."""
import importlib.util, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
def load(name, file):
    spec = importlib.util.spec_from_file_location(name, HERE/file); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
orig, pat = load('g_orig', 'submission_guards_9ba8893d.py'), load('g_pat', 'submission_guards_patched.py')
msgs = orig.load_bus_messages()
cand = dict(slug='casmi26-v39s-v33a-library-hybrid', nb_sha='0b50013f5264982ab65308e37ac9ad1405138478df8a830a6158921d022250aa', label='V39s-V33a-LibHybrid')
empty = HERE/'_no_reports'; empty.mkdir(exist_ok=True)
res = {}
for mod_name, mod in (('original', orig), ('patched', pat)):
    for agent in ('claude', 'codex', 'gemini'):
        ok, info = mod.check_reviewer_separation(agent=agent, builder='claude', bus_messages=msgs, reports_root=empty, **cand)
        res[f'{mod_name}:{agent}'] = {'ok': ok, **{k: v for k, v in info.items() if k in ('reason', 'reviewer_evidence')}}
print(json.dumps({'bus_messages': len(msgs), 'results': res}, indent=1))
assert res['original:claude']['ok'] is False, 'expected the false positive in the original'
assert res['patched:claude']['ok'] is True, 'builder must pass in the patched version'
for m in ('original', 'patched'):
    assert res[f'{m}:codex']['ok'] is False and res[f'{m}:gemini']['ok'] is False, 'independent reviewers must stay blocked'
print('TEST PASSED')
