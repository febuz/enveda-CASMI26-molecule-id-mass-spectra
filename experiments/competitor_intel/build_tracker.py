"""Pseudonymous leaderboard tracker (owner 22-11): every team and member becomes a public 'vote-bank' token; one HTML page
with all teams, search/filter, and a tab per opened team (rank, score, submissions, member tokens, history, anonymised notes).

Privacy: names never leave this machine. Tokens = bech32-style base32 of HMAC-SHA256(secret salt, id); the salt and the
token->name map live in ~/.casmi26_private (outside git). Research notes shown in the page must be anonymised
(expertise category + method signals; no names, affiliations or paper titles). Rank and score remain public Kaggle facts.
Snapshots: every run appends rank/score/submissions per token to ~/.casmi26_private/lb_history.jsonl (movement over time).
Usage: python build_tracker.py --lb <leaderboard.csv> [--notes notes.json] --out docs/competitors/leaderboard_tokens.html
"""
from pathlib import Path
import argparse, csv, hashlib, hmac, json, os, re, secrets, time

PRIV = Path.home()/'.casmi26_private'; SALT = PRIV/'tracker_salt.bin'; MAP = PRIV/'token_map.json'; HIST = PRIV/'lb_history.jsonl'
OWN_USER = 'develuse'
B32 = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l'   # bech32 alphabet


def salt():
    PRIV.mkdir(exist_ok=True)
    if not SALT.exists():
        SALT.write_bytes(secrets.token_bytes(32)); os.chmod(SALT, 0o600)
    return SALT.read_bytes()


def token(kind, ident, key):
    d = hmac.new(key, f'{kind}:{ident}'.encode(), hashlib.sha256).digest()[:15]
    bits = int.from_bytes(d, 'big'); s = ''.join(B32[(bits >> (5*i)) & 31] for i in range(24))[::-1]
    return ('vb1' if kind == 'team' else 'vbm1') + s


NOPAPER = ('geen', '–', '-', 'n/a', 'none', '')


def count_papers(note):
    s = (note or {}).get('papers', '') or ''
    if s.strip().lower().startswith(NOPAPER[:1]) or s.strip() in NOPAPER:
        return 0
    return len([x for x in re.split(r';', s) if x.strip() and not x.strip().lower().startswith('geen')])


def count_writings(note, meta):
    s = ' '.join(str((note or {}).get(k, '')) for k in ('papers', 'profiel', 'methodesignalen')).lower()
    n = sum(s.count(w) for w in ('writeup', 'oplossingsrepo', 'solution', 'notebook', 'dataset'))
    if meta:
        n += sum(len(m.get('casmi_kernels', [])) + len(m.get('casmi_datasets', [])) for m in meta.get('members', []))
    return n


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--lb', type=Path, required=True); ap.add_argument('--notes', type=Path, default=None)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args()
    key = salt(); rows = list(csv.DictReader(a.lb.open(encoding='utf-8-sig')))
    tmap = json.loads(MAP.read_text()) if MAP.exists() else {}
    notes = json.loads((a.notes or PRIV/'research_notes.json').read_text()) if (a.notes or PRIV/'research_notes.json').exists() else {}
    ovr = {k: v for k, v in (json.loads((PRIV/'overrides.json').read_text()) if (PRIV/'overrides.json').exists() else {}).items() if not k.startswith('_')}
    meta = json.loads((PRIV/'meta_profiles.json').read_text()) if (PRIV/'meta_profiles.json').exists() else {}
    for k, v in ovr.items():   # owner's own research replaces inferred fields; marked in the page
        notes.setdefault(k, {}).update({**v, '_override': sorted(v)})
    snap_t = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()); hist_rows = []; teams = []
    prev = {}
    if HIST.exists():
        for line in HIST.read_text().splitlines():
            r = json.loads(line); prev.setdefault(r['tok'], []).append(r)
    for r in rows:
        tt = token('team', r['TeamId'], key); members = [m for m in (r['TeamMemberUserNames'] or '').split(',') if m]
        mt = [token('member', m, key) for m in members]
        tmap[tt] = {'team': r['TeamName'], 'team_id': r['TeamId']}
        for m, t in zip(members, mt):
            tmap[t] = {'member': m}
        rec = {'tok': tt, 'rank': int(r['Rank']), 'score': float(r['Score']), 'subs': int(r['SubmissionCount']), 'last': r['LastSubmissionDate'],
               'members': mt, 'own': OWN_USER in members, 'note': notes.get(r['TeamId'])}
        rec['np'] = count_papers(rec['note']); rec['nw'] = count_writings(rec['note'], meta.get(r['TeamId']))
        rec['bg'] = (rec['note'] or {}).get('_bg', ''); rec['al'] = (rec['note'] or {}).get('_al', '')   # background category, name style (22-11)
        h = prev.get(tt, []); rec['history'] = [[x['t'], x['rank'], x['score'], x['subs']] for x in h[-30:]] + [[snap_t, rec['rank'], rec['score'], rec['subs']]]
        teams.append(rec); hist_rows.append({'t': snap_t, 'tok': tt, 'rank': rec['rank'], 'score': rec['score'], 'subs': rec['subs']})
    MAP.write_text(json.dumps(tmap)); os.chmod(MAP, 0o600)
    with HIST.open('a') as f:
        for x in hist_rows:
            f.write(json.dumps(x)+'\n')
    data = json.dumps({'snapshot': snap_t, 'teams': teams}, separators=(',', ':'))
    a.out.parent.mkdir(parents=True, exist_ok=True); a.out.write_text(PAGE.replace('__DATA__', data), encoding='utf-8')
    print(a.out, len(teams), 'teams', sum(len(t['members']) for t in teams), 'member tokens')


PAGE = r'''<!doctype html><html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Klassement in tokens</title>
<style>
:root{--bg:#f7f7f5;--panel:#fff;--ink:#1d1d1f;--ink2:#5b5b60;--line:#e2e2de;--accent:#2a6fdb;--own:#fff4d6;--chip:#eef2fb;--good:#188038;--bad:#c5221f}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#141416;--panel:#1d1d20;--ink:#ececef;--ink2:#a2a2a8;--line:#2e2e33;--accent:#7aa7ff;--own:#3a3220;--chip:#25304a;--good:#5bd28a;--bad:#ff7b72}}
:root[data-theme="dark"]{--bg:#141416;--panel:#1d1d20;--ink:#ececef;--ink2:#a2a2a8;--line:#2e2e33;--accent:#7aa7ff;--own:#3a3220;--chip:#25304a;--good:#5bd28a;--bad:#ff7b72}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif}
header{padding:16px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:12px;align-items:baseline}
h1{font-size:18px;margin:0}.sub{color:var(--ink2);font-size:12px}
.wrap{display:grid;grid-template-columns:minmax(380px,600px) 1fr;gap:0;height:calc(100vh - 64px)}
@media (max-width:820px){.wrap{grid-template-columns:1fr;height:auto}}
.list{border-right:1px solid var(--line);display:flex;flex-direction:column;min-height:0}
.ctl{padding:10px 16px;display:flex;flex-wrap:wrap;gap:8px;border-bottom:1px solid var(--line)}
input,select,button{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:6px 8px}
input{flex:1;min-width:160px}
.rows{overflow:auto;flex:1}.ind{padding:8px 16px;border-bottom:1px solid var(--line);font-size:12px;color:var(--ink2);display:flex;flex-wrap:wrap;gap:12px}.ind b{color:var(--ink);font-size:14px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:5px 7px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{position:sticky;top:0;background:var(--panel);font-size:12px;color:var(--ink2);cursor:pointer}
td.n{text-align:right}tr:hover td{background:var(--chip);cursor:pointer}tr.own td{background:var(--own)}
.tok{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px}
.main{display:flex;flex-direction:column;min-height:0}
.tabs{display:flex;gap:4px;padding:8px 12px 0;border-bottom:1px solid var(--line);overflow-x:auto}
.tab{border:1px solid var(--line);border-bottom:none;border-radius:6px 6px 0 0;padding:6px 10px;background:var(--bg);display:flex;gap:6px;align-items:center;white-space:nowrap}
.tab.on{background:var(--panel);font-weight:600}.tab .x{color:var(--ink2);cursor:pointer}
.panel{padding:16px;overflow:auto;flex:1;background:var(--panel)}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:12px 0}
.card{border:1px solid var(--line);border-radius:8px;padding:10px}.card b{display:block;font-size:20px}.card span{color:var(--ink2);font-size:12px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chip{background:var(--chip);border-radius:999px;padding:3px 8px}
.note{border-left:3px solid var(--accent);padding:8px 12px;background:var(--bg);border-radius:4px;margin-top:12px}
svg text{fill:var(--ink2);font-size:10px}.empty{color:var(--ink2)}
</style></head><body>
<header><h1>Klassement in tokens</h1><span class="sub" id="meta"></span><span class="sub">Lijst en tabs tonen pseudonieme tokens (vb1… team, vbm1… lid). Profielen bevatten alleen publieke, professionele informatie (een publieke paper onthult de naam). Rang en score zijn openbare Kaggle-feiten.</span></header>
<div class="wrap"><section class="list">
<div class="ctl"><input id="q" placeholder="Zoek token of rang…"><label class="sub" style="display:flex;gap:4px;align-items:center"><input type="checkbox" id="inf" checked style="flex:0;min-width:0"> inferentie aan</label><select id="f"><option value="all">alle teams</option><option value="top100">top 100</option><option value="s100">top 100, &gt;100 inzendingen</option><option value="notes">met notitie</option><option value="papers">met papers</option><option value="own">eigen team</option><option value="bg:chem">🧪 academisch chemie/bio</option><option value="bg:cs">💻 academisch informatica/ML</option><option value="bg:pro">🏆 competitieprofessional</option><option value="bg:ds">📊 data scientist/programmeur</option><option value="bg:dom">🧬 domeinervaring</option><option value="bg:new">🆕 nieuw account</option><option value="al:p">🎭 alleen pseudoniem</option></select></div>
<div class="ind" id="ind"></div><div class="rows"><table><thead><tr><th data-k="rank">#</th><th data-k="tok">token</th><th data-k="score">score</th><th data-k="subs">inz.</th><th data-k="members">leden</th><th data-k="np" title="gelinkte academische papers">📄 papers</th><th data-k="nw" title="writeups, oplossingsrepo's, eigen CASMI-notebooks/datasets">✎ writeups</th><th data-k="bg" title="achtergrond (sterkste signaal) en naamstijl; 🎭 = alleen pseudoniem">achtergrond</th></tr></thead><tbody id="tb"></tbody></table></div>
</section><section class="main"><div class="tabs" id="tabs"></div><div class="panel" id="panel"><p class="empty">Klik op een team om het als tab te openen.</p></div></section></div>
<script>
const D=__DATA__;const BG={chem:'🧪',cs:'💻',acad:'🎓',pro:'🏆',ds:'📊',dom:'🧬',new:'🆕',low:'·'};let sortK='rank',sortD=1,open=[],active=null;
document.getElementById('meta').textContent=`momentopname ${D.snapshot} · ${D.teams.length} teams`;
const byTok=Object.fromEntries(D.teams.map(t=>[t.tok,t]));
function fmt(x){return x.toFixed(3).replace('.',',')}
function rowsFor(){const q=document.getElementById('q').value.trim().toLowerCase(),f=document.getElementById('f').value;
 let r=D.teams.filter(t=>(f==='all'||(f==='top100'&&t.rank<=100)||(f==='s100'&&t.rank<=100&&t.subs>100)||(f==='notes'&&t.note)||(f==='papers'&&t.np>0)||(f==='own'&&t.own)||(f.startsWith('bg:')&&t.bg===f.slice(3))||(f==='al:p'&&t.al==='p'))&&(!q||t.tok.includes(q)||String(t.rank)===q));
 r.sort((a,b)=>{const va=sortK==='members'?a.members.length:a[sortK],vb=sortK==='members'?b.members.length:b[sortK];return (va>vb?1:va<vb?-1:0)*sortD});return r}
function render(){const tb=document.getElementById('tb');const r=rowsFor().slice(0,1500);
 tb.innerHTML=r.map(t=>`<tr class="${t.own?'own':''}" data-t="${t.tok}"><td class="n">${t.rank}</td><td class="tok">${t.tok.slice(0,10)}…${t.note?' ●':''}${t.np?` <span class="chip">📄${t.np}</span>`:''}${t.nw?` <span class="chip">✎${t.nw}</span>`:''}</td><td class="n">${fmt(t.score)}</td><td class="n">${t.subs}</td><td class="n">${t.members.length}</td><td class="n">${t.np||''}</td><td class="n">${t.nw||''}</td><td>${BG[t.bg]||''}${t.al==='p'?' 🎭':''}</td></tr>`).join('')}
function spark(h){if(h.length<2)return '<p class="empty">Nog één momentopname; bij elke nieuwe run verschijnt hier het verloop.</p>';
 const w=420,hh=90,s=h.map(x=>x[2]),mn=Math.min(...s),mx=Math.max(...s)||1,dx=w/(h.length-1);
 const p=h.map((x,i)=>`${(i*dx).toFixed(1)},${(hh-10-((x[2]-mn)/((mx-mn)||1))*(hh-20)).toFixed(1)}`).join(' ');
 return `<svg viewBox="0 0 ${w} ${hh}" width="100%" style="max-width:480px"><polyline fill="none" stroke="var(--accent)" stroke-width="2" points="${p}"/><text x="0" y="${hh-1}">${h[0][0].slice(5,16)}</text><text x="${w-70}" y="${hh-1}">${h[h.length-1][0].slice(5,16)}</text></svg>`}
function showTab(tok){active=tok;const t=byTok[tok];
 document.getElementById('tabs').innerHTML=open.map(o=>`<div class="tab ${o===active?'on':''}" data-o="${o}"><span class="tok">#${byTok[o].rank} ${o.slice(0,10)}…</span><span class="x" data-x="${o}">×</span></div>`).join('');
 const h=t.history,prev=h.length>1?h[h.length-2]:null,dr=prev?prev[1]-t.rank:0;
 const inf=document.getElementById('inf').checked,ov=(t.note&&t.note._override)||[];
 const fields=t.note?Object.entries(t.note).filter(([k])=>!k.startsWith('_')).map(([k,v])=>`<div><span class="sub">${k}</span>: ${v}${ov.includes(k)?' <span class="chip">eigen onderzoek</span>':''}</div>`).join(''):'';
 const infs=(t.note&&t.note._inferred&&inf)?`<div style="margin-top:8px"><b>Inferenties</b> <span class="chip">afgeleid, niet bevestigd</span>${Object.entries(t.note._inferred).map(([k,v])=>`<div><span class="sub">${k}</span>: ${v}</div>`).join('')}</div>`:'';
 const n=t.note?`<div class="note"><b>Profiel (publiek, professioneel)</b>${fields}${infs}</div>`:'<p class="empty">Geen onderzoeksnotitie voor dit team.</p>';
 document.getElementById('panel').innerHTML=`<div class="tok" style="font-size:13px">${t.tok}${t.own?' · <b>eigen team</b>':''}</div>
 <div class="kv"><div class="card"><b>${t.rank}</b><span>rang${prev?` (${dr>=0?'▲':'▼'}${Math.abs(dr)})`:''}</span></div><div class="card"><b>${fmt(t.score)}</b><span>publieke MRR@25</span></div><div class="card"><b>${t.subs}</b><span>inzendingen</span></div><div class="card"><b>${t.members.length}</b><span>leden</span></div></div>
 <div class="sub">laatste inzending: ${t.last}</div><h3 style="font-size:14px">Leden (tokens)</h3><div class="chips">${t.members.map(m=>`<span class="chip tok">${m}</span>`).join('')}</div>
 <h3 style="font-size:14px">Verloop score</h3>${spark(h)}${n}`}
function openTab(tok){if(!open.includes(tok))open.push(tok);if(open.length>12)open.shift();showTab(tok)}
document.getElementById('tb').addEventListener('click',e=>{const tr=e.target.closest('tr');if(tr)openTab(tr.dataset.t)});
document.getElementById('tabs').addEventListener('click',e=>{if(e.target.dataset.x){open=open.filter(o=>o!==e.target.dataset.x);if(open.length)showTab(open[open.length-1]);else{document.getElementById('tabs').innerHTML='';document.getElementById('panel').innerHTML='<p class="empty">Klik op een team om het als tab te openen.</p>'}return}const tb=e.target.closest('.tab');if(tb)showTab(tb.dataset.o)});
document.querySelectorAll('th').forEach(th=>th.addEventListener('click',()=>{const k=th.dataset.k;sortD=(sortK===k)?-sortD:1;sortK=k;render()}));
document.getElementById('q').addEventListener('input',render);document.getElementById('inf').addEventListener('change',()=>{if(active)showTab(active)});document.getElementById('f').addEventListener('change',render);
const np=D.teams.reduce((a,t)=>a+(t.np||0),0),tp=D.teams.filter(t=>t.np>0).length,nw=D.teams.reduce((a,t)=>a+(t.nw||0),0),nn=D.teams.filter(t=>t.note).length;
document.getElementById('ind').innerHTML=`<span><b>${np}</b> academische papers gelinkt bij <b>${tp}</b> teams</span><span><b>${nw}</b> writeups/notebooks gelinkt bij <b>${D.teams.filter(t=>t.nw>0).length}</b> teams</span><span><b>${nn}</b> teams met profiel</span><span>${Object.entries(BG).map(([k,e])=>`${e} ${D.teams.filter(t=>t.bg===k).length}`).join(' · ')} · 🎭 ${D.teams.filter(t=>t.al==='p').length}</span>`;
render();D.teams.filter(t=>t.rank<=5||t.own).forEach(t=>openTab(t.tok));
</script></body></html>'''

if __name__ == '__main__':
    main()
