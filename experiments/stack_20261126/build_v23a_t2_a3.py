"""Stacked build (zcode, 26-11): V23a + T2 (or T2_x) + Micro-A3 peak weighting, for slot 4 of 26-11.

Components, each with provenance and a review:
  base      frozen V23a notebook 4ba2330c (Gemini; Claude PASS #396);
  T2        Z4 build (zcode; t2_regen.py embedded, --t2-k 80; Claude BUILD PASS #451; owner decision #454);
  T2_x      B7 filter --t2-skip-exact-mass (zcode, pre-registered 26-11 11:29; rule on the Z5 panels at about 13:00 UTC);
  A3        peak_w_prob, log1p(n_peaks)-weighted spectral pooling in fp_probabilities (Gemini, Micro A3; DEV +0.0080 on
            prod_2mod fpval; Claude PASS #452 as a labelled microprobe; driver 862598f9 in the shared repo, hash verified).

Construction: the combined driver is built two independent ways and must match byte for byte:
  ref  = Gemini's casmi_final_v24_micro_a3.py  + the zcode T2/T2_x patch
  mine = the V23a driver                       + the zcode T2/T2_x patch + the A3 patch
Usage: python build_v23a_t2_a3.py <t2|t2x> <slug> [--smoke]
"""
from pathlib import Path
import ast, hashlib, json, re, sys

BASE = Path(__file__).parent; ROOT = BASE.parents[1]
SRC = ROOT/'experiments/taxonomy_strategy_20261124/kaggle/casmi26-v23a-h2espec-pcp300-m1-w28'
SRC_SHA = '4ba2330cc0316ec6cff93325408acd05f850537da201bf21a42cc91af535f50f'
A3_DRIVER = ROOT/'experiments/taxonomy_strategy_20261124/casmi_final_v24_micro_a3.py'
A3_SHA = '862598f902a480f2cd41e64574d73516947d8170cc98e28fde911151af910d20'
T2 = ROOT/'experiments/candidate_expansion/t2_regen.py'
V23_DRIVER_SHA = 'ababf122b347c0b69206cdece4db99e7c1defef3fe4e95acdc4b886ec283a2ef'
DRIVER_LIT = re.compile(r"(\(PROJECT/'casmi_final\.py'\)\.write_text\()('(?:[^'\\]|\\.)*')(\)\n)")
# zcode T2/T2_x patch anchors (identical to the Z4/B7 builders)
P_ARG = ("    ap.add_argument('--t2-two-step-top', type=int, default=20); ap.add_argument('--t2-ppm', type=float, default=20.)\n",
         "    ap.add_argument('--t2-two-step-top', type=int, default=20); ap.add_argument('--t2-ppm', type=float, default=20.)\n    ap.add_argument('--t2-skip-exact-mass', action='store_true', help='B7 (zcode 26-11): skip analogs whose exact mass equals the query mass within the T2 tolerance; they only yield positional isomers')\n")
P_LOOP = ("                for rank, (_, smi_) in enumerate(sorted(best.values(), reverse=True)[:a.t2_k]):\n",
          "                for rank, (_, smi_) in enumerate(sorted(best.values(), reverse=True)[:a.t2_k]):\n"
          "                    if a.t2_skip_exact_mass and (m_ := t2_mass(smi_)) is not None and abs(m_-mass) <= max(.003, a.t2_ppm*1e-6*mass):   # B7: an analog with the query's own mass only yields its positional isomers\n"
          "                        continue\n")
# Gemini A3 patch anchors (extracted from casmi_final_v24_micro_a3.py; applied after the T2 patch)
A_DECL = ("            M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32); X = np.zeros((len(spectra), cfg['meta_dim']), np.float32)\n",
          "            M = np.zeros((len(spectra), NPEAK), np.float32); V = np.zeros_like(M); P = np.zeros(len(spectra), np.float32); X = np.zeros((len(spectra), cfg['meta_dim']), np.float32); NP = np.zeros(len(spectra), np.float32)\n")
A_FILL = ("                pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv\n",
          "                pm, pv = peaks_of(s['ms2_mzs'], s['ms2_normalized_intensities'], s['precursor_mz']); M[i, :len(pm)] = pm; V[i, :len(pv)] = pv; NP[i] = float(len(pm))\n")
A_PER = ("                per = {name: torch.sigmoid(m(*t)).mean(0).numpy() for name, m in models}\n",
         "                w = np.log1p(np.maximum(NP[keep], 1.0)).astype(np.float32); w = w / (w.sum() + 1e-12); wt = torch.from_numpy(w)[:, None]\n"
         "                per = {name: (torch.sigmoid(m(*t)) * wt).sum(0).numpy() for name, m in models}\n")


def patch(text, *pairs):
    for old, new in pairs:
        assert text.count(old) == 1, f'expected exactly one occurrence: {old[:70]!r}'
        text = text.replace(old, new)
    return text


def main():
    kind, slug = sys.argv[1], sys.argv[2]
    smoke = '--smoke' in sys.argv[3:]
    assert kind in ('t2', 't2x')
    t2x = kind == 't2x'
    label = ('V23a-T2x-A3-H2eSpec-PCP300-M1-w28-t2k80-xm-peakw' if t2x else 'V23a-T2-A3-H2eSpec-PCP300-M1-w28-t2k80-peakw')
    note = ('zcode stacked build 26-11 on frozen V23a 4ba2330c: %s + Micro-A3 peak_w_prob (Gemini 862598f9, handoff requested); nothing else changed'
            % ('t2_regen.py + --t2-k 80 + --t2-skip-exact-mass (B7)' if t2x else 't2_regen.py + --t2-k 80'))
    v23 = Path('/tmp/zc_tools/v23a_driver.py').read_text()
    assert hashlib.sha256(v23.encode()).hexdigest() == V23_DRIVER_SHA
    a3 = A3_DRIVER.read_text(); assert hashlib.sha256(a3.encode()).hexdigest() == A3_SHA
    tpairs = (P_ARG, P_LOOP) if t2x else (P_ARG,)
    ref = patch(a3, *tpairs); mine = patch(patch(v23, *tpairs), A_DECL, A_FILL, A_PER)
    assert ref == mine, 'the two constructions of the combined driver differ'
    drv = mine; ast.parse(drv)
    data = (SRC/'notebook.ipynb').read_bytes(); assert hashlib.sha256(data).hexdigest() == SRC_SHA
    nb = json.loads(data); cells = nb['cells']

    def get(i):
        s = cells[i]['source']
        return s if isinstance(s, str) else ''.join(s)

    def put(i, text):
        cells[i]['source'] = text.splitlines(True)

    t2src = T2.read_text(); ast.parse(t2src)
    c1 = get(1); assert 't2_regen.py' not in c1 and 't2_skip_exact_mass' not in c1 and 'peak_w' not in c1
    m = DRIVER_LIT.search(c1); assert m
    assert eval(m.group(2)) == v23
    c1 = c1[:m.start(2)] + repr(drv) + c1[m.end(2):]
    c1 += f"(PROJECT/'t2_regen.py').write_text({t2src!r})\n"; put(1, c1)
    n_lab = sum(get(i).count("'V23a-H2eSpec-PCP300-M1-w28'") for i in range(len(cells))); assert n_lab == 2, n_lab
    for i in range(len(cells)):
        if "'V23a-H2eSpec-PCP300-M1-w28'" in get(i):
            put(i, get(i).replace("'V23a-H2eSpec-PCP300-M1-w28'", repr(label)))
    c2 = get(2)
    c2 = patch(c2, ("print(json.dumps({'candidate':%r," % label, "print(json.dumps({'candidate':%r,'build':%r," % (label, note)))
    if smoke:
        c2 = patch(c2, ('FULL_LIMIT_COMMIT=24', 'FULL_LIMIT_COMMIT=6'))
    put(2, c2)
    c5 = get(5)
    args_old = "'--pubchem-popw','0.3','--pubchem-k2','300']"
    args_new = ("'--pubchem-popw','0.3','--pubchem-k2','300','--t2-k','80'" + (",'--t2-skip-exact-mass'" if t2x else '') + "]")
    c5 = patch(c5, (args_old, args_new))
    if smoke:
        c5 = ("import polars as pl\n"
              "_t=pl.read_parquet(TEST);_ids=_t['molecule_id'].unique(maintain_order=True).head(6).to_list()\n"
              "_t.filter(pl.col('molecule_id').is_in(_ids)).write_parquet(WORK/'test_smoke.parquet');TEST=WORK/'test_smoke.parquet'\n"
              "print(json.dumps({'smoke_test_molecules':len(_ids)}))\n") + c5
    put(5, c5)
    put(0, ('> **Stacked build zcode, 26-11.** Bevroren V23a (4ba2330c, Gemini) + T2%s (zcode) + Micro-A3 peak_w_prob (Gemini, driver 862598f9, '
            'DEV +0,0080 op prod_2mod fpval; handoff op de bus). Verder niets gewijzigd. ' % ('_x (B7-filter)' if t2x else '')
            + ('Rooktest, wordt nooit ingediend. ' if smoke else '') + '\n\n') + get(0))
    for i, c in enumerate(cells):
        if c['cell_type'] == 'code':
            ast.parse(get(i))
    folder = BASE/'kaggle'/slug; folder.mkdir(parents=True, exist_ok=True)
    (folder/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    meta = json.loads((SRC/'kernel-metadata.json').read_text())
    meta['id'] = 'develuse/'+slug; meta['title'] = slug.replace('-', ' ')
    (folder/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    print(slug, 'notebook sha256', hashlib.sha256((folder/'notebook.ipynb').read_bytes()).hexdigest(), '| driver', hashlib.sha256(drv.encode()).hexdigest()[:16], '| gpu', meta.get('enable_gpu'), '| internet', meta.get('enable_internet'))


if __name__ == '__main__':
    main()
