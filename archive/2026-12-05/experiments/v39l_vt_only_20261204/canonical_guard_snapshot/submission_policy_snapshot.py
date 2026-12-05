"""Validate logged provenance against the notebook snapshot and current approvals.

Unrelated registry additions must not invalidate an immutable completed notebook.
Changes to any reachable source still fail closed. No notebook code is executed.
"""
import ast
import hashlib
import json
from pathlib import Path
from source_policy import validate_sources


def embedded_registry(notebook):
    registries=[]
    for cell in json.loads(Path(notebook).read_text())['cells']:
        if cell.get('cell_type')!='code':
            continue
        tree=ast.parse(''.join(cell['source']))
        for node in tree.body:
            if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='source_registry' for t in node.targets):
                value=ast.literal_eval(node.value)
                if not isinstance(value,dict):
                    raise ValueError('Embedded registry is not a literal mapping')
                registries.append(value)
    if len(registries)!=1:
        raise ValueError('Expected one unambiguous embedded source registry')
    return registries[0]


def validate_snapshot_policy(notebook,references,current_registry,logged_policy):
    frozen=embedded_registry(notebook)
    expected=validate_sources(references,frozen)
    current=validate_sources(references,current_registry)  # Still rejects newly prohibited sources.
    checked=expected['checked_sources']
    unchanged=checked==current['checked_sources'] and all(frozen[k]==current_registry[k] for k in checked)
    return {'matches_logged_snapshot':expected==logged_policy,
            'reachable_approvals_unchanged':unchanged,
            'snapshot_registry_sha256':expected['registry_sha256'],
            'current_registry_sha256':current['registry_sha256'],
            'notebook_sha256':hashlib.sha256(Path(notebook).read_bytes()).hexdigest()}
