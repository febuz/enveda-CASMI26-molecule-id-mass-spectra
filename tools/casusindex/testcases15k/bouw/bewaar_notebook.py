#!/usr/bin/env python3
"""Copy of the whole page per own notebook version (V39da and later), next to its ipynb: ~/outputs/CASMI26/<version>_<date>/15000cases_<version>_U/. APFS clones, so almost no disk space. Internal (answers from the training data). Claude 0440f7, 13-12-2026.
  bewaar_notebook.py [VERSION ...]      without names: every version with test cases. The page itself comes from nb_export.py (node2) and nb_html.py (here)."""
import sys, json, gzip, base64, re, hashlib, shutil, subprocess, datetime as dt; from pathlib import Path
PAGINA = Path(__file__).resolve().parents[2]; DOEL = Path.home() / 'outputs/CASMI26'; D = json.loads(gzip.decompress(base64.b64decode(re.search(r'"([A-Za-z0-9+/=]{100,})"', (PAGINA / 'testcases15k/notebooks/index.js').read_text()).group(1)))); MIS = ('.DS_Store', '00_index_20261209_origineel.html'); h = lambda m: {str(p.relative_to(m)): hashlib.sha256(p.read_bytes()).hexdigest() for p in m.rglob('*') if p.is_file() and p.name not in (*MIS, 'VERSIE.json')}; echt = h(PAGINA)
for r in D['nb']:
    if not r.get('n') or (sys.argv[1:] and r['v'] not in sys.argv[1:]): continue
    ip = Path(r['ipynb'].removeprefix('file://')); assert hashlib.sha256(ip.read_bytes()).hexdigest() == r['sha'], 'ipynb changed'; doel = ip.parent / f"15000cases_{r['v']}_U"; nieuw = ip.parent / f'.{doel.name}.nieuw'; shutil.rmtree(nieuw, ignore_errors=True); nieuw.mkdir()
    for p in sorted(PAGINA.iterdir()):
        if p.name not in MIS: subprocess.run(['cp', '-cRp', str(p), str(nieuw / p.name)], check=True)
    assert h(nieuw) == echt, 'copy differs'; rg = [x[r['v']] for x in D['r'].values()]
    (nieuw / 'VERSIE.json').write_text(json.dumps({'versie': r['v'], 'notebook': ip.name, 'notebook_sha256': r['sha'], 'testset': 'U, open cases', 'cases': len(rg), 'mrr25': round(sum(1 / x for x in rg if x) / len(rg), 4), **{f'top{k}': round(sum(bool(x) and x <= k for x in rg) / len(rg), 4) for k in (1, 5, 25)}, 'hoe_gemeten': r['hoe'], 'stand_data': D['made'], 'bewaard': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'), 'openen': f"00_index.html#notebook={r['v']}&tab=MRR0-02", 'let_op': 'Intern. Geen voorspelling van de leaderboardscore.'}, indent=1, ensure_ascii=False))
    shutil.rmtree(doel, ignore_errors=True); nieuw.rename(doel); print('backup', doel, round(sum(1 / x for x in rg if x) / len(rg), 4), flush=True)
