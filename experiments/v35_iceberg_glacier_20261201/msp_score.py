"""Own glue (Claude, 01-12; issue #15): score (spectrum, candidate) pairs with ICEBERG or GLACIER through the official ms-pred predict CLIs
(commit 708148c2a8eb, MIT) inside the own Python 3.12 environment (msp_env.tar from develuse/casmi26-msp-env), then cosine against the observed peaks.
Predictions depend only on (smiles, adduct, collision energy), so they are deduplicated before the GPU pass.
Fails loudly: exit code 3 if nothing is scored; stderr of the CLI is kept in the report.
Usage: <py3.12> msp_score.py --model ice|gl --items items.jsonl --out scores.jsonl --env /kaggle/tmp/msp --work DIR [--batch 64] [--gpu]"""
import argparse, json, math, os, subprocess, sys, time
from pathlib import Path


def cosine(obs, pred, ppm=10.0, abs_tol=0.01):
    """sqrt-intensity cosine with greedy one-to-one peak matching inside max(abs_tol, ppm) of the observed m/z."""
    if not obs or not pred:
        return 0.0
    o = sorted((m, math.sqrt(max(v, 0.0))) for m, v in obs); p = sorted(((m, math.sqrt(max(v, 0.0))) for m, v in pred), key=lambda x: -x[1])
    no = math.sqrt(sum(v*v for _, v in o)); npr = math.sqrt(sum(v*v for _, v in p))
    if no == 0 or npr == 0:
        return 0.0
    used = set(); dot = 0.0; om = [m for m, _ in o]
    import bisect
    for m, v in p:
        tol = max(abs_tol, m*ppm*1e-6); j = bisect.bisect_left(om, m - tol); best = None
        while j < len(om) and om[j] <= m + tol:
            if j not in used and (best is None or abs(om[j]-m) < abs(om[best]-m)):
                best = j
            j += 1
        if best is not None:
            used.add(best); dot += v*o[best][1]
    return dot/(no*npr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', choices=('ice', 'gl'), required=True); ap.add_argument('--items', type=Path, required=True); ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--env', type=Path, default=Path('/kaggle/tmp/msp')); ap.add_argument('--work', type=Path, required=True); ap.add_argument('--batch', type=int, default=64)
    ap.add_argument('--gpu', action='store_true'); ap.add_argument('--default-ce', type=float, default=30.0)
    a = ap.parse_args(); t0 = time.monotonic(); a.work.mkdir(parents=True, exist_ok=True)
    man = json.loads((a.env.parent/'msp_env_manifest.json').read_text()) if (a.env.parent/'msp_env_manifest.json').exists() else None
    items = [json.loads(l) for l in a.items.open() if l.strip()]
    # ms-pred 708148c2a8eb chem_utils.VALID_ELEMENTS: ICEBERG raises KeyError on any other element (e.g. Ti in a FRESHDEV candidate, 01-12) and
    # takes the whole batch down; such candidates are skipped up front (unscored, not a crash). GLACIER drops them itself.
    VALID = {'C', 'N', 'P', 'O', 'S', 'Si', 'I', 'H', 'Cl', 'F', 'Br', 'B', 'Se', 'Fe', 'Co', 'As', 'Na', 'K'}
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*'); _ok = {}
    def supported(sm):
        if sm not in _ok:
            m = Chem.MolFromSmiles(sm); _ok[sm] = m is not None and all(at.GetSymbol() in VALID for at in m.GetAtoms())
        return _ok[sm]
    n_skip = 0
    for it in items:
        keep = [sm for sm in it['cands'] if supported(sm)]; n_skip += len(it['cands']) - len(keep); it['_scored_cands'] = keep
    uniq = {}
    for it in items:
        ce = it.get('ce') if it.get('ce') is not None else a.default_ce
        for sm in it['_scored_cands']:
            uniq.setdefault((sm, it['adduct'], round(float(ce), 1)), (len(uniq), it.get('precursor'), it.get('instrument') or 'Orbitrap'))
    lab = a.work/'labels.tsv'
    with lab.open('w') as f:
        f.write('spec\tsmiles\tionization\tinstrument\tcollision_energies\tprecursor\tformula\n')
        for (sm, ad, ce), (i, pr, ins) in uniq.items():
            f.write(f"u{i}\t{sm}\t{ad}\t{ins}\t['{ce}']\t{pr}\t\n")
    env = {**os.environ, 'PYTHONPATH': f"{a.env/'ms-pred/src'}", 'PYTHONNOUSERSITE': '1', 'MPLBACKEND': 'Agg', 'DGLBACKEND': 'pytorch'}
    src = a.env/'ms-pred/src/ms_pred'; ck = a.env/'ckpt'
    pin = {'gen': next(ck.rglob('iceberg_msg_all/**/gen/best.ckpt'), None) or next(p for p in ck.rglob('best.ckpt') if '/gen/' in str(p) and 'iceberg' in str(p)),
           'inten': next(p for p in ck.rglob('best.ckpt') if '/inten_contr/' in str(p) and 'iceberg' in str(p)),
           'gl': next(p for p in ck.rglob('best.ckpt') if str(p.relative_to(ck)).startswith('glacier/'))}
    # ICEBERG's CLI forks worker processes after CUDA is initialised (crash at the first GPU batch on 01-12); run it single-process
    common = ['--sparse-out', '--sparse-k', '100', '--num-cpu-workers', '0' if a.model == 'ice' else '2', '--batch-size', str(a.batch), '--save-dir', str(a.work/'pred'),
              '--dataset-labels', str(lab), '--subset-datasets', 'none'] + (['--gpu'] if a.gpu else [])
    if a.model == 'ice':
        cmd = [sys.executable, str(src/'iceberg/predict_smis.py'), *common, '--adduct-shift', '--gen-checkpoint', str(pin['gen']), '--inten-checkpoint', str(pin['inten']), '--max-nodes', '100', '--threshold', '0.0']
    else:
        cmd = [sys.executable, str(src/'glacier/predict_smis_joint.py'), *common, '--checkpoint', str(pin['gl'])]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=a.work)
    if r.returncode != 0 and a.model == 'gl':   # GLACIER DataLoader workers can die on small-RAM hosts (Colab T4, 01-12): retry single-process
        cmd[cmd.index('--num-cpu-workers') + 1] = '0'; r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=a.work)
    _err = '\n'.join(l for l in r.stderr.replace('\r', '\n').splitlines() if '%|' not in l and 'it/s]' not in l)   # drop tqdm progress lines
    rep = {'model': a.model, 'items': len(items), 'unique_predictions': len(uniq), 'rc': r.returncode, 'stderr_tail': _err[-8000:], 'stdout_tail': r.stdout[-3000:],
           'ckpt': {k: str(v) for k, v in pin.items()}, 'env_manifest_tar_sha256': man and man.get('tar_sha256')}
    pred = {}
    if r.returncode == 0:
        os.environ['MPLBACKEND'] = 'Agg'; os.environ['DGLBACKEND'] = 'pytorch'; sys.path[:0] = [str(a.env/'ms-pred/src')]
        import ms_pred.common as common_mod
        for h5 in sorted((a.work/'pred').rglob('*.hdf5')):
            db = common_mod.PredSpecDB(h5)
            for entry in db.get_all_specs():
                name, specs = entry[0], entry[-1]
                vals = specs.values() if hasattr(specs, 'values') else [specs]
                pk = []
                for sp in vals:
                    ms = sp.masses if getattr(sp, 'masses', None) is not None else sp.masses_no_adduct
                    if ms is not None and getattr(sp, 'intens', None) is not None:
                        pk += list(zip([float(x) for x in ms], [float(x) for x in sp.intens]))
                pred[str(name).replace('pred_', '', 1)] = pk
    nsc = 0
    with a.out.open('w') as f:
        for it in items:
            ce = round(float(it.get('ce') if it.get('ce') is not None else a.default_ce), 1)
            for sm in it['cands']:
                k_ = (sm, it['adduct'], ce); pk = pred.get(f'u{uniq[k_][0]}') if k_ in uniq else None
                c = cosine(it['peaks'], pk) if pk else None; nsc += c is not None
                f.write(json.dumps({'qid': it['qid'], 'gid': it.get('gid'), 'smiles': sm, 'cos': c}) + '\n')
    rep.update(n_skipped_unsupported_elements=n_skip, n_predicted=len(pred), n_scored=nsc, n_pairs=sum(len(it['cands']) for it in items), seconds=round(time.monotonic()-t0, 1))
    a.out.with_suffix('.report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps({k: v for k, v in rep.items() if k not in ('stderr_tail', 'stdout_tail')}))
    if nsc == 0:
        print(rep['stderr_tail'][-4000:], file=sys.stderr); sys.exit(3)


if __name__ == '__main__':
    main()
