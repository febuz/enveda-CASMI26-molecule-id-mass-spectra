// Sections "Data en notebooks" and "Kennisgrafen" in 00_index.html. Self-contained: adds its own navigation and sections, touches nothing of app.js.
// Data: testcases15k/kennis/*.js, built by bouw/bouw_kennis.py. Everything runs in the page; no server and no network calls.
(() => {
const BASE = 'testcases15k/kennis/', D = {}, wacht = {};
const $ = (q, o = document) => o.querySelector(q), $$ = (q, o = document) => [...o.querySelectorAll(q)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const int = x => Number(x).toLocaleString('nl-NL'), dec = (x, d = 3) => Number(x).toLocaleString('nl-NL', {maximumFractionDigits: d});
const sc = x => Number(x).toLocaleString('nl-NL', {minimumFractionDigits: 3, maximumFractionDigits: 3});
const mb = x => x == null ? '–' : x >= 1000 ? dec(x / 1000, 1) + ' GB' : x < .05 ? '< 0,1 MB' : dec(x, 1) + ' MB';
const dag = d => d ? d.slice(8, 10) + '-' + d.slice(5, 7) : '–';
const norm = s => String(s ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
window.KENNIS_DATA = async (n, b64) => {
  const b = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  D[n] = JSON.parse(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).text()); wacht[n].ok(D[n]);
};
function laad(n) {
  if (!wacht[n]) {
    const w = wacht[n] = {}; w.p = new Promise((ok, no) => { w.ok = ok; w.no = no; });
    const s = document.createElement('script'); s.src = BASE + n + '.js'; s.onerror = () => w.no(new Error(n + '.js ontbreekt; draai bouw/bouw_kennis.py')); document.head.append(s);
  }
  return wacht[n].p;
}
const start = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));   // read before app.js rewrites the hash
const st = {deel: ['data', 'grafen'].includes(start.kennis) ? start.kennis : '', sub: start.sub || 'bronnen', ds: start.ds || null, nb: start.nb || null, tabel: start.tabel || null, graaf: start.graaf || 'lightrag', knoop: start.knoop || null, geval: start.geval || null};

// ---------- frame ----------
const main = $('main'), mrr = $('nav[aria-label="MRR-klassen"]');
const stijl = document.createElement('style'); stijl.textContent = 'main.kennismodus #h15,main.kennismodus #c455,main.kennismodus>nav[aria-label="MRR-klassen"]{display:none!important}'; document.head.append(stijl);
const nav = document.createElement('nav'); nav.className = 'hoofdnav'; nav.setAttribute('aria-label', 'Onderdelen');
nav.innerHTML = [['', 'Testcases'], ['data', 'Data en notebooks'], ['grafen', 'Kennisgrafen']].map(([k, t]) => `<button type="button" data-deel="${k}">${t}</button>`).join('');
mrr.before(nav);
const S = document.createElement('div'); S.innerHTML = `
<section id="kdata" class="kennis" hidden aria-label="Data en notebooks"><h2>Data en notebooks</h2><p class="muted" id="kintro">Gegevens laden…</p>
<div class="ktabs" role="tablist" id="ksub">${[['bronnen', 'Datasets en notebooks'], ['model', 'Datamodel'], ['woorden', 'Data glossary'], ['tijden', 'Looptijden']].map(([k, t]) => `<button type="button" role="tab" data-sub="${k}">${t}</button>`).join('')}</div>
<div id="kbronnen"></div><div id="kmodel" hidden></div><div id="kwoorden" hidden></div><div id="ktijden" hidden></div></section>
<section id="kgrafen" class="kennis" hidden aria-label="Kennisgrafen"><h2>Kennisgrafen</h2>
<p class="muted">Verken de projectgrafen of bekijk het MOLGANG-universum met 100.000 categoriebladen in 3D.</p>
<div class="ktabs" role="tablist" id="kgtabs">${[['moleculen', 'Moleculen'], ['lightrag', 'LightRAG'], ['gitnexus', 'GitNexus'], ['codegraph', 'CodeGraph'], ['chemfield', 'ChemField'], ['molgang', 'MOLGANG · Verwantschap']].map(([k, t]) => `<button type="button" role="tab" data-graaf="${k}">${t}</button>`).join('')}</div>
<div id="mgbar" class="bar" hidden><button type="button" class="btn" id="mgopen">3D · PCA · t-SNE</button><button type="button" class="btn" id="mgexample">Volg U5K_0007</button><span class="muted">Zoek op notebook, testcase, blad of molecuul.</span></div>
<div id="evbar" class="bar" hidden><strong>Bewijsgraaf</strong>
<button class="btn" data-ev="jev">JEV · CPMG</button><button class="btn" data-ev="val">Val-immonium</button>
<button class="btn" data-ev="spectra">MS/MS</button><button class="btn" data-ev="model">FPNet</button>
<button class="btn" data-ev="vote">vBank · concept</button><span class="muted">Lokale analyse · geen actieve stemming</span></div>
<dialog id="mgview" aria-label="MOLGANG en verwantschap">
<div class="bar"><strong>MOLGANG · 3D / PCA / t-SNE</strong><a id="mgsource" href="../../../verwantschap_20261212/verwantschap.html" target="_blank" rel="noopener">Open in nieuw tabblad ↗</a>
<button type="button" class="btn" id="mgclose">Terug naar CodeGraph</button></div>
<div id="mgframe"></div></dialog>
<div id="kgclassic">
<p id="kguitleg"></p><div id="kvraag" hidden></div><div id="kgeval" hidden></div>
<div class="kf"><label>Zoek een punt<input id="kgzoek" type="search" autocomplete="off" placeholder="Naam, versie, functie of bron"></label><label>Aantal buren in beeld<select id="kgmax"><option>30</option><option selected>60</option><option>120</option></select></label><label>Diepte<select id="kgdiep"><option value="1">Directe buren</option><option value="2">Twee stappen</option></select></label></div>
<div id="kgtreffers" class="chips"></div>
<div class="bar"><button type="button" class="btn" id="kgover">Overzicht</button><button type="button" class="btn" id="kgterug" disabled>Vorige</button><button type="button" class="btn" id="kguit" aria-label="Zoom uit">−</button><button type="button" class="btn" id="kgin" aria-label="Zoom in">+</button><button type="button" class="btn" id="kgpas">Alles in beeld</button></div>
<section hidden id="smilePanel" style="border:1px solid #9bc9bf;border-left:5px solid #167668;border-radius:10px;padding:12px 16px;margin:12px 0;background:#f6fcfb;color:#213e44;overflow-wrap:anywhere;max-height:340px;overflow:auto"></section><div class="graafdeel"><div><div class="doek"><canvas id="kdoek" tabindex="0" aria-label="Graaf. Dezelfde verbanden staan als lijst in het paneel ernaast."></canvas><span class="stand" id="kgstand"></span></div><div class="klegenda" id="kglegenda"></div></div><div class="kaart zij" id="kgkaart"></div></div></div></section>`;
mrr.before(...S.children);
const mg = $('#mgview');
function showUniverse(overlay) {
  if(mg.open && overlay) { mg.scrollIntoView({block:'start'}); return; }
  if (!mg.open) {
    if (overlay) mg.showModal(); else mg.show();
  }
  if (!$('#mgframe iframe')) {
    const frame = document.createElement('iframe');
    frame.title = 'Verwantschap van 100.000 cat27-bladen, moleculen en notebooks';
    const leaf=g?.n[gekozen]?.[2].leaf;
    frame.src = $('#mgsource').href + (leaf==null?'#merged':'#merged='+leaf);
    frame.allowFullscreen = true;
    $('#mgframe').append(frame);
  }
}
function hideUniverse() {
  if (mg.open) mg.close();
  $('#mgframe').replaceChildren();
}
$('#mgopen').onclick = () => showUniverse(true);
$('#mgexample').onclick = () => {if(g?.universe)kies(g.universe.cases[0]);};
function sendLeaf(i){
  $('#mgframe iframe')?.contentWindow?.postMessage({type:'select-leaf',leaf:g?.n[i]?.[2].leaf??-1},'*');
}
window.addEventListener('message',e=>{
  if(!g?.universe || e.source!==$('#mgframe iframe')?.contentWindow)return;
  if(e.data?.type==='maps-ready'){sendLeaf(gekozen);return;}
  if(!['molgang-leaf','map-change'].includes(e.data?.type))return;
  const i=e.data.leaf;
  if(!Number.isInteger(i)||i< -1||i>=g.universe.count)return;
  if(e.data.type==='map-change'){
    if(mg.matches(':modal'))return;
    if(i===-1){if(g.n[gekozen]?.[2].leaf!=null)overzicht();}
    else if(g.n[gekozen]?.[2].leaf!==i)kies(g.universe.first+i);
    return;
  }
  if(mg.matches(':modal')) hideUniverse();
  if(i>=0)kies(g.universe.first+i);
  $('#kgclassic').scrollIntoView();
});
$('#mgclose').onclick = () => {
  if (mg.matches(':modal')) hideUniverse();
  else { graaf('codegraph',st.knoop); }
};
mg.addEventListener('close', () => { if (!mg.open) $('#mgframe').replaceChildren(); });

function hash() {
  if (!st.deel) return;
  const p = {kennis: st.deel}; 
  if (st.deel === 'data') { p.sub = st.sub; if (st.ds) p.ds = st.ds; if (st.nb) p.nb = st.nb; if (st.sub === 'model' && st.tabel) p.tabel = st.tabel; } else { p.graaf = st.graaf; if (st.graaf === 'moleculen' && st.geval) p.geval = st.geval; if (st.knoop) p.knoop = st.knoop; }
  try { history.replaceState(null, '', '#' + new URLSearchParams(p)); } catch (e) { /* no history on file:// */ }
}
function deel(k) {
  if (k !== 'grafen') hideUniverse();
  st.deel = k; main.classList.toggle('kennismodus', !!k);
  $$('[data-deel]', nav).forEach(b => b.dataset.deel === k ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  $('#kdata').hidden = k !== 'data'; $('#kgrafen').hidden = k !== 'grafen';
  if (k === 'data') laad('catalogus').then(data).catch(fout); if (k === 'grafen') graaf(st.graaf, st.knoop);
  if (!k && window.H15 && window.H15.cur()) { const a = document.querySelector('[data-view][aria-selected=true],[data-view][aria-pressed=true]'); try { history.replaceState(null, '', '#' + new URLSearchParams({tab: a ? a.dataset.view : 'alle', case: window.H15.cur().id})); } catch (e) { /* file:// */ } if (window.H15_3D && window.H15_3D.draw) window.H15_3D.draw(); window.dispatchEvent(new Event('resize')); }
  hash();
}
const fout = e => { $('#kintro').textContent = e.message; $('#kguitleg').textContent = e.message; };
nav.addEventListener('click', e => { const b = e.target.closest('[data-deel]'); if (b) deel(b.dataset.deel); });

// ---------- data and notebooks ----------
let C, klaar = false;
const vlag = (t, k = '') => `<span class="vlag ${k}">${esc(t)}</span>`;
const zichtvlag = d => vlag(d.zicht, d.zicht === 'Openbaar' && d.wd ? 'rood' : ''), wdvlag = d => d.wd == null ? '<span class="muted">niet getoetst</span>' : d.wd ? vlag('Ja', 'geel') : 'Nee';
const nbnaam = n => (n.v && n.v !== 'TB' ? n.v + ' · ' : '') + n.k.replace(/^casmi26-/, '');
const nblink = n => 'https://www.kaggle.com/code/develuse/' + n.k;
const scoretxt = n => n.b != null ? sc(n.b) : n.s.some(x => x[2] === 'PENDING') ? 'loopt' : '–';
function data() {
  C = D.catalogus;
  if (!klaar) { klaar = true; bouwBronnen(); bouwModel(); bouwWoorden(); bouwTijden(); $('#ksub').addEventListener('click', e => { const b = e.target.closest('[data-sub]'); if (b) sub(b.dataset.sub); }); }
  const own = C.ds.filter(d => d.id.startsWith('develuse/')).length;
  $('#kintro').textContent = `${int(C.nb.length)} notebooks van V12 tot en met V39* en Track B, en ${int(C.ds.length)} bronnen waarvan ${int(own)} eigen. Stand van ${C.nu}.`;
  sub(st.sub);
}
const SUBS = ['bronnen', 'model', 'woorden', 'tijden'];
function sub(k) {
  if (!SUBS.includes(k)) k = 'bronnen';
  st.sub = k; $$('#ksub [data-sub]').forEach(b => b.setAttribute('aria-selected', String(b.dataset.sub === k)));
  for (const x of SUBS) $('#k' + x).hidden = x !== k;
  if (k === 'bronnen') toonBronnen(); if (k === 'model') toonModel(st.tabel || 'spectra_clean'); if (k === 'woorden') toonWoorden(); if (k === 'tijden') toonTijden(); hash();
}
function bouwBronnen() {
  const opt = (f, l) => [...new Set(l)].filter(Boolean).sort((a, b) => a.localeCompare(b, 'nl', {numeric: true})).map(x => `<option>${esc(x)}</option>`).join('');
  $('#kbronnen').innerHTML = `<p>Kies links een dataset om te zien welke notebooks hem gebruiken, of kies rechts een notebook om zijn bronnen te zien.</p>
<div class="kf"><label>Zoek dataset<input id="kzd" type="search" placeholder="Naam, inhoud of kolom"></label><label>Soort<select id="kso"><option value="">Alle soorten</option>${opt('', C.ds.map(d => d.soort))}</select></label>
<label>Zichtbaar op Kaggle<select id="kzi"><option value="">Alles</option>${opt('', C.ds.map(d => d.zicht))}</select></label><label>Bevat wedstrijddata<select id="kwd"><option value="">Alles</option><option value="1">Ja</option><option value="0">Nee</option><option value="x">Niet getoetst</option></select></label>
<label>Zoek notebook<input id="kzn" type="search" placeholder="Versie of naam, bijvoorbeeld V39s"></label><label>Notebooks<select id="kln"><option value="">Alle</option><option value="s">Met officiële score</option><option value="Eigen lijn">Eigen lijn</option><option value="Track B">Track B</option></select></label></div>
<div class="bar"><span id="kkop" class="small" aria-live="polite"></span><span class="grow"></span><button type="button" class="btn" id="kwis">Keuze wissen</button></div>
<div class="duo"><div><div class="table"><table><thead><tr><th>Dataset</th><th>Soort</th><th>Zichtbaar</th><th>Wedstrijddata</th><th class="num">Grootte</th><th class="num">Notebooks</th></tr></thead><tbody id="kds"></tbody></table></div></div>
<div><div class="table"><table><thead><tr><th>Versie</th><th>Notebook</th><th>Datum</th><th class="num">Publieke score</th><th class="num">Bronnen</th></tr></thead><tbody id="knb"></tbody></table></div></div></div>
<div class="duo" style="margin-top:14px"><div class="kaart" id="kdskaart"></div><div class="kaart" id="knbkaart"></div></div>`;
  for (const i of ['kzd', 'kzn']) $('#' + i).addEventListener('input', toonBronnen);
  for (const i of ['kso', 'kzi', 'kwd', 'kln']) $('#' + i).addEventListener('change', toonBronnen);
  $('#kwis').onclick = () => { st.ds = st.nb = null; for (const i of ['kzd', 'kzn', 'kso', 'kzi', 'kwd', 'kln']) $('#' + i).value = ''; toonBronnen(); hash(); };
  $('#kbronnen').addEventListener('click', klik); $('#kbronnen').addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('tr[data-ds],tr[data-nb]')) klik(e); });
}
function klik(e) {
  if (e.target.closest('a')) return;
  const d = e.target.closest('[data-ds]'), n = e.target.closest('[data-nb]'), g = e.target.closest('[data-naar]');
  if (g) { const [x, y] = g.dataset.naar.split('|'); deel('grafen'); graaf(x, y); return; }
  const w = e.target.closest('[data-woord]'); if (w) { $('#kzw') && ($('#kzw').value = w.dataset.woord); sub('woorden'); return; }
  if (d) { if (d.tagName === 'TR' && st.ds === d.dataset.ds && !st.nb) st.ds = null; else { st.ds = d.dataset.ds; if (d.tagName === 'TR' || !d.closest('#knbkaart')) st.nb = null; } } else if (n) { if (n.tagName === 'TR' && st.nb === n.dataset.nb && !st.ds) st.nb = null; else { st.nb = n.dataset.nb; if (n.tagName === 'TR' || !n.closest('#kdskaart')) st.ds = null; } } else return;
  if (st.sub !== 'bronnen') sub('bronnen'); else toonBronnen(); hash();
  if (!e.target.closest('tr')) $('#kbronnen').scrollIntoView({behavior: 'smooth', block: 'start'});
}
function toonBronnen() {
  const v = i => $('#' + i).value, qd = norm(v('kzd')).split(/\s+/).filter(Boolean), qn = norm(v('kzn')).split(/\s+/).filter(Boolean), di = C.ds.findIndex(d => d.id === st.ds), ni = C.nb.findIndex(n => n.k === st.nb), ds = C.ds[di], nb = C.nb[ni];
  const rd = C.ds.map((d, i) => [d, i]).filter(([d, i]) => (!v('kso') || d.soort === v('kso')) && (!v('kzi') || d.zicht === v('kzi')) && (!v('kwd') || (v('kwd') === 'x' ? d.wd == null : d.wd === +v('kwd'))) && (!nb || d.nb.includes(ni)) && qd.every(w => norm([d.id, d.titel, d.wat, ...(d.tab || []).flatMap(t => t.kol.map(k => k[0]))].join(' ')).includes(w))).sort((a, b) => b[0].nb.length - a[0].nb.length || a[0].id.localeCompare(b[0].id));
  const rn = C.nb.map((n, i) => [n, i]).filter(([n, i]) => (!v('kln') || (v('kln') === 's' ? n.b != null : n.lijn === v('kln'))) && (!ds || ds.nb.includes(i)) && qn.every(w => norm(n.v + ' ' + n.k + ' ' + n.s.map(x => x[4]).join(' ')).includes(w)));
  $('#kds').innerHTML = rd.map(([d]) => `<tr tabindex="0" data-ds="${esc(d.id)}" class="${d.id === st.ds ? 'cur' : ''}"><td>${esc(d.id.replace(/^develuse\//, ''))}</td><td>${esc(d.soort)}</td><td>${zichtvlag(d)}</td><td>${wdvlag(d)}</td><td class="num">${mb(d.mb)}</td><td class="num">${d.nb.length}</td></tr>`).join('') || '<tr><td colspan="6" class="empty">Geen dataset past bij deze keuze.</td></tr>';
  $('#knb').innerHTML = rn.map(([n]) => `<tr tabindex="0" data-nb="${esc(n.k)}" class="${n.k === st.nb ? 'cur' : ''}"><td>${esc(n.v === 'TB' ? 'Track B' : n.v)}</td><td><a href="${nblink(n)}" target="_blank" rel="noopener">${esc(n.k)}</a></td><td>${dag(n.d)}</td><td class="num">${scoretxt(n)}</td><td class="num">${n.ok ? n.src.length : 'onbekend'}</td></tr>`).join('') || '<tr><td colspan="5" class="empty">Geen notebook past bij deze keuze.</td></tr>';
  $('#kkop').innerHTML = ds ? `<b>${esc(ds.id)}</b> wordt gebruikt door ${rn.length} ${rn.length === 1 ? 'notebook' : 'notebooks'} in de lijst rechts.` : nb ? `<b>${esc(nb.k)}</b> gebruikt ${nb.src.length} bronnen, plus de wedstrijddata.` : `${rd.length} datasets en ${rn.length} notebooks.`;
  $('#kdskaart').innerHTML = ds ? dskaart(ds) : '<p class="muted">Kies een dataset voor zijn metadata, bestanden en kolommen.</p>';
  $('#knbkaart').innerHTML = nb ? nbkaart(nb) : ds ? `<h3>Gebruikt door</h3><div class="chips">${ds.nb.map(i => nbchip(C.nb[i])).join('') || '<span class="muted">Geen notebook van V12 tot en met V39* of Track B.</span>'}</div>` : '<p class="muted">Kies een notebook voor zijn scores, bronnen en link.</p>';
  if (nb && !ds) $('#kdskaart').innerHTML = `<h3>Bronnen van ${esc(nbnaam(nb))}</h3><div class="chips">${nb.src.map(dschip).join('') || '<span class="muted">Van dit notebook is de bronnenlijst niet bekend.</span>'}</div>`;
}
const nbchip = n => `<button type="button" class="chip${n.lijn === 'Track B' ? ' tb' : ''}" data-nb="${esc(n.k)}">${esc(nbnaam(n))}${n.b != null ? ' · ' + sc(n.b) : ''}</button>`, dschip = s => `<button type="button" class="chip" data-ds="${esc(s)}">${esc(s.replace(/^develuse\//, ''))}</button>`;
const rij = (a, b) => b == null || b === '' ? '' : `<dt>${a}</dt><dd>${b}</dd>`;
function dskaart(d) {
  const gi = d.id.startsWith('wedstrijd/') ? '' : `<button type="button" class="btn" data-naar="codegraph|ds:${esc(d.id)}">Toon in CodeGraph</button>`;
  return `<h3>${esc(d.id)}</h3><p>${esc(d.wat || 'Voor deze bron is geen omschrijving vastgelegd.')}</p>${d.zicht === 'Openbaar' && d.wd ? '<p class="warn bad"><strong>Openbaar en met wedstrijddata.</strong> Regel 2.4b staat dat niet toe voor niet-deelnemers. Zie het publicatieplan.</p>' : ''}
<div class="bar"><a href="${esc(d.url)}" target="_blank" rel="noopener">Open op Kaggle</a>${d.nb.length ? gi : ''}</div>
<dl>${rij('Titel', esc(d.titel))}${rij('Soort', esc(d.soort))}${rij('Zichtbaar', zichtvlag(d))}${rij('Licentie', esc(d.lic))}${rij('Grootte', d.mb != null ? `${mb(d.mb)} in ${int(d.n)} bestanden (${Object.entries(d.ext).map(([a, b]) => `${int(b)} ${esc(a)}`).join(', ')})` : '')}${rij('Wedstrijddata', wdvlag(d) + (d.wdw && d.wdw.length ? '<br>' + d.wdw.map(esc).join('<br>') : ''))}${rij('NIST-controle', esc(d.nist))}${rij('Publicatie', esc(d.pub))}${rij('Kaggle-versie', d.kv ? esc(d.kv) + (d.upd ? ', bijgewerkt ' + dag(d.upd) : '') : '')}${rij('Steunt op', (d.dep || []).map(x => C.ds.some(y => y.id === x) ? dschip(x) : esc(x)).join(' '))}${rij('Herkomst', esc(d.bewijs || d.bron))}</dl>
${(d.tab || []).length ? `<h4>Tabellen en kolommen</h4>${d.tab.map(t => `<details><summary>${esc(t.naam)} · ${int(t.rijen)} rijen${t.bestanden > 1 ? ` in ${int(t.bestanden)} bestanden` : ''} · ${t.kol.length} kolommen</summary><div class="chips">${t.kol.map(k => `<button type="button" class="chip" data-woord="${esc(k[0])}" title="${esc(k[1])}">${esc(k[0])} <span class="muted">${esc(k[1])}</span></button>`).join('')}</div></details>`).join('')}` : ''}
${(d.top || []).length ? `<details><summary>Grootste bestanden</summary><dl>${d.top.map(f => `<dt>${mb(f[1])}</dt><dd>${esc(f[0])}</dd>`).join('')}</dl></details>` : ''}`;
}
const testcases = n => { const N = window.H15_NB, x = N && N.info(n.v); return x && (x.n || ['V39co', 'V39cp', 'V39cq', 'V39cu'].includes(x.v)) ? `<a href="${esc(N.url({notebook: x.v, tab: 'MRR0-02'}))}" target="_blank" rel="noopener">Testcases van dit notebook</a>` : ''; };      // link to the case index, see notebooks.js
function nbkaart(n) {
  return `<h3>${esc(nbnaam(n))}</h3><div class="bar"><a href="${nblink(n)}" target="_blank" rel="noopener">Open notebook op Kaggle</a>${n.f ? `<a href="file://${esc(encodeURI(n.f))}" target="_blank">Open lokale kopie</a>` : ''}<button type="button" class="btn" data-naar="codegraph|nb:${esc(n.k)}">Toon in CodeGraph</button>${testcases(n)}</div>
<p class="small muted">Eigen notebooks zijn privé: de link werkt alleen als je bij Kaggle bent ingelogd als develuse.</p>
<dl>${rij('Versie', esc(n.v === 'TB' ? 'Track B' : n.v))}${rij('Laatste run', dag(n.d))}${rij('Bronnenlijst', n.ok ? (n.live ? 'van Kaggle, 12-12' : 'uit de kopie in git') : 'niet bekend')}</dl>
<h4>Inzendingen</h4>${n.s.length ? `<div class="table"><table><thead><tr><th>Datum</th><th class="num">Publieke score</th><th>Status</th><th>Versie</th></tr></thead><tbody>${n.s.map(x => `<tr><td>${dag(x[0])} ${esc(x[0].slice(11))}</td><td class="num">${x[1] ? sc(x[1]) : '–'}</td><td>${esc({COMPLETE: x[1] ? 'gescoord' : 'geen score', PENDING: 'loopt', ERROR: 'fout'}[x[2]] || x[2])}</td><td><a href="https://www.kaggle.com${esc(x[3])}" target="_blank" rel="noopener">exacte versie</a></td></tr>`).join('')}</tbody></table></div>` : '<p class="muted">Niet ingezonden.</p>'}
${tijdkaart(n)}<h4>Bronnen (${n.src.length})</h4><div class="chips">${n.src.map(dschip).join('') || '<span class="muted">niet bekend</span>'}</div>`;
}
const DOM = {models: 'Modellen', training: 'Training', release: 'Uitgave', control: 'Beheer en herkomst', chemistry: 'Chemie', ranking: 'Kandidaten en ranking', M1: 'M1 Spectra', M2: 'M2 Structuren', M3: 'M3 Fingerprints', M4: 'M4 Taxonomie', M5: 'M5 UltraMS', M6: 'M6 DreaMS'};
function bouwModel() {
  const doms = [...new Set(C.tab.map(t => t.dom))], sl = ['molecule_id', 'spectrum_id', 'inchikey14', 'ik14', 'metric_key', 'cand_key', 'key', 'structure_id', 'row_id', 'smiles'];
  $('#kmodel').innerHTML = `<p>Het datamodel beschrijft ${C.tab.length} tabellen met hun sleutels. Het is het ontwerp van 7 december (<code>experiments/data_model_v1_20261207/schema.json</code>); ${C.tab.filter(t => t.fys).length} tabellen zijn ook echt als bestand gebouwd. De notebooks zelf werken met de bestanden onder “Datasets en notebooks”.</p>
<div class="duo" style="grid-template-columns:260px minmax(0,1fr)"><div class="kaart zij" style="max-height:900px">${doms.map(d => `<h4>${esc(DOM[d] || d)}</h4><div class="chips">${C.tab.filter(t => t.dom === d).map(t => `<button type="button" class="chip" data-tabel="${esc(t.t)}">${esc(t.t)}</button>`).join('')}</div>`).join('')}</div><div><div id="kschema"></div><div class="kaart" id="ktabel" style="margin-top:14px"></div></div></div>
<h3 style="font-family:Georgia,serif">Sleutels in de echte bestanden</h3><p>Op deze kolommen worden de bestanden aan elkaar gekoppeld.</p><div class="table"><table><thead><tr><th>Kolom</th><th>Betekenis</th><th>Komt voor in</th></tr></thead><tbody>${sl.map(s => { const g = C.gl.find(x => x.w === s), l = C.ds.filter(d => (d.tab || []).some(t => t.kol.some(k => k[0] === s))); return l.length ? `<tr style="cursor:default"><td><code>${s}</code></td><td>${esc(g ? g.d : 'Geen omschrijving vastgelegd.')}</td><td><div class="chips">${l.slice(0, 14).map(d => dschip(d.id)).join('')}${l.length > 14 ? `<span class="muted">en ${l.length - 14} andere</span>` : ''}</div></td></tr>` : ''; }).join('')}</tbody></table></div>`;
  $('#kmodel').addEventListener('click', e => { const t = e.target.closest('[data-tabel]'); if (t) { toonModel(t.dataset.tabel); hash(); } else klik(e); });
  $('#kmodel').addEventListener('keydown', e => { const t = e.target.closest('g[data-tabel]'); if (t && e.key === 'Enter') { toonModel(t.dataset.tabel); hash(); } });
}
function toonModel(naam) {
  const t = C.tab.find(x => x.t === naam) || C.tab[0]; st.tabel = t.t;
  $$('#kmodel .chip[data-tabel]').forEach(b => b.style.cssText = b.dataset.tabel === t.t ? 'background:var(--ink);color:#fff' : '');
  const uit = [...new Map(t.fk.filter(f => f[1] !== t.t).map(f => [f[1], f[0].join(', ')])).entries()], inn = C.tab.filter(x => x.t !== t.t).flatMap(x => x.fk.filter(f => f[1] === t.t).map(f => [x.t, f[0].join(', ')])), im = [...new Map(inn).entries()];
  const max = 14, li = im.slice(0, max), ri = uit.slice(0, max), n = Math.max(li.length, ri.length, 3), H = 34, h = n * H + 46, y = (i, l) => 34 + (i + .5 + (n - l) / 2) * H;
  const box = (x, yy, w, nm, kern) => `<g class="tb" ${kern ? '' : `tabindex="0" role="button" data-tabel="${esc(nm)}"`}><rect x="${x}" y="${yy - 13}" width="${w}" height="26" rx="5" fill="${kern ? '#183143' : '#eff7f6'}" stroke="${kern ? '#183143' : '#aebfc6'}"/><text x="${x + w / 2}" y="${yy + 4.5}" text-anchor="middle" font-size="12.5" font-weight="${kern ? 700 : 400}" fill="${kern ? '#fff' : '#183143'}">${esc(nm)}</text></g>`;
  const m = h / 2 + 10, lijn = (x1, y1, x2, y2, l, links) => `<path d="M${x1} ${y1}C${(x1 + x2) / 2} ${y1} ${(x1 + x2) / 2} ${y2} ${x2} ${y2}" fill="none" stroke="#8ba2ac"/><text x="${links ? x1 + 8 : x2 - 8}" y="${(links ? y1 : y2) - 5}" text-anchor="${links ? 'start' : 'end'}" font-size="10.5" fill="#4f6573">${esc(l.length > 26 ? l.slice(0, 25) + '…' : l)}</text>`;
  $('#kschema').innerHTML = `<svg viewBox="0 0 980 ${h}" role="img" aria-label="Tabel ${esc(t.t)} met de tabellen waar hij naar verwijst en die naar hem verwijzen"><text x="110" y="18" text-anchor="middle" font-size="12" fill="#4f6573">verwijst hiernaar${im.length > max ? ` (${max} van ${im.length})` : ''}</text><text x="870" y="18" text-anchor="middle" font-size="12" fill="#4f6573">hiernaar verwijst deze tabel</text>
${li.map((x, i) => lijn(215, y(i, li.length), 385, m, x[1], true)).join('')}${ri.map((x, i) => lijn(595, m, 765, y(i, ri.length), x[1], false)).join('')}${li.map((x, i) => box(5, y(i, li.length), 210, x[0])).join('')}${ri.map((x, i) => box(765, y(i, ri.length), 210, x[0])).join('')}${box(385, m, 210, t.t, 1)}</svg>`;
  const fk = Object.fromEntries(t.fk.flatMap(f => f[0].map((k, i) => [k, f[1] + '.' + f[2][i]])));
  $('#ktabel').innerHTML = `<h3>${esc(t.t)}</h3><p>${esc(DOM[t.dom] || t.dom)}. ${t.fys ? `Gebouwd als ${int(t.fys)} bestand${t.fys > 1 ? 'en' : ''} in de stereo-production-datasets.` : 'Alleen ontworpen, nog niet als bestand gebouwd.'} ${im.length > max ? `Ook deze tabellen verwijzen hiernaar: ${im.slice(max).map(x => esc(x[0])).join(', ')}.` : ''}</p>
<div class="table"><table><thead><tr><th>Kolom</th><th>Type</th><th>Verplicht</th><th>Sleutel</th><th>Betekenis</th></tr></thead><tbody>${t.kol.map(k => { const g = C.gl.find(x => x.w === k[0]); return `<tr style="cursor:default"><td><code>${esc(k[0])}</code></td><td>${esc(k[1])}</td><td>${k[2] ? 'ja' : 'nee'}</td><td>${k[3] ? 'hoofdsleutel' : ''}${k[3] && fk[k[0]] ? ', ' : ''}${fk[k[0]] ? 'naar ' + esc(fk[k[0]]) : ''}</td><td>${g ? esc(g.d) : '<span class="muted">geen omschrijving vastgelegd</span>'}</td></tr>`; }).join('')}</tbody></table></div>`;
}
function bouwWoorden() {
  $('#kwoorden').innerHTML = `<p>${C.gl.length} begrippen en kolommen met hun bron. Bij “kolom (afgeleid)” is de betekenis afgeleid uit naam, type en tabel, omdat de documentatie niets zegt. Van ${int(C.zonder.length)} andere kolommen is de betekenis niet duidelijk; die staan onderaan.</p>
<div class="kf"><label>Zoek<input id="kzw" type="search" placeholder="Kolom, begrip of formule"></label><label>Soort<select id="ksw"><option value="">Alle soorten</option>${[...new Set(C.gl.map(g => g.s))].sort().map(x => `<option>${esc(x)}</option>`).join('')}</select></label></div><p class="small muted" id="kwn" aria-live="polite"></p>
<div class="table"><table><thead><tr><th>Begrip</th><th>Soort</th><th>Betekenis</th><th>Bron</th><th>Komt voor in</th></tr></thead><tbody id="kwl"></tbody></table></div>
<details style="margin-top:14px"><summary>Kolommen zonder omschrijving</summary><p class="small">${C.zonder.map(esc).join(', ')}</p></details>`;
  $('#kzw').addEventListener('input', toonWoorden); $('#ksw').addEventListener('change', toonWoorden); $('#kwoorden').addEventListener('click', e => { const t = e.target.closest('[data-tabel]'); if (t) { st.tabel = t.dataset.tabel; sub('model'); } else klik(e); });
}
// ---------- run times ----------
const uur = x => x == null ? '–' : x < .05 ? `${dec(x * 60, 0)} min` : dec(x, 1) + ' u', LIMIET = 9;
const balk = x => x == null ? '<span class="muted">–</span>' : `<span class="tijd"><i><b style="width:${Math.min(100, x / 12 * 100).toFixed(1)}%"${x > LIMIET ? ' class="over"' : ''}></b><u style="left:${LIMIET / 12 * 100}%"></u></i>${uur(x)}</span>`;
function tijdkaart(n) {
  const r = ((C.lt || {}).rij || []).filter(x => x.k === n.k); if (!r.length) return '';
  return `<h4>Looptijd</h4><dl>${r.map(x => `<dt>Versie ${esc(x.v)}</dt><dd>${uur(x.u)} (${esc(x.om)})${x.h10 != null ? `; geschat ${uur(x.h10)} voor 1.000 moleculen` : ''}</dd>`).join('')}</dl>`;
}
function bouwTijden() {
  const T = C.lt || {rij: []}; if (!T.rij.length) { $('#ktijden').innerHTML = '<p class="muted">Geen looptijden gevonden. Draai bouw/bouw_kennis.py opnieuw.</p>'; return; }
  $('#ktijden').innerHTML = `<p>Hoe lang deed elk ingezonden notebook over zijn run op Kaggle, en past het binnen de limiet van ${LIMIET} uur als de verborgen test 1.000 moleculen heeft? De schatting gaat uit van dezelfde hardware. Hoe lang de officiële beoordeling echt duurt, is niet bekend.</p>
<p class="small muted">${int(T.rij.length)} inzendingen. Meting door Codex, stand ${esc(T.stand)}. <a href="file://${esc(encodeURI(T.pad))}" target="_blank">Open de oorspronkelijke pagina</a> (alleen op deze Mac).</p>
<div class="kf"><label>Zoek<input id="ktz" type="search" placeholder="Versie of notebook"></label><label>Uitgevoerd<select id="kto"><option value="">Alle runs</option><option value="vol">Alleen volledige runs</option><option value="deel">Alleen deelruns</option></select></label><label>Volgorde<select id="kts"><option value="d">Nieuwste eerst</option><option value="h10">Langste schatting eerst</option><option value="p">Hoogste score eerst</option></select></label></div><p class="small muted" id="ktn" aria-live="polite"></p>
<div class="table"><table><thead><tr><th>Notebook</th><th>Ingezonden</th><th>Uitgevoerd</th><th class="num">Run</th><th>Schatting bij 1.000 moleculen</th><th class="num">Publieke score</th><th>Zwaarste gemeten onderdelen</th></tr></thead><tbody id="ktl"></tbody></table></div>
<p class="small muted">De streep in de balk is de limiet van ${LIMIET} uur. “Deelrun” betekent dat het notebook maar een deel van de 400 moleculen volledig berekende; daarvoor is geen schatting gemaakt.</p>`;
  for (const i of ['#ktz', '#kto', '#kts']) $(i).addEventListener('input', toonTijden); $('#ktl').addEventListener('click', klik);
}
function toonTijden() {
  const T = C.lt; if (!T || !$('#ktl')) return; const q = norm($('#ktz').value).trim(), o = $('#kto').value, s = $('#kts').value, vol = x => x.om === 'full 400';
  const r = T.rij.filter(x => (!q || norm(x.l + ' ' + x.k).includes(q)) && (!o || vol(x) === (o === 'vol'))).sort((a, b) => s === 'd' ? b.d.localeCompare(a.d) : (b[s] ?? -1) - (a[s] ?? -1));
  $('#ktn').textContent = `${r.length} van ${T.rij.length} inzendingen`;
  $('#ktl').innerHTML = r.map(x => { const c = T.deel.filter(y => y.ref === x.ref).sort((a, b) => b.pct - a.pct), nb = C.nb.find(n => n.k === x.k);
    return `<tr style="cursor:default"><td>${nb ? `<button type="button" class="chip" data-nb="${esc(x.k)}">${esc(x.l)}</button>` : esc(x.l)} <span class="muted small">versie ${esc(x.v)}${x.gpu ? ', GPU' : ''}</span></td><td>${dag(x.d)} ${esc(x.d.slice(11))}</td><td>${vol(x) ? 'alle 400' : `<span title="${esc(x.om)}">deelrun</span>`}</td><td class="num">${uur(x.u)}</td><td>${balk(x.h10)}</td><td class="num">${x.p != null ? sc(x.p) : x.st === 'PENDING' ? 'loopt' : '–'}</td><td class="small">${c.map(y => `${esc(y.c)} ${dec(y.pct, 0)}%`).join(', ') || '<span class="muted">niet gemeten</span>'}</td></tr>`; }).join('');
}
function toonWoorden() {
  const q = norm($('#kzw').value).trim(), s = $('#ksw').value, ex = C.gl.filter(g => norm(g.w) === q), r = C.gl.filter(g => (!s || g.s === s) && (!q || norm([g.w, g.d, g.b].join(' ')).includes(q))).sort((a, b) => ex.includes(b) - ex.includes(a));
  $('#kwn').textContent = r.length ? `${r.length} van ${C.gl.length}` : C.zonder.some(z => norm(z) === q) ? `Van de kolom “${$('#kzw').value}” is in de documentatie geen omschrijving gevonden.` : 'Niets gevonden.';
  $('#kwl').innerHTML = r.map(g => `<tr style="cursor:default"><td><b>${esc(g.w)}</b></td><td>${esc(g.s)}</td><td>${esc(g.d)}${g.f ? `<br><code>${esc(g.f)}</code>` : ''}</td><td>${esc(g.b)}</td><td><div class="chips">${(g.ds || []).slice(0, 8).map(i => dschip(C.ds[i].id)).join('')}${(g.ds || []).length > 8 ? `<span class="muted">en ${g.ds.length - 8} andere</span>` : ''}${(g.t || []).slice(0, 4).map(t => `<button type="button" class="chip" data-tabel="${esc(t)}">tabel ${esc(t)}</button>`).join('')}</div></td></tr>`).join('');
}

// ---------- graphs ----------
const KLEUR = ['#2a78d6', '#eb6834', '#1baa7a', '#eda100', '#e87ba4', '#4a3aa7'], GRIJS = '#8b9aa3';
const OVER = {moleculen: {k: () => true, n: 140}, lightrag: {k: (n, i, g) => true, n: 90}, gitnexus: {groep: 'Groep', n: 80}, codegraph: {k: (n, i, g) => g.soorten[n[1]] === 'Bron' || (g.soorten[n[1]] === 'Notebook' && C.nb[n[2].nb].b != null), per: {Bron: 45, Notebook: 60}, n: 105}, chemfield: {k: (n, i, g) => !['Openbaar notebook', 'Dataset', 'Kaggle-niveau'].includes(g.soorten[n[1]]), n: 130}};
const VOORRANG = {gitnexus: ['Groep', 'Bestand'], codegraph: ['Notebook', 'Bron'], chemfield: ['Methode', 'Methodefamilie', 'Dataset']};
let g, gk, P = [], E = [], uit = new Set(), zoom = 1, ox = 0, oy = 0, hover = -1, gekozen = -1, spoor = [];
const doek = $('#kdoek'), ctx = doek.getContext('2d');
function bereid(G) {
  if (G.buur) return G;
  G.buur = G.n.map(() => []); G.e.forEach((e, k) => { G.buur[e[0]].push([e[1], e[2], 1, e[3]]); if (e[0] !== e[1]) G.buur[e[1]].push([e[0], e[2], 0, e[3]]); });
  const c = G.soorten.map((s, i) => [G.n.filter(n => n[1] === i).length, i]).sort((a, b) => b[0] - a[0]); G.tel = c; G.kleur = {}; c.forEach(([, i], r) => { G.kleur[i] = r < 6 ? KLEUR[r] : GRIJS; });
  G.q = G.n.map(n => norm(n[0] + ' ' + (n[2].p || ''))); return G;
}
function evidenceGraph(G, versions, cases) {
  const B=D.evidence;
  if(!B||G.ev)return;
  const types={'ms-rule-evidence':'JEV-regel gemeten','casmi-jev-rule':'JEV · CPMG','casmi-spectrum':'MS/MS-spectrum','casmi-spectral-signal':'Spectraal signaal','casmi-motif':'JEV-structuurdeel','casmi-rr':'Modeluitkomst','casmi-model-file':'Modelbestand','casmi-notebook':'Notebook','casmi-case':'Testcase','chemfield-vbank-review':'vBank · concept','casmi-evaluation':'JEV-evaluatie','ms-fragment-ion':'Fragmention','ms-neutral-loss':'Neutraal verlies','ms-atom-environment':'Structuurdeel','ms-fragment-fact':'Fragmentmeting','casmi-kg-component':'Methode'};
  const names={strongSignal:'sterk signaal',weakSignal:'zwak signaal',massCompatible:'massa past bij',testsSignal:'toetst signaal 1',testsSignal2:'toetst signaal 2',partOf:'onderdeel van',hasSpectrum:'heeft spectrum',predictionFor:'score voor',byVersion:'score van',reviews:'beoordelingsconcept voor',referencesModelFile:'verwijst in code naar',nameSuggests:'naam wijst op',interprets:'legt uit',deelA:'structuurdeel A',deelB:'structuurdeel B',documents:'documenteert',evaluates:'evalueert',baseline:'basisversie',hasObject:'object',hasSubject:'onderwerp'};
  const existing=new Map(G.n.map((n,i)=>[G.soorten[n[1]]+'|'+n[0],i]));
  const sample=new Map((cases||[]).map(i=>[G.n[i][0],i]));
  const index=(arr,label)=>arr.includes(label)?arr.indexOf(label):arr.push(label)-1;
  const targets={},byCid=new Map();
  const ids=B.n.map(([label,kind,t,anchor,key])=>{
    const type=types[kind]||kind;
    const [tag,ref]=anchor||[];
    let i;
    if(cases&&tag==='case')i=sample.get(ref);
    if(cases&&tag==='version')i=versions[D.molgang.namen.indexOf(ref)];
    if(cases&&tag==='code'&&G.n[ref]?.[0]===label)i=ref;
    if(!cases && tag!=='code')i=existing.get(type+'|'+label);
    if(i==null)i=G.n.push([label,index(G.soorten,type),{t}])-1;
    const meta=G.n[i][2];
    meta.cid=key;
    if(tag==='spectrum'&&sample.has(ref))meta.leaf=G.n[sample.get(ref)][2].leaf;
    if(kind==='chemfield-vbank-review')meta.draft=true;
    byCid.set(key,i);
    if(label==='CPMG-01')targets.jev=i;
    if(label==='JEV ion: Val-immonium')targets.val=i;
    if(label.startsWith('S893444 · '))targets.spectra=i;
    if(kind==='casmi-model-file'&&label.includes('fpnet')&&targets.model==null)targets.model=i;
    if(label==='vBank · CPMG-01')targets.vote=i;
    return i;
  });
  const existingEdges=new Set(G.e.map(([i,j,k])=>i+'|'+j+'|'+k));
  for(const [a,rel,b] of B.e){
    if(cases && B.n[a][3]?.[0]==='code' && B.n[b][3]?.[0]==='code' &&
       ids[a]===B.n[a][3][1] && ids[b]===B.n[b][3][1])continue;
    const r=index(G.rel,names[rel]||rel);
    if(!existingEdges.has(ids[a]+'|'+ids[b]+'|'+r))G.e.push([ids[a],ids[b],r,1]);
  }
  G.ev={targets,byCid};
}
function mergeUniverse(G, U) {
  if (G.universe) return;
  const unpack = (v,T) => new T(Uint8Array.from(atob(v), c=>c.charCodeAt(0)).buffer);
  const K=unpack(U.k,Uint32Array), sim=unpack(U.kc,Uint8Array), parent=unpack(U.p3,Uint16Array);
  const members=unpack(U.leden,Uint32Array), train=unpack(U.train,Uint16Array);
  const count=U.n, base=G.n.length;
  if (K.length!==8*count || sim.length!==K.length || parent.length!==count) throw Error('Onvolledige MOLGANG-data');
  const rel=G.rel.length, kind=G.soorten.length;
  G.rel.push('omvat','bevat testcase','gemeten op','verwant aan');
  G.soorten.push('Categorie','Groep','Subgroep','Blad','Testcase','Scoreversie');
  const add=(label,t,meta={})=>G.n.push([label,kind+t,meta])-1;
  const connect=(a,b,t,w=1)=>G.e.push([a,b,rel+t,w]);
  const versions=U.namen.map(v=>{
    const ids=[];
    G.n.slice(0,base).forEach(([name,t,f],i)=>{
      if(G.soorten[t]==='Notebook' && C.nb[f.nb]?.v===v) ids.push(i);
    });
    return ids.length===1 ? ids[0] : add(v,5,{t:'Alleen scoregegevens. Geen unieke codeversie in CodeGraph.'});
  });
  const cats=U.cats.map((s,i)=>add(s+' · '+U.catnaam[i],0));
  const groups=U.l2.id.map((s,i)=>add(s+' · '+U.l2.naam[i].split('|')[0],1));
  const subs=U.l3.id.map((s,i)=>add(s+' · '+U.l3.naam[i].split('|')[0],2));
  groups.forEach((v,i)=>connect(cats[U.cats.indexOf(U.l2.id[i].split('.')[0])],v,0));
  subs.forEach((v,i)=>connect(groups[U.l3.p[i]],v,0));
  const first=G.n.length;
  for(let i=0;i<count;i++){
    const [label,formula]=U.naam[i].split('|');
    const v=add(U.id[i]+' · '+label,3,{leaf:i,t:[formula,int(members[i])+' stoffen',int(train[i])+' in training'].filter(Boolean).join(' · ')});
    connect(subs[parent[i]],v,0);
  }
  const cases=U.mol.map(m=>{
    const v=add(m.id,4,{leaf:m.leaf,t:m.set+' · '+m.massa+' Da · RR per notebook: '+U.namen.map((s,j)=>s+' '+sc(m.rr[j])).join(' · ')});
    connect(first+m.leaf,v,1);
    versions.forEach((a,j)=>connect(a,v,2,m.rr[j]));
    return v;
  });
  // Store incoming leaf neighbours as linked indices. Expand only visible neighbourhoods.
  const head=new Int32Array(count).fill(-1), next=new Int32Array(K.length);
  for(let e=0;e<K.length;e++){ next[e]=head[K[e]]; head[K[e]]=e; }
  evidenceGraph(G,versions,cases);
  bereid(G);
  const adj=G.buur;
  G.buur=new Proxy(adj,{get(arr,key){
    if(typeof key!=='string' || !(key>=first && key<first+count))return arr[key];
    const i=key-first, list=arr[key].slice();
    for(let e=i*8;e<i*8+8;e++)list.push([first+K[e],rel+3,1,sim[e]/255]);
    for(let e=head[i];e!==-1;e=next[e])list.push([first+(e>>3),rel+3,0,sim[e]/255]);
    return list;
  }});
  ['#993d85','#9d6330','#117694','#16856d','#d55331','#604bb7'].forEach((c,i)=>G.kleur[kind+i]=c);
  G.universe={versions,cases,first,count,links:K.length,rel};
  G.uitleg='CodeGraph × MOLGANG · Volg een notebook via een testcase naar het blad, de acht verwante bladen en de categorie. RR is de reciproke rang per testcase.';
  G.bron='De koppeling gebruikt unieke versienamen. Scoreversies zonder code blijven afzonderlijk herkenbaar.';
  G.preview=()=>{
    const ids=new Set(versions);
    for(const v of versions)adj[v].filter(b=>b[0]<base).slice(0,6).forEach(b=>ids.add(b[0]));
    const sample=st.graaf==='molgang' ? [...new Map(cases.map(c=>[U.id[G.n[c][2].leaf].slice(0,3),c])).values()] : cases.slice(0,6);
    for(const c of sample){
      ids.add(c);
      let v=first+G.n[c][2].leaf;
      for(let j=0;j<4;j++){ids.add(v);v=adj[v].find(b=>b[1]===rel&&!b[2])?.[0];}
      const i=G.n[c][2].leaf;
      for(let j=0;j<(st.graaf==='molgang'?1:3);j++)ids.add(first+K[i*8+j]);
    }
    return [...ids].filter(mag);
  };
}
async function graaf(naam, knoop) {
  if (naam==='verwantschap') naam='molgang';
  const merged=naam==='codegraph'||naam==='molgang';
  if (!merged && !OVER[naam]) naam='lightrag';
  panel.hidden=true; ++revision;
  hideUniverse();
  $('#kgclassic').hidden=false;
  $('#mgbar').hidden=!merged;
  $('#evbar').hidden=true;
  st.graaf=naam;
  $$('#kgtabs [data-graaf]').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.graaf===naam)));
  $('#kguitleg').textContent='Graaf laden…';
  $('#kvraag').hidden=naam!=='lightrag'; $('#kgeval').hidden=naam!=='moleculen';
  $('#kgtreffers').innerHTML=''; $('#kgzoek').value='';
  let G;
  try {
    const evidence=(merged||naam==='chemfield')?laad('evidence').catch(()=>null):null;
    [G]=await Promise.all([laad(merged?'codegraph':naam),laad('catalogus'),merged?laad('molgang'):null,evidence]);
    C=D.catalogus;
    if(merged)mergeUniverse(G,D.molgang);
    if(naam==='chemfield')evidenceGraph(G);
  } catch(e){return fout(e);}
  if (st.graaf !== naam) return;
  C = D.catalogus; if (naam === 'moleculen') G = gevalgraaf(G); g = bereid(G); gk = merged?'codegraph':naam; uit = new Set(); spoor = [];
  $('#evbar').hidden=!g.ev;
  if(g.ev){
    for(const btn of $$('#evbar button'))btn.disabled=g.ev.targets[btn.dataset.ev]==null;
    const palette={'JEV · CPMG':'#a2438e','vBank · concept':'#a16a08','MS/MS-spectrum':'#147e92','Spectraal signaal':'#0e8461','Modeluitkomst':'#4c52aa','JEV-regel gemeten':'#cf5270','Modelbestand':'#6b4ca8'};
    g.soorten.forEach((s,i)=>{if(palette[s])g.kleur[i]=palette[s]});
  }
  $('#kguitleg').innerHTML = `${esc(g.uitleg)} <span class="muted">${esc(g.bron)} In deze graaf: ${int(g.n.length)} punten en ${int(g.e.length+(g.universe?.links||0))} verbanden.</span>`;
  $('#kglegenda').innerHTML = g.tel.map(([n, i]) => `<label><input type="checkbox" checked data-soort="${i}"><i style="background:${g.kleur[i]}"></i>${esc(g.soorten[i])} (${int(n)})</label>`).join('');
  if (naam === 'lightrag') vraagvak();
  let i = -1; if (knoop) { const m = /^(nb|ds):(.*)/.exec(knoop); i = m ? g.n.findIndex(n => m[1] === 'nb' ? n[2].nb != null && C.nb[n[2].nb].k === m[2] : n[2].ds != null && C.ds[n[2].ds].id === m[2]) : g.n.findIndex(n => n[0] === knoop); }
  if(g.ev?.byCid.has(knoop))i=g.ev.byCid.get(knoop);
  i >= 0 ? kies(i) : overzicht();
  if(naam==='molgang' && st.deel==='grafen')showUniverse(false);
  if(start.lens==='1'&&i>=0&&g.universe)panel.scrollIntoView({block:'center'});
}
const mag = i => !uit.has(g.n[i][1]), graad = i => g.buur[i].length;
function zet(ids, extra) {   // ids = node numbers in view
  const s = new Map(ids.map((x, i) => [x, i])); P = ids.map((x, i) => { const a = i * 2.399963, r = 22 * Math.sqrt(i + .5); return {i: x, x: r * Math.cos(a), y: r * Math.sin(a), d: 0}; }); E = [];
  if (extra) E = extra.map(([a, b, r, w]) => [s.get(a), s.get(b), r, w]).filter(e => e[0] != null && e[1] != null && e[0] !== e[1]);
  else for (const [a, k] of s) for (const [b, r, v, w] of g.buur[a]) if (v && s.has(b) && a !== b) E.push([k, s.get(b), r, w]);
  E.forEach(e => { P[e[0]].d++; P[e[1]].d++; }); leg(); pas(); teken(); if (!extra) hash();
}
function leg() {   // plain force layout, at most ~240 points
  const n = P.length, k = 46 + 260 / Math.sqrt(n + 4), it = n > 160 ? 160 : 260; if (n < 2) return;
  for (let t = 0; t < it; t++) {
    const T = k * .9 * (1 - t / it) + .5, fx = new Float64Array(n), fy = new Float64Array(n);
    for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) { let dx = P[a].x - P[b].x, dy = P[a].y - P[b].y, q = dx * dx + dy * dy; if (q < .01) { dx = (a % 3) - 1 + .1; dy = (b % 3) - 1 + .1; q = dx * dx + dy * dy; } const f = k * k / q; fx[a] += dx * f; fy[a] += dy * f; fx[b] -= dx * f; fy[b] -= dy * f; }
    for (const [a, b] of E) { const dx = P[a].x - P[b].x, dy = P[a].y - P[b].y, d = Math.hypot(dx, dy) || 1, f = 1.6 * d / k / Math.max(1, Math.min(P[a].d, P[b].d)); fx[a] -= dx * f; fy[a] -= dy * f; fx[b] += dx * f; fy[b] += dy * f; }
    for (let a = 0; a < n; a++) { fx[a] -= P[a].x * .05; fy[a] -= P[a].y * .07; const d = Math.hypot(fx[a], fy[a]) || 1, s = Math.min(d, T) / d; P[a].x += fx[a] * s; P[a].y += fy[a] * s; }
  }
}
function pas() { const w = doek.clientWidth, h = doek.clientHeight; if (!P.length || !w) return; const X = P.map(p => p.x), Y = P.map(p => p.y), a = Math.min(...X), b = Math.max(...X), c = Math.min(...Y), d = Math.max(...Y); zoom = Math.min(2.2, (w - 130) / (b - a + 1), (h - 70) / (d - c + 1)); ox = w / 2 - zoom * (a + b) / 2; oy = h / 2 - zoom * (c + d) / 2; }
const straal = p => p.i === gekozen ? 10 : Math.min(9, 4 + Math.sqrt(p.d) * .8);
function teken() {
  const w = doek.clientWidth, h = doek.clientHeight, r = window.devicePixelRatio || 1; if (!w) return;
  if (doek.width !== Math.round(w * r) || doek.height !== Math.round(h * r)) { doek.width = Math.round(w * r); doek.height = Math.round(h * r); }
  ctx.setTransform(r, 0, 0, r, 0, 0); ctx.clearRect(0, 0, w, h); const X = p => ox + zoom * p.x, Y = p => oy + zoom * p.y, hi = hover >= 0 ? hover : P.findIndex(p => p.i === gekozen);
  for (const e of E) { const a = P[e[0]], b = P[e[1]], l = e[0] === hi || e[1] === hi; ctx.strokeStyle = l ? 'rgba(24,49,67,.55)' : E.length > 900 ? 'rgba(24,49,67,.05)' : 'rgba(24,49,67,.15)'; ctx.lineWidth = l ? 1.4 : 1; ctx.beginPath(); ctx.moveTo(X(a), Y(a)); ctx.lineTo(X(b), Y(b)); ctx.stroke(); }
  for (const p of P) { ctx.beginPath(); ctx.arc(X(p), Y(p), straal(p), 0, 7); ctx.fillStyle = g.kleur[g.n[p.i][1]]; ctx.fill(); ctx.lineWidth = p.i === gekozen ? 3 : 2; ctx.strokeStyle = p.i === gekozen ? '#183143' : '#fff'; ctx.stroke(); }
  ctx.font = '12px Arial'; ctx.textBaseline = 'middle'; const bezet = [], rang = P.map((p, i) => i).sort((a, b) => (b === hover) - (a === hover) || (P[b].i === gekozen) - (P[a].i === gekozen) || P[b].d - P[a].d);
  for (const i of rang) { const p = P[i]; let t = g.n[p.i][0]; if (t.length > 38 && i !== hover) t = t.slice(0, 37) + '…'; const tw = ctx.measureText(t).width, x = X(p) + straal(p) + 4, y = Y(p), v = [x - 2, y - 8, x + tw + 2, y + 8]; if (i !== hover && (v[2] > w || bezet.some(q => v[0] < q[2] && v[2] > q[0] && v[1] < q[3] && v[3] > q[1]))) continue; bezet.push(v); ctx.fillStyle = 'rgba(255,255,255,.86)'; ctx.fillRect(v[0], v[1], v[2] - v[0], 16); ctx.fillStyle = '#183143'; ctx.fillText(t, x, y); }
}
async function compareLogged(host,r){
  const api=window.H15;
  if(!api||!['casmi-case','casmi-spectrum'].includes(r.kind))return;
  const [spectrum,id]=r.kind==='casmi-case'?[null,r.name]:r.name.split(' · ');
  const row=api.rows.find(x=>x.id===id);
  if(!row||api.bad()){host.textContent='Geen geldige lokale kandidaatlog voor deze casus.';return}
  const c=await api.readCase(id);
  if(!c||c.id!==id||c.z||(spectrum&&!c.sp.some(x=>x.id===spectrum))){host.textContent='Geen vrijgegeven, overeenkomende kandidaten.';return}
  const versions=Object.keys(c.r).filter(v=>c.l[v]?.length>1&&c.r[v].js);
  if(!versions.length){host.textContent='Geen vergelijkbaar kandidatenpaar gelogd.';return}
  host.innerHTML='<h4>Vergelijk kandidaten · '+esc(id)+'</h4><p>Casuslog '+esc(api.meta.run.name)+' · historische JEV-bijdragen over de casus, geen losse spectrumclaims.</p><div class="bar"><label>Model <select id="smVersion">'+versions.map(v=>'<option>'+esc(v)+'</option>').join('')+'</select></label><label>A <select id="smA"></select></label><label>B <select id="smB"></select></label></div><div id="smDiff"></div>';
  const [version,a,b]=host.querySelectorAll('select'),dest=host.querySelector('#smDiff');
  function diff(){
    const log=c.r[version.value], pair=[a.value,b.value];
    if(a.value===b.value){dest.textContent='Kies twee verschillende kandidaten.';return}
    const rows=Object.entries(log.jr?.weights||{}).map(([name,w])=>{
      const values=pair.map(k=>c.c[k]?.jf?.[name]);
      if(!values.every(Number.isFinite)||!Number.isFinite(w))return '';
      const d=(values[0]-values[1])*w;
      return '<tr><td>'+esc(name)+'</td>'+values.map(v=>'<td>'+dec(v,6)+'</td>').join('')+'<td>'+dec(w)+'</td><td>'+dec(d,6)+(d>0?' · A':d<0?' · B':'')+'</td></tr>';
    }).join('');
    dest.innerHTML=pair.map((k,j)=>{
      const x=c.c[k],s=log.js[k];
      return '<p><b>'+('AB'[j])+' · '+esc(k)+'</b> · '+esc(x?.f)+' · rang '+(s?.[0]??'–')+' → '+(s?.[1]??'–')+' · JEV '+(Number.isFinite(s?.[2])?dec(s[2],6):'–')+'<br><code>'+esc(x?.s)+'</code></p>';
    }).join('')+(rows?'<div style="overflow:auto"><table><thead><tr><th>Kenmerk</th><th>A</th><th>B</th><th>Gewicht</th><th>(A − B) × gewicht</th></tr></thead><tbody>'+rows+'</tbody></table></div>':'Geen volledige regelbijdragen.')+'<p>Positief pleit voor A, negatief voor B. De opgeslagen volgorde blijft intact.</p>';
  }
  version.onchange=()=>{
    const rank=k=>c.r[version.value].js[k]?.[0]??Infinity;
    a.innerHTML=b.innerHTML=[...c.l[version.value]].sort((x,y)=>rank(x)-rank(y)).map((k,j)=>'<option value="'+esc(k)+'">'+(Number.isFinite(rank(k))?rank(k):'–')+' · '+esc(k)+'</option>').join('');
    b.selectedIndex=1;diff();
  };
  a.onchange=b.onchange=diff;
  version.onchange();
}

const panel=$('#smilePanel');
let pinned=null, lensGraph, revision=0;
function lensPath(a,b){
  const prev=new Int32Array(g.n.length).fill(-1),via=[],queue=[a];
  prev[a]=a;
  for(let h=0;h<queue.length && prev[b]<0;h++){
    const u=queue[h];
    for(const edge of g.buur[u]){
      const v=edge[0];
      if(prev[v]>=0)continue;
      prev[v]=u;via[v]=edge;queue.push(v);
      if(v===b)break;
    }
  }
  if(prev[b]<0)return null;
  const path=[];
  while(b!==a){path.push(via[b]);b=prev[b]}
  return path.reverse();
}
function lensButton(i){
  return '<button type="button" class="lnk" data-knoop="'+i+'">'+esc(g.n[i][0])+'</button>';
}
function lensView(i){
  const rev=++revision;
  if(lensGraph!==g){
    const cid=pinned==null?null:lensGraph?.n[pinned]?.[2].cid;
    pinned=cid?(g.ev?.byCid.get(cid)??null):null;
    lensGraph=g;
  }
  panel.hidden=!(g?.universe||g?.ev);
  if(panel.hidden)return;
  const active=i>=0;
  panel.scrollTop=0;
  panel.innerHTML='<div class="bar"><strong style="color:#13665b">SMILE Lens</strong>'+
    (active?lensButton(i)+'<button class="btn" id="smPin">Kies als beginpunt</button>':'Kies een knoop in de graaf of op de kaart.')+
    (pinned!=null?' Vanaf '+lensButton(pinned)+' <button class="btn" id="smClear">Wis beginpunt</button>':'')+'</div><div id="smPath"></div><div id="smFacts" aria-live="polite"></div>';
  if(g.universe){
    const button=document.createElement('button');
    button.className='btn';button.id='smCoverage';button.textContent='Controleer bereik';
    panel.querySelector('.bar').append(button);
    button.onclick=()=>{
      const seen=new Uint8Array(g.n.length),queue=[active?i:0];
      seen[queue[0]]=1;
      for(let j=0;j<queue.length;j++){
        for(const [v] of g.buur[queue[j]])if(!seen[v]){seen[v]=1;queue.push(v)}
      }
      button.textContent=int(queue.length)+' / '+int(g.n.length)+' bereikbaar · '+int(g.e.length+g.universe.links)+' relaties';
    };
  }
  if(window.H15?.meta.run.status==='geldig'){
    const details=document.createElement('details');
    details.id='smBench';
    details.innerHTML='<summary>Historische benchmark · MRR@25 vóór en na JEV</summary>';
    details.ontoggle=()=>{
      if(!details.open||details.querySelector('table'))return;
      const api=window.H15,rr=n=>n>=1&&n<=25?1/n:0;
      const versions=[...new Set(api.rows.flatMap(x=>Object.keys(x.rk).filter(k=>k.endsWith(' + JEV')).map(k=>k.slice(0,-6))))];
      details.insertAdjacentHTML('beforeend','<p>'+esc(api.meta.run.name)+' · Alleen gekoppelde logs, ontbrekende rang binnen een gelogde lijst telt als 0. Deze vergelijking meet de historische JEV-stap. De Lens verandert zelf geen rang.</p><table><thead><tr><th>Model</th><th>N</th><th>Voor</th><th>Na</th><th>Δ</th><th>Winst</th><th>Verlies</th></tr></thead><tbody>'+versions.map(v=>{
        const k=v+' + JEV', pairs=api.rows.filter(x=>v in x.rk&&k in x.rk).map(x=>[rr(x.rk[v]),rr(x.rk[k])]);
        if(!pairs.length)return '';
        const avg=j=>pairs.reduce((s,x)=>s+x[j],0)/pairs.length;
        return '<tr>'+[esc(v),pairs.length,dec(avg(0),6),dec(avg(1),6),dec(avg(1)-avg(0),6),pairs.filter(([a,b])=>b>a).length,pairs.filter(([a,b])=>b<a).length].map(x=>'<td>'+x+'</td>').join('')+'</tr>';
      }).join('')+'</tbody></table>');
    };
    panel.querySelector('.bar').after(details);
  }
  if(pinned!=null)$('#smClear').onclick=()=>{pinned=null;lensView(i)};
  if(!active)return;
  $('#smPin').onclick=()=>{pinned=i;lensView(i)};
  if(pinned!=null){
    const path=lensPath(pinned,i);
    $('#smPath').innerHTML=!path?'Geen verbinding in deze graaf.':!path.length?'Selecteer een tweede knoop.':
      '<p><b>'+path.length+(path.length===1?' stap':' stappen')+'</b> · kortste pad door de volledige graaf, inclusief verborgen soorten. Pijlen tonen de bronrichting.</p>'+
      (path.some(([,r])=>['mentionsMethod','mentionsCase','indexes'].includes(g.rel[r]))?'<p><strong>Bronverwijzing</strong> · Dit pad loopt via een vermelding of register. Het toont geen bewezen chemisch verband.</p>':'')+
      lensButton(pinned)+path.map(([v,r,out,w])=>' <span style="color:#725521">'+(out?'→ ':'← ')+esc(g.rel[r])+(g.universe&&r===g.universe.rel+3?' · cos '+sc(w):'')+(out?' →':' ←')+'</span> '+lensButton(v)).join('')+
      '<p class="small">Een graafpad of nabijheid in PCA en t-SNE bewijst geen chemische identiteit.</p>';
    if(path?.length){
      const draw=document.createElement('button'); draw.className='btn';draw.textContent='Teken alleen dit pad';draw.id='smDraw';
      draw.onclick=()=>{
        const nodes=[pinned,...path.map(e=>e[0])];
        zet(nodes,path.map(([v,r,out,w],j)=>out?[nodes[j],v,r,w]:[v,nodes[j],r,w]));
        $('#kgstand').textContent='SMILE Lens · '+nodes.length+' knopen op het pad';
        $('#kdoek').scrollIntoView({block:'nearest'});
      };
      $('#smPath').append(draw);
    }
  }
  const meta=g.n[i][2], facts=$('#smFacts');
  if(!meta.cid){
    const cases=g.universe&&meta.leaf!=null?g.buur[g.universe.first+meta.leaf].filter(e=>e[1]===g.universe.rel+1).map(e=>e[0]):[];
    facts.innerHTML=cases.length?'Testcases bij dit blad · '+cases.map(lensButton).join(' · '):'Contextknoop zonder eigen ChemField-record.';
    return;
  }
  facts.textContent='Bronnen laden…';
  laad('smile').then(L=>{
    if(rev!==revision)return;
    L.idx??=new Map(L.keys.map((k,j)=>[k,j]));
    const row=L.rows[L.idx.get(meta.cid)];
    if(!row){facts.textContent='Deze CID ontbreekt in de lokale Lens-export.';return}
    const [query,links,frags,r]=row;
    const jump=j=>g.ev.byCid.has(L.keys[j])?lensButton(g.ev.byCid.get(L.keys[j])):esc(L.rows[j][3].name);
    const select=rel=>links.filter(x=>rel.includes(x[0])).map(x=>x[1]);
    const signals=select(['strongSignal','weakSignal','testsSignal','testsSignal2']).filter(j=>L.rows[j][3].kind==='casmi-spectral-signal');
    const hypotheses=new Set([...frags,...signals.flatMap(j=>L.rows[j][2])]);
    const rules=new Set(signals.flatMap(j=>L.rows[j][1].filter(e=>e[0].startsWith('testsSignal')).map(e=>e[1])));
    const list=(name,ids)=>ids.length?'<p><b>'+name+' ('+ids.length+')</b> · '+ids.slice(0,8).map(jump).join(' · ')+(ids.length>8?'<details><summary>Alle overige</summary>'+ids.slice(8).map(jump).join(' · ')+'</details>':'')+'</p>':'';
    const group={};
    for(const [rel,j,out] of links)(group[(out?'→ ':'← ')+rel]??=[]).push(j);
    facts.innerHTML='<p><b>'+esc(r.kind)+'</b> · '+esc(query)+' · '+links.length+' directe relaties in deze analyse</p>'+
      (r.kind==='chemfield-vbank-review'?'<p>vBank · '+esc(r.status)+' · '+esc(r.choices.join(' / '))+' · geen stem uitgebracht via deze pagina.</p>':'')+
      (r.kind==='casmi-rr'?'<p>Historische modeluitkomst · RR '+sc(r.rr_e6/1e6)+'. Alleen voor evaluatie.</p>':'')+
      list('JEV-regels bij deze signalen',[...rules])+list('Mogelijke fragmenten',[...hypotheses])+
      (hypotheses.size?'<p>Massaverenigbaarheid alleen geeft geen exclusieve toewijzing of straf.</p>':'')+
      (r.kind==='casmi-spectrum'?'<p>Geen vertrouwde kandidaatclaims in deze export. Geen voorkeursvolgorde.</p>':'')+
      Object.entries(group).sort((a,b)=>a[1].length-b[1].length).map(([k,v])=>list(esc(k),v)).join('')+
      '<details><summary>Bronrecord en snapshot</summary><pre style="white-space:pre-wrap">'+esc(JSON.stringify({cid:meta.cid,state_root:L.root,record:r},null,2))+'</pre></details>';
    const compare=document.createElement('div');
    facts.prepend(compare);
    compareLogged(compare,r).catch(()=>{compare.textContent='Logbestand kon niet worden geladen.'});
  }).catch(err=>{if(rev===revision)facts.textContent='Lens-export niet beschikbaar · '+err.message});
}

function overzicht() {
  lensView(-1);
  sendLeaf(-1);
  gekozen = -1; st.knoop = null; const o = OVER[gk]; let tekst;
  if(g.universe){
    zet(g.preview());
    tekst='Uitsnede van de gedeelde graaf · 5 versies met scores, 3.021 testcases, 100.000 bladen en 27 categorieën. Zoek om alle knopen te bereiken.';
  } else if (o.groep) {   // groups as points, calls between groups as links
    const gs = g.soorten.indexOf(o.groep), hoort = g.rel.indexOf('hoort bij'), van = {}; g.e.forEach(e => { if (e[2] === hoort) van[e[0]] = e[1]; }); const tel = {}; g.e.forEach(e => { if (e[2] === hoort) return; const a = van[e[0]], b = van[e[1]]; if (a != null && b != null && a !== b) tel[a + '|' + b] = (tel[a + '|' + b] || 0) + 1; });
    const kr = {}; Object.keys(tel).forEach(k => k.split('|').forEach(x => { kr[x] = (kr[x] || 0) + 1; })); const ids = g.n.map((n, i) => i).filter(i => g.n[i][1] === gs && mag(i) && kr[i]).sort((a, b) => kr[b] - kr[a] || graad(b) - graad(a)).slice(0, o.n); zet(ids, Object.entries(tel).map(([k, w]) => [...k.split('|').map(Number), 0, w])); tekst = `${ids.length} groepen die code met elkaar delen; een lijn betekent dat functies elkaar aanroepen. Klik op een groep voor zijn functies.`;
  } else if (gk === 'moleculen') { const ids = g.n.map((n, i) => i).filter(mag); zet(ids); tekst = g.kort; } else { const t = {}; let ids = g.n.map((n, i) => i).filter(i => mag(i) && o.k(g.n[i], i, g)).sort((a, b) => graad(b) - graad(a)).filter(i => { const s = g.soorten[g.n[i][1]]; t[s] = (t[s] || 0) + 1; return !o.per || t[s] <= o.per[s]; }).slice(0, o.n); const in_ = new Set(ids), los = ids.length; ids = ids.filter(i => g.buur[i].some(b => b[0] !== i && in_.has(b[0]))); zet(ids); tekst = gk === 'codegraph' ? `${ids.filter(i => g.n[i][2].nb != null).length} notebooks met een officiële score en hun meest gebruikte bronnen.` : `De ${ids.length} punten met de meeste verbanden.`; }
  $('#kgstand').textContent = tekst;
  const top = P.slice().sort((a, b) => graad(b.i) - graad(a.i)).slice(0, 25);
  $('#kgkaart').innerHTML = `<h3>Overzicht</h3><p>${tekst}</p><ul>${top.map(p => knop(p.i, int(graad(p.i)) + ' verbanden')).join('')}</ul>`; hash();
}
const knop = (i, extra = '') => `<li><button type="button" class="lnk" data-knoop="${i}">${esc(g.n[i][0])}</button> <span class="muted">${esc(g.soorten[g.n[i][1]])}${extra ? ', ' + extra : ''}</span></li>`;
function kies(i, terug) {
  lensView(i);
  sendLeaf(i);
  if (!terug && gekozen >= 0) spoor.push(gekozen); if (!terug && gekozen < 0) spoor.push(-1); $('#kgterug').disabled = !spoor.length;
  gekozen = i; hover = -1; st.knoop = g.n[i][2].nb != null ? 'nb:' + C.nb[g.n[i][2].nb].k : g.n[i][2].ds != null ? 'ds:' + C.ds[g.n[i][2].ds].id : g.n[i][0];
  if(g.n[i][2].cid)st.knoop=g.n[i][2].cid;
  const max = +$('#kgmax').value, vr = (VOORRANG[gk] || []).map(s => g.soorten.indexOf(s)), w = x => (g.universe && g.n[x][2].leaf!=null && g.n[i][2].nb!=null ? -1e6 : 0) + (vr.includes(g.n[x][1]) ? 1e7 : 0) + graad(x), uniek = l => [...new Set(l)], b1 = uniek(g.buur[i].map(b => b[0])).filter(x => x !== i && mag(x)).sort((a, b) => w(b) - w(a)); let ids = [i, ...b1.slice(0, max)], meer = '';
  if ($('#kgdiep').value === '2') { const b2 = uniek(b1.slice(0, 25).flatMap(x => g.buur[x].map(b => b[0]))).filter(x => mag(x) && !ids.includes(x)).sort((a, b) => w(b) - w(a)).slice(0, Math.max(0, max + 60 - ids.length)); ids = ids.concat(b2); meer = `, plus ${b2.length} punten op twee stappen`; }
  if(g.universe?.versions.includes(i)){
    const sample=g.universe.cases.slice(0,6);
    ids=uniek([i,...sample,...sample.map(c=>g.universe.first+g.n[c][2].leaf),...ids]).filter(mag).slice(0,max+1);
  }
  if(g.universe && g.n[i][2].leaf!=null){
    const leaf=g.universe.first+g.n[i][2].leaf;
    const tests=g.buur[leaf].filter(b=>b[1]===g.universe.rel+1).map(b=>b[0]);
    ids=uniek([...ids,leaf,...tests.slice(0,5),...(tests.length?g.universe.versions:[]),...g.buur[leaf].filter(b=>b[2]).map(b=>b[0])]).filter(mag);
  }
  if(g.n[i][2].cid){
    const related=g.buur[i].filter(([b])=>g.n[b][2].draft||['Spectraal signaal','MS/MS-spectrum','JEV · CPMG','Testcase'].includes(g.soorten[g.n[b][1]])).slice(0,8).map(b=>b[0]);
    ids=uniek([i,...related,...ids]).filter(mag);
  }
  zet(ids); $('#kgstand').textContent = `${Math.min(max, b1.length)} van ${b1.length} buren in beeld${meer}.`; kaart(i);
}
function kaart(i) {
  const n = g.n[i], f = n[2], per = {}; for (const [b, r, v] of g.buur[i]) { if (b === i) continue; const k = v ? g.rel[r] : 'van: ' + g.rel[r]; (per[k] = per[k] || new Set()).add(b); }
  const v = /^V\d+[a-z]*/.exec(n[0]), nb = f.nb != null ? C.nb[f.nb] : g.soorten[n[1]] === 'Notebookversie' && v ? C.nb.find(x => x.v === v[0] && x.b != null) || C.nb.find(x => x.v === v[0]) : null, ds = f.ds != null ? C.ds[f.ds] : C.ds.find(d => d.id === n[0]);
  $('#kgkaart').innerHTML = `<h3>${esc(n[0])}</h3><p>${vlag(g.soorten[n[1]])}</p>${f.t ? `<p>${esc(f.t)}</p>` : ''}${f.p ? `<p><code>${esc(f.p)}</code></p>` : ''}${f.eerst ? `<p class="small">Eerst gezien in ${esc(f.eerst)}.</p>` : ''}
${g.universe && f.leaf!=null?'<button class="btn" type="button" data-open3d>Bekijk in 3D, PCA en t-SNE</button>':''}
${f.cid?'<p class="small" style="overflow-wrap:anywhere">Knitweb CID · '+esc(f.cid)+'</p><button class="btn" type="button" data-bridge="'+esc(f.cid)+'">'+(gk==='chemfield'?'Toon in MOLGANG':'Toon in ChemField')+'</button>':''}
${f.draft?'<p>Beoordelingsopties · afwijzen, nader onderzoeken of ondersteunen. De CID is de voorgestelde vBank poll-ID.</p>':''}
${g.universe?g.buur[i].filter(b=>b[2]&&b[1]===g.universe.rel+3).map(b=>'<div><button class="lnk" data-knoop="'+b[0]+'">'+esc(g.n[b[0]][0])+'</button> · cos '+sc(b[3])+'</div>').join(''):''}
<div class="bar">${f.u ? `<a href="${esc(f.u)}" target="_blank" rel="noopener">${/github/.test(f.u) ? 'Open op GitHub' : 'Open bron'}</a>` : ''}${nb ? `<a href="${nblink(nb)}" target="_blank" rel="noopener">Open notebook</a><button type="button" class="btn" data-kat="nb|${esc(nb.k)}">Toon bronnen</button>` : ''}${ds ? `<button type="button" class="btn" data-kat="ds|${esc(ds.id)}">Toon metadata</button>` : ''}</div>
${Object.entries(per).sort((a, b) => (/importeert/.test(a[0]) - /importeert/.test(b[0])) || a[0].startsWith('van: ') - b[0].startsWith('van: ') || a[1].size - b[1].size).map(([k, s]) => { const l = [...s].sort((a, b) => graad(b) - graad(a)), t = k.startsWith('van: ') ? `Andersom, ${k.slice(5)}` : k[0].toUpperCase() + k.slice(1); return `<h4>${esc(t)} (${int(l.length)})</h4><ul>${l.slice(0, 40).map(x => knop(x)).join('')}${l.length > 40 ? `<li class="muted">en ${int(l.length - 40)} andere</li>` : ''}</ul>`; }).join('') || '<p class="muted">Dit punt heeft geen verbanden.</p>'}
${f.c && g.tekst ? (() => { const t = g.tekst.find(x => x[0] === f.c); return t ? `<h4>Tekst bij dit punt</h4><p class="small">${esc(t[1].slice(0, 900))}${t[1].length > 900 ? '…' : ''}</p>` : ''; })() : ''}`; $('#kgkaart').scrollTop = 0;
}
// LightRAG-style retrieval without a language model: BM25 over the stored text chunks, then the entities attached to the hits
const STOP = new Set('de het een en van in op te is dat die voor met aan als er zijn om bij of uit niet ook naar dan wat hoe welke waarom wordt worden door over deze dit maar mee meer telt veel zwaar kan the of and to a is in for on with'.split(' ')), woorden = s => norm(s).split(/[^a-z0-9_@]+/).filter(w => (w.length > 1 || /\d/.test(w)) && !STOP.has(w));
function vraagvak() {
  const v = $('#kvraag'); if (v.dataset.ok) return; v.dataset.ok = 1;
  v.innerHTML = `<form class="kf" style="grid-template-columns:minmax(0,1fr) auto;align-items:end"><label>Stel een vraag aan de kennisbank<input id="kvq" type="search" placeholder="Bijvoorbeeld: waarom telt klasse 2 zwaar mee?"></label><button class="btn" type="submit">Zoek</button></form><p class="small muted">Zoekt op woorden in ${int(g.tekst.length)} tekstfragmenten en toont de begrippen die erbij horen. Er komt geen taalmodel aan te pas, dus je krijgt bronteksten en geen geschreven antwoord.</p><div id="kvr"></div>`;
  $('form', v).addEventListener('submit', e => { e.preventDefault(); vraag($('#kvq').value); });
}
function vraag(q) {
  const G = D.lightrag, rij_ = woorden(q), w = [...new Set(rij_)], paar = rij_.slice(1).map((x, i) => rij_[i] + ' ' + x); if (!w.length) { $('#kvr').innerHTML = ''; return; }
  if (!G.ix) { G.ix = G.tekst.map(t => { const m = new Map(); const l = woorden(t[1]); l.forEach(x => m.set(x, (m.get(x) || 0) + 1)); return [m, l.length, ' ' + l.join(' ') + ' ']; }); G.gem = G.ix.reduce((a, b) => a + b[1], 0) / G.ix.length; }
  const N = G.ix.length, idf = w.map(x => { const n = G.ix.filter(d => d[0].has(x)).length; return Math.log(1 + (N - n + .5) / (n + .5)); }), r = G.ix.map((d, i) => [w.reduce((s, x, k) => { const f = d[0].get(x) || 0; return s + idf[k] * f * 2.2 / (f + 1.2 * (.25 + .75 * d[1] / G.gem)); }, 0) + paar.reduce((s, x) => s + (d[2].includes(' ' + x + ' ') ? 4 : 0), 0), i]).filter(x => x[0] > 0).sort((a, b) => b[0] - a[0]).slice(0, 6);
  const cs = new Set(r.map(x => G.tekst[x[1]][0])), hfd = new Set([...cs].map(c => c.split('#')[0])), ent = G.n.map((n, i) => i).filter(i => cs.has(G.n[i][2].c) || w.some(x => x.length > 2 && norm(G.n[i][0]).split(/[^a-z0-9_]+/).includes(x)) || (G.n[i][2].c && G.soorten[G.n[i][1]] === 'Hoofdstuk' && hfd.has(G.n[i][2].c.split('#')[0]))).slice(0, 60);
  const mark = s => esc(s).replace(new RegExp('\\b(' + w.join('|') + ')\\b', 'gi'), '<mark>$1</mark>');
  $('#kvr').innerHTML = r.length ? r.map(([s, i]) => { const t = G.tekst[i], [kop, ...rest] = t[1].split('\n'), body = rest.join(' ').replace(/\*\*|^#+ |`/g, '').trim(), p = Math.max(0, Math.min(...[...paar, ...w.filter(x => x.length > 2)].map((x, n) => { const k = norm(body).indexOf(x); return k < 0 ? 1e9 : k + (n < paar.length ? 0 : 1e6 * (paar.some(y => norm(body).includes(y)))); })) - 120); return `<div class="treffer"><b>${mark(kop.slice(0, 160))}</b><p>${p > 0 && p < 1e8 ? '…' : ''}${mark(body.slice(p < 1e8 ? p : 0, (p < 1e8 ? p : 0) + 520))}…</p><span class="muted">${esc(t[2])}</span></div>`; }).join('') : '<p>Geen fragment gevonden met deze woorden.</p>';
  if (ent.length) { gekozen = -1; const b = [...new Set(ent.flatMap(i => g.buur[i].map(x => x[0])))].filter(x => !ent.includes(x)).sort((a, c) => graad(c) - graad(a)).slice(0, Math.max(0, 70 - ent.length)); zet([...ent, ...b]); $('#kgstand').textContent = `${ent.length} begrippen bij deze vraag, met hun buren.`; $('#kgkaart').innerHTML = `<h3>Begrippen bij deze vraag</h3><ul>${ent.map(i => knop(i)).join('')}</ul>`; }
}
// ---------- molecules: one graph per released case, built in the page from kennis/moleculen.js ----------
const STAP = ['', 'in één stap', 'in twee stappen'], pct = x => dec(x / 100, 2);
function gevalgraaf(M) {
  if (!M.ix) { M.ix = new Map(M.cases.map((c, i) => [c[0], i])); gevalkiezer(M); }
  if (!M.ix.has(st.geval)) st.geval = M.cases[0][0];
  const i = M.ix.get(st.geval), [id, K, B, R] = M.cases[i], G = {titel: 'Moleculen', uitleg: M.uitleg, bron: M.bron, soorten: ['Kandidaat', 'Juiste antwoord', 'Trainingsbuur', 'Ringskelet', 'Formule', 'Stofgroep', 'Organisme', 'Gemeten stof'], rel: ['kandidaat op plaats', 'spectrum lijkt op', 'structuur lijkt op', 'bekend formuleverschil', 'enzymreactie (Rhea)', 'zelfde formule', 'zelfde ringskelet', 'stofgroep', 'gevonden in'], n: [], e: []}, nr = {};
  const punt = (k, l, s, info = {}) => { if (nr[k] == null) { nr[k] = G.n.length; G.n.push([l, s, info]); } return nr[k]; }, lijn = (a, b, r, w = 1) => G.e.push([a, b, r, w]);
  const waar = K.findIndex(k => k[5]), q = punt('q', id, 7, {t: waar < 0 ? 'Het juiste antwoord staat niet in de top 25.' : `Het juiste antwoord staat op plaats ${waar + 1}.`}), telF = {}, telS = {}; [...K.map(k => k[2]), ...B.map(b => b[2])].forEach(f => { telF[f] = (telF[f] || 0) + 1; }); K.forEach(k => { telS[k[3]] = (telS[k[3]] || 0) + 1; });
  const best = K.map((k, a) => R.filter(r => r[0] === a).sort((x, y) => y[2] - x[2])[0]);
  const kt = (k, a) => [`SMILES ${M.smiles[k[1]]}.`, best[a] ? `Meest verwante trainingsbuur: nummer ${best[a][1] + 1}, structuurgelijkenis ${pct(best[a][2])}${best[a][3] >= 0 ? `, formuleverschil ${M.delta[best[a][3]] === '0' ? 'geen (isomeer)' : M.delta[best[a][3]]}` : ''}.` : 'Geen verwante trainingsbuur.', k[6] ? `Te maken uit een bekende natuurstof ${STAP[k[6][0]] || ''} (${int(k[6][1])} routes).` : 'Niet bereikbaar uit bekende natuurstoffen.', k[7] ? `In LOTUS ${int(k[7][0])} keer gemeld, onder meer in ${M.familie[k[7][1]]}.` : ''].filter(Boolean).join(' ');
  const kn = K.map((k, a) => { const x = punt('k' + a, `${a + 1} · ${M.formule[k[2]]}`, k[5] ? 1 : 0, {t: kt(k, a), p: k[0]}); lijn(q, x, 0, 25 - a); return x; });
  const bn = B.map((b, a) => { const x = punt('b' + a, `buur ${a + 1} · ${M.formule[b[2]]}`, 2, {t: `SMILES ${M.smiles[b[1]]}. Spectrumgelijkenis ${pct(b[3])}.`, p: b[0]}); lijn(q, x, 1, b[3]); return x; });
  K.forEach((k, a) => { if (telF[k[2]] > 1) lijn(kn[a], punt('f' + k[2], M.formule[k[2]], 4), 5); if (k[3] >= 0 && telS[k[3]] > 1) lijn(kn[a], punt('s' + k[3], M.skelet[k[3]], 3, {t: `${telS[k[3]]} kandidaten delen dit skelet.`}), 6); lijn(kn[a], punt('g' + k[4], M.g27[k[4]].replace(/_/g, ' '), 5), 7); if (k[7]) lijn(kn[a], punt('o' + k[7][1], M.familie[k[7][1]], 6), 8, k[7][0]); });
  B.forEach((b, a) => { if (telF[b[2]] > 1) lijn(bn[a], punt('f' + b[2], M.formule[b[2]], 4), 5); lijn(bn[a], punt('g' + b[4], M.g27[b[4]].replace(/_/g, ' '), 5), 7); });
  R.forEach(([a, b, t, d, rh]) => { if (t >= 45) lijn(kn[a], bn[b], 2, t); if (d >= 0 && M.delta[d] !== '0') lijn(kn[a], bn[b], 3, t); if (rh) lijn(kn[a], bn[b], 4); });
  G.kort = `${id}: ${K.length} kandidaten, ${B.length} trainingsburen en wat ze verbindt.`;
  $('#kgv').value = id; $('#kgvt').innerHTML = K.map((k, a) => { const b = best[a]; return `<tr${k[5] ? ' class="cur"' : ''} data-knoop="${kn[a]}"><td class="num">${a + 1}</td><td>${esc(M.formule[k[2]])}${k[5] ? ' ' + vlag('juist antwoord') : ''}</td><td><code>${esc(M.smiles[k[1]])}</code></td><td class="num">${b ? pct(b[2]) : '–'}</td><td>${b && b[3] >= 0 ? (M.delta[b[3]] === '0' ? 'isomeer' : esc(M.delta[b[3]])) : '–'}</td><td>${k[6] ? STAP[k[6][0]] : '–'}</td><td>${k[7] ? esc(M.familie[k[7][1]]) : '–'}</td><td>${esc(M.g27[k[4]].replace(/_/g, ' '))}</td></tr>`; }).join('');
  $('#kgvn').textContent = `${G.n[q][2].t} Gegevens van ${id}:`; return G;
}
function gevalkiezer(M) {
  const plek = M.cases.map(c => c[1].findIndex(k => k[5]) + 1);
  $('#kgeval').innerHTML = `<div class="kf"><label>Testgeval<input id="kgv" list="kgvl" autocomplete="off"><datalist id="kgvl">${M.cases.map((c, i) => `<option value="${esc(c[0])}">${plek[i] ? 'antwoord op plaats ' + plek[i] : 'antwoord niet in de top 25'}</option>`).join('')}</datalist></label><label>Blader door<select id="kgvs"><option value="">Alle ${int(M.cases.length)} vrijgegeven gevallen</option><option value="1">Antwoord op plaats 1 (${int(plek.filter(x => x === 1).length)})</option><option value="2">Antwoord op plaats 2 tot 25 (${int(plek.filter(x => x > 1).length)})</option><option value="0">Antwoord niet in de top 25 (${int(plek.filter(x => !x).length)})</option></select></label></div><div class="bar"><button type="button" class="btn" data-stap="-1">Vorig geval</button><button type="button" class="btn" data-stap="1">Volgend geval</button><button type="button" class="btn" id="kgvo">Open de stap-voor-stapweergave</button></div>
<details open><summary id="kgvn"></summary><div class="table" style="max-height:340px;overflow:auto"><table><thead><tr><th class="num">Plaats</th><th>Formule</th><th>Structuur (SMILES)</th><th class="num">Beste buur</th><th>Formuleverschil</th><th>Uit natuurstof</th><th>Gevonden in</th><th>Stofgroep</th></tr></thead><tbody id="kgvt"></tbody></table></div><p class="small muted">“Beste buur” is de structuurgelijkenis (0 tot 1) met de meest verwante van de ${M.nb} trainingsmoleculen met het meest gelijkende spectrum. Klik op een rij om de kandidaat in de graaf te zien.</p></details>`;
  const naar = id => { st.geval = id; st.knoop = null; graaf('moleculen'); }, past = i => { const f = $('#kgvs').value; return f === '' || (f === '0' ? !plek[i] : f === '1' ? plek[i] === 1 : plek[i] > 1); }, stap = d => { const n = M.cases.length; let i = M.ix.get(st.geval); for (let t = 0; t < n; t++) { i = (i + d + n) % n; if (past(i)) return naar(M.cases[i][0]); } };
  $('#kgv').addEventListener('change', e => { const v = e.target.value.trim().toUpperCase(); M.ix.has(v) ? naar(v) : (e.target.value = st.geval); }); $('#kgvs').addEventListener('change', () => { if (!past(M.ix.get(st.geval))) stap(1); });
  $('#kgeval').addEventListener('click', e => { const b = e.target.closest('[data-stap]'); if (b) stap(+b.dataset.stap); }); $('#kgvo').onclick = () => { const id = st.geval; deel(''); if (window.H15) window.H15.open(id, 0, true); };
}
$('#kgtabs').addEventListener('click', e => { const b = e.target.closest('[data-graaf]'); if (b) { st.knoop = null; graaf(b.dataset.graaf); } });
$('#evbar').addEventListener('click',e=>{
  const i=g?.ev?.targets[e.target.dataset.ev];
  if(i!=null){kies(i);$('#kgclassic').scrollIntoView();}
});
$('#kgkaart').addEventListener('click',async e=>{
  if(!e.target.dataset.bridge)return;
  await graaf(gk==='chemfield'?'molgang':'chemfield',e.target.dataset.bridge);
  $('#kgclassic').scrollIntoView();
});
$('#kgrafen').addEventListener('click', e => { if(e.target.closest('[data-open3d]'))showUniverse(true); const k = e.target.closest('[data-knoop]'), c = e.target.closest('[data-kat]'); if (k) kies(+k.dataset.knoop); if (c) { const [s, id] = c.dataset.kat.split('|'); st.ds = s === 'ds' ? id : null; st.nb = s === 'nb' ? id : null; st.sub = 'bronnen'; deel('data'); } });
$('#kgzoek').addEventListener('input', e => { const q = norm(e.target.value).split(/\s+/).filter(Boolean); if (!q.length || !g) { $('#kgtreffers').innerHTML = ''; return; } const r = g.q.map((t, i) => i).filter(i => q.every(w => g.q[i].includes(w))).sort((a, b) => (g.q[b].startsWith(q[0]) - g.q[a].startsWith(q[0])) || graad(b) - graad(a)); $('#kgtreffers').innerHTML = r.slice(0, 24).map(i => `<button type="button" class="chip" data-knoop="${i}">${esc(g.n[i][0])} <span class="muted">${esc(g.soorten[g.n[i][1]])}</span></button>`).join('') + (r.length > 24 ? `<span class="muted">en ${int(r.length - 24)} andere</span>` : r.length ? '' : '<span class="muted">Niets gevonden in deze graaf.</span>'); });
$('#kgzoek').addEventListener('keydown', e => { if (e.key === 'Enter') { const b = $('#kgtreffers [data-knoop]'); if (b) kies(+b.dataset.knoop); } });
const opnieuw = () => gekozen >= 0 ? kies(gekozen, true) : overzicht();
$('#kglegenda').addEventListener('change', e => { const s = +e.target.dataset.soort; e.target.checked ? uit.delete(s) : uit.add(s); opnieuw(); });
$('#kgmax').onchange = $('#kgdiep').onchange = opnieuw; $('#kgover').onclick = () => { spoor = []; $('#kgterug').disabled = true; overzicht(); };
$('#kgterug').onclick = () => { const i = spoor.pop(); $('#kgterug').disabled = !spoor.length; i == null || i < 0 ? overzicht() : kies(i, true); };
const schaal = (f, x = doek.clientWidth / 2, y = doek.clientHeight / 2) => { const z = Math.min(8, Math.max(.08, zoom * f)); ox = x - (x - ox) * z / zoom; oy = y - (y - oy) * z / zoom; zoom = z; teken(); };
$('#kguit').onclick = () => schaal(1 / 1.3); $('#kgin').onclick = () => schaal(1.3); $('#kgpas').onclick = () => { pas(); teken(); };
const bij = e => { const r = doek.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let b = -1, m = 196; P.forEach((p, i) => { const q = (ox + zoom * p.x - x) ** 2 + (oy + zoom * p.y - y) ** 2; if (q < m) { m = q; b = i; } }); return b; };
let sleep = null;
doek.addEventListener('pointerdown', e => { const i = bij(e); sleep = {x: e.clientX, y: e.clientY, i, weg: 0}; doek.setPointerCapture(e.pointerId); });
doek.addEventListener('pointermove', e => { if (sleep) { const dx = e.clientX - sleep.x, dy = e.clientY - sleep.y; sleep.weg += Math.abs(dx) + Math.abs(dy); sleep.x = e.clientX; sleep.y = e.clientY; if (sleep.weg > 4) { if (sleep.i >= 0) { P[sleep.i].x += dx / zoom; P[sleep.i].y += dy / zoom; } else { ox += dx; oy += dy; } teken(); } } else { const i = bij(e); if (i !== hover) { hover = i; doek.style.cursor = i >= 0 ? 'pointer' : 'grab'; teken(); } } });
doek.addEventListener('pointerup', () => { const s = sleep; sleep = null; if (s && s.weg <= 4 && s.i >= 0) kies(P[s.i].i); }); doek.addEventListener('pointerleave', () => { if (!sleep && hover >= 0) { hover = -1; teken(); } });
doek.addEventListener('wheel', e => { e.preventDefault(); const r = doek.getBoundingClientRect(); schaal(Math.exp(-e.deltaY * .0015), e.clientX - r.left, e.clientY - r.top); }, {passive: false});
doek.addEventListener('keydown', e => { const s = {ArrowLeft: [40, 0], ArrowRight: [-40, 0], ArrowUp: [0, 40], ArrowDown: [0, -40]}[e.key]; if (s) { e.preventDefault(); ox += s[0]; oy += s[1]; teken(); } if (e.key === '+') schaal(1.3); if (e.key === '-') schaal(1 / 1.3); });
window.addEventListener('resize', () => { if (st.deel === 'grafen' && g) teken(); });

deel(st.deel);
if (st.deel) { let n = 0; const t = setInterval(() => { if (window.H15 || ++n > 60) { clearInterval(t); hash(); } }, 250); }   // app.js writes its own hash once, when its data arrives
window.KENNIS = {deel, graaf, vraag, st, D, beeld: () => ({punten: P.length, verbanden: E.length, gekozen})};
})();
