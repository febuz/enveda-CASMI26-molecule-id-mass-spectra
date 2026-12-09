"""Version 2 of CASMI26_vijf_casussen_NL.pdf (Claude, 9 December 2026).

v1 = the 41-page PDF of 8 December 2026 (original five-case walkthrough plus Codex's Antigravity update). v2 keeps all of
v1 and puts four new pages in front:
  1. what has improved since v1 (measured), including where the submitted finalists are still worse on these cases;
  2. per case: v1 status, what was measured since, what it explains;
  3. the improvements in the pipeline ("op stapel"), with status, evidence, blocker and deadline;
  4. the 11-model audit (from inputs/models_audit.json).
It also adds a short "Actualisatie v2" box under each case band.

Inputs (all read-only): the archived v1 HTML; the finalist replay evidence of Safe (v2s) and RiskOn (v2r) in the c104
worktree; the Kaggle run stats; Codex's C1-01 receipt (commit 4cffcdac, copied to inputs/); optional inputs/models_audit.json
(rows for the 11-model audit; without it that row says the audit is running). Ranks with the rank-1 swap switched off are
recomputed with the replay's own order_group(). Labels are used only for evaluation, never for selection.
Output: output/pdf/CASMI26_vijf_casussen_NL.pdf (+ .html, receipt); v1 is archived under output/pdf/archive/v1_20261208/.
Usage: python3 build_five_case_v2.py   (rerunnable; always starts from the archived v1)
"""
import ast
import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[1]
PDFDIR = WT / 'output/pdf'
ARCH = PDFDIR / 'archive/v1_20261208'
C104 = Path('/Users/develuse/Kaggle/CASMI/worktrees/c104-context-ranking-20261208/output/pdf')
REPLAY = WT / 'experiments/finalist_replay_20261209/replay.py'
RECEIPT_C101 = HERE / 'inputs/c1_01_receipt_4cffcdac.json'
MODELS = HERE / 'inputs/models_audit.json'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
ORDER = ['C1-04', 'C1-10', 'C1-01', 'C2-08', 'C3-04']
NAME = 'CASMI26_vijf_casussen_NL'
digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def archive_v1():
    ARCH.mkdir(parents=True, exist_ok=True)
    for suffix in ('.html', '.pdf', '_update_receipt.json'):
        src, dst = PDFDIR / f'{NAME}{suffix}', ARCH / f'{NAME}{suffix}'
        if not dst.exists():
            shutil.copy2(src, dst)
    assert digest(ARCH / f'{NAME}.pdf').startswith('3832a2a3'), 'archived v1 PDF is not the 41-page v1'


def table(headers, rows, widths=None):
    cols = ''.join(f'<col style="width:{w}%">' for w in widths) if widths else ''
    head = ''.join(f'<th>{escape(str(h))}</th>' for h in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows)
    return f'<table>{cols}<tr>{head}</tr>{body}</table>'


def nl(x, n=4):
    return format(x, f'.{n}f').replace('.', ',')


def rr(r):
    return 1 / r if r is not None and 1 <= r <= 25 else 0.0


def order_group():
    tree = ast.parse(REPLAY.read_text())
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'order_group')
    ns = {}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(REPLAY), 'exec'), ns)
    return ns['order_group']


def load():
    v1_case = {c['case']: c for c in json.loads((C104.parent.parent / 'docs/paper_review_20261208/case_evidence.json').read_text())['cases']}
    ev = {tag: {c['case']: c for c in json.loads((C104 / tag / 'cases_evidence.json').read_text())['cases']} for tag in ('v2s', 'v2r')}
    stats = json.loads((C104 / 'v2s/kaggle_run_stats.json').read_text())['runs']
    manifest = {tag: json.loads((C104 / tag / 'manifest.json').read_text()) for tag in ('v2s', 'v2r')}
    c101 = json.loads(RECEIPT_C101.read_text())
    og = order_group()
    cases = {}
    for cid in ORDER:
        s = v1_case[cid]['stages']
        row = {'cls': v1_case[cid]['class'][-1], 'e0': s['e0']['truth_rank'], 'e1u': s['e1u']['truth_rank'],
               'c104': 1 if cid == 'C1-04' else s['e0']['truth_rank']}
        for tag, prof in (('v2s', 'safe'), ('v2r', 'riskon')):
            c = ev[tag][cid]
            row[prof] = c[prof]['truth_rank'] if c.get(prof) else None
            row[prof + '_swapped'] = bool(c.get(prof) and c[prof]['rank1_swapped'])
        rows = ev['v2s'][cid]['safe']['rows'] if ev['v2s'][cid].get('safe') else []
        if rows:
            reps = [(r['rrf'], r['total_ev_z'], r['leader_z'], r['cand_key'], r['canonical_isomeric_smiles'], i) for i, r in enumerate(rows)]
            for gate, key in ((1.25, 'check_gate125'), (999.0, 'safe_noswap')):
                keys = [x[3] for x in og(reps, gate, False)[0]]
                truth = [r['cand_key'] for r in rows if r['label'] == 1]
                row[key] = keys.index(truth[0]) + 1 if truth and truth[0] in keys else None
            assert row['check_gate125'] == row['safe'], (cid, row)
            top = min(rows, key=lambda r: r['final_rank'])
            tr = next((r for r in rows if r['label'] == 1), None)
            best = max(top['channels'], key=lambda k: top['channels'][k])
            row['top'] = {'alias': top['alias'], 'channel': best, 'value': top['channels'][best], 'l2': top['rank_l2'], 'expansion': top['expansion']}
            row['truth'] = {'alias': tr['alias'], 'l2': tr['rank_l2'], 'e5': tr['rank_e5']} if tr else None
        else:
            row['safe_noswap'] = None
        cases[cid] = row
    return cases, stats, manifest, c101


def opening(cases, stats, manifest, c101):
    routes = [('Historisch E0', 'e0'), ('E0 + C104 (Codex, gemeten)', 'c104'), ('Finalist Safe v3 (replay)', 'safe'),
              ('Finalist RiskOn v1 (replay)', 'riskon'), ('Safe zonder rang-1-wissel (herberekend)', 'safe_noswap'),
              ('Historisch E1U (niet per casus te kiezen)', 'e1u')]
    rank = lambda r: 'afwezig' if r is None else str(r)
    case_rows = [[cid, cases[cid]['cls']] + [rank(cases[cid][k]) for _, k in routes] for cid in ORDER]
    metric_rows = []
    for label, k in routes:
        rs = [cases[c][k] for c in ORDER]
        metric_rows.append([label, nl(sum(rr(r) for r in rs) / 5), f'{sum(r == 1 for r in rs)} van 5', f'{sum(r is not None and r <= 25 for r in rs)} van 5'])
    s = stats['safe']
    views = manifest['v2s']['views_replayed']
    c14 = cases['C1-04']
    h = ['<h1>Versie 2: wat er sinds 8 december is verbeterd</h1>',
         '<div class="sub">9 december 2026 | Claude | v2 van de vijf-casussenrapportage; v1 (41 pagina\'s, 8 december) volgt ongewijzigd na deze vier pagina\'s</div>',
         '<div class="box">Sinds v1 zijn vier dingen bijgekomen: (1) de C104-contextherschikking van Codex is gemerged en op 750 gelabelde views '
         'gereproduceerd; (2) voor C1-01 is de massacorrectie doorgerekend tot in de trainingscatalogus: dapson zit nu in het kandidatenvenster; '
         '(3) beide finalisten zijn ingediend en op dezelfde gelabelde views nagespeeld; (4) de rang-1-wissel van de finalisten is ontleed. '
         'De nieuwe meting laat ook zien waar de ingediende finalisten op deze vijf casussen <b>slechter</b> zijn dan de beste eerdere route; '
         'dat staat hieronder expliciet.</div>',
         '<h2>De vijf casussen per route</h2>',
         table(['Casus', 'Klasse'] + [lab for lab, _ in routes], case_rows, [8, 6, 13, 14, 14, 14, 16, 15]),
         table(['Route', 'MRR@25 over 5', 'Top-1', 'Top-25'], metric_rows, [46, 18, 18, 18]),
         f'<p class="small">De replay draait de beslislaag van de ingediende notebooks na op de gelabelde R3DEV-views ({views} views, folds 0-3; '
         'fold 4 wacht op het CV5-foldmodel), met per view het cv5-foldmodel waarin de casus niet zat. Safe en RiskOn geven op deze vijf casussen '
         'dezelfde rangen. "Zonder rang-1-wissel" is met de eigen ordeningsfunctie van de replay herberekend (drempel 999 in plaats van 1,25). '
         'E1U kan niet per casus met de ware rang gekozen worden en is alleen ter vergelijking opgenomen. De vijf casussen zijn diagnostisch gekozen, '
         'geen onafhankelijke bevestigingsset.</p>',
         '<h2>Verbeterd en gemeten</h2>',
         table(['#', 'Verbetering', 'Wat is gemeten', 'Status'], [
             ['V1', 'C104-contextherschikking (Codex, PR #151, main 481b2cea)',
              'C1-04: de referentie k350 van rang 2 naar 1. Op 750 R3DEV-views MRR@25 0,5068 naar 0,5283, 25 top-1-winsten en 0 verliezen; '
              'volledige batch 3.837 views en 3.083.746 kandidaten; gereproduceerd op node2 en Kaggle-CPU.', 'Gemerged; nog niet in de beslislaag van de finalisten'],
             ['V2', 'C1-01: precisiegewogen massa (Codex, commit 4cffcdac)',
              f'Neutrale massa {nl(c101["old_unweighted_median_neutral_mass_da"], 6)} naar {nl(c101["corrected_neutral_mass_da"], 6)} Da '
              f'({nl(c101["old_mass_error_ppm_posthoc"], 1)} naar {nl(c101["corrected_mass_error_ppm_posthoc"], 2)} ppm). In de trainingscatalogus '
              f'{c101["old_training_catalog_rows"]} naar {c101["corrected_training_catalog_rows"]} rijen ({c101["corrected_training_catalog_metric_keys"]} '
              'metrische sleutels); dapson valt nu binnen het venster. De referentie is pas na de kandidaatgeneratie gebruikt.', 'Pool hersteld in de cataloguslaag; rang niet opnieuw gemeten'],
             ['V3', 'Safe-finalist draait weer',
              f'v1 meldde status ERROR. Safe v3 is COMPLETE op Kaggle ({s["runtime_seconds"]:,} s, {s["molecules"]} moleculen, {s["spectra"]:,} spectra) '
              'en ingediend op 9 december 00:22Z; RiskOn v1 op 01:39Z.'.replace(',', '.'), 'Leaderboardscores nog niet binnen'],
             ['V4', 'Finalisten nagespeeld op gelabelde views',
              f'Eerste meting van de echte beslislaag op deze casussen: zie de tabel hierboven ({views} views, folds 0-3).', 'Voorlopig: fold 4 ontbreekt'],
             ['V5', 'Rang-1-wissel ontleed',
              'In 471 views wisselt de regel 25 keer plaats 1: 5 keer zakt de referentie van 1 naar 2, 0 keer komt zij op 1. MRR@25 zonder wissel '
              '0,4994 naar 0,5026 (317 views) en 0,5549 naar 0,5647 (fold 4, neuraal kanaal neutraal). De verliezen komen van ev_peel_xlib_consensus en ev_formula_docs.',
              'Wissel uit in de v42-build (gemeld door Gemini, nog niet nagespeeld)'],
             ['V6', 'Review van de v42-finalisten',
              'De C1-01-massacorrectie staat in beide v42-notebooks nog niet aan: de ingebedde casmi_final.py kent de optie niet, dus de builder slaat haar stil over. '
              'Gemeld op de bus (9 december 03:40Z) met hersteladvies.', 'Voorkomt een onterechte claim "C1-01 opgelost"'],
         ], [5, 22, 51, 22])]
    warn = ('<div class="box warn"><b>Waar de ingediende finalisten op deze vijf casussen nog slechter zijn.</b> '
         f'C1-04 zakt van 2 (E0) naar 3: de wissel zet k{c14["top"]["alias"]} op 1, gedreven door {c14["top"]["channel"]} ({nl(c14["top"]["value"], 1)}); '
         f'het neurale L2_tims-kanaal zet de referentie pas op rang {c14["truth"]["l2"]}. Met de wissel uit blijft C1-04 op rang {c14["safe_noswap"]}: '
         f'de E5-koploper k500 komt dan op 1 en k{c14["top"]["alias"]} op 2. Alleen de C104-route zet haar op 1. '
         f'C3-04 zakt van 7 naar {cases["C3-04"]["safe"]}. C1-01 ontbreekt in beide finalisten omdat de massacorrectie daar niet actief is. '
         'De correctie uit v1 blijft staan: de eerder gerapporteerde 0,5988 MRR en 95,6% pool-recall gebruikten labelgestuurde wijzigingen en zijn geen modelmetingen.</div>')
    return '\n'.join(h), warn


NOTES = {
    'C1-04': ('C104 zet de referentie k350 op 1 (gemeten, gemerged). De ingediende finalisten zetten haar op 3, ook met de wissel uit. '
              'Het verschil zit in de beslislaag: daar weegt ev_peel_xlib_consensus zwaar en L2_tims zet de referentie op rang 51.'),
    'C1-10': 'Blijft op 1 in alle routes, ook in beide finalisten. Geen actie nodig.',
    'C1-01': ('Nieuw: met de precisiegewogen massa zit dapson in het venster van de trainingscatalogus (3 naar 14 rijen). '
              'Niet in de finalisten, omdat de correctie daar nog niet actief is. Rang na volledige pijplijn nog niet gemeten.'),
    'C2-08': ('Blijft op 2 in beide finalisten, gelijk aan E0. Het neurale kanaal geeft de referentie rang 38 en de koploper rang 198, '
              'maar dat weegt in de beslislaag niet genoeg om de E5-koploper te passeren.'),
    'C3-04': ('Zakt in beide finalisten van 7 naar 8. De koploper wordt gedreven door ev_peel_xlib_consensus; het neurale kanaal zet de referentie '
              'op 33 en de koploper op 209. De sn-2-regel uit v1 blijft een te kalibreren hypothese.'),
}


def case_page(cases, warn):
    rows = []
    v1_status = {'C1-04': 'E0 2; C104 1 (gemeten)', 'C1-10': 'Overal 1', 'C1-01': 'Niet in de pool; massa -220 ppm',
                 'C2-08': 'E0 2; E1U historisch 1', 'C3-04': 'E0 7; E1U historisch 1'}
    for cid in ORDER:
        c = cases[cid]
        new = 'niet in de pool' if c['safe'] is None else f'Safe {c["safe"]}, RiskOn {c["riskon"]}, zonder wissel {c["safe_noswap"]}'
        rows.append([f'<b>{cid}</b>', v1_status[cid], new, NOTES[cid]])
    return ('<div class="page"></div><h2>Per casus: v1, nieuwe meting en verklaring</h2>' + warn
            + table(['Casus', 'Stand in v1', 'Finalisten (replay)', 'Wat het verklaart'], rows, [8, 20, 22, 50])
            + '<p class="small">Kanaalnamen zijn die van de beslislaag van de finalisten (fase 11). "Rang L2" is de rang binnen het neurale L2_tims-kanaal '
              'van het cv5-foldmodel. Getallen uit cases_evidence.json van de replay (bronnen en SHA-256 in de bon naast deze PDF).</p>')


def plan_page():
    models = json.loads(MODELS.read_text()) if MODELS.exists() else None
    m_row = (models['row'] if models else
             ['P9', '11 modellen: welke zijn gefinetuned op onze eigen paden (inclusief UltraMS)', 'alle',
              'Audit loopt (9 december); de uitkomst komt in deze rij', '-', 'Fine-tunes alleen met GO van de eigenaar en fold-veilig'])
    rows = [
        ['P1', 'Massacorrectie echt aan in Safe en RiskOn: modules uit 4cffcdac in de builder plus een harde controle (assert)', 'C1-01',
         'Niet actief (review 03:40Z)', 'Gemini (bouwer) of Claude met review door Codex', 'Vóór 10-12 12:00Z'],
        ['P2', 'C1-01 door de volledige pijplijn meten: aanwezig na filters, rang, top-25', 'C1-01', 'Niet gemeten', 'Wacht op P1', 'Direct na P1'],
        ['P3', 'C104-bewijs laten meewegen in de ordening van de finalisten', 'C1-04', 'Voorstel; C104 zelf gemeten (750 views, 0 verliezen)',
         'Gepaarde replay op dezelfde 750 views nodig', 'Vóór 10-12 12:00Z'],
        ['P4', 'Bibliotheekscore zonder precursorpiek en het zwakste informatieve acquisitiepaar in plaats van het maximum', 'C1-04, C3-04',
         'Precursor-strip volgens Gemini actief in v42; niet nagespeeld', 'Replay van v42 op de gelabelde views', 'Vóór de code freeze 11-12'],
        ['P5', 'Rang-1-wissel uit (drempel 999)', 'algemeen', 'Gemeten: 5 verliezen, 0 winsten; volgens Gemini uit in v42',
         'Verandert deze vijf casussen niet (herberekend)', 'In v42'],
        ['P6', 'CV5 fold 4 afronden, de replay op fold 4 met de echte neurale score, en alle 5 L2_tims-foldmodellen in de notebook (gewicht uit de OOF)', 'alle', 'DDP-run hangt sinds 9 december 02:48Z',
         'Eigenaar van de CV5-keten moet stoppen of laten hervatten', 'Vóór de definitieve keuze'],
        ['P7', 'AlphaFill-liganden en organismerubriek als biologische laag', 'C3-04 (natuurstof)',
         'Registry klaar (2.104 liganden in massabereik); rubriek stap 1 klaar (1.610 volledige en 2.329 IK14-matches); stap 2 (FIORA-capaciteit, A5000) loopt. In 455 casussen van Codex: 0 nieuwe juiste kandidaten',
         'Geen Kaggle-dataset en geen publieke reproductienotebook; in de finalisten alleen indirect via de BIO5-prior', 'Alleen als het vóór 10-12 12:00Z gemeten is'],
        ['P8', 'Nieuwe dataset: isomeerparen met gemeten spectra (zelfde formule, andere structuur) als harde negatieven voor rang 1',
         'C1-04, C2-08, C3-04', 'Voorstel', 'Bron en fold-veiligheid vastleggen vóór de bouw', 'Na de freeze tenzij klein'],
        m_row,
        ['P10', 'R01-R20 uit v1 (twintig C1-01-voorstellen)', 'C1-01', 'Alleen de massa-ankerroute (R01/R02-type) is uitgevoerd, zie V2',
         'De rest is ontwerp', 'Na de wedstrijd'],
        ['P11', 'Leaderboardscores van Safe v3 en RiskOn v1', 'alle', 'In behandeling bij Kaggle', '-', 'Bepaalt de finale keuze (14-12)'],
    ]
    return ('<div class="page"></div><h2>Verbeteringen die op stapel staan</h2>'
            '<p>Harde grenzen: geen nieuwe armen na 10 december 12:00 UTC, code freeze op 11 december, deadline 14 december 23:59 UTC. '
            'Elke wijziging gaat via de inzendcontrole (claim, 10 minuten, dry-run, live) en wordt eerst op de gelabelde views nagespeeld.</p>'
            + table(['#', 'Verbetering', 'Voor', 'Status', 'Bewijs nodig of blokkade', 'Wanneer'], rows, [5, 33, 11, 21, 18, 12])
            + '<p class="small">"Gemeten" betekent: op gelabelde views zonder labels in de keuze. Voorstellen krijgen geen verwachte rang. '
              'Wat Gemini als actief in v42 meldt, is in deze versie niet zelf nagespeeld.</p><div class="page"></div>' + models_page(models))


def models_page(models):
    if not models:
        return ''
    return ('<h2>De 11 modellen: getraind op onze eigen paden?</h2>'
            '<p>Het plan van 6 december (A0-A10) plus UltraMS; geen document noemt precies 11 namen, daarom staan alle twaalf hier. '
            'Vraag per model: is het op onze eigen oplossingspaden getraind (train.parquet, CV5-folds, R3/FRESHDEV-veilige splits), '
            'en telt het mee in de ingediende finalisten?</p>'
            + table(['Model', 'Getraind op onze paden?', 'In de finalisten?', 'Gat of reden'], models['table'], [16, 34, 14, 36])
            + '<div class="box warn"><b>Kern.</b> Geen van de modellen scoort in Safe of RiskOn. Alleen ons eigen neurale L2_tims-kanaal telt mee (gewicht 0,26). '
              'Een score die buiten Kaggle is berekend, bestaat niet bij de verborgen rerun; alleen stappen die in het notebook draaien tellen. '
              'De rekentijd is krap: Safe ongeveer 8.000 s en RiskOn ongeveer 9.000 s per 400 moleculen.</div>'
            + '<h3>De drie waardevolste vervolgstappen</h3>'
            + table(['#', 'Stap', 'Rekenkracht', 'Voorwaarde'], models['top3'], [5, 45, 17, 33])
            + '<p class="small">Bron: read-only audit van 9 december (inputs/models_audit_report_20261209.md), op node2 en in de repo. Getallen met "schatting" zijn niet gemeten. '
              'Niets wordt op de GPU gezet zonder GO van de eigenaar.</p><div class="page"></div>')


def main():
    archive_v1()
    html = (ARCH / f'{NAME}.html').read_text()
    cases, stats, manifest, c101 = load()
    first, warn = opening(cases, stats, manifest, c101)
    front = first + case_page(cases, warn) + plan_page()
    html = html.replace('<body>', '<body>' + front, 1)
    html = re.sub(r'<title>.*?</title>', '<title>CASMI26 vijf casussen stap voor stap (v2, 9 december 2026)</title>', html, count=1, flags=re.S)
    for cid in ORDER:
        pat = r'(<div class="band"><b>' + re.escape(cid) + r'</b>.*?</div>\s*<div class="box"><b>Actualisatie Antigravity\.</b>.*?</div>)'
        html, n = re.subn(pat, lambda m: m.group(0) + f'<div class="box ok"><b>Actualisatie v2 (9 december).</b> {NOTES[cid]}</div>', html, count=1, flags=re.S)
        assert n == 1, cid
    out_html = PDFDIR / f'{NAME}.html'
    out_pdf = PDFDIR / f'{NAME}.pdf'
    out_html.write_text(html)
    tmp = HERE / 'render.pdf'
    subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={tmp}', out_html.as_uri()],
                   check=True, capture_output=True, timeout=180)
    shutil.move(tmp, out_pdf)
    pages = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['/opt/homebrew/bin/pdfinfo', str(out_pdf)], capture_output=True, text=True).stdout).group(1))
    sources = [ARCH / f'{NAME}.html', REPLAY, RECEIPT_C101, C104 / 'v2s/cases_evidence.json', C104 / 'v2r/cases_evidence.json',
               C104 / 'v2s/kaggle_run_stats.json', C104.parent.parent / 'docs/paper_review_20261208/case_evidence.json'] + ([MODELS] if MODELS.exists() else [])
    receipt = {'version': 2, 'built_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'builder_sha256': digest(__file__),
               'v1_pdf_sha256': digest(ARCH / f'{NAME}.pdf'), 'pdf_sha256': digest(out_pdf), 'html_sha256': digest(out_html), 'pages': pages,
               'cases': cases, 'sources_sha256': {str(p): digest(p) for p in sources}, 'models_audit_included': MODELS.exists()}
    for p in (PDFDIR / f'{NAME}_v2_receipt.json', HERE / 'receipt.json'):
        p.write_text(json.dumps(receipt, indent=1, default=str) + '\n')
    print(json.dumps({'pdf': str(out_pdf), 'pages': pages, 'ranks': {c: [cases[c][k] for k in ('e0', 'c104', 'safe', 'riskon', 'safe_noswap')] for c in ORDER}}))


if __name__ == '__main__':
    main()
