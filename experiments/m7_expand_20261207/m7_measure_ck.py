"""M7 read 1 with checkpoints (Claude, 8 December 2026).

The registered read (PREREG_TRACKB.md, addendum TB-M7, read 1) is `m7_expand.py measure`. Two runs of it on node2 ended
without a report (node2 reboot 08-12 06:20Z; SIGSTOP 07:20Z and power cycle 21:37Z), because cmd_measure keeps every
intermediate result in memory until its last line. Owner, 08-12: "plan de m7_expand opnieuw in ... verbeter het protocol
met meer checkpoints voor minder tijdsverlies als er weer iets gebeurt".

This script computes the same report from the same definitions: the windows, the metric key and the report keys are those
of m7_expand.py, which is imported and not changed. It runs in four stages, and each stage leaves a checkpoint under --ck:
  prep     in-window products per panel key (inwin.parquet) and the unique in-window SMILES in chunks (todo.parquet)
  keys     metric key per SMILES: one small parquet plus a receipt per chunk. A rerun skips every chunk whose receipt and
           sha256 match, so a crash costs at most the chunks that were in flight.
  pubchem  which in-window standard IK14 occur in the own PubChem pool (in_pubchem.parquet), one PubChem file at a time
  report   the JSON report, with the keys of m7_expand.cmd_measure
Differences from cmd_measure. None of them changes the definition of the read:
  * The representative row per standard IK14 is the first row in shard order. cmd_measure keeps any row; rows that share a
    standard IK14 differ in stereo or isotopes only, and the metric key strips stereo.
  * "Not in PubChem" is an anti-join on the standard IK14, instead of is_in() against a series of about 105.9M values.
    The log of the lost runs shows that they had reached that is_in() line.
  * Metric keys are joined on the SMILES instead of mapped with replace_strict.
  * The pool uses spawn (as cmd_expand does), not fork.
--smoke N restricts the panel to its first N keys. It is a code test: use a separate --ck and --out, and do not read the
numbers of a smoke report.

Usage: python3 m7_measure_ck.py --products step1s --panel in/pubchem_coverage_per_identity.parquet
       --pubchem "/mnt/pmem1/casmi26/data/pubchem_own/out/pubchem_own_*.parquet" --ck ck_v2/measure --out measure_step1s.json
       [--workers 24] [--chunk-size 2000] [--smoke 0]
Polars/Arrow only, no pandas. RDKit 2026.03.3 required.
"""
import argparse, glob, json, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import m7_expand as M   # noqa: E402  (definitions of the read: metric_key_of, _mk_of_smiles, sha_file, code_sha)

PPM = 1e-5    # +-10 ppm, as in cmd_measure
SEED = 20261208


def ts():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def say(**kw):
    print(json.dumps({'ts': ts(), **kw}), flush=True)


def _fsync(p):
    fd = os.open(p, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_parquet(df, dest):
    tmp = Path(str(dest) + '.tmp')
    df.write_parquet(tmp, compression='zstd')
    _fsync(tmp)
    os.replace(tmp, dest)


def atomic_json(obj, dest):
    tmp = Path(str(dest) + '.jtmp')
    with open(tmp, 'w') as f:
        f.write(json.dumps(obj, indent=1))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, dest)


def read_json(p):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return None


def self_sha():
    return M.sha_file(__file__)


# ---------------------------------------------------------------- stage 1: prep
def stage_prep(a, ck):
    import numpy as np, polars as pl
    rec = read_json(ck / 'prep.json')
    if rec and (ck / 'inwin.parquet').exists() and (ck / 'todo.parquet').exists() and \
            rec.get('inwin_sha256') == M.sha_file(ck / 'inwin.parquet') and rec.get('todo_sha256') == M.sha_file(ck / 'todo.parquet'):
        say(stage='prep', reused=True, **{k: rec[k] for k in ('products_unique_ik14', 'inwin_rows', 'todo_smiles', 'chunks')})
        return rec
    t = time.monotonic()
    panel = pl.read_parquet(a.panel)
    if a.smoke:
        panel = panel.head(a.smoke)
    shards = sorted(glob.glob(str(Path(a.products) / 'shard-*.parquet')))
    prod = (pl.scan_parquet(shards).select('isomeric_smiles', 'ik14_std', 'exact_mass')
            .unique('ik14_std', keep='first', maintain_order=True).collect().sort('exact_mass', maintain_order=True))
    m = prod['exact_mass'].to_numpy()
    parts = []
    for key, qm in zip(panel['key'].to_list(), panel['query_mass'].to_list()):
        lo, hi = int(np.searchsorted(m, qm * (1 - PPM))), int(np.searchsorted(m, qm * (1 + PPM), 'right'))
        if hi > lo:
            parts.append(prod.slice(lo, hi - lo).with_columns(pl.lit(key).alias('panel_key')))
    inwin = pl.concat(parts).rechunk() if parts else prod.clear().with_columns(pl.lit('').alias('panel_key'))
    smiles = inwin['isomeric_smiles'].unique().sort().to_list()
    order = np.random.default_rng(SEED).permutation(len(smiles))   # mixes light and heavy molecules over the chunks
    todo = pl.DataFrame({'isomeric_smiles': [smiles[i] for i in order],
                         'chunk': (np.arange(len(smiles)) // a.chunk_size).astype(np.int32)},
                        schema={'isomeric_smiles': pl.String, 'chunk': pl.Int32})
    atomic_parquet(inwin, ck / 'inwin.parquet')
    atomic_parquet(todo, ck / 'todo.parquet')
    rec = {'products_unique_ik14': prod.height, 'panel': panel.height, 'inwin_rows': inwin.height, 'todo_smiles': len(smiles),
           'chunks': int(todo['chunk'].max()) + 1 if len(smiles) else 0, 'chunk_size': a.chunk_size,
           'inwin_sha256': M.sha_file(ck / 'inwin.parquet'), 'todo_sha256': M.sha_file(ck / 'todo.parquet'),
           'seconds': round(time.monotonic() - t, 1), 'written': ts()}
    atomic_json(rec, ck / 'prep.json')
    say(stage='prep', reused=False, **{k: rec[k] for k in ('products_unique_ik14', 'inwin_rows', 'todo_smiles', 'chunks', 'seconds')})
    return rec


# ---------------------------------------------------------------- stage 2: metric keys, one checkpoint per chunk
def _chunk_paths(ck, cid):
    d = Path(ck) / 'keys'
    return d / f'mk-{cid:05d}.parquet', d / f'mk-{cid:05d}.json'


def _chunk_done(ck, cid):
    dest, rec_p = _chunk_paths(ck, cid)
    rec = read_json(rec_p)
    return bool(rec) and dest.exists() and rec.get('sha256') == M.sha_file(dest)


def _do_chunk(job):
    cid, smiles, ck = job
    import polars as pl
    dest, rec_p = _chunk_paths(ck, cid)
    t = time.monotonic()
    out = [M._mk_of_smiles(s) for s in smiles]
    df = pl.DataFrame({'isomeric_smiles': [o[0] for o in out], 'metric_key': [o[1] for o in out]},
                      schema={'isomeric_smiles': pl.String, 'metric_key': pl.String})
    atomic_parquet(df, dest)
    rec = {'chunk': cid, 'smiles': len(smiles), 'null_keys': int(df['metric_key'].null_count()), 'sha256': M.sha_file(dest),
           'seconds': round(time.monotonic() - t, 1), 'written': ts()}
    atomic_json(rec, rec_p)
    return rec


def stage_keys(a, ck, prep):
    import polars as pl
    from multiprocessing import get_context
    (ck / 'keys').mkdir(exist_ok=True)
    todo = pl.read_parquet(ck / 'todo.parquet')
    groups = todo.group_by('chunk', maintain_order=True).agg(pl.col('isomeric_smiles'))
    chunks = dict(zip(groups['chunk'].to_list(), groups['isomeric_smiles'].to_list()))
    pending = [c for c in sorted(chunks) if not _chunk_done(ck, c)]
    say(stage='keys', chunks=len(chunks), reused=len(chunks) - len(pending), pending=len(pending), workers=a.workers)
    if pending:
        os.environ['POLARS_MAX_THREADS'] = '1'   # for the spawned workers; the parent's pool already exists
        t = time.monotonic()
        done = 0
        with get_context('spawn').Pool(a.workers, maxtasksperchild=25) as p:
            for rec in p.imap_unordered(_do_chunk, [(c, chunks[c], str(ck)) for c in pending]):
                done += 1
                el = time.monotonic() - t
                prog = {'stage': 'keys', 'done': len(chunks) - len(pending) + done, 'of': len(chunks), 'elapsed_s': round(el),
                        'eta_s': round(el / done * (len(pending) - done)), 'last': rec}
                atomic_json(dict(prog, ts=ts()), ck / 'progress.json')
                say(**prog)
    missing = [c for c in sorted(chunks) if not _chunk_done(ck, c)]
    if missing:
        raise SystemExit(f'keys: {len(missing)} chunks not written, first {missing[:5]}')


# ---------------------------------------------------------------- stage 3: PubChem membership of the in-window IK14
def stage_pubchem(a, ck):
    import polars as pl
    rec = read_json(ck / 'pubchem.json')
    if rec and (ck / 'in_pubchem.parquet').exists() and rec.get('sha256') == M.sha_file(ck / 'in_pubchem.parquet'):
        say(stage='pubchem', reused=True, present=rec['present'])
        return
    t = time.monotonic()
    keys = pl.read_parquet(ck / 'inwin.parquet', columns=['ik14_std']).filter(pl.col('ik14_std').is_not_null()).unique()
    files = sorted(glob.glob(a.pubchem))
    if not files:
        raise SystemExit(f'pubchem: no file matches {a.pubchem}')
    hits, selfcheck = [], None
    for i, f in enumerate(files):
        h = (pl.scan_parquet(f).select(pl.col('ik14').alias('ik14_std')).join(keys.lazy(), on='ik14_std', how='semi')
             .unique().collect())
        if i == 0:   # independent check of the join on the first file: plain Python set membership
            s = set(pl.read_parquet(f, columns=['ik14'])['ik14'].to_list())
            ref = {k for k in keys['ik14_std'].to_list() if k in s}
            selfcheck = ref == set(h['ik14_std'].to_list())
            if not selfcheck:
                raise SystemExit('pubchem: semi-join differs from set membership on the first file')
        hits.append(h)
        say(stage='pubchem', file=f'{i + 1}/{len(files)}', hits=h.height, elapsed_s=round(time.monotonic() - t))
    present = pl.concat(hits).unique().sort('ik14_std')
    atomic_parquet(present, ck / 'in_pubchem.parquet')
    atomic_json({'files': len(files), 'glob': a.pubchem, 'inwin_ik14': keys.height, 'present': present.height,
                 'selfcheck_first_file': selfcheck, 'sha256': M.sha_file(ck / 'in_pubchem.parquet'),
                 'seconds': round(time.monotonic() - t, 1), 'written': ts()}, ck / 'pubchem.json')
    say(stage='pubchem', reused=False, present=present.height)


# ---------------------------------------------------------------- stage 4: report (keys of m7_expand.cmd_measure)
def stage_report(a, ck, prep, binding):
    import numpy as np, polars as pl
    panel = pl.read_parquet(a.panel)
    if a.smoke:
        panel = panel.head(a.smoke)
    inwin = pl.read_parquet(ck / 'inwin.parquet')
    mk = pl.read_parquet(sorted(glob.glob(str(ck / 'keys' / 'mk-*.parquet'))))
    todo = pl.read_parquet(ck / 'todo.parquet')
    if mk.height != todo.height or mk['isomeric_smiles'].n_unique() != todo.height or \
            todo.join(mk, on='isomeric_smiles', how='anti').height:
        raise SystemExit(f'report: metric-key table ({mk.height} rows) does not cover the todo list ({todo.height})')
    inwin = inwin.join(mk, on='isomeric_smiles', how='left')
    hit = inwin.filter((pl.col('metric_key') == pl.col('panel_key')) | (pl.col('ik14_std') == pl.col('panel_key')))
    hit_keys = set(hit['panel_key'].to_list())
    present = pl.read_parquet(ck / 'in_pubchem.parquet')
    novel = inwin.filter(pl.col('ik14_std').is_not_null()).join(present, on='ik14_std', how='anti')
    counts = inwin.group_by('panel_key').len()
    nov_counts = novel.group_by('panel_key').len()
    cnt = dict(zip(counts['panel_key'].to_list(), counts['len'].to_list()))
    ncnt = dict(zip(nov_counts['panel_key'].to_list(), nov_counts['len'].to_list()))
    absent = panel.filter(pl.col('truth_within_30ppm_floor3mDa') & ~pl.col('pubchem_raw_match_30ppm_floor3mDa'))['key'].to_list()
    q = lambda v: dict(zip(('p25', 'median', 'p75', 'p90', 'max'), np.percentile(v, [25, 50, 75, 90, 100]).round(1).tolist())) if len(v) else None
    allk = panel['key'].to_list()
    prod_man = Path(a.products) / 'manifest.json'
    rep = {'products_unique_ik14': prep['products_unique_ik14'], 'panel': panel.height,
           'recovered_all': len(hit_keys), 'recovered_absent_from_pubchem': len(set(absent) & hit_keys),
           'absent_from_pubchem': len(absent), 'recovered_keys_absent': sorted(set(absent) & hit_keys),
           'window10ppm_products': q([cnt.get(k, 0) for k in allk]),
           'window10ppm_products_not_in_pubchem': q([ncnt.get(k, 0) for k in allk]),
           'window10ppm_pubchem_reference': q(panel['pubchem_candidate_count_10ppm'].to_list()),
           'products_dir_manifest_sha256': M.sha_file(prod_man) if prod_man.exists() else None,
           'code_sha256': M.code_sha(),
           'checkpointed': {'script': 'm7_measure_ck.py', 'script_sha256': self_sha(), 'binding': binding, 'smoke': a.smoke,
                            'inwin_rows': inwin.height, 'todo_smiles': todo.height, 'null_metric_keys': int(mk['metric_key'].null_count()),
                            'in_pubchem_ik14': present.height, 'written': ts()}}
    atomic_json(rep, a.out)
    say(stage='report', out=str(a.out), smoke=a.smoke)
    if not a.smoke:
        print(json.dumps(rep))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--products', required=True); ap.add_argument('--panel', required=True)
    ap.add_argument('--pubchem', required=True); ap.add_argument('--ck', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--workers', type=int, default=24); ap.add_argument('--chunk-size', type=int, default=2000)
    ap.add_argument('--smoke', type=int, default=0)
    a = ap.parse_args()
    M.rdkit_check()
    ck = Path(a.ck)
    ck.mkdir(parents=True, exist_ok=True)
    prod_man = Path(a.products) / 'manifest.json'
    binding = {'products_manifest_sha256': M.sha_file(prod_man) if prod_man.exists() else None, 'panel_sha256': M.sha_file(a.panel),
               'm7_expand_sha256': M.code_sha(), 'chunk_size': a.chunk_size, 'ppm': 10, 'seed': SEED, 'smoke': a.smoke}
    old = read_json(ck / 'binding.json')
    if old is not None and old != binding:
        raise SystemExit('checkpoint dir is bound to other inputs or settings; use a new --ck')
    if old is None:
        atomic_json(binding, ck / 'binding.json')
    say(stage='start', script_sha256=self_sha(), binding=binding)
    prep = stage_prep(a, ck)
    stage_keys(a, ck, prep)
    stage_pubchem(a, ck)
    stage_report(a, ck, prep, binding)


if __name__ == '__main__':
    main()
