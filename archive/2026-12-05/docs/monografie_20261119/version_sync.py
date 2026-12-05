"""Version facts, manuscript dependency index and one reproducible score chart.
Only explicitly managed blocks are changed; historical narrative never silently overwritten.
"""
from pathlib import Path
import json,re,hashlib,argparse
ROOT=Path(__file__).resolve().parents[2];PAPER=Path(__file__).parent;META=PAPER/'metadata';META.mkdir(exist_ok=True)
LABELS={'Productie':'Productie','V4':'Bibliotheek + override','V5':'Documentatieprior','V5b':'Prior + twee vlaggen','V6':'R+fp + V4-poort','V7':'R+fp zonder poort','V8':'R+fp + poort + eigen prior','V9':'R+fp + eigen prior','V10':'Eenstaps uitbreiding + ouderprior','V11':'Harde uitbreidingspoort','V12':'Eigen PubChem-kanaal','V13':'Nulprior voor uitbreiding','V14':'H1-PCP300: priorbewust prefilter (300)','V15':'H1-PCP150: priorbewust prefilter (150)','V16':'H2b_ens_all3 + PCP300','V17':'H2b_ens_all3 + H1b LLR/NP-Likeness'}
ORDER=list(LABELS)

def registry():
 """Single score source: metadata/official_scores.json, the authenticated Kaggle readback written by paper_lint.py --refresh-scores
 (Claude 02-12, #27). The 23-11 snapshot below stays as a fallback for an offline checkout without that file."""
 off=META/'official_scores.json'
 if off.exists():
  raw=json.loads(off.read_text());latest={}
  for x in sorted(raw['submissions'],key=lambda q:q.get('date') or ''):
   m=re.match(r'(V\d+[a-z]?)',x.get('version') or '');key=m.group(1) if m else 'Productie' if x.get('ref')=='58510393' else None
   if not key or 'ERROR' in str(x.get('status')):continue
   sc=None if x.get('public_score') in (None,'','None') else float(x['public_score'])
   prev=latest.get(key)
   if prev and prev['public_mrr25'] is not None and sc is None:continue
   lab=x.get('label') or '';rest=re.sub(r'^V\d+[a-z]?-?','',lab);mb=re.match(r'(V\d+[a-z]?)-(.+)',rest);conf=LABELS.get(key) or ((mb.group(1)+' + '+mb.group(2).replace('-',' ')) if mb else rest.replace('-',' ').strip()) or key
   latest[key]={'version':key,'label':conf,'public_mrr25':sc,'source_ref':x.get('ref'),'scope':'official_public' if sc is not None else 'not_yet_scored','status':x.get('status'),'observed_at':raw['observed_utc'],'submitted':x.get('date')}
  vs=sorted(latest.values(),key=lambda q:q.get('submitted') or '')
  r={'schema_version':'1.1','score_snapshot_utc':raw['observed_utc'],'source_snapshot_sha256':hashlib.sha256(off.read_bytes()).hexdigest(),'source':'metadata/official_scores.json (authenticated Kaggle API readback)','versions':vs,'policy':{'null_is_not_zero':True,'one_row_per_version':'latest scored submission of that version; pending only if none scored','errors_excluded':True,'version_rule':'experiments/registry/model_version_policy.json'}}
  (META/'version_facts.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));return r
 return registry_snapshot_20261123()

def registry_snapshot_20261123():
 snapshot=ROOT/'reports/paper47_update_20261123/official_snapshot.json';raw=json.loads(snapshot.read_text());records={}
 for r in raw['rows']:
  match=re.match(r'(V\d+b?)\b',r.get('description',''))
  key=match.group(1) if match else 'Productie' if r['reference']=='58510393' else None
  if key not in LABELS:continue
  records[key]={'version':key,'label':LABELS[key],'public_mrr25':r['score'],'source_ref':r['reference'],'scope':'official_public' if r['score'] is not None else 'not_yet_scored','status':r['status'],'observed_at':raw['checked_utc']}
 ctrl=ROOT/'reports/official_submission/v14_h1_pcp300/controller_status.json'
 if 'V14' not in records:
  state=json.loads(ctrl.read_text()) if ctrl.exists() else {}
  records['V14']={'version':'V14','label':LABELS['V14'],'public_mrr25':None,'source_ref':None,'scope':'not_yet_scored','status':state.get('state','prepared'),'observed_at':state.get('utc',raw['checked_utc']),'note':'Geen officiële score; productierun/controles kunnen nog lopen. Controleer de receipt voor definitieve indiening.'}
 r={'schema_version':'1.0','score_snapshot_utc':raw['checked_utc'],'source_snapshot_sha256':hashlib.sha256(snapshot.read_bytes()).hexdigest(),'versions':[records[k] for k in ORDER if k in records],'policy':{'null_is_not_zero':True,'public_dev_forecast_distinct':True,'historical_prose_immutable_by_automation':True}}
 (META/'version_facts.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));return r

def block(r):
 sc=[x['public_mrr25'] for x in r['versions'] if x['public_mrr25'] is not None];best=max(sc) if sc else None
 lines=['Peildatum officiële scores: '+r['score_snapshot_utc'][:16].replace('T',' ')+' UTC (geauthenticeerde Kaggle-uitlezing). De tabel bevat publieke MRR@25, één rij per versie (de laatst gescoorde inzending); ontwikkelproxies en verwachtingen staan er niet tussen.'+(' Beste officiële score: '+f'{best:.3f}'.replace('.',',')+'.' if best is not None else '')+' Versieregel sinds 2 december: V$N$ mikt op een score van minstens $N/100$; het volgende nummer pas na een gescoorde V$N$-inzending die dat haalt (hoofdstuk 128).','','| Versie | Configuratie | Publieke MRR@25 | Bewijs |','|---|---|---:|---|']
 for x in r['versions']:
  ev=('Kaggle-ref '+x['source_ref']+(' (in beoordeling)' if x['public_mrr25'] is None else '')) if x['source_ref'] else 'Lopende proef; geen scorebewijs'
  lines.append('| '+x['version']+' | '+x['label']+' | '+((('**' if x['public_mrr25']==best else '')+f"{x['public_mrr25']:.3f}".replace('.',',')+('**' if x['public_mrr25']==best else '')) if x['public_mrr25'] is not None else 'Nog geen score')+' | '+ev+' |')
 return '\n'.join(lines)

def write_managed(r):
 path=PAPER/'hoofdstukken/47_route_naar_de_top.md';s=path.read_text();a='<!-- VERSION_FACTS:START official_ladder -->';b='<!-- VERSION_FACTS:END official_ladder -->'
 assert s.count(a)==s.count(b)==1
 s=s[:s.index(a)+len(a)]+'\n'+block(r)+'\n'+s[s.index(b):];path.write_text(s)
 front=PAPER/'voorwerk/06_actuele_modelversies.md';front.write_text('# Actuele modelversies en meetstatus\n\n'+block(r)+'\n\nHistorische beschrijvingen en eerdere verwachtingen blijven herkenbaar als momentopnamen. De aanwezigheid van een versieverwijzing bewijst niet dat een model op die versie is getraind. Het technische verwijzingsregister bewaart de koppelingen per hoofdstuk.\n')

def index(r):
 known={x['version']:x for x in r['versions']};chapters=[]
 for p in sorted((PAPER/'hoofdstukken').glob('*.md')):
  s=p.read_text();refs=[]
  for i,line in enumerate(s.splitlines(),1):
   if '<!--' in line:continue
   for m in re.finditer(r'\bV\d+[a-z]?\b',line):
    key=m.group();refs.append({'version_token':key,'line':i,'context':line[:360],'score_fact_registered':key in known,'semantic_scope':'review_required_historical_or_current_or_feature_family','auto_replace':False})
  chapters.append({'chapter':p.stem.split('_')[0],'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(s.encode()).hexdigest(),'version_references':refs,'managed_current_facts':'VERSION_FACTS:START' in s})
 out={'schema_version':'1.0','canonical_registry':'docs/monografie_20261119/metadata/version_facts.json','chapters':chapters,'notes':['All chapter files indexed, including those without version tokens.','Unregistered V1/V2/V3 may denote feature revisions rather than official submissions; no automatic substitution.','Narrative conclusion updates require review of evidence scope.']};(META/'chapter_version_index.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));return out

def figure(r):
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 rows=r['versions'];fig,ax=plt.subplots(figsize=(8.5,6.1));fig.patch.set_facecolor('#fcfcfb');ax.set_facecolor('#fcfcfb');best=max(x['public_mrr25'] for x in rows if x['public_mrr25'] is not None)
 for i,x in enumerate(rows):
  v=x['public_mrr25'];y=len(rows)-i-1
  if v is None:ax.text(.008,y,'Nog geen score — lopende proef',va='center',fontsize=9,color='#8b6600');continue
  ax.barh(y,v,height=.64,color='#1b987b' if v==best else '#357ec0');ax.text(v+.003,y,f'{v:.3f}'.replace('.',','),va='center',fontsize=9)
 ax.set_yticks(range(len(rows)),[x['version'] for x in rows][::-1]);ax.set_xlim(0,best+.03);ax.set_ylim(-.75,len(rows)-.25);ax.set_xlabel('Officiële publieke MRR@25');ax.set_title('Officieel gemeten versies · ongescoorde proeven apart',loc='left',fontweight='bold');ax.spines[['top','right']].set_visible(False);ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True)
 fig.text(.13,.015,'Bron: officiële Kaggle-inzendingsreferenties · '+r['score_snapshot_utc'][:10]+'\nBalken zijn totaalscores; geen afzonderlijke causale attributie of betrouwbaarheidsintervallen.',fontsize=8,color='#555');fig.tight_layout(rect=[0,.05,1,1])
 for ext in ['png','svg']:fig.savefig(PAPER/f'figuren/fig01_klassement_ladder.{ext}',dpi=210)
 plt.close(fig)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');ap.add_argument('--figure',action='store_true');ap.add_argument('--refresh',action='store_true',help='Refresh official API scores, requires kaggle package and existing credentials');a=ap.parse_args()
 if a.refresh:
  from kaggle.api.kaggle_api_extended import KaggleApi
  from datetime import datetime,timezone
  api=KaggleApi();api.authenticate();rows=[]
  for x in api.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra'):
   rows.append({'reference':str(x.ref),'description':x.description,'status':str(x.status),'score':None if x.public_score in [None,''] else float(x.public_score),'date':str(x.date)})
  target=ROOT/'reports/paper47_update_20261123/official_snapshot.json';target.parent.mkdir(exist_ok=True)
  target.write_text(json.dumps({'checked_utc':datetime.now(timezone.utc).isoformat(),'rows':rows},indent=2))
 r=registry()
 if a.write:write_managed(r)
 result=index(r)
 if a.figure:figure(r)
 print(json.dumps({'chapters':len(result['chapters']),'chapters_with_version_refs':sum(bool(c['version_references']) for c in result['chapters']),'references':sum(len(c['version_references']) for c in result['chapters']),'versions':len(r['versions'])}))
