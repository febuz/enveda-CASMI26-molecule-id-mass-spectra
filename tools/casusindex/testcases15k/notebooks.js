// Links per notebook version and per test case: #notebook=V39dc&tab=MRR0-02&case=U5K_0007&stap=9 (owner, 13-12-2026).
// Data: testcases15k/notebooks (bouw/nb_export.py on node2, bouw/nb_html.py here). app.js calls laad() once, vul() per case and draws the rest itself.
(() => {
const BASE = 'testcases15k/notebooks/', ruw = {}, $ = id => document.getElementById(id);
const CEL = [['0', '1', '1z', '2', '3'], ['4'], ['5'], ['6', '7', '8', '10'], ['10c'], ['11a', '11'], [], [], ['11']];      // stages of the notebook behind each step of the walkthrough
let D, A;
window.NB_INDEX = b => { ruw.index = b; }; window.NB_DEEL = (n, b) => { ruw[n] = b; };
const N = window.H15_NB = {ids: [], van: p => p === 'production' ? 'V39co' : p, naar: v => v === 'V39co' ? 'production' : v, info: v => D && D.nb.find(x => x.v === v),
  async laad(rows, app) {
    A = app; await A.addScript(BASE + 'index.js?t=' + Date.now()); D = await A.unpack(ruw.index); N.made = D.made;
    const id = new Map(rows.map(r => [r.id, r])); N.ids = D.nb.filter(x => x.hoe && x.n).map(x => x.v);
    for (const [m, r] of Object.entries(D.r)) { const q = id.get(m); if (!q || q.lvl === 4) throw new Error('notebookgegevens passen niet bij deze testset: ' + m); for (const v of N.ids) if (v in r) q.rk[v] = r[v]; }
    return N.ids.map(v => [v, v + ' eindlijst']);
  },
  async vul(c) {      // adds the lists of these notebooks to the case from the log
    if (!D || c.nbok || !(c.id in D.deel)) return; const n = D.deel[c.id];
    if (!ruw[n]) await A.addScript(`${BASE}${n}.js?v=${encodeURIComponent(D.made)}`); if (typeof ruw[n] === 'string') ruw[n] = A.unpack(ruw[n]);
    const x = (await ruw[n])[c.id]; c.nbok = 1;
    for (const v of N.ids) { if (v in x.l) c.l[v] = x.l[v]; if (v in D.r[c.id]) c.rk[v] = D.r[c.id][v]; }
    for (const [k, q] of Object.entries(x.c)) c.c[k] = {...q, ...(c.c[k] || {}), ...(q.mk ? {mk: q.mk} : {})};
  },
  url: keys => location.href.split('#')[0] + '#' + new URLSearchParams(Object.entries(keys).filter(x => x[1] != null)),
  cellen(v, step) { const x = N.info(v); return x && x.html ? CEL[step].filter(s => x.cel[s]).map(s => `<a href="${A.esc(x.html)}#cel-${x.cel[s][0]}" target="_blank" rel="noopener">cel ${x.cel[s][0]}: ${A.esc(x.cel[s][1])}</a>`) : []; },
  tabel(nu) {
    if (!D) return; let b = $('nbblok');
    if (!b) { b = document.createElement('details'); b.id = 'nbblok'; b.open = true; $('lek').after(b); }
    const rk = v => A.rows().filter(r => N.naar(v) in r.rk).map(r => r.rk[N.naar(v)]), g = x => x.length ? x.reduce((a, r) => a + (r ? 1 / r : 0), 0) / x.length : null;
    b.innerHTML = `<summary>Testcases per notebook</summary><p>Elke regel opent dezelfde open testcases met de eindlijst van dat notebook. Onder ‘Case doorlopen’ staat per case een link die je kunt kopiëren.</p><div class="table"><table><thead><tr><th>Notebook</th><th>Testcases</th><th class="num">Cases</th><th class="num">MRR@25</th><th class="num">Plaats 1</th><th class="num">Buiten top 25</th><th class="num">Leaderboard</th><th>Open</th></tr></thead><tbody>${D.nb.map(x => { const r = rk(x.v), m = g(r); return `<tr class="${x.v === nu ? 'cur' : ''}"><td><b>${A.esc(x.v)}</b><br><span class="muted">${A.esc(x.t)}</span></td><td>${r.length ? `<a href="${N.url({notebook: x.v, tab: 'MRR0-02'})}">Bekijk cases</a>` : `<span class="muted">${A.esc(x.geen || 'nog niet gedraaid')}</span>`}</td><td class="num">${r.length ? A.int(r.length) : '–'}</td><td class="num">${m == null ? '–' : A.num(m)}</td><td class="num">${r.length ? A.int(r.filter(q => q === 1).length) : '–'}</td><td class="num">${r.length ? A.int(r.filter(q => q == null).length) : '–'}</td><td class="num">${x.lb ? A.num(x.lb) : '–'}<br><span class="muted">${A.esc(x.st || '')}</span></td><td>${x.html ? `<a href="${A.esc(x.html)}" target="_blank" rel="noopener">notebook</a> · <a href="${A.esc(x.kaggle)}" target="_blank" rel="noopener">Kaggle</a>` : x.kaggle ? `<a href="${A.esc(x.kaggle)}" target="_blank" rel="noopener">Kaggle</a>` : '–'}</td></tr>`; }).join('')}</tbody></table></div><p class="small muted">Deze cases komen uit de trainingsdata; de MRR is geen voorspelling van de leaderboardscore. V39da, V39db en V39dc: ranker buiten de fold. In deze cases staat de waarheid bijna altijd in onze database. Zelf gemaakte stoffen (V39db, V39dc) kunnen hier dus vooral kosten; hun winst zit bij stoffen die in geen database staan. dj_slag-v3: buiten de vouw op de 1.162 open cases uit U0 (5 vouwen × 3 herhalingen); de andere 67 hebben geen lijst. Stand ${A.esc(D.made.replace('T', ' '))}.</p>`;
  },
  knop(keys, v, step, naam) {      // the link of this case, with a copy button, and the notebook cells behind this step
    let p = $('linkregel'); if (!p) { p = document.createElement('div'); p.id = 'linkregel'; p.className = 'bar small'; document.querySelector('#loop .pick').after(p); }
    const u = N.url(keys), c = N.cellen(v, step), x = N.info(v); p.innerHTML = `<button type="button" class="btn" id="kopieerlink">Kopieer link</button><a href="${A.esc(u)}">${A.esc(naam)}</a>${c.length ? `<span>Notebook ${A.esc(v)}: ${c.join(' · ')}</span>` : ''}`;
    if (x && x.hoe) p.title = x.hoe; else p.removeAttribute('title');
    $('kopieerlink').onclick = async e => { const b = e.currentTarget; try { await navigator.clipboard.writeText(u); b.textContent = 'Gekopieerd'; } catch (err) { prompt('Kopieer de link:', u); } setTimeout(() => b.textContent = 'Kopieer link', 1500); };
  }};
})();
