"""Parity smoke for channel A (Claude, 6 December 2026): the chunked, concurrent FIORA path of fiora_channel.py
(prefilter + fiora-predict per chunk, FIORA_PAR chunks at a time) must reproduce the A4 screen's single fiora-predict call.
Takes every k-th job of the screen's own input (fiora_a4_20261206/work/fiora_in.csv, same names, SMILES, adduct, CE),
runs it through fiora_channel.run_chunks, and compares each predicted spectrum with the screen's prediction
(work/fiora_out.mgf) by the screen cosine and by exact peak-list equality. Label-free: prediction vs prediction only.
Usage: CUDA_VISIBLE_DEVICES=0 FIORA_PAR=4 FIORA_CHUNK=40 python3 fiora_parity_smoke.py WORKDIR [N_JOBS]
"""
import csv, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiora_channel as fc  # noqa: E402


def main():
    work = Path(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    cdir = work / 'chunks'; cdir.mkdir(parents=True, exist_ok=True)
    scr = fc.load_screen()
    with open(fc.A4 / 'work/fiora_in.csv', newline='', encoding='utf-8') as fh:
        rows = list(csv.DictReader(fh))
    step = max(1, len(rows) // n); sample = rows[::step][:n]
    jobs_of = {}
    for r in sample:
        jobs_of.setdefault(r['SMILES'], []).append((r['Name'], r['Precursor_type'], float(r['CE'])))
    ref = scr.parse_mgf(fc.A4 / 'work/fiora_out.mgf')
    infos = fc.run_chunks(sorted(jobs_of), jobs_of, cdir, 'parity', scr.parse_mgf, fc.PAR)
    new = {}
    for i in range(len(infos)):
        new.update(scr.parse_mgf(cdir / f'c{i:04d}.mgf'))
    names = [r['Name'] for r in sample]
    both = [nm for nm in names if nm in new and nm in ref]
    cos = sorted(scr.cosine_sim(new[nm], ref[nm]) for nm in both)
    out = {'jobs': len(names), 'smiles': len(jobs_of), 'chunks': len(infos),
           'prefilter_invalid': sum(len(i['invalid_smiles']) for i in infos),
           'predict_failed': sum(len(i['predict_failed_smiles']) for i in infos),
           'predicted_new': sum(nm in new for nm in names), 'in_screen': sum(nm in ref for nm in names), 'compared': len(both),
           'exact_peaklist_equal': sum(new[nm] == ref[nm] for nm in both),
           'cos_min': cos[0] if cos else None, 'cos_median': cos[len(cos) // 2] if cos else None,
           'cos_ge_0p9999': sum(c >= 0.9999 for c in cos), 'chunk_seconds': [i['seconds'] for i in infos]}
    print(json.dumps({'parity': out}), flush=True)


if __name__ == '__main__':
    main()
