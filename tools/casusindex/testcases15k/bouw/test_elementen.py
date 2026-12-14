from playwright.sync_api import sync_playwright
from pathlib import Path
import csv
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page()
 p.set_default_timeout(12000)
 errors=[]
 p.on('pageerror',lambda e: errors.append(str(e)))
 p.goto((Path.cwd().parent/'00_index.html').as_uri()+'#tab=MRR0-02&case=U5K_0007&stap=9&sim=Z70&element=alle')
 p.wait_for_selector('#elData table')
 print(p.locator('#elData table').first.inner_text())
 for e,n in {'F':266,'Cl':166,'Br':42,'I':1,'C':1229,'':1229}.items():
  p.select_option('#elPick',e)
  assert sum(int(x.split()[0].replace('.','')) for x in p.locator('#tabs span').all_text_contents())==n
  assert p.locator('#elData table').count()==(3 if e else 2)
 for key,count in [('lost',27),('won',170),('second',195),('miss',53),('',1229)]:
  p.select_option('#elMove',key)
  assert p.evaluate('H15.shown().length')==count
 with p.expect_download() as dl:p.click('#elCSV')
 path=Path.home()/'outputs/CASMI26/smile_u1229/CASMI26-elementen.csv'
 dl.value.save_as(path)
 rows=list(csv.reader(path.open(encoding='utf-8-sig'),delimiter=';'))
 for r in rows[1:]:
  assert int(r[2])==sum(map(int,r[6:11])) and int(r[11])-int(r[12])==int(r[13])
 print(len(rows)-1,'rows',errors)
 assert not errors
 b.close()
