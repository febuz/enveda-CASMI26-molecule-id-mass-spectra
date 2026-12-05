"""Gassen in de Bruker timsTOF-keten en de moleculen die er logisch uit volgen (Claude, 26-11). RUN ONLY ON COLAB/KAGGLE (RDKit), never on the laptop.
A. Gases/vapours in the instrument chain (drying/nebuliser/TIMS/collision gas, air traces, discharge products, solvent vapours, volatile siloxanes)
   plus the calibrant background; for each: every SMILES notation RDKit can write (all roots x explicit bonds/H, random traversals, explicit-H-atom
   forms for tiny molecules), alternative chemical representations, and the follow-on ions/clusters/adducts with exact m/z.
B. Small neutral molecules (mostly gases) lost in CID, with the functional group that has to be present (SMARTS), worked examples with product m/z,
   and isobaric loss groups. Masses: RDKit CalcExactMolWt (electron mass included for ions). Reference m/z values are checked where known.
Usage (Colab): pip install rdkit && python build_gas_list.py OUTDIR"""
from __future__ import annotations
import csv, json, random, re, sys
from pathlib import Path
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors as D
RDLogger.DisableLog('rdApp.*')
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else 'out'); OUT.mkdir(parents=True, exist_ok=True)
PROTON = 1.007276466812

# ---------------------------------------------------------------- A: species in the instrument chain
# (id, name, group, role, smiles, [(alternative smiles, note)], state at 20 C)
A = [
 ('n2', 'stikstof', 'instrumentgas', 'vernevel-, droog- en TIMS-gas; botsingsgas (CID) in de timsTOF', 'N#N', [], 'gas'),
 ('ar', 'argon', 'instrumentgas', 'spoor (±1%) in stikstof uit een membraangenerator; botsingsgas in sommige andere instrumenten', '[Ar]', [], 'gas'),
 ('o2', 'zuurstof', 'lucht', 'luchtlek, restzuurstof in generatorstikstof', 'O=O', [('[O][O]', 'triplet-diradicaal (grondtoestand)')], 'gas'),
 ('co2', 'koolstofdioxide', 'lucht', 'lucht; opgelost in eluens als (bi)carbonaat', 'O=C=O', [], 'gas'),
 ('h2o', 'water', 'lucht/oplosmiddel', 'eluens en luchtvochtigheid', 'O', [('[OH2]', 'haakjesvorm')], 'vloeibaar (damp)'),
 ('o3', 'ozon', 'ontlading', 'corona-ontlading aan de sproeinaald (vooral negatieve modus)', '[O-][O+]=O', [], 'gas'),
 ('no', 'stikstofmonoxide', 'ontlading', 'corona-ontlading in lucht/stikstof', '[N]=O', [('[N+]#[O-]', 'ladingsgescheiden notatie (niet identiek in RDKit)')], 'gas'),
 ('no2', 'stikstofdioxide', 'ontlading', 'corona-ontlading', '[O]N=O', [('O=[N+][O-]', 'ladingsgescheiden notatie (niet identiek in RDKit)')], 'gas'),
 ('hno3', 'salpeterzuur', 'ontlading', 'NOx + water; bron van nitraat in negatieve modus', 'O[N+](=O)[O-]', [('ON(=O)=O', 'vijfwaardig N; door RDKit geweigerd')], 'vloeibaar (damp)'),
 ('meoh', 'methanol', 'oplosmiddel', 'eluens (organische fase)', 'CO', [], 'vloeibaar (damp)'),
 ('acn', 'acetonitril', 'oplosmiddel', 'eluens (organische fase)', 'CC#N', [], 'vloeibaar (damp)'),
 ('ipa', 'isopropanol', 'oplosmiddel', 'spoel- en schoonmaakmiddel, soms eluens', 'CC(C)O', [], 'vloeibaar (damp)'),
 ('acetone', 'aceton', 'oplosmiddel', 'schoonmaakmiddel', 'CC(C)=O', [], 'vloeibaar (damp)'),
 ('fa', 'mierenzuur', 'modifier', 'eluens-additief (0,1%)', 'OC=O', [], 'vloeibaar (damp)'),
 ('aa', 'azijnzuur', 'modifier', 'eluens-additief', 'CC(=O)O', [], 'vloeibaar (damp)'),
 ('nh3', 'ammoniak', 'modifier', 'uit ammoniumformiaat/-acetaat in het eluens', 'N', [], 'gas'),
 ('tfa', 'trifluorazijnzuur', 'modifier', 'eluens-additief (geeft ionsuppressie)', 'OC(=O)C(F)(F)F', [], 'vloeibaar (damp)'),
 ('dmso', 'dimethylsulfoxide', 'oplosmiddel', 'oplosmiddel van stofbibliotheken (monsters)', 'CS(C)=O', [], 'vloeibaar'),
 ('d3', 'hexamethylcyclotrisiloxaan (D3)', 'siloxaan', 'vluchtig siloxaan uit labolucht, septa en vetten', 'C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O1', [], 'vast (vluchtig)'),
 ('d4', 'octamethylcyclotetrasiloxaan (D4)', 'siloxaan', 'vluchtig siloxaan uit labolucht (persoonlijke verzorging, septa)', 'C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1', [], 'vloeibaar (damp)'),
 ('d5', 'decamethylcyclopentasiloxaan (D5)', 'siloxaan', 'vluchtig siloxaan uit labolucht; klassiek achtergrondion', 'C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1', [], 'vloeibaar (damp)'),
 ('d6', 'dodecamethylcyclohexasiloxaan (D6)', 'siloxaan', 'vluchtig siloxaan uit labolucht; klassiek achtergrondion', 'C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1', [], 'vloeibaar (damp)'),
 ('betaine', 'betaïne (kalibrant)', 'kalibrant', 'ESI-L-tuningmix (m/z- en 1/K0-kalibratie timsTOF)', 'C[N+](C)(C)CC(=O)[O-]', [], 'vast'),
 ('pz1', 'hexamethoxycyclotrifosfazeen (kalibrant)', 'kalibrant', 'ESI-L-tuningmix', 'COP1(OC)=NP(OC)(OC)=NP(OC)(OC)=N1', [], 'vast'),
 ('pz2', 'hexakis(2,2-difluorethoxy)cyclotrifosfazeen (kalibrant)', 'kalibrant', 'ESI-L-tuningmix / lock mass',
  'FC(F)COP1(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1', [], 'vast'),
 ('pz3', 'hexakis(2,2,3,3-tetrafluorpropoxy)cyclotrifosfazeen (kalibrant)', 'kalibrant', 'ESI-L-tuningmix / lock mass',
  'FC(F)C(F)(F)COP1(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=N1', [], 'vast'),
 ('pz4', 'hexakis(2,2,3,3,4,4-hexafluorbutoxy)cyclotrifosfazeen (kalibrant)', 'kalibrant', 'ESI-L-tuningmix',
  'FC(F)C(F)(F)C(F)(F)COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1', [], 'vast'),
 ('naform', 'natriumformiaat (kalibrant)', 'kalibrant', 'clusterkalibrant (Na(HCOONa)n)+', '[Na+].[O-]C=O', [], 'vast'),
]
# follow-on ions per species: (species id, label, smiles of the ion/cluster, polarity, reference m/z or None, note)
FOLLOW = [
 ('n2', 'N2+• (alleen EI/APCI)', '[N+]#N', '+', None, 'in ESI niet waarneembaar: m/z 28 ligt onder het meetbereik'),
 ('o2', 'O2−• superoxide', '[O-][O]', '-', None, 'negatieve modus met ontlading'),
 ('co2', 'HCO3− waterstofcarbonaat', 'OC(=O)[O-]', '-', None, 'CO2 + H2O in het eluens'),
 ('h2o', 'H3O+', '[OH3+]', '+', None, ''), ('h2o', '[(H2O)2+H]+', 'O.[OH3+]', '+', None, 'watercluster'),
 ('h2o', '[(H2O)3+H]+', 'O.O.[OH3+]', '+', None, 'watercluster'), ('h2o', 'OH−', '[OH-]', '-', None, ''),
 ('no', 'NO+ nitrosonium', 'N#[O+]', '+', None, 'ontlading'),
 ('no2', 'NO2− nitriet', '[O-]N=O', '-', None, 'ontlading, negatieve modus'),
 ('hno3', 'NO3− nitraat', '[O-][N+](=O)[O-]', '-', None, 'ontlading, negatieve modus'),
 ('meoh', '[MeOH+H]+', 'C[OH2+]', '+', None, ''), ('meoh', '[2MeOH+H]+', 'CO.C[OH2+]', '+', None, 'cluster'),
 ('meoh', '[MeOH+Na]+', 'CO.[Na+]', '+', None, ''), ('meoh', 'CH3O−', 'C[O-]', '-', None, ''),
 ('acn', '[ACN+H]+', 'CC#[NH+]', '+', None, ''), ('acn', '[2ACN+H]+', 'CC#N.CC#[NH+]', '+', None, 'cluster'),
 ('acn', '[ACN+Na]+', 'CC#N.[Na+]', '+', None, ''),
 ('ipa', '[IPA+H]+', 'CC(C)[OH2+]', '+', None, ''), ('acetone', '[aceton+H]+', 'CC(C)=[OH+]', '+', None, ''),
 ('fa', 'HCOO− formiaat', '[O-]C=O', '-', None, ''), ('aa', 'CH3COO− acetaat', 'CC(=O)[O-]', '-', None, ''),
 ('nh3', 'NH4+', '[NH4+]', '+', None, ''), ('tfa', 'CF3COO− trifluoracetaat', '[O-]C(=O)C(F)(F)F', '-', None, ''),
 ('dmso', '[DMSO+H]+', 'CS(C)=[OH+]', '+', None, ''), ('dmso', '[2DMSO+H]+', 'CS(C)=O.CS(C)=[OH+]', '+', None, 'cluster'),
 ('dmso', '[DMSO+Na]+', 'CS(C)=O.[Na+]', '+', None, ''),
 ('betaine', '[betaïne+H]+', 'C[N+](C)(C)CC(=O)O', '+', 118.0863, 'kalibrantpiek'),
 ('pz1', '[M+H]+', 'COP1(OC)=NP(OC)(OC)=NP(OC)(OC)=N1.[H+]', '+', 322.0481, 'kalibrantpiek'),
 ('pz2', '[M+H]+', 'FC(F)COP1(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1.[H+]', '+', 622.0290, 'kalibrant / lock mass'),
 ('pz3', '[M+H]+', 'FC(F)C(F)(F)COP1(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=N1.[H+]', '+', 922.0098, 'kalibrant / lock mass'),
 ('pz4', '[M+H]+', 'FC(F)C(F)(F)C(F)(F)COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1.[H+]', '+', 1221.9906, 'kalibrantpiek'),
]
for n in range(1, 9):   # sodium formate clusters [Na(HCOONa)n]+
    FOLLOW.append(('naform', f'[Na(HCOONa){n}]+', '.'.join(['[Na+]'] * (n + 1) + ['[O-]C=O'] * n), '+', None, 'natriumformiaatcluster'))
for sid in ('d3', 'd4', 'd5', 'd6'):
    smi = next(a[4] for a in A if a[0] == sid)
    FOLLOW += [(sid, '[M+H]+', smi + '.[H+]', '+', None, 'achtergrondion'), (sid, '[M+NH4]+', smi + '.[NH4+]', '+', None, 'achtergrondion'),
               (sid, '[M+Na]+', smi + '.[Na+]', '+', None, 'achtergrondion')]
REF_SILOX = {('d5', '[M+H]+'): 371.1012, ('d6', '[M+H]+'): 445.1200}
# analyte adducts with gas/solvent molecules: (label, smiles of what is added, extra mass correction, polarity, origin)
ADDUCTS = [
 ('[M+H]+', '[H+]', 0.0, '+', 'proton (zuur eluens)'), ('[M+NH4]+', '[NH4+]', 0.0, '+', 'ammoniumzout'), ('[M+Na]+', '[Na+]', 0.0, '+', 'glas, zouten'),
 ('[M+K]+', '[K+]', 0.0, '+', 'zouten'), ('[M+H+H2O]+', 'O.[H+]', 0.0, '+', 'water'), ('[M+CH3OH+H]+', 'CO.[H+]', 0.0, '+', 'methanol'),
 ('[M+ACN+H]+', 'CC#N.[H+]', 0.0, '+', 'acetonitril'), ('[M+ACN+Na]+', 'CC#N.[Na+]', 0.0, '+', 'acetonitril'),
 ('[M+IPA+H]+', 'CC(C)O.[H+]', 0.0, '+', 'isopropanol'), ('[M+DMSO+H]+', 'CS(C)=O.[H+]', 0.0, '+', 'DMSO'),
 ('[M+O+H]+', '[O].[H+]', 0.0, '+', 'in-source oxidatie (O2/O3)'), ('[M+H-H2O]+', '[H+]', -1, '+', 'in-source waterverlies'),
 ('[M-H]-', None, -PROTON, '-', 'deprotonering'), ('[M+Cl]-', '[Cl-]', 0.0, '-', 'chloride'), ('[M+HCOO]-', '[O-]C=O', 0.0, '-', 'mierenzuur'),
 ('[M+CH3COO]-', 'CC(=O)[O-]', 0.0, '-', 'azijnzuur'), ('[M+TFA-H]-', 'OC(=O)C(F)(F)F', -PROTON, '-', 'TFA'),
 ('[M+NO3]-', '[O-][N+](=O)[O-]', 0.0, '-', 'nitraat (ontlading)'),
]

# ---------------------------------------------------------------- B: neutral losses in CID
# (id, name, smiles, state, [(smarts, group description)], note)
B = [
 ('h2o', 'water', 'O', 'vloeibaar (damp)', [('[CX4][OX2H]', 'alcohol'), ('[CX3](=O)[OX2H1]', 'carbonzuur')], 'meest voorkomende verlies'),
 ('nh3', 'ammoniak', 'N', 'gas', [('[NX3;H2][CX4]', 'primair amine'), ('[CX3](=O)[NX3;H2]', 'primair amide')], ''),
 ('co', 'koolmonoxide', '[C-]#[O+]', 'gas', [('c[OX2H]', 'fenol'), ('[#6][CX3](=O)[#6]', 'keton'), ('[CX3H1](=O)', 'aldehyde'), ('[#6]~[#8]~[#6]=[#8]', 'lacton/ester (ook aromatisch)')], 'isobaar met N2 en C2H4 (nominaal 28)'),
 ('co2', 'koolstofdioxide', 'O=C=O', 'gas', [('[CX3](=O)[OX2H1,OX1-]', 'carbonzuur'), ('[#6]~[#8]~[#6](~[#6])=[#8]', 'lacton/ester (ook aromatisch)')], 'vooral negatieve modus'),
 ('ch4', 'methaan', 'C', 'gas', [('[CH3][#6]', 'methylgroep')], ''),
 ('ch3', 'methylradicaal', '[CH3]', 'radicaal', [('c[OX2][CH3]', 'methoxy-aromaat'), ('[NX3][CH3]', 'N-methyl')], 'radicaalverlies, vaak negatieve modus'),
 ('c2h4', 'etheen', 'C=C', 'gas', [('[OX2][CH2][CH3]', 'ethylester/-ether'), ('[CH2][CH3]', 'ethylgroep')], 'McLafferty / retro-Diels-Alder'),
 ('c2h2', 'ethyn', 'C#C', 'gas', [('c1ccccc1', 'aromatische ring')], 'hoge botsingsenergie'),
 ('hcn', 'waterstofcyanide', 'C#N', 'vluchtig (kookpunt 26 °C)', [('[n]', 'N-heteroaromaat'), ('[CX2]#N', 'nitril')], ''),
 ('n2', 'stikstof', 'N#N', 'gas', [('N=[N+]=[N-]', 'azide'), ('[#6]=[N+]=[N-]', 'diazo')], 'isobaar met CO en C2H4'),
 ('no', 'stikstofmonoxide', '[N]=O', 'gas', [('[N+](=O)[O-]', 'nitro')], 'radicaalverlies'),
 ('no2', 'stikstofdioxide', '[O]N=O', 'gas', [('c[N+](=O)[O-]', 'nitro-aromaat')], 'radicaalverlies'),
 ('ch2o', 'formaldehyde', 'C=O', 'gas', [('[OX2][CH3]', 'methoxy'), ('[CH2][OX2H]', 'hydroxymethyl')], 'isobaar met NO (nominaal 30)'),
 ('ch3oh', 'methanol', 'CO', 'vloeibaar (damp)', [('[CX3](=O)O[CH3]', 'methylester'), ('[OX2][CH3]', 'methoxy')], ''),
 ('hcooh', 'mierenzuur', 'OC=O', 'vloeibaar (damp)', [('[CX3](=O)[OX2H1]', 'carbonzuur')], 'formeel H2O + CO; aminozuren -> immoniumion'),
 ('ketene', 'keteen', 'C=C=O', 'gas', [('[CH3]C(=O)[O,N]', 'acetylgroep (ester/amide)')], 'isobaar met C3H6 (nominaal 42)'),
 ('c3h6', 'propeen', 'C=CC', 'gas', [('[CH]([CH3])[CH3]', 'isopropyl'), ('[CH2][CH2][CH3]', 'propyl')], ''),
 ('c4h8', 'isobuteen', 'C=C(C)C', 'gas', [('C([CH3])([CH3])[CH3]', 'tert-butyl'), ('[CH2]C=C([CH3])[CH3]', 'prenyl')], 'prenylverlies (deel)'),
 ('c5h8', 'isopreen', 'C=CC(C)=C', 'vluchtig (kookpunt 34 °C)', [('[CH2]C=C([CH3])[CH3]', 'prenyl')], ''),
 ('h2s', 'waterstofsulfide', 'S', 'gas', [('[SX2H]', 'thiol')], ''),
 ('ch3sh', 'methaanthiol', 'CS', 'gas', [('[SX2][CH3]', 'methylthioether')], ''),
 ('so2', 'zwaveldioxide', 'O=S=O', 'gas', [('[SX4](=O)(=O)', 'sulfon/sulfonamide')], ''),
 ('so3', 'zwaveltrioxide', 'O=S(=O)=O', 'vluchtig', [('O[SX4](=O)(=O)[OX2H1,OX1-]', 'sulfaatester')], 'isobaar met HPO3 en HBr (nominaal 80)'),
 ('hpo3', 'metafosforzuur', 'O=P(=O)O', 'vast', [('P(=O)([OX2])([OX2])', 'fosfaatester')], ''),
 ('h3po4', 'fosforzuur', 'OP(=O)(O)O', 'vast', [('P(=O)([OX2])([OX2])', 'fosfaatester')], ''),
 ('hcl', 'waterstofchloride', 'Cl', 'gas', [('[#6]Cl', 'organochloor')], ''),
 ('hbr', 'waterstofbromide', 'Br', 'gas', [('[#6]Br', 'organobroom')], ''),
 ('hf', 'waterstoffluoride', 'F', 'gas (kookpunt 20 °C)', [('[#6]F', 'organofluor')], ''),
 ('h2', 'waterstof', '[H][H]', 'gas', [('[CX4H][CX4H]', 'verzadigde C-C (aromatisering)')], ''),
 ('nme3', 'trimethylamine', 'CN(C)C', 'gas', [('[NX4+]([CH3])([CH3])[CH3]', 'quaternair trimethylammonium')], 'choline/carnitine'),
 ('nh2me', 'methylamine', 'CN', 'gas', [('[NX3;H1]([CH3])', 'N-methylamine')], ''),
 ('nhme2', 'dimethylamine', 'CNC', 'gas', [('[NX3]([CH3])[CH3]', 'N,N-dimethylamine')], ''),
]
# worked examples: (loss ids, analyte, analyte smiles, ion mode, product neutral-equivalent smiles or ion smiles or None, product is ion?, reference product m/z)
EX = [
 (['h2o'], 'citroenzuur', 'OC(=O)CC(O)(CC(=O)O)C(=O)O', '-', 'OC(=O)CC(=CC(=O)O)C(=O)O', False, 173.0092),
 (['co2'], 'ferulazuur', 'COc1cc(/C=C/C(=O)O)ccc1O', '-', 'C=Cc1ccc(O)c(OC)c1', False, 149.0608),
 (['ch3'], 'ferulazuur', 'COc1cc(/C=C/C(=O)O)ccc1O', '-', None, False, 178.0272),
 (['nh3'], 'L-fenylalanine', 'N[C@@H](Cc1ccccc1)C(=O)O', '+', 'OC(=O)/C=C/c1ccccc1', False, 149.0597),
 (['hcooh'], 'L-fenylalanine', 'N[C@@H](Cc1ccccc1)C(=O)O', '+', '[NH2+]=CCc1ccccc1', True, 120.0808),
 (['co'], 'cumarine', 'O=c1ccc2ccccc2o1', '+', 'c1ccc2occc2c1', False, 119.0491),
 (['hcn'], 'indool', 'c1ccc2[nH]ccc2c1', '+', None, False, 91.0542),
 (['ch3oh'], 'methylbenzoaat', 'COC(=O)c1ccccc1', '+', 'O=[C+]c1ccccc1', True, 105.0335),
 (['c2h4'], 'ethylbenzoaat', 'CCOC(=O)c1ccccc1', '+', 'OC(=O)c1ccccc1', False, 123.0441),
 (['ketene'], 'paracetamol', 'CC(=O)Nc1ccc(O)cc1', '+', 'Nc1ccc(O)cc1', False, 110.0600),
 (['so3'], 'fenylsulfaat', 'O=S(=O)(O)Oc1ccccc1', '-', 'Oc1ccccc1', False, 93.0346),
 (['no'], '4-nitrofenol', 'O=[N+]([O-])c1ccc(O)cc1', '-', None, False, 108.0217),
 (['no2'], '4-nitrofenol', 'O=[N+]([O-])c1ccc(O)cc1', '-', None, False, 92.0268),
 (['nme3'], 'L-carnitine', 'C[N+](C)(C)C[C@@H](O)CC(=O)[O-]', '+', None, False, 103.0390),
]
DIAG = [('H2PO4− (fosfaat)', 'OP(=O)(O)[O-]', 96.9696), ('PO3− (fosfaat)', '[O-]P(=O)=O', 78.9591), ('HSO4− (sulfaat)', 'OS(=O)(=O)[O-]', 96.9601)]

TOK = re.compile(r'(\[[^\]]+\]|Br|Cl|[BCNOPSFI]|[bcnops])')


def mol(s):
    m = Chem.MolFromSmiles(s)
    if m is None:
        raise ValueError('ongeldige SMILES: ' + s)
    return m


def mz(m):
    z = Chem.GetFormalCharge(m)
    return D.CalcExactMolWt(m) / (abs(z) if z else 1)


def canon(s):
    m = Chem.MolFromSmiles(s)
    return None if m is None else Chem.MolToSmiles(m)


def variants(smi, n_random=600, seed=20261126):
    m = mol(smi); can = Chem.MolToSmiles(m); out = {}; plain = set()
    for r in range(m.GetNumAtoms()):
        for b in (False, True):
            for h in (False, True):
                s = Chem.MolToSmiles(m, rootedAtAtom=r, canonical=False, allBondsExplicit=b, allHsExplicit=h); out.setdefault(s, 'traversal')
                if not b and not h:
                    plain.add(s)
    rng = random.Random(seed)
    for _ in range(n_random if m.GetNumAtoms() <= 12 else 150):
        b, h = rng.random() < .5, rng.random() < .5
        s = Chem.MolToSmiles(m, doRandom=True, canonical=False, allBondsExplicit=b, allHsExplicit=h); out.setdefault(s, 'traversal')
        if not b and not h:
            plain.add(s)
    if m.GetNumHeavyAtoms() <= 3:   # explicit hydrogen atoms as graph nodes
        mh = Chem.AddHs(m)
        for r in range(mh.GetNumAtoms()):
            out.setdefault(Chem.MolToSmiles(mh, rootedAtAtom=r, canonical=False), 'expliciete H-atomen')
        for _ in range(200):
            out.setdefault(Chem.MolToSmiles(mh, doRandom=True, canonical=False), 'expliciete H-atomen')
    good = {v: k for v, k in out.items() if canon(v) == can}
    bad = sorted(v for v in out if canon(v) != can)
    # theoretical count when every organic-subset atom may independently be written in brackets and every single bond with '-'
    nsingle = sum(1 for bd in m.GetBonds() if bd.GetBondType() == Chem.BondType.SINGLE and not bd.GetIsAromatic())
    mixed = sum(2 ** sum(1 for t in TOK.findall(v) if not t.startswith('[')) * 2 ** nsingle for v in plain if v in good)
    return can, sorted(good, key=lambda v: (good[v] != 'traversal', len(v), v)), good, bad, mixed


report = {'species': [], 'follow_on': [], 'adducts': [], 'losses': [], 'examples': [], 'diagnostic_ions': [], 'isobaric': [], 'checks': []}
var_rows = []
for sid, name, grp, role, smi, alts, state in A:
    m = mol(smi); can, vs, kinds, bad, mixed = variants(smi)
    altrep = []
    for s, note in alts:
        mm = Chem.MolFromSmiles(s)
        altrep.append({'smiles': s, 'note': note, 'rdkit_accepts': mm is not None, 'same_as_canonical': (mm is not None and Chem.MolToSmiles(mm) == can)})
    report['species'].append({'id': sid, 'name': name, 'group': grp, 'role': role, 'state_20C': state, 'smiles_input': smi, 'canonical_smiles': can,
                              'formula': D.CalcMolFormula(m), 'monoisotopic': round(D.CalcExactMolWt(m), 6), 'charge': Chem.GetFormalCharge(m),
                              'inchikey': Chem.MolToInchiKey(m), 'n_variants_listed': len(vs), 'n_variants_mixed_theoretical': mixed,
                              'variants': vs[:500], 'variant_kinds': {v: kinds[v] for v in vs[:500]}, 'rejected_by_roundtrip': bad[:20], 'alternatives': altrep})
    var_rows += [(sid, v, kinds[v]) for v in vs] + [(sid, a['smiles'], 'alternatief: ' + a['note'] + ('' if a['rdkit_accepts'] else ' [RDKit weigert]')) for a in altrep]
for sid, label, smi, pol, ref, note in FOLLOW:
    m = mol(smi); v = mz(m); ok = None if ref is None else abs(v - ref) < 0.0015
    report['follow_on'].append({'species': sid, 'label': label, 'smiles': smi, 'canonical_smiles': Chem.MolToSmiles(m), 'formula': D.CalcMolFormula(m),
                                'polarity': pol, 'mz': round(v, 5), 'reference_mz': ref, 'reference_ok': ok, 'note': note})
    if (sid, label) in REF_SILOX:
        report['checks'].append({'what': f'{sid} {label}', 'computed': round(v, 4), 'reference': REF_SILOX[(sid, label)], 'ok': abs(v - REF_SILOX[(sid, label)]) < 0.0015})
    if ref is not None:
        report['checks'].append({'what': f'{sid} {label}', 'computed': round(v, 4), 'reference': ref, 'ok': ok})
for label, smi, corr, pol, origin in ADDUCTS:
    if smi is None:
        delta = corr
    else:
        mm = mol(smi); delta = D.CalcExactMolWt(mm) + (corr if corr != -1 else 0)
        if corr == -1:   # [M+H-H2O]+
            delta = PROTON - D.CalcExactMolWt(mol('O'))
    report['adducts'].append({'label': label, 'added_smiles': smi, 'delta_mass': round(delta, 6), 'polarity': pol, 'origin': origin,
                              'rule': ('m/z = M ' + ('+ ' if delta >= 0 else '- ') + f'{abs(delta):.6f}')})
for lid, name, smi, state, groups, note in B:
    m = mol(smi); can, vs, kinds, bad, mixed = variants(smi)
    for s, _ in groups:
        assert Chem.MolFromSmarts(s) is not None, s
    report['losses'].append({'id': lid, 'name': name, 'smiles_input': smi, 'canonical_smiles': can, 'formula': D.CalcMolFormula(m),
                             'loss_mass': round(D.CalcExactMolWt(m), 6), 'state_20C': state, 'groups': [{'smarts': s, 'group': g} for s, g in groups],
                             'note': note, 'n_variants_listed': len(vs), 'n_variants_mixed_theoretical': mixed, 'variants': vs[:500]})
    var_rows += [('loss:' + lid, v, kinds[v]) for v in vs]
LOSS = {l['id']: l for l in report['losses']}
for ids, name, smi, pol, prod, prod_is_ion, ref in EX:
    m = mol(smi); M = D.CalcExactMolWt(m); prec = M + PROTON if pol == '+' else M - PROTON
    loss = sum(LOSS[i]['loss_mass'] for i in ids); prod_mz = prec - loss
    groups_hit = [g['group'] for i in ids for g in LOSS[i]['groups'] if m.HasSubstructMatch(Chem.MolFromSmarts(g['smarts']))]
    row = {'losses': ids, 'analyte': name, 'analyte_smiles': smi, 'ion': '[M+H]+' if pol == '+' else '[M-H]-', 'precursor_mz': round(prec, 5),
           'product_mz': round(prod_mz, 5), 'reference_product_mz': ref, 'reference_ok': abs(prod_mz - ref) < 0.0015, 'groups_present': groups_hit,
           'product_smiles': prod, 'product_consistent': None}
    if prod:
        pm = mol(prod); pv = mz(pm) if prod_is_ion else D.CalcExactMolWt(pm) + (PROTON if pol == '+' else -PROTON)
        row['product_consistent'] = abs(pv - prod_mz) < 0.0005; row['product_formula'] = D.CalcMolFormula(pm)
    report['examples'].append(row); report['checks'].append({'what': f'voorbeeld {name} -{"+".join(ids)}', 'computed': round(prod_mz, 4), 'reference': ref, 'ok': row['reference_ok']})
for label, smi, ref in DIAG:
    v = mz(mol(smi)); report['diagnostic_ions'].append({'label': label, 'smiles': smi, 'mz': round(v, 5), 'reference_mz': ref, 'reference_ok': abs(v - ref) < 0.0015})
    report['checks'].append({'what': label, 'computed': round(v, 4), 'reference': ref, 'ok': abs(v - ref) < 0.0015})
# isobaric loss groups (same nominal mass)
by_nom = {}
for l in report['losses']:
    by_nom.setdefault(round(l['loss_mass']), []).append(l)
for nom, ls in sorted(by_nom.items()):
    if len(ls) > 1:
        ls = sorted(ls, key=lambda x: x['loss_mass'])
        report['isobaric'].append({'nominal': nom, 'members': [{'id': x['id'], 'formula': x['formula'], 'mass': x['loss_mass']} for x in ls],
                                   'min_gap_mDa': round(min(b['loss_mass'] - a['loss_mass'] for a, b in zip(ls, ls[1:])) * 1000, 2),
                                   'min_gap_ppm_at_mz300': round(min(b['loss_mass'] - a['loss_mass'] for a, b in zip(ls, ls[1:])) / 300 * 1e6, 1)})

(OUT/'gases.json').write_text(json.dumps(report, indent=1, ensure_ascii=False))
with (OUT/'smiles_variants.csv').open('w', newline='') as f:
    w = csv.writer(f); w.writerow(['species', 'smiles', 'kind']); w.writerows(var_rows)
with (OUT/'follow_on_ions.csv').open('w', newline='') as f:
    w = csv.writer(f); w.writerow(['species', 'label', 'smiles', 'formula', 'polarity', 'mz', 'reference_mz', 'note'])
    w.writerows([[r['species'], r['label'], r['smiles'], r['formula'], r['polarity'], r['mz'], r['reference_mz'], r['note']] for r in report['follow_on']])
with (OUT/'neutral_losses.csv').open('w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'name', 'smiles', 'formula', 'loss_mass', 'state_20C', 'groups_smarts', 'note'])
    w.writerows([[l['id'], l['name'], l['canonical_smiles'], l['formula'], l['loss_mass'], l['state_20C'], ' | '.join(g['smarts'] + ' (' + g['group'] + ')' for g in l['groups']), l['note']] for l in report['losses']])
with (OUT/'analyte_adducts.csv').open('w', newline='') as f:
    w = csv.writer(f); w.writerow(['label', 'added_smiles', 'delta_mass', 'polarity', 'origin'])
    w.writerows([[a['label'], a['added_smiles'] or '', a['delta_mass'], a['polarity'], a['origin']] for a in report['adducts']])

# ---------------------------------------------------------------- readable report (Dutch)
f4 = lambda x: f'{x:.4f}'.replace('.', ',')
L = ['# Gassen uit de Bruker-keten en de moleculen die eruit volgen', '',
     'Gegenereerd op Colab met RDKit (`build_gas_list.py`). Exacte massa\'s zijn monoisotopisch; de m/z van ionen is inclusief de elektronmassa.',
     'De volledige lijsten met alle SMILES-schrijfwijzen staan in `smiles_variants.csv` en `gases.json`.', '',
     '## Controles', '', f"{sum(c['ok'] for c in report['checks'])} van {len(report['checks'])} referentiewaarden kloppen binnen 1,5 mDa.", '']
for c in report['checks']:
    if not c['ok']:
        L.append(f"- AFWIJKING: {c['what']}: berekend {c['computed']}, referentie {c['reference']}")
L += ['', '## A. Gassen en dampen in de instrumentketen', '']
for grp in dict.fromkeys(a[2] for a in A):
    L += [f'### {grp}', '', '| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |', '|---|---|---|---|---|---|---|']
    for s in (x for x in report['species'] if x['group'] == grp):
        ex = ' · '.join(f'`{v}`' for v in s['variants'][:8])
        alt = ''.join(f"<br>alt.: `{a['smiles']}` ({a['note']}{'' if a['rdkit_accepts'] else '; RDKit weigert'})" for a in s['alternatives'])
        L.append(f"| {s['name']} | {s['role']} | {s['formula']} | {f4(s['monoisotopic'])} | `{s['canonical_smiles']}` | {s['n_variants_listed']} ({s['n_variants_mixed_theoretical']}) | {ex}{alt} |")
    L.append('')
L += ['\\* eerste getal: door RDKit geschreven en terug-gecontroleerde schrijfwijzen (voor stoffen met hooguit 3 zware atomen inclusief vormen met losse H-atomen zoals `[H]O[H]`); tussen haakjes, alleen voor de zware-atoomschrijfwijze: theoretisch aantal als elk atoom los tussen haken en elke enkele binding los met `-` mag (zonder ringcijfer-trucs over een punt heen, die maken het aantal onbegrensd).', '',
      '### Vervolgionen (wat je in het spectrum ziet)', '', '| bron | ion | SMILES | formule | pol. | m/z | opmerking |', '|---|---|---|---|---|---|---|']
for r in report['follow_on']:
    L.append(f"| {r['species']} | {r['label']} | `{r['smiles'] if len(r['smiles']) < 70 else r['canonical_smiles'][:60] + '…'}` | {r['formula']} | {r['polarity']} | {f4(r['mz'])} | {r['note']}{' ✓ ref ' + str(r['reference_mz']) if r['reference_ok'] else ''} |")
L += ['', '### Adducten van de analyt met gas- en oplosmiddelmoleculen', '', '| adduct | toegevoegd | Δ (u) | pol. | herkomst |', '|---|---|---|---|---|']
for a in report['adducts']:
    L.append(f"| {a['label']} | `{a['added_smiles'] or '—'}` | {a['delta_mass']:+.6f} | {a['polarity']} | {a['origin']} |".replace(f"{a['delta_mass']:+.6f}", f"{a['delta_mass']:+.6f}".replace('.', ',')))
L += ['', '## B. Gassen die bij fragmentatie afsplitsen (neutrale verliezen)', '',
      '| verlies | SMILES | formule | Δ (u) | toestand 20 °C | vereiste groep (SMARTS) | opmerking |', '|---|---|---|---|---|---|---|']
for l in report['losses']:
    L.append(f"| {l['name']} | `{l['canonical_smiles']}` | {l['formula']} | {f4(l['loss_mass'])} | {l['state_20C']} | {'<br>'.join('`' + g['smarts'] + '` ' + g['group'] for g in l['groups'])} | {l['note']} |")
L += ['', '### Vervolgmoleculen: voorbeelden', '', '| analyt | ion | verlies | precursor m/z | product m/z | product (SMILES) | groep aanwezig | ref |', '|---|---|---|---|---|---|---|---|']
for e in report['examples']:
    L.append(f"| {e['analyte']} | {e['ion']} | {'+'.join(e['losses'])} | {f4(e['precursor_mz'])} | {f4(e['product_mz'])} | {('`' + e['product_smiles'] + '`') if e['product_smiles'] else '—'} | {', '.join(e['groups_present']) or '—'} | {'✓' if e['reference_ok'] else '✗'} |")
L += ['', '### Diagnostische ionen', '']
for d in report['diagnostic_ions']:
    L.append(f"- {d['label']}: `{d['smiles']}` m/z {f4(d['mz'])} {'✓' if d['reference_ok'] else '✗'}")
L += ['', '### Isobare verliezen (zelfde nominale massa)', '', '| nominaal | leden | kleinste verschil | ppm bij m/z 300 |', '|---|---|---|---|']
for g in report['isobaric']:
    L.append(f"| {g['nominal']} | {', '.join(m['formula'] + ' ' + f4(m['mass']) for m in g['members'])} | {g['min_gap_mDa']} mDa | {g['min_gap_ppm_at_mz300']} |")
(OUT/'GASSEN_EN_VERVOLGMOLECULEN.md').write_text('\n'.join(L) + '\n')
print(json.dumps({'species': len(report['species']), 'losses': len(report['losses']), 'variants': len(var_rows),
                  'checks_ok': sum(c['ok'] for c in report['checks']), 'checks': len(report['checks']),
                  'failed': [c for c in report['checks'] if not c['ok']]}, ensure_ascii=False))
