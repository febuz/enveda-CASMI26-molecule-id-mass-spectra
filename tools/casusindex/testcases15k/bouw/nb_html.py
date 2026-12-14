#!/usr/bin/env python3
"""Readable local copy of each notebook, with one anchor per cell (#cel-29) and a link to its test cases in the case index. Standard library only. Claude 0440f7, 13-12-2026.   nb_html.py versies.json"""
import sys, json, html, re, hashlib, shutil; from pathlib import Path
OUT, EXP = Path('/Users/develuse/outputs/CASMI26'), Path('/Users/develuse/Kaggle/CASMI/CASMI2026/experiments'); PAGE = OUT / 'output/pdf/casmi26_455_extra_20261209/00_index.html'; V = json.loads(Path(sys.argv[1]).read_text()); e = html.escape
CSS = 'body{font:15px/1.5 Arial,sans-serif;color:#183143;max-width:1080px;margin:24px auto;padding:0 18px}a{color:#086c66}pre{background:#f4f8f8;border:1px solid #d1e2e4;border-radius:8px;padding:10px;overflow:auto;font-size:12.5px;max-height:640px}section{border-top:1px solid #d1e2e4;padding-top:8px;margin-top:18px}section:target{background:#fff8e8}h1{font:26px Georgia,serif}.nr{color:#4f6573;font-size:13px}nav li{margin:2px 0}.md{white-space:pre-wrap}'
for r in V:
    if 'bron' not in r: continue
    src = EXP / r['bron'] / 'notebook.ipynb'
    if not src.is_file(): src = next((EXP / r['bron']).glob('*.ipynb'))
    raw = src.read_bytes(); nb = json.loads(raw); meta = json.loads((EXP / r['bron'] / 'kernel-metadata.json').read_text()); naam = meta['id'].split('/')[1]; d = OUT / r['map']; d.mkdir(exist_ok=True); ip = d / f'{naam}.ipynb'; r['sha'] = hashlib.sha256(raw).hexdigest()
    if not ip.is_file(): shutil.copy2(src, ip)
    r['kopie_gelijk'] = hashlib.sha256(ip.read_bytes()).hexdigest() == r['sha']; cel, toc, body = {}, [], []
    for i, c in enumerate(nb['cells']):
        s = ''.join(c['source']); k = s.strip().split('\n')[0].lstrip('#> ').strip('* ')
        m = re.match(r'#+\s*Stage\s+(\d+[a-z]*)', s.strip())
        if m and m[1] not in cel and (c['cell_type'] == 'markdown' or i < 2): cel[m[1]] = [i, k[:110]]; toc.append(f'<li><a href="#cel-{i}">Cel {i}: {e(k[:110])}</a></li>')
        t = f'<div class="md">{e(s)}</div>' if c['cell_type'] == 'markdown' else f'<pre>{e(s)}</pre>' if len(s) < 60000 else f'<details><summary>{len(s):,} tekens code</summary><pre>{e(s)}</pre></details>'; body.append(f'<section id="cel-{i}"><span class="nr">Cel {i} · {"tekst" if c["cell_type"] == "markdown" else "code"}</span>{t}</section>')
    link = f'file://{PAGE}#notebook={r["v"]}&tab=MRR0-02'; h = d / f'{naam}.html'
    h.write_text(f'<!doctype html><html lang="nl"><meta charset="utf-8"><title>{r["v"]} · {e(naam)}</title><style>{CSS}</style><h1>{r["v"]}: {e(r["t"])}</h1><p>{"" if "geen" in r else f"""<a href="{e(link)}"><b>Testcases van dit notebook</b></a> · """}<a href="https://www.kaggle.com/code/{e(meta["id"])}" target="_blank" rel="noopener">Open op Kaggle</a> · <a href="{e(ip.name)}">ipynb</a></p><p class="nr">sha256 {r["sha"]}</p><nav><ul>{"".join(toc)}</ul></nav>{"".join(body)}</html>', encoding='utf-8'); r.update(html=f'file://{h}', ipynb=f'file://{ip}', kaggle=f'https://www.kaggle.com/code/{meta["id"]}', cel=cel); print(r['v'], naam, r['sha'][:12], 'kopie gelijk', r['kopie_gelijk'], 'stages', list(cel), round(h.stat().st_size / 1e3), 'kB')
Path(sys.argv[1]).with_name('versies_vol.json').write_text(json.dumps(V, ensure_ascii=False, indent=1))
