# Stereochemie, adduct-propensiteit en de fysische chemie van klasse 2 en 3

Waar hoofdstuk 137 het rangschikkingsprobleem vanuit kwantitatieve financiën formuleert, onderzoekt dit hoofdstuk dezelfde vijf feature-families vanuit de **fysische chemie, analytische massaspectrometrie en enzymatische biochemie**. De centrale vraag is waarom juist in **klasse 2 en 3** (waar geen direct gemeten referentiespectrum van de waarheid beschikbaar is) kleine verliezen in moleculaire representatie—met name het wegstrippen van stereochemie vóór feature-extractie—structurele blinde vlekken veroorzaken, en wat een eerste gecontroleerde meting op `node2` hierover aantoont.

## 1. Fysisch-chemische gronden: waarom stereochemie en ionisatie tellen

Hoewel een enkelvoudige tandem-massaspectrummeting (`MS/MS` zonder chirale chromatografie of ion-mobiliteit) enantiomeren vaak niet direct scheidt, werkt stereochemie op drie indirecte, maar fysisch reële manieren door in CASMI26:

1. **Diastereomeren en ringconformatie:** Moleculen met meerdere chirale centra (zoals natuurproducten, terpenoïden, alkaloïden en glycosiden in klasse 2 en 3) hebben bij verschillende relatieve configuraties (*diastereomeren*) andere intramoleculaire waterstofbruggen, sterische hinder en daarmee andere activatie-energieën voor bindingsbreuk in `CID`/`HCD`-fragmentatie.
2. **Enzymatische chiraliteit (`M2` en `M3`):** Biosynthetische enzymen (`Rhea`/`Swiss-Prot`) en hun actieve pockets (`AlphaFold`) zijn zelf chiraal. Een enzym herkent en vormt één specifiek stereo-isomeer, terwijl het tegengestelde epimeer biologisch niet of nauwelijks voorkomt. Zodra een kandidaat-SMILES zijn `@`/`@@`-centra verliest, verliest ook een latere 3D-pocket- of enzymkoppeling haar onderscheidend vermogen.
3. **Adduct-propensiteit in elektrospray-ionisatie (`ESI`):** De waarschijnlijkheid waarmee een neutraal molecuul een `[M+H]+`, `[M-H]-`, `[M+Na]+` of `[2M+Na]+`-adduct vormt, wordt bepaald door gasfase-basiciteit, protonaffiniteit, $\mathrm{p}K_a$-gerelateerde functionele groepen (aminen, carbonzuren, fenolen) en chelatieplaatsen voor natriumionen. In de officiële `train.parquet` (`2.539.608` spectra) domineren `[M+H]+` (`1.324.585`), `[M-H]-` (`465.688`), `[2M+Na]+` (`190.033`), `[M+Na]+` (`178.092`), `[2M+H]+` (`92.041`) en `[M+CH2O2-H]-` (`83.188`).

## 2. Gemeten stereochemie- en pre-dedup audit (`experiments/stereo_aprior_20261207`)

Om vast te stellen hoeveel stereochemische informatie in onze huidige pijplijn bewaard blijft of verloren gaat, is op `node2` (CPU-only, zonder `pandas`) een audit uitgevoerd via `experiments/stereo_aprior_20261207/run_stereo_aprior_study.py` met vastgelegd rapport `experiments/stereo_aprior_20261207/report.json`.

### 2.1 Beeld in `train.parquet` vs. `FRESHDEV` (`v35_base.parquet`)

De meting laat een scherp contrast zien tussen de ruwe trainingsbibliotheek en het gebruikte ontwikkelpanel:

| Dataset / scope | Gemeten eenheden | Stereovariatie / definitiegraad |
|---|---|---|
| `train.parquet` | `275.810` unieke `inchikey14` | `139` (`0,05%`) met meerdere 27-teken `inchikey`s; `1.612` met meerdere `normalized_smiles` |
| `FRESHDEV` (`v35_base.parquet`) | `35.974` `(gid, cand_key)`-paren | `0` paren met meerdere SMILES per `InChIKey14` (volledig op `InChIKey14` vooraf gededupliceerd) |
| `FRESHDEV` klasse 2 (`267` truth / `17.720` decoys) | `n_chiral_tot` vs. `has_stereo` | Truth `2,854` chirale centra (`decoy 2,669`), maar **`0,0000` gedefinieerde stereochemie (`@`/`@@` of `E/Z`)** |
| `FRESHDEV` klasse 3 (`229` truth / `17.758` decoys) | `n_chiral_tot` vs. `has_stereo` | Truth `2,900` chirale centra (`decoy 2,668`), maar **`0,0000` gedefinieerde stereochemie (`@`/`@@` of `E/Z`)** |

De bevinding is eenduidig: de ware moleculen in klasse 2 en 3 zijn rijk aan chirale centra (gemiddeld `2,85–2,90` potentiële stereocentra per molecuul, hoger dan de decoys met `2,67`), maar doordat `v35_base.parquet` reeds vóór feature-extractie naar stereo-vrije `InChIKey14`-representanten is teruggebracht, is **100% van de gedefinieerde `@`/`@@`- en `E/Z`-stereochemie verdwenen**. Ditzelfde structurele knelpunt geldt in de deploy-pijplijn (`experiments/arm_deploy_20261206/arm_step.py`), waar `dedup per (view, cand_key)` plaatsvindt voordat alle kandidaatfeatures zijn verzameld.

## 3. Fold-safe `APRIOR` adduct-propensiteit op rang `3–25`: nulresultaat en `NO_PROMOTION`

Als eerste toets van **Familie B** is op uitsluitend `120.000` fold-safe `(inchikey14, adduct)`-paren uit `train.parquet` (met volledige uitsluiting van alle `FRESHDEV`- en `fpnet_excluded`-identiteiten) een L2-geregulariseerde logistische adduct-propensiteitsranker getraind op `12` RDKit-structuurkenmerken (`MolWt`, `LogP`, `TPSA`, `HBD`, `HBA`, aromatische ringen, zure/basische groepen, zuurstofatomen, formele lading, gedefinieerde chirale centra). Deze score is getoetst op `FRESHDEV` (`472` met exacte `qid` gebonden groepen) met **rang `1–2` vergrendeld** en herordening uitsluitend op **rang `3–25`**:

| Arm (rang `3–25`, top-2 vast) | Gewicht $w$ | `real_vs_B0` (`d_wcomp`, 90%-BI) | `real_vs_B1_ICEGL` (`d_wcomp`) | `net_real_minus_shuf_B0` (`d_wcomp`) | Besluit |
|---|---|---|---|---|---|
| `famA_stereo` (`v35_base`) | `0,25 / 0,50` | `0,00000` | `0,00000` | — | Niet meetbaar op stereo-vrije `v35_base` |
| `famB_aprior` (lineair logit) | `0,25` | `-0,00067` `[-0,00197; +0,00056]` | `-0,00128` (`class2 +0,00040`, `class3 -0,00189`) | `+0,00018` `[-0,00011; +0,00049]` | **`NO_PROMOTION`** |
| `famB_aprior` (lineair logit) | `0,50` | `-0,00252` `[-0,00490; -0,00019]` | `-0,00169` | `-0,00044` `[-0,00103; +0,00010]` | **`NO_PROMOTION`** |

### Wetenschappelijke en methodologische duiding

1. **Waarom kale `APRIOR` op rang `3–25` faalt:** Binnen één brutoformule en één gegeven polariteit is de fysisch-chemische variatie tussen isomeren voor een lineair `12`-feature adductmodel te gering; bij `w = 0,25` is het netto-effect boven de geschudde adductcontrole slechts `+0,00018` (`lo90 = -0,00011`), en bij `w = 0,50` schaadt het (`-0,00252`). Net zoals het `P2`-buurnetwerk in `PR #82` (`+0,00019`) haalt dit signaal de promotiedrempel niet en krijgt het geen leaderboard-slot.
2. **Waarom herstel van vóór-dedup representatie eerst nodig is:** Pas wanneer `isomeric_smiles` (met intacte `@`/`@@`-stereochemie) en ruwe kandidaat-provenance (`s_knn` zonder vroegtijdige `InChIKey14`-maskering) bewaard blijven tot *na* de feature-extractie, kunnen **Familie A** (stereochemische rijkdom en isomeerspreiding), **Familie C** (chiraal-bewuste enzym- en `AlphaFold`-koppeling) en **Familie D** (`FraGNNet` / `FIORA` / `UltraMS` voorwaartse fysica) op de echte fysische structuur van klasse 2 en 3 worden getoetst.
