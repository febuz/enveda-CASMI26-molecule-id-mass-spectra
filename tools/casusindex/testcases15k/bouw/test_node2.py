from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page()
 p.set_default_timeout(12000)
 p.on('pageerror',lambda e: print(e))
 p.goto((Path.cwd().parent/'00_index.html').as_uri()+'#tab=MRR0-02&case=U5K_0007&stap=9&sim=Z70')
 p.wait_for_selector('#mols section',state='attached')
 print(p.url,p.inner_text('#mols')[:220])
 for k in ['Z70','Z70J','F','fusion','Z50J','Z50','V39cp']:
  p.select_option('#punt',k)
  print(k,p.locator('#tabs span').all_text_contents()[:5])
 b.close()
