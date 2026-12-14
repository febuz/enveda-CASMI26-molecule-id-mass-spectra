// dj_slag: design of the reranker after the E5 inclusions. Every part carries a tag: nieuw, gewijzigd, gelijk or vervallen (against V39dj).
// Own view of 00_index.html; numbers from data.js (prune_report.json and rerank_report.json, written on node2).
(() => {
'use strict';
const FILES = 'testcases15k/dj_slag/bestanden/', $ = id => document.getElementById(id), D = window.DJ_SLAG || {}, P = D.prune || {}, R = D.rerank, R2 = D.v2, R3 = D.v3, OP = D.optuna, B3 = D.bench3;
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const nl = (x, d = 4) => x == null ? '–' : Number(x).toLocaleString('nl-NL', {minimumFractionDigits: d, maximumFractionDigits: d}), int = x => x == null ? '–' : Number(x).toLocaleString('nl-NL');
const sg = (x, d = 4) => x == null ? '–' : (x >= 0 ? '+' : '−') + nl(Math.abs(x), d);
const TAG = {nieuw: 'nieuw', gewijzigd: 'gewijzigd', gelijk: 'gelijk', vervallen: 'vervallen', leren: 'alleen leren', afgewezen: 'niet aangenomen', gestopt: 'gestopt', nul: 'nul-uitslag', loopt: 'loopt'};
const rounds = P.rounds || [], last = rounds[rounds.length - 1], kept = (P.final || {}).rules ?? (last ? last.rules_stay : null), beta = R ? R.chosen.beta : null, leaves = R ? R.chosen.leaves : null;
// 14-12: variants on v3 (v4, SAFE, RiskOn), the H2O AutoML arm, the morning's zero tests and the PR links.
const V4 = D.v4, SF = D.safe, RK = D.riskon, AM = D.automl, Z = D.zero || {}, PRS = D.prs || [], SY = D.sync, LB = D.lb || {};
const ci = (x, d = 4) => x ? `${sg(x[0], d)} tot ${sg(x[1], d)}` : '–';
const dbar = (x, m, thr) => { const p = Math.min(50, 50 * Math.abs(x || 0) / m); return `<span class="db" title="${sg(x)}"><i class="${x >= 0 ? 'pos' : 'neg'}" style="${x >= 0 ? 'left' : 'right'}:50%;width:${p.toFixed(1)}%"></i>${thr != null ? `<b style="left:${Math.min(100, 50 + 50 * thr / m).toFixed(1)}%"></b>` : ''}</span>`; };
const A5 = D.automl5k, VD = D.vondsten || {};
const AMB = AM && AM.gpu && AM.gpu.length ? AM.gpu.reduce((a, r) => r.d > a.d ? r : a) : null;
const fails = t => { const f = Object.entries(t || {}).filter(([, v]) => !v).map(([k]) => k.split(' ')[0]); return f.length ? 'regel ' + f.join(', ') : 'schijnregel'; };
const VAR = {
  v3: {lab: 'v3', st: 'ingediend', node: 'csv', doel: ['isdb', 'lgbm', 'plus', 'slot', 'csv'], sub: {csv: 'ingediend 08:51Z'},
    note: 'De ingediende versie: ISDB-cosinus als kenmerk, LightGBM leert de afwijking van de E5-volgorde, plaats 1 en het schild vast.'},
  v4: {lab: 'v4', st: A5 ? 'iteraties = v3 · AutoML loopt' : 'gestopt = v3', node: 'v4', doel: ['lgbm', 'isdb', 'leer', 'h2o'], sub: {lgbm: '12 pogingen, 0 aangenomen', h2o: '5000 kenm. · loopt'},
    note: 'Twaalf extra kenmerken en instellingen op v3: geen enkele haalde de vooraf vastgelegde regel (v4 = v3). Daarna de AutoML-toets met ~5000 kenmerken op Kaggle; die loopt nog' + (A5 ? ` (klaar ${A5.klaar})` : '') + '.'},
  safe: {lab: 'SAFE', st: 'gestopt = v3', node: 'safe', doel: ['plus', 'slot'], sub: {plus: 'λ 1 · geen poort = v3'},
    note: 'E5-anker λ en een poort per molecuul tussen LightGBM en het slot. De keuze buiten de vouw was v3 zelf; set V is niet geopend.'},
  riskon: {lab: 'RiskOn', st: AMB ? 'getoetst, niet aangenomen' : 'getoetst · AutoML loopt', node: 'riskon', doel: ['plus', 'h2o'], sub: {plus: '+ risk4-regel (0 van 8)', h2o: AMB ? `beste ${sg(AMB.d)} · eis +0,005` : 'XGBoost op GPU · loopt'},
    note: AMB ? `Eén extra regel na LightGBM (acht armen, geen vrijgegeven) en H2O AutoML gemengd met LightGBM: beste menging w = ${nl(AMB.w, 2)} geeft ${sg(AMB.d)}, onder de eis van +0,005. Het notebook draait als proefrun op node2.`
      : 'Eén extra regel na LightGBM (acht armen getoetst, geen vrijgegeven) en H2O AutoML als tweede model naast LightGBM (loopt nog).'}};
const OF = {v4: 'v4', safe: 'safe', riskon: 'riskon'};
const ON = {cfmneg: ['isdb'], cat27: ['lgbm'], v4: ['lgbm', 'isdb', 'leer', 'h2o'], safe: ['plus', 'slot'], riskon: ['plus', 'slot'], h2o: ['plus', 'lgbm'], tims: ['lgbm'], nojev: ['som', 'lgbm'], nbr: ['lgbm']};
let active = false, node = 'lgbm', ver = 'v3';

const N = {}, add = (id, x, y, w, h, label, sub, tag) => { N[id] = {id, x, y, w, h, label, sub, tag}; };
add('spectra', 10, 60, 130, 50, 'Testspectra', 'pieken, adduct', 'gelijk');
add('stages', 10, 210, 130, 50, 'Stage 0–10', 'kandidaten en E5', 'gelijk');
add('lijst', 180, 210, 130, 50, 'E5-lijst', 'top 250 (was 100)', 'gewijzigd');
add('prior', 355, 20, 190, 50, 'Startscore', '−β · ln(E5-rang)', 'nieuw');
add('scores', 355, 80, 190, 50, 'Losse modellen', 'E5, 5 rankers, FPNet, breuken', 'gelijk');
add('enc', 355, 140, 190, 50, 'CAS9 bi en jepa', 'alle 250 (was 100)', 'gewijzigd');
add('fam', 355, 200, 190, 50, 'JEV: 5 families', 'alle 250 (was top 25)', 'gewijzigd');
add('regels', 355, 260, 190, 50, 'JEV-regels', kept ? `${int(kept)} na snoeien` : 'worden gesnoeid', 'nieuw');
add('ums', 355, 320, 190, 44, 'UltraMS (v2)', 'eigen hoofd, alle 250', 'nieuw');
add('isdb', 355, 374, 190, 44, 'ISDB (v3)', 'voorspelde spectra', 'nieuw');
add('lib', 355, 424, 190, 40, 'Bibliotheek als kenmerk', '7 kenmerken', 'vervallen');
add('query', 355, 470, 190, 40, 'Spectrumkenmerken', '11 kenmerken', 'vervallen');
add('som', 590, 260, 140, 50, 'JEV-samenvatting', '6 scores', 'nieuw');
add('lgbm', 775, 156, 150, 64, 'LightGBM', '62 kenmerken, één richting', 'gewijzigd');
add('plus', 775, 40, 150, 50, 'Optellen', 'start + afwijking', 'nieuw');
add('slot', 970, 40, 140, 50, 'Slot en schild', 'plaats 1 vast · 0,70', 'gewijzigd');
add('ext', 970, 320, 140, 50, 'Open spectra (v2)', 'vaste regel: plaats 2', 'nieuw');
add('final', 1150, 40, 110, 50, 'Finalize', 'top 25', 'gelijk');
add('csv', 1130, 156, 130, 50, 'submission.csv', 'de inzending', 'gelijk');
add('parquet', 1130, 240, 130, 50, 'dj_slag_…parquet', 'alle voorspellingen', 'nieuw');
add('setS', 10, 560, 130, 50, 'JEV-set S', P.n ? `${int(P.n)} moleculen` : 'eigen lijsten', 'leren');
add('snoei', 355, 560, 190, 50, 'Tien snoeirondes', `${int(P.start || 21423)} → ${kept ? int(kept) : '…'} regels`, 'leren');
add('setU', 590, 560, 140, 50, 'Set U0', '1.162 moleculen', 'leren');
add('leer', 775, 560, 150, 50, 'Herranker leren', 'β en bladeren kiezen', 'leren');
add('toets', 970, 560, 140, 50, 'Toets', 'set V en R3DEV', 'leren');
add('h2o', 800, 248, 125, 50, 'H2O AutoML', A5 ? '65 klaar · 5000 loopt' : 'naast LightGBM', A5 ? 'loopt' : AMB ? (AM.gpu.some(r => r.ok) ? 'nieuw' : 'afgewezen') : 'loopt');
[['v4', 'v4: 12 iteraties', '0 van 12 aangenomen → v3', 'afgewezen'], ['safe', 'SAFE: λ en poort', '28 instellingen → v3 zelf', 'gestopt'],
  ['riskon', 'RiskOn: risk4-regels', 'beste +0,0003 < +0,0015', 'afgewezen'], ['tims', 'L2_tims als kenmerk', Z.tims ? `${sg(Z.tims.d)} · schijn ${sg(Z.tims.sham)}` : 'nul', 'nul'],
  ['nojev', 'Zonder JEV-scores', Z.nojev ? `${sg(Z.nojev.d)} · eis +0,0020` : 'nul', 'nul'], ['nbr', 'Netwerk in de testset', Z.nbr ? `${sg(Z.nbr.d)} · schijn ${sg(Z.nbr.sham)}` : 'nul', 'nul'],
  ['cat27', 'Stofklasse-dummies', Z.cat27 ? `${sg(Z.cat27.d)} · schijn ${sg(Z.cat27.sham)}` : 'nul', 'nul'], ['cfmneg', 'Negatieve ISDB (cfm)', 'V +38 antw. ≈ +0,0007', 'nul']]
  .forEach(([id, l, s, t], i) => add(id, 10 + i * 157, 692, 150, 52, l, s, t));
const E = [['spectra', 'stages', ''], ['spectra', 'enc', ''], ['spectra', 'fam', ''], ['spectra', 'regels', 'signaalstand'], ['stages', 'lijst', ''], ['lijst', 'prior', 'rang'], ['lijst', 'scores', ''], ['lijst', 'enc', ''], ['lijst', 'fam', ''],
  ['lijst', 'regels', 'structuurdelen'], ['lijst', 'ums', ''], ['spectra', 'ums', ''], ['ums', 'lgbm', ''], ['lijst', 'isdb', ''], ['spectra', 'isdb', ''], ['isdb', 'lgbm', ''], ['ext', 'slot', ''], ['lijst', 'lib', ''], ['lijst', 'query', ''], ['regels', 'som', ''], ['scores', 'lgbm', ''], ['enc', 'lgbm', ''], ['fam', 'lgbm', ''], ['som', 'lgbm', ''], ['prior', 'plus', ''], ['lgbm', 'plus', 'afwijking'],
  ['plus', 'slot', ''], ['slot', 'final', ''], ['final', 'csv', ''], ['lgbm', 'parquet', ''], ['setS', 'snoei', ''], ['snoei', 'regels', 'overblijvers'], ['setU', 'leer', ''], ['leer', 'lgbm', 'bevroren model'], ['leer', 'toets', ''], ['leer', 'h2o', 'zelfde vouwen'], ['h2o', 'plus', 'mengen w']];
const INFO = {
  spectra: ['De gemeten spectra per molecuul.', 'Niets gewijzigd.'],
  stages: ['Het bestaande V39cu-deel: kandidaten ophalen, FPNet, vijf rankers en de E5-score.', 'Niets gewijzigd. Dit deel bepaalt welke moleculen meedoen.'],
  lijst: ['De 250 beste kandidaten van E5 gaan door naar de herranker.', 'Was 100. In top 250 staan op set V 702 van de 819 juiste antwoorden (696 in top 100, 706 in top 500). Er zitten er 112 niet in de pool; die kan geen herranker redden.'],
  prior: ['De score begint bij −β · ln(E5-rang). Zonder sterk bewijs blijft de E5-volgorde dus staan.', beta ? `β = ${nl(beta, 1)}, gekozen op U0 buiten de fold uit 0,5, 1 en 2.` : 'β wordt gekozen op U0, buiten de fold, uit 0,5, 1 en 2.'],
  scores: ['E5, de vijf rankers P, B, S, R4b en R4s, populariteit, basisscore, FPNet-vingerafdruk, breukdekking en massafout.', 'Dezelfde scores als in V39dj.'],
  enc: ['Eigen netwerk dat spectrum en molecuul vergelijkt: rechtstreeks (bi) en via de voorspellerkop (jepa).', 'Nu over 250 kandidaten in plaats van 100. In zeven van de tien bekeken cases bracht dit het juiste antwoord van E5-plaats 19–77 naar plaats 1–13.'],
  fam: ['Vijf vaste JEV-scores: massastraf, adductstraf, neutraal verlies, fragmentdekking en bindingsenergie.', 'Nu over de hele lijst. In V39dj kreeg een kandidaat onder plaats 25 nooit JEV-punten.'],
  regels: ['Een regel koppelt een structuurdeel aan een signaal: staat het signaal in het spectrum, dan krijgt wie het deel heeft punten; ontbreekt het, dan kost het punten. Contrastregels vergelijken twee delen.', 'Nieuw. Alleen regels die tien snoeirondes overleven doen mee.'],
  som: ['Zes scores: het gesnoeide regelmodel, de som over ionen, verliezen en contrastregels, en alles vóór en alles tegen de kandidaat.', 'Nieuw. Losse regels zijn te veel voor de 467 leerzame moleculen van U0; zes scores niet.'],
  isdb: ['Voorspelde spectra van natuurstoffen (ISDB, gemaakt met CFM-ID 4, CC BY 4.0). Per kandidaat meten we hoe goed het gemeten spectrum op het voorspelde lijkt. Een kandidaat zonder voorspeld spectrum krijgt het gemiddelde van de lijst, dus geen straf en geen bonus.', 'Nieuw in v3. Helpt als het antwoord in ISDB staat, kost iets als dat niet zo is.'],
  ums: ['UltraMS is een open netwerk dat spectra omzet in vectoren. Ons eigen hoofd vertaalt die naar een score per kandidaat.', 'Nieuw in v2. In V39dj en dj_slag v1 was UltraMS wel gekoppeld, maar de kolom bleef leeg. Valt UltraMS uit, dan rekent het v1-model door.'],
  ext: ['294.257 open spectra van 135.488 stoffen buiten de wedstrijddata: GNPS MULTIPLEX, MassBank en MSnLib. Past een spectrum voor 0,80 of meer bij dezelfde stof en massa, dan gaat die stof naar plaats 2.', 'Nieuw in v2, als vaste regel. Op set V en R3DEV veranderde de regel geen enkele lijst. Verwante stoffen zoeken in deze set werkt niet beter dan gokken en zit er niet in. Openbaar op Kaggle als casmi26-extlib-v3.'],
  lib: ['Bibliotheektreffers (library, emax, dmax).', 'Vervallen als kenmerk: op U0 is zo’n treffer nooit het juiste antwoord, dus leerde het model ze onterecht af te straffen. Ze sturen alleen nog het schild.'],
  query: ['Adduct, toestel, botsingsenergie en aantal pieken.', 'Vervallen: voor alle kandidaten van een molecuul gelijk en zonder meetbare winst.'],
  lgbm: ['LightGBM lambdarank, drie zaden. Leert alleen de afwijking van de E5-volgorde.', `Gewijzigd: ${leaves || '7 of 15'} bladeren, en meer bewijs verlaagt de score nooit.`],
  plus: ['Eindscore = startscore + gemiddelde van de drie LightGBM-modellen.', 'Nieuw.'],
  slot: ['Plaats 1 van E5 blijft altijd staan. Bij een bibliotheektreffer vanaf 0,70 in de lijst blijft de hele E5-volgorde staan.', 'Het schild ging van 0,80 naar 0,70. ' + (VD.zicht || '')],
  final: ['De slotstap van het notebook: isomeren samenvoegen en 25 antwoorden exporteren.', 'Niets gewijzigd.'], csv: ['Het bestand dat Kaggle scoort.', 'Zelfde vorm.'],
  parquet: ['Alle voorspellingen, JEV-scores, kenmerken (x_*), scores per zaad en de rang voor en na, per kandidaat.', 'Vervangt lgbm_all_predictions.parquet.'],
  setS: ['Een apart deel van de wedstrijdtraining met eigen kandidatenlijsten. Geen moleculen uit U, V of R3DEV; 34 van de 660 R3DEV-antwoorden komen wel elders in het JEV-domein voor en worden apart getoetst.', 'Nieuw.'],
  snoei: ['Per ronde leert LightGBM op de A5000 met alle overgebleven regels plus 2.000 geschudde kopieën. Een regel blijft alleen als hij meer oplevert dan 99% van de geschudde kopieën.', 'Nieuw. Elke ronde houdt een ander vijfde deel achter.'],
  setU: ['Open moleculen met lijsten uit het echte notebook. Bij 467 staat het juiste antwoord op plaats 2–100.', 'Zelfde leerset als V39dj.'],
  leer: ['Zes instellingen (β × bladeren) in vijf vouwen. De beste gaat door.', 'V en R3DEV doen hier niet aan mee.'],
  toets: ['Eén lezing met vooraf vastgelegde eisen.', R ? (R.passed ? 'Gehaald.' : 'Niet gehaald: V39dj blijft de inzending.') : 'Loopt nog.'],
  h2o: ['Twee toetsen van H2O AutoML als tweede model naast de finale LightGBM: klein (65 kenmerken, node2, klaar) en groot (~5000 kenmerken, Kaggle, loopt). De kleine: H2O AutoML zoekt per buitenvouw het beste XGBoost-model (GPU) dat per kandidaat voorspelt of het het juiste antwoord is, op dezelfde 65 kenmerken als LightGBM (62 van v3 plus E5-rang, bibliotheektreffer en ISDB). De uitkomst (logit) wordt gemengd met de v3-score: (1 − w) · v3 + w · AutoML, w = 0,25 tot 1.',
    AMB ? (A5 ? `Groot: ${A5.status}, gestart ${A5.start}, klaar ${A5.klaar}; regel Δ(B − L) ≥ +0,005. ` : '') + `Klein: klaar om 10:00Z, 5 van 5 buitenvouwen (andere sessie, map risk4codex/fast/automl op node2; alleen gelezen). Beste menging w = ${nl(AMB.w, 2)}: ${sg(AMB.d)} [${ci(AMB.ci)}] tegen v3, ${AMB.wi} beter en ${AMB.l} slechter. Geen enkele w haalt de eis (v4-regels én minstens +0,005), dus AutoML gaat niet in v3.`
      : 'Loopt nog (andere sessie, map risk4codex/fast/automl op node2; alleen gelezen). Er is nog geen MRR-uitslag; die komt na de laatste vouw in automl_gpu.json. Toelaatbaar alleen bij de v4-regels én minstens +0,005 tegen v3.'],
  v4: ['Twaalf verbeteringen op v3, één voor één, telkens bovenop wat al was aangenomen. Buiten de vouw op U0 en R3DEV (1.873 moleculen, 3 × 5 vouwen); set V blijft dicht.',
    'Geen enkele iteratie haalde de regel. v4 = v3: er is geen v4-notebook gebouwd en set V is niet geopend.'],
  safe: ['v3 met begrensd verlies tegen E5: score = −ln(E5-rang) + λ · afwijking v3, met per molecuul een poort (geen, ISDB-dekking of ISDB-cosinus ≥ τ). Plaats 1 en het schild blijven.',
    'Gestopt volgens de vooraf vastgelegde regel. Alle 28 instellingen waren toelaatbaar; de keuze was λ 1 zonder poort, dus v3 zelf. Ook met amendement 1 (R3DEV zonder ISDB ≥ −0,002) bleef dat v3 (+0,0063). De leerset ziet het V-verlies bij antwoorden zonder ISDB (−0,0068) niet. De voorzichtige finale is de E5-lijn (V39cb 0,385, V39cu 0,383).'],
  riskon: ['RiskOn-variant van v3 (notebook “dj_save RiskOn v4 · experiment op DEV”, profiel RISK_ON_MAX): na LightGBM één extra regel in stap 10d. Acht regels getoetst met dezelfde regel als v4.',
    'Geen regel vrijgegeven. De beste is margin (+0,0003; 7 beter, 1 slechter), ver onder de eis van +0,0015. Het notebook draait als proefrun op node2 (control.ipynb en trial.ipynb, andere sessie); op de bus staat geen claim of inzending. Herkomst: experiment op DEV.'],
  tims: ['De score van het timsTOF-netwerk L2_tims als extra kenmerk van de v3-ranker. Per stof het cv5-foldmodel dat de stof niet zag (lektoets: uitgehouden 0,531 tegen gezien 0,721).',
    'Nul-uitslag: niet beter dan de beste schijnarm en onder de eis van +0,003. Set V niet geopend.'],
  nojev: ['v3 zonder de 12 JEV-kenmerken (verbeterpunt 2). In v1 gaf weglaten op set V 0,5462 tegen 0,5440.',
    'Nul-uitslag: zonder is lager, niet beter. De JEV-kenmerken blijven in v3. Set V niet geopend.'],
  nbr: ['Buursteun van spectraal verwante stoffen binnen dezelfde set als kenmerk, met de netwerkcode uit de RiskOn-audit (PR #170).',
    'Nul-uitslag: gelijk aan de schijnarm. In U0 had geen enkel juist antwoord buursteun. Set V niet geopend. ' + (VD.netwerk || '')],
  cat27: ['33 kenmerken: stofklasse-dummies (27cat) en de overeenstemming van de kandidaat met de klassen in de E5-top, als extra kenmerken van de v3-ranker.',
    'Nul-uitslag: gelijk aan de beste schijnarm. Set V niet geopend. Dezelfde dummies zitten ook in de AutoML-set met ~5000 kenmerken.'],
  cfmneg: ['Voorspelde spectra in negatieve modus (cfm_neg.zip, 374.799 nieuwe stoffen) als uitbreiding van ISDB.',
    VD.cfm || 'Niet gebouwd: verwachte winst te klein.']};
function v4Table() {
  if (!V4) return '';
  return `<p>Start v3 buiten de vouw: ${nl(V4.start)}. Een iteratie blijft als: gemiddeld ≥ +0,0015 (oranje streep), R3DEV ≥ 0, U0 ≥ −0,001, geen klasse onder −0,005; bij 4–10 ook beter dan de schijnversie.</p><div class="scroll"><table class="wide"><thead><tr><th class="num">Nr</th><th>Iteratie</th><th>Wat</th><th>Verschil met v3</th><th class="num">95%</th><th class="num">U0</th><th class="num">R3DEV</th><th class="num">klasse 1 · 2 · 3</th><th class="num">schijn</th><th>Uitslag</th></tr></thead><tbody>${V4.steps.map(s => `<tr><td class="num">${s.nr}</td><td><b>${esc(s.arm)}</b></td><td>${esc(s.wat)}</td><td>${dbar(s.d, .003, .0015)} ${sg(s.d)}</td><td class="num muted">${ci(s.ci)}</td><td class="num">${sg(s.u0)}</td><td class="num">${sg(s.r3)}</td><td class="num">${s.k.map(x => sg(x)).join(' · ')}</td><td class="num">${s.sham == null ? '–' : sg(s.sham)}</td><td>${s.keep ? '✓ aangenomen' : '✗ ' + fails(s.test)}</td></tr>`).join('')}</tbody></table></div>`;
}
function safeTable() {
  if (!SF) return '';
  const k = SF.keuze, g = SF.groepen;
  return `<p>Tegen E5 (${nl(SF.e5)}) buiten de vouw, n = ${int(SF.n)}: R3DEV ${int(g.R3DEV)}, klasse 1/2/3 ${int(g.klasse1)}/${int(g.klasse2)}/${int(g.klasse3)}, antwoord zonder ISDB ${int(g.antwoord_zonder_isdb)}, waarvan R3DEV ${int(g.R3DEV_zonder_isdb)}. Gekozen (groen): λ ${nl(k.lambda, 2)}, poort ${esc(k.poort)}.</p><div class="scroll"><table class="wide"><thead><tr><th class="num">λ</th><th>Poort</th><th class="num">door poort</th><th class="num">MRR</th><th>tegen E5</th><th class="num">R3DEV</th><th class="num">klasse 1</th><th class="num">klasse 2</th><th class="num">zonder ISDB</th><th class="num">R3DEV zonder ISDB</th><th>Toelaatbaar</th></tr></thead><tbody>${SF.rooster.map(r => `<tr${r.lambda === k.lambda && r.poort === k.poort ? ' class="djpick"' : ''}><td class="num">${nl(r.lambda, 2)}</td><td>${esc(r.poort)}</td><td class="num">${int(r.moleculen_door_poort)}</td><td class="num">${nl(r.mrr)}</td><td>${dbar(r.alle, .02)} ${sg(r.alle)}</td><td class="num">${sg(r.R3DEV)}</td><td class="num">${sg(r.klasse1)}</td><td class="num">${sg(r.klasse2)}</td><td class="num">${sg(r.antwoord_zonder_isdb)}</td><td class="num">${sg(r.R3DEV_zonder_isdb)}</td><td>${r.toelaatbaar ? '✓' : '✗'}</td></tr>`).join('')}</tbody></table></div>`;
}
function riskonTable() {
  if (!RK) return '';
  return `<p>Basis v3 buiten de vouw: ${nl(RK.base)} (1.873 moleculen). Zelfde regel als v4: gemiddeld ≥ +0,0015 (oranje streep), R3DEV ≥ 0, U0 ≥ −0,001, geen klasse onder −0,005.</p><div class="scroll"><table class="wide"><thead><tr><th>Arm</th><th>Regel na LightGBM</th><th>Verschil met v3</th><th class="num">95%</th><th class="num">beter/slechter</th><th class="num">U0</th><th class="num">R3DEV</th><th class="num">klasse 1 · 2 · 3</th><th>Uitslag</th></tr></thead><tbody>${RK.arms.map(a => `<tr><td><b>${esc(a.arm)}</b></td><td>${esc(a.regel)}</td><td>${dbar(a.d, .003, .0015)} ${sg(a.d)}</td><td class="num muted">${ci(a.ci)}</td><td class="num">${a.w}/${a.l}</td><td class="num">${sg(a.u0)}</td><td class="num">${sg(a.r3)}</td><td class="num">${a.k.map(x => sg(x)).join(' · ')}</td><td>${a.keep ? '✓ vrijgegeven' : '✗ ' + fails(a.test)}</td></tr>`).join('')}</tbody></table></div>`;
}
function automlView() {
  if (!AM) return '';
  const gpu = AM.gpu ? `<h4>H2O AutoML gemengd met v3: (1 − w) · v3 + w · AutoML (MRR@25, buiten de vouw, n = ${int(AM.n)})</h4><div class="scroll"><table class="wide"><thead><tr><th class="num">w</th><th class="num">MRR</th><th>Verschil met v3 (${nl(AM.base)})</th><th class="num">95%</th><th class="num">beter/slechter</th><th class="num">U0</th><th class="num">R3DEV</th><th class="num">klasse 1 · 2 · 3</th><th>Toelaatbaar</th></tr></thead><tbody>${AM.gpu.map(r => `<tr${r === AMB ? ' class="djpick"' : ''}><td class="num">${nl(r.w, 2)}</td><td class="num">${nl(r.mrr)}</td><td>${dbar(r.d, .01, .005)} ${sg(r.d)}</td><td class="num muted">${ci(r.ci)}</td><td class="num">${r.wi}/${r.l}</td><td class="num">${sg(r.u0)}</td><td class="num">${sg(r.r3)}</td><td class="num">${r.k.map(x => sg(x)).join(' · ')}</td><td>${r.ok ? '✓' : '✗ ' + (r.keep ? 'onder +0,005' : fails(r.test))}</td></tr>`).join('')}</tbody></table></div><p class="muted">Eis: de v4-regels én minstens +0,005 (oranje streep). Groen: beste w.</p>` : '';
  const big = A5 ? `<h4>Groot: ~${int(A5.plafond)} kenmerken op Kaggle · ${esc(A5.status)} (stand ${esc(A5.stand)})</h4><p>Kernel <a href="${A5.url}" target="_blank" rel="noopener">${esc(A5.kernel)}</a> v${A5.versie}, gestart ${esc(A5.start)}, klaar ${esc(A5.klaar)} (bus ${esc(A5.bus)}). Dataset ${esc(A5.dataset)}. ${esc(A5.data)}.</p><div class="two"><div><table><thead><tr><th>Kenmerkgroep</th><th class="num">aantal</th></tr></thead><tbody>${A5.kenmerken.map(([k, n]) => `<tr><td>${esc(k)}</td><td class="num">${typeof n === 'number' ? int(n) : esc(n)}</td></tr>`).join('')}<tr><td><b>plafond</b></td><td class="num"><b>${int(A5.plafond)}</b></td></tr></tbody></table></div><div><table><thead><tr><th>Arm</th><th>Wat (zelfde vouwen, U0 buiten de vouw)</th></tr></thead><tbody>${A5.armen.map(([k, t]) => `<tr><td><b>${esc(k)}</b></td><td>${esc(t)}</td></tr>`).join('')}</tbody></table><p><b>Regel:</b> ${esc(A5.regel)}. Uitgesloten: ${esc(A5.uitgesloten)}.</p></div></div><h4>Klein: 65 kenmerken op node2 (klaar)</h4>` : '';
  return `${big}<p><b>Stand ${esc(AM.stand)} (date -u op node2):</b> ${AM.folds_klaar} van ${AM.folds} buitenvouwen klaar. ${esc(AM.cfg)}.</p>${gpu}<div class="two"><div><h4>Beste model per vouw (AUCPR)</h4><table><thead><tr><th>Vouw</th><th class="num">AUCPR binnen de vouw</th></tr></thead><tbody>${AM.aucpr.map(([f, v]) => `<tr><td>${f}</td><td class="num">${nl(v)}</td></tr>`).join('')}</tbody></table><p class="muted">AUCPR is de leermaat van H2O (juist antwoord ja/nee), geen MRR. Niet vergelijken met de MRR-getallen hiernaast.</p></div>
  <div><h4>Al getoetst: XGBoost-ranker op GPU, gemengd met v3 (MRR@25)</h4><table><thead><tr><th class="num">w</th><th>Verschil met v3 (${nl(AM.base)})</th><th class="num">95%</th><th>Toelaatbaar</th></tr></thead><tbody>${AM.cuda.map(c => `<tr><td class="num">${nl(c.w, 2)}</td><td>${dbar(c.d, .01, .005)} ${sg(c.d)}</td><td class="num muted">${ci(c.ci)}</td><td>${c.ok ? '✓' : '✗'}</td></tr>`).join('')}</tbody></table><p class="muted">Eis: v4-regels én minstens +0,005 (oranje streep). Zelfde toets als voor AutoML hierboven.</p></div></div>`;
}
function zeroView(k) {
  const z = Z[k]; if (!z) return '';
  return `<table><thead><tr><th>Arm (alleen U0, 5 × 3 vouwen)</th><th class="num">MRR@25</th><th class="num">verschil (95%)</th><th class="num">beter/slechter</th><th class="num">beste schijnarm</th><th class="num">leren-toetsen</th></tr></thead><tbody><tr><td>N = v3</td><td class="num">${nl(z.N)}</td><td></td><td></td><td></td><td></td></tr><tr><td>${esc(z.arm)}</td><td class="num">${nl(z.A)}</td><td class="num">${sg(z.d)}<br><span class="muted">${ci(z.ci)}</span></td><td class="num">${z.w}/${z.l}</td><td class="num">${sg(z.sham)}</td><td class="num">${nl(z.gap, 2)}%</td></tr></tbody></table>`;
}
const EXTRA = {v4: v4Table, safe: safeTable, riskon: riskonTable, h2o: automlView, tims: () => zeroView('tims'), nojev: () => zeroView('nojev'), nbr: () => zeroView('nbr'), cat27: () => zeroView('cat27')};
const LINK = {isdb: ['isdbmod.py', 'isdb_build.py', 'PREREG_DJ_SLAG_V3_20261213.md', 'v3i_report.json'], ums: ['umsmod.py', 'PREREG_DJ_SLAG_V2_20261213.md', 'rerank_v2_report.json'], ext: ['extmod.py', 'ext_report.json'], regels: ['jevmod.py', 'djparts.py'], som: ['jevmod.py'], snoei: ['jev_prune.py', 'prune_report.json'], lgbm: ['djfeat.py', 'rerank.py'], prior: ['djfeat.py'], slot: ['djfeat.py'], plus: ['stage_cell_dj.py'], leer: ['rerank.py', 'rerank_report.json'], toets: ['PREREG_DJ_SLAG_20261213.md', 'rerank_report.json'], enc: ['stage_cell_dj.py'], fam: ['stage_cell_dj.py'], lijst: ['stage_cell_dj.py'], parquet: ['stage_cell_dj.py'],
  v4: ['PREREG_DJ_SLAG_V4_20261214.md', 'iter12.log', 'iter12.json', 'iter12.py', 'feat4.py'], safe: ['PREREG_DJ_SLAG_SAFE_20261214.md', 'safe_oof_am1.json', 'safe_select.py', 'sha_voor_score.txt'],
  riskon: ['risk4_policy.py', 'risk4_results.json'], h2o: ['PREREG_DJ_SLAG_V4_AUTOML_20261214.md', 'v4automl_prep_report.json', 'automl_resume.py', 'automl_blend.py', 'automl_gpu.json', 'automl_cuda_rank.json', 'automl_rank.log'],
  cat27: ['PREREG_DJ_SLAG_CAT27_20261214.md', 'step_cat27_report.json'],
  tims: ['PREREG_DJ_SLAG_TIMS_20261214.md', 'step_tims_report.json'], nojev: ['PREREG_DJ_SLAG_NOJEV_20261214.md', 'step_nojev_report.json'], nbr: ['PREREG_DJ_SLAG_NBR_20261214.md', 'step_nbr_report.json']};
const OLD = {spectra: 'spectra', stages: 'stages', lijst: 'matrix', scores: 'e5', enc: 'bi', fam: 'jloss', lib: 'lib', query: 'query', lgbm: 'lgbm', slot: 'lock', final: 'final', csv: 'csv', parquet: 'parquet'};

function diagram() {
  const edges = E.map(([a, b, t]) => {
    const s = N[a], q = N[b], on = a === node || b === node, off = q.tag === 'vervallen', train = s.tag === 'leren'; let d, mx, my;
    if (t === 'overblijvers') { const x = s.x + s.w; d = `M${x} ${s.y + 25}H${x + 20}V${q.y + 38}H${x + 2}`; mx = x + 26; my = 470; }
    else if (a === 'ums' && b === 'lgbm') d = `M${s.x + s.w} ${s.y + 21}H735C762 ${s.y + 21} 752 ${q.y + 46} ${q.x} ${q.y + 46}`;
    else if (a === 'ext') d = `M${s.x + 70} ${s.y}V${q.y + q.h}`;
    else if (a === 'leer' && b === 'lgbm') { d = `M${s.x + 12} ${s.y}V${q.y + q.h}`; mx = s.x + 17; my = 400; }
    else if (a === 'leer' && b === 'h2o') { d = `M${s.x + 130} ${s.y}V${q.y + q.h}`; mx = s.x + 135; my = 450; }
    else if (a === 'h2o' && b === 'plus') { d = `M${s.x + s.w} ${s.y + 25}H950V78H${q.x + q.w + 2}`; mx = 955; my = 236; }
    else if (a === 'lgbm' && b === 'plus') { d = `M${s.x + 75} ${s.y}V${q.y + q.h}`; mx = s.x + 80; my = 126; }
    else if (b === 'stages' || (a === 'final' && b === 'csv')) { const x = Math.max(s.x, q.x) + 55; d = `M${x} ${s.y + s.h}V${q.y}`; }
    else { const x1 = s.x + s.w, y1 = s.y + s.h / 2, x2 = q.x, y2 = q.y + q.h / 2 + (a === 'spectra' ? -12 : a === 'lijst' && ['enc', 'fam', 'regels'].includes(b) ? 8 : 0), m = a === 'spectra' ? 330 : (x1 + x2) / 2; d = a === 'spectra' ? `M${x1} ${y1}C${x1 + 60} ${y1} ${m - 130} ${y2} ${x2} ${y2}` : `M${x1} ${y1}C${m} ${y1} ${m} ${y2} ${x2} ${y2}`; }
    const plan = a === 'h2o' || b === 'h2o';
    return `<path class="edge${on ? ' on' : ''}${off ? ' off' : ''}${train ? ' train' : ''}${plan ? ' plan' : ''}" d="${d}" marker-end="url(#dja)"/>${t && mx ? `<text class="el" x="${mx}" y="${my}">${esc(t)}</text>` : ''}`;
  }).join('');
  const V = VAR[ver], boxes = Object.values(N).map(n => { const t = TAG[n.tag], w = t.length * 5.6 + 12, sub = V.sub[n.id] || n.sub;
    const cls = (node === n.id ? ' sel' : '') + (V.doel.includes(n.id) && node !== n.id ? ' doel' : '') + (OF[n.id] && n.y > 650 && OF[n.id] !== ver ? ' dim' : '');
    return `<g class="node ${n.tag}${cls}" data-node="${n.id}" tabindex="0" role="button" aria-label="${esc(n.label)}, ${t}: ${esc(sub)}"><rect class="box" x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" rx="8"/><text class="t" x="${n.x + 9}" y="${n.y + 21}">${esc(n.label)}</text><text class="s" x="${n.x + 9}" y="${n.y + 37}">${esc(sub)}</text><rect class="tag" x="${n.x + n.w - w - 5}" y="${n.y - 8}" width="${w}" height="15" rx="7.5"/><text class="tt" x="${n.x + n.w - w / 2 - 5}" y="${n.y + 3}">${t}</text></g>`; }).join('');
  return `<svg viewBox="0 0 1270 768" role="group" aria-label="Architectuur van dj_slag, variant ${esc(V.lab)}"><defs><marker id="dja" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" fill="#7f9da4"/></marker></defs><rect class="lane" x="0" y="505" width="1270" height="130" rx="10"/><text class="lt" x="12" y="628">Vooraf op node2 — in het Kaggle-notebook wordt niet getraind</text><rect class="lane v" x="0" y="650" width="1270" height="112" rx="10"/><text class="lt" x="12" y="672">14-12: varianten en toetsen op v3 — buiten de vouw op U0 en R3DEV, set V niet geopend. Klik voor de uitslag.</text>${edges}${boxes}</svg>`;
}
const inout = (k, at, to) => E.filter(e => e[at] === k).map(e => `<button type="button" class="chip" data-node="${e[to]}">${esc(N[e[to]].label)}</button>`).join(' ') || '<span class="muted">geen</span>';
const chip = k => `<button type="button" class="chip" data-node="${k}">${esc(N[k].label)}</button>`;
const panel = () => { const n = N[node], i = INFO[node] || ['', ''], f = LINK[node] || [], lane = n.y > 650, nu = lane || node === 'h2o', rel = PRS.filter(p => p.nodes.includes(node));
  const io = lane ? `<p>Werkt in op: ${(ON[node] || []).map(chip).join(' ')}</p>` : `<p>Invoer: ${inout(node, 1, 0)}<br>Uitvoer: ${inout(node, 0, 1)}${ON[node] ? `<br>Werkt in op: ${ON[node].map(chip).join(' ')}` : ''}</p>`;
  return `<h3>${esc(n.label)}</h3> <span class="pill ${n.tag}">${TAG[n.tag]}</span><p>${esc(i[0])}</p><p><b>${nu ? 'Uitslag' : 'Tegenover V39dj'}:</b> ${esc(i[1])}</p>${EXTRA[node] ? EXTRA[node]() : ''}${io}${f.length ? `<p>Bestanden: ${f.map(x => `<a href="${FILES + x}" target="_blank" rel="noopener">${esc(x)}</a>`).join(' · ')}</p>` : ''}${rel.length ? `<p>PR’s: ${rel.map(p => `<a href="${p.url}" target="_blank" rel="noopener">#${p.n}</a> <span class="muted">(${esc(p.st)})</span> ${esc(p.txt)}`).join('<br>')}</p>` : ''}${OLD[node] ? `<p><a href="#v39dj=alle&amp;knoop=${OLD[node]}">Zelfde onderdeel in V39dj, met waarden per molecuul</a></p>` : ''}`; };
function variantsTable() {
  const lb = LB.v3 == null ? `${esc(LB.stand || 'volgt')}, score ±12:00Z; venster ${nl(LB.venster ? LB.venster[0] : .365, 3)}–${nl(LB.venster ? LB.venster[1] : .396, 3)}, verwacht ${nl(LB.verwacht || .381, 3)}` : `<b>${nl(LB.v3, 3)}</b>`;
  const best4 = V4 ? V4.steps.reduce((a, s) => s.d > a.d ? s : a) : null, bestR = RK ? RK.arms.reduce((a, s) => s.d > a.d ? s : a) : null, k = SF ? SF.keuze : null;
  const rows = [['v3', 'basis: ISDB-cosinus als kenmerk; LightGBM leert de afwijking van −β·ln(E5-rang)', k ? `${nl(k.mrr)} (E5 ${nl(SF.e5)}; ${sg(k.alle)})` : '–', B3 ? `${nl(B3.mrr_dj_slag)} (E5 ${nl(B3.mrr_e5_only)})` : '0,5494', `notebook e089bde0 · ingediend ${esc(LB.ingediend || '08:51Z')}, ref ${esc(LB.ref || '59857408')}`, `leaderboard ${lb}`],
    ['v4', '12 extra kenmerken en instellingen, één voor één', best4 ? `beste ${esc(best4.arm)} ${sg(best4.d)}; geen haalt +0,0015${A5 ? '; AutoML met ~5000 kenmerken loopt' : ''}` : '–', 'niet geopend', A5 ? `geen inzendnotebook; AutoML-kernel ${esc(A5.kernel)} (privé, onderzoek)` : 'geen notebook', A5 ? `iteraties: v4 = v3; AutoML klaar ${esc(A5.klaar)}` : 'gestopt: v4 = v3'],
    ['safe', 'E5-anker λ en een poort per molecuul', k ? `keuze λ ${nl(k.lambda, 1)}, poort ${esc(k.poort)} = v3; R3DEV zonder ISDB ${sg(k.R3DEV_zonder_isdb)}` : '–', 'niet geopend', 'geen notebook', 'gestopt: SAFE = v3'],
    ['riskon', 'risk4-regel na LightGBM; H2O AutoML naast LightGBM', bestR ? `regel: beste ${esc(bestR.arm)} ${sg(bestR.d)} [${ci(bestR.ci)}]; AutoML: ${AMB ? `beste w ${nl(AMB.w, 2)} ${sg(AMB.d)} [${ci(AMB.ci)}]` : 'loopt'}` : '–', 'niet geopend', 'proefrun op node2 (andere sessie); geen claim of inzending op de bus', AMB ? 'regels en AutoML niet aangenomen (eisen +0,0015 en +0,005)' : 'regels afgewezen; AutoML loopt'],
    ['', 'E5-lijn: geen herranker', SF ? nl(SF.e5) : '–', B3 ? nl(B3.mrr_e5_only) : '0,5371', 'V39cb 0,385 · V39cu 0,383 (leaderboard)', 'bestaande voorzichtige finale']];
  return `<div class="scroll"><table class="wide vt"><thead><tr><th>Variant</th><th>Wat anders dan v3</th><th>Leerset buiten de vouw (U0 + R3DEV, n = 1.873)</th><th>Set V (n = 819)</th><th>Notebook en Kaggle</th><th>Stand</th></tr></thead><tbody>${rows.map(r => `<tr${r[0] === ver ? ' class="djpick"' : ''}><td>${r[0] ? `<button type="button" class="chip" data-ver="${r[0]}">${VAR[r[0]].lab}</button>` : '<b>E5</b>'}</td><td>${esc(r[1])}</td><td>${r[2]}</td><td>${r[3]}</td><td>${r[4]}</td><td>${r[5]}</td></tr>`).join('')}</tbody></table></div>`;
}
function prView() {
  const sync = SY ? `<p class="verdict"><b>Dashboard in main:</b> laatst bijgewerkt met ${esc(SY.laatste)}. Nog niet in main: ${SY.ontbreekt.map(esc).join('; ')}. Branch <a href="${SY.branch_url}" target="_blank" rel="noopener">${esc(SY.branch)}</a>.</p>` : '';
  return `${sync}<div class="scroll"><table class="wide"><thead><tr><th>PR</th><th>Stand</th><th>Wat</th><th>Onderdelen in de architectuur</th></tr></thead><tbody>${PRS.map(p => `<tr><td><a href="${p.url}" target="_blank" rel="noopener">#${p.n}</a></td><td>${esc(p.st)}</td><td>${esc(p.txt)}</td><td>${p.nodes.filter(k => N[k]).map(chip).join(' ')}</td></tr>`).join('')}</tbody></table></div>`;
}
const PAR = [['Lijstlengte', '100', '250', 'gewijzigd'], ['JEV-bereik', 'top 25', 'alle 250', 'gewijzigd'], ['Startpunt', 'geen', beta ? `−${nl(beta, 1)} · ln(E5-rang)` : '−β · ln(E5-rang)', 'nieuw'], ['Losse JEV-regels', '0', kept ? int(kept) : 'na snoeien', 'nieuw'], ['JEV-samenvattingen', '0', '6', 'nieuw'],
  ['Schild', '0,80', '0,70', 'gewijzigd'], ['Richting van kenmerken', 'vrij', 'meer bewijs verlaagt nooit', 'nieuw'], ['Bladeren per boom', '15', leaves || '7 of 15', leaves === 15 ? 'gelijk' : 'gewijzigd'], ['Bibliotheekkenmerken', '7', '0', 'vervallen'], ['Spectrumkenmerken', '11', '0', 'vervallen'], ['Plaats 1 van E5', 'vast', 'vast', 'gelijk']];
function pruneView() {
  if (!rounds.length) return '<p>De snoeirondes lopen nog.</p>';
  const mx = Math.log10(rounds[0].rules_in);
  return `<p>Elke ronde houdt een ander vijfde deel van de moleculen achter. De MRR geldt voor onze eigen lijsten van set S en ligt hoger dan op echte notebooklijsten.</p><div class="scroll"><table><thead><tr><th class="num">Ronde</th><th class="num">Regels erin</th><th class="num">Blijven</th><th>Blijven (log-schaal)</th><th class="num">E5-plek, achtergehouden</th><th class="num">Met regels</th></tr></thead><tbody>${rounds.map(r => `<tr><td class="num">${r.round}</td><td class="num">${int(r.rules_in)}</td><td class="num">${int(r.rules_stay)}</td><td><i class="bar" style="width:${(100 * Math.log10(Math.max(r.rules_stay, 1)) / mx).toFixed(1)}%"></i></td><td class="num">${nl(r.base_heldout)}</td><td class="num">${nl(r.mrr_heldout)}</td></tr>`).join('')}</tbody></table></div>`;
}
function testView() {
  if (!R) return '<p>De herranker wordt nog geleerd. De eisen liggen vast in <a href="' + FILES + 'PREREG_DJ_SLAG_20261213.md" target="_blank" rel="noopener">de vastlegging</a>.</p>';
  const row = (k, n) => { const q = R.sets[k]; return `<tr><td>${n}</td><td class="num">${q.n}</td><td class="num">${nl(q.e5)}</td><td class="num">${nl(q.v39dj)}</td><td class="num"><b>${nl(q.dj_slag)}</b></td><td class="num">${sg(q.vs_e5.delta)}<br><span class="muted">${sg(q.vs_e5.ci95[0], 3)} tot ${sg(q.vs_e5.ci95[1], 3)}</span></td><td class="num">${sg(q.vs_v39dj.delta)}<br><span class="muted">${sg(q.vs_v39dj.ci95[0], 3)} tot ${sg(q.vs_v39dj.ci95[1], 3)}</span></td></tr>`; };
  const cls = Object.entries(R.sets.R3DEV.per_class).map(([c, q]) => `<tr><td>${esc(c)}</td><td class="num">${q.n}</td><td class="num">${nl(q.e5)}</td><td class="num">${nl(q.v39dj)}</td><td class="num">${nl(q.dj_slag)}</td></tr>`).join(''), top = (R.importance || []).slice(0, 12), m = top.length ? top[0][1] : 1;
  return `<p class="verdict"><b>${R.passed ? 'Toets gehaald.' : 'Toets niet gehaald: V39dj blijft de inzending.'}</b></p><ul>${Object.entries(R.test).map(([k, v]) => `<li>${v ? '✓' : '✗'} ${esc(k.replace(/^\d /, ''))}</li>`).join('')}</ul>
  <div class="scroll"><table><thead><tr><th>Set</th><th class="num">n</th><th class="num">E5</th><th class="num">V39dj</th><th class="num">dj_slag</th><th class="num">tegen E5 (95%)</th><th class="num">tegen V39dj (95%)</th></tr></thead><tbody>${row('V', 'Set V')}${row('R3DEV', 'R3DEV')}</tbody></table></div>
  <div class="two"><div><h4>R3DEV per klasse</h4><table><thead><tr><th>Klasse</th><th class="num">n</th><th class="num">E5</th><th class="num">V39dj</th><th class="num">dj_slag</th></tr></thead><tbody>${cls}</tbody></table></div><div><h4>Waar het model op let</h4><table>${top.map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td class="w"><i class="bar" style="width:${(100 * v / m).toFixed(1)}%"></i></td><td class="num">${nl(100 * v, 1)}%</td></tr>`).join('')}</table></div></div>`;
}
function v2View() {
  if (!R2) return '';
  const row = (k, n) => { const q = R2.sets[k], c = x => `${sg(x.delta)}<br><span class="muted">${sg(x.ci95[0], 3)} tot ${sg(x.ci95[1], 3)}</span>`; return `<tr><td>${n}</td><td class="num">${q.n}</td><td class="num">${nl(q.e5)}</td><td class="num">${nl(q.v1)}</td><td class="num"><b>${nl(q.v2)}</b></td><td class="num">${c(q.vs_e5)}</td><td class="num">${c(q.vs_v1)}</td></tr>`; };
  return `<h3>Versie 2: met UltraMS en open spectra</h3><p class="verdict"><b>Vervallen: het notebook stopt in de laatste cel.</b></p><p>De lijsten zelf waren goed; v3 bevat de herstelde versie. Het verschil met v1 is op geen van beide sets statistisch zeker. Het UltraMS-hoofd zag geen antwoorden van set V en ${R2.sets.R3DEV.seen_by_head} van R3DEV; zonder die moleculen is de winst op R3DEV ${sg(R2.sets.R3DEV.clean_vs_v1.delta)}.</p><div class="scroll"><table><thead><tr><th>Set</th><th class="num">n</th><th class="num">E5</th><th class="num">v1</th><th class="num">v2</th><th class="num">v2 tegen E5 (95%)</th><th class="num">v2 tegen v1 (95%)</th></tr></thead><tbody>${row('V', 'Set V')}${row('R3DEV', 'R3DEV')}</tbody></table></div>`;
}
function v3View() {
  if (!R3) return '';
  const v = R3.V, ci = x => `${sg(x.delta)}<br><span class="muted">${sg(x.ci95[0], 3)} tot ${sg(x.ci95[1], 3)}</span>`, row = (n, x) => `<tr><td>${n}</td><td class="num">${x.n || v.n}</td><td class="num">${ci(x)}</td><td class="num">${x.wins}</td><td class="num">${x.losses}</td></tr>`;
  const o = OP && OP.nested, bench = B3 ? `<p>Benchmark van het echte notebook: ${nl(B3.mrr_e5_only)} → <b>${nl(B3.mrr_dj_slag)}</b>, gelijk aan de simulatie. Alle 9 delen liepen foutloos.</p>` : '';
  return `<h3>Versie 3: met ISDB (eerste keus voor 14-12)</h3><p class="verdict"><b>${R3.passed ? 'Toets gehaald.' : 'Toets niet gehaald.'}</b> Set V: E5 ${nl(v.e5)}, v2 ${nl(v.v2)}, v3 ${nl(v.v3)}.</p>${bench}<p>v3 leert op U0 en R3DEV samen (1.873 moleculen). Alleen set V is nog toets, en die is één keer gelezen. Het diagram toont de leerstap van v1.</p><p>v3 wint alleen als het juiste antwoord in ISDB staat. Dat is op set V bij ${v.answer_in_isdb.n} van de ${v.n} moleculen zo. Voor de verborgen test is dat aandeel onbekend; het omslagpunt ligt rond 31%.</p>
  <div class="scroll"><table><thead><tr><th>Vergelijking op set V</th><th class="num">n</th><th class="num">verschil (95%)</th><th class="num">beter</th><th class="num">slechter</th></tr></thead><tbody>${row('v3 tegen E5', v.vs_e5)}${row('v3 tegen v2', v.vs_v2)}${row('v3 tegen v2, antwoord in ISDB', v.answer_in_isdb)}${row('v3 tegen v2, antwoord niet in ISDB', v.answer_not_in_isdb)}</tbody></table></div>
  ${o ? `<p>Optuna is niet gebruikt. De geneste toets gaf ${nl(o.optuna)} tegen ${nl(o.v2_setting)} voor de vaste instelling, maar het verschil tussen leren en toetsen was ${nl(100 * OP.gap[0], 2)} punt tegen ${nl(100 * OP.gap[1], 2)}. Dat is meer dan de vooraf gestelde marge van 1 punt.</p>` : ''}`;
}
function casesView() {
  const c = D.cases || [], q = x => `<td class="num${x <= 25 ? ' good' : ''}">${int(x)}</td>`;
  return `<p>Plaats van het juiste antwoord als dat signaal alleen zou beslissen, over de hele kandidatenpool. Groen: binnen de top 25. De cases zijn gekozen omdat het notebook er faalt; dat vleit FPNet v9, want v7 zat in de keten die faalde. De voorgestelde regels zijn nog niet gemeten.</p><div class="scroll"><table class="wide"><thead><tr><th>Case</th><th class="num">E5</th><th class="num">CAS9 bi</th><th class="num">CAS9 jepa</th><th class="num">FPNet v7</th><th class="num">FPNet v9</th><th class="num">JEV 100.001</th><th class="num">JEV 21.423</th><th>Bewijs in het spectrum</th><th>Voorstel</th></tr></thead><tbody>${c.map(r => `<tr><td><a href="#notebook=V39cp&amp;case=${r.case}&amp;stap=9">${r.case}</a></td>${r.in_pool ? q(r.e5) : '<td class="num">niet in pool</td>'}${[r.bi, r.jepa, r.v7, r.v9, r.alle, r.pos].map(q).join('')}<td>${esc(r.bewijs)}</td><td>${esc(r.regel)}</td></tr>`).join('')}</tbody></table></div>`;
}
function render() {
  const s = new URLSearchParams(); s.set('djslag', 'ontwerp'); s.set('versie', ver); s.set('knoop', node); try { window.history.replaceState(null, '', '#' + s); } catch (e) { /* file:// */ }
  const box = $('djslag'), f = document.activeElement && document.activeElement.closest('#djslag .node');
  box.innerHTML = `<h2>dj_slag: architectuur v3 · v4 · SAFE · RiskOn</h2><p class="intro">Opvolger van V39dj. Elk onderdeel heeft een label: <span class="pill nieuw">nieuw</span> <span class="pill gewijzigd">gewijzigd</span> <span class="pill gelijk">gelijk</span> <span class="pill vervallen">vervallen</span> <span class="pill loopt">loopt</span> <span class="pill afgewezen">niet aangenomen</span> <span class="pill gestopt">gestopt</span> <span class="pill nul">nul-uitslag</span>. Kies een variant; de onderdelen die hij raakt krijgen een oranje stippelrand. Klik een onderdeel voor uitleg, bestanden en PR’s. Intern.</p>
  <div class="vsw" role="group" aria-label="Variant">${Object.entries(VAR).map(([k, v]) => `<button type="button" data-ver="${k}" aria-pressed="${k === ver}"><b>${v.lab}</b><small>${esc(v.st)}</small></button>`).join('')}</div><p class="vnote">${esc(VAR[ver].note)}</p>
  <div class="diagram">${diagram()}</div><div class="panel">${panel()}</div>
  <h3>Varianten van 14-12</h3>${variantsTable()}
  <h3>Wat er verandert</h3><div class="scroll"><table><thead><tr><th>Parameter</th><th>V39dj</th><th>dj_slag</th><th>Label</th></tr></thead><tbody>${PAR.map(p => `<tr><td>${esc(p[0])}</td><td>${esc(p[1])}</td><td><b>${esc(p[2])}</b></td><td><span class="pill ${p[3]}">${p[3]}</span></td></tr>`).join('')}</tbody></table></div>
  <h3>Tien snoeirondes</h3>${pruneView()}<h3>Simulatie en toets van versie 1</h3>${testView()}${v2View()}${v3View()}<h3>Tien moeilijke cases</h3>${casesView()}<h3>PR’s en wat nog niet in main staat</h3>${prView()}`;
  if (f) box.querySelector(`.node[data-node="${f.dataset.node}"]`)?.focus({preventScroll: true});
}
function activate() { active = true; $('h15').hidden = true; $('c455').hidden = true; $('v39dj').hidden = true; $('djslag').hidden = false; document.querySelectorAll('[data-view]').forEach(b => b.setAttribute(b.getAttribute('role') === 'tab' ? 'aria-selected' : 'aria-pressed', 'false')); document.querySelector('[data-djslag]').setAttribute('aria-pressed', 'true'); render(); }
function deactivate() { if (!active) return; active = false; $('djslag').hidden = true; if ($('v39dj').hidden) $('h15').hidden = false; document.querySelector('[data-djslag]').setAttribute('aria-pressed', 'false'); }
function fromHash() { const h = new URLSearchParams(location.hash.slice(1)); if (!h.has('djslag')) return false; if (VAR[h.get('versie')]) ver = h.get('versie'); if (N[h.get('knoop')]) node = h.get('knoop'); return true; }
const box = $('djslag'), button = document.querySelector('[data-djslag]'); if (!box || !button) return;
button.addEventListener('click', () => active || activate());
document.addEventListener('click', e => { if (e.target.closest('[data-view],[data-go],[data-v39]')) deactivate(); }, true);
const choose = e => { const v = e.target.closest('[data-ver]'); if (v && VAR[v.dataset.ver]) { ver = v.dataset.ver; node = VAR[ver].node; render(); return true; }
  const n = e.target.closest('[data-node]'); if (n && N[n.dataset.node]) { node = n.dataset.node; if (OF[node]) ver = OF[node]; render(); return true; } };
box.addEventListener('click', choose); box.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.closest('.node')) { e.preventDefault(); choose(e); } });
addEventListener('hashchange', () => setTimeout(() => { if (fromHash()) activate(); else deactivate(); }, 5));
if (fromHash()) { activate(); let t = 0; const w = setInterval(() => { if (window.H15 || ++t > 200) { clearInterval(w); setTimeout(() => { fromHash(); activate(); }, 80); } }, 100); }
})();
