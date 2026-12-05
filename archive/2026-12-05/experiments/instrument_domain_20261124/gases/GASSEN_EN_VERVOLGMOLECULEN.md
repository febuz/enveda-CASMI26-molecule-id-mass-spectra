# Gassen uit de Bruker-keten en de moleculen die eruit volgen

Gegenereerd op Colab met RDKit (`build_gas_list.py`). Exacte massa's zijn monoisotopisch; de m/z van ionen is inclusief de elektronmassa.
De volledige lijsten met alle SMILES-schrijfwijzen staan in `smiles_variants.csv` en `gases.json`.

## Controles

24 van 24 referentiewaarden kloppen binnen 1,5 mDa.


## A. Gassen en dampen in de instrumentketen

### instrumentgas

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| stikstof | vernevel-, droog- en TIMS-gas; botsingsgas (CID) in de timsTOF | N2 | 28,0061 | `N#N` | 2 (4) | `N#N` · `[N]#[N]` |
| argon | spoor (±1%) in stikstof uit een membraangenerator; botsingsgas in sommige andere instrumenten | Ar | 39,9624 | `[Ar]` | 1 (1) | `[Ar]` |

### lucht

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| zuurstof | luchtlek, restzuurstof in generatorstikstof | O2 | 31,9898 | `O=O` | 2 (4) | `O=O` · `[O]=[O]`<br>alt.: `[O][O]` (triplet-diradicaal (grondtoestand)) |
| koolstofdioxide | lucht; opgelost in eluens als (bi)carbonaat | CO2 | 43,9898 | `O=C=O` | 4 (16) | `O=C=O` · `C(=O)=O` · `[O]=[C]=[O]` · `[C](=[O])=[O]` |

### lucht/oplosmiddel

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| water | eluens en luchtvochtigheid | H2O | 18,0106 | `O` | 4 (2) | `O` · `[OH2]` · `[H]O[H]` · `O([H])[H]`<br>alt.: `[OH2]` (haakjesvorm) |

### ontlading

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| ozon | corona-ontlading aan de sproeinaald (vooral negatieve modus) | O3 | 47,9847 | `O=[O+][O-]` | 16 (16) | `O=[O+][O-]` · `[O-][O+]=O` · `O=[O+]-[O-]` · `[O-]-[O+]=O` · `[O+](=O)[O-]` · `[O+]([O-])=O` · `[O-][O+]=[O]` · `[O]=[O+][O-]` |
| stikstofmonoxide | corona-ontlading in lucht/stikstof | NO | 29,9980 | `[N]=O` | 4 (4) | `O=[N]` · `[N]=O` · `[N]=[O]` · `[O]=[N]`<br>alt.: `[N+]#[O-]` (ladingsgescheiden notatie (niet identiek in RDKit); RDKit weigert) |
| stikstofdioxide | corona-ontlading | NO2 | 45,9929 | `[O]N=O` | 16 (32) | `O=N[O]` · `[O]N=O` · `O=N-[O]` · `[O]-N=O` · `N(=O)[O]` · `N([O])=O` · `N(-[O])=O` · `N(=O)-[O]`<br>alt.: `O=[N+][O-]` (ladingsgescheiden notatie (niet identiek in RDKit)) |
| salpeterzuur | NOx + water; bron van nitraat in negatieve modus | HNO3 | 62,9956 | `O=[N+]([O-])O` | 48 (192) | `O=[N+](O)[O-]` · `O=[N+]([O-])O` · `O[N+](=O)[O-]` · `O[N+]([O-])=O` · `[O-][N+](=O)O` · `[O-][N+](O)=O` · `O-[N+](-[O-])=O` · `O-[N+](=O)-[O-]`<br>alt.: `ON(=O)=O` (vijfwaardig N; door RDKit geweigerd) |

### oplosmiddel

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| methanol | eluens (organische fase) | CH4O | 32,0262 | `CO` | 18 (16) | `CO` · `OC` · `C-O` · `O-C` · `[CH3][OH]` · `[OH][CH3]` · `[CH3]-[OH]` · `[OH]-[CH3]` |
| acetonitril | eluens (organische fase) | C2H3N | 41,0265 | `CC#N` | 26 (64) | `CC#N` · `N#CC` · `C-C#N` · `N#C-C` · `C(#N)C` · `C(C)#N` · `C(#N)-C` · `C(-C)#N` |
| isopropanol | spoel- en schoonmaakmiddel, soms eluens | C3H8O | 60,0575 | `CC(C)O` | 24 (768) | `CC(C)O` · `CC(O)C` · `OC(C)C` · `C(C)(C)O` · `C(C)(O)C` · `C(O)(C)C` · `C-C(-C)-O` · `C-C(-O)-C` |
| aceton | schoonmaakmiddel | C3H6O | 58,0419 | `CC(C)=O` | 24 (384) | `CC(=O)C` · `CC(C)=O` · `O=C(C)C` · `C(=O)(C)C` · `C(C)(=O)C` · `C(C)(C)=O` · `C-C(-C)=O` · `C-C(=O)-C` |
| dimethylsulfoxide | oplosmiddel van stofbibliotheken (monsters) | C2H6OS | 78,0139 | `CS(C)=O` | 24 (384) | `CS(=O)C` · `CS(C)=O` · `O=S(C)C` · `C-S(-C)=O` · `C-S(=O)-C` · `O=S(-C)-C` · `S(=O)(C)C` · `S(C)(=O)C` |

### modifier

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| mierenzuur | eluens-additief (0,1%) | CH2O2 | 46,0055 | `O=CO` | 32 (64) | `O=CO` · `OC=O` · `O-C=O` · `O=C-O` · `C(=O)O` · `C(O)=O` · `C(-O)=O` · `C(=O)-O` |
| azijnzuur | eluens-additief | C2H4O2 | 60,0211 | `CC(=O)O` | 48 (768) | `CC(=O)O` · `CC(O)=O` · `O=C(C)O` · `O=C(O)C` · `OC(=O)C` · `OC(C)=O` · `C(=O)(C)O` · `C(=O)(O)C` |
| ammoniak | uit ammoniumformiaat/-acetaat in het eluens | H3N | 17,0265 | `N` | 4 (2) | `N` · `[NH3]` · `[H]N([H])[H]` · `N([H])([H])[H]` |
| trifluorazijnzuur | eluens-additief (geeft ionsuppressie) | C2HF3O2 | 113,9929 | `O=C(O)C(F)(F)F` | 93 (98304) | `FC(C(=O)O)(F)F` · `FC(C(O)=O)(F)F` · `FC(F)(C(=O)O)F` · `FC(F)(C(O)=O)F` · `FC(F)(F)C(=O)O` · `FC(F)(F)C(O)=O` · `O=C(C(F)(F)F)O` · `O=C(O)C(F)(F)F` |

### siloxaan

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| hexamethylcyclotrisiloxaan (D3) | vluchtig siloxaan uit labolucht, septa en vetten | C6H18O3Si3 | 222,0564 | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O1` | 195 (106954752) | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O1` · `C[Si]1(C)O[Si](C)(C)O[Si](C)(O1)C` · `C[Si]1(C)O[Si](C)(C)O[Si](O1)(C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(C)O1)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(O1)C)C` · `C[Si]1(C)O[Si](C)(O[Si](O1)(C)C)C` · `C[Si]1(C)O[Si](O[Si](C)(C)O1)(C)C` · `C[Si]1(C)O[Si](O[Si](C)(O1)C)(C)C` |
| octamethylcyclotetrasiloxaan (D4) | vluchtig siloxaan uit labolucht (persoonlijke verzorging, septa) | C8H24O4Si4 | 296,0752 | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1` | 141 (10200547328) | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1` · `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(O1)C` · `C[Si]1(C)O[Si](C)(O[Si](O[Si](C)(O1)C)(C)C)C` · `C[Si]1(C)O[Si](O[Si](O[Si](O1)(C)C)(C)C)(C)C` · `C[Si]1(O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1)C` · `C[Si]1(O[Si](C)(C)O[Si](C)(C)O[Si](C)(O1)C)C` · `C[Si]1(O[Si](C)(C)O[Si](C)(C)O[Si](O1)(C)C)C` · `C[Si]1(O[Si](C)(C)O[Si](O[Si](C)(C)O1)(C)C)C` |
| decamethylcyclopentasiloxaan (D5) | vluchtig siloxaan uit labolucht; klassiek achtergrondion | C10H30O5Si5 | 370,0940 | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1` | 151 (1374389534720) | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1` · `C[Si]1(C)O[Si](C)(C)O[Si](C)(O[Si](C)(O[Si](O1)(C)C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(C)O[Si](C)(C)O[Si](C)(O1)C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(C)O[Si](O[Si](C)(O1)C)(C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(O[Si](C)(O[Si](O1)(C)C)C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(O[Si](O[Si](C)(O1)C)(C)C)C)C` · `C[Si]1(C)O[Si](O[Si](C)(C)O[Si](O[Si](C)(C)O1)(C)C)(C)C` · `C[Si]1(C)O[Si](O[Si](C)(O[Si](C)(C)O[Si](O1)(C)C)C)(C)C` |
| dodecamethylcyclohexasiloxaan (D6) | vluchtig siloxaan uit labolucht; klassiek achtergrondion | C12H36O6Si6 | 444,1127 | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1` | 157 (197912092999680) | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1` · `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](O[Si](C)(O1)C)(C)C` · `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(O[Si](O[Si](C)(O1)C)(C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(C)O[Si](C)(C)O[Si](C)(O[Si](O1)(C)C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](C)(C)O[Si](C)(C)O[Si](O[Si](O1)(C)C)(C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](O[Si](C)(C)O[Si](C)(C)O[Si](O1)(C)C)(C)C)C` · `C[Si]1(C)O[Si](C)(O[Si](O[Si](C)(O[Si](C)(O[Si](C)(C)O1)C)C)(C)C)C` · `C[Si]1(C)O[Si](O[Si](C)(C)O[Si](O[Si](C)(C)O[Si](C)(C)O1)(C)C)(C)C` |

### kalibrant

| stof | rol | formule | mono (u) | canonieke SMILES | aantal schrijfwijzen* | voorbeelden |
|---|---|---|---|---|---|---|
| betaïne (kalibrant) | ESI-L-tuningmix (m/z- en 1/K0-kalibratie timsTOF) | C5H11NO2 | 117,0790 | `C[N+](C)(C)CC(=O)[O-]` | 108 (114688) | `C[N+](C)(C)CC(=O)[O-]` · `C[N+](C)(C)CC([O-])=O` · `C[N+](C)(CC(=O)[O-])C` · `C[N+](C)(CC([O-])=O)C` · `C[N+](CC(=O)[O-])(C)C` · `C[N+](CC([O-])=O)(C)C` · `O=C(C[N+](C)(C)C)[O-]` · `O=C([O-])C[N+](C)(C)C` |
| hexamethoxycyclotrifosfazeen (kalibrant) | ESI-L-tuningmix | C6H18N3O6P3 | 321,0408 | `COP1(OC)=NP(OC)(OC)=NP(OC)(OC)=N1` | 151 (343597383680) | `COP1(=NP(=NP(=N1)(OC)OC)(OC)OC)OC` · `COP1(=NP(=NP(OC)(OC)=N1)(OC)OC)OC` · `COP1(=NP(OC)(=NP(OC)(=N1)OC)OC)OC` · `COP1(=NP(OC)(OC)=NP(OC)(=N1)OC)OC` · `COP1(N=P(N=P(N=1)(OC)OC)(OC)OC)OC` · `COP1(N=P(OC)(N=P(N=1)(OC)OC)OC)OC` · `COP1(N=P(OC)(N=P(OC)(N=1)OC)OC)OC` · `COP1(OC)=NP(=NP(=N1)(OC)OC)(OC)OC` |
| hexakis(2,2-difluorethoxy)cyclotrifosfazeen (kalibrant) | ESI-L-tuningmix / lock mass | C12H18F12N3O6P3 | 621,0217 | `FC(F)COP1(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1` | 178 (28334198897217871282176) | `FC(COP1(=NP(=NP(OCC(F)F)(=N1)OCC(F)F)(OCC(F)F)OCC(F)F)OCC(F)F)F` · `FC(COP1(=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1)OCC(F)F)F` · `FC(COP1(OCC(F)F)=NP(OCC(F)F)(=NP(OCC(F)F)(OCC(F)F)=N1)OCC(F)F)F` · `FC(COP1(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(=N1)OCC(F)F)F` · `FC(COP1(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1)F` · `FC(F)COP1(=NP(OCC(F)F)(=NP(=N1)(OCC(F)F)OCC(F)F)OCC(F)F)OCC(F)F` · `FC(F)COP1(=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1)OCC(F)F` · `FC(F)COP1(N=P(OCC(F)F)(OCC(F)F)N=P(OCC(F)F)(N=1)OCC(F)F)OCC(F)F` |
| hexakis(2,2,3,3-tetrafluorpropoxy)cyclotrifosfazeen (kalibrant) | ESI-L-tuningmix / lock mass | C18H18F24N3O6P3 | 921,0025 | `FC(F)C(F)(F)COP1(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=N1` | 270 (2920666982925840541048404185186304) | `FC(C(COP1(OCC(C(F)F)(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=N1)(F)F)F` · `FC(C(COP1(OCC(C(F)F)(F)F)N=P(OCC(C(F)F)(F)F)(N=P(OCC(F)(C(F)F)F)(N=1)OCC(C(F)F)(F)F)OCC(F)(F)C(F)F)(F)F)F` · `FC(C(COP1(OCC(F)(F)C(F)F)=NP(OCC(C(F)F)(F)F)(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=N1)(F)F)F` · `FC(C(COP1(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F)C(F)F)=NP(OCC(C(F)F)(F)F)(OCC(F)(F)C(F)F)=N1)(F)F)F` · `FC(C(F)(COP1(N=P(N=P(OCC(F)(C(F)F)F)(OCC(F)(C(F)F)F)N=1)(OCC(F)(F)C(F)F)OCC(F)(C(F)F)F)OCC(C(F)F)(F)F)F)F` · `FC(C(F)(COP1(OCC(C(F)F)(F)F)=NP(OCC(C(F)F)(F)F)(OCC(F)(F)C(F)F)=NP(=N1)(OCC(F)(C(F)F)F)OCC(F)(C(F)F)F)F)F` · `FC(C(F)(COP1(OCC(F)(C(F)F)F)=NP(=NP(OCC(C(F)F)(F)F)(=N1)OCC(C(F)F)(F)F)(OCC(F)(C(F)F)F)OCC(F)(F)C(F)F)F)F` · `FC(C(F)(F)COP1(=NP(=NP(OCC(F)(C(F)F)F)(=N1)OCC(C(F)F)(F)F)(OCC(F)(F)C(F)F)OCC(F)(C(F)F)F)OCC(C(F)F)(F)F)F` |
| hexakis(2,2,3,3,4,4-hexafluorbutoxy)cyclotrifosfazeen (kalibrant) | ESI-L-tuningmix | C24H18F36N3O6P3 | 1220,9834 | `FC(F)C(F)(F)C(F)(F)COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1` | 302 (223007451985306231415357182726483615059804160) | `FC(C(C(COP1(OCC(C(C(F)F)(F)F)(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1)(F)F)(F)F)F` · `FC(C(C(COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(C(C(F)F)(F)F)(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1)(F)F)(F)F)F` · `FC(C(C(COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(C(C(F)F)(F)F)(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1)(F)F)(F)F)F` · `FC(C(C(F)F)(F)F)(F)COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1` · `FC(C(COP1(OCC(C(C(F)F)(F)F)(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(C(F)(C(F)F)F)(F)F)=NP(OCC(F)(F)C(C(F)F)(F)F)(=N1)OCC(C(C(F)F)(F)F)(F)F)(F)F)(F)C(F)F` · `FC(C(COP1(OCC(C(C(F)F)(F)F)(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1)(F)F)(F)C(F)F` · `FC(C(COP1(OCC(C(C(F)F)(F)F)(F)F)N=P(OCC(F)(C(F)(C(F)F)F)F)(OCC(F)(C(F)(C(F)F)F)F)N=P(OCC(F)(C(F)(F)C(F)F)F)(N=1)OCC(F)(F)C(C(F)F)(F)F)(F)F)(F)C(F)F` · `FC(C(COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(C(C(F)F)(F)F)(F)F)(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C(F)(F)C(F)F)(OCC(F)(F)C(F)(F)C(F)F)=N1)(F)F)(F)C(F)F` |
| natriumformiaat (kalibrant) | clusterkalibrant (Na(HCOONa)n)+ | CHNaO2 | 67,9874 | `O=C[O-].[Na+]` | 16 (32) | `[Na+].O=C[O-]` · `[Na+].[O-]C=O` · `[Na+].O=C-[O-]` · `[Na+].[O-]-C=O` · `[Na+].C(=O)[O-]` · `[Na+].C([O-])=O` · `[Na+].C(-[O-])=O` · `[Na+].C(=O)-[O-]` |

\* eerste getal: door RDKit geschreven en terug-gecontroleerde schrijfwijzen (voor stoffen met hooguit 3 zware atomen inclusief vormen met losse H-atomen zoals `[H]O[H]`); tussen haakjes, alleen voor de zware-atoomschrijfwijze: theoretisch aantal als elk atoom los tussen haken en elke enkele binding los met `-` mag (zonder ringcijfer-trucs over een punt heen, die maken het aantal onbegrensd).

### Vervolgionen (wat je in het spectrum ziet)

| bron | ion | SMILES | formule | pol. | m/z | opmerking |
|---|---|---|---|---|---|---|
| n2 | N2+• (alleen EI/APCI) | `[N+]#N` | N2+ | + | 28,0056 | in ESI niet waarneembaar: m/z 28 ligt onder het meetbereik |
| o2 | O2−• superoxide | `[O-][O]` | O2- | - | 31,9904 | negatieve modus met ontlading |
| co2 | HCO3− waterstofcarbonaat | `OC(=O)[O-]` | CHO3- | - | 60,9931 | CO2 + H2O in het eluens |
| h2o | H3O+ | `[OH3+]` | H3O+ | + | 19,0178 |  |
| h2o | [(H2O)2+H]+ | `O.[OH3+]` | H5O2+ | + | 37,0284 | watercluster |
| h2o | [(H2O)3+H]+ | `O.O.[OH3+]` | H7O3+ | + | 55,0390 | watercluster |
| h2o | OH− | `[OH-]` | HO- | - | 17,0033 |  |
| no | NO+ nitrosonium | `N#[O+]` | NO+ | + | 29,9974 | ontlading |
| no2 | NO2− nitriet | `[O-]N=O` | NO2- | - | 45,9935 | ontlading, negatieve modus |
| hno3 | NO3− nitraat | `[O-][N+](=O)[O-]` | NO3- | - | 61,9884 | ontlading, negatieve modus |
| meoh | [MeOH+H]+ | `C[OH2+]` | CH5O+ | + | 33,0335 |  |
| meoh | [2MeOH+H]+ | `CO.C[OH2+]` | C2H9O2+ | + | 65,0597 | cluster |
| meoh | [MeOH+Na]+ | `CO.[Na+]` | CH4NaO+ | + | 55,0154 |  |
| meoh | CH3O− | `C[O-]` | CH3O- | - | 31,0189 |  |
| acn | [ACN+H]+ | `CC#[NH+]` | C2H4N+ | + | 42,0338 |  |
| acn | [2ACN+H]+ | `CC#N.CC#[NH+]` | C4H7N2+ | + | 83,0604 | cluster |
| acn | [ACN+Na]+ | `CC#N.[Na+]` | C2H3NNa+ | + | 64,0158 |  |
| ipa | [IPA+H]+ | `CC(C)[OH2+]` | C3H9O+ | + | 61,0648 |  |
| acetone | [aceton+H]+ | `CC(C)=[OH+]` | C3H7O+ | + | 59,0491 |  |
| fa | HCOO− formiaat | `[O-]C=O` | CHO2- | - | 44,9982 |  |
| aa | CH3COO− acetaat | `CC(=O)[O-]` | C2H3O2- | - | 59,0138 |  |
| nh3 | NH4+ | `[NH4+]` | H4N+ | + | 18,0338 |  |
| tfa | CF3COO− trifluoracetaat | `[O-]C(=O)C(F)(F)F` | C2F3O2- | - | 112,9856 |  |
| dmso | [DMSO+H]+ | `CS(C)=[OH+]` | C2H7OS+ | + | 79,0212 |  |
| dmso | [2DMSO+H]+ | `CS(C)=O.CS(C)=[OH+]` | C4H13O2S2+ | + | 157,0351 | cluster |
| dmso | [DMSO+Na]+ | `CS(C)=O.[Na+]` | C2H6NaOS+ | + | 101,0032 |  |
| betaine | [betaïne+H]+ | `C[N+](C)(C)CC(=O)O` | C5H12NO2+ | + | 118,0863 | kalibrantpiek ✓ ref 118.0863 |
| pz1 | [M+H]+ | `COP1(OC)=NP(OC)(OC)=NP(OC)(OC)=N1.[H+]` | C6H19N3O6P3+ | + | 322,0481 | kalibrantpiek ✓ ref 322.0481 |
| pz2 | [M+H]+ | `FC(F)COP1(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=NP(OCC(F)F)(OCC(F)F)=N1.[H+]` | C12H19F12N3O6P3+ | + | 622,0290 | kalibrant / lock mass ✓ ref 622.029 |
| pz3 | [M+H]+ | `FC(F)C(F)(F)COP1(OCC(F)(F)C(F)F)=NP(OCC(F)(F)C(F)F)(OCC(F)(F…` | C18H19F24N3O6P3+ | + | 922,0098 | kalibrant / lock mass ✓ ref 922.0098 |
| pz4 | [M+H]+ | `FC(F)C(F)(F)C(F)(F)COP1(OCC(F)(F)C(F)(F)C(F)F)=NP(OCC(F)(F)C…` | C24H19F36N3O6P3+ | + | 1221,9906 | kalibrantpiek ✓ ref 1221.9906 |
| naform | [Na(HCOONa)1]+ | `[Na+].[Na+].[O-]C=O` | CHNa2O2+ | + | 90,9766 | natriumformiaatcluster |
| naform | [Na(HCOONa)2]+ | `[Na+].[Na+].[Na+].[O-]C=O.[O-]C=O` | C2H2Na3O4+ | + | 158,9641 | natriumformiaatcluster |
| naform | [Na(HCOONa)3]+ | `[Na+].[Na+].[Na+].[Na+].[O-]C=O.[O-]C=O.[O-]C=O` | C3H3Na4O6+ | + | 226,9515 | natriumformiaatcluster |
| naform | [Na(HCOONa)4]+ | `[Na+].[Na+].[Na+].[Na+].[Na+].[O-]C=O.[O-]C=O.[O-]C=O.[O-]C=O` | C4H4Na5O8+ | + | 294,9389 | natriumformiaatcluster |
| naform | [Na(HCOONa)5]+ | `O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].[Na+].[Na+].[Na+].[N…` | C5H5Na6O10+ | + | 362,9263 | natriumformiaatcluster |
| naform | [Na(HCOONa)6]+ | `O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].[Na+].[Na+].…` | C6H6Na7O12+ | + | 430,9138 | natriumformiaatcluster |
| naform | [Na(HCOONa)7]+ | `O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].[Na+…` | C7H7Na8O14+ | + | 498,9012 | natriumformiaatcluster |
| naform | [Na(HCOONa)8]+ | `O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[O-].O=C[…` | C8H8Na9O16+ | + | 566,8886 | natriumformiaatcluster |
| d3 | [M+H]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O1.[H+]` | C6H19O3Si3+ | + | 223,0636 | achtergrondion |
| d3 | [M+NH4]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O1.[NH4+]` | C6H22NO3Si3+ | + | 240,0902 | achtergrondion |
| d3 | [M+Na]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O1.[Na+]` | C6H18NaO3Si3+ | + | 245,0456 | achtergrondion |
| d4 | [M+H]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1.[H+]` | C8H25O4Si4+ | + | 297,0824 | achtergrondion |
| d4 | [M+NH4]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1.[NH4+]` | C8H28NO4Si4+ | + | 314,1090 | achtergrondion |
| d4 | [M+Na]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1.[Na+]` | C8H24NaO4Si4+ | + | 319,0644 | achtergrondion |
| d5 | [M+H]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1.[H+]` | C10H31O5Si5+ | + | 371,1012 | achtergrondion |
| d5 | [M+NH4]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1.[NH4+]` | C10H34NO5Si5+ | + | 388,1278 | achtergrondion |
| d5 | [M+Na]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O1.[Na+]` | C10H30NaO5Si5+ | + | 393,0832 | achtergrondion |
| d6 | [M+H]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C…` | C12H37O6Si6+ | + | 445,1200 | achtergrondion |
| d6 | [M+NH4]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C…` | C12H40NO6Si6+ | + | 462,1466 | achtergrondion |
| d6 | [M+Na]+ | `C[Si]1(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C)(C)O[Si](C…` | C12H36NaO6Si6+ | + | 467,1020 | achtergrondion |

### Adducten van de analyt met gas- en oplosmiddelmoleculen

| adduct | toegevoegd | Δ (u) | pol. | herkomst |
|---|---|---|---|---|
| [M+H]+ | `[H+]` | +1,007276 | + | proton (zuur eluens) |
| [M+NH4]+ | `[NH4+]` | +18,033826 | + | ammoniumzout |
| [M+Na]+ | `[Na+]` | +22,989221 | + | glas, zouten |
| [M+K]+ | `[K+]` | +38,963158 | + | zouten |
| [M+H+H2O]+ | `O.[H+]` | +19,017841 | + | water |
| [M+CH3OH+H]+ | `CO.[H+]` | +33,033491 | + | methanol |
| [M+ACN+H]+ | `CC#N.[H+]` | +42,033826 | + | acetonitril |
| [M+ACN+Na]+ | `CC#N.[Na+]` | +64,015770 | + | acetonitril |
| [M+IPA+H]+ | `CC(C)O.[H+]` | +61,064791 | + | isopropanol |
| [M+DMSO+H]+ | `CS(C)=O.[H+]` | +79,021212 | + | DMSO |
| [M+O+H]+ | `[O].[H+]` | +17,002191 | + | in-source oxidatie (O2/O3) |
| [M+H-H2O]+ | `[H+]` | -17,003288 | + | in-source waterverlies |
| [M-H]- | `—` | -1,007276 | - | deprotonering |
| [M+Cl]- | `[Cl-]` | +34,969401 | - | chloride |
| [M+HCOO]- | `[O-]C=O` | +44,998203 | - | mierenzuur |
| [M+CH3COO]- | `CC(=O)[O-]` | +59,013853 | - | azijnzuur |
| [M+TFA-H]- | `OC(=O)C(F)(F)F` | +112,985587 | - | TFA |
| [M+NO3]- | `[O-][N+](=O)[O-]` | +61,988366 | - | nitraat (ontlading) |

## B. Gassen die bij fragmentatie afsplitsen (neutrale verliezen)

| verlies | SMILES | formule | Δ (u) | toestand 20 °C | vereiste groep (SMARTS) | opmerking |
|---|---|---|---|---|---|---|
| water | `O` | H2O | 18,0106 | vloeibaar (damp) | `[CX4][OX2H]` alcohol<br>`[CX3](=O)[OX2H1]` carbonzuur | meest voorkomende verlies |
| ammoniak | `N` | H3N | 17,0265 | gas | `[NX3;H2][CX4]` primair amine<br>`[CX3](=O)[NX3;H2]` primair amide |  |
| koolmonoxide | `[C-]#[O+]` | CO | 27,9949 | gas | `c[OX2H]` fenol<br>`[#6][CX3](=O)[#6]` keton<br>`[CX3H1](=O)` aldehyde<br>`[#6]~[#8]~[#6]=[#8]` lacton/ester (ook aromatisch) | isobaar met N2 en C2H4 (nominaal 28) |
| koolstofdioxide | `O=C=O` | CO2 | 43,9898 | gas | `[CX3](=O)[OX2H1,OX1-]` carbonzuur<br>`[#6]~[#8]~[#6](~[#6])=[#8]` lacton/ester (ook aromatisch) | vooral negatieve modus |
| methaan | `C` | CH4 | 16,0313 | gas | `[CH3][#6]` methylgroep |  |
| methylradicaal | `[CH3]` | CH3 | 15,0235 | radicaal | `c[OX2][CH3]` methoxy-aromaat<br>`[NX3][CH3]` N-methyl | radicaalverlies, vaak negatieve modus |
| etheen | `C=C` | C2H4 | 28,0313 | gas | `[OX2][CH2][CH3]` ethylester/-ether<br>`[CH2][CH3]` ethylgroep | McLafferty / retro-Diels-Alder |
| ethyn | `C#C` | C2H2 | 26,0157 | gas | `c1ccccc1` aromatische ring | hoge botsingsenergie |
| waterstofcyanide | `C#N` | CHN | 27,0109 | vluchtig (kookpunt 26 °C) | `[n]` N-heteroaromaat<br>`[CX2]#N` nitril |  |
| stikstof | `N#N` | N2 | 28,0061 | gas | `N=[N+]=[N-]` azide<br>`[#6]=[N+]=[N-]` diazo | isobaar met CO en C2H4 |
| stikstofmonoxide | `[N]=O` | NO | 29,9980 | gas | `[N+](=O)[O-]` nitro | radicaalverlies |
| stikstofdioxide | `[O]N=O` | NO2 | 45,9929 | gas | `c[N+](=O)[O-]` nitro-aromaat | radicaalverlies |
| formaldehyde | `C=O` | CH2O | 30,0106 | gas | `[OX2][CH3]` methoxy<br>`[CH2][OX2H]` hydroxymethyl | isobaar met NO (nominaal 30) |
| methanol | `CO` | CH4O | 32,0262 | vloeibaar (damp) | `[CX3](=O)O[CH3]` methylester<br>`[OX2][CH3]` methoxy |  |
| mierenzuur | `O=CO` | CH2O2 | 46,0055 | vloeibaar (damp) | `[CX3](=O)[OX2H1]` carbonzuur | formeel H2O + CO; aminozuren -> immoniumion |
| keteen | `C=C=O` | C2H2O | 42,0106 | gas | `[CH3]C(=O)[O,N]` acetylgroep (ester/amide) | isobaar met C3H6 (nominaal 42) |
| propeen | `C=CC` | C3H6 | 42,0470 | gas | `[CH]([CH3])[CH3]` isopropyl<br>`[CH2][CH2][CH3]` propyl |  |
| isobuteen | `C=C(C)C` | C4H8 | 56,0626 | gas | `C([CH3])([CH3])[CH3]` tert-butyl<br>`[CH2]C=C([CH3])[CH3]` prenyl | prenylverlies (deel) |
| isopreen | `C=CC(=C)C` | C5H8 | 68,0626 | vluchtig (kookpunt 34 °C) | `[CH2]C=C([CH3])[CH3]` prenyl |  |
| waterstofsulfide | `S` | H2S | 33,9877 | gas | `[SX2H]` thiol |  |
| methaanthiol | `CS` | CH4S | 48,0034 | gas | `[SX2][CH3]` methylthioether |  |
| zwaveldioxide | `O=S=O` | O2S | 63,9619 | gas | `[SX4](=O)(=O)` sulfon/sulfonamide |  |
| zwaveltrioxide | `O=S(=O)=O` | O3S | 79,9568 | vluchtig | `O[SX4](=O)(=O)[OX2H1,OX1-]` sulfaatester | isobaar met HPO3 en HBr (nominaal 80) |
| metafosforzuur | `O=P(=O)O` | HO3P | 79,9663 | vast | `P(=O)([OX2])([OX2])` fosfaatester |  |
| fosforzuur | `O=P(O)(O)O` | H3O4P | 97,9769 | vast | `P(=O)([OX2])([OX2])` fosfaatester |  |
| waterstofchloride | `Cl` | HCl | 35,9767 | gas | `[#6]Cl` organochloor |  |
| waterstofbromide | `Br` | HBr | 79,9262 | gas | `[#6]Br` organobroom |  |
| waterstoffluoride | `F` | HF | 20,0062 | gas (kookpunt 20 °C) | `[#6]F` organofluor |  |
| waterstof | `[H][H]` | H2 | 2,0156 | gas | `[CX4H][CX4H]` verzadigde C-C (aromatisering) |  |
| trimethylamine | `CN(C)C` | C3H9N | 59,0735 | gas | `[NX4+]([CH3])([CH3])[CH3]` quaternair trimethylammonium | choline/carnitine |
| methylamine | `CN` | CH5N | 31,0422 | gas | `[NX3;H1]([CH3])` N-methylamine |  |
| dimethylamine | `CNC` | C2H7N | 45,0578 | gas | `[NX3]([CH3])[CH3]` N,N-dimethylamine |  |

### Vervolgmoleculen: voorbeelden

| analyt | ion | verlies | precursor m/z | product m/z | product (SMILES) | groep aanwezig | ref |
|---|---|---|---|---|---|---|---|
| citroenzuur | [M-H]- | h2o | 191,0197 | 173,0092 | `OC(=O)CC(=CC(=O)O)C(=O)O` | alcohol, carbonzuur | ✓ |
| ferulazuur | [M-H]- | co2 | 193,0506 | 149,0608 | `C=Cc1ccc(O)c(OC)c1` | carbonzuur | ✓ |
| ferulazuur | [M-H]- | ch3 | 193,0506 | 178,0272 | — | methoxy-aromaat | ✓ |
| L-fenylalanine | [M+H]+ | nh3 | 166,0863 | 149,0597 | `OC(=O)/C=C/c1ccccc1` | primair amine | ✓ |
| L-fenylalanine | [M+H]+ | hcooh | 166,0863 | 120,0808 | `[NH2+]=CCc1ccccc1` | carbonzuur | ✓ |
| cumarine | [M+H]+ | co | 147,0441 | 119,0491 | `c1ccc2occc2c1` | lacton/ester (ook aromatisch) | ✓ |
| indool | [M+H]+ | hcn | 118,0651 | 91,0542 | — | N-heteroaromaat | ✓ |
| methylbenzoaat | [M+H]+ | ch3oh | 137,0597 | 105,0335 | `O=[C+]c1ccccc1` | methylester, methoxy | ✓ |
| ethylbenzoaat | [M+H]+ | c2h4 | 151,0754 | 123,0441 | `OC(=O)c1ccccc1` | ethylester/-ether, ethylgroep | ✓ |
| paracetamol | [M+H]+ | ketene | 152,0706 | 110,0600 | `Nc1ccc(O)cc1` | acetylgroep (ester/amide) | ✓ |
| fenylsulfaat | [M-H]- | so3 | 172,9914 | 93,0346 | `Oc1ccccc1` | sulfaatester | ✓ |
| 4-nitrofenol | [M-H]- | no | 138,0197 | 108,0217 | — | nitro | ✓ |
| 4-nitrofenol | [M-H]- | no2 | 138,0197 | 92,0268 | — | nitro-aromaat | ✓ |
| L-carnitine | [M+H]+ | nme3 | 162,1125 | 103,0390 | — | quaternair trimethylammonium | ✓ |

### Diagnostische ionen

- H2PO4− (fosfaat): `OP(=O)(O)[O-]` m/z 96,9696 ✓
- PO3− (fosfaat): `[O-]P(=O)=O` m/z 78,9591 ✓
- HSO4− (sulfaat): `OS(=O)(=O)[O-]` m/z 96,9601 ✓

### Isobare verliezen (zelfde nominale massa)

| nominaal | leden | kleinste verschil | ppm bij m/z 300 |
|---|---|---|---|
| 28 | CO 27,9949, N2 28,0061, C2H4 28,0313 | 11.23 mDa | 37.4 |
| 30 | NO 29,9980, CH2O 30,0106 | 12.58 mDa | 41.9 |
| 42 | C2H2O 42,0106, C3H6 42,0470 | 36.39 mDa | 121.3 |
| 46 | NO2 45,9929, CH2O2 46,0055 | 12.58 mDa | 41.9 |
| 80 | HBr 79,9262, O3S 79,9568, HO3P 79,9663 | 9.52 mDa | 31.7 |
