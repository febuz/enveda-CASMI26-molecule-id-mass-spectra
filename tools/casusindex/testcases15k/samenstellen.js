// Composer in 00_index.html: switch blocks and weights of the model on and off and see the MRR@25 at once, recomputed from the saved scores (rekenkern.js).
// Measured = recomputed from scores the networks and rankers really gave. Estimated = a network that was never trained, or a combination whose later blocks saw another network.
(() => {
const $ = id => document.getElementById(id), DIR = 'testcases15k/data/', K = window.KERN, SETS = ['U', 'R'], LIMIT = 32400, OPEN = {};
// Facts per trained fingerprint network: validation and training from the training receipts on node2; tf = transformer, mlp = dense network
const NET = {
  v7: {t: 'v7 (nu in gebruik)', a: 'transformer, 6 lagen, breedte 256, 12 epochs + MLP 3 × 3072', tf: .6476, ep: 12},
  v8: {t: 'v8', a: 'zelfde transformer, 24 epochs + dezelfde MLP als v7', tf: .6677, ep: 24, lb: 'v7 → v8: 0,377 → 0,370'},
  v7v8: {t: 'v7 en v8 samen', a: 'gemiddelde van beide netwerken', tf: null},
  v6: {t: 'v6', a: 'zelfde vorm, transformer 6 epochs, MLP 8 epochs', tf: .6340, ep: 6, lb: 'v6 → v7: 0,377 → 0,381'},
  lw: {t: 'v7, bijgetraind op isomeren', a: 'v7 met een extra trainingsronde op paren met dezelfde formule', tf: null, lb: 'v7 → deze: 0,381 → 0,372'},
  nas: {t: 'uit de architectuurzoektocht', a: 'transformer, 4 lagen, 16 frequenties + MLP 2 × 2048, getraind op een T4', tf: null, zagR: 1},      // its list of excluded molecules is empty; v6, v7, v8 and lw kept all 271 molecules of R3DEV out
  v7_tf: {t: 'v7, alleen de transformer', a: 'zonder de MLP', tf: .6476},
  v7_mlp: {t: 'v7, alleen de MLP', a: 'zonder de transformer', tf: null},
  v7_geen_csi: {t: 'v7 zonder CSI-correctie', a: 'zonder de log-odds uit CSI:FingerID', tf: .6476, lb: 'CSI erbij: 0,371 → 0,377'},
  uit: {t: 'geen netwerk', a: 'de rankers krijgen geen fingerprint', tf: null}};
const RK = [['Ranker P', 'hoofdranker: zoek- en fingerprintkenmerken'], ['Ranker B', 'zelfde kenmerken, adducten gelijk gewogen'], ['Ranker S', 'vooral spectrumkenmerken'], ['Ranker R4b', 'extra-trees, adducten gelijk gewogen'], ['Ranker R4s', 'extra-trees, vooral spectrumkenmerken']];
const EVT = {ev_c104_lib_t2_guard: 'spectrumbibliotheek met T2-controle', ev_peel_xlib_consensus: 'overeenstemming tussen bibliotheken', ev_bruker_timstof_cal: 'timsTOF-kalibratie', ev_bit_loglik: 'kans per fingerprintbit', ev_neighbor_net: 'netwerk van verwante spectra',
  ev_formula_docs: 'vermeldingen per formule', ev_aprior_adduct: 'voorkeur per adduct', ev_vt0_parent: 'VT0-moederstof', ev_stability_peel: 'stabiliteit (M7)', ev_bio5_feedback: 'biotransformaties (BIO5)'};
// seconds of one Kaggle commit with 400 molecules (logs V39cp v2 and V39ca v1); JEV measured on node2 per case
const SEC = {e5: 9133, stage7: 2568, zoo: 755, l2: 2999, jev: 248}, LBTXT = {l2: 'met 0,379, zonder 0,386', bio5: 'erbij: +0,004', rk: 'vijf rankers i.p.v. één: 0,354 → 0,359', zoo: 'uit 0,384; rang 1 vast 0,381; ook rang 1 vrij 0,364 (met Z3)', mix: 'V39cv, nog niet ingediend', jev: 'nog niet ingediend', last: 'V39co 0,384 (met); zonder nog niet ingediend'};
let H, V, S = {}, cfg = null, ref = 'V39cu', from = 'V39cv', job = 0, made = 0, memo = new Map(), open = false, own = {layers: 6, d: 256, nf: 32, ep: 24}, ready = null;

const got = {};
window.BLOKKEN = (n, b64) => { got[n] = H.unpack(b64); };
const script = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error(src + ' ontbreekt')); document.head.append(s); });
async function file(n) { if (!got[n]) { await script(`${DIR}blokken_${n}.js`); } return got[n]; }
async function load() {
  for (const s of SETS) { S[s] = K.decode(await file(s)); S[s].naam = {Z3: 'Z3', Z4: S[s].z4}; }
  const np = S.U.cases.filter(c => c.np).length; S.np = np;
}
async function net(v) { for (const s of SETS) if (!S[s].z[v]) K.addVariant(S[s], v, await file(`${s}_${v}`)); }

const clone = c => ({...c, w: c.w.slice(), ev: {...c.ev}}), key = c => JSON.stringify([c.fp, c.w, c.pop, c.l2, c.zoomix, c.e5w, c.ev, c.gate, c.tail, c.zoo, c.zoo !== 'uit' || c.zoomix ? c.zm : '', c.jev, c.jevset]);
const rrOf = r => Float64Array.from(r, x => x ? 1 / x : 0), avg = a => { let s = 0; for (const x of a) s += x; return a.length ? s / a.length : 0; };
function calc(c, s) {      // ranks of the truth, remembered per composition
  const k = s + key(c); let r = memo.get(k);
  if (!r) { r = K.evaluate(S[s], c); if (memo.size > 400) memo.clear(); memo.set(k, r); }
  return r;
}
// paired difference with a 95% interval; R3DEV has several views per molecule, so whole molecules are drawn
const GROUPS = {};
function groups(s) {
  if (!GROUPS[s]) { const m = new Map(); S[s].cases.forEach((c, i) => { (m.get(c.metric) || m.set(c.metric, []).get(c.metric)).push(i); }); GROUPS[s] = [...m.values()]; }
  return GROUPS[s];
}
function diff(a, b, s) {
  const d = rrOf(b).map((x, i) => x - (a[i] ? 1 / a[i] : 0)), g = groups(s), G = g.length, t = g.map(v => v.reduce((x, i) => x + d[i], 0)), n = g.map(v => v.length), N = 1000, out = new Float64Array(N);
  let z = 20261212; const rnd = () => { z |= 0; z = z + 0x6D2B79F5 | 0; let q = Math.imul(z ^ z >>> 15, 1 | z); q = q + Math.imul(q ^ q >>> 7, 61 | q) ^ q; return ((q ^ q >>> 14) >>> 0) / 4294967296; };
  for (let b = 0; b < N; b++) { let x = 0, m = 0; for (let i = 0; i < G; i++) { const j = rnd() * G | 0; x += t[j]; m += n[j]; } out[b] = x / m; }
  out.sort(); return {d: avg(d), c: [out[25], out[974]]};
}

// ---- composition ----
const evOn = c => Object.values(c.ev).some(x => x);
const later = c => evOn(c) || c.zoo !== 'uit' || !!c.zoomix;      // blocks that were computed with network v7
const exact = c => c.fp === 'v7' || !later(c);
function title(c) {
  const p = K.PRESET[from](), t = [];
  if (c.fp !== p.fp) t.push('netwerk ' + NET[c.fp].t); if (String(c.w) !== String(p.w) || c.pop !== p.pop) t.push('andere rankergewichten'); if (c.l2 !== p.l2) t.push('L2 ' + V.dec(c.l2, 2));
  if (evOn(c) !== evOn(p)) t.push(evOn(c) ? 'met bewijskanalen' : 'zonder bewijskanalen'); else if (key({...p, ev: c.ev, gate: c.gate, e5w: c.e5w, tail: c.tail}) !== key(p)) t.push('andere laatste stap');
  const zm = c.zoo !== 'uit' || c.zoomix ? S.U.naam[c.zm] : ''; if (c.zoo !== p.zoo || (c.zoo !== 'uit' && c.zm !== p.zm)) t.push(c.zoo === 'uit' ? 'zonder zoo' : `${zm} met rang 1 ${c.zoo}`); if (c.zoomix !== p.zoomix) t.push(`${zm} meegewogen ${V.dec(c.zoomix, 2)}`); if (c.jev !== p.jev) t.push('JEV ' + V.dec(c.jev, 2));
  return from + (t.length ? ' met ' + t.join(', ') : '');
}
function seconds(c) {
  const b = [['Kandidaten, netwerk en rankers', SEC.e5]];
  if (c.l2) b.push(['L2-transformer', SEC.l2]); if (evOn(c)) b.push(['Bewijskanalen', SEC.stage7]); if (c.zoo !== 'uit' || c.zoomix) b.push(['Zoo-ranker', SEC.zoo]); if (c.jev) b.push(['JEV-ranker', SEC.jev]);
  return b;
}
const hm = s => { const m = Math.round(s / 60); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} u ${String(m % 60).padStart(2, '0')} min`; };

// Blocks: [id, name, explanation, control, the other setting to compare with, what that other setting is, seconds, leaderboard]
const opt = (v, l) => l.map(([k, t]) => `<option value="${k}"${k === v ? ' selected' : ''}>${t}</option>`).join('');
const slide = (k, v, max, step, l) => `<label class="schuif"><input type="range" min="0" max="${max}" step="${step}" value="${v}" data-k="${k}" aria-label="${H.esc(l)}"><output>${V.dec(v, 2)}</output></label>`;
function blocks() {
  const c = cfg, set = (f, o) => { const x = clone(c); f(x); return {c: x, ...o}; }, b = K.base(), zero = Object.fromEntries(Object.keys(c.ev).map(k => [k, 0]));
  const L = [{id: 'fp', t: 'Neuraal netwerk', u: NET[c.fp].a, ctl: `<select data-k="fp" aria-label="Neuraal netwerk">${opt(c.fp, S.U.varianten.map(v => [v, NET[v].t]))}</select>`, on: c.fp !== 'uit', alt: !S.U.varianten.includes('uit') ? null : c.fp !== 'uit' ? set(x => { x.fp = 'uit'; }) : set(x => { x.fp = 'v7'; }), sec: 'deel van de rankers', lb: NET[c.fp].lb || ''}];
  RK.forEach(([t, u], i) => L.push({id: 'w' + i, sub: 1, t, u, ctl: slide('w.' + i, c.w[i], .6, .05, 'Gewicht ' + t), on: c.w[i] > 0, alt: set(x => { x.w[i] = c.w[i] ? 0 : K.W5[i]; }), sec: i ? '' : hm(SEC.e5), lb: i ? '' : LBTXT.rk}));
  L.push({id: 'pop', sub: 1, t: 'Bekendheid', u: 'hoe vaak de stof in PubChem voorkomt', ctl: slide('pop', c.pop, .6, .05, 'Gewicht bekendheid'), on: c.pop > 0, alt: set(x => { x.pop = c.pop ? 0 : b.pop; }), sec: '', lb: ''});
  L.push({id: 'l2', t: 'L2-transformer', u: 'tweede netwerk: vergelijkt spectrum en structuur direct', ctl: slide('l2', c.l2, .7, .05, 'Aandeel L2'), on: c.l2 > 0, alt: set(x => { x.l2 = c.l2 ? 0 : .3; }), def: 'op 0,30', sec: hm(SEC.l2), lb: LBTXT.l2});
  const ev = evOn(c);
  L.push({id: 'ev', t: 'Bewijskanalen en wissel op rang 1', u: 'tien kanalen; een kandidaat met veel beter bewijs gaat naar rang 1', ctl: `<select data-k="ev" aria-label="Bewijskanalen">${opt(ev ? key({...b, ...{fp: 'v7'}, ev: c.ev, gate: c.gate, e5w: c.e5w}) === key(b) ? 'aan' : 'eigen' : 'uit', [['aan', 'zoals in V39co'], ['uit', 'uit (V39cu)'], ...(ev && key({...b, ev: c.ev, gate: c.gate, e5w: c.e5w}) !== key(b) ? [['eigen', 'eigen gewichten']] : [])])}</select> <button type="button" class="lnk small" data-evopen>${open ? 'verberg' : 'toon'} kanalen</button>`,
    on: ev, alt: ev ? set(x => { x.ev = zero; x.e5w = 1; x.gate = 999; }) : set(x => { x.ev = {...b.ev}; x.e5w = b.e5w; x.gate = b.gate; }), sec: hm(SEC.stage7), lb: LBTXT.last, onlyU: 1});
  if (open) {
    L.push({id: 'gate', sub: 1, t: 'Drempel voor de wissel', u: 'hoeveel sterker het bewijs moet zijn; 5 = nooit wisselen', ctl: slide('gate', Math.min(5, c.gate), 5, .25, 'Drempel voor de wissel'), on: c.gate < 5, alt: set(x => { x.gate = c.gate < 5 ? 999 : b.gate; }), sec: '', lb: '', onlyU: 1});
    for (const k of Object.keys(K.EVW)) L.push({id: k, sub: 1, t: EVT[k], u: k, ctl: slide('ev.' + k, c.ev[k], .3, .01, EVT[k]), on: c.ev[k] > 0, alt: set(x => { x.ev[k] = c.ev[k] ? 0 : K.EVW[k]; if (!ev) { x.e5w = b.e5w; } }), sec: '', lb: k === 'ev_bio5_feedback' ? LBTXT.bio5 : '', onlyU: 1});
  }
  L.push({id: 'zoo', t: 'Zoo-ranker', u: 'XGBoost met 524 kenmerken, drie seeds, over alle kandidaten', ctl: `<select data-k="zoo" aria-label="Zoo-ranker">${opt(c.zoo, [['uit', 'uit'], ['vast', 'rang 1 vast (V39cp)'], ['vrij', 'ook rang 1 vrij (V39cq)']])}</select>`, on: c.zoo !== 'uit', alt: set(x => { x.zoo = c.zoo !== 'uit' ? 'uit' : 'vrij'; }), def: 'met rang 1 vrij', sec: hm(SEC.zoo), lb: LBTXT.zoo});
  L.push({id: 'zm', sub: 1, t: 'Model van de zoo-ranker', u: c.zm === 'Z4' ? 'ook getraind op testset U; elke case is gescoord door een model dat hem niet zag' : 'alleen getraind op R3DEV; elke meting daarvan is gescoord door een model dat haar niet zag', ctl: `<select data-k="zm" aria-label="Model van de zoo-ranker">${opt(c.zm, [['Z3', 'Z3 (V39cp, V39cq)'], ['Z4', S.U.naam.Z4 + ' (nieuw)']])}</select>`, on: c.zm === 'Z4', alt: set(x => { x.zm = c.zm === 'Z4' ? 'Z3' : 'Z4'; }), vs: 1, sec: '', lb: ''});
  L.push({id: 'zoomix', sub: 1, t: 'Zoo meewegen', u: 'zooscore als deel van de hoofdscore, in plaats van erna; V39cv doet dat met 0,50', ctl: slide('zoomix', c.zoomix, .7, .05, 'Aandeel zooscore'), on: c.zoomix > 0, alt: set(x => { x.zoomix = c.zoomix ? 0 : .5; }), def: 'op 0,50', sec: '', lb: LBTXT.mix});
  L.push({id: 'tail', t: 'Spreiding op plaats 15–25', u: 'alleen kandidaten met een andere structuurkern; dat zijn ze in deze lijsten al', ctl: `<select data-k="tail" aria-label="Spreiding">${opt(c.tail ? '1' : '0', [['1', 'aan'], ['0', 'uit']])}</select>`, on: c.tail, alt: set(x => { x.tail = !c.tail; }), sec: '', lb: ''});
  L.push({id: 'jev', t: 'JEV-ranker', u: 'negen chemische regels, gewichten buiten de eigen fold', ctl: slide('jev', c.jev, 2, .25, 'Sterkte JEV'), on: c.jev > 0, alt: set(x => { x.jev = c.jev ? 0 : 1; }), def: 'op 1', sec: hm(SEC.jev), lb: LBTXT.jev});
  return L;
}

function start(h) {
  H = window.H15; V = window.H15_VGL;
  if (K.PRESET[h.m]) from = h.m; else if (h.m) try { const o = JSON.parse(h.m); if (K.PRESET[o.p]) { from = o.p; cfg = merge(K.PRESET[from](), o); } } catch (e) { /* unreadable link */ }
  cfg = cfg || K.PRESET[from]();
  $('bouw15').addEventListener('change', e => change(e.target));
  $('bouw15').addEventListener('input', e => { if (e.target.type === 'range') e.target.nextElementSibling.textContent = V.dec(+e.target.value, 2); });
  $('bouw15').addEventListener('click', e => {
    const t = e.target.closest('button'); if (!t) return;
    if (t.dataset.evopen != null) { open = !open; draw(); }
    if (t.dataset.kies) { cfg = clone(cfg); cfg.fp = t.dataset.kies; draw(); }
    if (t.dataset.terug != null) { cfg = K.PRESET[from](); draw(); }
    if (t.dataset.case != null) compare();
  });
}
function merge(c, o) {       // only numbers and known names from the link
  const n = (x, d, hi) => Number.isFinite(x) && x >= 0 && x <= hi ? x : d;
  if (NET[o.fp]) c.fp = o.fp; if (Array.isArray(o.w) && o.w.length === 5) c.w = o.w.map((x, i) => n(x, c.w[i], 2)); c.pop = n(o.pop, c.pop, 2); c.l2 = n(o.l2, c.l2, 1); c.zoomix = n(o.zoomix, c.zoomix, 1); c.e5w = n(o.e5w, c.e5w, 5); c.gate = n(o.gate, c.gate, 999); c.jev = n(o.jev, c.jev, 5);
  if (typeof o.tail === 'boolean') c.tail = o.tail; if (['Z3', 'Z4'].includes(o.zm)) c.zm = o.zm; if (['uit', 'vast', 'vrij'].includes(o.zoo)) c.zoo = o.zoo; if (o.ev) for (const k of Object.keys(c.ev)) c.ev[k] = n(o.ev[k], c.ev[k], 2);
  return c;
}
function link() {
  const p = K.PRESET[from](), o = {p: from};
  for (const k of Object.keys(p)) if (JSON.stringify(p[k]) !== JSON.stringify(cfg[k])) o[k] = cfg[k];
  H.hash({m: Object.keys(o).length > 1 ? JSON.stringify(o) : from});
}
function change(t) {
  const k = t.dataset.k, v = t.value; if (!k && !t.id) return;
  if (t.id === 'bvan') { from = v; cfg = K.PRESET[v](); return draw(); }
  if (t.id === 'bref') { ref = v; return draw(); }
  if (t.dataset.eigen) { own[t.dataset.eigen] = +v; return ownNet(); }
  if (!k) return;
  const c = cfg = clone(cfg), b = K.base();
  if (k === 'fp' || k === 'zoo' || k === 'zm') c[k] = v; else if (k === 'tail') c.tail = v === '1'; else if (k.startsWith('w.')) c.w[+k.slice(2)] = +v;
  else if (k === 'ev') { if (v === 'aan') { c.ev = {...b.ev}; c.e5w = b.e5w; c.gate = b.gate; } else if (v === 'uit') { for (const x in c.ev) c.ev[x] = 0; c.e5w = 1; c.gate = 999; } }
  else if (k.startsWith('ev.')) { if (!evOn(c)) { c.e5w = b.e5w; c.gate = b.gate; } c.ev[k.slice(3)] = +v; if (!evOn(c)) { c.e5w = 1; c.gate = 999; } }
  else if (k === 'gate') c.gate = +v >= 5 ? 999 : +v; else c[k] = +v;
  draw();
}
const tick = () => new Promise(r => setTimeout(r, 0));

async function show() {
  if (!ready) {
    $('binhoud').innerHTML = '<p class="muted">Gegevens laden…</p>';
    ready = load();
  }
  try { await ready; } catch (e) { $('binhoud').innerHTML = `<p>De rekengegevens ontbreken: ${H.esc(e.message)}. Maak ze met <code>bouw/ververs.sh</code>.</p>`; return; }
  draw();
}
const eff = (x, on, o, vs) => { const g = on ? {d: -x.d, c: [-x.c[1], -x.c[0]]} : x, z = Math.abs(g.d) < .00005 && g.c[0] === 0 && g.c[1] === 0; return z ? '<span class="muted">geen effect</span>' : `<b class="${g.c[0] > 0 ? 'plus' : g.c[1] < 0 ? 'min' : ''}">${V.sign(g.d)}</b><br><span class="muted">${V.ci(g.c)}</span>${vs ? `<br><span class="muted">${on ? 'tegen Z3' : `als je ${S.U.naam.Z4} kiest`}</span>` : on ? '' : `<br><span class="muted">als je het aanzet${o ? ' ' + o : ''}</span>`}`; };

async function draw() {
  const me = ++job; link();
  const focus = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.k : null;
  await net(cfg.fp); if (me !== job) return;
  const U = calc(cfg, 'U'), R = calc(cfg, 'R'), P = K.PRESET[ref](), u0 = calc(P, 'U'), r0 = calc(P, 'R'), du = diff(u0, U, 'U'), dr = diff(r0, R, 'R'), mu = avg(rrOf(U)), mr = avg(rrOf(R)), one = r => r.reduce((a, x) => a + (x === 1), 0);
  const ix = S.U.cases.map((c, i) => c.np ? i : -1).filter(i => i >= 0), np = avg(ix.map(i => U[i] ? 1 / U[i] : 0)), np0 = avg(ix.map(i => u0[i] ? 1 / u0[i] : 0)), sec = seconds(cfg), tot = sec.reduce((a, x) => a + x[1], 0), ex = exact(cfg), known = V.maat.find(m => K.PRESET[m[0]] && key(K.PRESET[m[0]]()) === key(cfg));
  const tile = (t, v, x) => `<div class="tegel"><span>${t}</span><b>${v}</b><small>${x}</small></div>`, same = key(P) === key(cfg);
  const L = blocks();
  $('binhoud').innerHTML = `
<p>Zet blokken aan of uit en verander gewichten. De pagina rekent de score meteen opnieuw uit met de bewaarde scores van elk model. Er draait dus geen nieuw notebook.</p>
<div class="kies"><label>Begin bij <select id="bvan">${opt(from, Object.keys(K.PRESET).map(k => [k, k + ({V39co: ' (zonder zoo)', V39cp: ' (zoo, rang 1 vast)', V39cq: ' (zoo, rang 1 vrij)', V39cu: ' (alleen E5-volgorde)', V39cv: ' (helft E5, helft Z4be)'}[k])]))}</select></label>
<label>Vergelijk met <select id="bref">${opt(ref, Object.keys(K.PRESET).map(k => [k, k]))}</select></label><button type="button" class="btn" data-terug>Terug naar ${from}</button><button type="button" class="btn" data-case>Bekijk per case</button></div>
<p class="zin" aria-live="polite"><b>${H.esc(title(cfg))}</b> scoort <b>${V.dec(mu)}</b> op testset U${same ? '. Verander hieronder een blok om het verschil te zien' : `, ${du.d === 0 ? 'gelijk aan' : V.dec(Math.abs(du.d)) + (du.d > 0 ? ' hoger dan' : ' lager dan')} ${ref} (${du.c[0] > 0 || du.c[1] < 0 ? 'aantoonbaar' : 'niet aantoonbaar'})`}.</p>
<div class="tegels">${tile('MRR@25 op testset U', V.dec(mu), same ? `${H.int(U.length)} open cases` : `${V.sign(du.d)} ${V.ci(du.c)} tegen ${ref}`)}${tile('MRR@25 op R3DEV', NET[cfg.fp].zagR ? '–' : V.dec(mr), NET[cfg.fp].zagR ? 'telt niet: dit netwerk zag deze stoffen in de training' : same ? `${H.int(R.length)} metingen van natuurstoffen` : `${V.sign(dr.d)} ${V.ci(dr.c)} tegen ${ref}`)}${tile('Op rang 1 (U)', H.int(one(U)), same ? `van ${H.int(U.length)}` : `${ref}: ${H.int(one(u0))}`)}${tile('Natuurstoffen in U', ix.length ? V.dec(np) : '–', `${ix.length} cases${same ? '' : `, ${ref}: ${V.dec(np0)}`}`)}${tile('Rekentijd op Kaggle', hm(tot), `van 9 uur, voor 400 moleculen`)}</div>
${NET[cfg.fp].zagR ? '<p class="warn"><b>Let op.</b> Dit netwerk had de stoffen van R3DEV in de training. Alle effecten op R3DEV hieronder zijn daardoor te hoog.</p>' : ''}<p class="small muted"><b>${ex ? 'Gemeten.' : 'Schatting.'}</b> ${ex ? 'De rangen volgen rechtstreeks uit de bewaarde scores.' : 'De bewijskanalen en de zoo-ranker zijn berekend met netwerk v7. Met een ander netwerk zouden hun scores iets veranderen; dat zit hier niet in.'} De verborgen test bestaat uit natuurstoffen op een timsTOF. Testset U heeft dat apparaat, maar vooral synthetische stoffen. R3DEV heeft natuurstoffen, maar andere apparaten. Kies daarom alleen een blok dat op geen van beide verliest. Ook dan is winst niet zeker: ranker Z3 won op U en op R3DEV, maar verloor op het leaderboard.${known ? ` <b>${known[0]}</b>: ${V.dec(known[3])} op set V (819 ongeziene, natuurstofachtige moleculen) en ${known[4] == null ? 'nog geen leaderboardscore' : V.dec(known[4]) + ' op het leaderboard'}.` : ''}</p>
<h3>Blokken</h3><div class="table"><table id="bblok"><thead><tr><th>Blok</th><th>Instelling</th><th class="num">Effect op U</th><th class="num">Effect op R3DEV</th><th class="num">Rekentijd</th><th>Leaderboard eerder</th></tr></thead><tbody>${L.map(b => `<tr class="${b.on ? '' : 'af'}${b.sub ? ' sub' : ''}" data-b="${b.id}"><td><b>${b.t}</b><br><span class="muted">${b.u}</span></td><td>${b.ctl}</td><td class="num" data-u>…</td><td class="num" data-r>${b.onlyU ? '<span class="muted">niet te meten</span>' : '…'}</td><td class="num">${b.sec}</td><td>${b.lb}</td></tr>`).join('')}</tbody></table></div>
<p class="small muted">Effect = de score met dit blok min de score zonder dit blok, terwijl de rest gelijk blijft, met 95%-interval.${later(cfg) ? ' De zoo-ranker en de bewijskanalen houden daarbij hun eigen scores, die met alle rankers en netwerk v7 zijn berekend.' : ''} Blauw is aantoonbaar beter, oranje aantoonbaar slechter. Rekentijd: gemeten in de Kaggle-logs met 400 moleculen; een blok met gewicht 0 telt niet mee. Voor R3DEV zijn geen bewijskanalen bewaard. Leaderboard: twee inzendingen die alleen in dit blok verschillen; een verschil onder 0,005 zegt weinig.</p>
<h3>Neurale netwerken</h3><div id="bnet"><p class="muted">Netwerken doorrekenen…</p></div><h3>Eigen netwerk schatten</h3><div id="beigen"></div>`;
  if (focus) { const f = document.querySelector(`#bouw15 [data-k="${CSS.escape(focus)}"]`); if (f) f.focus({preventScroll: true}); }
  for (const b of L) {
    await tick(); if (me !== job) return;
    const tr = document.querySelector(`#bblok tr[data-b="${b.id}"]`); if (!b.alt) { tr.querySelector('[data-u]').textContent = tr.querySelector('[data-r]').textContent = 'volgt'; continue; } if (b.alt.c.fp !== cfg.fp) await net(b.alt.c.fp); if (me !== job) return;
    tr.querySelector('[data-u]').innerHTML = eff(diff(U, calc(b.alt.c, 'U'), 'U'), b.on, b.def, b.vs);
    if (!b.onlyU) { await tick(); if (me !== job) return; tr.querySelector('[data-r]').innerHTML = eff(diff(R, calc(b.alt.c, 'R'), 'R'), b.on, b.def, b.vs); }
  }
  await nets(me, U, R);
}

// ---- networks: measured variants, and an estimate for one that does not exist ----
let line = null;
async function nets(me, U, R) {
  const rows = [], v7 = {u: calc({...cfg, fp: 'v7'}, 'U'), r: calc({...cfg, fp: 'v7'}, 'R')};
  for (const v of S.U.varianten) {
    try { await net(v); } catch (e) { continue; } await tick(); if (me !== job) return;
    const c = {...cfg, fp: v}, u = calc(c, 'U'), r = calc(c, 'R'), solo = s => v !== 'uit' && S[s].solo[v] ? avg(S[s].solo[v].map(x => x && x <= 25 ? 1 / x : 0)) : null;
    rows.push({v, su: solo('U'), u: avg(rrOf(u)), r: NET[v].zagR ? null : avg(rrOf(r)), du: diff(v7.u, u, 'U'), dr: diff(v7.r, r, 'R')});
  }
  if (me !== job) return;
  const d = x => x.v === 'v7' ? '' : `<br><span class="muted">${V.sign(x.d.d)} ${V.ci(x.d.c)}</span>`;
  const pts = rows.filter(r => r.su != null), n = pts.length, fit = q => { const p = pts.filter(r => r[q] != null), mx = avg(p.map(r => r.su)), my = avg(p.map(r => r[q])), b = p.reduce((a, r) => a + (r.su - mx) * (r[q] - my), 0) / p.reduce((a, r) => a + (r.su - mx) ** 2, 0), se = Math.sqrt(p.reduce((a, r) => a + (r[q] - my - b * (r.su - mx)) ** 2, 0) / Math.max(1, p.length - 2)); return {a: my - b * mx, b, se}; };
  const tab = `<div class="table"><table><thead><tr><th>Netwerk</th><th class="num">Validatie bij training</th><th class="num">Netwerk alleen, U</th><th class="num">In deze samenstelling, U</th><th class="num">In deze samenstelling, R3DEV</th><th>Leaderboard eerder</th></tr></thead><tbody>${rows.map(r => `<tr${r.v === cfg.fp ? ' class="gekozen"' : ''}><td><b>${NET[r.v].t}</b>${r.v === cfg.fp ? ' · gekozen' : ` <button type="button" class="lnk small" data-kies="${r.v}">kies</button>`}<br><span class="muted">${NET[r.v].a}</span></td><td class="num">${NET[r.v].tf ? V.dec(NET[r.v].tf) : '–'}</td><td class="num">${r.su == null ? '–' : V.dec(r.su)}</td><td class="num">${V.dec(r.u)}${d({v: r.v, d: r.du})}</td><td class="num">${r.r == null ? '<span class="muted">telt niet: zag deze stoffen in de training</span>' : V.dec(r.r) + d({v: r.v, d: r.dr})}</td><td>${NET[r.v].lb || ''}</td></tr>`).join('')}</tbody></table></div>`;
  const note = later(cfg) ? `<p class="warn"><b>Let op: deze verschillen zijn te klein.</b> De zoo-ranker en de bewijskanalen rekenen in deze samenstelling nog met netwerk v7. Een ander netwerk verandert hier dus alleen de vijf rankers. Begin bij V39cu, zonder zoo en bewijskanalen, voor het volledige effect van een netwerk.</p>` : '';
  if (n < 3 || !rows.some(r => r.v === 'v8')) { line = null; $('bnet').innerHTML = tab + '<p class="small muted">De andere netwerken worden nog doorgerekend.</p>'; $('beigen').innerHTML = '<p class="small muted">Volgt zodra de andere netwerken zijn doorgerekend.</p>'; return; }
  line = {u: fit('u'), r: fit('r'), rows, base: rows.find(r => r.v === 'v7')};
  const x0 = Math.min(...pts.map(r => r.su)) - .02, x1 = Math.max(...pts.map(r => r.su)) + .02, ys = [...pts.map(r => r.u), line.u.a + line.u.b * x0, line.u.a + line.u.b * x1], y0 = Math.min(...ys) - .006, y1 = Math.max(...ys) + .006, W = 620, Hh = 260, X = x => 56 + (x - x0) / (x1 - x0) * (W - 190), Y = y => Hh - 34 - (y - y0) / (y1 - y0) * (Hh - 50);
  const tk = (a, b) => { const s = [.001, .002, .005, .01, .02, .05, .1].find(q => (b - a) / q <= 6) || .2, o = []; for (let t = Math.ceil(a / s) * s; t <= b + 1e-9; t += s) o.push(t); return o; };
  const lab = pts.slice().sort((a, b) => Y(a.u) - Y(b.u)); let last = -99; const ly = new Map(); for (const r of lab) { const y = Math.max(Y(r.u), last + 14); ly.set(r.v, y); last = y; }
  $('bnet').innerHTML = note + tab + `<p class="small muted">Verschil met v7, met 95%-interval. Validatie bij training: MRR@25 van de transformer op moleculen die buiten de training bleven. Geen van deze netwerken zag de testmoleculen, behalve het netwerk uit de zoektocht: dat zag R3DEV wel, en mogelijk ongeveer 5% van testset U.</p>
<figure><figcaption><b>Een beter netwerk telt maar voor een deel mee.</b> <span class="muted">Elk punt is een getraind netwerk. Per 0,010 winst van het netwerk alleen verandert de eindscore met ${V.sign(line.u.b * .01, 4)} op U en ${V.sign(line.r.b * .01, 4)} op R3DEV.</span></figcaption>
<svg viewBox="0 0 ${W} ${Hh}" width="${W}" role="img" aria-label="Eindscore tegen de score van het netwerk alleen">${tk(y0, y1).map(t => `<line x1="56" x2="${W - 134}" y1="${Y(t)}" y2="${Y(t)}" stroke="#e3e8ea"/><text x="50" y="${Y(t) + 4}" text-anchor="end" class="as">${V.dec(t, y1 - y0 < .012 ? 4 : 3)}</text>`).join('')}${tk(x0, x1).map(t => `<text x="${X(t)}" y="${Hh - 16}" text-anchor="middle" class="as">${V.dec(t, 2)}</text>`).join('')}<text x="56" y="${Hh - 2}" class="as">MRR@25 van het netwerk alleen (U)</text><line x1="${X(x0)}" y1="${Y(line.u.a + line.u.b * x0)}" x2="${X(x1)}" y2="${Y(line.u.a + line.u.b * x1)}" stroke="#7f8b90" stroke-width="2" stroke-dasharray="5 4"/>${pts.map(r => `<circle cx="${X(r.su)}" cy="${Y(r.u)}" r="5" fill="${r.v === cfg.fp ? '#c2410c' : '#257de0'}" stroke="#fff" stroke-width="2"><title>${NET[r.v].t}: netwerk alleen ${V.dec(r.su)}, eindscore ${V.dec(r.u, 4)}</title></circle><line x1="${X(r.su) + 7}" y1="${Y(r.u)}" x2="${W - 130}" y2="${ly.get(r.v)}" stroke="#cfd7da"/><text x="${W - 126}" y="${ly.get(r.v) + 4}" class="as">${r.v === 'nas' ? 'zoektocht' : r.v === 'lw' ? 'bijgetraind' : r.v.replace('v7_', 'v7 ').replace('geen_csi', 'zonder CSI').replace('v7v8', 'v7 + v8')}</text>`).join('')}</svg></figure>`;
  ownNet();
}
// exact number of weights, checked against the 27 trials of the architecture search and the files of v7
const par = o => o.nf * (4 * o.d + 1) + o.layers * (12 * o.d * o.d + 13 * o.d) + 1050 * o.d + 4199424;
function ownNet() {
  const el = $('beigen'); if (!el || !line) return;
  const L2 = Math.log2, pt = [[6, .6340], [12, .6476], [24, .6677]], e = own.ep, seg = e <= 12 ? [pt[0], pt[1]] : [pt[1], pt[2]], val = e > 24 ? .6677 : seg[0][1] + (L2(e) - L2(seg[0][0])) / (L2(seg[1][0]) - L2(seg[0][0])) * (seg[1][1] - seg[0][1]);
  const why = [], lo = {}, hi = {}; let a = 0, b = 0;
  if (e > 24) { b += .01; why.push('Meer dan 24 epochs is niet getest; bij v8 was de winst na epoch 18 nog maar 0,001.'); } if (e < 6) { a += .02; why.push('Minder dan 6 epochs is niet volledig getest.'); }
  if (own.layers === 2) { a += .07; why.push('Twee lagen scoorden in de korte zoektocht 0,07 lager dan vier of zes lagen.'); } else if (own.layers !== 6) { a += .02; b += .02; why.push(`${own.layers} lagen zijn niet volledig getraind; tussen vier en zes lagen was in de korte zoektocht geen verschil.`); }
  if (own.d !== 256) { a += own.d < 192 ? .03 : .02; b += own.d > 256 ? .02 : .01; why.push(`Breedte ${own.d} is niet volledig getraind.`); } if (own.nf !== 32) { a += .01; b += .01; why.push(`${own.nf} frequenties zijn niet volledig getraind.`); }
  const c = val - (own.layers === 2 ? .035 : 0), from7 = .6476, rng = [val - .005 - a, val + .005 + b], k = NET.v8.tf - NET.v7.tf, v7 = line.base, v8 = line.rows.find(r => r.v === 'v8'), solo = (v8.su - v7.su) / k;      // from validation to the score of the network alone, measured between v7 and v8
  const end = (x, q) => (x - from7) * solo * line[q].b, f = q => { const z = [end(rng[0], q), end(rng[1], q)].sort((x, y) => x - y); return `${V.sign(end(c, q))} <span class="muted">[${V.sign(z[0] - line[q].se)}; ${V.sign(z[1] + line[q].se)}]</span>`; };
  const s = (k, l, t) => `<label>${t} <select data-eigen="${k}">${opt(String(own[k]), l.map(x => [String(x), String(x)]))}</select></label>`;
  el.innerHTML = `<p>Kies een transformer die nog niet bestaat. De MLP blijft die van v7. Je ziet wat de eindscore naar verwachting doet tegenover netwerk v7.</p><div class="kies smal">${s('layers', [2, 4, 6, 8, 12], 'Lagen')}${s('d', [128, 192, 256, 384, 512], 'Breedte')}${s('nf', [16, 32, 64], 'Frequenties per piek')}${s('ep', [3, 6, 12, 24, 48], 'Epochs')}</div>
<div class="tegels"><div class="tegel"><span>Gewichten</span><b>${H.num(par(own) / 1e6, 1)} mln</b><small>v7 en v8: 9,2 mln (37 MB)</small></div><div class="tegel"><span>Validatie-MRR@25, schatting</span><b>${V.dec(c)}</b><small>tussen ${V.dec(rng[0])} en ${V.dec(rng[1])}; v7 ${V.dec(from7)}, v8 ${V.dec(NET.v8.tf)}</small></div><div class="tegel"><span>Eindscore op U, schatting</span><b>${V.sign(end(c, 'u'))}</b><small>${f('u').replace(/^[^<]*/, '')} tegen v7</small></div><div class="tegel"><span>Eindscore op R3DEV, schatting</span><b>${V.sign(end(c, 'r'))}</b><small>${f('r').replace(/^[^<]*/, '')} tegen v7</small></div><div class="tegel"><span>Trainen op de A5000</span><b>${hm(own.ep * 315 * (own.layers * own.d * (own.d + 512)) / (6 * 256 * 768))}</b><small>v7: 315 s per epoch</small></div></div>
<p class="small muted"><b>Schatting, niet gemeten.</b> Het aantal epochs is gemeten bij gelijke vorm (v6, v7, v8). ${why.join(' ')} De stap naar de eindscore volgt de lijn in de grafiek.${later(cfg) ? ' De zoo-ranker en de bewijskanalen rekenen daarin nog met v7, dus deze schatting is aan de lage kant.' : ''}${pickNote(v8, v7)}</p>`;
}
const pickNote = (v8, v7) => ` Ter controle: v8 haalde bij de validatie ${V.sign(NET.v8.tf - NET.v7.tf)}, in deze samenstelling ${V.sign(v8.u - v7.u)} op U, en op het leaderboard −0,007.`;

async function ranks(v) {      // rank of the truth per open case for a version that has no run of its own on these cases
  ready = ready || load(); await ready; const r = calc(K.PRESET[v](), 'U'); return Object.fromEntries(S.U.cases.map((c, i) => [c.id, r[i] || null]));
}
async function compare() {
  await V.need(ref);
  const r = calc(cfg, 'U'), k = 'eigen ' + ++made, o = Object.fromEntries(S.U.cases.map((c, i) => [c.id, r[i] || null]));
  V.add(k, title(cfg), o, evOn(cfg) ? 'production' : 'V39cu', ref === 'V39co' ? 'production' : ref); H.show('vergelijk'); $('vgl').scrollIntoView({behavior: 'smooth'});
}
window.H15_BOUW = {start, show: () => { show(); }, ranks};
})();
