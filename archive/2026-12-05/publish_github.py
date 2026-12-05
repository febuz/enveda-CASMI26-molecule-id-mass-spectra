"""Publish this code project only, to the explicitly requested private repository."""
from pathlib import Path
import subprocess,json,re,sys,fcntl

ROOT=Path(__file__).resolve().parent
REPO='febuz/enveda-CASMI26-molecule-id-mass-spectra'
_publish_lock=(ROOT/'.publish.lock').open('a+')
fcntl.flock(_publish_lock,fcntl.LOCK_EX)

def call(args,check=True):
 p=subprocess.run(args,cwd=ROOT,capture_output=True,text=True)
 if check and p.returncode:raise RuntimeError(f'{args[0]} failed: {p.stderr[-1800:]}')
 return p

user=json.loads(call(['gh','api','user']).stdout)
if user['login']!='febuz':raise RuntimeError('Active GitHub account changed; stop before creating a repository')
existing=call(['gh','repo','view',REPO,'--json','isPrivate,url'],check=False)
if existing.returncode==0 and not json.loads(existing.stdout)['isPrivate']:raise RuntimeError('Existing target repository is public; refusing to publish into it')
if not (ROOT/'.git').exists():call(['git','init','-b','main'])
call(['git','config','user.name',user.get('name') or user['login']])
call(['git','config','user.email',f"{user['id']}+{user['login']}@users.noreply.github.com"])
call(['git','add','.'])
staged=call(['git','diff','--cached','--name-only','--diff-filter=ACMR']).stdout.splitlines()
for name in staged:
 p=ROOT/name
 if p.stat().st_size>10_000_000:raise RuntimeError('Large binary unexpectedly staged: '+name)
 if any(part in {'assets','data','models','.kaggle'} for part in p.relative_to(ROOT).parts):raise RuntimeError('Data or credential directory unexpectedly staged')
 raw=p.read_bytes()
 if re.search(rb'(KGAT_|gh[pousr]_)[A-Za-z0-9_]{20,}',raw):raise RuntimeError('Potential token in staged file: '+name)
if staged:call(['git','commit','-m','Add private CASMI26 pipeline, notebooks and reproducibility reports'])
source_commit=call(['git','rev-parse','HEAD']).stdout.strip()
call([sys.executable,str(ROOT/'tracking.py'),'bind-commit',source_commit])
call(['git','add','VERSIONS.json','VERSIONS.csv'])
if call(['git','diff','--cached','--quiet'],check=False).returncode:
 call(['git','commit','-m','Bind verified experiment scores to source commit'])
if existing.returncode:
 call(['gh','repo','create',REPO,'--private','--description','Private CASMI26 model development, Colab training, offline Kaggle inference and versioned score tracking'])
info=json.loads(call(['gh','repo','view',REPO,'--json','nameWithOwner,isPrivate,url']).stdout)
if not info['isPrivate']:raise RuntimeError('Repository is not private; no push attempted')
origin=call(['git','remote','get-url','origin'],check=False)
if origin.returncode==0:
 if REPO.casefold() not in origin.stdout.casefold():raise RuntimeError('Unexpected existing origin')
 call(['git','remote','set-url','origin',info['url']+'.git'])
else:call(['git','remote','add','origin',info['url']+'.git'])
credentials=['-c','credential.helper=','-c','credential.helper=!gh auth git-credential']
call(['git',*credentials,'push','-u','origin','main'])
head=call(['git','rev-parse','HEAD']).stdout.strip()
remote=call(['git',*credentials,'ls-remote','origin','refs/heads/main']).stdout.split()[0]
if remote!=head:raise RuntimeError('Remote commit does not match the local commit')
snapshot=call(['git','ls-tree','-r','-l','-z',head]).stdout
blobs=[entry.split('\t',1)[0].split() for entry in snapshot.split('\0') if entry]
blobs=[entry for entry in blobs if entry[1]=='blob']
report={**info,'code_source_commit':source_commit,'pushed_commit':head,'remote_head_matches':True,
        'tracked_files':len(blobs),'tracked_bytes':sum(int(entry[3]) for entry in blobs)}
(ROOT/'reports/github_repository.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
