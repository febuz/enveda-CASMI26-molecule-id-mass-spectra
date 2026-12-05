"""Stream licence-filtered public MassBank metadata; no structures or pandas."""
from pathlib import Path
import argparse,hashlib,json,re,time
import ijson
import numpy as np
import polars as pl

def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);start=time.monotonic();permitted={}
    with (a.source/'MassBank_2026_11.json').open('rb') as stream:
        for obj in ijson.items(stream,'item'):
            if obj.get('@type')!='Dataset':continue
            license=str(obj.get('license',''))
            if re.search(r'creativecommons.org/(?:licenses/(?:by|by-sa)/|publicdomain/zero/)',license):
                permitted[obj.get('identifier')]={'license':license,'url':str(obj.get('url',''))}
    selected=[];seen=set()
    def accept(meta,peaks):
        accession=meta.get('db');source=permitted.get(accession)
        if not source or meta.get('spectrumtype')!='MS2' or 'ESI' not in meta.get('instrumenttype',''):return
        if meta.get('precursortype')!='[M+H]+':return
        try:mass=float(meta['precursormz'])
        except (ValueError,KeyError):return
        key=meta.get('inchikey','')[:14]
        if not key or key in seen or not 0<mass<=1000 or len(peaks)<8:return
        values=np.asarray(peaks,float);ok=np.isfinite(values).all(axis=1)&(values[:,0]>0)&(values[:,1]>0);values=values[ok]
        if len(values)<8:return
        seen.add(key);selected.append({'molecule_id':f'massbank_gpu_{len(selected):03d}',
            'precursor_mz':mass,'adduct':'[M+H]+','ms2_mzs':values[:,0].tolist(),
            'ms2_normalized_intensities':(values[:,1]/values[:,1].max()).tolist(),
            'source_accession':accession,'source_url':source['url'],'source_license':source['license']})
    meta={};peaks=[];reading=False
    with (a.source/'MassBank_2026_11.msp').open() as stream:
        for raw in stream:
            line=raw.strip()
            if not line:
                if meta:accept(meta,peaks)
                if len(selected)>=64:break
                meta={};peaks=[];reading=False;continue
            if reading:
                match=re.match(r'^([+\-\d.eE]+)\s+([+\-\d.eE]+)',line)
                if match:peaks.append((float(match[1]),float(match[2])))
            elif ':' in line:
                key,value=line.split(':',1);key=re.sub('[^a-z0-9]','',key.casefold());meta.setdefault(key,value.strip())
                if key=='numpeaks':reading=True
    assert len(selected)>=4,'Not enough licence-filtered measured spectra'
    frame=pl.DataFrame(selected)
    frame.select('molecule_id','precursor_mz','adduct','ms2_mzs','ms2_normalized_intensities').write_parquet(a.out/'public_gpu_fixture.parquet')
    frame.select('molecule_id','source_accession','source_url','source_license').write_csv(a.out/'source_attribution.csv')
    (a.out/'source_report.json').write_text(json.dumps({'status':'passed','records':len(selected),'licences':'CC0/BY/BY-SA only',
        'deduplication':'raw InChIKey14 groups, not a certified official-metric identity count',
        'structures_passed_to_model':False,'identification_accuracy_measured':False,
        'source_json_sha256':sha(a.source/'MassBank_2026_11.json'),'source_msp_sha256':sha(a.source/'MassBank_2026_11.msp'),
        'fixture_sha256':sha(a.out/'public_gpu_fixture.parquet'),'seconds':time.monotonic()-start},indent=2))

if __name__=='__main__':main()
