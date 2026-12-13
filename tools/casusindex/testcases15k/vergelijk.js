// Comparison of two run models in 00_index.html: the score, where the truth moves, which cases differ, and the effect and log time of every process step.
// Uses the ranks and the notebook logs of the export through window.H15 (app.js). A composition made in the composer can be one of the two models.
(() => {
const $ = id => document.getElementById(id), BAND = [['rang 1', 1], ['rang 2', 2], ['rang 3–5', 5], ['rang 6–25', 25], ['buiten top-25', null]], PAGE = 25;
const COL = ['#257de0', '#c2410c'];      // model A, model B; validated pair
let H, own = {}, A, B, cell = null, page = 0, list = [], wait;
// versions without a run of their own on the open cases: the composer gives the ranks, from rankers that did not see the case
const LATER = {V39cv: 'V39cv: helft E5, helft ranker Z4be'};
// every version on three yardsticks: [name, list in the export, score on U if it is not in the export, set V (819 unseen molecules, read once on 12-12 at 16:20Z), leaderboard]
const MAAT = [['V39co', 'production', null, .5308, .384], ['V39cp', 'V39cp', null, .5242, .381], ['V39cq', 'V39cq', null, .5216, .364], ['V39cu', 'V39cu', null, .5371, null], ['V39cv', 'V39cv', .75184, .5494, null]];
const lb = k => { const m = MAAT.find(x => x[1] === k); return m && m[4] != null ? dec(m[4]) : '–'; };
const key = i => (i ? B : A), name = k => own[k] ? own[k].naam : LATER[k] || (H.points.find(p => p[0] === k) || [k, k])[1], short = k => LATER[k] ? k : own[k] ? own[k].naam : k === 'production' ? 'V39co' : k;
async function need(k) { if (LATER[k] && !own[k]) { $('vzin').textContent = `Scores van ${k} laden…`; own[k] = {naam: LATER[k], rk: await window.H15_BOUW.ranks(k), basis: 'V39cu'}; } }
const rk = (r, k) => own[k] ? own[k].rk[r.id] : k in r.rk ? r.rk[k] : undefined, mrr = x => x ? 1 / x : 0;
const band = x => x == null ? 4 : x === 1 ? 0 : x === 2 ? 1 : x <= 5 ? 2 : 3;
const dec = (x, d = 3) => Number(x).toLocaleString('nl-NL', {minimumFractionDigits: d, maximumFractionDigits: d}), sign = (x, d = 3) => { const t = dec(Math.abs(x), d); return (/[1-9]/.test(t) ? x > 0 ? '+' : '−' : '') + t; };

// paired bootstrap over the cases (one identity per case), fixed seed so a reload gives the same interval
function boot(d, n = 2000) {
  if (!d.length) return [0, 0];
  let s = 20261212; const rnd = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const out = new Float64Array(n), m = d.length;
  for (let b = 0; b < n; b++) { let a = 0; for (let i = 0; i < m; i++) a += d[rnd() * m | 0]; out[b] = a / m; }
  out.sort(); return [out[Math.floor(n * .025)], out[Math.min(n - 1, Math.ceil(n * .975) - 1)]];
}
const ci = c => `[${sign(c[0])}; ${sign(c[1])}]`, mean = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;
const verdict = c => c[0] > 0 ? 'beter' : c[1] < 0 ? 'slechter' : 'niet aantoonbaar anders';

// process steps per model: [name, stage, state after the step, log keys]. The E5 order without later steps is the V39cu list
const E5 = ['E5-blend', 'Stage 0–5: kandidaten, FPNet en vijf rankers', 'V39cu', ['5_retrieval_and_e5_base', '5_casmi_final_inprocess']];
const LAST = ['Bewijskanalen en laatste stap', 'Stage 6–11: tien kanalen, wissel op rang 1', 'production', ['per_adduct_aprior', 'margin_gated_vt0_parent', '7_stability_rag_m7', 'cross_library_inverse_peel_consensus', 'cascade_and_late_dedup']];
const KEEP = ['Laatste stap', 'Stage 6–11: houdt de E5-volgorde', 'V39cu', LAST[3]];
const MIX = ['Ranker Z4be weegt mee', 'Stage 10c en 11: helft E5, helft Z4be', 'V39cv', ['10c_zoo', 'cascade_and_late_dedup']];
const ZOO = v => ['Zoo-ranker', v === 'V39cp' ? 'Stage 10c: rang 1 vast' : 'Stage 10c: ook rang 1 vrij', v, ['10c_zoo']];
const JEV = v => ['JEV-ranker', 'regelkenmerken, gewichten buiten de eigen fold', v + ' + JEV', 'jev'];
function chain(k) {
  const v = k.replace(' + JEV', ''), c = {production: [E5, LAST], V39cp: [E5, LAST, ZOO(v)], V39cq: [E5, LAST, ZOO(v)], V39cu: [E5, KEEP], V39cv: [E5, MIX]}[v];
  return c && (k.endsWith('JEV') ? [...c, JEV(v)] : c);
}
function seconds(keys) {      // seconds per molecule over all finished shards
  if (keys === 'jev') { const j = H.meta.jev_tijd; return j ? j.seconden / j.cases : null; }
  const s = H.meta.shards.filter(x => x.tijd && x.stap && x.stap.moleculen);
  return s.length ? s.reduce((a, x) => a + keys.reduce((b, q) => b + (x.tijd[q] || 0), 0), 0) / s.reduce((a, x) => a + x.stap.moleculen, 0) : null;
}
const sum = f => H.meta.shards.reduce((a, x) => a + (x.stap && f(x.stap) || 0), 0);
const COUNT = {[LAST[0]]: () => { const n = sum(x => x.moleculen), w = sum(x => x.wissels_rang1); return `${H.int(w)} wissels op rang 1 in ${H.int(n)} moleculen`; },
               [KEEP[0]]: () => 'geen wissels: alle bewijskanalen hebben gewicht 0', [MIX[0]]: () => 'tijd: de zoo-ranker in de run van V39cp', [ZOO('V39cp')[0]]: () => `${H.int(sum(x => x.zoo_lijsten_gewijzigd))} lijsten gewijzigd, ${H.int(sum(x => x.zoo_van_buiten_top25))} kandidaten van buiten de top-25 gehaald`,
               [E5[0]]: () => `${H.int(sum(x => x.rijen_pool))} kandidaatrijen gescoord`, 'JEV-ranker': () => 'gemeten op de open cases'};

function start(h) {
  H = window.H15;
  const keys = [...H.points.map(p => p[0]).filter(k => k !== 'Stage 5'), ...Object.keys(LATER)];
  A = keys.includes(h.a) ? h.a : keys.includes('V39cp') ? 'V39cp' : keys[0]; B = keys.includes(h.b) ? h.b : keys.includes('V39cu') ? 'V39cu' : keys[1] || keys[0];
  const fail = e => { $('vzin').textContent = `De rekengegevens ontbreken: ${e.message}. Maak ze met bouw/ververs.sh.`; };
  const pick = set => async e => { const v = e.target.value; try { await need(v); } catch (x) { options(); return fail(x); } set(v); reset(); };
  $('vA').onchange = pick(v => { A = v; }); $('vB').onchange = pick(v => { B = v; });
  wait = Promise.resolve().then(() => Promise.all([need(A), need(B)])).catch(e => { if (LATER[A]) A = 'V39cp'; if (LATER[B]) B = 'V39cu'; fail(e); });      // after the composer has started
  $('vwissel').onclick = () => { [A, B] = [B, A]; reset(); };
  $('vgl').addEventListener('click', e => {
    const c = e.target.closest('[data-cel]'), o = e.target.closest('[data-vopen]'), p = e.target.closest('[data-vpag]');
    if (c) { cell = cell === c.dataset.cel ? null : c.dataset.cel; page = 0; draw(); $('vcases').scrollIntoView({behavior: 'smooth', block: 'nearest'}); }
    if (p) { page += +p.dataset.vpag; cases(); }
    if (o) { H.list(list.map(r => r.id)); H.open(o.dataset.vopen, 5, true); }
  });
}
function options() {
  const keys = [...new Set([...H.points.map(p => p[0]).filter(k => k !== 'Stage 5'), ...Object.keys(LATER), ...Object.keys(own)])];
  for (const [id, v] of [['vA', A], ['vB', B]]) $(id).innerHTML = keys.map(k => `<option value="${H.esc(k)}"${k === v ? ' selected' : ''}>${H.esc(name(k))}</option>`).join('');
}
function reset() { cell = null; page = 0; draw(); H.hash({a: own[A] && !LATER[A] ? null : A, b: own[B] && !LATER[B] ? null : B}); if (H.cur()) H.open(H.cur().id); }
const both = () => H.rows.filter(r => rk(r, A) !== undefined && rk(r, B) !== undefined);

function draw() {
  options();
  const R = both(), a = R.map(r => rk(r, A)), b = R.map(r => rk(r, B)), d = R.map((r, i) => mrr(b[i]) - mrr(a[i])), n = R.length, c = boot(d), D = mean(d);
  if (!n) { $('vzin').textContent = 'Deze twee modellen hebben geen cases gemeen.'; $('vtegels').innerHTML = $('vmatrix').innerHTML = $('vcases').innerHTML = $('vstappen').innerHTML = $('vgroepen').innerHTML = ''; return; }
  const won = b.filter((x, i) => x === 1 && a[i] !== 1).length, lost = a.filter((x, i) => x === 1 && b[i] !== 1).length, same = d.filter(x => !x).length, one = x => x.filter(y => y === 1).length, top = x => x.filter(y => y).length;
  const est = [A, B].filter(k => own[k] && !LATER[k]), later = [A, B].find(k => LATER[k]);
  $('vzin').innerHTML = A === B ? 'Kies twee verschillende modellen.' : `<b>${H.esc(short(B))}</b> scoort ${D === 0 ? 'gelijk aan' : `${dec(Math.abs(D))} ${D > 0 ? 'hoger' : 'lager'} dan`} <b>${H.esc(short(A))}</b> (${c[0] > 0 || c[1] < 0 ? 'aantoonbaar' : 'niet aantoonbaar: het interval bevat nul'}).${est.length ? ' Je eigen samenstelling is herberekend uit opgeslagen scores, niet opnieuw gedraaid.' : ''}${later ? ` ${later} is op elke case gescoord door rankers die deze case niet zagen.` : ''}`;
  const tile = (t, v, x) => `<div class="tegel"><span>${t}</span><b>${v}</b><small>${x}</small></div>`, dot = i => `<i class="stip" style="background:${COL[i]}"></i>`;
  $('vtegels').innerHTML = tile(dot(0) + 'MRR@25 ' + H.esc(short(A)), dec(mean(a.map(mrr))), `${H.int(n)} open cases`) + tile(dot(1) + 'MRR@25 ' + H.esc(short(B)), dec(mean(b.map(mrr))), `dezelfde ${H.int(n)} cases`) +
    tile('Verschil B − A', sign(D), `95%-interval ${ci(c)}`) + tile('Op rang 1', `${H.int(one(a))} → ${H.int(one(b))}`, `${won} erbij, ${lost} eraf`) + tile('In de top-25', `${H.int(top(a))} → ${H.int(top(b))}`, `${H.int(same)} cases met dezelfde rang`) + tile('Leaderboard', `${lb(A)} → ${lb(B)}`, lb(A) === '–' || lb(B) === '–' ? '– is niet ingediend' : 'verborgen test; ± 0,01 is toeval');
  $('vlet').textContent = `Gemeten op de open cases van testset ${H.set}. Dat zijn vooral synthetische stoffen, terwijl de verborgen test uit natuurstoffen bestaat. Een verschil hier voorspelt het leaderboard dus niet: V39cq staat hier 0,014 boven V39cp en haalde daar 0,017 minder.`;
  const M = BAND.map(() => BAND.map(() => 0)); R.forEach((r, i) => M[band(a[i])][band(b[i])]++);
  const hi = Math.max(1, ...M.flatMap((x, i) => x.filter((_, j) => i !== j)));
  $('vmatrix').innerHTML = `<table class="matrix"><thead><tr><td></td><th colspan="5" scope="colgroup">${dot(1)}Rang in ${H.esc(short(B))}</th></tr><tr><th scope="col">${dot(0)}Rang in ${H.esc(short(A))}</th>${BAND.map(x => `<th scope="col">${x[0]}</th>`).join('')}</tr></thead><tbody>${M.map((x, i) => `<tr><th scope="row">${BAND[i][0]}</th>${x.map((v, j) => {
    const bg = i === j ? '#eef2f3' : !v ? '#fff' : `rgba(${j < i ? '37,125,224' : '194,65,12'},${(.1 + .4 * Math.sqrt(v / hi)).toFixed(3)})`, id = `${i}-${j}`;
    return `<td style="background:${bg}">${v && i !== j ? `<button type="button" data-cel="${id}" aria-pressed="${cell === id}" title="Toon deze ${v} cases">${H.int(v)}</button>` : H.int(v)}</td>`;
  }).join('')}</tr>`).join('')}</tbody></table><p class="small muted"><span class="key"><i style="background:rgba(37,125,224,.4)"></i>hoger in B</span><span class="key"><i style="background:rgba(194,65,12,.4)"></i>lager in B</span><span class="key"><i style="background:#eef2f3"></i>zelfde groep</span> Klik op een getal om die cases te zien.</p>`;
  cases(); steps(); groups(R, d); yardsticks();
}

function yardsticks() {      // the three yardsticks side by side: only set V had the order of the leaderboard
  const u = (k, x) => { const r = H.rows.filter(q => rk(q, k) !== undefined); return r.length ? mean(r.map(q => mrr(rk(q, k)))) : x; };
  $('vmaat').innerHTML = `<div class="table"><table><thead><tr><th>Versie</th><th class="num">Testset U<br><span class="muted">open cases, vooral synthetisch</span></th><th class="num">Set V<br><span class="muted">819 ongeziene, natuurstofachtige moleculen</span></th><th class="num">Leaderboard<br><span class="muted">verborgen test</span></th></tr></thead><tbody>${MAAT.map(([n, k, x, v, l]) => `<tr${k === A || k === B ? ' class="gekozen"' : ''}><td><b>${n}</b></td><td class="num">${dec(u(k, x))}</td><td class="num">${dec(v)}</td><td class="num">${l == null ? 'nog niet ingediend' : dec(l)}</td></tr>`).join('')}</tbody></table></div><p class="small muted">Set V zet de drie ingediende versies in dezelfde volgorde als het leaderboard; testset U zet ze precies andersom. Drie versies zijn geen bewijs, maar geef set V voorrang. Set V is één keer gelezen en dient niet meer om te kiezen.</p>`;
}

function cases() {
  const R = both(), [i, j] = cell ? cell.split('-').map(Number) : [];
  list = R.filter(r => cell ? band(rk(r, A)) === i && band(rk(r, B)) === j : rk(r, A) !== rk(r, B)).sort((x, y) => Math.abs(mrr(rk(y, B)) - mrr(rk(y, A))) - Math.abs(mrr(rk(x, B)) - mrr(rk(x, A))) || x.id.localeCompare(y.id));
  const pages = Math.max(1, Math.ceil(list.length / PAGE)), t = x => x == null ? 'buiten top-25' : x; page = Math.min(Math.max(0, page), pages - 1);
  H.list(list.map(r => r.id));
  $('vcases').innerHTML = `<h3>${cell ? `${H.int(list.length)} cases van ${BAND[i][0]} naar ${BAND[j][0]}` : `${H.int(list.length)} cases met een andere rang`}${cell ? ' <button type="button" class="lnk small" data-cel="' + cell + '">toon alle verschillen</button>' : ''}</h3>` + (list.length ? `<div class="table"><table><thead><tr><th>Case</th><th>Formule / sleutel</th><th>Adducten</th><th class="num">Spectra</th><th class="num">Rang in ${H.esc(short(A))}</th><th class="num">Rang in ${H.esc(short(B))}</th><th class="num">Verschil MRR</th><th class="num">Plaats in de pool (E5)</th></tr></thead><tbody>${list.slice(page * PAGE, page * PAGE + PAGE).map(r => `<tr><td><button type="button" class="lnk" data-vopen="${r.id}">${r.id}</button></td><td>${H.esc(r.f)}<br><span class="muted">${H.esc(r.k)}</span></td><td>${H.esc([...new Set(r.sp.map(s => s[1]))].join(', '))}</td><td class="num">${r.sp.length}</td><td class="num">${t(rk(r, A))}</td><td class="num">${t(rk(r, B))}</td><td class="num">${sign(mrr(rk(r, B)) - mrr(rk(r, A)))}</td><td class="num">${r.pool[0] === false ? 'niet in pool' : r.pool[1] ? `${H.int(r.pool[1])} van ${H.int(r.pool[2])}` : '–'}</td></tr>`).join('')}</tbody></table></div><div class="bar"><span class="small muted">Grootste verschil eerst. Klik op een case om hem hieronder te openen.</span><span class="grow"></span><button type="button" class="btn" data-vpag="-1"${page ? '' : ' disabled'}>Vorige</button><span class="small">Pagina ${page + 1} van ${pages}</span><button type="button" class="btn" data-vpag="1"${page < pages - 1 ? '' : ' disabled'}>Volgende</button></div>` : '<p class="muted">Geen verschillen.</p>');
}

function steps() {
  const ks = A === B ? [A] : [A, B], R0 = H.rows.filter(r => 'V39cu' in r.rk);
  $('vstappen').innerHTML = ks.map((k, m) => {
    const c = own[k] && !LATER[k] ? null : chain(k);
    if (!c) return `<h4>${H.esc(name(k))}</h4><p class="muted">${own[k] ? 'De stappen van je eigen samenstelling staan onder ‘Architectuur samenstellen’.' : 'Geen stappen bekend.'}</p>`;
    let prev = null;
    const rows = c.map(([t, sub, p, log]) => {
      const R = R0.filter(r => rk(r, p) !== undefined), x = R.map(r => rk(r, p)), sec = seconds(log), q = prev; prev = p;
      let e = '<td class="num">–</td><td class="num">–</td>';
      if (q) { const y = R.map(r => rk(r, q)), d = R.map((r, i) => mrr(x[i]) - mrr(y[i])), w = x.filter((v, i) => v === 1 && y[i] !== 1).length, l = y.filter((v, i) => v === 1 && x[i] !== 1).length; e = q === p ? '<td class="num">0, zelfde lijst</td><td class="num">0 / 0</td>' : `<td class="num">${sign(mean(d))}<br><span class="muted">${ci(boot(d))}</span></td><td class="num">${w} / ${l}</td>`; }
      return `<tr><td><b>${t}</b><br><span class="muted">${sub}</span></td><td class="num">${dec(mean(x.map(mrr)))}</td>${e}<td class="num">${sec == null ? '–' : H.num(sec, sec < 1 ? 2 : 1)}</td><td>${COUNT[t] ? COUNT[t]() : ''}</td></tr>`;
    });
    return `<h4><i class="stip" style="background:${COL[m]}"></i>${H.esc(name(k))}</h4><div class="table"><table><thead><tr><th>Stap</th><th class="num">MRR@25 erna</th><th class="num">Effect van de stap</th><th class="num">Rang 1 erbij / eraf</th><th class="num">Seconden per molecuul</th><th>Uit het log</th></tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
  }).join('') + `<p class="small muted">MRR en effect: ${H.int(R0.length)} open cases. Tijd en tellingen: alle ${H.int(sum(x => x.moleculen))} moleculen van de run op node2, met 4 processen per shard. De logs zijn van één run; V39co en V39cu doen dezelfde stappen met andere gewichten in de laatste stap.</p>` + shards();
}
function shards() {      // the same log values per shard
  const S = H.meta.shards.filter(x => x.tijd && x.stap && x.stap.moleculen), t = (x, keys) => H.num(keys.reduce((a, q) => a + (x.tijd[q] || 0), 0) / x.stap.moleculen, 1);
  return `<details><summary>Loggegevens per shard (${S.length})</summary><div class="table" style="max-height:420px"><table><thead><tr><th>Shard</th><th class="num">Moleculen</th><th class="num">Kandidaatrijen</th><th class="num">E5-blend, s per molecuul</th><th class="num">Bewijs en laatste stap</th><th class="num">Zoo-ranker</th><th class="num">Wissels op rang 1</th><th class="num">Zoo: lijsten gewijzigd</th><th class="num">Zoo: van buiten de top-25</th></tr></thead><tbody>${S.map(x => `<tr><td>${x.shard}</td><td class="num">${x.stap.moleculen}</td><td class="num">${H.int(x.stap.rijen_pool || 0)}</td><td class="num">${t(x, E5[3])}</td><td class="num">${t(x, LAST[3])}</td><td class="num">${t(x, ['10c_zoo'])}</td><td class="num">${x.stap.wissels_rang1 ?? '–'}</td><td class="num">${x.stap.zoo_lijsten_gewijzigd ?? '–'}</td><td class="num">${H.int(x.stap.zoo_van_buiten_top25 || 0)}</td></tr>`).join('')}</tbody></table></div></details>`;
}

function groups(R, d) {
  const ad = r => [...new Set(r.sp.map(s => s[1]))], size = r => r.pool[2] || 0;
  const G = [['Adduct', [['[M+H]+', r => ad(r).includes('[M+H]+')], ['alleen andere adducten', r => !ad(r).includes('[M+H]+')]]], ['Spectra', [['1 spectrum', r => r.sp.length === 1], ['2 spectra', r => r.sp.length === 2], ['3 spectra', r => r.sp.length > 2]]],
    ['Massa', [['tot 300 Da', r => r.m < 300], ['300 tot 450 Da', r => r.m >= 300 && r.m < 450], ['vanaf 450 Da', r => r.m >= 450]]], ['Kandidaten', [['tot 1.900', r => size(r) < 1900], ['1.900 tot 2.300', r => size(r) >= 1900 && size(r) < 2300], ['vanaf 2.300', r => size(r) >= 2300]]]];
  const rows = G.flatMap(([g, s]) => s.map(([t, f]) => { const i = R.map((r, x) => f(r) ? x : -1).filter(x => x >= 0), v = i.map(x => d[x]); return {g, t, n: i.length, a: mean(i.map(x => mrr(rk(R[x], A)))), b: mean(i.map(x => mrr(rk(R[x], B)))), d: mean(v), c: boot(v)}; })).filter(x => x.n);
  const lim = Math.max(.02, ...rows.map(x => Math.max(Math.abs(x.c[0]), Math.abs(x.c[1])))), W = 300, x = v => W / 2 + v / lim * (W / 2 - 8);
  $('vgroepen').innerHTML = `<div class="table"><table><thead><tr><th>Groep</th><th class="num">Cases</th><th class="num">MRR ${H.esc(short(A))}</th><th class="num">MRR ${H.esc(short(B))}</th><th class="num">Verschil</th><th>Verschil met 95%-interval</th></tr></thead><tbody>${rows.map(r => `<tr><td>${r.g}: ${r.t}</td><td class="num">${H.int(r.n)}</td><td class="num">${dec(r.a)}</td><td class="num">${dec(r.b)}</td><td class="num">${sign(r.d)}</td><td><svg viewBox="0 0 ${W} 20" width="${W}" height="20" role="img" aria-label="${sign(r.d)}, interval ${ci(r.c)}"><line x1="${W / 2}" x2="${W / 2}" y1="0" y2="20" stroke="#aebfc6"/><line x1="${x(r.c[0])}" x2="${x(r.c[1])}" y1="10" y2="10" stroke="#4f6573" stroke-width="2" stroke-linecap="round"/><circle cx="${x(r.d)}" cy="10" r="5" fill="#183143" stroke="#fff" stroke-width="2"/><rect width="${W}" height="20" fill="transparent" data-tip="${r.t}: ${sign(r.d)}, 95%-interval ${ci(r.c)}"/></svg></td></tr>`).join('')}</tbody></table></div><p class="small muted">Links van de lijn is A beter, rechts B. Bij ${rows.length} groepen is één opvallend verschil makkelijk toeval.</p>`;
}

window.H15_VGL = {start, show: () => { wait.then(draw); }, need, maat: MAAT, boot, sign, dec, ci, mean, verdict, seconds, point: i => { const k = key(i === 0 ? 0 : 1); return LATER[k] ? 'V39cu' : own[k] ? own[k].basis : k; },
  add: (k, naam, ranks, basis, against) => { own[k] = {naam, rk: ranks, basis}; B = k; if (against) A = against; cell = null; page = 0; }};
})();
