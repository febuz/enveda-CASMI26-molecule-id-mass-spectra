# Stereochemie, adduct-propensiteit en de fysische chemie van klasse 2 en 3

Waar hoofdstuk 137 het rangschikkingsprobleem vanuit kwantitatieve financiën kadert, onderzoekt dit hoofdstuk dezelfde representatie- en ionisatievragen vanuit de **fysische chemie, analytische massaspectrometrie en enzymatische biochemie**. Centraal staan twee concrete vragen: (1) welke stereochemische en bronrepresentaties zijn daadwerkelijk aanwezig in onze gebruikte trainings- en ontwikkelpanelen, en (2) levert een fold-safe fysisch-chemisch model voor adduct-propensiteit (`APRIOR`) meetbare winst op de staart (`rank 3–25`) van klasse 2 en 3?

## 1. Fysisch-chemische gronden: stereochemie en ionisatie in `ESI-MS/MS`

Hoewel een enkelvoudige tandem-massaspectrummeting (`MS/MS` zonder chirale chromatografie of ion-mobiliteit) spiegelbeeld-enantiomeren gewoonlijk niet direct onderscheidt, zijn stereochemie en ionisatiechemie in beginsel op drie manieren relevant voor natuurproducten en metabolieten in klasse 2 en 3:

1. **Diastereomeren en ringconformatie:** Moleculen met meerdere chirale centra kunnen bij verschillende relatieve configuraties (*diastereomeren*) verschillende intramoleculaire waterstofbruggen, sterische spanning en fragmentatiepaden in `CID`/`HCD` vertonen.
2. **Enzymatische chiraliteit (`M2` en `M3`):** Biosynthetische enzymen (`Rhea`/`Swiss-Prot`) en eiwit-pockets (`AlphaFold`) zijn chiraal en herkennen specifieke stereo-isomeren.
3. **Adduct-propensiteit in elektrospray-ionisatie (`ESI`):** De kans dat een neutraal molecuul een `[M+H]+`, `[M-H]-`, `[M+Na]+` of `[2M+Na]+`-adduct vormt, hangt samen met gasfase-basiciteit, protonaffiniteit, $\mathrm{p}K_a$-gerelateerde functionele groepen (zoals carbonzuren, basische aminen, fenolen en nitrogroepen) en chelatieplaatsen. In de officiële `train.parquet` (`2.539.608` spectra) domineren `[M+H]+` (`1.324.585`), `[M-H]-` (`465.688`), `[2M+Na]+` (`190.033`), `[M+Na]+` (`178.092`), `[2M+H]+` (`92.041`) en `[M+CH2O2-H]-` (`83.188`).

## 2. Gemeten representatie- en stereochemie-audit (`experiments/stereo_aprior_20261207`)

Om te meten wat er daadwerkelijk in de beschikbare bestanden aanwezig is, is op `node2` (CPU-only) de herziene studie `experiments/stereo_aprior_20261207/run_stereo_aprior_study.py` (`script_sha256: f13299ba...`) uitgevoerd met volledig geregistreerde invoerhashes in `experiments/stereo_aprior_20261207/report.json`.

### 2.1 Aanwezigheid van stereochemie in `train.parquet`, `r3_panels` en `FRESHDEV`

| Dataset / scope | Gemeten eenheden | Waargenomen representatie |
|---|---|---|
| `train.parquet` (`9423f90e...`) | `275.810` unieke `inchikey14` | `139` met meerdere volledige `inchikey`s (kan o.m. isotopen of andere InChI-lagen betreffen); `1.612` met meerdere `normalized_smiles` |
| `r3_panels` (`8` bestanden, `p0*/panels/*.parquet`) | `542.335` rijen, `212.819` `(mid, cand_key)`-paren | `0` paren met meerdere `cand_smiles` per `InChIKey14`; `0` rijen met expliciete stereotokens (`@`, `/`, `\`) |
| `FRESHDEV` (`v35_base.parquet`, `fee11bf7...`) | `35.974` `(gid, cand_key)`-paren | `0` paren met meerdere SMILES per `InChIKey14` |
| `FRESHDEV` klasse 2 (`267` truth / `17.720` decoys) | Potentiële vs. expliciete centra | Gemiddeld `2,854` potentiële ongedefinieerde chirale centra bij truth (`2,669` bij decoys), maar **`0,0000` expliciet gedefinieerde stereochemie** |
| `FRESHDEV` klasse 3 (`229` truth / `17.758` decoys) | Potentiële vs. expliciete centra | Gemiddeld `2,900` potentiële ongedefinieerde chirale centra bij truth (`2,668` bij decoys), maar **`0,0000` expliciet gedefinieerde stereochemie** |

**Afbakening van de conclusie:** De meting toont eenduidig aan dat zowel in `FRESHDEV` (`v35_base.parquet`) als in de gescande `r3_panels` (`542.335` rijen) **geen expliciete stereochemische annotaties aanwezig zijn**, ondanks gemiddeld `2,85–2,90` potentiële ongedefinieerde chirale centra bij de ware structuren. De huidige audit lokaliseert dat ontbreken echter **niet** in één specifieke verwerkingsstap (zoals `arm_step.py`-deduplicatie alleen), aangezien ook `train.parquet` al vrijwel uitsluitend stereo-vrije `normalized_smiles` bevat. Een gekoppelde meting van de ruwe bronstructuren vóór en na standaardisatie is nodig om te bepalen waar eventuele stereovarianten beschikbaar waren en verloren gingen. Het gescheiden bewaren van rijke bronrepresentaties en de officiële `InChIKey14`-metricidentiteit (`retention_contract.json`) blijft een zinvol ontwerpprincipe, maar bewijst op zichzelf geen LB-winst.

## 3. Fold-safe `APRIOR` adduct-propensiteit op rang `3–25`: geverifieerde SMARTS en `NO_PROMOTION`

Als gecontroleerde toets van **Groep B** zijn met RDKit `SMARTS` (`[CX3](=O)[OX2H1]` voor carbonzuur, `[NX3;H2,H1,H0;!$(NC=O);!$([N+](=O)[O-])]` voor basisch amine, `[$([NX3](=O)=O),$([NX3+](=O)[O-])]` voor nitro, plus fenolische/alifatische `OH`) `14` structuurkenmerken berekend en vooraf geverifieerd op vier referentiefixtures (`CC(=O)O` geeft `n_acid=1`; ester `CC(=O)OC` en acetaal `COC(OC)C` geven `n_acid=0`; methylamine `CN` geeft `n_amine=1, n_nitro=0`).

De trainingsverzameling (`120.000` bemonsterde `(inchikey14, adduct)`-paren uit `train.parquet`) is **fail-closed** gefilterd tegen zowel `fpnet_excluded_identities.json` (`0c1b5b28...`) als `identity_crosswalk.parquet` (`ebce6464...`, `3.255` uitgesloten sleutels) én een directe RDKit `official_metric_key`-controle per molecuul, waarbij nog `1` extra canonieke alias is verwijderd (`119.999` overgebleven trainingsrijen). De geleerde logistische gewichten zijn fysisch-chemisch consistent: voor `[M+H]+` weegt basisch amine positief (`+0,41593`) en carbonzuur negatief (`-0,51671`), terwijl voor `[M-H]-` carbonzuur positief weegt (`+0,63508`) en basisch amine negatief (`-0,21062`).

Desondanks levert de toets op `FRESHDEV` (`472` exact via `qid` gebonden groepen: `408` `[M+H]+` en `64` `[M+Na]+`; `236` identiteiten in klasse 2 en `236` in klasse 3; rang `1–2` vergrendeld, standaardisatie over posities `3–25`) een duidelijk nulresultaat:

| Arm (`famB_aprior`, rang `3–25`, top-2 vast) | Gewicht $w$ | `real_vs_B0` (`d_wcomp`, 90%-BI) | `real_vs_B1_ICEGL` (`d_wcomp`) | `net_real_minus_shuf_B0` (`d_wcomp`, 90%-BI) | Besluit |
|---|---|---|---|---|---|
| Lineair `14`-feature adductlogit | `0,25` | `-0,00066` `[-0,00175; +0,00042]` | `-0,00219` `[-0,00364; -0,00096]` | `-0,00019` `[-0,00099; +0,00056]` | **`NO_PROMOTION`** |
| Lineair `14`-feature adductlogit | `0,50` | `-0,00272` `[-0,00457; -0,00098]` | `-0,00249` `[-0,00431; -0,00086]` | `-0,00035` `[-0,00183; +0,00095]` | **`NO_PROMOTION`** |

Ondanks de juiste fysisch-chemische tekenrichting van de `APRIOR`-gewichten (`+0,4159` op amine voor `[M+H]+`, `+0,6351` op carbonzuur voor `[M-H]-`) verbetert een lineaire adduct-propensiteit de ranglijst op posities `3–25` binnen `FRESHDEV` niet (`net_real_minus_shuf_B0 = -0,00019` bij `w = 0,25`). Daarmee wordt deze configuratie definitief afgewezen (`NO_PROMOTION`) en krijgt zij geen leaderboard-slot.
