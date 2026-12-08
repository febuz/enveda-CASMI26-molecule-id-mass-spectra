"""Five cases step by step: from training spectrum to SMILES (Dutch PDF; Claude, 8 December 2026). No pandas.

Every calculation is a notebook-style cell. Its code is executed while the document is built, its printed output is
inserted, and it is checked against the stored scores: E5 decomposition, M1-BIO replay vs the stored `baseline`, and mass
rank vs case_evidence.

Inputs:
* TRACE: node2_case_trace.py output.
* CHECK, ROWS: Kaggle kernel develuse/casmi26-five-case-extract.
* CASE_EVIDENCE: docs/paper_review_20261208/case_evidence.json.

Output: OUT_DIR/CASMI26_vijf_casussen_NL.html. Print it to PDF with headless Chrome (see README).
Usage: python3 build_five_case_pdf.py TRACE CHECK ROWS CASE_EVIDENCE OUT_DIR
"""
import contextlib, hashlib, html, io, json, math, statistics, sys
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

TRACE, CHECK, ROWS_P, CEV, OUT = (Path(x) for x in sys.argv[1:6])
ORDER = ['C1-04', 'C1-10', 'C1-01', 'C2-08', 'C3-04']
W = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15}
KB = ('plant', 'fungi', 'bacteria', 'animal', 'coconut', 'lotus', 'npatlas')
KB_NL = {'plant': 'plant', 'fungi': 'schimmel', 'bacteria': 'bacterie', 'animal': 'dier', 'coconut': 'COCONUT', 'lotus': 'LOTUS', 'npatlas': 'NPAtlas'}
NAMES = {'C1-04': 'oleanaan-triterpeensaponine (3-O-glucuronide, 28-O-trisaccharide-ester)',
         'C1-10': 'sesquiterpeen-carbonzuur met enon (C15H20O3)',
         'C1-01': 'dapson (4,4′-diaminodifenylsulfon), een geneesmiddel',
         'C2-08': 'methyloctanoaat (vetzuurmethylester)',
         'C3-04': 'triacylglycerol TG 54:6 (18:3 / 18:3 / 18:0)'}

T = json.loads(TRACE.read_text())
CHK = {c['case']: c for c in json.loads(CHECK.read_text())['cases']}
CE = {c['case']: c for c in json.loads(CEV.read_text())['cases']}
_all = pq.read_table(ROWS_P)
VIEWS45 = {}
for _r in _all.select(['_group', 'cand_key', 'label', 'baseline', 'pop_e1', 'cls']).to_pylist():
    VIEWS45.setdefault(_r['_group'], []).append(_r)
assert len(VIEWS45) == 45
_tbl = _all.filter(pc.is_in(_all['_group'], value_set=pa.array([T['cases'][c]['gid'] for c in ORDER])))
ROWS_BY = {}
for _r in _tbl.to_pylist():
    ROWS_BY.setdefault(_r['_group'], []).append(_r)
SHA = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (TRACE, CHECK, ROWS_P, CEV)}


def esc(s):
    return html.escape(str(s))


def f(x, n=3):
    return '–' if x is None or (isinstance(x, float) and not math.isfinite(x)) else (f'{x:.{n}f}'.replace('.', ',') if isinstance(x, (int, float)) else esc(x))


CELLN = [0]


def cell(code, ns):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, '<rekencel>', 'exec'), ns)
    CELLN[0] += 1; n = CELLN[0]
    return (f'<div class="cell"><div class="in"><span class="p">In&nbsp;[{n}]:</span><pre>{esc(code.strip())}</pre></div>'
            f'<div class="out"><span class="p">Out[{n}]:</span><pre>{esc(buf.getvalue().rstrip())}</pre></div></div>')


def npl(q):
    return None if q is None else q / 1000.0   # np_likeness_q = round(LR-score * 1000), casmi26-quantized-np-library


def kbadges(bits):
    if not bits:
        return '<span class="kb none">geen NP-bibliotheek</span>'
    return ''.join(f'<span class="kb k{b}">{KB_NL[n]}</span>' for b, n in enumerate(KB) if bits & (1 << b))


def channel(flags):
    if not flags:
        return '–'
    t = []
    if flags.get('expansion'):
        t.append('expansie')
    if flags.get('t2'):
        t.append('T2')
    if flags.get('pubchem'):
        t.append('PubChem')
    if not (flags.get('expansion') or flags.get('pubchem') or flags.get('t2')):
        t.append('catalogus')
    if flags.get('coconut'):
        t.append('COCONUT-lid')
    return ' &middot; '.join(t)


def spectrum_svg(peaks, prec, title, w=310, h=118):
    if not peaks:
        return f'<div class="spec"><div class="st">{esc(title)}</div><i>geen pieken</i></div>'
    mx = max(p[0] for p in peaks); hi = max(mx, prec or 0) * 1.06; lo = 0
    X = lambda m: 30 + (w - 40) * (m - lo) / (hi - lo)
    Y = lambda i: h - 20 - (h - 34) * i
    imax = max(p[1] for p in peaks) or 1
    s = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica" font-size="7">',
         f'<line x1="30" y1="{h-20}" x2="{w-8}" y2="{h-20}" stroke="#333" stroke-width=".6"/>',
         f'<line x1="30" y1="{h-20}" x2="30" y2="12" stroke="#333" stroke-width=".6"/>']
    for t in range(0, int(hi) + 1, max(50, int(hi / 5 // 50 * 50) or 50)):
        s.append(f'<text x="{X(t):.1f}" y="{h-10}" text-anchor="middle" fill="#555">{t}</text>')
    for m, i in peaks:
        s.append(f'<line x1="{X(m):.1f}" y1="{h-20}" x2="{X(m):.1f}" y2="{Y(i / imax):.1f}" stroke="#1f5fa8" stroke-width="1"/>')
    for m, i in sorted(peaks, key=lambda p: -p[1])[:4]:
        s.append(f'<text x="{X(m):.1f}" y="{Y(i / imax) - 2:.1f}" text-anchor="middle" fill="#1f5fa8">{m:.3f}</text>')
    if prec:
        s.append(f'<line x1="{X(prec):.1f}" y1="{h-20}" x2="{X(prec):.1f}" y2="14" stroke="#c0392b" stroke-dasharray="2,2" stroke-width=".8"/>'
                 f'<text x="{X(prec) - 2:.1f}" y="{h - 24}" text-anchor="end" fill="#c0392b">precursor {prec:.4f}</text>')
    s.append('<text x="6" y="60" transform="rotate(-90 6 60)" fill="#555">rel. intensiteit</text></svg>')
    return f'<div class="spec"><div class="st">{esc(title)}</div>{"".join(s)}</div>'


def mol_card(c, caption):
    svg = c.get('svg') or '<i>geen tekening</i>'
    return (f'<div class="mol"><div class="mc">{caption}</div>{svg}<div class="smi">{esc(c.get("cand_smiles") or c.get("smiles_rdkit") or "")}</div>'
            f'<div class="mm">{esc(c.get("formula", ""))} &middot; {f(c.get("exact_mass"), 4)} Da &middot; {kbadges(c.get("kingdom_bits", 0))}</div></div>')


CSS = '''
@page { size: A4; margin: 13mm 12mm 14mm 12mm; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 9.2pt; color: #1b1b1b; line-height: 1.35; }
h1 { font-size: 19pt; margin: 0 0 4px 0; color: #12355b; } h2 { font-size: 14pt; color: #12355b; border-bottom: 2px solid #12355b; padding-bottom: 2px; margin-top: 16px; }
h3 { font-size: 11pt; color: #1f5fa8; margin: 12px 0 4px 0; } h4 { font-size: 9.6pt; margin: 8px 0 3px 0; }
.sub { color: #555; font-size: 9.6pt; } .page { page-break-before: always; } .avoid { page-break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 4px 0 8px 0; font-size: 8pt; } th, td { border: 1px solid #c9d3de; padding: 2px 4px; vertical-align: top; }
th { background: #eaf0f6; text-align: left; } td.n { text-align: right; font-variant-numeric: tabular-nums; } tr.truth td { background: #eafaf0; } tr.top td { background: #fff4e5; }
.smi { font-family: Menlo, Consolas, monospace; font-size: 6.6pt; word-break: break-all; color: #333; }
.cell { border: 1px solid #c9d3de; border-radius: 3px; margin: 6px 0 9px 0; page-break-inside: avoid; }
.cell .in { background: #f6f8fa; border-bottom: 1px solid #e1e6eb; padding: 3px 6px; } .cell .out { background: #fff; padding: 3px 6px; }
.cell pre { margin: 0; font-family: Menlo, Consolas, monospace; font-size: 7.1pt; white-space: pre-wrap; } .cell .p { font-family: Menlo, monospace; font-size: 6.8pt; color: #7a7a7a; }
.kb { display: inline-block; border-radius: 6px; padding: 0 4px; margin: 0 2px 1px 0; font-size: 6.8pt; color: #fff; }
.k0 { background: #2e8b57; } .k1 { background: #8e44ad; } .k2 { background: #d35400; } .k3 { background: #c0392b; } .k4 { background: #7f8c8d; } .k5 { background: #16a085; } .k6 { background: #2c3e50; } .kb.none { background: #bdc3c7; color: #222; }
.mols { display: flex; flex-wrap: wrap; gap: 6px; } .mol { width: 48%; border: 1px solid #dde3ea; border-radius: 4px; padding: 3px; page-break-inside: avoid; }
.mol svg { width: 100%; height: auto; max-height: 190px; } .mc { font-weight: bold; font-size: 8.4pt; } .mm { font-size: 7.6pt; color: #333; }
.specs { display: flex; flex-wrap: wrap; gap: 4px; } .spec { width: 32.5%; } .spec svg { width: 100%; height: auto; } .st { font-size: 6.9pt; color: #333; }
.box { border-left: 4px solid #1f5fa8; background: #f3f7fb; padding: 4px 8px; margin: 6px 0; } .warn { border-left-color: #c0392b; background: #fdf2f1; } .ok { border-left-color: #2e8b57; background: #eefaf2; }
.band { background: #12355b; color: #fff; padding: 6px 10px; border-radius: 4px; margin-bottom: 6px; } .band b { font-size: 12pt; }
.small { font-size: 7.6pt; color: #444; } code { font-family: Menlo, monospace; font-size: 7.8pt; background: #f2f4f6; padding: 0 2px; }
'''


# Feature lists of the five E5 rankers (features.json next to each model) and the Codex swap model (panel.lgb.txt):
#   P   = r3/ds/casmi26-r3-a2-rankers-20261130/prod/rankers/Rplusfp (= casmi26-audit-v4-analysis Rplusfp)
#   B,S = r3/ds/casmi26-r3-a2-rankers-20261130/h2e/rankers/E_bal, E_spec
#   R4b, R4s = submit_repo/reports/h2g_regularized_20261125/out/rankers/R4_extratrees_bal, _spec
F_P = ['analog', 'library', 'coconut', 'mass_error_ppm', 'log_candidate_count', 'mass', 'logp', 'tpsa', 'hbd', 'hba', 'rings', 'rotatable',
       'sp3', 'heavy', 'fp_density', 'cut_intensity_coverage', 'cut_peak_coverage', 'cut_top10_coverage', 'cut_log_hypotheses',
       'cut_match_precision', 'loss_intensity_coverage', 'cut_applicable', 'cut_spectrum_count', 'v2_int1', 'v2_int12w', 'v2_peak12w',
       'v2_top10w', 'v2_loghyp', 'v2_precision', 'v2_loss', 'v2_parsimony', 'dmax', 'dmargin', 'n_hit05', 'n_hit07', 'top1cnt', 'emax',
       'emargin', 'n_ehit05', 'rk', 'fp_mlp', 'fp_mlp_gap']
F_ST = ['st_abs_ppm', 'st_analog_gap', 'st_analog_z', 'st_dmax_gap', 'st_dmax_z', 'st_emax_gap', 'st_emax_z', 'st_fp_mlp_gap', 'st_fp_mlp_z',
        'st_v2_int12w_gap', 'st_v2_int12w_z', 'st_v2_loghyp_gap', 'st_v2_loghyp_z', 'st_v2_precision_gap', 'st_v2_precision_z']
F_B = F_P + F_ST
F_S = [x for x in F_B if x not in ('coconut', 'rk')]
USERS = {'P': set(F_P), 'B': set(F_B), 'S': set(F_S), 'R4b': set(F_B), 'R4s': set(F_S)}
F_SWAP = ['baseline_gap', 'baseline_rank', 'dmax', 'mass_error_ppm', 'dmargin', 'n_hit05', 'n_hit07', 'emax', 'library', 'analog', 'fp_mlp',
          'v2_int12w', 'v2_precision', 'v2_parsimony', 'rep_weighted_evidence', 'rep_hit_fraction', 'tpsa', 'hbd', 'hba', 'rings', 'heavy',
          'expansion', 'coconut', 'pubchem']
assert (len(F_P), len(F_B), len(F_S), len(F_SWAP)) == (42, 57, 55, 24)
GROUPS = [
    ('Massa (stap 2&ndash;3)', [('mass_error_ppm', '|ppm| t.o.v. de pijplijnmassa'), ('st_abs_ppm', 'idem, gestandaardiseerd per view'),
                                ('log_candidate_count', 'log van de poolgrootte')]),
    ('Bibliotheekmatch (stap 4; draagt klasse 1)', [('dmax', 'beste cosinus naar een referentiespectrum van deze structuur'), ('dmargin', 'dmax min de beste andere kandidaat'),
                                ('n_hit05', 'acquisities met match &ge; 0,5'), ('n_hit07', 'acquisities met match &ge; 0,7'), ('top1cnt', 'keer bibliotheek-top-1'),
                                ('emax', 'beste spectrale-entropiematch'), ('library', 'gemiddelde directe score'), ('analog', 'Tanimoto naar de 8 beste bibliotheekburen'),
                                ('st_dmax_z', 'dmax als z-score binnen de view')]),
    ('Fragmentverklaring (stap 4; draagt klasse 2/3)', [('v2_int12w', 'intensiteit verklaard door 1- en 2-bindingsbreuken'), ('v2_precision', 'deel van de pieken dat klopt'),
                                ('v2_parsimony', 'spaarzaamheid van de verklaring'), ('v2_loghyp', 'log aantal fragmenthypothesen'),
                                ('cut_peak_coverage', 'v1-fragmentdekking (pieken)'), ('st_v2_int12w_z', 'v2_int12w als z-score binnen de view')]),
    ('Vingerafdruk (stap 4)', [('fp_mlp', 'MLP-voorspelde vingerafdruk vs. kandidaat (e5full-versie)'), ('fp_mlp_gap', 'afstand tot de beste fp_mlp in de view'),
                                ('fp_density', 'dichtheid van de vingerafdruk')]),
    ('Fysisch-chemisch', [('logp', 'logP'), ('tpsa', 'polair oppervlak'), ('hbd', 'H-donoren'), ('hba', 'H-acceptoren'), ('rings', 'ringen'), ('heavy', 'zware atomen')]),
    ('Priors en stacking', [('coconut', 'COCONUT-lid (alleen bal-modellen)'), ('rk', 'score van de bevroren basis-engine (alleen bal-modellen)'),
                            ('pop_e1', 'documentatieprior, direct in de E5-som (0,15&times;)')]),
]


INT_FEATS = {'n_hit05', 'n_hit07', 'top1cnt', 'hbd', 'hba', 'rings', 'heavy', 'coconut'}


def used_by(feat):
    u = [k for k, fs in USERS.items() if feat in fs]
    if feat == 'pop_e1':
        u = ['E5-som']
    if feat in F_SWAP:
        u.append('wissel')
    return ' '.join(u) if u else '&ndash;'


def feature_profile(c, R, kn, truth, cands):
    cols = []
    if truth:
        cols.append(('waarheid k%d' % kn[truth], truth))
    for role in ('E0 #1', 'E1U #1', 'mass #1'):
        k = next((k for k, x in cands.items() if role in x['roles'] and k != 'TRUTH_ABSENT'), None)
        if k and k not in [b for _, b in cols]:
            cols.append(('%s k%d' % (role.replace(' #1', '-top-1').replace('mass', 'massa'), kn[k]), k))
    head = ''.join(f'<th>{esc(n)}</th>' for n, _ in cols)
    rows = []
    for gname, feats in GROUPS:
        rows.append(f'<tr><th colspan="{3 + len(cols)}">{gname}</th></tr>')
        for feat, uitleg in feats:
            vals = ''.join(f'<td class="n">{f(R[k].get(feat), 0 if feat in INT_FEATS else 3)}</td>' for _, k in cols)
            rows.append(f'<tr><td><code>{feat}</code></td><td>{uitleg}</td><td class="small">{used_by(feat)}</td>{vals}</tr>')
    raw = ''.join(f'<td class="n">{f((cands[k].get("features") or {}).get("fp_mlp"))}</td>' for _, k in cols)
    rows.append(f'<tr><td><code>fp_mlp</code> (ruw paneel)</td><td>versie die het wisselmodel ziet (harnesspaneel, niet herberekend)</td><td class="small">wissel</td>{raw}</tr>')
    kb = ''.join(f'<td>{kbadges(cands[k]["kingdom_bits"])}</td>' for _, k in cols)
    rows.append(f'<tr><td>koninkrijkbits</td><td>NP-bibliotheek, opgezocht met de metrische sleutel</td><td class="small">BIO (stap 5)</td>{kb}</tr>')
    return ('<h3>Stap 9 &middot; Features per stap: waarheid tegenover de top-1-kandidaten</h3>'
            '<p class="small">Kolom &lsquo;gebruikt door&rsquo;: P = audit-v4 Rplusfp (42 features), B = E_bal en R4b (57), S = E_spec en R4s (55; zonder coconut en rk), '
            'wissel = Codex-wisselmodel (24 features, waaronder ook baseline_rank/baseline_gap en de vlaggen expansion/pubchem). '
            'De st_*-features zijn per view gestandaardiseerd (z-score of afstand tot de beste).</p>'
            f'<table><tr><th>feature</th><th>betekenis</th><th>gebruikt door</th>{head}</tr>' + ''.join(rows) + '</table>')


DIAG = {
    'C2-08': ('Stap 11 &middot; Diagnostische fragmenten: ester of zuur? (voorstel, niet in het model)', '''
H = 1.00727646688                                   # protonmassa
MH = M_WAAR + H                                     # [M+H]+ van de waarheid
ionen = {'-CH3OH (methylester)': MH - 32.026215, '-H2O (vrij carbonzuur)': MH - 18.010565}
for rij, adduct, instr, pk in SPECTRA:
    imax = max(i for _, i in pk)
    rel = {n: max([i for m, i in pk if abs(m - mz) <= 0.01], default=0.0) / imax for n, mz in ionen.items()}
    print(f'rij {rij} {instr:<5}', ' | '.join(f'{n} m/z {ionen[n]:.4f}: {100 * v:.1f} %' for n, v in rel.items()))
print('verwachting: methyloctanoaat (waarheid) verliest CH3OH; nonaanzuur (E0-top-1) verliest vooral H2O')
'''),
    'C3-04': ('Stap 11 &middot; Diagnostische fragmenten: welke keten zit op sn-2? (voorstel, niet in het model)', '''
H = 1.00727646688
MH = M_WAAR + H                                     # DAG-ion = [M+NH4-NH3-RCOOH]+ = [M+H]+ - RCOOH
ZUUR = {'18:3': 278.224580, '18:0': 284.271530}     # linoleenzuur C18H30O2, stearinezuur C18H36O2
for rij, adduct, instr, pk in SPECTRA:
    tol = 0.02 if instr == 'orbitrap' else 0.10       # ion trap: lagere massanauwkeurigheid
    imax = max(i for _, i in pk)
    I = {n: max([i for m, i in pk if abs(m - (MH - z)) <= tol], default=0.0) / imax for n, z in ZUUR.items()}
    print(f"rij {rij} {instr:<8} DAG-18:3 m/z {MH - ZUUR['18:3']:.3f}: {I['18:3']:.3f} | "
          f"DAG-18:0 m/z {MH - ZUUR['18:0']:.3f}: {I['18:0']:.3f} | verhouding r = {I['18:3'] / I['18:0']:.2f}")
print('model: verlies van het sn-2-vetzuur is onderdrukt (factor w < 1)')
print('  waarheid  18:3/18:3/18:0 -> r = (1 + w) / 1, dus 1 < r < 2')
print('  E0-top-1  18:3/18:0/18:3 -> r = 2 / w,       dus r > 2')
'''),
}

PUNTEN = [  # (nr, punt, C1-04, C1-10, C1-01, C2-08, C3-04); + gemeten, (+) verwacht, 0 geen effect, - schaadt, ? onbekend
    (1, 'float64-massa', '0: k350 en k500 zelfde formule', '0', 'n.v.t.: -220 ppm blijft', '0', '0'),
    (2, 'massa gewogen naar instrumentprecisie', '0: isomeren zelfde |ppm|', '0: 7 acq. binnen 2 ppm', '(+) recall als QQ bijna gewicht 0 krijgt', '0', '0'),
    (3, 'geen alfabetische tie-break', 'alleen massa-ordening', 'alleen massa-ordening', 'n.v.t.', 'alleen massa-ordening', 'alleen massa-ordening'),
    (4, 'emax herstellen', '? cap van 32 rijen (ENT_ROWS); 0,5&middot;dmax is geen entropie', '0: emax 1,0', 'n.v.t.', '0: geen hits', '0: geen hits'),
    (5, 'marge-gate T2/expansie tegen bibliotheekhit', '+ gemeten (C104-wissel)', '0: al rang 1', 'n.v.t.', '0: dmax 0', '0: dmax 0'),
    (6, 'v2_int12w per adduct en CE', '? (k500 0,199 tegen 0,022)', '0', 'n.v.t.', '?', '0: v2 gelijk'),
    (7, 'aparte polariteitsfeatures', '? (+ en &minus; aanwezig)', '0: al rang 1', 'n.v.t.', '0: alleen +', '0: alleen +'),
    (8, 'rang-1/2-bescherming tegen E1U', 'houdt rang 2, geen rang 1', '0', 'n.v.t.', '&minus; t.o.v. E1U: houdt de foute top-1 vast', '&minus; t.o.v. E1U: idem'),
    (9, 'BIO &times; is_t2 &times; (1 &minus; has_bio)', '(+) k500 is T2 zonder BIO; gewicht niet getest', '0', 'n.v.t.', '0: geen T2', '0: geen T2'),
    (10, 'SHA-256 read-back', 'infra', 'infra', 'infra', 'infra', 'infra'),
    (11, 'tweede venster &plusmn;0,5 Da (QQ)', 'n.v.t.', 'n.v.t.', '(+) recall, wel veel grotere pool', 'n.v.t.', 'n.v.t.'),
    (12, 'uitschieterfilter per acquisitie', '0', '0', '(+) alleen resolutiebewust: 3 van 4 acq. zijn QQ', '0', '0'),
    (13, 'harde lock pas vanaf dmax 0,8', 'zacht (0,557), past bij de wissel', '+ houdt rang 1 (0,997)', 'n.v.t.', '0', '0'),
    (14, 'pop-demping binnen isomeergroepen', '0: andere BIO-groep; pop helpt hier de waarheid', '0', 'n.v.t.', '(+) alleen per formulegroep (BIO verschilt)', '&minus;: pop van de waarheid is hoger'),
    (15, 'bredere voorbereidingsafkap', '0: 522 = 522', '0: waarheid blijft', '0: waarheid niet in ruw paneel', '0: waarheid blijft', '0: waarheid blijft'),
    (16, 'RDA/regio-isomeerfeatures', '? suikerposities', '0', 'n.v.t.', '0', '(+) sn-2-regel (stap 11)'),
    (17, 'logP/TPSA-plausibiliteit', 'alleen massa-top-1', '0', 'n.v.t.', '0', '0'),
    (18, 'ruwe UltraMS-scores bewaren', 'infra: E1U alleen top en waarheid bewaard', 'infra', 'infra', 'infra', 'infra'),
    (19, 'herweeglaag top-50 tot 100', '0: rang 2', '0', 'n.v.t.', '0: rang 2', '0: rang 7 &lt; 12'),
    (20, 'adaptieve analoog-weging', '?', '0', 'n.v.t.', '?', '0: analog gelijk'),
    ('N1', 'klasse-3-coconut-asymmetrie (spec-modellen zwaarder)', '0', '0', 'n.v.t.', '0', '(+) S zet de waarheid boven de top-1'),
    ('N2', 'BIO met metrische &eacute;n standaardsleutel (D1)', '0', '0: al rang 1', 'n.v.t.', '0', '0'),
]


def punten_en_ablatie():
    out = ['<h3>De 20 verbeterpunten per casus, label-vrij beoordeeld</h3>',
           '<p class="small">Bron van de punten: het Antigravity-voorstel van 08-12 (C1-04 plus C1-03, C2-02, C3-06, C3-12). Per casus staat of het punt de rang van de waarheid '
           'verandert, met de reden uit de features hierboven. + = gemeten verbetering; (+) = verwacht, niet gemeten; 0 = geen effect; &minus; = verslechtert; ? = onbekend; '
           'n.v.t. = de waarheid zit niet in de pool. N1 en N2 komen uit deze vijf casussen. De v3-cijfers (MRR@25 0,5988, poolrecall 95,6 %) zijn volgens de Codex-audit '
           '(bus #2188) een orakelmeting: de waarheid werd met haar label naar rang 1 gezet. Ze worden hier niet gebruikt. '
           'Punt 14 en N1 zijn daarna als variant getoetst (prereg bfaf1e27, keuze op 3.087 R3TRAIN-views): geen enkele roosterwaarde haalde de regel '
           '&ldquo;geen klasse meer dan 0,005 lager&rdquo;, dus beide worden niet aanbevolen. N1 wint op R3TRAIN in klasse 3 (tot +0,062) maar verliest in klasse 2 tot &minus;0,106 en in klasse 1 tot &minus;0,035 '
           '(zie experiments/pop_coconut_20261208/RESULT.md).</p>',
           '<table><tr><th>#</th><th>punt</th><th>C1-04</th><th>C1-10</th><th>C1-01</th><th>C2-08</th><th>C3-04</th></tr>']
    for row in PUNTEN:
        out.append('<tr>' + ''.join(f'<td>{x}</td>' for x in row) + '</tr>')
    out.append('</table>')
    out.append('<h3>Rekencel: pop_e1 helemaal weglaten is geen oplossing</h3><p class="small">Op dezelfde 45 review-views, zonder iets te fitten: '
               'E0 tegenover E0 min de prior-term 0,15&middot;pop_e1 (BIO ongewijzigd). In-sample en klein. De gerichte variant (alleen de spreiding binnen een formulegroep dempen) is daarna getoetst: op R3TRAIN verlaagt ook die '
               'het klassegemiddelde bij elke dempingssterkte (klasse 3 &minus;0,011 tot &minus;0,069; volledig dempen kost klasse 2 &minus;0,050), dus niet aanbevolen.</p>')
    out.append(cell('''
mrr, delta = {}, {}
for gid, g in VIEWS.items():
    cls = g[0]['cls']; rangen = {}
    for naam, score in (('E0', lambda r: r['baseline']), ('zonder pop', lambda r: r['baseline'] - 0.15 * r['pop_e1'])):
        o = sorted(g, key=lambda r: (-score(r), r['cand_key']))
        rangen[naam] = next((i for i, r in enumerate(o, 1) if r['label'] == 1), None)
        mrr.setdefault((cls, naam), []).append(1 / rangen[naam] if rangen[naam] and rangen[naam] <= 25 else 0.0)
    a, b = rangen['E0'], rangen['zonder pop']
    if a and b and a != b:
        delta.setdefault(cls, [0, 0])[0 if b < a else 1] += 1
for cls in ('class1', 'class2', 'class3'):
    e0, zp = (sum(mrr[(cls, n)]) / len(mrr[(cls, n)]) for n in ('E0', 'zonder pop'))
    beter, slechter = delta.get(cls, [0, 0])
    print(f'{cls}: MRR@25 E0 {e0:.4f} -> zonder pop {zp:.4f} | waarheid hoger in {beter}, lager in {slechter} views')
''', {'VIEWS': VIEWS45}))
    return '\n'.join(out)


def case_section(cid):
    c = T['cases'][cid]; chk = CHK[cid]; ev = CE[cid]
    g = ROWS_BY[c['gid']]
    assert len(g) == c['pool'] == chk['pool'], cid
    km = {k: int(v) for k, v in c['kingdom_of_pool'].items()}
    R = {r['cand_key']: r for r in g}
    keys = sorted(R); kn = {k: i for i, k in enumerate(keys, 1)}
    truth = c['truth_key']; cands = c['candidates']
    tcard = cands.get(truth) if truth else cands.get('TRUTH_ABSENT')
    out = [f'<div class="page"></div><div class="band"><b>{cid}</b> &nbsp; {esc(c["cls"].replace("class", "klasse "))} &nbsp;&middot;&nbsp; {esc(NAMES[cid])}</div>']
    # --- outcome summary
    st = ev.get('stages') or {}
    ranks = {'Massa': chk['stages']['mass']['truth_rank'], 'E5': chk['stages']['e5']['truth_rank'], 'E0 met BIO': chk['stages']['e0']['truth_rank'],
             'E1U': (st.get('e1u') or {}).get('truth_rank'), 'E0 + Codex-wissel': c['codex'].get('truth_rank_after')}
    out.append('<div class="box ' + ('ok' if ranks['E0 + Codex-wissel'] == 1 or ranks['E0 met BIO'] == 1 else 'warn') + '"><b>Uitkomst t.o.v. het trainingsantwoord.</b> ' +
               ('De waarheid zit <b>niet</b> in de kandidatenpool; geen enkele rangschikker kan haar nog vinden. Oorzaak: de mediaan van de neutrale massa ligt '
                f'{1e6 * (statistics.median(a["neutral_mass"] for a in c["acquisitions"] if a["adduct_multiplier"]) / c["truth_info"]["exact_mass"] - 1):+.1f}'.replace('.', ',') + ' ppm naast de waarheid (stap 2).' if truth is None else
                'Rang van de juiste SMILES: ' + '; '.join(f'{k} <b>{v if v else "–"}</b>' for k, v in ranks.items())) + '</div>')
    out.append(f'<p><b>Juiste SMILES (training):</b> <span class="smi">{esc(c["truth_smiles_train"][0] if c["truth_smiles_train"] else "")}</span><br>'
               f'Metrische sleutel <code>{esc(truth or c["truth_info"].get("metric_key"))}</code>, standaard-InChIKey-14 <code>{esc(c["key"])}</code>, '
               f'formule {esc(c["truth_info"].get("formula"))}, monoisotopische massa {f(c["truth_info"].get("exact_mass"), 5)} Da.</p>')
    # --- step 1: measurement context
    out.append('<h3>Stap 1 &middot; Meetcontext (de trainingsspectra van deze view)</h3>')
    rows = ''.join(f'<tr><td>{esc(a["source_row"])}</td><td>{esc(a["adduct"])}</td><td>{esc(a["instrument"])}</td><td>{esc(a["library_source"])}</td>'
                   f'<td class="n">{f(a["precursor_mz"], 4)}</td><td class="n">{f(a["theoretical_mz"], 4)}</td><td class="n">{f(a["signed_ppm"], 2)}</td>'
                   f'<td>{esc(a["collision_energy_ev"])}</td><td class="n">{esc(a["num_peaks"])}</td></tr>' for a in c['acquisitions'])
    out.append('<table><tr><th>train-rij</th><th>adduct</th><th>instrument</th><th>bron</th><th>precursor m/z</th><th>theoretisch m/z (waarheid)</th>'
               f'<th>ppm</th><th>CE (eV)</th><th>pieken</th></tr>{rows}</table>')
    out.append('<div class="specs">' + ''.join(spectrum_svg(a['peaks'], a['precursor_mz'], f'{a["adduct"]} · {a["instrument"]} · rij {a["source_row"]}')
                                              for a in c['acquisitions'][:6]) + '</div>')
    # --- step 2: neutral mass and window (calculation cell)
    ACQ = [{'adduct': a['adduct'], 'mz': a['precursor_mz'], 'n': a['adduct_multiplier'], 'delta': a['adduct_delta'], 'z': a['charge'],
            'M_pipeline': a['neutral_mass'], 'theo': a['theoretical_mz']} for a in c['acquisitions'] if a['adduct_multiplier']]
    ns = {'ACQ': ACQ, 'M_WAAR': c['truth_info']['exact_mass'], 'median': statistics.median}
    out.append('<h3>Stap 2 &middot; Neutrale massa, mediaan en zoekvenster</h3>')
    out.append(cell('''
ME = 0.000548579909065                       # elektronmassa (numeric_contract.ELECTRON)
Ms = []
for a in ACQ:                                # adduct: n = multipliciteit, delta = adductmassa, z = lading
    M = (a['mz'] * abs(a['z']) - a['delta'] + a['z'] * ME) / a['n']
    assert abs(M - a['M_pipeline']) < 1e-6   # identiek aan numeric_contract.neutral_mass (node2)
    Ms.append(M)
    print(f"{a['adduct']:<14} m/z {a['mz']:>10.4f} -> M = {M:.5f} Da  ({1e6 * (M / M_WAAR - 1):+9.2f} ppm t.o.v. waarheid)")
M_PIPE = median(Ms)                          # harness_t9.py:326-329: nanmedian over de acquisities
VENSTER = max(0.003, abs(M_PIPE) * 30e-6)    # catalogus + expansie: max(3 mDa, 30 ppm)
print(f"mediaan M_pipe = {M_PIPE:.5f} Da | waarheid {M_WAAR:.5f} Da | verschil {1e6 * (M_PIPE / M_WAAR - 1):+.2f} ppm")
print(f"venster +/- {VENSTER * 1e3:.2f} mDa  ->  waarheid valt {'BINNEN' if abs(M_PIPE - M_WAAR) <= VENSTER else 'BUITEN'} het venster")
''', ns))
    out.append(cell('''
theo = [(a['n'] * M_WAAR + a['delta'] - a['z'] * ME) / abs(a['z']) for a in ACQ]   # theoretische ion-m/z van de waarheid
assert all(abs(t - a['theo']) < 1e-6 for t, a in zip(theo, ACQ))
ppm = [1e6 * (a['mz'] / t - 1) for a, t in zip(ACQ, theo)]
rmse = (sum(p * p for p in ppm) / len(ppm)) ** 0.5   # afwijking t.o.v. de gelabelde theoretische ionmassa
print('getekende residuen (ppm):', ', '.join(f'{p:+.3f}' for p in ppm))
print(f'RMSE = sqrt({sum(p * p for p in ppm):.3f} / {len(ppm)}) = {rmse:.3f} ppm')
''', ns))
    # --- step 3: candidate path, class assessment, dataset hits
    comp = c['composition']; L = c['library']
    out.append('<h3>Stap 3 &middot; Kandidatenpad, klassebeoordeling en hits uit de dataset</h3>')
    out.append(f'<p>Pool na voorbereiding: <b>{comp["n"]}</b> metrische sleutels (ruw paneel {comp["raw_rows"]} rijen, {comp["raw_duplicate_keys"]} dubbele sleutels). '
               f'Vlaggen (kunnen overlappen): {comp["expansion"]} expansie (gegenereerde varianten van een ouder), {comp["pubchem"]} PubChem (eigen index, venster max(3 mDa, 10 ppm)), '
               f'{comp["t2"]} T2 (tailoring-producten van bibliotheekanalogen), {comp["coconut"]} COCONUT-lid. Kandidaten zonder expansie-, T2- of PubChem-vlag komen uit de catalogus.</p>')
    cls = c['cls']
    expl = {'class1': 'Klasse 1: de andere referentiespectra van dezelfde structuur blijven in de bibliotheek, dus een <b>directe bibliotheekmatch</b> (dmax, emax, n_hit) is mogelijk.',
            'class2': 'Klasse 2: alle spectra van de waarheid zijn uit de bibliotheek verborgen; de structuur staat nog in de catalogus. Herkenning moet komen uit <b>fragment- en vingerafdrukfeatures en priors</b>.',
            'class3': 'Klasse 3 (novel): spectra verborgen <b>en</b> de waarheid uit de catalogus; ze keert alleen terug via COCONUT, PubChem of als de expansie haar regenereert.'}[cls]
    out.append(f'<div class="box">{expl} In deze casus: <b>{L["same_structure_spectra_outside_view"]}</b> trainingsspectra van dezelfde structuur buiten deze view'
               + (f' (per bron: {esc(", ".join(f"{k} {v}" for k, v in L["by_library"].items()))}; per adduct: {esc(", ".join(f"{k} {v}" for k, v in L["by_adduct"].items()))}).' if L['same_structure_spectra_outside_view'] else '.') + '</div>')
    tf = (tcard or {}).get('features') or {}
    trow = R.get(truth, {}) if truth else {}
    hits = [('Directe bibliotheekmatch dmax (beste cosinus, max over acquisities)', trow.get('dmax'), 'Aantal acquisities met match &ge; 0,5 / &ge; 0,7', f'{f(trow.get("n_hit05"), 0)} / {f(trow.get("n_hit07"), 0)}'),
            ('Entropie-match emax', trow.get('emax'), 'Keer bibliotheek-top-1 (top1cnt)', f(trow.get('top1cnt'), 0)),
            ('Gemiddelde bibliotheekscore (library)', trow.get('library'), 'Analoog-score (Tanimoto naar 8 buren)', f(trow.get('analog'), 3)),
            ('NP-bibliotheek (koninkrijk)', 'KB', 'Kanaal van de waarheid', channel((tcard or {}).get('flags')) if truth else 'niet in pool'),
            ('NP-gelijkenis (LR-score; &gt; 0 = NP-achtig; informatief, geen E5-feature)', npl((tcard or {}).get('np_likeness_q')), 'Fragmentverklaring v2_int12w / vingerafdruk fp_mlp', f'{f(trow.get("v2_int12w"))} / {f(trow.get("fp_mlp"))}')]
    out.append('<table><tr><th colspan="4">Hits van de juiste structuur in de dataset</th></tr>' + ''.join(
        f'<tr><td>{a}</td><td class="n">{(kbadges((tcard or {}).get("kingdom_bits", 0)) if b == "KB" else f(b))}</td><td>{cc}</td><td>{d}</td></tr>' for a, b, cc, d in hits) + '</table>')
    cnt = {n: sum(1 for v in km.values() if v & (1 << b)) for b, n in enumerate(KB)}
    out.append('<p class="small"><b>Tussenklasse koninkrijk over de hele pool</b> (kandidaten met die bit in de NP-bibliotheek, opgezocht met de metrische sleutel): '
               + ', '.join(f'{KB_NL[n]} {v}' for n, v in cnt.items()) + f'; zonder NP-bibliotheekvermelding {c["pool"] - len([v for v in km.values() if v])}.</p>')
    if L['examples']:
        out.append('<table><tr><th colspan="5">Voorbeelden van trainingsspectra van dezelfde structuur (buiten deze view)</th></tr><tr><th>train-rij</th><th>bron</th><th>adduct</th><th>instrument</th><th>precursor m/z</th></tr>'
                   + ''.join(f'<tr><td>{esc(e["source_row"])}</td><td>{esc(e["ingest_lib"])}</td><td>{esc(e["adduct"])}</td><td>{esc(e["instrument_type"] or "–")}</td><td class="n">{f(e["precursor_mz"], 4)}</td></tr>'
                             for e in L['examples'][:6]) + '</table>')
    if cid == 'C1-10':
        out.append('<div class="box warn"><b>Tussenklasse gemist door sleutelalias (defect D1).</b> De NP-bibliotheek kent deze structuur onder de standaardsleutel '
                   '<code>ZFHSKBJBODQVBX</code> als <i>plant + COCONUT + LOTUS</i>, maar de BIO-stap zoekt met de metrische sleutel <code>ILRJTHUJAPUSAV</code> '
                   '(canonieke tautomeer) en vindt niets. Daardoor krijgt de waarheid hier geen BIO-bonus. In deze casus maakt dat niets uit (directe match 0,997), '
                   'maar bij tautomeergevoelige structuren kost het tot +0,21 score.</div>')
    # --- step 4: E5 decomposition
    show = []
    for k, x in cands.items():
        if k == 'TRUTH_ABSENT':
            continue
        if any(r in x['roles'] for r in ('truth', 'E0 #1', 'E5 #1', 'E1U #1', 'mass #1', 'Codex #1')):
            show.append(k)
    SHOW = [{'naam': ' / '.join(cands[k]['roles'][:2]) + f' k{kn[k]}', **{c2: R[k][c2] for c2 in ('_zP', '_zB', '_zS', '_zR4b', '_zR4s', 'pop_e1', '_e5', 'baseline')}} for k in show]
    out.append('<h3>Stap 4 &middot; Vijf rangschikkers &rarr; E5</h3>')
    out.append('<p>Elk van de vijf LightGBM-rangschikkers (3 seeds gemiddeld) geeft een score die per view wordt gestandaardiseerd (z-score). '
               'E5 = 0,40&middot;z<sub>P</sub> + 0,20&middot;z<sub>B</sub> + 0,15&middot;z<sub>S</sub> + 0,10&middot;z<sub>R4b</sub> + 0,15&middot;z<sub>R4s</sub> + 0,15&middot;pop_e1 '
               '(P = audit-v4 Rplusfp, B/S = h2e-rkfix E_bal/E_spec, R4b/R4s = h2g extratrees bal/spec; pop_e1 = documentatieprior).</p>')
    out.append(cell('''
W = {'P': .40, 'B': .20, 'S': .15, 'R4b': .10, 'R4s': .15}
for r in SHOW:
    termen = {k: W[k] * r['_z' + k] for k in W}
    e5 = sum(termen.values()) + .15 * r['pop_e1']
    assert abs(e5 - r['_e5']) < 1e-6         # gelijk aan de opgeslagen _e5
    print(f"{r['naam']:<26}" + ' '.join(f"{k}:{v:+.3f}" for k, v in termen.items()) + f" pop:{.15 * r['pop_e1']:+.3f} = E5 {e5:.4f}")
    print(f"{'':<26}som rangschikkers {sum(termen.values()):.3f} | documentatieprior {.15 * r['pop_e1']:.3f}")
''', {'SHOW': SHOW}))
    # --- step 5: M1-BIO replay
    G = [{'k': r['cand_key'], 'e5': r['_e5'], 'stored': r['baseline']} for r in g]
    nsb = {'G': G, 'KM': km, 'SHOWK': {k: f'k{kn[k]}' for k in show}, 'math': math}
    out.append('<h3>Stap 5 &middot; BIO-prior (koninkrijk) &rarr; E0</h3>')
    out.append('<p>De NP-bibliotheek (LOTUS 2026-04-13, NPAtlas, COCONUT; 478.914 structuren) geeft per sleutel bits: plant, schimmel, bacterie, dier, COCONUT, LOTUS, NPAtlas. '
               'De BIO-stap bepaalt eerst welk koninkrijk de top-15 domineert (gewicht 1/log<sub>2</sub>(rang+1)) en beloont daarna kandidaten in de top-150 die daarbij passen.</p>')
    out.append(cell('''
order = sorted(G, key=lambda r: (-r['e5'], r['k']))          # volgorde op E5
q = [0.0] * 4                                               # plant, schimmel, bacterie, dier
for rang, r in enumerate(order[:15], 1):
    m = KM.get(r['k'], 0) & 15
    for b in range(4):
        if m & (1 << b): q[b] += 1 / math.log2(rang + 1)
s = sum(q); q = [x / s for x in q] if s else q
print('koninkrijkprofiel top-15:', ', '.join(f'{n} {v:.2f}' for n, v in zip(('plant', 'schimmel', 'bacterie', 'dier'), q)))
bonus = {}
for r in order[:150]:
    m = KM.get(r['k'], 0); k4 = m & 15
    if not k4: continue
    cv = [1.0 if k4 & (1 << b) else 0.0 for b in range(4)]; cv = [x / sum(cv) for x in cv]
    r1, c1 = (max(-1, min(1, 2 * sum(a * b for a, b in zip(q, cv)) - .35)), .75 if m & (32 | 64) else .50) if s else (.25, .40)
    bonus[r['k']] = .28 * r1 * c1                            # w = 0,28
diff = max(abs(r['e5'] + bonus.get(r['k'], 0) - r['stored']) for r in G)
print(f"{len(bonus)} {'kandidaat krijgt' if len(bonus) == 1 else 'kandidaten krijgen'} een BIO-term; max |E5 + BIO - opgeslagen E0| over de pool = {diff:.1e}")
for k, naam in SHOWK.items():
    r = next(x for x in G if x['k'] == k)
    print(f"{naam:>6}: E5 {r['e5']:.4f} + BIO {bonus.get(k, 0):+.4f} = E0 {r['e5'] + bonus.get(k, 0):.4f}")
''', nsb))
    # --- step 6: orderings table
    out.append('<h3>Stap 6 &middot; Ordening en uitkomst (zoals in de review-tabel)</h3>')
    def top_of(stage):
        return chk['stages'][stage]['top10'][0]
    tbl = []
    for name, stage in (('Massa', 'mass'), ('E5', 'e5'), ('E0 met BIO', 'e0')):
        t1 = top_of(stage); rk = chk['stages'][stage]['truth_rank']
        tbl.append((name, f'k{t1["k"]}', t1['label'] == 1, rk, abs(R[t1['cand_key']]['mass_error_ppm'])))
    e1 = st.get('e1u')
    if e1:
        tbl.append(('E1U', f'k{e1["top"]["candidate"]}', e1['top']['is_reference'], e1['truth_rank'], e1['top']['abs_error_ppm']))
    else:
        e1k = next((k for k, x in cands.items() if 'E1U #1' in x['roles']), None)
        tbl.append(('E1U', f'k{kn[e1k]}' if e1k else '–', False, None, abs(R[e1k]['mass_error_ppm']) if e1k else None))
    cx = c['codex']; ctop = cx['challenger'] if cx.get('swap') else cx.get('leader')
    tbl.append(('E0 + Codex-wissel', f'k{kn[ctop]}' if ctop in kn else '–', ctop == truth, cx.get('truth_rank_after'), abs(R[ctop]['mass_error_ppm']) if ctop in R else None))
    out.append('<table><tr><th>Ordening</th><th>Top-1</th><th>Juist?</th><th>Rang waarheid</th><th>RR@25</th><th>Top-1 |ppm|</th><th>Bijdrage ppm&sup2;</th></tr>' + ''.join(
        f'<tr class="{"truth" if ok else ""}"><td>{n}</td><td>{t}</td><td>{"ja" if ok else "nee"}</td><td class="n">{rk if rk else "niet in pool"}</td>'
        f'<td class="n">{f((1 / rk) if rk and rk <= 25 else 0.0, 4)}</td><td class="n">{f(p)}</td><td class="n">{f(p * p if p is not None else None)}</td></tr>'
        for n, t, ok, rk, p in tbl) + '</table>')
    out.append('<p class="small">RR@25 = 1/rang als de rang &le; 25, anders 0. Top-1 |ppm| = massa-afwijking van de top-1-kandidaat t.o.v. de pijplijnmassa; de bijdrage is het kwadraat. '
               'Massa sorteert op |ppm| oplopend, E5/E0 op score aflopend, gelijke waarden op sleutel. E1U uit case_evidence.json. '
               '<b>Isomeren hebben exact dezelfde |ppm|:</b> massa kan ze niet scheiden. De massavolgorde valt dan terug op de alfabetische sleutel; '
               'daarom is de massa-top-1 vaak k1 en staat de waarheid op een willekeurige plek tussen haar isomeren.</p>')
    if truth:
        PPM = {k: R[k]['mass_error_ppm'] for k in R}
        out.append(cell('''
p_w = PPM[WAAR]
lager = sum(p < p_w for p in PPM.values()); gelijk_eerder = sum(p == p_w and k < WAAR for k, p in PPM.items())
print(f"waarheid |ppm| = {p_w:.4f}; {lager} kandidaten lager; {gelijk_eerder} gelijk met kleinere sleutel")
print(f"massarang = 1 + {lager} + {gelijk_eerder} = {1 + lager + gelijk_eerder}")
assert 1 + lager + gelijk_eerder == OPGESLAGEN    # = rang in case_evidence.json
''', {'PPM': PPM, 'WAAR': truth, 'OPGESLAGEN': chk['stages']['mass']['truth_rank']}))
    # --- step 7: Codex swap
    out.append('<h3>Stap 7 &middot; Gecontroleerde top-1-wissel (Codex, issue #148)</h3>')
    if cx.get('in_bundle'):
        SL = [{'k': s_['k'], 'rang': s_['baseline_rank'], 'dmax': s_['dmax'], 'score': s_['score']} for s_ in cx['shortlist']]
        out.append(cell('''
for s in sorted(SL, key=lambda s: s['rang']):
    print(f"k{s['k']:<5} E0-rang {s['rang']:>4.0f}  dmax {s['dmax']:.3f}  wisselscore {s['score']:+.3f}")
leider = min(SL, key=lambda s: s['rang']); uitdager = max(SL, key=lambda s: (s['score'], -s['rang']))
voordeel = uitdager['score'] - leider['score']
wissel = uitdager is not leider and leider['dmax'] < 0.70 and voordeel >= 0.5
print(f"leider k{leider['k']} (dmax {leider['dmax']:.3f}), uitdager k{uitdager['k']}: voordeel {voordeel:+.3f} -> wissel: {'JA' if wissel else 'nee'}")
print("regels: wissel alleen als voordeel >= 0,5 EN de leider geen directe match >= 0,70 heeft (LOCK)")
assert wissel == OPGESLAGEN_WISSEL and abs(voordeel - OPGESLAGEN_VOORDEEL) < 1e-9   # = predict_swaps op node2
''', {'SL': SL, 'OPGESLAGEN_WISSEL': bool(cx['swap']), 'OPGESLAGEN_VOORDEEL': cx['advantage']}))
    # --- step 8: structures
    out.append('<h3>Stap 8 &middot; Structuren: juiste SMILES tegenover de top-1-kandidaten</h3><div class="mols">')
    cards = [(truth or 'TRUTH_ABSENT', 'Juiste structuur (training)' + (f' &middot; k{kn[truth]}' if truth else ' &middot; niet in pool'))]
    for role in ('E0 #1', 'E5 #1', 'E1U #1', 'Codex #1', 'mass #1'):
        k = next((k for k, x in cands.items() if role in x['roles']), None)
        if k and k != truth and k not in [a for a, _ in cards]:
            cards.append((k, f'{" / ".join(cands[k]["roles"])} &middot; k{kn[k]}'))
    out.extend(mol_card(cands[k], cap) for k, cap in cards[:4])
    out.append('</div>')
    # --- step 9: feature profile per step (truth vs top-1s)
    out.append(feature_profile(c, R, kn, truth, cands))
    # --- step 10: candidate table (E0 top 6 + role holders), SMILES on its own row
    out.append('<h3>Stap 10 &middot; Alle getoonde kandidaten</h3>')
    trs = []
    for k, x in sorted(((k, x) for k, x in cands.items() if k != 'TRUTH_ABSENT'), key=lambda kv: kv[1]['rank_e0']):
        r = R[k]; cls_ = "truth" if k == truth else ("top" if x["rank_e0"] == 1 else "")
        trs.append(f'<tr class="{cls_}"><td><b>k{kn[k]}</b></td><td>{esc(", ".join(x["roles"]))}</td><td>{esc(x.get("formula", ""))}</td><td>{channel(x["flags"])}</td><td>{kbadges(x["kingdom_bits"])}</td>'
                   f'<td class="n">{f(abs(r["mass_error_ppm"]), 2)}</td><td class="n">{f(r["dmax"])}</td><td class="n">{f(r["emax"])}</td><td class="n">{f(r["fp_mlp"])}</td>'
                   f'<td class="n">{f(r["v2_int12w"])}</td><td class="n">{f(r["pop_e1"])}</td><td class="n">{f(r["_e5"])}</td><td class="n">{f(r["baseline"] - r["_e5"])}</td>'
                   f'<td class="n">{f(r["baseline"])}</td><td class="n">{x["rank_e0"]}</td></tr>'
                   f'<tr class="{cls_}"><td></td><td colspan="14" class="smi">{esc(x["cand_smiles"])}</td></tr>')
    out.append('<table><tr><th>k</th><th>rol</th><th>formule</th><th>herkomst</th><th>koninkrijk</th><th>|ppm|</th><th>dmax</th><th>emax</th><th>fp_mlp</th>'
               '<th>v2_int12w</th><th>pop_e1</th><th>E5</th><th>BIO</th><th>E0</th><th>E0-rang</th></tr>' + ''.join(trs) + '</table>')
    par = [(k, x) for k, x in cands.items() if x.get('parent_smiles')]
    if par:
        out.append('<p class="small"><b>Expansie-ouders:</b> ' + '; '.join(f'k{kn[k]} is gegenereerd uit <span class="smi">{esc(x["parent_smiles"])}</span>' for k, x in par) + '</p>')
    if cid in DIAG:
        titel, code = DIAG[cid]
        out.append(f'<h3>{titel}</h3>')
        out.append(cell(code, {'M_WAAR': c['truth_info']['exact_mass'],
                               'SPECTRA': [(a['source_row'], a['adduct'], a['instrument'], a['peaks']) for a in c['acquisitions']]}))
    return '\n'.join(out)


def overview():
    hdr = '<tr><th>Casus</th><th>Klasse</th><th>Juiste SMILES (training)</th><th>Pool</th><th>Massa</th><th>E5</th><th>E0+BIO</th><th>E1U</th><th>E0+wissel</th><th>Top-1 E0 (SMILES)</th></tr>'
    trs = []
    for cid in ORDER:
        c = T['cases'][cid]; chk = CHK[cid]; ev = CE[cid]; st = ev.get('stages') or {}
        t0 = chk['stages']['e0']['top10'][0]['cand_key']; x = c['candidates'].get(t0, {})
        rr = lambda r: f'{r}' if r else '–'
        trs.append(f'<tr><td><b>{cid}</b></td><td>{c["cls"][-1]}</td><td class="smi">{esc(c["truth_smiles_train"][0])}</td><td class="n">{c["pool"]}</td>'
                   f'<td class="n">{rr(chk["stages"]["mass"]["truth_rank"])}</td><td class="n">{rr(chk["stages"]["e5"]["truth_rank"])}</td><td class="n">{rr(chk["stages"]["e0"]["truth_rank"])}</td>'
                   f'<td class="n">{rr((st.get("e1u") or {}).get("truth_rank"))}</td><td class="n">{rr(c["codex"].get("truth_rank_after"))}</td><td class="smi">{esc(x.get("cand_smiles", ""))}</td></tr>')
    return '<table>' + hdr + ''.join(trs) + '</table>'


def mrr45():
    ns = {'CE': list(CE.values())}
    return cell('''
mrr = {}
for c in CE:
    for st in ('mass', 'e5', 'e0', 'e1u'):
        r = ((c.get('stages') or {}).get(st) or {}).get('truth_rank')
        mrr.setdefault((c['class'], st), []).append(1 / r if r and r <= 25 else 0.0)
for cls in ('class1', 'class2', 'class3'):
    print(cls, '  '.join(f"{st}: {sum(mrr[(cls, st)]) / len(mrr[(cls, st)]):.4f}" for st in ('mass', 'e5', 'e0', 'e1u')))
''', ns)


def main():
    parts = [f'<!DOCTYPE html><html lang="nl"><head><meta charset="utf-8"><title>CASMI26 vijf casussen stap voor stap</title><style>{CSS}</style></head><body>']
    parts.append('<h1>CASMI26 &middot; Vijf casussen stap voor stap</h1><div class="sub">Van trainingsspectrum naar SMILES: alle stappen van onze rangschikking, '
                 'met de features per stap, de klassebeoordeling, het biologische koninkrijk en de hits uit de dataset. Claude, 8 december 2026. Harnesscijfers op R3DEV, geen leaderboardcijfers.</div>')
    parts.append('<h2>Samenvatting</h2>' + overview())
    parts.append('''<div class="box"><b>Leeswijzer.</b> De vijf casussen dekken alle uitkomsttypen:
<ul>
<li>C1-04: bijna goed, rang 2, opgelost door een gecontroleerde wissel;</li>
<li>C1-10: goed dankzij een directe bibliotheekmatch;</li>
<li>C1-01: recall-verlies door de massamediaan;</li>
<li>C2-08 en C3-04: E1U lost het op, E0 niet.</li>
</ul>
De k-nummers zijn de positie van de kandidaat in de alfabetisch gesorteerde pool, zoals in de review (Alexander/Codex). C1-04 heeft daarnaast een eigen PDF van Codex
(<code>casmi26_c1-04_rangdiagnose_nl.pdf</code>, issue #148); de cijfers hieronder zijn er onafhankelijk mee in overeenstemming.</div>''')
    parts.append('<h2>Hoe het model werkt</h2><table><tr><th>Stap</th><th>Wat er gebeurt</th><th>Gebruikte features / data</th></tr>' + ''.join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{cc}</td></tr>' for a, b, cc in [
        ('1 Meetcontext', 'Per molecule 1 of meer MS/MS-acquisities met adduct, instrument, botsingsenergie en piekenlijst.', 'adduct, ionisatiemodus, instrument, CE, m/z-pieken'),
        ('2 Neutrale massa', 'Per acquisitie M = (m/z&middot;|z| &minus; &Delta;<sub>adduct</sub> + z&middot;m<sub>e</sub>)/n; daarna de <b>mediaan</b> over de acquisities.', 'precursor m/z, adductregels (numeric_contract)'),
        ('3 Kandidaten', 'Catalogus (trainingsstructuren) + COCONUT binnen max(3 mDa, 30 ppm); eigen PubChem-index binnen max(3 mDa, 10 ppm); expansie genereert varianten van ouderstructuren; T2 voegt producten toe van massagestuurde tailoring-transformaties op de top-k bibliotheekanalogen van de query.', 'massa, formule, kanaalvlaggen'),
        ('4 Evidence', 'Bibliotheekzoektocht per acquisitie (cosinus en spectrale entropie), fragmentverklaring, vingerafdruk-MLP, fysisch-chemische kenmerken.', 'dmax, dmargin, n_hit05/07, top1cnt, emax, library, analog, v2_int12w, fp_mlp, rep_*, tpsa, hbd, ...'),
        ('5 E5', 'Vijf LightGBM-rangschikkers, z-score per view, gewogen som + 0,15&middot;pop_e1.', 'alle evidence + priors'),
        ('6 E0 (met BIO)', 'Koninkrijkprofiel van de E5-top-15; passende kandidaten in de top-150 krijgen tot +0,28&middot;r&middot;c.', 'koninkrijkbits plant/schimmel/bacterie/dier + LOTUS/NPAtlas'),
        ('7 E1U', 'LambdaRank (e_arms.py) op de r3-features plus het U-blok (UltraMS-familie, U-head v1 68971f65, zonder Search), getraind op R3TRAIN. In deze PDF alleen de opgeslagen uitkomst.', 'r3-features + U-blok-scores'),
        ('8 Wissel (Codex)', 'E0-top-12 + tot 6 bibliotheekgetuigen; LightGBM-score; de top-1 wisselt alleen bij voordeel &ge; 0,5 en als de leider geen directe match &ge; 0,70 heeft.', '24 paneelfeatures, model 87e7d0fa'),
        ('9 Metriek', 'Metrische sleutel = InChIKey-14 na stereoverwijdering en canonieke tautomeer; RR@25 = 1/rang (&le; 25); MRR@25 = gemiddelde.', 'numeric_contract.identity')]) + '</table>')
    parts.append('''<h3>Klassebeoordeling in de harness (harness_t9.py)</h3><table><tr><th>Klasse</th><th>Bibliotheek</th><th>Kandidaten</th><th>Wat moet het werk doen</th></tr>
<tr><td>1</td><td>alleen de query-spectra zelf (zelfde identiteit en bron) eruit; spectra van dezelfde structuur uit andere bronnen blijven staan</td><td>catalogus + expansie</td><td>directe bibliotheekmatch (dmax/emax), daarna isomeeronderscheid</td></tr>
<tr><td>2</td><td>alle spectra van de waarheid verborgen</td><td>catalogus (met waarheid) + expansie</td><td>fragmentverklaring, vingerafdruk, priors (BIO, populariteit)</td></tr>
<tr><td>3 (novel)</td><td>spectra van de waarheid en (standaard) van analogen met Tanimoto &ge; 0,7 verborgen</td><td>catalogus <b>zonder</b> waarheid + expansie; COCONUT/PubChem</td><td>de waarheid moet via COCONUT/PubChem of expansie terugkomen; daarna als klasse 2</td></tr></table>
<h3>Tussenklassen die onderweg worden bepaald</h3><ul>
<li><b>Kanaalklasse</b> van elke kandidaat: catalogus, COCONUT, PubChem, expansie of T2.</li>
<li><b>Biologisch koninkrijk</b> uit de NP-bibliotheek: plant, schimmel, bacterie, dier, plus de bronvlaggen COCONUT, LOTUS en NPAtlas.</li>
<li><b>Koninkrijkprofiel</b> van de top-15: welk organismetype de kandidatenlijst domineert. De BIO-term beloont kandidaten die daarbij passen.</li>
<li><b>Bibliotheekklasse</b> van de query: is er een directe match &ge; 0,5 of &ge; 0,7? De Codex-wissel blokkeert bij &ge; 0,70.</li></ul>''')
    parts.append('<h3>Controle: MRR@25 van de 45 review-cases per klasse</h3><p>Dezelfde getallen als in de Alexander/Codex-review (E0 klasse 1 0,5957; E1U klasse 3 0,4400):</p>' + mrr45())
    for cid in ORDER:
        parts.append(case_section(cid))
    parts.append('<div class="page"></div><h2>Wat de juiste SMILES op rang 1 zou zetten</h2><table><tr><th>Casus</th><th>Oorzaak</th><th>Logica die het oplost</th><th>Status</th></tr>' + ''.join(
        f'<tr><td><b>{a}</b></td><td>{b}</td><td>{cc}</td><td>{d}</td></tr>' for a, b, cc, d in [
            ('C1-04', 'Gegenereerde isomeer k500 (expansie en T2, geen bibliotheekmatch) wint bij alle vijf rangschikkers op fp_mlp en fragmentdekking van de waarheid, die de enige directe match heeft (dmax 0,557). emax is 0 omdat entropie alleen voor de 32 beste bibliotheekrijen per acquisitie wordt berekend (ENT_ROWS = 32); het kanaal werkt (C1-10: emax 1,0).', 'Gecontroleerde wissel naar een bibliotheekgetuige (Codex). Massa-aanpassingen helpen hier niet: k350 en k500 hebben dezelfde formule en dus dezelfde |ppm|.', 'Gemeten: R3DEV MRR@25 0,5068 &rarr; 0,5283, 25 rang-1-winsten, 0 verliezen (Codex, issue #148).'),
            ('C1-10', 'Gaat goed (dmax 0,997); de BIO-term mist de waarheid door de sleutelalias (metrisch vs. standaard).', 'BIO-opzoeking met beide sleutels (defect D1).', 'Voorstel; effect nog niet gemeten.'),
            ('C1-01', 'Drie triple-quad-spectra (LC-ESI-QQ) met nominale precursor 247,0000 trekken de mediaan naar &minus;220 ppm; de waarheid valt buiten het venster.', 'Resolutiebewuste massa: precursors met nominale massa uitsluiten of per acquisitie zoeken (unie van vensters). Daarna kan de bibliotheek (135 spectra) haar vinden.', 'Recall-hefboom: in notebook A stijgt de gewogen poolrecall van 0,852 naar 0,941 als de massa klopt. De rang na deze fix is niet gemeten.'),
            ('C2-08', 'Vier van de vijf rangschikkers verkiezen de waarheid (betere fragmentverklaring, v2_int12w 0,889 tegen 0,793). De documentatieprior pop_e1 (9,00 tegen 13,85 voor het veel beschreven nonaanzuur) geeft nonaanzuur in E5 een voorsprong; BIO (+0,177 tegen +0,032) haalt die niet in.', 'E1U (zet haar op 1), of pop_e1 gericht dempen binnen een formulegroep. Pop helemaal weglaten werkt niet (rekencel hieronder). Esterregel (stap 11): ion na verlies van CH<sub>3</sub>OH wel, ion na verlies van H<sub>2</sub>O niet.', 'Gerichte demping getoetst (prereg bfaf1e27): verlaagt op R3TRAIN het klassegemiddelde bij elke dempingssterkte, niet aanbevolen. Esterregel: signaal in 1 van 3 trainingsspectra (0,9 %), dus zwak. Niet gebouwd.'),
            ('C3-04', 'TG-positie-isomeren met identieke spectrale evidence (fp_mlp 0,959; v2_int12w 0,362). In klasse 3 staat de COCONUT-vlag van de waarheid bewust op 0 (HX-00b: een nieuwe structuur komt zonder catalogusvlag binnen); haar catalogus-isomeren hebben vlag 1. De bal-modellen P en B gebruiken die vlag en zetten de isomeren hoger; S (zonder coconut en rk) zet de waarheid boven k364.', 'E1U (rang 1). Intensiteitsregel voor sn-2 (stap 11): bij [M+NH<sub>4</sub>]<sup>+</sup> is verlies van het sn-2-vetzuur onderdrukt, dus de verhouding van de twee DAG-ionen onderscheidt 18:3/18:3/18:0 van 18:3/18:0/18:3.', 'Beide DAG-ionen aanwezig; verhouding 2,3 (orbitrap) en 1,1 (ion trap). De ion trap past bij de waarheid, de orbitrap ligt op de grens. Kalibratie op TG-standaarden nodig (ook het type vetzuur be&iuml;nvloedt de verhouding). Niet gebouwd.')]) + '</table>')
    parts.append(punten_en_ablatie())
    parts.append('<h2>Herkomst en reproductie</h2><table><tr><th>Bestand</th><th>sha256</th><th>Bron</th></tr>' + ''.join(
        f'<tr><td>{esc(n)}</td><td class="smi">{h}</td><td>{s}</td></tr>' for n, h, s in [
            (TRACE.name, SHA[TRACE.name], 'node2_case_trace.py (alleen lezen op node2; RDKit ' + esc(T['rdkit']) + ', train ' + T['train_sha256'][:12] + '…, numeric_contract ' + T['numeric_contract_sha256'][:12] + '…)'),
            (CHECK.name, SHA[CHECK.name], 'Kaggle-kernel develuse/casmi26-five-case-extract (45/45 cases zonder afwijking t.o.v. case_evidence)'),
            (ROWS_P.name, SHA[ROWS_P.name], 'idem; alle 97 e5full-kolommen van de 45 views (develuse/casmi26-e5full-foldsafe)'),
            (CEV.name, SHA[CEV.name], 'docs/paper_review_20261208/case_evidence.json (PR #143)'),
            ('panel.lgb.txt (Codex)', T['codex_model_sha256'], '/mnt/pmem1/casmi26/runs/c104_context_20261208/inference_bundle; predict_swaps ongewijzigd overgenomen')]) + '</table>'
        '<p class="small">Scripts: <code>experiments/spectrum_to_smiles_20261208/five_cases/</code> (build_extract_kernel.py, node2_case_trace.py, build_five_case_pdf.py). '
        'Alle rekencellen zijn bij het bouwen uitgevoerd; de asserts vergelijken met de opgeslagen scores. Externe annotaties zijn niet gebruikt: het koninkrijk komt uit de eigen NP-bibliotheek die het model zelf gebruikt.</p>')
    parts.append('</body></html>')
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / 'CASMI26_vijf_casussen_NL.html'; p.write_text('\n'.join(parts), encoding='utf-8')
    print(json.dumps({'html': str(p), 'bytes': p.stat().st_size, 'cells': CELLN[0]}))


if __name__ == '__main__':
    main()
