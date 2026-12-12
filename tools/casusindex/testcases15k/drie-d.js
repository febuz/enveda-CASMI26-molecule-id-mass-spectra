// 3D analysis of the test set (H or U): PCA, t-SNE and measured quantities on three free axes, for every combination of feature blocks.
// Coordinates: testcases15k/data/embed_<SET>.js (bouw/embed_node2.py). Points follow the tabs and filters of app.js through window.H15.
(() => {
const $ = id => document.getElementById(id), cv = $('wolk'), cx = cv.getContext('2d');
const NAMES = {structuur: 'Structuur (fingerprint)', chemie: 'Chemie (15 eigenschappen)', spectrum: 'Spectrum (MS2-pieken)', meting: 'Meting (adduct, energie)'};
const CAT = ['#257de0', '#f47230', '#00b894'], REST = '#8b9aa3', ORD = ['#84b9f3', '#519ced', '#2370cd', '#1757ac', '#0e3d7e'], FAINT = '#dfe7e9', NONE = '#b9c4c9';
const RAMP = ['#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'], int = x => Number(x).toLocaleString('nl-NL'), dec = (x, d = 2) => Number(x).toLocaleString('nl-NL', {maximumFractionDigits: d});
let E, map, P = new Float32Array(0), S = [], col = [], on = new Uint8Array(0), yaw = .6, pitch = .35, zoom = 1, hot = -1, drag = null, box = null, queued = false;

async function unpack(b64) {
  return JSON.parse(await new Response(new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
}
window.H_EMBED = async b64 => { E = await unpack(b64); start(); };
window.H15_3D = {update: () => { if (map) { colour(); paint(); } }, start: () => {
  const s = document.createElement('script'); s.src = `testcases15k/data/embed_${window.H15.set}.js?t=` + Date.now();
  s.onerror = () => { $('wolkinfo').textContent = 'De 3D-gegevens ontbreken. Draai testcases15k/bouw/ververs.sh en herlaad de pagina.'; }; document.head.append(s);
}};

function start() {
  if (E.n !== window.H15.rows.length || E.ids0 !== window.H15.rows[0].id) { $('wolkinfo').textContent = 'De 3D-gegevens horen bij een andere testset. Draai testcases15k/bouw/ververs.sh en herlaad de pagina.'; return; }
  $('blokken').innerHTML = E.blocks.map((b, i) => `<label><input type="checkbox" value="${1 << i}"${i === 0 || i === 2 ? ' checked' : ''}>${NAMES[b]}</label>`).join('');
  $('blokken').addEventListener('change', e => { if (!mask()) { e.target.checked = true; return; } load(); });
  for (const a of ['asx', 'asy', 'asz']) $(a).addEventListener('change', axes);
  $('kleur').innerHTML = '<option value="rang">Rang van de waarheid</option><option value="split">Split (DEV, TRAIN)</option><option value="adduct">Adduct</option>' + Object.keys(E.num).map(n => `<option value="n:${n}">${n}</option>`).join('');
  $('kleur').addEventListener('change', window.H15_3D.update); $('rest').addEventListener('change', paint);
  $('zetpca').onclick = () => preset(['p0', 'p1', 'p2']); $('zettsne').onclick = () => preset(['t0', 't1', 't2']);
  $('in3').onclick = () => { zoom = Math.min(8, zoom * 1.3); paint(); }; $('uit3').onclick = () => { zoom = Math.max(.5, zoom / 1.3); paint(); };
  $('terug3').onclick = () => { yaw = .6; pitch = .35; zoom = 1; paint(); };
  load(true); new ResizeObserver(paint).observe(cv);
}
const mask = () => [...$('blokken').querySelectorAll('input:checked')].reduce((s, x) => s + +x.value, 0);
function load(first) {
  const m = E.maps[mask()], raw = Uint8Array.from(atob(m.xyz), c => c.charCodeAt(0));
  map = {...m, v: new Int16Array(raw.buffer), w: E.npc + 3};
  const keepAxes = ['asx', 'asy', 'asz'].map(a => $(a).value);
  const opts = `<optgroup label="t-SNE">${[0, 1, 2].map(i => `<option value="t${i}">t-SNE ${i + 1}</option>`).join('')}</optgroup><optgroup label="PCA">${m.var.map((v, i) => `<option value="p${i}">PC${i + 1} (${dec(v * 100, 1)}%)</option>`).join('')}</optgroup><optgroup label="Gemeten of berekend">${Object.keys(E.num).map(n => `<option value="n:${n}">${n}</option>`).join('')}</optgroup>`;
  ['asx', 'asy', 'asz'].forEach((a, i) => { $(a).innerHTML = opts; $(a).value = first ? 't' + i : keepAxes[i]; });
  axes(); colour(); paint();
}
function preset(v) { ['asx', 'asy', 'asz'].forEach((a, i) => { $(a).value = v[i]; }); axes(); }
const range = a => { const s = a.slice().sort((x, y) => x - y); return [s[Math.floor(s.length * .01)], s[Math.floor(s.length * .99)]]; };
function axes() {
  P = new Float32Array(E.n * 3);
  const ax = ['asx', 'asy', 'asz'].map(a => $(a).value);
  ax.forEach((a, k) => {
    if (a.startsWith('n:')) { const v = E.num[a.slice(2)], [lo, hi] = range(v); for (let i = 0; i < E.n; i++) P[i * 3 + k] = Math.max(-1.1, Math.min(1.1, (v[i] - lo) / (hi - lo || 1) * 2 - 1)); }
    else { const c = a[0] === 'p' ? +a[1] : E.npc + +a[1]; for (let i = 0; i < E.n; i++) P[i * 3 + k] = map.v[i * map.w + c] / 32000; }
  });
  const p = ax.every(a => a[0] === 'p'), t = ax.every(a => a[0] === 't'), sum = ax.filter((a, i) => a[0] === 'p' && ax.indexOf(a) === i).reduce((s, a) => s + map.var[+a[1]], 0);
  $('wolkinfo').textContent = (p ? `Deze PCA-assen dekken samen ${dec(sum * 100, 1)}% van de variantie. ` : t ? 'Bij t-SNE zeggen alleen directe buren iets: de assen en de afstand tussen groepen hebben geen betekenis. ' : 'Gemengde assen. ')
    + `Behoud van de 15 naaste buren (1 is volledig): t-SNE ${dec(map.trust[1], 3)}, PCA 1–3 ${dec(map.trust[0], 3)}. Elke as is op zijn eigen bereik geschaald.`;
  paint();
}
function colour() {
  const {rows, shown, rankOf, bad, punt} = window.H15, k = $('kleur').value, idx = new Set(shown().map(r => r.id)), L = [];
  on = new Uint8Array(E.n); rows.forEach((r, i) => { on[i] = idx.has(r.id); });
  const count = f => rows.reduce((s, r, i) => s + (on[i] && f(r, i) ? 1 : 0), 0);
  const groups = (names, colors, of) => { col = rows.map((r, i) => colors[of(r, i)]); names.forEach((n, g) => { const c = count((r, i) => of(r, i) === g); if (c) L.push([colors[g], `${n} (${int(c)})`]); }); };
  let note = '';
  if (k === 'split') groups(['DEV', 'TRAIN'], CAT, r => r.b === 'DEV' ? 0 : 1);
  else if (k === 'adduct') { const A = ['[M+H]+', '[M-H]-', '[M+CH2O2-H]-']; groups([...A, 'overige adducten'], [...CAT, REST], r => { const i = A.indexOf(r.sp[0][1]); return i < 0 ? 3 : i; }); note = 'Adduct van het eerste spectrum.'; }
  else if (k === 'rang') { groups(['rang 1', 'rang 2', 'rang 3–5', 'rang 6–25', 'buiten de top-25', 'geen score of dicht'], [...ORD, NONE], r => { const n = rankOf(r); return n === undefined ? 5 : n === null ? 4 : n === 1 ? 0 : n === 2 ? 1 : n < 6 ? 2 : 3; }); note = `Meetpunt: ${punt().replace('Ongeldig: ', '')}.${bad() ? ' Deze rangen komen uit de ongeldige run.' : ''}`; }
  else {
    const v = E.num[k.slice(2)], [lo, hi] = range(v); col = v.map(x => RAMP[Math.max(0, Math.min(RAMP.length - 1, Math.floor((x - lo) / (hi - lo || 1) * RAMP.length)))]);
    RAMP.forEach((c, i) => L.push([c, `${i ? dec(lo + (hi - lo) * i / RAMP.length) : '<'}${i === 0 ? ' ' + dec(lo + (hi - lo) / RAMP.length) : i === RAMP.length - 1 ? ' en hoger' : ' – ' + dec(lo + (hi - lo) * (i + 1) / RAMP.length)}`])); note = k.slice(2) + '.';
  }
  $('legenda').innerHTML = L.map(([c, t]) => `<span class="key"><i style="background:${c};border-radius:50%"></i>${t}</span>`).join('') + `<span class="small muted">${note}</span>`;
}
function project() {
  const w = cv.clientWidth, h = cv.clientHeight, sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch), R = Math.min(w * .5, h * .41) * zoom;
  return (x, y, z) => { const a = x * cy + z * sy, b = -x * sy + z * cy, c = y * cp - b * sp, d = y * sp + b * cp, f = 3.2 / (3.2 + d); return [w / 2 + a * R * f, h / 2 - c * R * f, d, f]; };
}
function paint() { if (!queued && map) { queued = true; requestAnimationFrame(() => { queued = false; draw(); }); } }
function draw() {
  const r = devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight; if (!w) return;
  if (cv.width !== Math.round(w * r) || cv.height !== Math.round(h * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); }
  cx.setTransform(r, 0, 0, r, 0, 0); cx.clearRect(0, 0, w, h);
  const pr = project(), lab = ['asx', 'asy', 'asz'].map(a => $(a).selectedOptions[0].textContent);
  const labels = [], text = (s, x, y, font, color) => { cx.font = font; cx.textAlign = 'center'; cx.lineJoin = 'round'; cx.lineWidth = 4; cx.strokeStyle = '#fff'; cx.strokeText(s, x, y); cx.fillStyle = color; cx.fillText(s, x, y); };
  cx.lineWidth = 1; cx.strokeStyle = '#b9c9ce';
  [[1, 0, 0], [0, 1, 0], [0, 0, 1]].forEach((v, i) => { const a = pr(...v.map(x => -1.1 * x)), b = pr(...v.map(x => 1.1 * x)), c = pr(...v.map(x => 1.2 * x)); cx.beginPath(); cx.moveTo(a[0], a[1]); cx.lineTo(b[0], b[1]); cx.stroke(); labels.push(['XYZ'[i] + ': ' + lab[i], Math.max(70, Math.min(w - 70, c[0])), Math.max(14, Math.min(h - 6, c[1]))]); });
  const all = $('rest').checked; S = new Array(E.n); const order = [];
  for (let i = 0; i < E.n; i++) { if (on[i] || all) { S[i] = pr(P[i * 3], P[i * 3 + 1], P[i * 3 + 2]); order.push(i); } }
  const tier = i => !on[i] ? 0 : col[i] === NONE ? 1 : 2; order.sort((a, b) => tier(a) - tier(b) || S[b][2] - S[a][2]);        // grey first, then cases without a score, each far to near
  for (const i of order) { const s = S[i]; cx.fillStyle = on[i] ? col[i] : FAINT; cx.globalAlpha = on[i] ? .88 : .8; cx.beginPath(); cx.arc(s[0], s[1], (tier(i) === 2 ? 3.4 : 2.2) * s[3] * Math.sqrt(zoom), 0, 7); cx.fill(); }
  cx.globalAlpha = 1;
  labels.forEach(l => text(...l, '12px Arial', '#4f6573'));
  const {rows, sel, cur} = window.H15, c = cur(), ring = (i, color, g) => { if (S[i]) { cx.strokeStyle = color; cx.lineWidth = 2; cx.beginPath(); cx.arc(S[i][0], S[i][1], g, 0, 7); cx.stroke(); } };
  rows.forEach((x, i) => { if (sel.has(x.id)) ring(i, '#183143', 5.5); });
  const ci = c ? rows.findIndex(x => x.id === c.id) : -1; if (ci >= 0 && S[ci]) { ring(ci, '#bc6e20', 9); text(c.id, S[ci][0], S[ci][1] - 13, 'bold 12px Arial', '#183143'); }
  if (hot >= 0) ring(hot, '#183143', 8);
  if (box) { cx.setLineDash([4, 3]); cx.strokeStyle = '#183143'; cx.lineWidth = 1; cx.strokeRect(box[0], box[1], box[2] - box[0], box[3] - box[1]); cx.setLineDash([]); }
}
const pos = e => { const b = cv.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
function nearest(x, y) { let best = -1, d = 196; for (let i = 0; i < E.n; i++) if (on[i] && S[i]) { const q = (S[i][0] - x) ** 2 + (S[i][1] - y) ** 2; if (q < d) { d = q; best = i; } } return best; }
cv.addEventListener('pointerdown', e => { if (!map) return; const p = pos(e); cv.setPointerCapture(e.pointerId); drag = {p, q: p, moved: false, box: e.shiftKey}; });
cv.addEventListener('pointermove', e => {
  if (!map) return; const p = pos(e);
  if (drag) {
    if (Math.hypot(p[0] - drag.q[0], p[1] - drag.q[1]) > 3) drag.moved = true;
    if (drag.box) box = [...drag.q, ...p]; else if (drag.moved) { yaw += (p[0] - drag.p[0]) * .008; pitch = Math.max(-1.5, Math.min(1.5, pitch + (p[1] - drag.p[1]) * .008)); }
    drag.p = p; cv.dataset.tip = ''; paint(); return;
  }
  const i = nearest(...p); if (i !== hot) { hot = i; paint(); }
  const r = i >= 0 && window.H15.rows[i], n = r && window.H15.rankOf(r);
  cv.dataset.tip = r ? `${r.id} · ${r.f ? r.f + ' · ' : ''}${dec(r.m)} Da · ${r.sp[0][1]} · ${n === undefined ? (r.lvl === 4 ? 'dicht tot de eindkeuze' : 'nog geen score') : n === null ? 'buiten de top-25' : 'rang ' + n}` : ''; cv.style.cursor = r ? 'pointer' : 'grab';
});
cv.addEventListener('pointerup', e => {
  if (!drag) return; const d = drag; drag = null;
  if (d.box && box) { const [a, b, c, f] = box, ids = window.H15.rows.filter((r, i) => on[i] && S[i] && S[i][0] >= Math.min(a, c) && S[i][0] <= Math.max(a, c) && S[i][1] >= Math.min(b, f) && S[i][1] <= Math.max(b, f)).map(r => r.id); box = null; window.H15.select(ids); paint(); }
  else if (!d.moved) { const i = nearest(...pos(e)); if (i >= 0) window.H15.open(window.H15.rows[i].id); }
});
cv.addEventListener('pointerleave', () => { if (!drag && hot >= 0) { hot = -1; paint(); } });
cv.addEventListener('wheel', e => { if (!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); zoom = Math.max(.5, Math.min(8, zoom * Math.exp(-e.deltaY * .004))); paint(); }, {passive: false});
cv.addEventListener('keydown', e => { const k = {ArrowLeft: [-.12, 0], ArrowRight: [.12, 0], ArrowUp: [0, -.12], ArrowDown: [0, .12]}[e.key]; if (k) { e.preventDefault(); yaw += k[0]; pitch = Math.max(-1.5, Math.min(1.5, pitch + k[1])); paint(); } });
})();
