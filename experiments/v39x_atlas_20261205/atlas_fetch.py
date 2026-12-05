"""Per-structure atlas retrieval for the V39s top-25 candidates (Claude, 05-12; PREREGISTRATION_V39X.md).

For every molecule with an atlas adduct (same rule as atlas_rerank.py) and every candidate SMILES of the main top-25, ask
/api/query_smiles once per model (ICEBERG, GLACIER). One connection, sequential, fixed delay, generic user agent. Raw JSON
bodies are kept gzip-compressed under json/<model>/<sha1>.json.gz with sha256 of the raw body; atlas_receipt.json lists
every request (status ok / not_in_atlas / restricted_nist / errors). --limit N takes a deterministic hash-ordered sample of
N structures (pilot); --max-seconds stops cleanly and records what is missing.
Usage: python atlas_fetch.py --test T --detail molecule_detail.jsonl --out DIR [--limit N] [--delay 0.25] [--max-seconds S]
"""
from __future__ import annotations
import argparse, gzip, hashlib, json, sys, time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_lib
from atlas_pilot import atlas_adducts


def store_name(smiles, adduct, model):
    return f"json/{model}/{hashlib.sha1(f'{smiles}|{adduct}'.encode()).hexdigest()}.json.gz"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--test', required=True); ap.add_argument('--detail', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--limit', type=int, default=0); ap.add_argument('--delay', type=float, default=0.25)
    ap.add_argument('--max-seconds', type=float, default=11*3600)
    a = ap.parse_args(argv); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    _, chosen = atlas_adducts(a.test)
    detail = [json.loads(l) for l in Path(a.detail).read_text().splitlines() if l.strip()]
    best = {}
    for d in detail:
        if chosen.get(d['molecule_id']):
            for rank, s in enumerate(d['smiles']):
                k = (s, chosen[d['molecule_id']]); best[k] = min(best.get(k, rank), rank)
    hkey = lambda x: hashlib.sha256(f'{x[0]}|{x[1]}'.encode()).hexdigest()
    if a.limit:
        todo = sorted(best, key=hkey)[:a.limit]
    else:   # main rank first: if the time budget ends, only the deepest ranks stay unscored (they keep their main slot)
        todo = sorted(best, key=lambda x: (best[x], hkey(x)))
    print(json.dumps({'structures': len(todo), 'requests': 2*len(todo), 'adducts': dict(Counter(x[1] for x in todo)), 'by_best_rank': dict(sorted(Counter(best[x] for x in todo).items()))}), flush=True)
    records, stopped = [], False
    for i, (smi, ad) in enumerate(todo):
        for model in atlas_lib.MODELS:
            if time.monotonic() - t0 > a.max_seconds:
                stopped = True; break
            rec, body = atlas_lib.query_structure(smi, ad, model)
            if body is not None:
                path = out/store_name(smi, ad, model); path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(gzip.compress(body, 6)); rec['file'] = str(path.relative_to(out))
            records.append(rec); time.sleep(a.delay)
        if stopped:
            break
        if i % 500 == 0:
            print(json.dumps({'done': i+1, 'of': len(todo), 'elapsed_s': round(time.monotonic()-t0), 'status': dict(Counter(r.get('status') for r in records))}), flush=True)
    receipt = {'scope': 'per-structure atlas retrieval for the V39s top-25 candidates; no scoring', 'endpoint': '/api/query_smiles (iceberg-atlas-webui, MIT)',
               'models': list(atlas_lib.MODELS), 'structures_planned': len(todo), 'stopped_by_time': stopped,
               'status': dict(Counter(r.get('status') for r in records)),
               'per_model': {m: dict(Counter(r.get('status') for r in records if r['model'] == m)) for m in atlas_lib.MODELS},
               'seconds': round(time.monotonic()-t0, 1), 'finished_utc': datetime.now(timezone.utc).isoformat(),
               'provenance': 'ICEBERG 2.1 trained on NIST23 (authors); GLACIER beta, training data not stated; licensed NIST structures are not served (403)',
               'owner_exception': 'ICEBERG atlas: host ruling relayed 04-12 (retrieval code included); GLACIER atlas: owner 05-12, owner responsibility',
               'source_sha256': {n: hashlib.sha256((Path(__file__).parent/n).read_bytes()).hexdigest() for n in ('atlas_lib.py', 'atlas_fetch.py', 'atlas_pilot.py')},
               'pandas_imported': 'pandas' in sys.modules, 'official_submission': False, 'files': records}
    (out/'atlas_receipt.json').write_text(json.dumps(receipt, indent=0))
    print(json.dumps({k: v for k, v in receipt.items() if k != 'files'}), flush=True)


if __name__ == '__main__':
    main()
