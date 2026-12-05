"""Native-array FIORA adapter; numerical decoder is the pinned MIT upstream method.

No publisher pandas CLI or SimulationFramework module is imported. Only its
unchanged, dataframe-free simulate_spectrum method is extracted into a class.
"""
from pathlib import Path
import ast,hashlib,json
import numpy as np
import torch
from torch_geometric.data import Batch
from fiora.GNN.AtomFeatureEncoder import AtomFeatureEncoder
from fiora.GNN.BondFeatureEncoder import BondFeatureEncoder
from fiora.GNN.CovariateFeatureEncoder import CovariateFeatureEncoder
from fiora.GNN.FioraModel import FioraModel
from fiora.MOL.Metabolite import Metabolite
from fiora.MOL.constants import DEFAULT_MODE_MAP


class NativeFiora:
    def __init__(self,source,artifacts,device='cuda:0'):
        self.device=device;prefix=artifacts/'fiora_OS_v1.0.0.pt'
        self.model=FioraModel.load_from_state_dict(str(prefix)).eval().to(device)
        assert self.model.model_params['training_library']=='MSnLib v7'
        self.params=self.model.model_params
        self.node=AtomFeatureEncoder(feature_list=['symbol','num_hydrogen','ring_type'])
        self.bond=BondFeatureEncoder(feature_list=['bond_type','ring_type'])
        sets=self.params.get('setup_features_categorical_set')
        self.setup=CovariateFeatureEncoder(feature_list=['collision_energy','molecular_weight','precursor_mode','instrument','element_composition'],sets_overwrite=sets)
        self.rt=CovariateFeatureEncoder(feature_list=['molecular_weight','precursor_mode','instrument'],sets_overwrite=sets)
        self.setup.normalize_features['collision_energy']['max']=100.
        self.setup.normalize_features['molecular_weight']['max']=1000.
        self.rt.normalize_features['molecular_weight']['max']=1000.
        original=(source/'fiora/MS/SimulationFramework.py').read_text();tree=ast.parse(original)
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='SimulationFramework')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='simulate_spectrum')
        self.decoder_source_sha256=hashlib.sha256(ast.get_source_segment(original,method).encode()).hexdigest()
        module=ast.parse('from __future__ import annotations\nclass NativeDecoder:\n    mode_map=None\n')
        module.body[1].body.append(method);ast.fix_missing_locations(module)
        namespace={'DEFAULT_MODE_MAP':DEFAULT_MODE_MAP};exec(compile(module,'<pinned-native-FIORA-decoder>','exec'),namespace)
        self.decoder=namespace['NativeDecoder']()

    def molecule(self,smiles,name):
        mol=Metabolite(smiles);mol.create_molecular_structure_graph();mol.compute_graph_attributes(self.node,self.bond);mol.fragment_MOL(depth=1)
        return mol

    def predict(self,mol,name,adduct,energy,centroid=True):
        assert adduct in self.params['setup_features_categorical_set']['precursor_mode']
        mol.add_metadata({'name':name,'collision_energy':float(energy),'instrument':'HCD','precursor_mode':adduct},self.setup,self.rt)
        data=Batch.from_data_list([mol.as_geometric_data(with_labels=False).to(self.device)])
        with torch.inference_mode():result=self.model(data,with_RT=False,with_CCS=False)
        probabilities=result['fragment_probs'];assert torch.isfinite(probabilities).all()
        setattr(mol,'native_prediction',probabilities)
        peaks=self.decoder.simulate_spectrum(mol,'native_prediction',precursor_mode=adduct,min_intensity=.001)
        mz=np.asarray(peaks['mz'],np.float64);v=np.asarray(peaks['intensity'],np.float64)
        ok=np.isfinite(mz)&np.isfinite(v)&(mz>0)&(v>0);mz=mz[ok];v=v[ok]
        assert len(mz)>0 and len(mz)==len(v)
        # Publisher fixture stores separate fragment-level entries, including
        # duplicate masses. Preserve that representation for its parity test.
        if centroid:
            rounded=np.round(mz,8);mass,inv=np.unique(rounded,return_inverse=True);inten=np.bincount(inv,weights=v)
        else:mass,inten=mz,v
        inten/=max(inten.max(),1e-15)
        del data,result,probabilities;delattr(mol,'native_prediction')
        return mass,inten


def cosine(mz1,v1,mz2,v2):
    m1=np.asarray(mz1);m2=np.asarray(mz2);a=np.sqrt(np.asarray(v1));b=np.sqrt(np.asarray(v2))
    o1=np.argsort(m1);o2=np.argsort(m2);m1=m1[o1];m2=m2[o2];a=a[o1]/max(np.linalg.norm(a),1e-12);b=b[o2]/max(np.linalg.norm(b),1e-12)
    i=j=0;s=0.
    while i<len(m1) and j<len(m2):
        tol=max(.005,20e-6*m1[i]);diff=m1[i]-m2[j]
        if abs(diff)<=tol:s+=a[i]*b[j];i+=1;j+=1
        elif diff<0:i+=1
        else:j+=1
    return float(min(s,1.))


def read_mgf(path):
    result={};meta={};peaks=[]
    for line in path.read_text().splitlines():
        line=line.strip()
        if line=='BEGIN IONS':meta={};peaks=[]
        elif line=='END IONS':
            if peaks:result[meta.get('TITLE','')]=(meta,np.array(peaks,dtype=float))
        elif '=' in line:
            k,v=line.split('=',1);meta[k]=v
        else:
            try:m,v=line.split()[:2];peaks.append((float(m),float(v)))
            except (ValueError,TypeError):pass
    return result
