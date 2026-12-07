"""Make casmi_final_dump.py: the V39s driver plus an optional per-candidate E5 dump (Claude, 6 December 2026).

Why: the joint-matrix arms (E1S, E2; PREREG_P1_P3.md) re-rank the E5 candidate frame that prepare_e5_full.py builds
on the harness. To run an arm on Kaggle, the driver has to write that same frame for the test views. This patch adds
only that dump. With --e5-dump unset, the patched driver behaves exactly like the source driver (the existing
submission.csv / molecule_detail.jsonl / audit are untouched either way).

Dump, one row per driver record (before any dedup), inside the E5_specR4 branch, columns as in prepare_e5_full.py:
* molecule_id, ci (record index), cand_key (= record key, the harness cand_key), cand_smiles (= record smiles, the
  harness cand_smiles), output_smiles, expansion;
* every feature of the five rankers (union of their features.json), as the rankers saw them (after the fp_mlp mix);
* _sP/_sB/_sS/_sR4b/_sR4s (raw ranker scores) and _z* (per-view z, ddof 0, +1e-9, the driver's _zn = the harness);
* pop_e1 (= pop), _e5 (score before BIO5), baseline (= _e5 + M1-only BIO5 delta, the harness add_m1 at bio5_w),
  prod (the production score after M1+M2+M3, i.e. the order V39s submits).
Source pinned by sha256 (V39z cell 0 casmi_final.py, cec8cb82...). Usage: python3 patch_driver.py SRC DST
"""
import hashlib, sys
from pathlib import Path

SRC, DST = Path(sys.argv[1]), Path(sys.argv[2])
src = SRC.read_text()
assert hashlib.sha256(src.encode()).hexdigest().startswith('cec8cb82094c4d74'), 'unexpected driver source'


def sub(old, new, count=1):
    global src
    assert src.count(old) == count, (old[:80], src.count(old))
    src = src.replace(old, new)


I24, I28, I32, I36 = ' ' * 24, ' ' * 28, ' ' * 32, ' ' * 36
# 1. option
sub("    ap.add_argument('--bio5-w', type=float,",
    "    ap.add_argument('--e5-dump', type=Path, default=None, help='arm deploy: write the per-candidate E5 frame (parquet) here')\n"
    "    ap.add_argument('--bio5-w', type=float,")
# 2. keep _e5 and the M1-only delta
sub(I24 + "if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc):\n",
    I24 + "_e5_pre = np.asarray(score, np.float64).copy(); _bm1 = np.zeros(len(records), dtype=np.float64)   # e5 dump\n"
    + I24 + "if a.bio5_w > 0.0 and (bio5_m1_km or bio5_m2_sc or bio5_m3_sc):\n")
sub(I36 + "_d_tot += a.bio5_w * _r1 * _c1\n",
    I36 + "_d_tot += a.bio5_w * _r1 * _c1\n" + I36 + "_bm1[int(_ci)] = a.bio5_w * _r1 * _c1   # e5 dump: M1 only (harness add_m1)\n")
# 3. the dump, right after the BIO5 block, still inside the E5 branch
sub(I28 + "score = score + _bdelta\n",
    I28 + "score = score + _bdelta\n"
    + I24 + "if a.e5_dump is not None:\n"
    + I28 + "assert e5_r4b_models and e5_r4s_models, 'e5 dump needs the E5_specR4 rankers'\n"
    + I28 + "_dc = sorted(set(cfg['features']) | set(h2b_bal_feats) | set(h2b_nc_feats) | set(e5_r4b_feats) | set(e5_r4s_feats))\n"
    + I28 + "_sc = {'P': rank, 'B': _rb, 'S': _rn, 'R4b': _r4b, 'R4s': _r4s}\n"
    + I28 + "_d = {'molecule_id': [mid] * len(records), 'ci': np.arange(len(records), dtype=np.int32), 'cand_key': keys,\n"
    + I28 + "      'cand_smiles': [r['smiles'] for r in records], 'output_smiles': [r['output_smiles'] for r in records], 'expansion': isexp}\n"
    + I28 + "_d.update({c: np.asarray(panel[c], np.float32) for c in _dc})\n"
    + I28 + "for _k, _v in _sc.items():\n"
    + I32 + "_d['_s' + _k] = np.asarray(_v, np.float64); _d['_z' + _k] = np.asarray(_zn(np.asarray(_v, np.float64)), np.float64)\n"
    + I28 + "_d.update({'pop_e1': np.asarray(pop, np.float64), '_e5': _e5_pre, 'baseline': _e5_pre + _bm1, 'prod': np.asarray(score, np.float64)})\n"
    + I28 + "E5DUMP.append(pl.DataFrame(_d))\n")
# 4. list + write at the end
sub("    tmp = a.out/'submission.pending.csv'; written = 0;",
    "    E5DUMP = []\n    tmp = a.out/'submission.pending.csv'; written = 0;")
sub("    engine.close(); detail.close()\n",
    "    engine.close(); detail.close()\n"
    "    if a.e5_dump is not None:\n"
    "        pl.concat(E5DUMP, how='vertical_relaxed').write_parquet(a.e5_dump); log(stage='e5_dump', views=len(E5DUMP), path=str(a.e5_dump))\n")
DST.write_text(src)
print(hashlib.sha256(src.encode()).hexdigest())
