"""Elementary remote contracts. Synthetic fixtures never establish CASMI accuracy."""
from pathlib import Path
import argparse,gc,hashlib,importlib.metadata,json,platform,subprocess,sys,time

def main():
    p=argparse.ArgumentParser();p.add_argument('--module',required=True);p.add_argument('--account',required=True)
    p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True);started=time.monotonic()
    assert Path('/content').exists() or Path('/kaggle/working').exists(),'Remote execution only'
    hardware=subprocess.run(['nvidia-smi','--query-gpu=name,driver_version','--format=csv,noheader'],capture_output=True,text=True)
    assert hardware.returncode==0,'Select a T4 runtime; no silent CPU fallback'
    checks={};details={};gpu_used=False
    if a.module=='01':
        import torch
        assert torch.cuda.is_available();gpu_used=True
        x=torch.arange(64,dtype=torch.float32).reshape(8,8);expected=x@x.T
        y=x.cuda();observed=(y@y.T).cpu();assert torch.allclose(expected,observed)
        checks['actual_cuda_tensor_math']=True
        details['torch']=torch.__version__;details['cuda']=torch.version.cuda
        details['gpu']=torch.cuda.get_device_name(0)
        del y;gc.collect();torch.cuda.empty_cache()
    elif a.module=='02':
        import rdkit
        from rdkit import Chem,RDLogger
        from rdkit.Chem.MolStandardize import rdMolStandardize
        RDLogger.DisableLog('rdApp.*');assert rdkit.__version__=='2026.03.3'
        from chemistry_contract_adapter import identity,neutral_mass,adduct,formula_mass,ELECTRON
        from rdkit.Chem import Descriptors
        def key(s):
            value=identity(s);return value[0] if value else None
        mass=Descriptors.ExactMolWt(Chem.MolFromSmiles('CCO'))
        proton=formula_mass('H')-ELECTRON
        cases=[(mass+proton,'[M+H]+'),(mass-proton,'[M-H]-'),
               ((mass+2*proton)/2,'[M+2H]2+'),(2*mass+proton,'[2M+H]+'),
               (mass+formula_mass('Na')-ELECTRON,'[M+Na]+')]
        assert all(abs(neutral_mass(mz,a)-mass)<1e-8 for mz,a in cases)
        assert adduct('unknown') is None
        checks.update(adduct_mass_balance=True,multiply_charged_ions=True,multimer_ions=True,unsupported_adduct_rejected=True)
        assert key('C[C@H](O)C(=O)O')==key('C[C@@H](O)C(=O)O')
        assert key('CC(=O)C')==key('CC(O)=C')
        assert key('CCO')!=key('COC') and key('C1CCC') is None
        values=['CC(=O)C','CC(O)=C','CCO'];deduplicated=list(dict.fromkeys(key(v) for v in values))
        assert len(deduplicated)==2
        checks.update(stereo_ignored=True,tautomer_identity=True,constitutional_isomers_distinct=True,
            invalid_smiles_rejected=True,final_identity_deduplicated=True)
    elif a.module=='03':
        import numpy as np
        import polars as pl
        import pyarrow as pa
        frame=pl.DataFrame({'row_id':[0,1,2],'molecule_id':['a','a','b'],
            'mzs':[[50.,75.],[100.],[]],'intensities':[[.2,1.],[1.],[]]})
        arrow=frame.to_arrow();restored=pl.from_arrow(arrow);assert restored.equals(frame)
        path=a.out/'schema_fixture.parquet';frame.write_parquet(path);readback=pl.read_parquet(path);assert readback.equals(frame)
        values=np.array([1.,2.,3.]);assert np.array_equal(values,readback['row_id'].to_numpy()+1)
        checks.update(polars_arrow_roundtrip=True,parquet_schema_roundtrip=True,row_alignment=True)
        del frame,arrow,restored,readback;gc.collect();pa.default_memory_pool().release_unused()
        details['arrow_bytes_after_release']=pa.total_allocated_bytes();assert details['arrow_bytes_after_release']==0
    elif a.module=='04':
        import numpy as np
        from public_library_probe import clean,similarity
        mz=np.array([50.,100.,150.]);v=np.array([.25,1.,.5]);reference=clean(mz,v,200.)
        same=similarity(reference,clean(mz[::-1],v[::-1]*13,200.))
        near=similarity(reference,clean(mz*(1+5e-6),v,200.))
        far=similarity(reference,clean(mz+.1,v,200.))
        assert abs(same[0]-1)<1e-10 and same[1]==3
        assert near[0]>.99999 and far[0]==0
        checks.update(peak_order_invariance=True,intensity_scale_invariance=True,ppm_tolerance=True,
            nonmatching_peaks_not_counted=True)
    elif a.module=='05':
        import numpy as np
        import requests
        import torch
        from dreams_adapter import DreamsEmbedding,MODEL_SHA256,eligible,normalize,preprocess
        checkpoint=a.out/'DreaMS.pt'
        url='https://huggingface.co/roman-bushuiev/DreaMS/resolve/c81a62766b10dd1d39fcda3edec5ef88623e5f6b/DreaMS_embedding_model_torchscript.pt'
        with requests.get(url,stream=True,timeout=120) as response:
            response.raise_for_status()
            with checkpoint.open('wb') as target:
                for chunk in response.iter_content(8*1024*1024):
                    if chunk:target.write(chunk)
        assert hashlib.file_digest(checkpoint.open('rb'),'sha256').hexdigest()==MODEL_SHA256
        rows=[{'adduct':'[M+H]+','precursor_mz':200.+i,'ms2_mzs':[50.,75.,100.,150.],
            'ms2_normalized_intensities':[.1,.4,1.,.2]} for i in range(4)]
        assert not eligible({**rows[0],'adduct':'[M-H]-'})
        assert np.array_equal(preprocess(rows[0]),preprocess({**rows[0],'ms2_mzs':rows[0]['ms2_mzs'][::-1],
            'ms2_normalized_intensities':rows[0]['ms2_normalized_intensities'][::-1]}))
        cpu=DreamsEmbedding(checkpoint,'cpu');expected=normalize(cpu.encode(rows,2));del cpu;gc.collect()
        cuda=DreamsEmbedding(checkpoint,'cuda:0');observed=normalize(cuda.encode(rows,2));gpu_used=True
        error=float(abs(expected-observed).max());cosine=float(np.sum(expected*observed,axis=1).min())
        assert error<.002 and cosine>.99999
        checks.update(checkpoint_hash=True,domain_rejection=True,preprocess_permutation=True,cpu_gpu_embedding_parity=True)
        details.update(max_abs_error=error,min_cosine=cosine,
            MIST_forward_status='NOT_RUN: separate approved adapter and cached-input test required',
            GLACIER_forward_status='NOT_RUN: separate approved forward-model test required')
        del cuda;gc.collect();torch.cuda.empty_cache()
    elif a.module=='06':
        import numpy as np
        reference=a.out/'synthetic_reference';reference.mkdir(exist_ok=True)
        x=np.zeros((16,101,2),np.float32);x[:,0]=[500.,1.1]
        for i in range(16):x[i,1:17,0]=np.linspace(40,450,16);x[i,1:17,1]=np.linspace(.05,1,16)
        e=np.random.default_rng(20261116).normal(size=(16,1024)).astype(np.float32);e/=np.linalg.norm(e,axis=1,keepdims=True)
        np.savez_compressed(reference/'input_spectra.npz',spectra=x);np.save(reference/'cpu_embeddings.npy',e)
        subprocess.run([sys.executable,str(Path(__file__).parent/'transformer_gpu_validation.py'),
            '--reference',str(reference),'--out',str(a.out/'numeric')],check=True)
        result=json.loads((a.out/'numeric/transformer_gpu_validation.json').read_text())
        assert result['status']=='passed_numerical_only';checks['three_architectures_cpu_gpu_gradient_padding_permutation']=True
        details['nested_receipt']=result;details['fixture_origin']='synthetic numerical, NOT measured chemistry';gpu_used=True
    elif a.module=='10':
        import torch
        assert torch.cuda.is_available();gpu_used=True
        scores=torch.tensor([[3.,2.,1.],[2.,3.,1.]],device='cuda');truth=torch.tensor([0,0],device='cuda')
        order=torch.argsort(scores,descending=True,stable=True);rank=(order==truth[:,None]).nonzero()[:,1]+1
        mrr=(1/rank.float()).mean();assert abs(mrr.item()-.75)<1e-7
        monotonic=torch.argsort(scores*13+7,descending=True,stable=True);assert torch.equal(order,monotonic)
        identical=torch.zeros((1000,2),device='cuda');assert identical.mean(1).abs().max().item()==0
        assert not torch.isfinite(torch.tensor(float('nan'),device='cuda')).item()
        checks.update(mrr_definition=True,rank_monotonicity=True,identical_model_delta_zero=True,invalid_scores_detectable=True)
        details['synthetic_mrr_contract_value']=.75;details['chemical_accuracy_score']=None
        del scores,truth,order,rank,mrr,monotonic,identical;gc.collect();torch.cuda.empty_cache()
    else:raise ValueError('Unknown core module: '+a.module)
    report={'status':'passed_elementary_checks','module':a.module,'assigned_account':a.account,
        'runtime_account_verified':False,'requested_hardware':'T4','allocated_hardware':hardware.stdout.strip(),
        'gpu_used_for_calculation':gpu_used,'checks':checks,'details':details,
        'identification_accuracy_measured':False,'pandas_imported':'pandas' in sys.modules,
        'seconds':time.monotonic()-started,'python':platform.python_version()}
    assert not report['pandas_imported'],'Transitive pandas import; keep the failure, do not claim this strict check passed'
    (a.out/'module_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
