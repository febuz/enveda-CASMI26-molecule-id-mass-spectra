"""Remote CPU preparation from exact MARINA raw inputs; no NMR or checkpoints."""
from datetime import datetime,timezone
import gzip,hashlib,json,math,sqlite3,time,zipfile,zlib
from pathlib import Path
from urllib.request import urlopen
from rdkit import Chem,RDLogger
from rdkit.Chem.Descriptors import ExactMolWt

ROOT=Path('/content/marina'); OUT=ROOT/'asset'; OUT.mkdir(parents=True,exist_ok=True)
EXPECTED='12087760193b0fe107eb123046c53da2deea15695c28167d4e736665a7863c1a'

def marina_digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(8*1024**2),b''): h.update(b)
    return h.hexdigest()


def marina_prepare_asset():
    RDLogger.DisableLog('rdApp.*'); start=time.monotonic()
    url='https://zenodo.org/records/23467495/files/MARINA-DB-raw.zip?download=1'
    archive=ROOT/'MARINA-DB-raw.zip'
    if not archive.exists() or marina_digest(archive)!=EXPECTED:
        h=hashlib.sha256(); size=0
        with urlopen(url,timeout=120) as r, archive.open('wb') as f:
            while True:
                block=r.read(8*1024**2)
                if not block: break
                size+=len(block); assert size<=1_100_000_000
                h.update(block); f.write(block)
                if size//(64*1024**2)!=(size-len(block))//(64*1024**2):
                    print(json.dumps({'stage':'download','bytes':size}),flush=True)
        assert h.hexdigest()==EXPECTED,'MARINA source archive hash mismatch'
    assert archive.stat().st_size==1089709776
    database=OUT/'marina_spectra.sqlite'
    if database.exists(): raise RuntimeError('Refuse to mix a partial database; use a fresh output directory')
    con=sqlite3.connect(database)
    con.execute('CREATE TABLE spectra (smiles TEXT, mass REAL, adduct TEXT, peaks BLOB, UNIQUE(smiles,adduct))')
    counts={}; field_examples={}; invalid=0
    with zipfile.ZipFile(archive) as z:
        for suffix,adduct in [('iceberg_pos.jsonl.gz','[M+H]+'),('iceberg_neg.jsonl.gz','[M-H]-')]:
            members=[n for n in z.namelist() if n.endswith('/'+suffix) or n==suffix]
            assert len(members)==1,(suffix,members)
            number=added=0; batch=[]
            with z.open(members[0]) as raw, gzip.GzipFile(fileobj=raw) as stream:
                for line in stream:
                    record=json.loads(line); number+=1
                    if number==1: field_examples[adduct]=sorted(record)
                    smi=record['SMILES']; mol=Chem.MolFromSmiles(smi)
                    if mol is None: invalid+=1; continue
                    peaks=[[float(m),float(v)] for m,v in record['peaks']
                           if math.isfinite(float(m)) and math.isfinite(float(v)) and float(m)>0 and float(v)>0]
                    if not peaks: continue
                    mass=float(ExactMolWt(mol)); blob=zlib.compress(json.dumps(peaks,separators=(',',':')).encode(),3)
                    batch.append((smi,mass,adduct,blob))
                    if len(batch)>=1000:
                        before=con.total_changes
                        con.executemany('INSERT OR IGNORE INTO spectra VALUES (?,?,?,?)',batch)
                        added+=con.total_changes-before; con.commit(); batch=[]
                    if number%20000==0:
                        print(json.dumps({'stage':'indexing','adduct':adduct,'rows':number,'seconds':round(time.monotonic()-start)}),flush=True)
            before=con.total_changes
            con.executemany('INSERT OR IGNORE INTO spectra VALUES (?,?,?,?)',batch); con.commit()
            added+=con.total_changes-before; counts[adduct]={'source_rows':number,'indexed':added}
    con.execute('CREATE INDEX mass_adduct ON spectra(adduct,mass)'); con.commit()
    assert all(v['indexed']>0 for v in counts.values())
    assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; con.close()
    receipt={'status':'PREPARED','record':23467495,'doi':'10.5281/zenodo.23467495',
             'license':'CC BY-NC 4.0','attribution':'Tong et al., MARINA dataset, benchmark and checkpoints',
             'source_url':url,'source_archive_sha256_verified':EXPECTED,'source_bytes':archive.stat().st_size,
             'database_sha256':marina_digest(database),'counts':counts,'invalid_structures':invalid,
             'raw_record_fields':field_examples,'collision_energy_policy':'CE-agnostic auxiliary similarity; no energy equivalence claimed',
             'synthetic_spectra':True,'spectral_predictor_reported_by_authors':'ICEBERG 2.1',
             'runtime_seconds':time.monotonic()-start,'prepared_utc':datetime.now(timezone.utc).isoformat(),
             'gpu_used':False,'official_submission':False}
    (OUT/'marina_provenance.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt),flush=True)


if __name__=='__main__': marina_prepare_asset()
