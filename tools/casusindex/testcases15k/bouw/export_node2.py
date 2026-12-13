#!/usr/bin/env python3
"""Export of a 15,000-spectra test set (H, or U: unseen by the models) and the notebook logs for 00_index.html (12-12-2026).

The set follows from the case ids in the output of the run that is shown. Reads only: the set's files, the shard work directories and run logs, and the JEV case records (contract: jev.case/1 of
testcases15k_20261212/jev/records.py). Writes only to --out (a RAM disk). Rerun it at any time; each case gets the most complete
log that exists: input -> Stage 5 list (preliminary) -> final lists -> full JEV record.

Output (plain scripts, because a file:// page may not use fetch):
  index.js        window.H_INDEX(<base64 gzip json>)   one compact row per molecule, with its spectra
  cases/NNN.js    window.H_CHUNK("NNN", <base64 gzip json>)   25 cases per file
"""
import argparse
import base64
import datetime as dt
import glob
import gzip
import hashlib
import json
import os
import re
import sys
import time
from multiprocessing import get_context
from pathlib import Path

N = Path('/media/knight2/claude-data/knight1/testcases15k_20261212')
# one directory per run; its name is the run's name. The copies on disk are used when the RAM disk no longer has the run
RUNS = ['/dev/shm/testcases15k*/runs/*', str(N / 'runs/*'), str(N / 'archive_*/runs_/*')]
OWN = Path('/dev/shm/index15k_20261212')
# list file per notebook version. V39cu is computed from the V39cp run (only the last ordering step differs): testcases15k_20261212/v39cu_lists.py
FILES = {'V39cp': 'molecule_detail.jsonl', 'V39cq': 'molecule_detail_v39cq.jsonl', 'V39cu': 'molecule_detail_v39cu.jsonl', 'production': 'pre_compose_lists.jsonl'}
# Verdict per run. A run that is not listed here is shown as 'niet bevestigd' until its masking has been confirmed on the bus.
VERDICT = {'V39cp_v2': ('ongeldig', 'De invoer had een lek: training_candidate_catalog.parquet bevatte alle 5.000 antwoorden. De waarheid zat daardoor altijd in de '
                                    'kandidatenpool en de rangen zijn te hoog. De run is op 12-12 om 08:52Z gestopt; een nieuwe run met beter masker volgt.', 'bus #2640'),
           'V39cp_v2_U': ('geldig', 'De lekscan vond geen antwoord terug in de bibliotheken, referenties en trainingscatalogus, en geen actief model is op deze moleculen getraind.', 'bus #2641 en #2644')}
# Test sets, by case-id prefix: shards directory, mask receipt, and the warning on the page (facts from each set's receipt and builder)
SETS = {
    'H5K': {'set': 'H', 'shards': Path('/dev/shm/testcases15k/shards20'), 'mask': 'mask_receipt.json',
            'kop': 'Lees de MRR hier niet als leaderboardscore.',
            'tekst': 'De antwoorden zijn uit de bibliotheken gehaald, maar de cases komen uit de trainingsdata en slechts 4 van de 5.000 moleculen stonden op de uitsluitingslijst van '
                     'FPNet v7. De uitkomst is dus te gunstig. Gebruik de cijfers om cases en stappen te vergelijken.'},
    'U5K': {'set': 'U', 'shards': Path('/dev/shm/testcases15k/shardsU'), 'mask': 'mask_receipt_U_r2.json',
            'kop': 'Deze set is ongezien door de modellen.',
            'tekst': 'Geen actief model van de V39cp- en V39cq-keten is op deze moleculen getraind. Eén rest blijft: FPNet v7 koos zijn checkpoint op spectra uit dit deel. '
                     'De moleculen komen wel uit de trainingsdata van de wedstrijd, dus de MRR is geen voorspelling van de leaderboardscore.'},
}
# Set V (prefix V1K) is left out on purpose: PREREG_ZOO_Z4_U A4.4 allows no scores, bins or documents of V before its single read.
RESERVED = {'U': {f'shard_{i:02d}' for i in range(35, 45)}}      # U-vast, PREREG_ZOO_Z4_U A1.1: shut until the final models are frozen
PER_FILE = 25
NPK = 40

_mk = None


def _init():
    global _mk
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdDepictor
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    rdDepictor.SetPreferCoordGen(False)
    _mk = (Chem, rdDepictor, rdMolStandardize.TautomerEnumerator(), {})


def first_id(run_dir):
    """Case id on the first complete line of any shard's output, or None: tells which test set a run belongs to."""
    for p in sorted(run_dir.glob('shard_*/work/molecule_detail.jsonl')):
        line = p.open(encoding='utf-8').readline()
        if line.endswith('\n'):
            return str(json.loads(line)['molecule_id'])


def closed(set_name, ik14):
    """Set U, FPNet v7 check classes 1 and 2: kept shut until the final choice, so one untouched test remains (bus #2643; confirmed by the owner 12-12-2026)."""
    return set_name == 'U' and int.from_bytes(hashlib.sha256((ik14 + 'fpval').encode()).digest()[:8], 'big') % 100 in (1, 2)


def open_shards(run_dir, S, dst):
    """Copies of the finished shards' test.parquet with the open cases only, so the preliminary JEV weights never see a closed case."""
    import polars as pl
    lab = pl.read_parquet(N / f"{S['set']}/{S['set']}_labels.parquet", columns=['molecule_id', 'inchikey14_raw'])
    ok = [m for m, k in lab.iter_rows() if not closed(S['set'], k)]
    for d in S['shards'].glob('shard_*'):
        if d.name not in RESERVED.get(S['set'], ()) and (run_dir / d.name / 'work/runner_receipt.json').exists():
            (dst / d.name).mkdir(parents=True, exist_ok=True)
            pl.read_parquet(d / 'test.parquet').filter(pl.col('molecule_id').is_in(ok)).write_parquet(dst / d.name / 'test.parquet')
            pl.read_csv(d / 'sample_submission.csv', infer_schema=False).filter(pl.nth(0).is_in(ok)).write_csv(dst / d.name / 'sample_submission.csv')


def pick_run(name=None):
    """The run to show: the newest one with output that is not known to be invalid, else the invalid one."""
    runs = []
    for d in (Path(x) for g in RUNS for x in sorted(glob.glob(g))):
        c = first_id(d)
        if c and name in (None, d.name) and d.name not in {r.name for r in runs}:
            if not any(int(x.name[6:]) < 35 for x in d.glob('shard_[0-9][0-9]')):      # benchmark runs on shards 35-44 hold closed cases only
                print(f'overgeslagen: run {d.name} heeft geen open cases', file=sys.stderr)
            elif c.split('_')[0] in SETS:
                runs.append(d)
            else:
                print(f"overgeslagen: run {d.name}, testset {c.split('_')[0]} staat niet in SETS", file=sys.stderr)
    assert runs, f'geen run gevonden met uitvoer en een bekende testset (gevraagd: {name})'
    good = [d for d in runs if VERDICT.get(d.name, ('',))[0] != 'ongeldig']
    return max(good or runs, key=lambda d: d.stat().st_mtime)


def metric_key(smiles):
    """Same definition as build_hidden_h5000.py: stereo removed, canonical tautomer, first InChIKey block."""
    Chem, _, taut, cache = _mk
    if smiles not in cache:
        m, key = Chem.MolFromSmiles(smiles), None
        if m is not None:
            try:
                Chem.RemoveStereochemistry(m)
                key = (Chem.MolToInchiKey(taut.Canonicalize(m)) or '')[:14] or None
            except Exception:
                key = None
        cache[smiles] = key
    return cache[smiles]


def heavy(smiles):
    m = _mk[0].MolFromSmiles(smiles)
    return None if m is None else tuple(sorted(a.GetAtomicNum() for a in m.GetAtoms() if a.GetAtomicNum() > 1))


def describe(smiles):
    """[formula, exact mass, drawing]; drawing = 'x y label|...;a b order|...' (RDKit 2D coordinates, stereo not drawn)."""
    from rdkit.Chem.Descriptors import ExactMolWt
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    Chem, dep, _, _ = _mk
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return [None, None, None]
    f, w = CalcMolFormula(m), round(ExactMolWt(m), 4)
    try:
        Chem.Kekulize(m, clearAromaticFlags=True)
        dep.Compute2DCoords(m)
        c = m.GetConformer()
        at = []
        for a in m.GetAtoms():
            p, q, h = c.GetAtomPosition(a.GetIdx()), a.GetFormalCharge(), a.GetTotalNumHs()
            lab = ''
            if a.GetSymbol() != 'C' or q or a.GetDegree() == 0 or a.GetIsotope() or a.GetNumRadicalElectrons():
                lab = (str(a.GetIsotope()) if a.GetIsotope() else '') + a.GetSymbol() + ('' if not h else 'H' + (str(h) if h > 1 else ''))
                lab += '' if not q else ('+' if q > 0 else '-') if abs(q) == 1 else f'{abs(q)}{"+" if q > 0 else "-"}'
            at.append(f'{round(p.x * 20)} {round(-p.y * 20)} {lab}'.rstrip())
        bo = [f'{b.GetBeginAtomIdx()} {b.GetEndAtomIdx()} {int(b.GetBondTypeAsDouble())}' for b in m.GetBonds()]
        return [f, w, '|'.join(at) + ';' + '|'.join(bo)]
    except Exception:
        return [f, w, None]


def truth_rank(smis, tkey, theavy):
    """Rank of the truth in a list, or None. Only candidates with the truth's heavy atoms can share its metric key."""
    for i, s in enumerate(smis):
        if heavy(s) == theavy and metric_key(s) == tkey:
            return i + 1
    return None


def work_one(job):
    """One case: ranks for every list, drawings for every candidate, slimmed full records."""
    c, lists, recs = job
    th = heavy(c['t']['s'])
    f, w, d = describe(c['t']['s'])
    c['t'].update(f=f, m=w, d=d)
    ranks, cand = {}, {}
    c['l'] = {}
    for name, (smis, keys) in lists.items():
        ranks[name] = truth_rank(smis, c['t']['k'], th)
        c['l'][name] = keys
        for s, k in zip(smis, keys):
            if k not in cand:
                a = describe(s)
                cand[k] = {'s': s, 'f': a[0], 'm': a[1], 'd': a[2]}
    c['r'] = {}
    for v, r in recs.items():
        for x in r['candidates']:
            e = cand.setdefault(x['key'], {})
            if 'd' not in e:
                a = describe(x['smiles'])
                e.update(s=x['smiles'], f=a[0], m=a[1], d=a[2])
            if 'ch' not in e:
                e.update(ch=x['channels'], zs=x['zoo_score'], zr=x['rank_zoo'], dem=int(x['demote']), why=x['reason'], jf=x['jev_features'],
                         ru=[[q['rule_id'], int(q['ok']), q['value'], q['feature'], q['explanation']] for q in x['rules']])
        t = r['truth'] or {}
        c['l'][v] = [x['key'] for x in r['candidates']]
        c['chk'] = c.get('chk', 0) + sum(ranks[k] != n for k, n in (t.get('rank') or {}).items() if k in ranks)
        ranks.update({k.replace(' + JEV-ranker (OOF)', ' + JEV'): n for k, n in (t.get('rank') or {}).items()})
        c['r'][v] = {'js': {x['key']: [x['rank_production'], x['jev_rank'], x['jev_score']] for x in r['candidates']},
                     'ch': r['choice'] and r['choice']['confidence'], 'pk': r['peaks'], 'jr': r['jev_ranker'], 'why': r['why'], 'notes': r['notes'],
                     'nb': r['notebook_sha256'][:16], 'pdf': r.get('_pdf')}
        c['models'], c['prov'] = r['models'], r['provenance']
        c['pool'] = {k: t.get(k) for k in ('in_pool', 'pool_rank_e5', 'pool_size')}
    c['c'], c['rk'] = cand, ranks
    return c


def pack(obj):
    return base64.b64encode(gzip.compress(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode(), 9, mtime=0)).decode()


def read_lists(path):
    """{molecule_id: (smiles, keys)}; a half-written last line of a running shard is skipped."""
    out = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            out[str(r['molecule_id'])] = (r['smiles'], r['keys'])
    return out


def audit(w):
    """Seconds per stage and the counters of the last steps, from the notebook's own audit file."""
    p = w / 'submission_audit.json'
    if not p.exists():
        return {}, {}
    a = json.loads(p.read_text())
    fin, z = a.get('finalize') or {}, (a.get('finalize') or {}).get('zoo_compose') or {}
    return ({k: round(v, 1) for k, v in (a.get('stage_timings') or {}).items() if v >= .05},
            {'moleculen': a.get('molecules'), 'wissels_rang1': fin.get('rank1_margin_swaps'), 'zoo_lijsten_gewijzigd': z.get('lists_changed'), 'zoo_van_buiten_top25': z.get('promoted_from_outside_production'),
             'rijen_pool': (a.get('funnel_counts') or {}).get('N0_raw_pool'), 'gewichten': fin.get('used_weights')})


def jev_time():
    """Seconds per case of the JEV run on the open cases, from its own log; every notebook version counts separately."""
    p = OWN / 'jev.log'
    t = p.read_text(encoding='utf-8', errors='replace') if p.exists() else ''
    got, v = re.findall(r'"cases": (\d+), "seconds": ([\d.]+)\}', t), len(set(re.findall(r'"(V39\w+)": \{\s*"notebook_mrr25"', t)))
    return {'cases': sum(int(a) for a, _ in got) * v, 'seconden': round(sum(float(b) for _, b in got), 1)} if got and v else None


def stage_log(path):
    out = []
    if path.exists():
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            if line.startswith('{') and '"stage"' in line:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                raw = json.dumps({k: v for k, v in r.items() if k != 'stage'}, ensure_ascii=False)
                out.append([r['stage'], raw if len(raw) <= 700 else raw[:700] + ' …'])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default=str(OWN / 'out'))
    ap.add_argument('--run', default=None, help='show this run instead of the newest usable one')
    ap.add_argument('--welke-run', action='store_true', help='print the run that would be shown and stop')
    ap.add_argument('--open-shards', default=None, help='write filtered test.parquet copies here and stop (for jev_voorlopig.sh)')
    ap.add_argument('--open-eindtoets', action='store_true', help='set U: also export the outcomes of classes 1 and 2 and of shards 35-44. Only once, after every choice is final')
    ap.add_argument('--procs', type=int, default=6)
    ap.add_argument('--records', action='append', default=[], help='extra glob for case_records_*.jsonl')
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    run_dir = pick_run(a.run)
    run = run_dir.name
    S = SETS[first_id(run_dir).split('_')[0]]
    if a.welke_run:
        return print(run_dir, S['set'], S['shards'])
    if a.open_shards:
        return open_shards(run_dir, S, Path(a.open_shards))
    verdict = VERDICT.get(run, ('niet bevestigd', 'Nog niet bevestigd dat het masker van deze run volledig is.', ''))
    import subprocess
    import polars as pl
    t0 = time.time()
    procs = subprocess.run(['ps', '-eo', 'args'], capture_output=True, text=True).stdout
    out = Path(a.out)
    (out / 'cases').mkdir(parents=True, exist_ok=True)
    cases = {}
    for r in pl.read_parquet(N / f"{S['set']}/{S['set']}_test.parquet").iter_rows(named=True):
        mz, it = r['ms2_mzs'], r['ms2_normalized_intensities']
        top = sorted(sorted(range(len(mz)), key=lambda i: -it[i])[:NPK])
        cases.setdefault(r['molecule_id'], {'id': r['molecule_id'], 'sp': []})['sp'].append({
            'id': r['spectrum_id'], 'a': r['adduct'], 'io': r['ionization_mode'], 'pm': round(r['precursor_mz'], 4), 'ce': r['collision_energy_ev'],
            'n': len(mz), 'bp': r['base_peak_intensity'], 'pk': [[round(mz[i], 4), round(it[i], 4)] for i in top]})
    for r in pl.read_parquet(N / f"{S['set']}/{S['set']}_labels.parquet").iter_rows(named=True):
        c = cases[r['molecule_id']]
        v = int.from_bytes(hashlib.sha256((r['inchikey14_raw'] + 'np-v4').encode()).digest()[:8], 'big') % 100
        c['b'] = 'DEV' if v < 15 else ('HOLDOUT' if v < 30 else 'TRAIN')
        assert r.get('bucket', c['b']) == c['b'], 'split wijkt af van de labels'
        c['z'] = int(closed(S['set'], r['inchikey14_raw']) and not a.open_eindtoets)
        c['t'] = {'s': r['smiles_truth'], 'k': r['metric_key']}
    receipt = json.loads((N / S['set'] / 'receipt.json').read_text())
    n_mol, n_spec = receipt.get('n_molecules') or receipt['molecules'], receipt.get('n_spectra') or receipt['spectra']
    assert len(cases) == n_mol and sum(len(c['sp']) for c in cases.values()) == n_spec and all('t' in c for c in cases.values())
    assert not any(c['b'] == 'HOLDOUT' for c in cases.values()), 'R3HOLD mag hier niet in zitten'
    for d in sorted(S['shards'].glob('shard_*')):
        for m in pl.read_parquet(d / 'test.parquet', columns=['molecule_id'])['molecule_id'].unique().to_list():
            cases[m]['sh'] = d.name
            if d.name in RESERVED.get(S['set'], ()) and not a.open_eindtoets:
                cases[m]['z'] = 1
    # notebook outputs: Stage 5 list while a shard runs, the final lists once its receipt says ok
    lists, shards, ready = {m: {} for m in cases}, [], {}
    for d in sorted(S['shards'].glob('shard_*')):
        w = run_dir / d.name / 'work'
        rc = json.loads((w / 'runner_receipt.json').read_text()) if (w / 'runner_receipt.json').exists() else None
        ids = [m for m in cases if cases[m].get('sh') == d.name]
        st = {'run': run, 'shard': d.name, 'n': len(ids), 'log': stage_log(Path(next(iter(glob.glob(f'{N.parent}/testcases15k*/runs/{run}/{d.name}/run.log')), '/nonexistent'))), 'done': 0}
        if rc and rc['status'] == 'ok':
            st.update(status='klaar', seconds=rc['seconds'], cells=rc['cells'], nb=rc['nb_sha256'][:16])
            ready.update(dict.fromkeys(ids, (w / 'runner_receipt.json').stat().st_mtime))
            st['tijd'], st['stap'] = audit(w)
            for name, fn in FILES.items():
                got = read_lists(w / fn)
                for m, x in got.items():
                    lists[m][name] = x
                st['done'] = max(st['done'], len(got))
        elif rc:
            st.update(status='fout', error=rc['status'][:300])
        else:
            got = {} if (w / 'pre_compose_lists.jsonl').exists() else read_lists(w / 'molecule_detail.jsonl')
            st.update(status='wacht' if not w.exists() else 'loopt' if f'--work {w} ' in procs else 'gestopt', done=len(got))
            for m, x in got.items():
                lists[m]['Stage 5'] = x
        shards.append(st)
    for m in cases:
        if cases[m]['z']:
            lists[m] = {}
    # full JEV records, only when they describe this run: a case of this set, written after the shard finished and with exactly this
    # run's final list. The synthetic driver test and everything marked ONGELDIG is never picked up
    recs, rec_files, other, shut = {m: {} for m in cases}, [], 0, []
    pats = [str(N / '**/case_records_V*.jsonl'), '/dev/shm/testcases15k/**/case_records_V*.jsonl',
            '/media/knight2/claude-data/knight1/analyse/case15000*/**/case_records_V*.jsonl', str(OWN / f'jev_{run}' / 'case_records_V*.jsonl'), *a.records]
    for p in sorted({x for g in pats for x in glob.glob(g, recursive=True)}, key=lambda p: ('/index15k_' not in p, os.path.getmtime(p))):      # an official run wins over the preliminary one
        if '_shard_' in os.path.basename(p) or 'synth' in p or 'ONGELDIG' in p:
            continue
        with open(p, encoding='utf-8') as fh:       # weights fitted on closed cases would leak into the open ones: refuse the whole file
            if any(cases.get(m[1], {}).get('z') for m in (re.search(r'"case_id": ?"([^"]+)"', x) for x in fh) if m):
                shut.append(p)
                continue
        n = 0
        with open(p, encoding='utf-8') as fh:
            for line in fh:
                r = json.loads(line)
                if r.get('schema') != 'jev.case/1' or r['case_id'] not in cases:
                    break
                m = r['case_id']
                if m not in ready or os.path.getmtime(p) < ready[m] or [x['key'] for x in r['candidates']] != list(lists[m].get(r['notebook'], ('', []))[1]):
                    other += 1
                    continue
                recs[m][r['notebook']] = r
                n += 1
        if n:
            rec_files.append({'file': p, 'voorlopig': '/index15k_' in p, 'cases': n, 'mtime': dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')})
    for p in glob.glob('/media/knight2/claude-data/knight1/analyse/case15000*/V*/MRR*/*.pdf'):     # MRR011_H5K_0004_V39cp.pdf
        m = re.fullmatch(r'MRR\d+_([HU]5K_\d+)_(\w+)\.pdf', os.path.basename(p))
        if m and 'ONGELDIG' not in p and m[2] in recs.get(m[1], {}):
            recs[m[1]][m[2]]['_pdf'] = p
    # Stage 5 ranks of finished shards are overwritten by the final list: keep what an earlier export saw
    keep_p = out / f'stage5_seen_{run}.json'
    keep = json.loads(keep_p.read_text()) if keep_p.exists() else {}
    ids = sorted(cases)[:a.limit or None]
    with get_context('fork').Pool(a.procs, initializer=_init) as pool:
        done = pool.map(work_one, [(cases[m], lists[m], recs[m]) for m in ids], chunksize=25)
    rows, new = [], 0
    diff = sum(c.pop('chk', 0) for c in done)      # own rank against the rank in the JEV record, same list
    for c in done:
        if c['z']:          # a closed case keeps its spectra and its mass; structure, key and formula stay on node2
            keep.pop(c['id'], None)
            c['t'] = {'m': c['t']['m'], 'k': '', 'f': ''}
        elif 'Stage 5' in c['rk']:
            keep[c['id']] = c['rk']['Stage 5']
        elif c['id'] in keep:
            c['rk']['Stage 5'] = keep[c['id']]
        lvl = 4 if c['z'] else 3 if c['r'] else 2 if any(k in c['l'] for k in FILES) else 1 if c['l'] else 0
        p = c.get('pool') or {}
        conf = next((r['ch']['value'] for r in c['r'].values() if r['ch']), None)
        rows.append([c['id'], c['b'], lvl, c.get('sh', '')[-2:], c['t']['f'], c['t']['m'], c['t']['k'], c['rk'],
                     [p.get('in_pool'), p.get('pool_rank_e5'), p.get('pool_size'), None if conf is None else round(conf, 3)],
                     [[s['id'], s['a'], s['ce'], s['pm'], s['n']] for s in c['sp']]])
    keep_p.write_text(json.dumps(keep))
    for f in (out / 'cases').glob('*.js'):         # left over from a larger set
        if int(f.stem) * PER_FILE >= len(done):
            f.unlink()
    for i in range(0, len(done), PER_FILE):
        n = f'{i // PER_FILE:03d}'
        txt = f'window.H_CHUNK("{n}","{pack(done[i:i + PER_FILE])}");\n'
        f = out / 'cases' / f'{n}.js'
        if not f.exists() or f.read_text() != txt:
            f.write_text(txt)
            new += 1
    import sys
    sys.path.insert(0, str(N))
    try:
        from jev.ruleset import describe as rule_spec
        rules = rule_spec()
    except Exception as e:
        rules = []
        print('regeltabel niet gelezen:', e)
    mask = json.loads((N / 'receipts' / S['mask']).read_text())
    if S['set'] == 'H':
        how = f"willekeurig getrokken (seed {receipt['seed']}) uit {receipt['pool_molecules']:,} moleculen. R3HOLD is niet gelezen en NIST is niet gebruikt"
    else:
        fu = receipt['funnel']
        how = (f"alle die overblijven van {fu['timstof_identities']:,} timsTOF-identiteiten: {fu['unseen_by_fpnet_v7']:,} zaten niet in de training van FPNet v7, "
               f"{n_mol:,} daarvan doorstaan ook de overige filters. R3HOLD is niet gelezen")
    bk = {b: sum(c['b'] == b for c in cases.values()) for b in ('DEV', 'TRAIN')}
    tset = {'naam': S['set'], 'moleculen': n_mol, 'spectra': n_spec, 'herkomst': re.sub(r'(?<=\d),(?=\d{3})', '.', how), 'split': bk, 'dicht': sum(c['z'] for c in done), 'eindtoets_open': a.open_eindtoets, 'kop': S['kop'], 'tekst': S['tekst'],
            'sha256': receipt['sha256'], 'test_sha256': receipt['sha256'][f"{S['set']}_test.parquet"]}
    meta = {'made': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'per_file': PER_FILE, 'set': tset,
            'mask': {k: mask[k] for k in ('mask_inchikey14_total', 'mask_via_metric_key_only', 'files') if k in mask},
            'run': {'name': run, 'status': verdict[0], 'reden': verdict[1], 'bron': verdict[2]}, 'shards': shards, 'records': rec_files, 'rules': rules, 'jev_tijd': jev_time(), 'node2': str(N)}
    (out / 'index.js').write_text(f'window.H_INDEX("{pack({"meta": meta, "rows": rows})}");\n')
    lv = [sum(r[2] == i for r in rows) for i in range(5)]
    print(json.dumps({'run': run, 'set': S['set'], 'status': verdict[0], 'cases': len(rows), 'alleen_invoer': lv[0], 'stage5': lv[1], 'eindlijst': lv[2], 'volledig': lv[3], 'dicht': lv[4], 'rangverschil_met_jev_record': diff, 'records_van_andere_run': other, 'geweigerd_met_dichte_cases': shut, 'bestanden_gewijzigd': new,
                      'mb': round(sum(f.stat().st_size for f in out.rglob('*.js')) / 1e6, 1), 'seconds': round(time.time() - t0, 1)}))


if __name__ == '__main__':
    main()
