"""UI test of the links per notebook and per test case in 00_index.html (Playwright, Chrome). Claude 0440f7, 13-12-2026.   test_notebooklink.py [SCREENSHOT_DIR]"""
import sys; from pathlib import Path; from playwright.sync_api import sync_playwright
P = 'file://' + str(Path(__file__).resolve().parents[2] / '00_index.html'); S = Path(sys.argv[1]) if len(sys.argv) > 1 else None; fout = []
def ok(naam, x, extra=''):
    print('goed ' if x else 'FOUT ', naam, extra, flush=True)
    if not x: fout.append(naam)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', headless=True); c = b.new_context(viewport={'width': 1400, 'height': 1000}); t = c.new_page(); log = []; t.on('console', lambda m: log.append(m.type + ': ' + m.text) if m.type in ('error', 'warning') else None); t.on('pageerror', lambda e: log.append('pageerror: ' + str(e)))
    def naar(h, nieuw=True):
        if nieuw: t.goto('about:blank'); t.goto(P + h)
        else: t.evaluate('h => { location.hash = h }', h)
        t.wait_for_function('window.H15 && H15.cur() && document.querySelector("#linkregel a")', timeout=60000); t.wait_for_timeout(700)
    st = lambda: t.evaluate('''() => ({punt: document.getElementById('punt').value, case: H15.cur().id, kop: document.querySelector('#stapinhoud h3').textContent, hash: location.hash, link: document.querySelector('#linkregel a').href, tab: document.querySelector('[data-view][aria-selected=true]')?.dataset.view, lek: document.getElementById('lek').hidden})''')
    naar('#tab=MRR0-02&case=U5K_0007&stap=9'); x = st(); ok('link van de eigenaar opent case en stap', x['case'] == 'U5K_0007' and x['kop'].startswith('9.') and x['tab'] == 'MRR0-02', str(x))
    V = t.evaluate('H15_NB.ids'); print('notebooks met testcases', V)
    for v in V:
        naar(f'#notebook={v}&tab=MRR0-02&case=U5K_0007&stap=9'); x = st(); ok(f'{v}: link kiest het notebook', x['punt'] == v and x['case'] == 'U5K_0007' and x['kop'].startswith('9.') and f'notebook={v}' in x['link'], x['link'].split('#')[1]); u = t.evaluate("() => [...document.querySelectorAll('#stapinhoud table tbody tr')].map(r => r.innerText.replace(/\\s+/g, ' '))"); ok(f'{v}: uitkomst staat bij stap 9', any(r.startswith(v + ' eindlijst') for r in u), str([r for r in u if r.startswith(v)][:1]))
        n = t.evaluate("document.querySelectorAll('#linkregel span a').length"); ok(f'{v}: link naar de cel in het notebook', n >= 1)
        naar(f'#notebook={v}&case=U5K_0007&stap=6'); ok(f'{v}: eindlijst heeft 25 regels', t.evaluate("document.querySelectorAll('#stapinhoud table tbody tr').length") == 25)
        if S: t.locator('#loop').screenshot(path=str(S / f'{v}_stap6.png'))
    naar('#notebook=V39cp&case=U5K_0016&stap=5'); ok('zonder tab volgt de klasse uit de rang', st()['tab'] == 'MRR08-10', st()['tab']); naar('#notebook=V39da&tab=MRR08-10&case=U5K_0015&stap=2', False); x = st(); ok('nieuwe link in hetzelfde tabblad werkt', x['punt'] == 'V39da' and x['case'] == 'U5K_0015' and x['kop'].startswith('2.') and x['tab'] == 'MRR08-10', x['hash'])
    naar('#notebook=V39cv'); ok('V39cv zonder open cases geeft uitleg', not st()['lek'], t.evaluate("document.getElementById('lek').innerText")[:120]); naar('#sim=Z70&tab=MRR0-02&case=U5K_0007&stap=9'); x = st(); ok('sim-link van Codex blijft werken', x['punt'] == 'Z70' and 'sim=Z70' in x['link'] and 'notebook' not in x['link'], x['link'].split('#')[1])
    naar('#notebook=V39da&tab=MRR0-02&case=U5K_0007&stap=9'); t.click('#volgendec'); t.wait_for_timeout(500); x = st(); ok('volgende case past de link aan', x['case'] != 'U5K_0007' and x['case'] in x['link'], x['link'].split('#')[1]); h = t.evaluate("document.querySelector('#rijen a.lnk').getAttribute('href')"); ok('regel in de tabel is een echte link', h.startswith('#notebook=V39da') and 'stap=9' in h, h); t.click('#nbblok a[href*="notebook=V39cq"]'); t.wait_for_timeout(700); ok('tabel: ander notebook kiezen', st()['punt'] == 'V39cq', st()['hash']); c.grant_permissions(['clipboard-read', 'clipboard-write']); t.click('#kopieerlink'); t.wait_for_timeout(200); ok('kopieerknop', t.evaluate("document.getElementById('kopieerlink').textContent") == 'Gekopieerd')
    naar('#tab=vergelijk&a=V39cp&b=V39da'); ok('vergelijken kent de nieuwe notebooks', t.evaluate("!document.getElementById('vgl').hidden && document.getElementById('vgl').innerText.includes('V39da')"))
    if S: naar('#notebook=V39da&tab=MRR0-02&case=U5K_0007&stap=9'); t.locator('#nbblok').screenshot(path=str(S / 'tabel.png')); t.locator('#loop').screenshot(path=str(S / 'stap9.png'))
    log = [x for x in log if 'favicon' not in x]; ok('geen fouten in de console', not log, str(log[:4])); b.close()
print('ALLES GOED' if not fout else f'{len(fout)} FOUT: {fout}'); sys.exit(bool(fout))
