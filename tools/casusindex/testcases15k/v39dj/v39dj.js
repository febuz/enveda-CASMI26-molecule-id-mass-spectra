// V39dj-LGBM-All-Lock1: clickable architecture with the predictions of every model per case (set V 00-08, the exact notebook).
// Own view of 00_index.html; data from export_dash.py (index.js, shard_XX.js on demand), submissions from Kaggle (inzendingen.js).
(() => {
'use strict';
const BASE = 'testcases15k/v39dj/', FILES = BASE + 'bestanden/';
const KERNEL = 'https://www.kaggle.com/code/develuse/v39dj-lgbm-all-lock1', PR = 'https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/207';
const E5C = '#257de0', DJC = '#c2410c', OK = '#086c66';
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const nl = (x, d = 3) => x == null ? '–' : Number(x).toLocaleString('nl-NL', {minimumFractionDigits: d, maximumFractionDigits: d});
const pct = x => nl(100 * x, x < .1 ? 1 : 0) + '%';
const rk = x => x == null ? '–' : '#' + x;
let D, rows = {}, active = false, sel = null, node = 'lgbm', cand = null, filter = 'alle', trackb = false, hover = null;

// ---------- the graph ----------
const N = {};
const add = (id, x, y, w, h, label, sub, kind) => { N[id] = {id, x, y, w, h, label, sub, kind}; };
add('spectra', 8, 120, 142, 46, 'Testspectra', 'test.parquet', 'in');
add('library', 8, 240, 142, 46, 'Bibliotheken', 'spectra en structuren', 'in');
add('assets', 8, 360, 142, 46, 'Modelgewichten', 'FPNet v7 · CAS9 · JEV', 'in');
add('blob', 750, 430, 112, 46, 'LightGBM-blob', 'in het notebook', 'in');
add('stages', 178, 232, 118, 62, 'Stage 0–10', 'kandidaten en E5', 'step');
const MODELS = [['e5', 'E5-blend', 'gewogen som'], ['sub', '5 subrankers', 'P B S R4b R4s'], ['pop', 'Populariteit', 'pop_e1, baseline'],
  ['fpnet', 'FPNet-MLP', 'fingerprint'], ['frag', 'Fragmentatie', 'cut, v2, verlies'], ['lib', 'Bibliotheektreffer', 'library, emax, dmax'],
  ['mass', 'Massafout', 'ppm'], ['flags', 'Herkomst', 'coconut, analoog'], ['query', 'Spectrumkenmerken', '11 invoerkenmerken'],
  ['bi', 'CAS9 bi', 'spectrum ↔ molecuul'], ['jepa', 'CAS9 jepa', 'voorspellerkop'], ['jmass', 'JEV massa/adduct', 'regels, top 25'],
  ['jloss', 'JEV neutraal verlies', 'regels, top 25'], ['jcov', 'JEV fragmentdekking', 'regels, top 25'], ['jbond', 'JEV bindingsenergie', 'regels, top 25']];
MODELS.forEach(([id, l, s], i) => add(id, 340, 6 + i * 43, 214, 37, l, s, 'model'));
add('matrix', 620, 282, 108, 62, 'Kenmerken', '65 per kandidaat', 'step');
add('lgbm', 750, 282, 112, 62, 'LightGBM', '3 zaden', 'rank');
add('lock', 884, 282, 108, 62, 'Slot en schild', 'plaats 1 vast', 'rank');
add('final', 1012, 282, 88, 62, 'Finalize', 'top 25', 'step');
add('csv', 1122, 90, 140, 46, 'submission.csv', 'de inzending', 'out');
add('detail', 1122, 190, 140, 46, 'molecule_detail', 'SMILES en sleutels', 'out');
add('audit', 1122, 300, 140, 46, 'submission_audit', 'verslag per stap', 'out');
add('parquet', 1122, 440, 140, 50, 'lgbm_all_…parquet', 'alle voorspellingen', 'out');
add('e5dump', 166, 34, 142, 46, 'e5_dump.parquet', 'Stage 5-kolommen', 'out');
const E = [['spectra', 'stages'], ['spectra', 'query'], ['spectra', 'bi'], ['spectra', 'jepa'], ['spectra', 'jmass'], ['spectra', 'jloss'], ['spectra', 'jcov'], ['spectra', 'jbond'],
  ['library', 'stages'], ['assets', 'stages'], ['assets', 'bi'], ['assets', 'jepa'], ['assets', 'jmass'], ['assets', 'jbond'],
  ...['e5', 'sub', 'pop', 'fpnet', 'frag', 'lib', 'mass', 'flags'].map(m => ['stages', m]),
  ...MODELS.map(m => [m[0], 'matrix']), ['matrix', 'lgbm'], ['blob', 'lgbm'], ['lgbm', 'lock'], ['e5', 'lock'], ['lib', 'lock'], ['lock', 'final'],
  ['final', 'csv'], ['final', 'detail'], ['final', 'audit'], ['matrix', 'parquet'], ['lgbm', 'parquet'], ['stages', 'e5dump']];
const SINGLES = {e5: ['e5'], sub: ['zP', 'zB', 'zS', 'zR4b', 'zR4s'], pop: ['pop', 'base'], fpnet: ['fpmlp'], frag: ['cut', 'v2', 'loss'], lib: ['lib', 'emax'],
  mass: ['ppm'], bi: ['bi'], jepa: ['jepa'], jmass: ['jmass'], jloss: ['jloss'], jcov: ['jcov'], jbond: ['jbond'], lgbm: ['lgbm']};
const COLS = {e5: ['_e5', 'e5_unbiased'], sub: ['_zP', '_zB', '_zS', '_zR4b', '_zR4s'], pop: ['pop_e1', 'baseline'], fpnet: ['fp_mlp'],
  frag: ['cut_intensity_coverage', 'cut_match_precision', 'v2_int12w', 'v2_precision', 'loss_intensity_coverage'], lib: ['library', 'emax', 'dmax'],
  mass: ['mass_error_ppm'], flags: ['coconut', 'analog'], bi: ['cas9_bi'], jepa: ['cas9_jepa'], jmass: ['f_mass_pen', 'f_adduct_pen'],
  jloss: ['f_loss_support'], jcov: ['f_frag_cov'], jbond: ['f_bond_energy'], lgbm: ['lgbm_seed17', 'lgbm_seed41', 'lgbm_seed83', 'lgbm_mean']};
const INFO = {
  spectra: 'Per molecuul de MS/MS-spectra met adduct, precursor en botsingsenergie. Voor deze pagina: set V, delen 00–08 (819 moleculen, buiten de training van de ranker).',
  library: 'Spectrabibliotheken en structuurcatalogi waaruit Stage 5 de kandidaten haalt. Voor set V zijn de testmoleculen eruit gemaskeerd.',
  assets: 'FPNet v7 (dataset) en het stage10d-pakket met de eigen CAS9-100M-gewichten en het JEV-regelpakket. Elke bestandssom wordt in het notebook gecontroleerd.',
  blob: 'Het bevroren LightGBM-model (3 zaden) en de kenmerkcode, gecomprimeerd in een notebookcel. Getraind op 1.162 open moleculen van set U0; geen training in het notebook.',
  stages: 'Het bestaande V39cu-notebook: kandidaten ophalen, FPNet, vijf subrankers en de E5-blend (Stage 5), daarna de bewijskanalen (gewicht 0). Stage 7 wordt overgeslagen.',
  e5: 'E5 = 0,40·P + 0,20·B + 0,15·S + 0,10·R4b + 0,15·R4s + 0,15·populariteit. Dit is de basisvolgorde (V39cu, LB 0,383).',
  sub: 'Vijf rangschikkers uit de E5-keten, elk gestandaardiseerd per molecuul.', pop: 'pop_e1 is de populariteit van de structuur; baseline is de basisscore uit Stage 5. Op set V rangschikt baseline alleen al even goed als E5.',
  fpnet: 'Overeenkomst tussen de uit het spectrum voorspelde vingerafdruk en die van de kandidaat.',
  frag: 'Hoeveel pieken en verliezen door breuken van de kandidaat worden verklaard.',
  lib: 'Treffers in de spectrabibliotheek of bij analogen. Vanaf 0,80 gaat het schild dicht.', mass: 'Afwijking van de neutrale massa in ppm.',
  flags: 'Staat de kandidaat in COCONUT of komt hij uit de analoogzoektocht.', query: 'Kenmerken van het spectrum zelf; voor alle kandidaten van een molecuul gelijk.',
  bi: 'Eigen dual encoder: cosinus tussen spectrum en molecuul, gemiddeld over de spectra.', jepa: 'Hetzelfde netwerk via de voorspellerkop (molecuul → spectrumruimte).',
  jmass: 'Eigen regelfamilie: massa- en adductstraf. Alleen voor de E5-top 25; daaronder leeg.', jloss: 'Eigen regelfamilie: steun uit neutrale verliezen. Alleen E5-top 25.',
  jcov: 'Eigen regelfamilie: verklaarde fragmenten. Alleen E5-top 25.', jbond: 'Eigen regelfamilie: bindingsenergie van de benodigde breuken. Alleen E5-top 25.',
  matrix: 'Per kandidaat (E5-top 100): e5-rang, per score de z-waarde en de afstand tot de beste, twee vlaggen, de beste bibliotheekwaarde en 11 spectrumkenmerken.',
  lgbm: 'LightGBM lambdarank: 15 bladeren, diepte 4, 300 rondes, 3 zaden, gemiddeld. Training 0,7233, buiten de fold 0,7063 (gat 2,4%).',
  lock: 'Plaats 1 van E5 blijft staan. Is max(library, emax, dmax) ≥ 0,80 in de lijst, dan blijft de hele E5-volgorde. Anders volgen rang 2–100 de LightGBM-score.',
  final: 'De slotstap van het notebook: isomeren samenvoegen per InChIKey14, plaats 15–25 met structuurdiversiteit, top 25 exporteren.',
  csv: 'Het bestand dat Kaggle scoort.', detail: 'Per molecuul de 25 SMILES met hun sleutels.',
  audit: 'Verslag van alle stappen; onder lgbm_all staat de status van de rankerstap (OK, apparaat, afgeschermd, herordend).',
  parquet: 'Alle individuele voorspellingen, invoerkenmerken (q_*), de modelmatrix (x_*), de scores per zaad en de rang voor en na.',
  e5dump: 'De kolommen van Stage 5 per kandidaat (bestond al in V39cu).'};
const LINKS = {
  spectra: [], blob: ['lgbm_all_U0_seed17.txt', 'lgbm_all_U0_seed41.txt', 'lgbm_all_U0_seed83.txt', 'rank_all.py', 'gate_report.json', 'PREREG_LGBM_ALL_20261213.md'],
  stages: ['notebook.ipynb', 'kernel-metadata.json', 'build_manifest.json'], bi: ['stage_cell.py'], jepa: ['stage_cell.py'], jmass: ['stage_cell.py'],
  jloss: ['stage_cell.py'], jcov: ['stage_cell.py'], jbond: ['stage_cell.py'], matrix: ['lgbm_all_features.py'], query: ['lgbm_all_features.py'],
  lgbm: ['lgbm_all_features.py', 'stage_cell.py', 'gate_report.json'], lock: ['stage_cell.py', 'PREREG_BENCH_V39DJ.md'], final: ['score_bench.py', 'bench_report.json'],
  csv: ['bench_report.json'], audit: ['bench_report.json'], parquet: ['lgbm_all_predictions_V00-08.parquet', 'export_dash.py'], e5: ['notebook.ipynb'], assets: ['make_v39dj.py']};

// ---------- data ----------
const load = src => new Promise((ok, fail) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => fail(new Error(src)); document.head.appendChild(s); });
async function need() {
  if (D) return;
  await load(BASE + 'index.js');
  await load(BASE + 'inzendingen.js').catch(() => {});
  D = window.V39DJ.index;
  for (const r of D.cases) rows[r[0]] = {id: r[0], shard: r[1], e5: r[2], dj: r[3], shield: !!r[4], e5raw: r[5], single: r[6], mz: r[7], adduct: r[8], n: r[9], lib: r[10]};
  D.share = {};
  const tot = D.importance.reduce((a, b) => a + b, 0);
  D.importance.forEach((v, i) => { D.share[D.node_of[i]] = (D.share[D.node_of[i]] || 0) + v / tot; });
}
async function caseData(id) {
  const r = rows[id];
  if (!window.V39DJ.shard[r.shard]) await load(`${BASE}shard_${r.shard}.js`);
  return window.V39DJ.shard[r.shard][id];
}
const sIndex = k => D.single.findIndex(s => s.key === k);
const colIndex = c => D.single.filter(s => s.col).findIndex(s => s.col === c);
function val(c, col) {       // a candidate's value of one output column
  if (col === 'f_mass_pen') return c.jm[0];
  if (col === 'f_adduct_pen') return c.jm[1];
  if (col === 'coconut') return c.flag[0];
  if (col === 'analog') return c.flag[1];
  if (col.startsWith('lgbm_seed')) return c.lg[D.seeds.indexOf(+col.slice(9))];
  if (col === 'lgbm_mean') return c.v[colIndex('lgbm_mean')];
  const i = colIndex(col);
  return i < 0 ? null : c.v[i];
}
const rr = x => x ? 1 / x : 0;
const FILTERS = [['alle', 'Alle moleculen', () => true], ['winst', 'Winst door de ranker', r => rr(r.dj) > rr(r.e5)], ['verlies', 'Verlies door de ranker', r => rr(r.dj) < rr(r.e5)],
  ['naar1', 'Juiste van lager naar #2 of #3', r => r.dj && r.dj <= 3 && (!r.e5 || r.e5 > 3)], ['in25', 'Nieuw in de top 25', r => !r.e5 && r.dj], ['uit25', 'Uit de top 25 gevallen', r => r.e5 && !r.dj],
  ['schild', 'Afgeschermd (E5 behouden)', r => r.shield], ['buiten', 'Juiste niet in de E5-top 100', r => r.e5raw == null]];
function cases() {
  const ids = D.cases.map(r => r[0]);
  if (filter.startsWith('m:')) { const i = sIndex(filter.slice(2)), e = sIndex('e5'); return ids.filter(id => rows[id].single[i] === 1 && rows[id].single[e] !== 1); }
  const f = (FILTERS.find(x => x[0] === filter) || FILTERS[0])[2];
  return ids.filter(id => f(rows[id]));
}

// ---------- drawing ----------
function diagram(c) {
  const r = sel && rows[sel], focus = hover || node, linked = new Set([focus]);
  E.forEach(([a, b]) => { if (a === focus) linked.add(b); if (b === focus) linked.add(a); });
  const edges = E.map(([a, b]) => {
    const s = N[a], t = N[b];
    let d;
    if (t.x < s.x + s.w && s.x < t.x + t.w) {       // same column: from bottom to top or the other way round
      const down = t.y > s.y, x1 = s.x + s.w / 2, y1 = down ? s.y + s.h : s.y, x2 = t.x + t.w / 2, y2 = down ? t.y : t.y + t.h, m = (y1 + y2) / 2;
      d = `M${x1} ${y1}C${x1} ${m} ${x2} ${m} ${x2} ${y2}`;
    } else {
      const x1 = s.x + s.w, y1 = s.y + s.h / 2, x2 = t.x, y2 = t.y + t.h / 2, m = (x1 + x2) / 2;
      d = `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`;
    }
    const share = b === 'matrix' ? D.share[a] || 0 : null, w = share == null ? 1.3 : 1 + 30 * share, on = a === focus || b === focus;
    return `<path class="edge${on ? ' on' : ''}" d="${d}" stroke-width="${w.toFixed(1)}"><title>${esc(N[a].label)} → ${esc(N[b].label)}${share == null ? '' : ': ' + pct(share) + ' van de bijdrage'}</title></path>`;
  }).join('');
  const badge = id => {
    const ks = SINGLES[id];
    if (r) {
      if (id === 'lock') return [r.shield ? 'schild dicht' : 'herordend', r.shield ? 'warnb' : 'midb'];
      if (id === 'final' || id === 'csv' || id === 'detail') return [`E5 ${rk(r.e5)} → ${rk(r.dj)}`, r.dj === 1 ? 'okb' : r.dj ? 'midb' : 'offb'];
      if (!ks) return null;
      const best = Math.min(...ks.map(k => r.single[sIndex(k)] ?? 999));
      return [best === 999 ? '–' : Number.isInteger(best) ? '#' + best : '=#' + Math.floor(best), best === 1 ? 'okb' : best < 26 ? 'midb' : 'offb'];
    }
    if (id === 'final') return ['MRR ' + nl(D.mrr.new), 'midb'];
    if (id === 'lock') return [D.bench.checks.shielded + ' dicht', 'midb'];
    return ks ? ['MRR ' + nl(Math.max(...ks.map(k => D.single[sIndex(k)].mrr))), 'midb'] : null;
  };
  const boxes = Object.values(N).map(n => {
    const b = badge(n.id), share = n.kind === 'model' ? D.share[n.id] || 0 : null, small = n.kind === 'model';
    const bw = b ? 8 + b[0].length * 6.2 : 0;
    return `<g class="node ${n.kind}${node === n.id ? ' sel' : ''}${!hover || linked.has(n.id) ? '' : ' dim'}" data-node="${n.id}" tabindex="0" role="button" aria-label="${esc(n.label)}: ${esc(n.sub)}${b ? ', ' + esc(b[0]) : ''}">
      <rect class="box" x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="8"/>
      ${share == null ? '' : `<rect class="share" x="${n.x + 4}" y="${n.y + n.h - 5}" width="${Math.max(1, (n.w - 8) * share / .45).toFixed(1)}" height="3" rx="1.5"/>`}
      <text class="t" x="${n.x + 8}" y="${n.y + (small ? 15 : 20)}">${esc(n.label)}</text>
      <text class="s" x="${n.x + 8}" y="${n.y + (small ? 28 : 37)}">${esc(n.sub)}${share == null ? '' : ' · ' + pct(share)}</text>
      ${b ? (small ? `<rect class="badge ${b[1]}" x="${n.x + n.w - bw - 4}" y="${n.y + 4}" width="${bw}" height="16" rx="8"/><text class="bt ${b[1]}" x="${n.x + n.w - 4 - bw / 2}" y="${n.y + 15.5}">${esc(b[0])}</text>`
        : `<rect class="badge ${b[1]}" x="${n.x + n.w / 2 - bw / 2}" y="${n.y + n.h + 4}" width="${bw}" height="16" rx="8"/><text class="bt ${b[1]}" x="${n.x + n.w / 2}" y="${n.y + n.h + 15.5}">${esc(b[0])}</text>`) : ''}
    </g>`;
  }).join('');
  return `<svg viewBox="0 0 1270 660" role="group" aria-label="Architectuur van V39dj">${edges}${boxes}</svg>`;
}
const chip = (id, label) => `<button type="button" class="chip" data-node="${id}">${esc(label || N[id].label)}</button>`;
const short = k => `<code title="${esc(k)}">${esc(k)}</code>`;
function candTable(c, cols, sortCol, extra = '') {
  const list = [...c.cands].sort((a, b) => sortCol ? (val(b, sortCol) ?? -1e18) - (val(a, sortCol) ?? -1e18) : a.e5 - b.e5);
  return `<div class="scroll"><table><thead><tr><th>Kandidaat</th>${cols.map(x => `<th class="num">${esc(x)}</th>`).join('')}<th class="num">E5-rang</th><th class="num">export E5</th><th class="num">export V39dj</th></tr></thead><tbody>${list.map(k =>
    `<tr class="${k.k === c.truth ? 'truth' : ''}${k.k === cand ? ' picked' : ''}" data-cand="${esc(k.k)}"><td>${k.k === c.truth ? '<b>✓ juiste</b> ' : ''}${short(k.k)}</td>${cols.map(x => `<td class="num">${nl(val(k, x), 3)}</td>`).join('')}<td class="num">${k.e5}</td><td class="num">${rk(k.pe)}</td><td class="num">${rk(k.pn)}</td></tr>`).join('')}</tbody></table></div>${extra}`;
}
function spectrumPlot(s) {
  const xs = s.p.map(p => p[0]), lo = 0, hi = Math.max(s.mz || 0, ...xs, 1) * 1.03, X = m => 34 + (m - lo) / (hi - lo) * 560;
  const top = [...s.p].sort((a, b) => b[1] - a[1]).slice(0, 5);
  return `<figure><figcaption><code>${esc(s.id)}</code> · ${esc(s.adduct)} · precursor ${nl(s.mz, 4)} · ${esc(s.ce.join(', '))} eV · ${s.p.length} pieken</figcaption>
  <svg viewBox="0 0 610 130" class="spec"><line x1="34" y1="108" x2="596" y2="108" class="axis"/>
  ${s.p.map(([m, v]) => `<line x1="${X(m).toFixed(1)}" y1="108" x2="${X(m).toFixed(1)}" y2="${(108 - 92 * v).toFixed(1)}" class="peak"><title>m/z ${m} · ${pct(v)}</title></line>`).join('')}
  ${s.mz ? `<line x1="${X(s.mz)}" y1="14" x2="${X(s.mz)}" y2="108" class="prec"/><text x="${X(s.mz)}" y="10" class="al" text-anchor="end">precursor</text>` : ''}
  ${top.map(([m, v]) => `<text x="${X(m).toFixed(1)}" y="${(104 - 92 * v).toFixed(1)}" class="al" text-anchor="middle">${nl(m, 1)}</text>`).join('')}
  ${[0, .25, .5, .75, 1].map(f => `<text x="${X(hi * f / 1.03)}" y="122" class="al" text-anchor="middle">${Math.round(hi * f / 1.03)}</text>`).join('')}</svg></figure>`;
}
function contribBars(c) {
  const k = c.cands.find(x => x.k === cand) || c.cands.find(x => x.k === c.truth) || c.cands.find(x => x.pn === 2) || c.cands[0];
  cand = k.k;
  const max = Math.max(...k.c.map(x => Math.abs(x[1])), .01);
  return `<h4>Waarom deze score: ${k.k === c.truth ? '✓ de juiste kandidaat ' : ''}${short(k.k)}</h4>
  <p>Score per zaad ${k.lg.map(x => nl(x, 3)).join(' · ')}; som van alle 65 bijdragen ${nl(k.tot, 3)} ten opzichte van het nulpunt van het model. Klik een kandidaat in de tabel om te wisselen.</p>
  <table class="bars"><tbody>${k.c.map(([j, v, x]) => `<tr data-node="${D.node_of[j]}"><td><button type="button" class="lnk" data-node="${D.node_of[j]}">${esc(D.features[j])}</button></td><td class="num">${nl(x, 3)}</td>
    <td class="barcell"><span class="neg">${v < 0 ? `<i style="width:${(100 * -v / max).toFixed(0)}%;background:${DJC}"></i>` : ''}</span><span class="pos">${v > 0 ? `<i style="width:${(100 * v / max).toFixed(0)}%;background:${E5C}"></i>` : ''}</span></td>
    <td class="num">${v > 0 ? '+' : ''}${nl(v, 3)}</td></tr>`).join('')}</tbody></table>
  <p class="muted">Links omlaag, rechts omhoog. De zeven grootste van 65 kenmerken; de waarde staat ernaast. z_ = gestandaardiseerd binnen de lijst, gap_ = afstand tot de beste in de lijst (0 = de beste).</p>`;
}
// R3DEV (750 open molecules of another split), per control class; k1_report.py on node2, 13-12
const R3 = [['1 (bekende stoffen)', 150, 83, .7254, .7169, -.0085, -.021, .0029], ['2', 300, 38, .5964, .5895, -.0069, -.0172, .0031], ['3', 300, 38, .2947, .3169, .0222, .011, .0341]];
const r3dev = () => `<h4>Risico: winst alleen in klasse 3 (R3DEV, n=750)</h4><table><thead><tr><th>Controleklasse</th><th class="num">n</th><th class="num">afgeschermd</th><th class="num">E5</th><th class="num">met ranker</th><th class="num">verschil (95%)</th></tr></thead><tbody>${R3.map(([k, n, sh, a, b, d, lo, hi]) =>
  `<tr><td>${k}</td><td class="num">${n}</td><td class="num">${sh}</td><td class="num">${nl(a, 4)}</td><td class="num">${nl(b, 4)}</td><td class="num">${d > 0 ? '+' : ''}${nl(d, 4)} (${nl(lo, 4)} tot ${nl(hi, 4)})</td></tr>`).join('')}</tbody></table>
  <p class="muted">Klasse 1 en 2 dalen licht (niet aantoonbaar), klasse 3 stijgt. Hoe de testset over deze klassen verdeeld is, bepaalt wat er op de leaderboard van overblijft.</p>`;
function panel(c) {
  const n = N[node], r = sel && rows[sel];
  const ins = E.filter(e => e[1] === node).map(e => chip(e[0])), outs = E.filter(e => e[0] === node).map(e => chip(e[1]));
  const files = (LINKS[node] || []).map(f => D.files[f] ? `<li><a href="${FILES + f}" target="_blank" rel="noopener">${esc(f)}</a> <span class="muted">${nl(D.files[f].bytes / 1024, 0)} kB · sha ${D.files[f].sha256}</span></li>` : '');
  if (['stages', 'csv', 'audit', 'detail', 'parquet', 'lgbm'].includes(node)) files.push(`<li><a href="${KERNEL}" target="_blank" rel="noopener">Kaggle-kernel v39dj-lgbm-all-lock1 (privé)</a></li><li><a href="${PR}" target="_blank" rel="noopener">PR #207 (documenten)</a></li>`);
  const cols = COLS[node] || [];
  let body = '';
  if (node === 'matrix' || node === 'parquet') {
    const list = node === 'matrix' ? D.features.map((f, i) => [f, D.importance[i], D.node_of[i]]).sort((a, b) => b[1] - a[1]) : null;
    body = node === 'matrix' ? `<h4>Alle 65 kenmerken, gemiddelde bijdrage</h4>${hbars(list.slice(0, 65).map(([f, v, nd]) => ({label: f, v, node: nd})), 3, true)}`
      : `<h4>${D.columns.length} kolommen plus de 65 x_-kolommen</h4><p class="cols">${D.columns.map(x => `<code>${esc(x)}</code>`).join(' ')}</p>`;
  } else if (node === 'stages') {
    body = `<h4>Looptijd per cel (mediaan over 9 delen van 91 moleculen, CPU op node2)</h4>${hbars(D.stages.filter(s => s.seconds >= 1).map(s => ({label: s.title || 'cel ' + s.cell, v: s.seconds})), 0, false, ' s')}`;
  } else if (node === 'blob') {
    body = `<h4>Poortmeting vóór de bouw</h4><table><thead><tr><th>Richting</th><th class="num">E5</th><th class="num">vaste CAS9-regel</th><th class="num">LightGBM</th></tr></thead><tbody>${['U0->V C', 'V->U0 C', 'U0->R3DEV C'].map(k => { const g = D.gate.directions[k]; return `<tr><td>${esc(k.replace(' C', '').replace('->', ' → '))}</td><td class="num">${nl(g.A, 4)}</td><td class="num">${nl(g.B, 4)}</td><td class="num">${nl(g.C, 4)}</td></tr>`; }).join('')}</tbody></table>${r3dev()}`;
  } else if (node === 'lock' && !c) body = r3dev();
  if (c) {
    if (node === 'spectra') body = c.spectra.map(spectrumPlot).join('');
    else if (node === 'query') body = `<table><tbody>${Object.entries(c.q).map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td class="num">${nl(v, 3)}</td></tr>`).join('')}</tbody></table>`;
    else if (node === 'lock') {
      body = `<div class="gauge"><div class="fill" style="width:${Math.min(100, 100 * r.lib)}%"></div><div class="thr" style="left:80%"></div></div>
      <p>Beste waarde van library, emax en dmax in deze lijst: <b>${nl(r.lib, 2)}</b>, drempel 0,80. ${r.shield ? '<b>Schild dicht:</b> de E5-volgorde blijft staan.' : '<b>Schild open:</b> plaats 1 blijft de E5-winnaar, rang 2–100 volgt LightGBM.'}</p>${r3dev()}`;
    } else if (node === 'lgbm') body = `${contribBars(c)}${candTable(c, ['lgbm_mean'], 'lgbm_mean')}`;
    else if (node === 'matrix') body = contribBars(c) + body;
    else if (['final', 'csv', 'detail', 'audit'].includes(node)) body = lists(c);
    else if (node === 'e5dump' || node === 'parquet') body += candTable(c, ['_e5', 'lgbm_mean'], null);
    else if (cols.length) body = `<p>De juiste kandidaat onder dit signaal alleen: ${(SINGLES[node] || []).map(k => { const rg = c.ranks[k]; return `${esc(D.single[sIndex(k)].label)} <b>${rg ? (rg[0] === rg[1] ? '#' + rg[0] : `gedeeld #${rg[0]}–${rg[1]}`) : '–'}</b>`; }).join(' · ') || 'geen eigen volgorde'}.</p>` + candTable(c, cols, cols[0]);
  } else if (SINGLES[node]) {
    body = `<h4>Alleen dit signaal op set V (n=${D.n}; gelijke waarden tellen als willekeurige volgorde)</h4>${hbars(SINGLES[node].map(k => { const s = D.single[sIndex(k)]; return {label: s.label, v: s.mrr, key: k}; }), 3)}
      <p>${SINGLES[node].filter(k => k !== 'e5').map(k => `<button type="button" class="lnk" data-filter="m:${k}">${esc(D.single[sIndex(k)].label)} heeft de juiste op #1 waar E5 dat niet heeft</button>`).join('<br>')}</p>`;
  }
  return `<header><h3>${esc(n.label)}</h3><span class="muted">${esc(n.sub)}</span></header><p>${esc(INFO[node] || '')}</p>
  <div class="io"><div><span class="muted">Invoer</span> ${ins.join(' ') || '<span class="muted">bron</span>'}</div><div><span class="muted">Uitvoer</span> ${outs.join(' ') || '<span class="muted">eindpunt</span>'}</div>
  ${cols.length ? `<div><span class="muted">Kolommen</span> ${cols.map(x => `<code>${esc(x)}</code>`).join(' ')}</div>` : ''}</div>
  ${files.length ? `<ul class="files">${files.join('')}</ul>` : ''}${body}`;
}
function hbars(items, d, clickable, unit = '') {
  const max = Math.max(...items.map(x => x.v), 1e-9);
  return `<table class="bars"><tbody>${items.map(x => `<tr${x.node ? ` data-node="${x.node}"` : ''}${x.key ? ` data-node="${D.single[sIndex(x.key)].node}"` : ''}><td>${x.node || x.key ? `<button type="button" class="lnk" data-node="${x.node || D.single[sIndex(x.key)].node}">${esc(x.label)}</button>` : esc(x.label)}</td>
    <td class="barcell wide"><span class="pos"><i style="width:${(100 * x.v / max).toFixed(1)}%;background:${x.color || OK}"></i></span></td><td class="num">${nl(x.v, d)}${unit}</td></tr>`).join('')}</tbody></table>`;
}
function mol(c, key) {
  const s = key === 'truth' ? c.svg.truth : c.svg[key] || (key === c.truth ? c.svg.truth : '');
  return s ? `<span class="v39mol">${s}</span>` : '';
}
function lists(c) {      // E5 against V39dj, connected
  const K = 12, a = c.e5.slice(0, K), b = c.new.slice(0, K), H = 30, y = i => 38 + i * H;
  const lines = a.map((k, i) => { const j = b.indexOf(k); return j < 0 ? '' : `<path d="M250 ${y(i)}C350 ${y(i)} 350 ${y(j)} 450 ${y(j)}" class="bump${k === c.truth ? ' t' : ''}"/>`; }).join('');
  const item = (k, i, x, anchor, color) => `<g class="pick" data-cand="${esc(k)}" data-node="lgbm"><rect x="${x}" y="${y(i) - 13}" width="244" height="26" rx="6" class="${k === c.truth ? 'tbox' : 'cbox'}"/>
    <circle cx="${anchor === 'a' ? x + 232 : x + 12}" cy="${y(i)}" r="4" fill="${color}"/><text x="${anchor === 'a' ? x + 8 : x + 24}" y="${y(i) + 4}">${i + 1}. ${esc(k)}${k === c.truth ? ' ✓ juiste' : ''}</text></g>`;
  const fig = `<svg viewBox="0 0 700 ${y(Math.max(a.length, b.length)) - 8}" class="bumps"><text x="6" y="16" class="head">E5-only (V39cu)</text><text x="450" y="16" class="head">V39dj</text>${lines}
    ${a.map((k, i) => item(k, i, 6, 'a', E5C)).join('')}${b.map((k, i) => item(k, i, 450, 'b', DJC)).join('')}</svg>`;
  const gallery = (title, ks) => `<div class="gal"><h4>${title}</h4>${ks.map((k, i) => `<figure class="${k === c.truth ? 'truth' : ''}">${mol(c, k)}<figcaption>#${i + 1}${k === c.truth ? ' ✓ juiste' : ''}</figcaption></figure>`).join('')}</div>`;
  const inAny = c.e5.indexOf(c.truth) >= 0 || c.new.indexOf(c.truth) >= 0;
  return `<div class="compare">${fig}<div>${gallery('E5-top 3', c.e5.slice(0, 3))}${gallery('V39dj-top 3', c.new.slice(0, 3))}
    <div class="gal"><h4>De juiste structuur</h4><figure class="truth">${mol(c, 'truth')}<figcaption>${short(c.truth)}${inAny ? '' : ' · niet in een van beide top 25'}</figcaption></figure></div></div></div>`;
}
function overview() {
  const s = [...D.single].sort((a, b) => b.mrr - a.mrr);
  const bars = [{label: 'V39dj (volledige uitvoer)', v: D.mrr.new, color: DJC, node: 'final'}, {label: 'E5-only (volledige uitvoer)', v: D.mrr.e5, color: E5C, node: 'e5'},
    ...s.map(x => ({label: x.label + ' alleen', v: x.mrr, node: x.node}))].sort((a, b) => b.v - a.v);
  const imp = D.features.map((f, i) => ({label: f, v: D.importance[i], node: D.node_of[i]})).sort((a, b) => b.v - a.v).slice(0, 15);
  return `<div class="grid2"><section><h3>Elk model apart op set V (MRR@25, n=${D.n})</h3>${hbars(bars, 3)}<p class="muted">Losse signalen rangschikken dezelfde E5-top 100. „LightGBM alleen” is zonder slot en schild. Op R3DEV scoorde die vrije variant 0,029 lager, daarom blijven slot en schild aan.</p></section>
    <section><h3>Waar de ranker op let (15 van 65)</h3>${hbars(imp, 3)}<p class="muted">Gemiddelde absolute bijdrage per kandidaat vanaf E5-rang 2. CAS9 (bi en jepa) is de grootste groep: ${pct((D.share.bi || 0) + (D.share.jepa || 0))} hier, ongeveer 60% van de leerwinst op de trainingsset. Op set V is de ranker niet aantoonbaar beter dan de vaste CAS9-regel (+0,0016).</p></section></div>${verloop()}`;
}
const OFFLINE = {'V39co-RiskOn-NoL2-K1500': .5308, 'V39cp-Zoo-Z3A2-AllCand': .5242, 'V39cq-Zoo-Z3A2-AllCand-Unlocked': .5216, 'V39cu-E5Final': .5371, 'V39cv-Z4-Mix50': .5494, 'V39cz-Volledig': .5563, 'dj_slag-v3': .5494};
const offline = l => OFFLINE[l] ?? Object.entries(OFFLINE).find(([k]) => l.startsWith(k.split('-')[0] + '-'))?.[1] ?? null;
function verloop() {
  const subs = window.V39DJ.subs || [], own = subs.filter(x => trackb || !x.trackb);
  const pts = subs.filter(x => !x.trackb && x.lb != null && offline(x.label) != null).map(x => ({name: x.label.split('-')[0], v: offline(x.label), lb: x.lb}));
  const X = v => 46 + (v - .515) / (.56 - .515) * 520, Y = v => 196 - (v - .35) / (.395 - .35) * 180;
  const plot = `<svg viewBox="0 0 590 232" class="scatter"><line x1="46" y1="196" x2="570" y2="196" class="axis"/><line x1="46" y1="12" x2="46" y2="196" class="axis"/>
    ${[.52, .53, .54, .55].map(v => `<text x="${X(v)}" y="210" class="al" text-anchor="middle">${nl(v, 2)}</text>`).join('')}${[.36, .37, .38, .39].map(v => `<text x="40" y="${Y(v) + 3}" class="al" text-anchor="end">${nl(v, 2)}</text><line x1="46" x2="570" y1="${Y(v)}" y2="${Y(v)}" class="gridl"/>`).join('')}
    ${pts.map(p => `<circle cx="${X(p.v)}" cy="${Y(p.lb)}" r="5" fill="${E5C}"><title>${p.name}: V ${nl(p.v, 4)}, LB ${nl(p.lb)}</title></circle><text x="${X(p.v) + 8}" y="${Y(p.lb) + 4}" class="al">${p.name}</text>`).join('')}
    <line x1="${X(D.mrr.new)}" x2="${X(D.mrr.new)}" y1="${Y(.395)}" y2="${Y(.37)}" stroke="${DJC}" stroke-width="7" opacity=".35"/><line x1="${X(D.mrr.new) - 9}" x2="${X(D.mrr.new) + 9}" y1="${Y(.385)}" y2="${Y(.385)}" stroke="${DJC}" stroke-width="2.5"/>
    <text x="${X(D.mrr.new)}" y="${Y(.395) - 3}" class="al" text-anchor="middle">V39dj: verwacht 0,385</text>
    <text x="308" y="228" class="al" text-anchor="middle">MRR@25 op set V (offline)</text><text x="12" y="104" class="al" transform="rotate(-90 12 104)" text-anchor="middle">leaderboard</text></svg>`;
  return `<section><h3>Offline tegen leaderboard</h3><p>De offline winst op V voorspelt de leaderboard slecht: V39cz won offline het meest en scoorde het laagst.</p><div class="grid2"><div>${plot}</div>
    <div class="scroll short"><label class="inline"><input type="checkbox" id="v39tb"${trackb ? ' checked' : ''}> ook Track B (publieke stack)</label><table><thead><tr><th>Ingediend (UTC)</th><th>Versie</th><th class="num">V offline</th><th class="num">LB</th></tr></thead><tbody>${own.map(x => `<tr><td>${esc(x.date)}</td><td>${esc(x.label)}</td><td class="num">${nl(offline(x.label), 4)}</td><td class="num">${x.lb == null ? '–' : nl(x.lb)}</td></tr>`).join('')}</tbody></table></div></div></section>`;
}

// ---------- view ----------
async function render() {
  if (!active) return;
  const box = $('v39dj');
  try { await need(); } catch (e) { box.innerHTML = `<p class="warn">Gegevens niet gevonden (${esc(e.message)}). Bouw ze met export_dash.py op node2.</p>`; return; }
  const c = sel ? await caseData(sel) : null, list = cases(), r = sel && rows[sel], at = list.indexOf(sel);
  const state = new URLSearchParams(location.hash.slice(1));
  state.set('v39dj', sel || 'alle'); state.set('knoop', node); state.set('filter', filter); state.delete('tab');
  try { window.history.replaceState(null, '', '#' + state); } catch (e) { /* file:// */ }
  const focused = document.activeElement && document.activeElement.closest('#v39dj [data-node]');
  box.innerHTML = `
  <p class="intro"><b>Set V, delen 00–08:</b> 819 moleculen die niet in de training van de ranker zaten (voor FPNet v7: 527 validatie, 292 uitgesloten), gemeten met exact dit notebook (sha ${D.files['notebook.ipynb'].sha256.slice(0, 8)}). De trainingsset U0 en de gesloten delen V 09–13 staan hier niet op. Intern: bevat de antwoorden.</p>
  <div class="kpis"><div><b>${nl(D.mrr.e5, 4)}</b><span>E5-only op V</span></div><div><b>${nl(D.mrr.new, 4)}</b><span>V39dj op V</span></div>
    <div><b>+${nl(D.bench.delta, 4)}</b><span>95% ${nl(D.bench.ci95[0], 4)} tot ${nl(D.bench.ci95[1], 4)}</span></div><div><b>${D.bench.wins} / ${D.bench.losses}</b><span>winst / verlies</span></div>
    <div><b>0,385</b><span>verwachte LB (0,370–0,395)</span></div></div>
  <div class="casebar"><label>Filter <select id="v39f">${FILTERS.map(f => `<option value="${f[0]}"${filter === f[0] ? ' selected' : ''}>${f[1]}</option>`).join('')}
    ${D.single.filter(s => s.key !== 'e5').map(s => `<option value="m:${s.key}"${filter === 'm:' + s.key ? ' selected' : ''}>${esc(s.label)} op #1, E5 niet</option>`).join('')}</select></label>
    <label>Molecuul <input id="v39c" list="v39list" placeholder="V1K_…" value="${sel || ''}" size="10"></label><datalist id="v39list">${list.map(id => `<option value="${id}">`).join('')}</datalist>
    <button type="button" class="btn" id="v39p">‹ vorige</button><button type="button" class="btn" id="v39n">volgende ›</button><span class="muted">${at >= 0 ? `${at + 1} van ` : ''}${list.length}</span>
    ${sel ? '<button type="button" class="btn" id="v39all">Alle moleculen</button>' : '<button type="button" class="btn" id="v39any">Toon een winst</button>'}</div>
  ${r ? `<p class="verdict">De juiste structuur staat bij E5 <b style="color:${E5C}">${r.e5 ? 'op #' + r.e5 : 'buiten de top 25'}</b> en bij V39dj <b style="color:${DJC}">${r.dj ? 'op #' + r.dj : 'buiten de top 25'}</b>. Op elke knoop: de rang die dat signaal alleen aan de juiste geeft (=#1: gedeelde eerste plaats).</p>`
    : '<p class="verdict">Klik een knoop voor in- en uitvoer en bestanden. Kies een molecuul om de waarden door de keten te volgen. Lijndikte naar de kenmerken = aandeel in de beslissing.</p>'}
  <div class="diagram">${diagram(c)}</div>
  <div class="panel" id="v39panel">${panel(c)}</div>
  ${c ? `<section><h3>Van E5 naar V39dj</h3>${lists(c)}</section>` : overview()}`;
  if (focused) box.querySelector(`.diagram [data-node="${focused.dataset.node}"]`)?.focus({preventScroll: true});
}
async function pick(id) { if (id && !rows[id]) return; sel = id || null; cand = null; await render(); }
function step(d) { const list = cases(); if (!list.length) return; const i = list.indexOf(sel); pick(list[i < 0 ? 0 : (i + d + list.length) % list.length]); }
function activate() {
  active = true; $('h15').hidden = true; $('c455').hidden = true; $('v39dj').hidden = false;
  document.querySelectorAll('[data-view]').forEach(b => b.setAttribute(b.getAttribute('role') === 'tab' ? 'aria-selected' : 'aria-pressed', 'false'));
  document.querySelector('[data-v39]').setAttribute('aria-pressed', 'true');
  render();
}
function deactivate() {
  if (!active) return;
  active = false; $('v39dj').hidden = true; $('h15').hidden = false; document.querySelector('[data-v39]').setAttribute('aria-pressed', 'false');
  const h = new URLSearchParams(location.hash.slice(1)); ['v39dj', 'knoop', 'filter'].forEach(k => h.delete(k));
  try { window.history.replaceState(null, '', '#' + h); } catch (e) { /* file:// */ }
}
function fromHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  if (!h.has('v39dj')) return false;
  const v = h.get('v39dj').toUpperCase();
  sel = v.startsWith('V1K_') ? v : null; node = N[h.get('knoop')] ? h.get('knoop') : node; filter = h.get('filter') || filter;
  return true;
}
function init() {
  const box = $('v39dj'), button = document.querySelector('[data-v39]');
  if (!box || !button) return;
  button.addEventListener('click', () => active ? null : activate());
  document.addEventListener('click', e => { if (e.target.closest('[data-view],[data-go],[data-djslag]')) deactivate(); }, true);
  box.addEventListener('click', e => {
    const id = e.target.id;
    if (id === 'v39p') return step(-1);
    if (id === 'v39n') return step(1);
    if (id === 'v39all') return pick(null);
    if (id === 'v39any') { filter = 'winst'; return step(1); }
    const f = e.target.closest('[data-filter]');
    if (f) { filter = f.dataset.filter; sel = null; return step(1); }
    const k = e.target.closest('[data-cand]');
    if (k) { cand = k.dataset.cand; node = 'lgbm'; render().then(() => $('v39panel').scrollIntoView({block: 'nearest', behavior: 'smooth'})); return; }
    const n = e.target.closest('[data-node]');
    if (n && N[n.dataset.node]) { node = n.dataset.node; const below = !n.closest('.diagram'); render().then(() => { if (below) $('v39panel').scrollIntoView({block: 'start', behavior: 'smooth'}); }); }
  });
  box.addEventListener('keydown', e => {
    const n = e.target.closest('.node');
    if (n && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); node = n.dataset.node; render(); }
  });
  box.addEventListener('mouseover', e => {
    const n = e.target.closest('.diagram .node'), id = n ? n.dataset.node : null;
    if (id === hover || !D) return;
    hover = id;
    const focus = hover || node, linked = new Set([focus]);
    E.forEach(([a, b]) => { if (a === focus) linked.add(b); if (b === focus) linked.add(a); });
    box.querySelectorAll('.diagram .node').forEach(g => g.classList.toggle('dim', !!hover && !linked.has(g.dataset.node)));
    box.querySelectorAll('.diagram .edge').forEach((p, i) => p.classList.toggle('on', E[i][0] === focus || E[i][1] === focus));
  });
  box.addEventListener('change', e => {
    if (e.target.id === 'v39f') { filter = e.target.value; const list = cases(); if (sel && !list.includes(sel)) sel = list[0] || null; render(); }
    else if (e.target.id === 'v39c') { const v = e.target.value.trim().toUpperCase(); pick(/^\d+$/.test(v) ? 'V1K_' + v.padStart(4, '0') : v); }
    else if (e.target.id === 'v39tb') { trackb = e.target.checked; render(); }
  });
  addEventListener('hashchange', () => setTimeout(() => { if (fromHash()) activate(); else deactivate(); }, 0));
  if (fromHash()) {      // app.js finishes its own start first (it shows the case view); then this view takes over
    activate();
    let tries = 0;
    const wait = setInterval(() => { if (window.H15 || ++tries > 200) { clearInterval(wait); setTimeout(() => { fromHash(); activate(); }, 50); } }, 100);
  }
}
init();
})();
