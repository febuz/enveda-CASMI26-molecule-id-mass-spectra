"""Exact v4 identity list (eval + train parts) for fold-safe fingerprint training. Metadata only."""
from pathlib import Path
import argparse, json, importlib.util
assert importlib.util.find_spec('pandas') is None
from harness_v4 import build_groups_np


def main():
    p = argparse.ArgumentParser()
    for n in ['train', 'test', 'assets', 'validation_manifest', 'out']:
        p.add_argument('--'+n.replace('_', '-'), type=Path, required=True)
    p.add_argument('--audit-keys-json', required=True); a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    keys, counts = set(), {}
    for part in ('eval', 'train'):
        a.part = part; G = build_groups_np(a, lambda **k: print(json.dumps(k), flush=True))
        keys |= G['evaluated']; counts[part] = len(G['evaluated'])
    (a.out/'v4_identities.json').write_text(json.dumps(sorted(keys)))
    (a.out/'v4_identity_report.json').write_text(json.dumps({'identities': len(keys), 'per_part': counts}, indent=1)); print(json.dumps(counts))


if __name__ == '__main__':
    main()
