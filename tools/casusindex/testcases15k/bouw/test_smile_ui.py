from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page(viewport=dict(width=1450,height=950))
 p.on('pageerror',lambda e: print('ERROR',e,flush=True))
 p.goto((Path.cwd().parent/'00_index.html').as_uri()+'#kennis=grafen&graaf=molgang')
 p.set_default_timeout(26000)
 def hit(selector):
    p.locator(selector).first.evaluate('b=>b.click()')
 p.wait_for_selector('#evbar:not([hidden])')
 for key in ['jev','val','spectra','model','vote']:
    hit('[data-ev="'+key+'"]')
    p.wait_for_function("!document.querySelector('#smFacts').textContent.includes('laden')")
    print(key,p.locator('#smFacts').inner_text()[:130],p.locator('#smPath').inner_text()[:80],flush=True)
    assert 'Bronrecord' in p.locator('#smFacts').text_content()
    if key=='jev':
       hit('#smPin')
       hit('#smCoverage')
       print('COVERAGE',p.inner_text('#smCoverage'))
    if key=='spectra':
       p.wait_for_selector('#smA',state='attached')
       p.select_option('#smVersion','V39cu')
       p.select_option('#smB',index=2)
       print(p.locator('#smDiff').inner_text()[:170])
       hit('#smDraw')
       assert 'SMILE' in p.inner_text('#kgstand')
       hit('#smBench summary')
       p.wait_for_selector('#smBench table')
       print(p.inner_text('#smBench'))

 assert '1 stap' in p.locator('#smPath').inner_text()
 hit('#mgexample')
 print(p.locator('#smPath').inner_text()[:220],flush=True)
 hit('[data-open3d]')
 print('maps',p.locator('#mgframe iframe').count())
 frame=p.frame_locator('#mgframe iframe')
 frame.locator('#mapread').wait_for()
 p.wait_for_timeout(1700)
 print(frame.locator('#mapread').inner_text()[:130])
 print('maps',frame.locator('canvas').count())
 hit('#mgclose')
 p.wait_for_function("location.hash.includes('graaf=codegraph')")
 hit('[data-bridge]')
 p.wait_for_function("location.hash.includes('graaf=chemfield')")
 p.wait_for_function("document.querySelector('#smFacts')?.innerText.includes('casmi-case')")
 print('ChemField OK',p.url)
 assert 'graaf=chemfield' in p.url
 b.close()
