// The 15,000 test cases (set H or U) in 00_index.html: five MRR tabs, selection and evidence, and the case walkthrough. Data: testcases15k/data (bouw/ververs.sh).
// Values come from the export; here only 1/rank and means are computed. Comparison of two models: vergelijk.js. Composer: samenstellen.js with rekenkern.js.
(() => {
const $ = id => document.getElementById(id), BASE = 'testcases15k/data/';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const num = (x, d = 3) => x == null || x === '' ? '–' : Number(x).toLocaleString('nl-NL', {maximumFractionDigits: d, minimumFractionDigits: 0});
const int = x => Number(x).toLocaleString('nl-NL');
async function unpack(b64) {
  const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  return JSON.parse(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
}
function addScript(src) {
  return new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error(src + ' ontbreekt')); document.head.append(s); });
}

// bins as in jev/casepdf.py (lower bound included); per case the MRR is 1/rank, so nothing can fall between 0.6 and 0.8
const BINS = [['MRR0-02', 0, .2, 'rang 6+ of buiten top-25'], ['MRR02-04', .2, .4, 'rang 3, 4 of 5'], ['MRR04-06', .4, .6, 'rang 2'],
              ['MRR06-08', .6, .8, 'geen rang mogelijk'], ['MRR08-10', .8, 1.01, 'rang 1']];
const BINLABEL = {'MRR0-02': 'MRR 0–0,2', 'MRR02-04': 'MRR 0,2–0,4', 'MRR04-06': 'MRR 0,4–0,6', 'MRR06-08': 'MRR 0,6–0,8', 'MRR08-10': 'MRR 0,8–1,0'};
const LEVEL = ['alleen invoer', 'Stage 5 (voorlopig)', 'eindlijst', 'volledig JEV-log', 'dicht tot de eindkeuze'];
const VERS = ['V39cp', 'V39cq', 'V39cu'];      // notebook versions with an own final list and JEV record; 'production' is the list before the zoo step, which is V39co
const POINTS = [...VERS.map(v => [v, v + ' eindlijst']), ['production', 'V39co eindlijst (vóór de zoo-stap)'], ...VERS.map(v => [v + ' + JEV', v + ' + JEV-ranker (OOF)']), ['Stage 5', 'Stage 5, voorlopig']];
let NBS = [];                                   // own notebook versions with a final list but without a JEV record (notebooks.js)
const MODES = ['vergelijk', 'bouw'];             // views that replace the case table
const baseOf = p => VERS.includes(p.replace(' + JEV', '')) ? p.replace(' + JEV', '') : VERS[0];
const PAGE = 50;
let META, ROWS, view = 'MRR0-02', page = 0, shown = [], sel = new Set(), cur = null, step = 0, picked = null;
const chunks = {}, ce = x => [].concat(x ?? []).map(v => num(v, 1)).join('/') || '–', selKey = () => 'h15_sel_' + META.set.naam;

const mrrOf = (r, p) => p in r.rk ? (r.rk[p] ? 1 / r.rk[p] : 0) : null;
const binOf = m => m == null ? null : BINS.find(b => m >= b[1] && m < b[2])[0];
const rankTxt = (r, p) => !(p in r) ? '–' : r[p] == null ? 'niet in top-25' : String(r[p]);
const bad = () => META.run.status === 'ongeldig';
const shardOf = r => META.shards.find(s => s.shard === 'shard_' + r.sh);

window.H_INDEX = async b64 => {
  const d = await unpack(b64);
  META = d.meta;
  try { sel = new Set(JSON.parse(localStorage.getItem(selKey()) || '[]')); } catch (e) { /* private mode */ }
  ROWS = d.rows.map(x => ({id: x[0], b: x[1], lvl: x[2], sh: x[3], f: x[4], m: x[5], k: x[6], rk: x[7], pool: x[8], sp: x[9],
    q: [x[0], x[4], x[6], 'shard_' + x[3], ...x[9].flatMap(s => [s[0], s[1]])].join(' ').toLowerCase()}));
  try {
    await addScript('testcases15k/node2-u.js');
    const data=window.U1229, rows=ROWS.filter(r=>'V39cp' in r.rk);
    if(META.run.status==='geldig'&&data.made===META.made&&rows.length===1229&&rows.every(r=>data.r[r.id]?.cp===r.rk.V39cp)){
      sim=data;
      for(const row of rows)for(const arm of Object.keys(arms))row.rk[arm]=data.r[row.id][arm];
    }
  }catch(err){console.warn('Node2-simulatie niet geladen',err)}
  try {      // own notebook versions, with a link per notebook and per case
    await addScript('testcases15k/notebooks.js');
    if (META.run.status === 'geldig' && META.set.naam === 'U') { const p = await window.H15_NB.laad(ROWS, {addScript, unpack, esc, num, int, rows: () => ROWS}); NBS = window.H15_NB.ids; POINTS.splice(VERS.length, 0, ...p); }
  } catch (err) { NBS = []; console.warn('Notebookgegevens niet geladen', err); }
  if(sim)try {await addScript('testcases15k/elementen.js')}catch(err){console.warn(err)}
  setup();
};
window.H_CHUNK = (n, b64) => { chunks[n] = unpack(b64); };

let sim, elementFilter;
const arms={Z50:'Z5c mix50',Z50J:'Z5c mix50 + Top50',Z70:'Z5c mix70',Z70J:'Z5c mix70 + Top50',F:'F · CAS9 + JEV + paarmodel',fusion:'Mix50 + Top50 met F'};
function simCard(k){
  if(!sim||!Object.hasOwn(arms,k))return '';
  const row=sim.cases[cur.id],score=sim.summary[k];
  if(!row)return '<p>Deze casus valt buiten de 1.229 open simulatiecases.</p>';
  const labels=['1','2','3–5','6–25','buiten 25'];
  const matrix=score.matrix.map((line,j)=>'<tr><th>'+labels[j]+'</th>'+line.map(n=>'<td>'+n+'</td>').join('')+'</tr>').join('');
  return '<section style="padding:14px;border:1px solid #90b8ba;border-radius:10px;background:#effaf8;color:#173b40"><h3>Node2 · '+arms[k]+' · '+esc(cur.id)+'</h3>'+
    '<p>V39cp → simulatie · <b>'+rankTxt(cur.row.rk,'V39cp')+' → '+rankTxt(cur.row.rk,k)+'</b> · evaluatiefold '+row.fold+' van 0–4</p>'+
    '<p>Top 3 · '+row[k].map(esc).join(' → ')+'</p>'+
    '<p>1.229 open cases · MRR@25 '+num(score.mrr,6)+' · verschil met V39cp '+num(score.mrr-sim.summary.cp.mrr,6)+' · 95%-interval '+score.interval.cp.map(v=>num(v,5)).join(' tot ')+'</p>'+
    '<details><summary>Rangverschuivingen en methode</summary><p>Rijen zijn de V39cp-rangen, kolommen de nieuwe rangen.</p><table><tr><th>Van / naar</th>'+labels.map(x=>'<th>'+x+'</th>').join('')+'</tr>'+matrix+'</table>'+
    '<p>Simulatie op opgeslagen kandidaatdata met vijf folds per metrische sleutel. Z5c behoudt E5 bij een bibliotheekscore vanaf 0,7. F gebruikt 1.162 cases met E5 als terugval voor 67. Bootstrap per molecuulskelet. De open set is eerder gebruikt voor ontwikkeling en FPNet-checkpointkeuze. Geen Kaggle-score.</p></details></section><h4>Oorspronkelijk casuslog · V39cp</h4>';
}
function setup() {
  const n = {};
  for (const [p] of POINTS) n[p] = ROWS.filter(r => p in r.rk).length;
  const avail = POINTS.filter(([p]) => n[p]), best = avail.slice().sort((a, b) => n[b[0]] - n[a[0]])[0];
  $('lek').hidden = META.run.status === 'geldig'; $('lek').classList.toggle('bad', bad());
  $('lek').innerHTML = `<strong>${bad() ? 'Deze run is ongeldig: gebruik de rangen en MRR-klassen niet.' : 'Deze run is nog niet bevestigd.'}</strong> Run ${esc(META.run.name)}. ${esc(META.run.reden)}${META.run.bron ? ` (${esc(META.run.bron)})` : ''}`;
  $('setspectra').textContent = int(META.set.spectra); $('setnaam').textContent = META.set.naam; $('setkop').textContent = META.set.kop; $('settekst').textContent = META.set.tekst;
  $('weergave').options[0].text = `Per molecuul (${int(META.set.moleculen)})`; $('weergave').options[1].text = `Per spectrum (${int(META.set.spectra)})`;
  $('caseid').placeholder = ROWS[0].id;
  $('punt').innerHTML = avail.map(([p, t]) => `<option value="${esc(p)}"${best && p === best[0] ? ' selected' : ''}>${bad() ? 'Ongeldig: ' : ''}${esc(t)} (${int(n[p])})</option>`).join('') || '<option value="">nog geen uitkomsten</option>';
  if(sim){
    for(const [k,v] of Object.entries(arms))$('punt').add(new Option('Node2 · '+v+' (1.229)',k));
    const key=new URLSearchParams(location.hash.slice(1)).get('sim');
    if(Object.hasOwn(arms,key))$('punt').value=key;
    $('punt').addEventListener('change',()=>{
      const k=$('punt').value;
      hash({sim:Object.hasOwn(arms,k)?k:null});
      if(cur){picked=null;render()}
    });
  }
  $('adduct').innerHTML += [...new Set(ROWS.flatMap(r => r.sp.map(s => s[1])))].sort().map(a => `<option>${esc(a)}</option>`).join('');
  $('stand').innerHTML += LEVEL.map((t, i) => i === 4 && !META.set.dicht ? '' : `<option value="${i}">${t} (${int(ROWS.filter(r => r.lvl === i).length)})</option>`).join('');
  for (const id of ['punt', 'weergave', 'split', 'adduct', 'stand', 'jev', 'sorteer', 'alleensel']) $(id).addEventListener('change', () => { page = 0; refresh(); });
  $('zoek15').addEventListener('input', () => { page = 0; refresh(); });
  $('tabs').innerHTML = BINS.map(b => `<button type="button" role="tab" id="t_${b[0]}" data-view="${b[0]}" aria-controls="h15"><b>${BINLABEL[b[0]]}</b><span></span></button>`).join('');
  document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => show(b.dataset.view)));
  $('tabs').addEventListener('keydown', e => {
    const i = BINS.findIndex(b => b[0] === view), j = {ArrowRight: i + 1, ArrowLeft: i - 1}[e.key];
    if (i >= 0 && j != null && BINS[j]) { show(BINS[j][0]); $('t_' + BINS[j][0]).focus(); }
  });
  $('vorigep').onclick = () => { page--; refresh(); }; $('volgendep').onclick = () => { page++; refresh(); };
  $('selzicht').onclick = () => { shown.forEach(r => sel.add(r.id)); keep(); };
  $('selwis').onclick = () => { sel.clear(); keep(); };
  $('selcsv').onclick = exportCsv;
  $('selids').onclick = async e => { const t = [...sel].sort().join('\n'); try { await navigator.clipboard.writeText(t); e.target.textContent = 'Gekopieerd'; } catch (x) { prompt('Kopieer de ID’s:', t.replace(/\n/g, ' ')); } setTimeout(() => e.target.textContent = 'Kopieer ID’s', 1500); };
  $('rijen').addEventListener('click', e => {
    const c = e.target.closest('input[data-sel]'), o = e.target.closest('[data-open]');
    if (c) { c.checked ? sel.add(c.dataset.sel) : sel.delete(c.dataset.sel); keep(false); }
    if (o && !e.metaKey && !e.ctrlKey) { e.preventDefault(); open(o.dataset.open, true); }
  });
  $('caseid').addEventListener('change', e => { const v = e.target.value.trim().toUpperCase(), id = /^\d+$/.test(v) ? ROWS[0].id.slice(0, 4) + v.padStart(4, '0') : v; open(id); });
  $('caselijst').innerHTML = ROWS.map(r => `<option value="${r.id}">`).join('');
  $('vorigec').onclick = () => hop(-1); $('volgendec').onclick = () => hop(1);
  $('kiescase').onclick = () => { if (!cur) return; sel.has(cur.id) ? sel.delete(cur.id) : sel.add(cur.id); keep(); };
  evidence();
  const h = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
  kiesPunt(h);
  if(sim&&window.elementTables)elementFilter=window.elementTables(ROWS,new Map([...avail,...Object.entries(arms)]),esc,(e,movement)=>{
    page=0;hash({element:e||'alle',beweging:movement||null});if(movement)show('alle');else refresh();
  });
  const tab = tabVan(h, best);
  show(MODES.includes(tab) ? 'MRR0-02' : tab);
  const first = h.case || (shown[0] || ROWS[0]).id;
  step = Math.min(STEPS.length - 1, Math.max(0, (Number(h.stap) || 1) - 1));
  open(first);
  window.H15 = {readCase, set: META.set.naam, meta: META, rows: ROWS, points: avail, levels: LEVEL, sel, bad, esc, num, int, rankTxt, mrrOf, show, hash, table, unpack, shown: () => shown, cur: () => cur,
    open: (id, at, scroll) => { if (at != null) step = at; return open(id, scroll); }, list: ids => { const q = new Set(ids); shown = ROWS.filter(r => q.has(r.id)).sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id)); },
    select: ids => { ids.forEach(i => sel.add(i)); keep(); },
    rankOf: r => { const p = $('punt').value; return p in r.rk ? r.rk[p] : undefined; }, punt: () => $('punt').selectedOptions[0].textContent.replace(/ \(\d.*/, '')};
  window.H15_3D.start();
  addEventListener('hashchange', () => {
    const q = Object.fromEntries(new URLSearchParams(location.hash.slice(1))); if (q.kennis) return location.reload();
    if (q.sim && Object.hasOwn(arms, q.sim)) $('punt').value = q.sim; else kiesPunt(q);
    if (q.stap) step = Math.min(STEPS.length - 1, Math.max(0, Number(q.stap) - 1 || 0)); show(tabVan(q, best)); open(q.case || (shown[0] || ROWS[0]).id, !!q.case);
  });
  for (const m of [window.H15_VGL, window.H15_BOUW]) if (m) m.start(h);
  if (MODES.includes(tab)) show(tab);
  document.querySelectorAll('[data-go]').forEach(b => b.addEventListener('click', () => { if (view === 'c455' || (MODES.includes(view) && b.dataset.go === 'ruimte')) show('MRR0-02'); $(b.dataset.go).scrollIntoView({behavior: 'smooth'}); }));
}

function evidence() {
  const r = META.set, c = i => ROWS.filter(x => x.lvl === i).length, f = META.mask.files;
  const st = t => META.shards.filter(s => s.status === t).length;
  $('pils').innerHTML = [['Testset', esc(r.naam)], ...(r.dicht ? [['Dicht tot de eindkeuze', int(r.dicht)]] : []), ['Spectra', int(r.spectra)], ['Moleculen', int(r.moleculen)], ['Met voorlopige rang', int(c(1))], ['Met eindlijst', int(c(2) + c(3))], ['Volledig JEV-log', int(c(3))], ['Stand logs', META.made.replace('T', ' ')]]
    .map(([a, b]) => `<span class="pill">${a} <b>${b}</b></span>`).join('');
  $('bewijs').innerHTML = `
<p><strong>Selectie</strong> ${int(r.spectra)} timsTOF-spectra van ${int(r.moleculen)} moleculen uit de trainingsdata, hoogstens 3 per molecuul: ${esc(r.herkomst)}. DEV ${int(r.split.DEV)}, TRAIN ${int(r.split.TRAIN)}. De score geldt per molecuul.</p>${r.dicht ? `
<p><strong>Dicht</strong> Van ${int(r.dicht)} moleculen staan de uitkomsten niet in deze pagina: controleklasse 1 en 2 van FPNet v7 (bus #2643) en het vooraf vastgelegde deel in shards 35–44 (preregistratie Z4, A1.1). De echte eindtoets is de overlap van die twee: 688 moleculen die geen enkele ranker heeft gezien (bus #2646 en #2648). De andere ${int(r.moleculen - r.dicht)} zijn vrij voor analyse.</p>` : ''}
<p><strong>${bad() ? 'Masker, onvolledig' : 'Masker'}</strong> ${int(META.mask.mask_inchikey14_total)} InChIKey-blokken zijn verwijderd uit de spectrabibliotheken (${int(f.library_all.rows_before - f.library_all.rows_after)} rijen in de volledige, ${int(f.library_cap3.rows_before - f.library_cap3.rows_after)} in de cap-3), de referentiecatalogus (${int(f.references.rows_before - f.references.rows_after)} rijen)${f.training_catalogue ? `, de trainingscatalogus (${int(f.training_catalogue.rows_before - f.training_catalogue.rows_after)} rijen)` : ''} en de trainingsvlag van de prior.${META.run.status !== 'niet bevestigd' ? ` ${esc(META.run.reden)} (${esc(META.run.bron)})` : ''}</p>
<p><strong>Runs</strong> ${META.shards.length} shards van run ${esc(META.run.name)}: ${st('klaar')} klaar, ${st('loopt')} bezig, ${st('gestopt')} gestopt, ${st('fout')} met fout, ${st('wacht')} nog niet gestart. ${META.records.length ? 'JEV-records: ' + META.records.map(x => `${esc(x.file.split('/').pop())} (${int(x.cases)} cases, ${x.mtime}${x.voorlopig ? ', voorlopig' : ''})`).join(', ') + '.' + (META.records.some(x => x.voorlopig) ? ' Voorlopig betekent: alleen over de afgeronde shards gedraaid, dus de JEV-gewichten zijn op weinig cases gefit.' : '') : 'De JEV-records (<code>jev.case/1</code>) komen pas na afloop van de shards; tot dan is alleen de Stage 5-lijst per case bekend.'}</p>
<details><summary>Voortgang per shard</summary><div class="table"><table><thead><tr><th>Shard</th><th>Stand</th><th class="num">Moleculen klaar</th><th>Laatste stap in het log</th></tr></thead><tbody>${META.shards.map(s => `<tr><td>${s.shard}</td><td>${s.status}${s.error ? ': ' + esc(s.error) : ''}</td><td class="num">${s.done} van ${s.n}</td><td>${esc((s.log[s.log.length - 1] || ['–'])[0])}</td></tr>`).join('')}</tbody></table></div></details>
<details><summary>Controlesommen en bronnen</summary><pre>${Object.entries(r.sha256).map(([a, b]) => `${a}  ${b}`).join('\n')}\nnode2: ${esc(META.node2)}</pre></details>`;
}

const kaal = p => VERS.includes(p) || NBS.includes(p) || p === 'production';      // a notebook version itself, not a variant of it
function kiesPunt(h) {     // #notebook=V39dc, or #punt=... for the other measurement points
  const v = h.notebook ? (window.H15_NB ? window.H15_NB.naar(h.notebook) : h.notebook) : h.punt, o = v && [...$('punt').options].find(x => x.value === v);
  if (o) $('punt').value = v;
  else if (h.notebook) { const x = window.H15_NB && window.H15_NB.info(h.notebook); $('lek').hidden = false; $('lek').innerHTML = `<strong>Notebook ${esc(h.notebook)} heeft hier geen testcases.</strong> ${esc(x && x.geen || 'De eindlijsten van deze versie zijn nog niet opgenomen.')} De pagina toont nu ${esc($('punt').selectedOptions[0]?.textContent || 'niets')}.`; }
}
function tabVan(h, best) {
  if (h.tab && document.querySelector(`[data-view="${CSS.escape(h.tab)}"]`)) return h.tab;
  const r = h.case && ROWS.find(x => x.id === h.case), m = r && mrrOf(r, $('punt').value);
  return m != null ? binOf(m) : best ? 'MRR0-02' : 'alle';
}
function keysOf(id = cur && cur.id, st = step + 1) {      // everything a link needs to open the same view
  const p = $('punt').value, h = new URLSearchParams(location.hash.slice(1)), vgl = MODES.includes(view), s = sim && Object.hasOwn(arms, p);
  return {notebook: !s && kaal(p) ? (window.H15_NB ? window.H15_NB.van(p) : p) : null, punt: !s && p && !kaal(p) ? p : null, sim: s ? p : null, tab: view, case: id, stap: st, ...(vgl ? {a: h.get('a'), b: h.get('b'), m: h.get('m')} : {})};
}
const linkTo = (id, st) => '#' + new URLSearchParams(Object.entries(keysOf(id, st)).filter(x => x[1] != null));
function show(v) {
  view = v; page = 0;
  document.querySelectorAll('[data-view]').forEach(b => b.setAttribute(b.getAttribute('role') === 'tab' ? 'aria-selected' : 'aria-pressed', String(b.dataset.view === v)));
  $('h15').hidden = v === 'c455'; $('c455').hidden = v !== 'c455';
  $('h15').dataset.mode = MODES.includes(v) ? v : ''; $('vgl').hidden = v !== 'vergelijk'; $('bouw15').hidden = v !== 'bouw';
  if (v === 'vergelijk') window.H15_VGL.show(); else if (v === 'bouw') window.H15_BOUW.show(); else if (v !== 'c455') refresh();
  hash();
}
function hash(extra = {}) {     // keys of other parts of the page stay as they are
  const h = new URLSearchParams(location.hash.slice(1));
  const q = keysOf();
  for (const [k, v] of Object.entries({notebook: q.notebook, punt: q.punt, tab: view, ...(cur ? {case: cur.id, stap: step + 1} : {}), ...extra})) v == null ? h.delete(k) : h.set(k, v);
  try { history.replaceState(null, '', '#' + h); } catch (e) { /* file:// without history */ }
}

function refresh() {
  if (MODES.includes(view)) return;
  const p = $('punt').value, g = id => $(id).value, q = g('zoek15').toLowerCase().trim(), jp = baseOf(p), add = g('adduct');
  const simulated=sim&&Object.hasOwn(arms,p);
  $('jev').disabled=!!simulated;
  if(simulated)$('jev').value='';
  let base = ROWS.filter(r => {
    if(simulated&&!(p in r.rk))return false;
    if (g('split') && r.b !== g('split')) return false;
    if (g('stand') !== '' && r.lvl !== +g('stand')) return false;
    if (add && !r.sp.some(s => s[1] === add)) return false;
    if ($('alleensel').checked && !sel.has(r.id)) return false;
    if (g('jev')) {
      if (!(jp + ' + JEV' in r.rk) || !(jp in r.rk)) return false;
      const d = mrrOf(r, jp + ' + JEV') - mrrOf(r, jp);
      if (Math.sign(d) !== +g('jev')) return false;
    }
    return !q || q.split(/\s+/).every(w => r.q.includes(w));
  });
  if(elementFilter)base=elementFilter(base,p);
  const cnt = {};
  for (const r of base) { const b = binOf(mrrOf(r, p)) || (r.lvl === 4 ? 'dicht' : 'wacht'); cnt[b] = (cnt[b] || 0) + 1; }
  for (const b of BINS) $('t_' + b[0]).querySelector('span').textContent = `${int(cnt[b[0]] || 0)} cases · ${b[3]}`;
  $('n_alle').textContent = int(base.length); $('n_wacht').textContent = int(cnt.wacht || 0);
  shown = base.filter(r => view === 'alle' || (view === 'wacht' ? mrrOf(r, p) == null && r.lvl < 4 : binOf(mrrOf(r, p)) === view));
  const rk = r => p in r.rk ? r.rk[p] ?? 999 : 9999, s = g('sorteer');
  shown.sort(s === 'rang' ? (a, b) => rk(a) - rk(b) || a.id.localeCompare(b.id) : s === 'rangaf' ? (a, b) => rk(b) - rk(a) || a.id.localeCompare(b.id) : s === 'massa' ? (a, b) => a.m - b.m : (a, b) => a.id.localeCompare(b.id));
  const spec = g('weergave') === 'spectrum';
  const list = spec ? shown.flatMap(r => r.sp.filter(x => !add || x[1] === add).map(x => [r, x])) : shown.map(r => [r, null]);
  const pages = Math.max(1, Math.ceil(list.length / PAGE)); page = Math.min(Math.max(0, page), pages - 1);
  const scored = shown.map(r => mrrOf(r, p)).filter(x => x != null);
  $('getoond15').textContent = `${int(shown.length)} van ${int(ROWS.length)} moleculen${spec ? `, ${int(list.length)} spectra` : ''}` + (scored.length && !bad() ? `. Gemiddelde MRR@25 van deze selectie: ${num(scored.reduce((a, b) => a + b, 0) / scored.length)} (${int(scored.length)} met score)` : '') + `. ${int(sel.size)} aangevinkt.`;
  $('pagina').textContent = `Pagina ${page + 1} van ${pages}`; $('vorigep').disabled = !page; $('volgendep').disabled = page >= pages - 1;
  $('selcsv').disabled = $('selids').disabled = $('selwis').disabled = !sel.size;
  $('kop').innerHTML = `<th>Kies</th><th>Case</th>${spec ? '<th>Spectrum</th><th>Adduct</th><th class="num">CE (eV)</th><th class="num">Precursor m/z</th><th class="num">Pieken</th>' : '<th>Adducten</th><th class="num">Spectra</th>'}<th class="num">Rang waarheid</th><th class="num">MRR</th><th class="num">Na JEV (${jp})</th><th class="num">Poolrang E5</th><th>Formule / sleutel</th><th>Split</th><th>Log</th>`;
  $('rijen').innerHTML = list.slice(page * PAGE, page * PAGE + PAGE).map(([r, x]) => `<tr class="${cur && cur.id === r.id ? 'cur' : ''}"><td><input type="checkbox" data-sel="${r.id}" aria-label="Kies ${r.id}"${sel.has(r.id) ? ' checked' : ''}></td><td><a class="lnk" data-open="${r.id}" href="${esc(linkTo(r.id, 9))}">${r.id}</a></td>${spec
    ? `<td>${esc(x[0])}</td><td>${esc(x[1])}</td><td class="num">${ce(x[2])}</td><td class="num">${num(x[3], 4)}</td><td class="num">${x[4]}</td>`
    : `<td>${esc([...new Set(r.sp.map(s => s[1]))].join(', '))}</td><td class="num">${r.sp.length}</td>`}<td class="num">${rankTxt(r.rk, p)}</td><td class="num">${num(mrrOf(r, p))}</td><td class="num">${rankTxt(r.rk, jp + ' + JEV')}</td><td class="num">${r.pool[0] === false ? 'niet in pool' : r.pool[1] ? `${int(r.pool[1])} van ${int(r.pool[2])}` : '–'}</td><td>${esc(r.f)}<br>${esc(r.k)}</td><td>${r.b}</td><td>${LEVEL[r.lvl]}</td></tr>`).join('')
    || `<tr><td colspan="12" class="empty">${view === 'MRR06-08' ? 'Dit tabblad blijft per case altijd leeg: de MRR van één case is 1/rang, dus 1 of 0,5 of 0,33 enzovoort. Cases op rang 2 staan onder MRR 0,4–0,6.' : !p ? 'De shards hebben nog geen uitkomst. Bekijk ‘Alle cases’ voor de invoer.' : 'Geen cases met deze filters.'}</td></tr>`;
  window.H15_3D.update();
  if (window.H15_NB) window.H15_NB.tabel(window.H15_NB.van(p));
}
function keep(all = true) {
  window.H15_3D.update();
  try { localStorage.setItem(selKey(), JSON.stringify([...sel])); } catch (e) { /* private mode */ }
  if (all || $('alleensel').checked) refresh(); else { $('getoond15').textContent = $('getoond15').textContent.replace(/[\d.]+ aangevinkt/, int(sel.size) + ' aangevinkt'); $('selcsv').disabled = $('selids').disabled = $('selwis').disabled = !sel.size; }
  if (cur) $('kiescase').textContent = sel.has(cur.id) ? 'Uit selectie halen' : 'Aan selectie toevoegen';
}
function exportCsv() {
  const pts = POINTS.map(p => p[0]).concat(sim?Object.keys(arms):[]), q = v => /[",\n]/.test(v = String(v ?? '')) ? `"${v.replace(/"/g, '""')}"` : v;
  const head = ['case_id', 'split', 'log', 'shard', 'metric_key', 'formule', 'massa', 'spectra', 'adducten', ...pts.map(p => 'rang ' + p), 'in_pool', 'poolrang_e5', 'poolgrootte', 'run', 'run_status', 'stand_logs', 'test_sha256'];
  const body = ROWS.filter(r => sel.has(r.id)).map(r => [r.id, r.b, LEVEL[r.lvl], 'shard_' + r.sh, r.k, r.f, r.m, r.sp.map(s => s[0]).join(' '), [...new Set(r.sp.map(s => s[1]))].join(' '),
    ...pts.map(p => p in r.rk ? r.rk[p] ?? 'niet in top-25' : ''), r.pool[0], r.pool[1], r.pool[2], META.run.name, META.run.status, META.made, META.set.test_sha256]);
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob(['﻿' + [head, ...body].map(r => r.map(q).join(',')).join('\r\n')], {type: 'text/csv'}));
  a.download = `casmi26_${META.set.naam}_${META.run.name}_${bad() ? 'ONGELDIG_' : ''}selectie_${sel.size}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}

// ---------- walkthrough ----------
function hop(d) {
  if (!shown.length) return;
  const i = cur ? shown.findIndex(r => r.id === cur.id) : -1;
  open(shown[(i + d + shown.length) % shown.length].id);
}
async function readCase(id){
  const i=ROWS.findIndex(r=>r.id===id); if(i<0)return null;
  const n = String(Math.floor(i / META.per_file)).padStart(3, '0');
  if (!chunks[n]) await addScript(`${BASE}cases/${n}.js?v=${encodeURIComponent(META.made)}`); const c = (await chunks[n])[i % META.per_file]; if (window.H15_NB && NBS.length) await window.H15_NB.vul(c); return c;
}
async function open(id, scroll) {
  const i = ROWS.findIndex(r => r.id === id);
  if (i < 0) { $('stapinhoud').innerHTML = `<p>Case ${esc(id)} bestaat niet. Gebruik ${ROWS[0].id} tot en met ${ROWS[ROWS.length - 1].id}.</p>`; return; }
  try { cur = await readCase(id); }
  catch (e) { $('stapinhoud').innerHTML = `<p>De casusgegevens zijn niet geladen: ${esc(e.message)}. Draai <code>testcases15k/bouw/ververs.sh</code> en herlaad de pagina.</p>`; return; }
  cur.row = ROWS[i]; picked = null;
  $('caseid').value = id; $('kiescase').textContent = sel.has(id) ? 'Uit selectie halen' : 'Aan selectie toevoegen';
  refresh(); render();
  if (scroll) $('loop').scrollIntoView({behavior: 'smooth'});
}
const punt = () => (MODES.includes(view) && window.H15_VGL && window.H15_VGL.point()) || $('punt').value;      // in the comparison: model B
const ver = () => { const v = baseOf(punt()); return cur.r[v] ? v : Object.keys(cur.r)[0]; };
const mainList = () => { const p = punt().replace(' + JEV', ''); return cur.l[p] ? p : [...VERS, 'production', 'Stage 5'].find(x => cur.l[x]); };
const isTruth = (k, list) => { const n = cur.rk[list]; return n ? cur.l[list][n - 1] === k : false; };
const anyTruth = k => Object.keys(cur.l).some(l => isTruth(k, l));

function drawMol(d) {
  if (!d) return '<p class="muted">Geen tekening.</p>';
  const [A, B] = d.split(';'), at = A.split('|').map(s => { const [x, y, l] = s.split(' '); return {x: +x, y: +y, l: l || '', n: []}; });
  const bo = B ? B.split('|').map(s => s.split(' ').map(Number)) : [];
  bo.forEach(([a, b]) => { at[a].n.push(b); at[b].n.push(a); });
  const xs = at.map(a => a.x), ys = at.map(a => a.y), x0 = Math.min(...xs) - 22, y0 = Math.min(...ys) - 16, w = Math.max(...xs) - x0 + 22, h = Math.max(...ys) - y0 + 16;
  let o = '';
  for (const [a, b, n] of bo) {
    const p = at[a], q = at[b], L = Math.hypot(q.x - p.x, q.y - p.y) || 1, ux = (q.x - p.x) / L, uy = (q.y - p.y) / L, g = 8.5;
    const s = [p.x + (p.l ? ux * g : 0), p.y + (p.l ? uy * g : 0)], e = [q.x - (q.l ? ux * g : 0), q.y - (q.l ? uy * g : 0)];
    const line = (k, c = 0) => `<line x1="${s[0] - uy * k + ux * c}" y1="${s[1] + ux * k + uy * c}" x2="${e[0] - uy * k - ux * c}" y2="${e[1] + ux * k - uy * c}"/>`;
    if (n === 2) {   // second line on the side of the other neighbours; centred for terminal double bonds
      let side = 0;
      for (const [i, j] of [[a, b], [b, a]]) for (const k of at[i].n) if (k !== j) side += Math.sign(-uy * (at[k].x - p.x) + ux * (at[k].y - p.y));
      o += at[a].n.length === 1 || at[b].n.length === 1 ? line(1.9) + line(-1.9) : line(0) + line(side < 0 ? -4.2 : 4.2, 3.5);
    } else o += n === 3 ? line(0) + line(3.4) + line(-3.4) : line(0);
  }
  for (const a of at) if (a.l) {   // hydrogens go to the side without a bond: right, left, else above or below the atom
    const m = a.l.match(/^(\d*)([A-Z][a-z]?)(H\d*)?(\d*[+-])?$/) || [0, '', a.l, '', ''], dirs = a.n.map(k => at[k]).map(q => [(q.x - a.x) / (Math.hypot(q.x - a.x, q.y - a.y) || 1), q.y - a.y]);
    const core = m[1] + m[2], sub = m[3] && m[3].length > 1 ? `<tspan dy="3" font-size="8">${m[3].slice(1)}</tspan>` : '', H = m[3] ? 'H' + sub : '', back = sub ? '<tspan dy="-3">​</tspan>' : '';
    const ch = m[4] ? `<tspan dy="-5" font-size="9">${m[4].replace('-', '−')}</tspan>` : '', right = dirs.some(d => d[0] > .5), leftB = dirs.some(d => d[0] < -.5);
    const txt = (x, y, anchor, s) => `<text x="${x}" y="${y}" text-anchor="${anchor}">${s}</text>`;
    if (!H || !right) o += txt(a.x - 4.5, a.y + 4.4, 'start', core + H + back + ch);
    else if (!leftB) o += txt(a.x + 4.5, a.y + 4.4, 'end', H + back + core + ch);
    else o += txt(a.x - 4.5, a.y + 4.4, 'start', core + ch) + txt(a.x - 4.5, a.y + (dirs.reduce((s, d) => s + d[1], 0) > 0 ? -7 : 16.5), 'start', H);
  }
  return `<svg viewBox="${x0} ${y0} ${w} ${h}" role="img" aria-label="Structuurformule"><g stroke="#183143" stroke-width="1.5" stroke-linecap="round">${o.replace(/<text.*?<\/text>/g, '')}</g><g font-family="Arial" font-size="12.5" fill="#183143">${(o.match(/<text.*?<\/text>/g) || []).join('')}</g></svg>`;
}
function mols() {
  const L = mainList(), k = picked || (L && cur.l[L][0]), c = k && cur.c[k], n = L && k ? cur.l[L].indexOf(k) + 1 : 0;
  $('mols').innerHTML = `<div class="mol"><strong>Waarheid</strong> ${cur.z ? `<span class="muted">${num(cur.t.m, 4)} Da</span><p class="muted">De structuur blijft dicht tot de eindkeuze.</p>` : `<span class="muted">${esc(cur.t.f)} · ${num(cur.t.m, 4)} Da · ${esc(cur.t.k)}</span>${drawMol(cur.t.d)}<code>${esc(cur.t.s)}</code>`}</div>
<div class="mol">${c ? `<strong>${n ? `Kandidaat op rang ${n}` : 'Kandidaat'}</strong> <span class="muted">${esc(c.f)} · ${num(c.m, 4)} Da · ${esc(k)}${anyTruth(k) ? ' · dit is de waarheid' : ''}</span>${drawMol(c.d)}<code>${esc(c.s)}</code>` : `<strong>Kandidaat</strong><p class="muted">${cur.z ? 'De kandidaten blijven dicht tot de eindkeuze.' : 'Nog geen kandidatenlijst voor deze case.'}</p>`}</div>`;
}
const table = (head, rows) => `<div class="table"><table><thead><tr>${head.map(h => `<th${h[0] === '#' ? ' class="num"' : ''}>${esc(h.replace(/^#/, ''))}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`;
const tr = (cells, head, k, list) => `<tr${k ? ` data-k="${esc(k)}" tabindex="0"` : ''} class="${k && (list ? isTruth(k, list) : anyTruth(k)) ? 'truth' : ''}${k && k === picked ? ' pickd' : ''}">${cells.map((c, i) => `<td${head[i][0] === '#' ? ' class="num"' : ''}>${c}</td>`).join('')}</tr>`;
const wait = what => { if (cur.z) return '<p class="warn">Deze case blijft dicht tot de eindkeuze. De uitkomst staat daarom niet in deze pagina.</p>'; const s = shardOf(cur.row); return `<p class="warn">${what} Deze case zit in ${s.shard}: ${s.status === 'loopt' ? `bezig, ${s.done} van ${s.n} moleculen door Stage 5` : s.status}.${s.status === 'klaar' && !Object.keys(cur.r).length ? ' De JEV-stap moet nog over deze shard draaien.' : ''}</p>`; };
const full = () => Object.keys(cur.r).length > 0;
const rowKeys = list => cur.l[list].map((k, i) => [k, i + 1]);

const STEPS = [
 ['Herkomst en masker', 'Stage 0–3', ['0_', '1_', '1z', '2_', '3_'], () => 1, () => {
   const s = shardOf(cur.row);
   return `<p>Legt vast welke bronnen de notebook gebruikt en controleert elk bestand met sha256. Voor testset ${esc(META.set.naam)} zijn de antwoorden eerst uit de bibliotheken gehaald.</p>` + table(['Gegeven', 'Waarde'], [['Split van de identiteit', cur.b], ['Shard', `${s.shard}, ${s.n} moleculen`], ['Notebook', s.nb ? `${s.run}, sha256 ${s.nb}` : s.run], ...Object.entries(cur.prov || {'Spectrabibliotheken en referentiecatalogus': 'gemaskeerd', 'PubChem-laag, NP-expansie en modelgewichten': 'niet gemaskeerd'})].map(x => `<tr><td>${esc(x[0])}</td><td>${esc(x[1])}</td></tr>`));
 }],
 ['Invoer', 'Stage 4', ['4_', 'inputs'], () => 1, () => `<p>De gemeten spectra: het enige wat de notebook van deze case ziet. De grafiek toont hoogstens de 40 sterkste pieken.</p>` + cur.sp.map(spectrum).join('') + (full() ? '<p><span class="key"><i style="background:#086c66"></i>verklaard door de formule van de waarheid</span><span class="key"><i style="background:#8b9aa3"></i>niet verklaard of niet bij de 10 sterkste</span></p>' : '')],
 ['Kandidaten en E5', 'Stage 5', ['expansion', 'library_hybrid', 'csi_', 'candidates', 'fpnet', 'h2e', 'e5', 'bio5_', 'done', '5_'], () => cur.l['Stage 5'] || full() ? 1 : 0, () => {
   let h = '<p>Zoekt kandidaten binnen het massavenster en rangschikt ze met de E5-blend van voorgetrainde modellen.</p>';
   if (full()) {
     const p = cur.pool, H = ['Model', 'Rol', '#Rang waarheid', '#Score waarheid', '#Hoogste score', 'Waarheid in training?'], X = {yes: 'ja', no: 'nee', presumed: 'vermoedelijk', unknown: 'onbekend', masked: 'gemaskeerd'};
     h += `<p>${p.in_pool ? `De waarheid staat op rang <b>${int(p.pool_rank_e5)}</b> van ${int(p.pool_size)} kandidaten volgens E5.` : `De waarheid zit <b>niet</b> in de pool van ${int(p.pool_size)} kandidaten. Geen enkele ranker kan deze case nog goed krijgen.`}</p>` + table(H, cur.models.map(m => tr([esc(m.model), esc(m.role), m.truth_rank ? int(m.truth_rank) : '–', num(m.truth_score), num(m.top1_score), X[m.exposure] || esc(m.exposure)], H)));
   }
   if (cur.l['Stage 5']) h += `<h4>Voorlopige top-25 na Stage 5</h4>` + listTable('Stage 5');
   return h + (full() || cur.l['Stage 5'] ? '' : wait('De kandidatenlijst is nog niet gelogd.'));
 }],
 ['Bewijskanalen', 'Stage 6–10', ['6_', '7_', '8_', '8b', '9_', '10_'], () => full() ? 1 : 0, () => {
   let h = '<p>Voegt per kandidaat bewijs toe: buurspectra, formule, stabiliteit, consensus en BIO5. Stage 8 wordt overgeslagen (gewicht 0); 8b en 9 zijn op 10-12 verwijderd. V39cu berekent deze kanalen ook, maar geeft ze gewicht 0.</p>';
   if (!full()) return h + wait('De kanalen per kandidaat zijn nog niet gelogd.');
   const L = ver(), ev = [...new Set(cur.l[L].flatMap(k => Object.keys(cur.c[k].ch || {})))].filter(c => c.startsWith('ev_') && cur.l[L].some(k => cur.c[k].ch?.[c]));
   const H = ['#Rang', 'Kandidaat', ...ev.map(c => '#' + c.slice(3))];
   return h + (ev.length ? `<p>Kanalen die voor deze case overal nul of leeg zijn, staan er niet bij.</p>` + table(H, rowKeys(L).map(([k, i]) => tr([i, esc(k), ...ev.map(c => num(cur.c[k].ch?.[c]))], H, k, L))) : '<p>Alle bewijskanalen zijn voor deze kandidaten nul of leeg.</p>');
 }],
 ['Zoo-herranking', 'Stage 10c', ['10c'], () => full() ? 1 : 0, () => {
   let h = '<p>Een xgboost-ranker (Z3/A2) geeft alle kandidaten van de case een nieuwe score. V39cp en V39cq gebruiken die; V39co en V39cu hebben deze stap niet.</p>';
   if (!full()) return h + wait('De zoo-scores zijn nog niet gelogd.');
   const L = ver(), H = ['#Rang', 'Kandidaat', 'Formule', '#Zoo-rang', '#Zoo-score', '#E5-score'];
   return h + table(H, rowKeys(L).map(([k, i]) => { const c = cur.c[k]; return tr([i, esc(k), esc(c.f), c.zr ?? '–', num(c.zs), num(c.ch?._e5)], H, k, L); }));
 }],
 ['Eindlijst', 'Stage 11', ['11_'], () => cur.l.V39cp ? 1 : 0, () => {
   let h = '<p>Stelt de top-25 samen. V39co mengt de E5-volgorde met de bewijskanalen en kan rang 1 wisselen. V39cp laat de zoo-ranker de rest herschikken en houdt rang 1 vast; V39cq laat ook rang 1 door de zoo bepalen. V39cu houdt de E5-volgorde. V39da mengt daar de ranker Z5c bij; V39db en V39dc voegen zelf gemaakte stoffen toe.</p>';
   if (!cur.l.V39cp) return h + wait('De eindlijst bestaat nog niet.');
   const L = mainList() === 'Stage 5' ? 'V39cp' : mainList(), at = (l, k) => { const i = (cur.l[l] || []).indexOf(k); return i < 0 ? '–' : i + 1; }, C = ['production', ...VERS, ...NBS].filter(l => cur.l[l]), nw = cur.l[L].some(k => cur.c[k].mk), H = ['Kandidaat', 'Formule', ...(nw ? ['Zelf gemaakt'] : []), ...C.map(l => '#' + (l === 'production' ? 'V39co' : l))];
   const keys = view === 'vergelijk' ? [...new Set([window.H15_VGL.point(0), window.H15_VGL.point(1)].flatMap(p => cur.l[p.replace(' + JEV', '')] || []))] : cur.l[L];
   return h + (view === 'vergelijk' ? '<p>Alle kandidaten uit de top-25 van model A of B.</p>' : '') + table(H, keys.map(k => tr([esc(k), esc(cur.c[k].f), ...(nw ? [cur.c[k].mk ? 'ja: ' + esc(cur.c[k].mk) : ''] : []), ...C.map(l => at(l, k))], H, k)));
 }],
 ['JEV-regels', 'constructor', [], () => full() ? 1 : 0, () => {
   let h = '<p>Toetst elke kandidaat aan vaste regels uit chemie en fysica. Geen regel verwijdert een kandidaat: DEMOTE zet hem onderaan, SOFT geeft een kenmerk aan de ranker, FLAG en INFO markeren alleen.</p>';
   if (!full()) return h + wait('De regeluitkomsten zijn nog niet gelogd.') + (META.rules.length ? '<h4>Actieve regels</h4>' + table(['Regel', 'Actie', 'Invoer', 'Tolerantie'], META.rules.map(r => `<tr><td>${esc(r.id)}<br><span class="muted">${esc(r.doc)}</span></td><td>${r.action}</td><td>${esc(r.inputs)}</td><td>${esc(r.tolerance)}</td></tr>`)) : '');
   const L = ver(), k = picked && cur.c[picked].ru ? picked : cur.l[L][0], tk = cur.l[L].find(x => isTruth(x, L)), spec = Object.fromEntries(META.rules.map(r => [r.id, r]));
   const T = tk && tk !== k ? Object.fromEntries(cur.c[tk].ru.map(r => [r[0], r])) : null, res = r => r ? `${r[1] ? 'voldoet' : '<b>voldoet niet</b>'}${r[2] == null ? '' : ` (${num(r[2])})`}<br><span class="muted">${esc(r[4])}</span>` : '–';
   h += `<h4>Regels voor rang ${cur.l[L].indexOf(k) + 1}${T ? ' naast de waarheid' : isTruth(k, L) ? ' (de waarheid)' : ''}</h4>` + table(['Regel', 'Actie', 'Tolerantie', 'Deze kandidaat', ...(T ? ['Waarheid'] : [])], cur.c[k].ru.map(r => `<tr><td>${esc(r[0])}</td><td>${esc(spec[r[0]]?.action || '')}</td><td>${esc(spec[r[0]]?.tolerance || '')}</td><td>${res(r)}</td>${T ? `<td>${res(T[r[0]])}</td>` : ''}</tr>`));
   const H = ['#Rang', 'Kandidaat', 'Demote', 'Reden'];
   return h + '<h4>Alle kandidaten</h4>' + table(H, rowKeys(L).map(([x, i]) => tr([i, esc(x), cur.c[x].dem ? 'ja' : 'nee', esc(cur.c[x].why)], H, x, L)));
 }],
 ['JEV-ranker', 'herschikking', [], () => full() ? 1 : 0, () => {
   let h = '<p>Herschikt de eindlijst met de gewogen regelkenmerken. De gewichten zijn out-of-fold bepaald: deze case zat niet in de fold waarop ze zijn gefit.</p>';
   if (!full()) return h + wait('De JEV-volgorde is nog niet gelogd.');
   const L = ver(), r = cur.r[L], j = r.jr || {}, w = Object.entries(j.weights || {}), H = ['#JEV-rang', '#Rang ervoor', 'Kandidaat', '#JEV-score', ...w.map(x => '#' + x[0].slice(2))];
   const t = x => x ?? 'niet in top-25';
   return h + `<p>Waarheid: van <b>${t(j.truth_rank_before)}</b> naar <b>${t(j.truth_rank_after)}</b> (fold ${j.fold}).${META.records.some(x => x.voorlopig) ? ` Voorlopig: de gewichten zijn gefit op ${int(META.records.reduce((a, x) => Math.max(a, x.cases), 0))} cases.` : ''}</p>` + table(['Kenmerk', '#Gewicht'], w.map(x => `<tr><td>${esc(x[0])}</td><td class="num">${num(x[1])}</td></tr>`)) +
     table(H, cur.l[L].map((k, i) => [k, i + 1, r.js[k]]).sort((a, b) => a[2][1] - b[2][1]).map(([k, i, s]) => tr([s[1], i, esc(k), num(s[2]), ...w.map(x => num(cur.c[k].jf?.[x[0]]))], H, k, L)));
 }],
 ['Uitkomst', 'score en verklaring', [], () => Object.keys(cur.rk).length ? 1 : 0, () => {
   const P = ['Stage 5', 'production', ...VERS.flatMap(v => [v, v + ' + JEV']), ...NBS].filter(p => p in cur.rk).map(p => POINTS.find(x => x[0] === p)), H = ['Meetpunt', '#Rang waarheid', '#MRR@25'];
   let h = '<p>Waar de waarheid is geëindigd, per meetpunt.</p>' + (P.length ? table(H, P.map(([p, t]) => tr([esc(t), rankTxt(cur.rk, p), num(cur.rk[p] ? 1 / cur.rk[p] : 0)], H))) : wait('Er is nog geen uitkomst.'));
   if (!full()) return h + (P.length ? wait('Dit is nog niet de eindscore met JEV-log.') : '');
   const L = ver(), r = cur.r[L], S = ['Spectrum', '#m/z', '#Intensiteit', 'Ion uit de waarheid', '#ppm', 'Ion uit rang 1', '#ppm'], m = cur.rk[L] ? 1 / cur.rk[L] : 0;
   h += `<h4>Waarom deze rang (${L})</h4><ul>${r.why.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` + (r.ch ? `<p>Zekerheid van de keuze: ${num(r.ch.value)} (${esc(r.ch.basis)}), marge tot rang 2: ${num(r.ch.margin)}${r.ch.abstain ? '. Onder de drempel: JEV onthoudt zich.' : '.'}</p>` : '');
   return h + '<h4>Sterkste pieken en hun verklaring</h4>' + table(S, r.pk.map(p => tr([esc(p.spectrum_id), num(p.mz, 4), num(p.intensity), esc(p.truth_ion || '–'), num(p.truth_ppm, 1), esc(p.top1_ion || '–'), num(p.top1_ppm, 1)], S))) +
     `<p class="small muted">${r.pdf ? `Case-PDF op node2: <code>${esc(r.pdf)}</code>` : 'Voor deze case is nog geen PDF gemaakt.'}</p>`;
 }]];

function listTable(L) {
  const H = ['#Rang', 'Kandidaat', 'Formule', '#Massa (Da)', 'SMILES'];
  return table(H, rowKeys(L).map(([k, i]) => tr([i, esc(k), esc(cur.c[k].f), num(cur.c[k].m, 4), `<code>${esc(cur.c[k].s)}</code>`], H, k, L)));
}
function spectrum(s) {
  const W = 820, H = 190, l = 38, b = 24, t = 16, hi = Math.max(s.pm, ...s.pk.map(p => p[0])) * 1.03, x = m => l + m / hi * (W - l - 8), y = i => H - b - i / mx * (H - b - t), mx = Math.max(...s.pk.map(p => p[1])) || 1;
  const ex = {}; if (full()) for (const p of cur.r[ver()].pk) if (p.spectrum_id === s.id) ex[p.mz.toFixed(4)] = p;
  const step = [10, 20, 50, 100, 200, 500].find(q => hi / q <= 9) || 500, ticks = []; for (let m = 0; m < hi; m += step) ticks.push(m);
  const strong = s.pk.slice().sort((a, c) => c[1] - a[1]), lab = [];
  for (const p of strong) if (lab.length < 5 && lab.every(q => Math.abs(x(q[0]) - x(p[0])) > 52)) lab.push(p);
  return `<h4>${esc(s.id)} · ${esc(s.a)} · ${ce(s.ce)} eV · precursor ${num(s.pm, 4)}</h4><div class="spec"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Spectrum ${esc(s.id)}"><g font-family="Arial" font-size="11" fill="#4f6573">${ticks.map(m => `<text x="${x(m)}" y="${H - 7}" text-anchor="middle">${m}</text>`).join('')}<text x="${l - 5}" y="${t + 4}" text-anchor="end">100%</text><text x="${l - 5}" y="${H - b}" text-anchor="end">0</text></g><line x1="${l}" x2="${W - 8}" y1="${H - b}" y2="${H - b}" stroke="#d1e2e4"/><line x1="${x(s.pm)}" x2="${x(s.pm)}" y1="${t}" y2="${H - b}" stroke="#bc6e20" stroke-dasharray="3 3"/>${s.pk.map(p => { const e = ex[p[0].toFixed(4)], o = e && e.truth_ion; return `<line x1="${x(p[0])}" x2="${x(p[0])}" y1="${H - b}" y2="${y(p[1])}" stroke="${full() && !o ? '#8b9aa3' : '#086c66'}" stroke-width="2"/><rect x="${x(p[0]) - 5}" y="${t}" width="10" height="${H - b - t}" fill="transparent" data-tip="m/z ${num(p[0], 4)} · ${num(p[1] / mx * 100, 1)}%${o ? ` · ${esc(o)}` : ''}"/>`; }).join('')}<g font-family="Arial" font-size="11" fill="#183143">${lab.map(p => `<text x="${x(p[0])}" y="${y(p[1]) - 4}" text-anchor="middle">${num(p[0], 2)}</text>`).join('')}</g></svg></div>
<details><summary>${s.pk.length} van ${s.n} pieken als tabel</summary>${table(['#m/z', '#Intensiteit'], s.pk.map(p => `<tr><td class="num">${num(p[0], 4)}</td><td class="num">${num(p[1], 4)}</td></tr>`))}</details>`;
}
function render() {
  const s = STEPS[step], log = shardOf(cur.row).log.filter(l => s[2].some(p => l[0].startsWith(p)));
  mols();
  $('stappen').innerHTML = STEPS.map((x, i) => `<li><button type="button" data-step="${i}"${i === step ? ' aria-current="step"' : ''}>${i + 1}. ${x[0]}<small>${x[1]} · ${x[3]() ? 'gelogd' : cur.z ? 'dicht' : 'wacht op run'}</small></button></li>`).join('');
  $('stapinhoud').innerHTML = `<h3>${step + 1}. ${s[0]}</h3>${bad() && step !== 1 ? '<p class="warn bad">Uit de ongeldige run: gebruik dit om de stappen te bekijken, niet om te meten.</p>' : ''}${NBS.includes(punt()) && [3, 4, 6, 7].includes(step) ? `<p class="warn">Deze details zijn gelogd voor V39cp. ${esc(punt())} rekent stage 0–5 gelijk, maar heeft een eigen ranker; zijn eindlijst staat bij stap 6 en 9.</p>` : ''}${s[4]()}${log.length ? `<details><summary>Notebooklog van ${shardOf(cur.row).shard} (geldt voor de hele shard)</summary>${log.map(l => `<pre><b>${esc(l[0])}</b> ${esc(l[1])}</pre>`).join('')}</details>` : ''}<div class="bar"><button type="button" class="btn" data-step="${step - 1}"${step ? '' : ' disabled'}>Vorige stap</button><button type="button" class="btn" data-step="${step + 1}"${step < STEPS.length - 1 ? '' : ' disabled'}>Volgende stap</button></div>`;
  if(!MODES.includes(view)&&sim&&Object.hasOwn(arms,punt())){
    $('mols').innerHTML=simCard(punt());
  }
  hash();
  if (window.H15_NB) { const q = keysOf(), v = q.notebook; window.H15_NB.knop(q, v, step, `${v || q.punt || q.sim || ''} · ${cur.id} · stap ${step + 1}`); }
}
$('loop').addEventListener('click', e => {
  const b = e.target.closest('[data-step]'), k = e.target.closest('tr[data-k]');
  if (b && cur) { step = +b.dataset.step; render(); }
  else if (k) { const t = k.closest('.table').scrollTop; picked = k.dataset.k; render(); const n = document.querySelector('tr.pickd'); if (n) n.closest('.table').scrollTop = t; }
});
$('loop').addEventListener('keydown', e => { const k = e.key === 'Enter' && e.target.closest('tr[data-k]'); if (k) { picked = k.dataset.k; render(); } });
const tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true; document.body.append(tip);
document.addEventListener('pointermove', e => { const t = e.target.dataset && e.target.dataset.tip; tip.hidden = !t; if (t) { tip.textContent = t; tip.style.left = Math.min(e.clientX + 12, innerWidth - 290) + 'px'; tip.style.top = e.clientY + 14 + 'px'; } });

addScript(BASE + 'index.js?t=' + Date.now()).catch(() => { $('getoond15').textContent = 'De gegevens van de testset ontbreken. Draai testcases15k/bouw/ververs.sh en herlaad de pagina.'; });
})();
