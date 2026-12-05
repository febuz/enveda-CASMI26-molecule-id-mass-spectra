"""Owner-approved supplemental retrieval; no cached hidden-test predictions.

Scores are research defaults, not OOF-selected improvements. NP panel is never
read by this inference module. Source lock is mandatory except discovery smoke.
"""
from pathlib import Path
import argparse, csv, hashlib, json, math, sys, time
import numpy as np
import polars as pl


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def metric_key(smiles):
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    Chem.RemoveStereochemistry(mol)
    mol = rdMolStandardize.TautomerEnumerator().Canonicalize(mol)
    return Chem.MolToInchiKey(mol)[:14]


def spectral_cosine(mz, intensity, ref_mz, ref_sqrt, ppm=10.):
    """One-to-one greedy matching on sorted peaks; sqrt intensities, L2 norm."""
    mz = np.asarray(mz, float); intensity = np.asarray(intensity, float)
    good = np.isfinite(mz) & np.isfinite(intensity) & (mz > 0) & (intensity > 0)
    mz, v = mz[good], np.sqrt(intensity[good]); order = np.argsort(mz); mz, v = mz[order], v[order]
    rm, rv = np.asarray(ref_mz, float), np.asarray(ref_sqrt, float)
    good = np.isfinite(rm) & np.isfinite(rv) & (rm > 0) & (rv > 0)
    rm, rv = rm[good], rv[good]; order = np.argsort(rm); rm, rv = rm[order], rv[order]
    norm = np.linalg.norm(v) * np.linalg.norm(rv)
    if norm == 0:
        return 0., 0
    i = j = matches = 0; dot = 0.
    while i < len(mz) and j < len(rm):
        tol = max(.002, ppm * mz[i] * 1e-6)
        if abs(mz[i] - rm[j]) <= tol:
            dot += v[i] * rv[j]; matches += 1; i += 1; j += 1
        elif mz[i] < rm[j]:
            i += 1
        else:
            j += 1
    return float(dot / norm), matches


class Assets:
    def __init__(self, input_root, profile, lock=None, discovery=False):
        self.input = Path(input_root); self.profile = profile; self.loaded = {}
        self.lock = lock or {}; self.discovery = discovery

    def file(self, reference, name):
        assert reference in self.profile['inference_sources'], reference
        owner, slug = reference.split('/')
        roots = [p for p in self.input.rglob(slug) if p.is_dir() and p.parent.name == owner]
        if not roots:
            roots = [p for p in self.input.glob(slug) if p.is_dir()]  # legacy Kaggle mount
        assert len(roots) == 1, (reference, roots)
        p = roots[0] / name; assert p.is_file(), p
        key = reference + '/' + name
        if key not in self.loaded:
            actual = digest(p); expected = self.lock.get(key, {}).get('sha256')
            assert self.discovery or expected is not None, 'Unpinned input: ' + key
            assert expected is None or actual == expected, 'Input changed: ' + key
            self.loaded[key] = {'sha256': actual, 'bytes': p.stat().st_size}
        return p


class VirtualTier:
    def __init__(self, assets):
        self.a = assets
        refs = {'mass':'ishankarnick/casmi26-vt0', 'off':'ishankarnick/casmi26-vt0',
                'smiles':'ishankarnick/casmi26-vt0', 'lp_e1':'ishankarnick/casmi26-vtlp',
                'pid':'ishankarnick/casmi26-vtpid'}
        self.arr = {k:np.load(assets.file(ref, 'vt_'+k+'.npy'), mmap_mode='r', allow_pickle=False)
                    for k,ref in refs.items()}
        n = len(self.arr['mass'])
        assert n == len(self.arr['lp_e1']) == len(self.arr['pid']) == len(self.arr['off']) - 1
        assert int(self.arr['off'][0]) == 0 and int(self.arr['off'][-1]) == len(self.arr['smiles'])
        for start in range(0,n,1000000):
            assert np.all(np.diff(self.arr['mass'][max(0,start-1):start+1000000]) >= 0)
        # Parent IDs are pool IDs, not row positions in a separately rebuilt pool.
        self.pool = pl.scan_parquet(assets.file('ahmedberatozer/casmi26-v2-pool','pool_meta.parquet'))
        assert 'pid' in self.pool.collect_schema(), 'Published parent pool must retain pid'

    def candidates(self, neutral_mass, ppm=10., limit=256):
        a = self.arr; tolerance = neutral_mass * ppm * 1e-6
        lo, hi = np.searchsorted(a['mass'], [neutral_mass-tolerance, neutral_mass+tolerance], side='left')
        hi = int(np.searchsorted(a['mass'], neutral_mass+tolerance, side='right'))
        ix = np.arange(int(lo),hi,dtype=np.int64)
        if not len(ix):
            return []
        scores = np.asarray(a['lp_e1'][ix],float)
        assert np.isfinite(scores).all()
        order = np.lexsort((ix,-scores))[:limit]; ix = ix[order]
        pids = np.unique(np.asarray(a['pid'][ix],np.int64))
        parents = self.pool.filter(pl.col('pid').is_in(pids.tolist())).collect()
        assert parents.height == parents['pid'].n_unique() == len(pids), 'Missing/nonunique parent mapping'
        parent_map = {r['pid']:r for r in parents.to_dicts()}
        rows=[]
        for i in ix:
            start,end=int(a['off'][i]),int(a['off'][i+1]); pid=int(a['pid'][i])
            s=bytes(a['smiles'][start:end]).decode('utf8')
            rows.append({'smiles':s,'source':'virtual','row':int(i),'parent_pid':pid,
                         'parent':parent_map[pid],'lp':float(a['lp_e1'][i])})
        return rows


class SpectralLibraries:
    def __init__(self, assets):
        self.a=assets
        self.g=pl.read_parquet(assets.file('taeyangg4/casmi26-extlib-gnps-full','ext_meta.parquet'))
        self.gm=np.load(assets.file('taeyangg4/casmi26-extlib-gnps-full','ext_mz.npy'),mmap_mode='r')
        self.gi=np.load(assets.file('taeyangg4/casmi26-extlib-gnps-full','ext_in.npy'),mmap_mode='r')
        assert len(self.g)==len(self.gm)==len(self.gi)
        assert {'licence','source_library','source_id'} <= set(self.g.columns)
        self.mb=pl.scan_parquet(assets.file('samartalwar/casmi-2026-spectral-library-massbankharmonized','spectra.parquet'))

    def hits(self, spectra, exclude_keys=()):
        excluded=set(exclude_keys); hits={}
        for q in spectra:
            pm=float(q['precursor_mz']); tolerance=pm*10e-6
            match=(np.abs(self.g['precursor_mz'].to_numpy()-pm)<=tolerance)&(self.g['adduct'].to_numpy()==q['adduct'])
            for i in np.flatnonzero(match):
                r=self.g.row(int(i),named=True)
                score,n=spectral_cosine(q['ms2_mzs'],q['ms2_normalized_intensities'],self.gm[i],self.gi[i])
                self._add(hits,r['normalized_smiles'],score,n,'gnps',r['licence'],r['source_id'],excluded)
            rows=self.mb.filter((pl.col('precursor_mz')-pm).abs()<=tolerance).filter(pl.col('adduct')==q['adduct']).collect()
            for r in rows.to_dicts():
                licence=r['license'] or ''
                if 'ND' in licence.upper().replace(' ','-').split('-'):
                    continue
                score,n=spectral_cosine(q['ms2_mzs'],q['ms2_normalized_intensities'],r['mzs'],np.sqrt(np.maximum(r['intensities'],0)))
                self._add(hits,r['smiles'],score,n,'massbank',licence,r['spectrum_id'],excluded)
        return list(hits.values())

    @staticmethod
    def _add(hits,smiles,score,n,source,licence,record,excluded):
        if n<4 or score<=0 or not licence:
            return
        k=metric_key(smiles)
        if not k or k in excluded:
            return
        item={'smiles':smiles,'source':source,'cosine':score,'matches':n,'key':k,'licence':licence,'record':record}
        if k not in hits or hits[k]['cosine']<score:
            hits[k]=item


class FoldSafeFP:
    def __init__(self,assets,device='cpu'):
        from casmi import fpnet,chem
        self.fpnet,self.chem,self.device=fpnet,chem,device;self.assets=assets;self.models={}
        ref='dmitriigluzdov/casmi26-fold-safe-fpnet'
        self.bits=np.load(assets.file(ref,'fp_bits.npy'),allow_pickle=False)
        assert self.bits.shape==(10226,) and self.bits.max()<chem.FP_RAW_BITS
        self.split=pl.read_parquet(assets.file(ref,'split.parquet'))
        self.paths=[assets.file(ref,f'fpnet_fold{k}.pt') for k in range(5)]

    def logits(self,spectra,validation_key=None):
        import torch
        # Query key is evaluation metadata only; never inferred from hidden target.
        items=[]
        for s in spectra[:8]:
            mz,it=self.fpnet.prep_peaks(s['ms2_mzs'],s['ms2_normalized_intensities'],s['precursor_mz'])
            ce=s.get('collision_energy_ev')
            if isinstance(ce,(list,tuple,np.ndarray)):
                values=np.asarray([v for v in ce if v is not None],float)
                values=values[np.isfinite(values)]
                ce=float(values.mean()) if len(values) else None
            known=ce is not None and np.isfinite(float(ce))
            items.append(dict(mz=mz,it=it,prec=s['precursor_mz'],adduct_ix=self.chem.ADDUCT_IX.get(s['adduct'],self.chem.ADDUCT_IX['<unk>']),ce=float(ce) if known else 0.,ce_known=float(known),n_merged=1,mode=1. if s['ionization_mode'].lower()=='positive' else -1.))
        inputs=self.fpnet.collate(items,self.device);out=[];used=[]
        for k,path in enumerate(self.paths):
            ck=torch.load(path,map_location='cpu',weights_only=True)
            hold=str(ck.get('args',{}).get('holdout',''))
            if validation_key:
                rows=self.split.filter((pl.col('inchikey14')==validation_key)|(pl.col('key')==validation_key))
                assert rows.height,'Evaluation identity absent from split; no assumed OOF'
                labels=set(rows['fold'].to_list())
                # This split is the public fold-0 assignment. Other checkpoints
                # need their own identity assignment, not a reused 'hold' label.
                if labels != {'np'} and not (k == 0 and labels == {'hold'}):
                    continue
                if not labels <= set(hold.split(',')):
                    continue
            m=self.fpnet.FPNet(ck['nbits'],d=ck['d'],layers=ck['layers'],heads=ck.get('heads',8))
            m.load_state_dict(ck['model'],strict=True);m.to(self.device).eval()
            with torch.inference_mode():
                z=m(*inputs)[0].float().mean(0).cpu().numpy()
            assert len(z)==len(self.bits) and np.isfinite(z).all()
            out.append(z);used.append(k);del m,ck
        assert out,'No checkpoint excludes this evaluation identity'
        return np.mean(out,axis=0),used

    def scores(self,smiles,logits):
        out=[]
        for s in smiles:
            f=self.chem.raw_fingerprint(s)
            out.append(float(f[self.bits]@logits) if f is not None else -math.inf)
        return np.asarray(out)


def rank_fusion(baseline,library,virtual,fp,logits):
    """Fixed research RRF; all four evidence channels consumed independently."""
    records={};scores={}
    def add(rows,weight):
        for rank,r in enumerate(rows,1):
            k=metric_key(r['smiles'])
            if k:
                records.setdefault(k,r);scores[k]=scores.get(k,0.)+weight/(60.+rank)
    add([{'smiles':s,'source':'baseline'} for s in baseline],1.)
    add(sorted(library,key=lambda r:(-r['cosine'],r['key'])),1.)
    add(sorted(virtual,key=lambda r:(-r['lp'],r['row'])),.25)
    items=list(records.values());z=fp.scores([r['smiles'] for r in items],logits)
    add([items[i] for i in np.argsort(-z,kind='stable') if np.isfinite(z[i])],1.)
    ranked=sorted(scores,key=lambda k:(-scores[k],k))[:25]
    return [records[k]['smiles'] for k in ranked],{'candidates':len(items),'library':len(library),'virtual':len(virtual),'fp_scored':int(np.isfinite(z).sum())}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input',type=Path,default=Path('/kaggle/input'));ap.add_argument('--profile',type=Path,required=True);ap.add_argument('--lock',type=Path);ap.add_argument('--baseline',type=Path);ap.add_argument('--test',type=Path);ap.add_argument('--out',type=Path,default=Path('/kaggle/working'));ap.add_argument('--discovery-smoke',action='store_true');args=ap.parse_args()
    import rdkit
    assert rdkit.__version__=='2026.03.3',rdkit.__version__
    assert args.discovery_smoke or (args.baseline and args.test and args.lock),'Inference requires live baseline/test and frozen source lock'
    profile=json.loads(args.profile.read_text());lock=json.loads(args.lock.read_text()) if args.lock else None
    a=Assets(args.input,profile,lock,args.discovery_smoke);lib=SpectralLibraries(a);vt=VirtualTier(a);fp=FoldSafeFP(a)
    for name in ['export_pid.py','export_tier.py','make_e1.py','lprior.py','lp_feat.py','build_tier.py']:
        a.file('ishankarnick/casmi26-vt-training-code',name)
    if args.discovery_smoke:
        r=lib.mb.filter(pl.col('mzs').list.len()>=4).head(1).collect().row(0,named=True)
        q=dict(molecule_id='FUNCTIONAL_SELF_MATCH_ONLY',precursor_mz=r['precursor_mz'],adduct=r['adduct'],ionization_mode=r['ion_mode'].lower(),ms2_mzs=r['mzs'],ms2_normalized_intensities=r['intensities'],collision_energy_ev=None)
        queries=[(q['molecule_id'],[q],[r['smiles']])]
    else:
        frame=pl.read_parquet(args.test);base=pl.read_csv(args.baseline,schema_overrides={'molecule_id':pl.String})
        query_map={str(g['molecule_id'][0]):g.to_dicts() for g in frame.partition_by('molecule_id',maintain_order=True)}
        assert set(query_map)==set(base['molecule_id'])
        queries=[(r['molecule_id'],query_map[r['molecule_id']],r['smiles'].split(';')) for r in base.to_dicts()]
    results=[];audit=[];started=time.monotonic()
    for mid,spectra,baseline in queries:
        masses=[]
        for s in spectra:
            ad=fp.chem.ADDUCTS.get(s['adduct'])
            if ad:
                n,z,d,sign=ad;masses.append((float(s['precursor_mz'])*z-d)/n)
        virtual=vt.candidates(float(np.median(masses))) if masses else []
        hits=lib.hits(spectra);logits,folds=fp.logits(spectra)
        ranked,details=rank_fusion(baseline,hits,virtual,fp,logits)
        assert ranked and len({metric_key(s) for s in ranked})==len(ranked)
        results.append({'molecule_id':mid,'smiles':';'.join(ranked)});audit.append(dict(molecule_id=mid,folds=folds,**details))
    args.out.mkdir(exist_ok=True,parents=True)
    pl.DataFrame(results).write_csv(args.out/('smoke_predictions.csv' if args.discovery_smoke else 'submission.csv'))
    if not args.discovery_smoke:
        detail=args.out/'molecule_detail.jsonl'
        if detail.exists():
            detail.replace(args.out/'molecule_detail_baseline.jsonl')
        detail.write_text(''.join(json.dumps(dict(r,smiles=r['smiles'].split(';'),keys=[metric_key(s) for s in r['smiles'].split(';')]))+'\n' for r in results))
        previous=args.out/'submission_audit.json'
        if previous.exists():
            previous.replace(args.out/'submission_audit_baseline.json')
        reread=pl.read_csv(args.out/'submission.csv',schema_overrides={'molecule_id':pl.String})
        assert reread.height==len(results) and reread['molecule_id'].n_unique()==len(results)
        previous.write_text(json.dumps({'status':'passed','release_status':'research_only_requires_OOF_and_release_review','molecules':len(results),'submission_sha256':digest(args.out/'submission.csv'),'detail_sha256':digest(detail)},indent=2))
    (args.out/'approved_loaded_inputs.json').write_text(json.dumps(a.loaded,indent=2))
    report={'status':'functional_pass','quality_status':'not_evaluated','self_match_fixture':args.discovery_smoke,'rows':audit,'seconds':time.monotonic()-started,'profile_sha256':digest(args.profile)}
    (args.out/'approved_integration_audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))


if __name__=='__main__':
    main()
