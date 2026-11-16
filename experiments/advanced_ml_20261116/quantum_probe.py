"""Remote xTB descriptor feasibility, invariance and cost probe; not an MS model."""
from pathlib import Path
import argparse,gc,importlib.metadata,importlib.util,json,os,sys,time
assert importlib.util.find_spec('pandas') is None
import numpy as np
import polars as pl
from rdkit import Chem
from rdkit.Chem import AllChem
from xtb.interface import Calculator,Param

BOHR_PER_ANGSTROM=1.8897261254578281
EV_PER_HARTREE=27.211386245988
CASES=[('ethanol','CCO'),('pyridine','c1ccncc1'),('caffeine','Cn1c(=O)c2c(ncn2C)n(C)c1=O'),
       ('quercetin','O=c1c(O)c(-c2ccc(O)c(O)c2)oc2cc(O)cc(O)c12')]
def calculate(numbers,positions,charge=0):
    started=time.monotonic()
    calc=Calculator(Param.GFN2xTB,numbers,positions,charge=float(charge),uhf=abs(charge))
    calc.set_verbosity(0);calc.set_max_iterations(250)
    result=calc.singlepoint()
    value={'energy_hartree':float(result.get_energy()),'charges':result.get_charges(),
        'dipole_au':result.get_dipole(),'wbo':result.get_bond_orders(),'seconds':time.monotonic()-started}
    assert all(np.isfinite(value[k]).all() for k in ['charges','dipole_au','wbo'])
    assert abs(float(np.sum(value['charges']))-charge)<1e-4
    assert np.allclose(value['wbo'],value['wbo'].T,atol=1e-6)
    del result,calc;gc.collect();return value
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True)
    assert Path('/kaggle/working').exists() or Path('/content').exists(),'Remote only'
    started=time.monotonic();rows=[];failures=[]
    for name,smiles in CASES:
        try:
            mol=Chem.AddHs(Chem.MolFromSmiles(smiles));params=AllChem.ETKDGv3();params.randomSeed=20261116
            assert AllChem.EmbedMolecule(mol,params)==0
            AllChem.UFFOptimizeMolecule(mol,maxIters=300)
            numbers=np.array([x.GetAtomicNum() for x in mol.GetAtoms()],dtype=np.int32)
            positions=np.asarray(mol.GetConformer().GetPositions())*BOHR_PER_ANGSTROM
            neutral=calculate(numbers,positions);positive=calculate(numbers,positions,1);negative=calculate(numbers,positions,-1)
            rotation=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
            transformed=calculate(numbers,positions@rotation+np.array([.3,-.4,.7]))
            error=abs(neutral['energy_hartree']-transformed['energy_hartree'])
            assert error<1e-5,'Rigid transformation changed electronic energy'
            rows.append({'name':name,'smiles':smiles,'atoms_including_h':len(numbers),
                'energy_hartree':neutral['energy_hartree'],'dipole_norm_au':float(np.linalg.norm(neutral['dipole_au'])),
                'min_atomic_charge':float(neutral['charges'].min()),'max_atomic_charge':float(neutral['charges'].max()),
                'vertical_delta_gfn2_ip_ev':(positive['energy_hartree']-neutral['energy_hartree'])*EV_PER_HARTREE,
                'vertical_delta_gfn2_ea_ev':(neutral['energy_hartree']-negative['energy_hartree'])*EV_PER_HARTREE,
                'charge_conservation_passed':True,'wbo_symmetry_passed':True,
                'rigid_transform_energy_abs_error_hartree':error,
                'three_charge_states_seconds':sum(x['seconds'] for x in [neutral,positive,negative])})
            print(name,'completed',flush=True)
        except Exception as e:failures.append({'name':name,'error_type':type(e).__name__,'error':str(e)[:1000]})
    if rows:pl.DataFrame(rows).write_csv(a.out/'quantum_descriptor_samples.csv')
    report={'status':'passed_feasibility_only' if len(rows)==len(CASES) else 'partial_or_failed',
        'cases':rows,'failures':failures,'xtb_python_version':importlib.metadata.version('xtb'),
        'method':'GFN2-xTB single points at deterministic RDKit ETKDG/UFF geometries; gas phase',
        'units':'Coordinates converted Angstrom to bohr; API energies Hartree, dipoles atomic units',
        'ip_ea_limit':'These are raw GFN2 charge-state energy differences, NOT the calibrated GFN1-IPEA method and NOT protonation free energies.',
        'esi_limit':'ESI protonated/deprotonated microstates, solvents, collision energy and fragmentation dynamics are not modelled here.',
        'spectral_accuracy_measured':False,'mrr_improvement_measured':False,'training_performed':False,
        'full_catalogue_timing_limit':'Four molecules cannot establish runtime or accuracy for all large natural products.',
        'pandas_imported':'pandas' in sys.modules,'seconds':time.monotonic()-started}
    if rows:
        cost=float(np.mean([r['three_charge_states_seconds'] for r in rows]))
        report['illustrative_serial_seconds_27035_candidates']=27035*cost
    assert not report['pandas_imported']
    (a.out/'quantum_probe_report.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':main()
