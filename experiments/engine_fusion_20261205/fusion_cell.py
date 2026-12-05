"""Engine-2 fusion inside the submission notebook (Claude, 05-12; pre-registered rule 7804457; issue #15).

After the main driver has written submission.csv, molecule_detail.jsonl and submission_audit.json into OUT, call
    fuse_bundle(OUT, eng2_csv, eng2_audit)
It rewrites those three files in place (the driver's originals are kept as *.main.*):
  score(key) = 1/(K + r_main) + W2/(K + r_eng2), K = 3, W2 = 0.6 (fixed; fuse_rrf.fuse), top 25 distinct metric keys,
  key = InChIKey[:14] of the tautomer-canonical, stereo-stripped molecule: the canonical guard's exact formula
  (submit_own.audit_kernel_output), so `output_metric_keys_unique` and `output_detail_matches_csv` hold by construction.
The SMILES of a key is the main engine's when the main list has that key, else engine 2's.
Any inconsistency raises (no silent fallback). The cell logs `"stage": "engine_fusion"`, never `"stage": "done"`,
because the guard reads the driver's last done record.
"""
from __future__ import annotations
import csv, hashlib, json, shutil
from pathlib import Path

K, W2, N = 3.0, 0.6, 25
_TAUT = None


def metric_key(smiles: str):
    global _TAUT
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    if _TAUT is None:
        _TAUT = rdMolStandardize.TautomerEnumerator()
    mol = Chem.MolFromSmiles(smiles) if smiles else None
    if mol is None:
        return None
    Chem.RemoveStereochemistry(mol)
    mol = _TAUT.Canonicalize(mol)
    key = Chem.MolToInchiKey(mol)
    return key[:14] if key else None


def _read_csv(path: Path) -> dict[str, list[str]]:
    with path.open('r', encoding='utf-8-sig', newline='') as fh:
        rd = csv.DictReader(fh)
        assert rd.fieldnames == ['molecule_id', 'smiles'], f'unexpected header in {path}: {rd.fieldnames}'
        out = {}
        for row in rd:
            mid = row['molecule_id']; assert mid and mid not in out, f'duplicate/empty molecule_id {mid!r} in {path}'
            out[mid] = [s for s in (row['smiles'] or '').split(';') if s.strip()]
    return out


def fuse_lists(main: list[str], eng2: list[str], cache: dict) -> tuple[list[str], list[str], dict]:
    """Return (smiles, keys, info) for one molecule; pure RRF on first occurrences of each metric key."""
    def ranks(lst):
        r = {}
        for i, s in enumerate(lst, start=1):
            if s not in cache:
                cache[s] = metric_key(s)
            k = cache[s]
            if k and k not in r:
                r[k] = (i, s)
        return r
    a, b = ranks(main), ranks(eng2); big = 10**9
    def score(k):
        sc = (1.0/(K + a[k][0]) if k in a else 0.0) + (W2/(K + b[k][0]) if k in b else 0.0)
        return (-sc, a[k][0] if k in a else big, b[k][0] if k in b else big, k)
    keys = sorted(set(a) | set(b), key=score)[:N]
    smiles = [a[k][1] if k in a else b[k][1] for k in keys]
    return smiles, keys, {'eng2_only': sum(1 for k in keys if k not in a), 'rank1_eng2_only': bool(keys) and keys[0] not in a}


def fuse_bundle(out: Path, eng2_csv: Path, eng2_audit: dict | None = None) -> dict:
    out = Path(out); sub, det, aud = out/'submission.csv', out/'molecule_detail.jsonl', out/'submission_audit.json'
    for p in (sub, det, aud, eng2_csv):
        assert Path(p).is_file(), f'missing {p}'
    audit = json.loads(aud.read_text(encoding='utf-8'))
    assert audit.get('status') == 'passed', 'main driver did not pass; fusion refuses to run'
    main_sha = hashlib.sha256(sub.read_bytes()).hexdigest(); assert audit.get('submission_sha256') == main_sha, 'main audit/csv mismatch'
    M, E = _read_csv(sub), _read_csv(Path(eng2_csv))
    assert set(M) == set(E), f'molecule sets differ: main {len(M)} vs engine2 {len(E)}'
    detail = {}
    for line in det.read_text(encoding='utf-8').splitlines():
        if line.strip():
            row = json.loads(line); detail[row['molecule_id']] = row
    assert set(detail) == set(M), 'molecule_detail does not cover the main submission'
    for p in (sub, det, aud):
        shutil.copyfile(p, p.with_name(p.stem + '.main' + p.suffix))
    cache, rows, n_eng2_only, n_rank1_eng2, short = {}, [], 0, 0, 0
    for mid in M:   # keep the main CSV's row order
        smiles, keys, info = fuse_lists(M[mid], E[mid], cache)
        assert 1 <= len(smiles) <= N and all(keys) and len(set(keys)) == len(keys), f'bad fused list for {mid}'
        short += len(smiles) < N; n_eng2_only += info['eng2_only']; n_rank1_eng2 += info['rank1_eng2_only']
        rows.append((mid, smiles)); detail[mid] = {**detail[mid], 'smiles': smiles, 'keys': keys,
                                                    'fusion': {'eng2_only': info['eng2_only'], 'rank1_eng2_only': info['rank1_eng2_only']}}
    tmp = sub.with_name('submission.fused.tmp')
    with tmp.open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(['molecule_id', 'smiles'])
        for mid, smiles in rows:
            w.writerow([mid, ';'.join(smiles)])
    tmp.replace(sub)
    with det.open('w', encoding='utf-8') as fh:
        for mid, _ in rows:
            fh.write(json.dumps(detail[mid], ensure_ascii=False) + '\n')
    new_sha = hashlib.sha256(sub.read_bytes()).hexdigest()
    fusion = {'rule': 'RRF 1/(3+r_main)+0.6/(3+r_eng2), top-25 distinct guard metric keys', 'prereg': '7804457',
              'molecules': len(rows), 'short_lists': short, 'eng2_only_slots': n_eng2_only, 'rank1_from_eng2_only': n_rank1_eng2,
              'main_submission_sha256': main_sha, 'eng2_csv_sha256': hashlib.sha256(Path(eng2_csv).read_bytes()).hexdigest(),
              'fusion_cell_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    audit.update(submission_sha256=new_sha, engine2=eng2_audit or {}, fusion=fusion)
    if 'molecule_detail_sha256' in audit:
        audit['molecule_detail_sha256'] = hashlib.sha256(det.read_bytes()).hexdigest()
    aud.write_text(json.dumps(audit, indent=1, default=str), encoding='utf-8')
    print(json.dumps({'stage': 'engine_fusion', **{k: v for k, v in fusion.items() if not k.endswith('sha256')}, 'submission_sha256': new_sha}), flush=True)
    return fusion
