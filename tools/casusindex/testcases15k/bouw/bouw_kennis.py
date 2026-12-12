#!/usr/bin/env python3
"""Build the data catalogue and the knowledge graphs for 00_index.html (testcases15k/kennis/*.js). Runs on the laptop, reads only.
Inputs: kernel metadata in git, node2 receipts (publication folder), LightRAG store, GitNexus index, ChemField repo. Nothing is sent anywhere.
Usage: python3 bouw_kennis.py [--werk DIR]   DIR = folder with register.json, kmeta_lokaal.json, subs.json, schemas.json, inhoudstoets.json, zicht.json, plan.json, gn_*.json (see --ververs)"""
from __future__ import annotations
import argparse, ast, base64, collections, datetime as dt, gzip, hashlib, json, re, sys
from pathlib import Path
H=Path.home(); HIER=Path(__file__).resolve().parent; UIT=HIER.parent/'kennis'; UIT.mkdir(exist_ok=True)
ap=argparse.ArgumentParser(); ap.add_argument('--werk',default=str(H/'outputs/CASMI26/publicatie/werk')); A=ap.parse_args(); W=Path(A.werk)
L=lambda n:json.loads((W/n).read_text()); NU=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
def schrijf(naam,d):
    b=base64.b64encode(gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode(),9,mtime=0)).decode(); (UIT/f'{naam}.js').write_text(f"KENNIS_DATA({json.dumps(naam)},'{b}')\n"); print(f'{naam}: {len(b)/1e3:.0f} kB')
punt=lambda x:f'{x:,}'.replace(',','.')
def md(n):
    r=[l for l in L(n)['markdown'].split('\n')[2:] if l.startswith('|')]; return [[x.strip() for x in re.split(r'(?<!\\) \| ',l[2:-2])] for l in r]

# ---------- notebooks ----------
reg,km,subs,sch,toets,zicht=(L(x) for x in('register.json','kmeta_lokaal.json','subs.json','schemas.json','inhoudstoets.json','zicht.json')); zicht=zicht['ds']
datum={}
for r,_,d in L('kernels.json'):
    if r: datum[r.split('/')[1]]=max(d[:10],datum.get(r.split('/')[1],''))
for f in (W/'kernels').glob('*/kernel-metadata.json'):      # pulled from Kaggle: the live version wins over the copy in git
    d=json.loads(f.read_text()); km[f.parent.name]={'f':str(f),'ds':d.get('dataset_sources') or [],'nb':d.get('kernel_sources') or [],'mod':d.get('model_sources') or [],'comp':d.get('competition_sources') or [],'live':1,'gpu':d.get('enable_gpu')}
VS=re.compile(r'(^|[-_])v(1[2-9]|2\d|3\d)([a-z]{0,2})(\d*)([-_]|$)'); score=collections.defaultdict(list); lab={}
for s in subs:
    k=(s['url'] or '').split('/code/develuse/')[-1].split('?')[0]
    if not k: continue
    score[k].append([s['d'],s['p'] or None,s['s'],s['url'],(s['t'] or '')[:150]]); m=re.match(r'V(\d+)([a-z]*)\b',s['t'] or ''); 
    if m: lab[k]='V'+m[1]+m[2]
wil={k for k in datum if VS.search(k)}|{k for k,v in lab.items() if 12<=int(re.match(r'V(\d+)',v)[1])<=39}|{'v39grok-quick'}|{k for k in score if k.startswith('finalist-')}
trackb={k for k in datum if re.match(r'casmi26-(tb-(531|base|codex|sign)|ladder-)',k) and 'smoke' not in k}
def versie(k):
    if k in lab: return lab[k]
    if k.startswith('finalist-'): return 'V39'
    if k.startswith('v39grok'): return 'V39grok'
    m=VS.search(k); return 'V'+m[2]+m[3]+m[4] if m else ''
def lokaal(k):
    p=Path(km[k]['f']).parent if k in km else None
    if not p or not p.exists(): return None
    f=next(iter(sorted(p.glob('*.ipynb'))),None) or next(iter(sorted(p.glob('*.py'))),None); return f
SW=lambda v:(int(re.match(r'V(\d+)',v)[1]),re.sub(r'^V\d+','',v).rjust(3)) if v else (99,'')
NB=[]
for k in sorted(wil|trackb,key=lambda k:(k in trackb,SW(versie(k)),datum.get(k,''),k)):
    m=km.get(k); src=sorted({*(m['ds']+m['nb']+m['mod'] if m else [])}); f=lokaal(k); s=sorted(score.get(k,[]))
    NB.append({'k':k,'v':versie(k) if k not in trackb else 'TB','lijn':'Track B' if k in trackb else 'Eigen lijn','d':datum.get(k,s[-1][0][:10] if s else ''),'s':s,'b':max((float(x[1]) for x in s if x[1]),default=None),'src':src,'ok':bool(m),'live':bool(m and m.get('live')),'f':str(f) if f else None})
inzet=collections.defaultdict(list)
for i,n in enumerate(NB):
    for x in n['src']: inzet[x].append(i)

# ---------- datasets ----------
EIGEN={ # what is inside, in one sentence; own assets only, written from the README/manifest/schema of each asset
'casmi26-ensemble-assets':'Basisbestanden van de eigen lijn: referentiespectra uit train als matrix, kandidaatcatalogi, COCONUT-catalogus en de LightGBM-rangschikker.',
'casmi26-e5full-foldsafe':'Trainingspanelen voor de E5-rangschikker: per kandidaat de kenmerken en het label, gesplitst op identiteit.',
'casmi26-fpnet-v7-node2-a5000-20261128':'FPNet v7: netwerk dat uit een spectrum een fingerprint voorspelt (MLP en transformer), plus de lijst met uitgesloten identiteiten.',
'casmi26-ultrams-head-20261206':'Eigen kop op UltraMS-Unsupervised, getraind op train.parquet.','casmi26-v40a-panel-weights':'Gewichten van twee kleine rangschikkers (XGBoost en LightGBM) voor de panelstap.',
'casmi26-tb-scorer-l2tims':'Spectrum-structuurscorer L2, bijgetraind op timsTOF-spectra.','casmi26-tb-scorer-l2tims-s2':'Zelfde scorer, startgetal 2.','casmi26-tb-scorer-l2tims-s3':'Zelfde scorer, startgetal 3.','casmi26-tb-scorer-ltims':'Kleinere scorer L, bijgetraind op timsTOF-spectra.',
'casmi26-zoo-z3a2-20261211':'Zoo-reranker Z3/A2: drie XGBoost-modellen, kenmerkenlijst en code voor Stage 10c.','casmi26-library-asset':'Uitvoer van de bibliotheekbouwer: 1.006.722 trainspectra als matrix en pieklijsten, met identiteit per rij.','casmi26-library-asset-all':'Zelfde bibliotheek, maar met 2.489.209 trainspectra.',
'casmi26-own-pubchem':'Eigen bouw van PubChem (NCBI FTP) in massabanden: structuur, massa en aantallen stoffen en publicaties.','casmi26-own-prior-fast':'Populariteit per structuur uit PubChem-tellingen, voor de eigen kandidatenpool.','casmi26-np-expansion-full':'Nieuwe kandidaten, afgeleid van bekende natuurstoffen met reactieregels, in massabanden.',
'casmi26-quantized-np-library':'478.914 natuurstoffen met fingerprints en populariteit in compacte vorm.','casmi26-canonical-structure-cache':'Gefilterde catalogusdelen met canonieke structuren.','casmi26-fragment-ablation-and-audit':'Bevroren LightGBM-rangschikker uit de fragmentproef.','casmi26-audit-v4-analysis':'Rangschikkers R+fp en varianten, elk met drie startgetallen.',
'casmi26-h2e-rkfix':'H2e-rangschikkers: gebalanceerd, spectraal en zonder COCONUT.','casmi26-h2g-regularized-ranker':'H2g-rangschikkers met sterkere regularisatie en extra-trees.','casmi26-h2h-rankers':'H2h-rangschikkers met hun hertrainingscode.','casmi26-bio5-m234-evidence':'Biologisch bewijs per structuur: enzymen (Rhea, UniProt) en AlphaFold/AlphaFill.',
'casmi26-atlas-fetch-20261205':'Opgehaalde ICEBERG-voorspellingen voor PubChem-structuren, met ophaalcode.','casmi26-ultrams-unsup-fetch':'Kopie van UltraMS-Unsupervised met controlesom, voor gebruik zonder internet.','casmi26-ultrams-search-fetch':'Kopie van UltraMS-Search met controlesom, voor gebruik zonder internet.',
'casmi26-own-extclean-primary':'Eigen schone spectrabibliotheek uit openbare bronnen, met licentie en herkomst per record.','casmi26-catalog-fp-20261207':'9,0 miljoen structuren met gepakte fingerprints.','casmi26-search-library-20261206':'Spectrum-embeddings van de bibliotheek voor UltraMS-Search.',
'casmi26-arm-e1s-20261206':'E1S-rangschikker en poortmodel.','casmi26-own-fp-single-20261205':'Eigen spectrum-naar-fingerprintmodel, één tussenstand.','casmi26-cas9-30m-ep8-20261201':'CAS9-model voor spectrum en structuur, 30 miljoen parameters, epoch 8.','casmi26-pad57-trimodal-node2-20261128':'Pad57-modellen: voorwaartse voorspelling en dubbele encoder.',
'casmi26-27cat':'Chemische taxonomie: 27 categorieën en 100.000 bladeren, met leden en statistieken.','casmi26-alphafill-2d':'Liganden uit AlphaFill als 2D-structuur, met ionhypothesen.','casmi26-marina-ms-index-20261204':'Spectrumindex voor de MARINA-proef.','casmi26-m7-vt-tier-v1':'Virtuele natuurstoffen als compacte SMILES-tabel op massa.',
'casmi26-v39ag-models':'Gradient-boostingmodellen van V39ag, vijf folds.','casmi26-v39ag-nopope1-20261210':'V39ag-modellen zonder de populariteitskenmerken.','casmi26-v39ag-runtime-20261210':'Offline XGBoost-pakket voor CPU.','casmi26-cv5-private-20261211':'Werkbestand van de vijfvoudige kruisvalidatie. Niet voor publicatie (bus #2576).',
'casmi26-z4-train-rows-20261212':'Trainingsrijen voor de Z4-reranker.','casmi26-t9-expansion':'Kandidaatuitbreiding T9 in massabanden.','casmi26-mnxref-m6':'Biologisch bewijs uit MetaNetX.'}
PUB={}
if (W/'plan.json').exists():
    for i in L('plan.json')['items']:
        if i['type']=='dataset': PUB[i['ref']]=i['golf']
NOOIT=re.compile(r'library-asset|ensemble-assets|e5full|search-library|marina|crossencoder-inputs|isomer-panels|rich-readiness|freshdev-items|replay-review|post-glacier|parity-review|spectrum-to-smiles|review-bronnen|phase3-black|cv5-private|z4-train-rows|own-prior|own-pubchem|catalog-fp|stereo-production')
alle=sorted({*inzet,*zicht,*('develuse/'+k for k in sch if k!='__wedstrijd__')}); DS=[]
COMP='enveda-CASMI26-molecule-id-mass-spectra'
TT={'String':'tekst','Float64':'decimaal (64)','Float32':'decimaal (32)','Int64':'geheel (64)','List(Float64)':'lijst van decimalen','Boolean':'ja/nee'}
DS.append({'id':'wedstrijd/'+COMP,'titel':'Enveda CASMI 2026: train.parquet, test.parquet, sample_submission.csv','soort':'Wedstrijddata','zicht':'Alleen deelnemers','lic':'CC BY-NC 4.0','wat':'2.539.608 trainspectra van 275.810 structuren, en een testbestand dat bij de beoordeling wordt vervangen.','wd':1,'url':'https://www.kaggle.com/competitions/'+COMP+'/data','nb':[i for i,n in enumerate(NB) if n['ok']],'tab':[{'naam':'train.parquet','bestanden':1,'rijen':2539608,'kol':sch['__wedstrijd__']['train.parquet']}],'pub':'Nooit: regel 2.4b','bron':'Kaggle data-pagina, gelezen 12-12-2026'})
for r in alle:
    o,s=r.split('/',1); R=reg.get(r,[0,{},''])[1]; z=zicht.get(r,{}); q=sch.get(s,{}) if o=='develuse' else {}; t=toets.get(s) if o=='develuse' else None
    isnb=q.get('soort')=='notebookuitvoer' or (r not in zicht and s in datum and o=='develuse') or R.get('kind') in('kernel','notebook') or r=='popwenman/casmi26-scorer-train-v80'
    zi=('Openbaar' if 'fout' not in z and not z.get('isPrivate') else 'Privé' if z.get('isPrivate') else 'Onbekend') if r in zicht else ('Privé' if o=='develuse' else 'Openbaar (derde)')
    v=t['vondsten'] if t else None
    DS.append({'id':r,'titel':z.get('title') or '','soort':('Eigen notebookuitvoer' if isnb else 'Eigen dataset') if o=='develuse' else ('Notebook van derden' if isnb else 'Dataset van derden'),'zicht':zi,
      'lic':', '.join(z.get('lic') or []) or R.get('licence') or R.get('license') or '','mb':q.get('mb'),'n':q.get('n'),'ext':q.get('ext'),'top':q.get('top'),'tab':q.get('tab'),
      'wat':EIGEN.get(s) or R.get('role') or '','nist':R.get('nist_status'),'bewijs':(R.get('evidence') or '')[:600],'dep':[x for x in R.get('dependencies') or [] if isinstance(x,str)][:20],'kv':R.get('kaggle_version'),'upd':(R.get('kaggle_last_updated') or '')[:10] or None,
      'wd':None if v is None else int(bool(v)),'wdw':[f'{a}: {"; ".join(b)}' for a,b in list((v or {}).items())[:6]],
      'pub':('Al openbaar' if zi=='Openbaar' else f'Golf {PUB[r]}' if r in PUB else 'Nooit' if NOOIT.search(s) else 'Niet gepland') if o=='develuse' else 'Van een ander',
      'url':f'https://www.kaggle.com/{"code" if isnb else "datasets"}/{r}','nb':inzet.get(r,[]),'reg':reg.get(r,[0,0,''])[2]})
# ---------- data model ----------
kg=json.loads((H/'Kaggle/CASMI/kennisgraaf/lightrag_custom_kg.json').read_text()); TAB=[]
fysiek=collections.Counter(re.sub(r'.*payload/data/([a-z_]+)/.*',r'\1',b) for s in sch if 'stereo-production' in s for b,_ in [(x,0) for x in toets.get(s,{}).get('bestanden',{})] if 'payload/data/' in b)
for e in kg['entities']:
    if e['entity_type']=='DATA_TABLE':
        d=json.loads(e['description']); TAB.append({'t':d['table'],'dom':d['domain'],'kol':[[a,b.rstrip('!?'),int(b.endswith('!')),int(a in d['primary_key'])] for a,b in d['columns'].items()],'fk':[[f['columns'],f['table'],f['target_columns']] for f in d['foreign_keys']],'fys':fysiek.get(d['table'],0)})
# ---------- glossary ----------
KOL={'molecule_id':'Naam van de testquery. Eén molecuul kan meerdere spectra hebben; de voorspelling geldt per molecuul.','spectrum_id':'Uniek nummer van één spectrum in het testbestand.','ms2_mzs':'Lijst met m/z-waarden van de fragmentpieken.','ms2_normalized_intensities':'Intensiteit per piek, in dezelfde volgorde als ms2_mzs. De hoogste piek is 1,0.','base_peak_intensity':'Ruwe intensiteit van de hoogste piek vóór het normaliseren. Leeg als de bron al genormaliseerd aanleverde.',
'adduct':'Het ion waarin de stof is gemeten, bijvoorbeeld [M+H]+. De test kent tien adducten.','ionization_mode':'Polariteit: positive of negative.','instrument_type':'Type meetapparaat. In de test altijd timsTOF, in train vrije tekst van de bron.','precursor_mz':'Gemeten m/z van het ion vóór de fragmentatie.','collision_energy_ev':'Botsingsenergie in elektronvolt, als lijst. Meer waarden betekent een samengevoegd spectrum. Deze kolom gebruiken als het model energie nodig heeft.',
'collision_energy_orig':'Botsingsenergie precies zoals de bron die noteerde.','collision_energy_orig_units':'Eenheid van de oorspronkelijke waarde: eV, NCE, V of unknown.','normalized_smiles':'Het label: de structuur als gestandaardiseerde SMILES.','inchikey':'Volledige InChIKey van de structuur, met stereochemie.','inchikey14':'Eerste blok van de InChIKey: het 2D-skelet zonder stereochemie.','molecular_formula':'Brutoformule van de neutrale structuur.',
'ingest_lib':'Bronbibliotheek van het spectrum. Een bestand met deze kolom bevat wedstrijddata.','adduct_orig':'Adduct zoals de bron het schreef, vóór standaardisatie.','precursor_error_ppm':'Verschil in ppm tussen gemeten en berekende precursormassa. Ook een maat voor de labelkwaliteit.','num_peaks':'Aantal fragmentpieken.'}
BEG=[('MRR@25','maat','Gemiddelde van 1 gedeeld door de rang van de juiste structuur, met nul als die niet in de eerste 25 staat.','Wedstrijdpagina, Evaluation'),('Klasse 1','indeling','De stof heeft openbare referentiespectra.','Kaggle data-pagina'),('Klasse 2','indeling','De structuur staat in PubChem of COCONUT, maar heeft geen openbaar spectrum.','Kaggle data-pagina'),('Klasse 3','indeling','De structuur staat niet in PubChem en moet worden bedacht.','Kaggle data-pagina'),
('Testset H','testset','Eerste set van 15.000 testcases. FPNet v7 had deze moleculen in training gezien, dus de rangen tellen niet als bewijs.','Bus #2643, casusindex'),('Testset U','testset','13.425 spectra van 4.615 moleculen die de lokale modellen niet in training hadden. Hiervan zijn 3.386 moleculen dicht tot de eindkeuze.','PREREG_ZOO_Z4_U, casusindex'),('Testset V','testset','Gereserveerde set die precies één keer wordt gelezen. Staat niet in deze pagina.','PREREG_ZOO_Z4_U A4.4'),
('R3DEV','testset','Ontwikkelpanel van moleculen waarop rangschikkers zijn gekozen.','Monografie'),('R3TRAIN','testset','Trainingspanel dat bij R3DEV hoort.','Monografie'),('FRESHDEV','testset','Ontwikkelpanel van moleculen die eerdere proeven niet hadden gezien.','Monografie'),('Track A (eigen lijn)','begrip','Notebooks met alleen eigen of goedgekeurde bronnen: V12 tot en met V39.','WINSTRATEGIE_20261212'),('Track B','begrip','Notebooks op de openbare sanpier-stapel met eigen toevoegingen. Hoogstens één van de twee eindinzendingen.','Eigenaarsbesluit 07-12'),
('Stage 5','processtap','Kandidaten verzamelen en voorlopig ordenen met de E5-score.','Notebook V39cp'),('Stage 10c, zoo','processtap','Herranking van alle kandidaten met drie XGBoost-modellen (Z3/A2, 524 kenmerken).','Notebook V39cp'),('E5','model','Gewogen som van vijf genormaliseerde rangschikkers.','Monografie, definities'),('FPNet','model','Netwerk dat uit een spectrum de fingerprint van de structuur voorspelt.','Monografie'),('JEV','begrip','Logboek per case: elke stap, elk bewijs en elke regel met de uitkomst, zodat een rang te verklaren is.','experiments/testcases15k_20261212/jev'),
('BIO5','kenmerkgroep','Biologisch bewijs per kandidaat: taxonomie (M1), enzymen (M2) en AlphaFold (M3).','Monografie'),('ICEBERG / GLACIER','model','Modellen die uit een structuur een spectrum voorspellen.','ms-pred'),('CAS9, UltraMS, DreaMS','model','Modellen die spectra en structuren omzetten in vectoren die je kunt vergelijken.','Bronregister'),('timsTOF','apparaat','Het Bruker-apparaat waarmee alle testspectra zijn gemeten.','Kaggle data-pagina'),
('metric_key','sleutel','Identiteit zoals de wedstrijdmaat die ziet: stereochemie weg, canonieke tautomeer, dan InChIKey. Elke join met de waarheid gaat via deze sleutel.','DATAMODEL_V1 §1'),('structure_key','sleutel','Identiteit met behoud van stereochemie.','DATAMODEL_V1 §1'),('representation_key','sleutel','Eén vaste schrijfwijze van één structuur.','DATAMODEL_V1 §1'),('query_id','sleutel','Vaste naam van een wedstrijdquery in het datamodel; hoort bij molecule_id.','DATAMODEL_V1 §0'),('lineage_id','sleutel','Verwijst naar de run die de rij maakte: code, invoer en omgeving.','DATAMODEL_V1 §5'),
('nist_status','status','Uitkomst van de controle of een bron NIST-data bevat of daarop is getraind.','source_registry.json'),('wedstrijddata','status','Bevat pieken, labels of identiteiten uit train.parquet. Mag volgens regel 2.4b niet naar niet-deelnemers.','Kaggle-regels 2.4b'),('Golf 1, golf 2','status','Moment van publicatie: golf 1 op 13-12 om 20:00, golf 2 op 15-12 vanaf 01:15 (Nederlandse tijd).','PUBLICATIEPLAN.md')]
GL=[{'w':a,'s':'kolom (wedstrijd)','d':b,'b':'Kaggle data-pagina, gelezen 12-12-2026'} for a,b in KOL.items()]+[{'w':a,'s':b,'d':c,'b':d} for a,b,c,d in BEG]
defs=json.loads((H/'Kaggle/CASMI/graaf/docs/monografie_20261119/metadata/definitions.json').read_text()); defs=defs.get('definitions',defs) if isinstance(defs,dict) else defs
for x in (defs if isinstance(defs,list) else defs.values()): GL.append({'w':x['name'],'s':'formule','d':x['plain'],'f':x['latex'],'b':'Monografie, hoofdstuk '+', '.join(c['chapter'] for c in x.get('defined_in',[]))+' ('+x['id']+')'})
echt={a for d in sch.values() if 'tab' in d for t in d['tab'] for a,_ in t['kol']}|{k[0] for t in TAB for k in t['kol']}; heeft={g['w'] for g in GL}
for f in [*sorted((H/'Kaggle/CASMI/graaf/docs/monografie_20261119/hoofdstukken').glob('*.md')),H/'Kaggle/CASMI/graaf/docs/DATAMODEL_V1_2026-12-07.md']:
    for l in f.read_text().split('\n'):
        c=[x.strip() for x in l.strip().strip('|').split('|')]
        if len(c)<2 or not l.startswith('|') or not c[0].startswith('`'): continue
        d=max(c[1:],key=len)
        if len(d)<28 or len(re.findall(r'[a-zA-Z]{3,}',d))<4: continue
        for n in re.findall(r'`([A-Za-z_0-9]+)`',c[0]):
            if n in echt and n not in heeft: heeft.add(n); GL.append({'w':n,'s':'kolom','d':re.sub(r'\*\*|`','',d),'b':('Monografie, '+f.stem[:60].replace('_',' ')) if 'hoofd' in str(f) else 'DATAMODEL_V1'})
# Columns the documentation does not explain: meaning derived from name, type and table. Marked as such in the page; unclear columns stay undescribed.
AF="Afgeleid uit naam, type en tabel; niet uit documentatie"
KOLA=dict(l.split('=',1) for l in """structure_id=Nummer van de structuur in het datamodel. Bijna alle chemietabellen verwijzen hiernaar.
evidence_id=Verwijst naar het bewijsstuk achter deze rij.
smiles=Structuur als SMILES-tekst.
isomeric_smiles=SMILES met stereochemie.
canonical_smiles=SMILES in vaste schrijfwijze.
source_smiles=SMILES precies zoals de bron die leverde.
cxsmiles=SMILES met extra stereogegevens (ChemAxon-uitbreiding).
fragment_smiles=SMILES van een fragment.
cand_smiles=SMILES van de kandidaat.
formula=Brutoformule.
neutral_formula=Brutoformule van de neutrale stof.
ik14=Zelfde als inchikey14: het eerste blok van de InChIKey.
loss_formula=Brutoformule van het neutrale verlies.
cls=Testklasse van de query: 1, 2 of 3.
key=Identiteit van de juiste structuur bij de query.
cand_key=Identiteit van de kandidaat in een rangschikpaneel.
gid=Groepsnummer van de query; bij rangschikken horen alle rijen met hetzelfde nummer bij elkaar.
label=1 als de kandidaat de juiste structuur is, anders 0.
mid=Nummer van het molecuul of de query in het paneel.
feature_definition_id=Verwijst naar de vastgelegde definitie van een kenmerk.
source_record_id=Verwijst naar het oorspronkelijke record in de bron.
source_id=Verwijst naar de bron in het bronregister.
artifact_id=Nummer van een vastgelegd bestand.
model_id=Verwijst naar het model in het modelregister.
preprocess_id=Versie van de bewerking van het spectrum. Samen met spectrum_id de sleutel van een schoon spectrum.
candidate_id=Nummer van de kandidaat binnen een query.
candidate_set_id=Nummer van de verzameling kandidaten waar de rij bij hoort.
hypothesis_id=Nummer van een aanname over het ion, zoals adduct en lading.
method_id=Verwijst naar de gebruikte rekenmethode.
release_id=Nummer van de uitgave van de dataset.
split_id=Verwijst naar de gebruikte verdeling in train, validatie en test.
alias_group_id=Groep van schrijfwijzen die dezelfde stof aanduiden.
experiment_id=Nummer van de proef.
fragment_id=Nummer van het fragment.
isomer_group_id=Groep van structuren met dezelfde formule.
connectivity_id=Verwijst naar het 2D-skelet zonder stereochemie.
parent_structure_id=Structuur waar deze vorm van is afgeleid.
taxonomy_id=Verwijst naar de klasse in het taxonomieregister.
rank=Plaats in de ranglijst; 1 is de beste.
truth_rank=Plaats van de juiste structuur in de ranglijst.
baseline=Score van de uitgangsmethode.
baseline_rank=Plaats in de ranglijst van de uitgangsmethode.
score=Score van de kandidaat; hoger is beter.
row_id=Rijnummer in de bronbibliotheek, vaak een rij van train.parquet.
name=Naam.
status=Stand van de rij of de run.
uri=Plaats van het bestand.
source=Naam van de bron.
licence=Licentie van de bron.
file=Bronbestand.
version=Versienummer.
revision=Versie van de bron of het model.
bytes=Bestandsgrootte in bytes.
format=Bestandsformaat.
row_count=Aantal rijen.
sha256=Controlesom van het bestand.
record_sha256=Controlesom van het bronrecord.
code_sha256=Controlesom van de code.
config_sha256=Controlesom van de instellingen.
manifest_sha256=Controlesom van de bestandenlijst.
environment_sha256=Controlesom van de softwareomgeving.
code_commit=Git-commit van de code waarmee de rij is gemaakt.
started_utc=Begintijd in UTC.
completed_utc=Eindtijd in UTC.
created_utc=Aanmaaktijd in UTC.
failure_reason=Reden als de berekening is mislukt.
missing_mask=Geeft per waarde aan of die ontbreekt.
formal_charge=Formele lading van de structuur of het atoom.
charge=Lading.
ion_charge=Lading van het ion.
multiplicity=Aantal moleculen in het ion of de spinmultipliciteit; zie de tabel.
cohort=Deelpanel waar de query bij hoort.
raw_key=Identiteit zoals die in de bron stond, vóór normalisatie.
parent_key=Identiteit van de bekende stof waar de kandidaat van is afgeleid.
reaction=Reactieregel waarmee de kandidaat is gemaakt.
n_spectra=Aantal spectra.
n_cand=Aantal kandidaten bij de query.
n_peaks=Aantal pieken.
peak_count=Aantal pieken.
n_cids=Aantal PubChem-nummers met deze structuur.
pubchem_cid=Nummer van de stof in PubChem.
cid=Nummer van de stof in PubChem.
in_pubchem=Of de structuur in PubChem staat.
in_pool=Of de juiste structuur in de kandidatenpool staat.
exact_mass=Exacte massa van de neutrale stof in dalton.
exact_mass_da=Exacte massa van de neutrale stof in dalton.
mono_mass=Mono-isotopische massa in dalton.
neutral_mass_da=Massa van de neutrale stof in dalton.
atom_count=Aantal atomen.
heavy_atoms=Aantal atomen zonder waterstof.
component_count=Aantal losse delen in de structuur, bijvoorbeeld 2 bij een zout.
aromatic=Of het atoom, de binding of de ring aromatisch is.
atom_index=Nummer van het atoom in de structuur.
atom_indices=Nummers van de betrokken atomen.
bond_index=Nummer van de binding in de structuur.
full_inchikey=Volledige InChIKey, met stereochemie.
inchi=Volledige InChI-tekst.
stereo_status=In hoeverre de stereochemie is vastgelegd.
enhanced_stereo_json=Extra stereogegevens in JSON.
mzs=Lijst met m/z-waarden van de pieken.
intensities=Lijst met intensiteiten, in dezelfde volgorde als de m/z-waarden.
adduct_raw=Adduct zoals de bron het schreef.
instrument_raw=Apparaatnaam zoals de bron die schreef.
instrument_family=Apparaattype, samengevat tot een groep.
collision_energy=Botsingsenergie.
collision_energy_raw=Botsingsenergie zoals de bron die schreef.
collision_energy_unit=Eenheid van de botsingsenergie.
collision_energy_values=Botsingsenergie als lijst van getallen.
polarity=Polariteit van de meting.
retention_time_seconds=Retentietijd in seconden.
peak_index=Nummer van de piek in het spectrum.
delta_mass_da=Massaverschil in dalton.
ppm_tolerance=Toegestane massa-afwijking in ppm.
fp_mlp_gap=Verschil met de beste kandidaat op het kenmerk fp_mlp.
packed_bits=Fingerprint, opgeslagen als bits.
on_bit_count=Aantal bits dat aan staat in de fingerprint.
bit_count=Lengte van de fingerprint in bits.
morgan4096=Morgan-fingerprint met 4.096 bits.
morgan4096_chiral=Morgan-fingerprint met 4.096 bits en stereochemie.
embedding_dimension=Aantal getallen in de vector van het model.
embedding_status=Of de vector is berekend.
dimension=Aantal getallen per rij.
pc_rank=Plaats op populariteit in PubChem.
pc_pop=Populariteit in PubChem.
fold=Nummer van het deel in de kruisvalidatie.
fold_id=Nummer van het deel in de kruisvalidatie.
random_seed=Startgetal van de toevalsgenerator.
metric_name=Naam van de maat.
value=Waarde.
ci_low=Ondergrens van het betrouwbaarheidsinterval.
ci_high=Bovengrens van het betrouwbaarheidsinterval.
scaffold_smiles=Ringskelet van de structuur als SMILES.
murcko_scaffold=Ringskelet volgens Bemis en Murcko.
uniprot_acc=Nummer van het eiwit in UniProt.
organism_name=Naam van het organisme.
ncbi_tax_id=Nummer van het organisme bij NCBI.
global_plddt=Gemiddelde betrouwbaarheid van de AlphaFold-structuur, van 0 tot 100.
rhea_id=Nummer van de reactie in Rhea.
rhea_degree=Aantal Rhea-reacties waarin de stof voorkomt.
n_ec_numbers=Aantal enzymklassen (EC-nummers) bij de stof.
is_hub_cofactor=Of de stof in heel veel reacties voorkomt, zoals water of ATP.
coconut_ids=Nummers van de stof in COCONUT.
chebi_ids=Nummers van de stof in ChEBI.
npc_class=Klasse volgens NPClassifier.
npc_superclass=Hoofdklasse volgens NPClassifier.
npc_pathway=Biosyntheseroute volgens NPClassifier.
classyfire_class=Klasse volgens ClassyFire.
classyfire_superclass=Hoofdklasse volgens ClassyFire.
classyfire_subclass=Subklasse volgens ClassyFire.
g27_category=Een van de 27 categorieën van de eigen indeling.
n_members=Aantal stoffen in de groep.
medoid_smiles=SMILES van de meest centrale stof in de groep.
medoid_ik14=InChIKey, eerste blok, van de meest centrale stof in de groep.""".split('\n'))
ST_={'min':'kleinste waarde','max':'grootste waarde','median':'mediaan','mean':'gemiddelde','p05':'5e percentiel','p25':'25e percentiel','p75':'75e percentiel','p95':'95e percentiel','sd':'standaarddeviatie'}
GR={'mass':'de massa in dalton','logp':'logP','tpsa':'het polaire oppervlak','fsp3':'het aandeel sp3-koolstof','hba':'het aantal H-brugacceptoren','hbd':'het aantal H-brugdonoren','heavy_atoms':'het aantal atomen zonder waterstof','rings':'het aantal ringen','aromatic_rings':'het aantal aromatische ringen','rot_bonds':'het aantal draaibare bindingen','sugar_rings':'het aantal suikerringen','stereocentres':'het aantal stereocentra','rdbe':'de onverzadigdheid (ringen plus dubbele bindingen)','o_c':'de verhouding O/C','h_c':'de verhouding H/C','n_c':'de verhouding N/C','mass_defect':'het massadefect','kmd_ch2':'het Kendrick-massadefect (CH2)','mz_mh':'de m/z van [M+H]+','mz_mna':'de m/z van [M+Na]+','mz_mnh4':'de m/z van [M+NH4]+','mz_m_h':'de m/z van [M-H]-'}
def afgeleid(a):
    if a in KOLA: return KOLA[a]
    m=re.fullmatch(r'(.+)_(min|max|median|mean|p05|p25|p75|p95|sd)',a)
    if m and m[1] in GR: return f'{ST_[m[2]].capitalize()} van {GR[m[1]]} in de groep.'
    if m and (q:=re.fullmatch(r'n_([A-Z][a-z]?)',m[1])): return f'{ST_[m[2]].capitalize()} van het aantal {q[1]}-atomen in de groep.'
    if a.startswith('fg_') and 'parent' not in a: return f"Functionele groep {a[3:].replace('_',' ')}: aandeel of aanwezigheid in de groep."
for a in sorted(echt-heeft):
    d=afgeleid(a)
    if d: heeft.add(a); GL.append({'w':a,'s':'kolom (afgeleid)','d':d,'b':AF})
waar=collections.defaultdict(list)
for i,d in enumerate(DS):
    for t in d.get('tab') or []:
        for a,_ in t['kol']:
            if i not in waar[a]: waar[a].append(i)
for g in GL: g['ds']=waar.get(g['w'],[]); g['t']=[t['t'] for t in TAB if any(k[0]==g['w'] for k in t['kol'])][:12]
GL.sort(key=lambda g:g['w'].lower()); zonder=sorted(echt-heeft)
# ---------- run times (Codex, notebook_runtime_v12_v39_20261212): the rows are copied into the page, so a version backup stays complete ----------
import csv
RT=H/'outputs/CASMI26/notebook_runtime_v12_v39_20261212'; LT={'rij':[],'deel':[],'som':{},'pad':str(RT/'index.html')}
if (RT/'per_inzending.csv').exists():
    fl=lambda x:float(x) if x not in('',None) else None
    for r in csv.DictReader((RT/'per_inzending.csv').open()):
        LT['rij'].append({'ref':r['submission_ref'],'l':r['label'],'k':r['kernel'].split('/')[-1],'v':r['version'],'d':r['submitted_utc'][:16].replace('T',' '),'st':r['official_status'].replace('SubmissionStatus.',''),'p':fl(r['public_score']),'om':r['commit_scope'],'u':fl(r['commit_logged_hours']),'tr':fl(r['training_observed_seconds']),'trm':r['training_model'],'h8':fl(r['projected_800_same_hardware_h']),'h10':fl(r['projected_1000_same_hardware_h']),'gpu':r['gpu_stage5']=='True','mod':r['models_seen_in_log']})
    LT['deel']=[{'ref':r['submission_ref'],'c':r['component'],'s':fl(r['seconds']),'pct':fl(r['pct_commit_wall']),'op':r['device']} for r in csv.DictReader((RT/'model_timing.csv').open())]; LT['som']=json.loads((RT/'summary.json').read_text()); LT['stand']=dt.datetime.fromtimestamp((RT/'per_inzending.csv').stat().st_mtime,dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
print('looptijden:',len(LT['rij']),'inzendingen,',len(LT['deel']),'onderdelen')
schrijf('catalogus',{'nu':NU,'nb':NB,'ds':DS,'tab':TAB,'gl':GL,'zonder':zonder,'lt':LT})
print(len(NB),'notebooks,',sum(n['ok'] for n in NB),'met bronnen;',len(DS),'bronnen;',len(TAB),'tabellen;',len(GL),'begrippen;',len(zonder),'kolommen zonder omschrijving')
print('zonder bronnen:',[n['k'] for n in NB if not n['ok']]); print('zonder uitleg:',[d['id'] for d in DS if not d['wat']])

# ---------- graphs: {soorten:[naam], rel:[naam], n:[[label,soort,groep,info]], e:[[i,j,rel,gewicht]]} ----------
class G:
    def __init__(s,titel,uitleg,bron): s.d={'titel':titel,'uitleg':uitleg,'bron':bron,'soorten':[],'rel':[],'n':[],'e':[]}; s.i={}; s.z=set()
    def _x(s,l,v):
        if v not in s.d[l]: s.d[l].append(v)
        return s.d[l].index(v)
    def n(s,id,label,soort,**info):
        if id not in s.i: s.i[id]=len(s.d['n']); s.d['n'].append([label,s._x('soorten',soort),{k:v for k,v in info.items() if v not in(None,'',[])}])
        return s.i[id]
    def e(s,a,b,rel,w=1):
        if a in s.i and b in s.i and (a,b,rel) not in s.z: s.z.add((a,b,rel)); s.d['e'].append([s.i[a],s.i[b],s._x('rel',rel),w])
    def uit(s,naam): schrijf(naam,s.d); print('  ',len(s.d['n']),'knopen',len(s.d['e']),'verbanden',dict(collections.Counter(s.d['soorten'][x[1]] for x in s.d['n'])))
# LightRAG
ST={'chapter':'Hoofdstuk','version':'Notebookversie','DATA_TABLE':'Datatabel','DECLARED_SOURCE':'Bron','definition':'Definitie','code_symbol':'Code','theory':'Theorie','DATA_DOMAIN':'Datadomein','EXPERIMENT_RESULT':'Resultaat','PROTOCOL':'Protocol','hub':'Hub','experiment':'Proef','evidence':'Eerder getest bewijs','testset':'Testset','thema':'Onderwerp','rule':'JEV-regel','document':'Preregistratie of verslag','manuscript':'Manuscript','bus':'Busuitslag'}
RT={'mentions':'noemt','declared_source,cross_graph':'gebruikt bron','FOREIGN_KEY,LINEAGE,JOIN':'verwijst naar','contains,monografie':'bevat','scored':'scoorde','citesTheory':'steunt op','defines':'definieert','implementedBy':'staat in code','PACKAGE_TABLE':'pakket van','formalises':'formaliseert','contains,node2':'bevat','mentions,cross_graph':'noemt','contains,laptop':'bevat','INFORMS,NOT_MIGRATED':'voedt','contains':'bevat','getest_op':'getest op','afgekeurd_door':'afgekeurd door','vervangt':'vervangt','gebruikt_dataset':'gebruikt bron','verwijst_naar':'verwijst naar'}
b=json.loads((H/'Kaggle/CASMI/kennisgraaf/lightrag_store/build.json').read_text()); mt=dt.datetime.fromtimestamp((H/'Kaggle/CASMI/kennisgraaf/lightrag_store/build.json').stat().st_mtime).strftime('%d-%m-%Y')
g=G('LightRAG','Begrippen, versies, proeven, testsets, bronnen en tabellen uit de monografie, het manuscript, de preregistraties en de AgentBus, met de tekstfragmenten waar ze uit komen.',f'LightRAG-opslag van {mt}: {punt(b["chunks"])} tekstfragmenten, {b["entities"]} begrippen, {punt(b["relationships"])} verbanden. De verbanden zijn door een script gelegd, niet door een taalmodel.')
for e in kg['entities']:
    d=e['description']
    if d.startswith('{'):
        j=json.loads(d); d=(f"Tabel {j['table']} in domein {j['domain']}. Sleutel: {', '.join(j['primary_key'])}. Kolommen: {', '.join(j['columns'])}." if 'columns' in j else f"Bron {j['reference']}. Status: {', '.join(j.get('declared_statuses',[]))}." if 'reference' in j else f"Domein {j.get('domain')}, gepland pakket {j.get('planned_package')}." if 'domain' in j else d[:700]); nm=j.get('table') or j.get('reference') or e['entity_name'].split(':')[-1]
    else: nm=e['entity_name']
    g.n(e['entity_name'],nm,ST.get(e['entity_type'],e['entity_type']),t=d[:1200],c=e['source_id'])
for r in kg['relationships']:
    g.e(r['src_id'],r['tgt_id'],RT.get(r['keywords'],r['keywords']),r.get('weight',1))
g.d['tekst']=[[c['source_id'],re.sub(r'[\w.+-]+@[\w-]+\.\w+','[e-mail]',c['content'][:2600]),c['file_path']] for c in kg['chunks']]; g.uit('lightrag')
# Moleculen: per released case, made on node2 by kennisgraaf/mol_graaf.py; kept out of the pull request
if (W/'moleculen.json').exists():
    m=L('moleculen.json'); m['uitleg']='Per testgeval de 25 kandidaten van de E5-volgorde en wat hen verbindt: zelfde formule of ringskelet, trainingsmoleculen met een spectrum dat erop lijkt, bekende formuleverschillen, enzymreacties en organismen.'
    m['bron']=f"{punt(len(m['cases']))} van de 1.229 vrijgegeven gevallen van testset U: dezelfde selectie als de tien experimenten. De trainingsburen zijn gezocht zonder de moleculen van U, V, R3DEV, FRESHDEV en NP-DEV. Reacties: Rhea en de productenlijst L350F. Organismen: LOTUS. Intern: bevat antwoorden uit de trainingsdata."
    schrijf('moleculen',m); print('  ',len(m['cases']),'gevallen')
# GitNexus
gb=L('gn_bron.json'); com={r[0]:r for r in md('gn_com.json')}; mem=dict(md('gn_mem.json')); fn={r[0]:r for r in md('gn_fn.json')}; cl={r[0]:r for r in md('gn_cl.json')}; inpr=set(gb['pr_bestanden'])
GH=lambda p:None if p.startswith('node2/') else 'https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/'+(gb['pr'] if p in inpr else gb['main'])+'/'+p
g=G('GitNexus','De code van de repository: functies, klassen en bestanden, met wie wie aanroept. Groepen zijn door GitNexus gevonden en bestaan uit functies die veel samen voorkomen.',f'GitNexus-index van {gb["indexedAt"][:10]} op main ({gb["main"][:8]}) plus PR #{gb["pr_nr"]} ({gb["pr"][:8]}) en de meetcode van node2: {punt(gb["stats"]["files"])} bestanden en {punt(gb["stats"]["nodes"])} symbolen. De map archive doet niet mee. Hier staan alleen functies, klassen, groepen en bestanden met een import.')
for i,r in com.items(): g.n(i,r[1].replace('_',' ')+' · '+i.split('_')[1],'Groep',t=f'{r[2]} symbolen, samenhang {float(r[3] or 0):.2f}')
for S,nm in((fn,'Functie'),(cl,'Klasse')):
    for i,r in S.items(): g.n(i,r[1],nm,p=r[2]+':'+str(int(r[3] or 0)+1),u=GH(r[2]) and GH(r[2])+'#L'+str(int(r[3] or 0)+1))
for a,x in mem.items(): g.e(a,x,'hoort bij')
for a,x,t in md('gn_calls.json'): g.e(a,x,'roept aan' if t=='CALLS' else 'breidt uit')
for a,x in md('gn_imp.json'):
    for q in(a,x): p=q.split(':',1)[1]; g.n(q,p.split('/')[-1],'Bestand',p=p,u=GH(p))
    g.e(a,x,'importeert')
g.uit('gitnexus')
# CodeGraph: AST of the notebooks themselves
g=G('CodeGraph','De code in de notebooks zelf: welke functies elke versie bevat, wat ze aanroepen en welke bronnen de versie leest. Een functie met dezelfde naam maar andere inhoud krijgt een volgnummer.','')
def bomen(src,diep=0):
    src='\n'.join('' if re.match(r'\s*[%!]',l) else l for l in src.split('\n'))
    try: t=ast.parse(src)
    except Exception: return
    yield t
    if diep<2:
        for x in ast.walk(t):
            if isinstance(x,ast.Constant) and isinstance(x.value,str) and len(x.value)>300 and 'def ' in x.value: yield from bomen(x.value,diep+1)
ROL=[(r'cas9|cross','herordenen met het spectrum'),(r'val_probs','voorspelde kansen op de validatieset'),(r'fpnet|^fp_|fingerprint','vingerafdruk voorspellen'),(r'iceb|glac|gen\b|inten|forward|fwdfrag','spectrum voorspellen'),(r'dream|ums|ultra|embed|encoder|ssl','spectrum als vector'),(r'e5|rank|lgb|xgb|zoo|z[34]|cat27|strat','kandidaten rangschikken'),(r'jepa|clip|retriev','zoeken met spectrum en structuur'),(r'scor|tb_|l2','kandidaten scoren')]
ver=collections.defaultdict(dict); gelezen=0; PK=collections.Counter()
for k,n in enumerate(NB):
    if not n['f']: continue
    f=Path(n['f']); src=[''.join(c['source']) for c in json.loads(f.read_text())['cells'] if c['cell_type']=='code'] if f.suffix=='.ipynb' else [f.read_text()]
    nid='nb:'+n['k']; g.n(nid,(n['v']+' · ' if n['v'] else '')+n['k'].replace('casmi26-',''),'Notebook',t=f"{len(src)} codecellen"+(f", beste publieke score {str(n['b']).replace('.',',')}" if n['b'] else ''),nb=k); gelezen+=1; hier={}; roept=[]
    for s in src:
        for t in bomen(s):
            for x in ast.walk(t):
                if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    h=hashlib.sha256(ast.dump(x,annotate_fields=False).encode()).hexdigest()[:10]; vs=ver[x.name]; nr=vs.setdefault(h,len(vs)+1); fid=f'fn:{x.name}:{h}'
                    doc=(ast.get_docstring(x) or '').split('\n')[0][:200]; g.n(fid,x.name+('' if nr==1 else f' ({nr})'),'Functie',t=(doc+' ' if doc else '')+f'{(x.end_lineno or x.lineno)-x.lineno+1} regels',eerst=n['k']); g.e(nid,fid,'bevat'); hier[x.name]=fid
                    roept.append((fid,{c.func.id for c in ast.walk(x) if isinstance(c,ast.Call) and isinstance(c.func,ast.Name)}))
                elif isinstance(x,(ast.Import,ast.ImportFrom)):
                    for p in {(a.name if isinstance(x,ast.Import) else x.module or '').split('.')[0] for a in x.names}:
                        if p and p not in('__future__',): pid='pk:'+p; PK[p]+=1; g.n(pid,p,'Pakket'); g.e(nid,pid,'importeert')
    for a,S in roept:
        for x in S:
            if x in hier and hier[x]!=a: g.e(a,hier[x],'roept aan')
    mf=collections.Counter(q.split('/')[-1] for q in re.findall(r"[\w./{}*-]+\.(?:pt|pth|ckpt|safetensors|cbm|lgb|joblib|pkl|onnx|ubj)\b",'\n'.join(src)) if re.search(r'\w{3}',q.split('/')[-1].rsplit('.',1)[0]))
    for q in mf: g.n('mf:'+q,q,'Modelbestand',t='Bestandsnaam van een model in de code van het notebook. Rol: '+next((r for p,r in ROL if re.search(p,q,re.I)),'niet af te leiden uit de naam')+'.'); g.e(nid,'mf:'+q,'laadt model')
    for x in n['src']: g.n('ds:'+x,x,'Bron',ds=next(i for i,d in enumerate(DS) if d['id']==x)); g.e(nid,'ds:'+x,'leest')
for naam,vs in ver.items():
    v=list(vs)
    for a,x in zip(v,v[1:]): g.e(f'fn:{naam}:{a}',f'fn:{naam}:{x}','volgende variant')
g.d['bron']=f'Gemaakt op {NU[:10]} met de Python-parser over {gelezen} notebooks (V12–V39* en Track B). Zonder code: {", ".join(n["k"] for n in NB if not n["f"]) or "geen"}; die staan niet meer in onze Kaggle-lijst en niet op de laptop. Er is geen los CodeGraph-programma geïnstalleerd; dit is een eigen opbouw.'; g.uit('codegraph')
# ChemField
sys.path.insert(0,str(H/'repo/pulse/src'))
from knitweb.core.canonical import cid
C=H/'repo/knitweb-chemfield/ms-identification/casmi26'; smry=json.loads((C/'summary.json').read_text())
KS={'casmi-kg-notebook':'Openbaar notebook','casmi-kg-dataset':'Dataset','casmi-kg-component':'Methode','casmi-kg-family':'Methodefamilie','casmi-kg-lbgroup':'Groep op ranglijst','casmi-kg-background':'Achtergrond','casmi-kg-kaggle-tier':'Kaggle-niveau','casmi-theory':'Theorie','casmi-experiment-fact':'Proef','casmi-official-fact':'Officiële score','casmi-proposal':'Voorstel','casmi-public-anchor':'Openbaar anker','casmi-bottleneck':'Knelpunt','casmi-theory-concept':'Begrip','casmi-theory-claim':'Bewering','casmi-definition':'Definitie','casmi-code-anchor':'Code'}
RS={'usesMethod':'gebruikt methode','usesDataset':'gebruikt dataset','coOccurs':'komt samen voor','groupUsesMethod':'groep gebruikt','forkOf':'kopie van','inFamily':'hoort bij','groupBackground':'achtergrond','groupKaggleTier':'niveau','authorTeamIn':'team in','explains':'verklaart','improvesOver':'verbetert','anchorsToNotebook':'verankerd in','designs':'ontwerpt','validates':'bevestigt','instantiatedBy':'toegepast in','enables':'maakt mogelijk','addressedBy':'aangepakt door','hasSubject':'onderwerp','hasObject':'lijdend voorwerp'}
g=G('ChemField','De openbare ChemField-graaf van CASMI 2026: welke methoden en datasets openbare notebooks gebruiken, plus theorie, proeven en knelpunten.',f'ChemField/chemfield, momentopname {smry["snapshot"]}: {smry["notebooks"]} openbare notebooks, ondertekende records. Scores van notebooks zijn claims van de auteur.')
for sub in('','theory-facts/','theory-relations/'):
    for l in open(C/(sub+'records.jsonl')):
        r=json.loads(l)['record']; i=cid(r); nm=r.get('name') or r.get('title') or r.get('slug') or r.get('claim') or r['kind']
        tx=r.get('summary') or r.get('text') or r.get('claim') or ''; ex=[f"score volgens auteur {r['score_claim_milli']/1000:.3f}".replace('.',',') if r.get('score_claim_milli') else '',f"{r['votes']} stemmen" if r.get('votes') else '',f"formule: {r['formula']}" if r.get('formula') else '',f"status: {r['evidence_status']}" if r.get('evidence_status') else '']
        g.n(i,str(nm)[:90],KS.get(r['kind'],r['kind']),t=' · '.join(x for x in [str(tx)[:900],*ex] if x),u=r.get('url'))
mis=0
for sub in('','theory-facts/','theory-relations/'):
    for l in open(C/(sub+'edges.jsonl')):
        e=json.loads(l); mis+=e['src'] not in g.i or e['dst'] not in g.i; g.e(e['src'],e['dst'],RS.get(e['rel'],e['rel']),e.get('weight') or 1)
print('   chemfield-verbanden zonder knoop:',mis); g.uit('chemfield')
