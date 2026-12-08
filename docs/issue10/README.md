# Issue #10 — CAS9 CPU MHA audit, 5 december 2026

De CPU-route met het CAS9 float-attentionmasker mag uitsluitend met MHA-fastpath **uit** worden gebruikt. Het exacte ep8-model heeft reeds een onafhankelijke numerieke controle. Deze afsluiting voegt de ontbrekende repositorybrede broninventaris, afgeschermde CPU-ingang, regressiecontrole en historische annotaties toe. Er is geen nieuwe GPU-run gestart.

## Onafhankelijk numeriek bewijs

De bewaarde bron staat onder `archive/2026-12-05/experiments/submission_review_20261201/`: `parity_check.py`, `colab_ep8_reference.py`, `parity_inputs_manifest.json` en `parity-review_version_record.json`. Resultaten staan onder `archive/2026-12-05/reports/submission_review_20261201/`.

| Eigenschap | Exact gecontroleerd |
|---|---|
| Checkpoint SHA256 | `7687da0f51c2cd626eb05359fda1892eb70d3ca6f3884ab793505ce92a7ceddb` |
| Overlay SHA256 | `30cc40ff164a2921aaffa84f7beb361d9979d31dbf731ce3abacd73bb50e8bf5` |
| Inputpayload SHA256 | `f1cbe7ff98833071b4275b15dd560b6421f0c7b99ac3e7966b1940f673923aff` |
| GPU-referentie SHA256 | `e8a06f42ef0294ab3b8cde3ccf853d5d53fb4096c9177dd9a38363701a74c1d8` |
| CPU | Kaggle CPU; PyTorch `2.11.0+cpu`, NumPy 2.1.3, FP32 zonder autocast |
| GPU | Colab NVIDIA L4; PyTorch `2.14.1+cu130`, NumPy 2.4.6; CUDA-autocast in overlay (BF16 indien ondersteund, anders FP16) |
| Chemie | RDKit 2026.03.3, identieke feature-/preprocessingcode via AST-controle |
| MHA-fastpath | uit op beide routes |
| Steekproef | 40 vaste queries, 5.688 kandidaatrijen; 39 informatieve correlaties en één singleton |
| Gate vooraf | mediane Spearman ≥ 0,99; singleton apart, eindige uitvoer verplicht |
| Resultaat | mediaan 0,999968709; minimum 0,998632479; Pearson 0,999994841 |
| Absolute afwijking | maximaal 0,001763821; rang 1 gelijk voor alle 40 queries |

De nieuwe toelatingscontrole bewaakt daarnaast elke informatieve query op rho ≥ 0,99 en elke query op absolute afwijking ≤ 0,002 en gelijke rang 1. Deze aanvullende toleranties zijn op basis van het bestaande resultaat ingesteld; zij zijn **geen vooraf geregistreerde onafhankelijke nieuwe validatie**. Zij verscherpen het softwarecontract. De oorspronkelijke gate is behouden.

De GPU-autocastkeuze is uit de gecontroleerde overlaybron gereconstrueerd. De historische fixture heeft geen apart veld met de werkelijk gekozen autocastdtype. We schrijven die keuze daarom niet achteraf als gemeten dtype op.

## Alle bronroutes en hun status

`source_inventory.json` bevat elk Git-gevolgd Python-, shell- of notebook-codebestand met een CAS9-verwijzing, de bronhash, relevante regels en indicaties van encoder, CPU, CUDA-autocast en MHA-uit. Notebook-markdown telt niet als uitvoerbare code. Dit is een conservatieve tekstinventaris, geen bewijs over willekeurige dynamische imports of code buiten Git.

| Route / familie | Auditbesluit |
|---|---|
| `archive/.../experiments/v28b_cas9_x7_20261201/make_cas9_overlay.py` | Gegenereerde overlay zet MHA expliciet uit; CPU FP32, GPU-autocast. Alleen het hierboven gehashte exportartefact is numeriek gecontroleerd. Een nieuwe export is geen automatische vrijgave. |
| `archive/.../experiments/r3_features_20261130/r3_feature_provider.py` | `Provider.__init__` zet MHA uit vóór `query_side`/`encode_spec`. Eigen R3-pariteitsuitzondering blijft onvoldoende voor vrijgave; deze route blijft historisch en afgeschermd. |
| `archive/.../experiments/c1_residual_20261201/{prepare,numeric_parity}.py` | Zet MHA uit. Synthetische CPU-CPU-controle bewijst geen CPU/GPU-pariteit; C1-uitvoeringsreplay bewijst geen CAS9-kwaliteit. |
| `archive/.../experiments/submission_review_20261201/{parity_check,colab_ep8_reference}.py` | Importeert de exacte MHA-uit-overlay; controleert checkpoint-, invoer-, geordende-SMILES- en referentiehashes. Dit is het geldige onafhankelijke numerieke bewijs. |
| `archive/.../experiments/v28b_cas9_x7_20261201/cas9_k1_parity.py` | Oude mutable-NPZ-referentie en singletonprobleem; resultaat niet gebruiken als bewijs tegen of voor ep8. |
| `archive/.../experiments/cas9/{cas9_pilot,cas9_pilot_v2,cas9_pool_test}.py` en node2-bronkopieën | Training-/poolroutes met CUDA-autocast; geen algemene CPU-vrijgave. Geen MHA-uit-afdwinging voor een willekeurige CPU-port. Blijven in archief, buiten actieve kandidaatbouw. |
| Overige shellwrappers, generators, notebookcellen en kandidaatbouwers in inventaris | Historische afhankelijkheden; niet opnieuw activeren zonder eigen gecontroleerde integratie. Alleen vermelding van een checkpoint geeft geen pariteitsbewijs. |
| Actieve kandidaatbouwers / notebooks buiten het archief | Geen CAS9-uitvoeringsroute aangetroffen op de geauditeerde Git-revisie. Er wordt dus geen ongecontroleerde CAS9-feature geconsumeerd. |
| `tools/cas9_safety/guard.py` | Nieuwe expliciete CPU-ingang: weigert andere checkpoints, overlay, inputreferentie, PyTorch- of RDKit-versie; zet MHA bij elke ingang uit, schakelt CPU-autocast uit en weigert niet-eindige/ontbrekende scores. |

## Afdwingen bij toekomstige kandidaatbouw

`python tools/cas9_safety/audit.py` blijft iedere nieuwe actieve CAS9-verwijzing blokkeren buiten de guard en regressietests. De CI-workflow voert deze controle en de contractregressies op iedere push en pull request uit. Voor herintroductie van CPU-inferentie moet de caller aantoonbaar `score_candidates` gebruiken binnen het gecontroleerde numerieke contract.

Op 8 december veroorzaakten 24 paden een fout onder de oorspronkelijke tekstregel. In [issue #134](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/issues/134) is elk pad beoordeeld. `reviewed_source_uses.json` legt per bestand de SHA256 en de concrete functie vast. Twaalf bestanden verwijzen naar herkomst of hergebruiken een onderdeel buiten de spectrale attentionroute. Zeven voeren CUDA-onderzoek uit, drie bevatten diagnostiek en één bewaart checkpoints. Een verandering aan een beoordeeld bestand vraagt een nieuwe bronbeoordeling. De inventaris bewaart ook deze bestanden, met hun reden en status. De CAS9 CPU-inferentieguard blijft de beslisser voor pariteit van een checkpoint.

Het resterende pad, `prepare_e5_full.py`, koppelde wel numerieke scores uit oudere R3-sidecars. De sleutels en rijen waren aan het panel gekoppeld, terwijl bewijs voor de pariteit van de specifieke scores ontbrak. Bij nieuwe E5-voorbereiding blijven `cas9_bi` en `cas9_jepa` beschikbaar als Float64-nullkolommen. Upstream CAS9-waarden worden verwijderd. Hervatten uit een partitie met zulke waarden en het laden van een featureschema dat zulke scores vraagt geven een fout. Gebruik voor nieuwe voorbereiding een schone uitvoermap. Oude onderzoeksbestanden en meetverslagen behouden hun eigen status en hashes.

De guard accepteert alleen de gecontroleerde CPU-omgeving. Bij een ander checkpoint, encoder, preprocessing of PyTorch-versie volgt een nieuwe onafhankelijke fixturecontrole vóór gebruik. De oude `parity_accept.json`-uitzondering geeft geen toegang. De guard zegt niets over trainingsuitsluitingen, kandidaatdekking, MRR of scorewinst.

## Historische diagnoses: behouden met kwalificatie

| Diagnose | Status na audit |
|---|---|
| AgentBus #1052: BLIND 300 queries, overlay 0,109 versus training 0,476; raw 0,429; MHA-uit 0,4465 versus 0,4435 / rho 0,99997 | Historisch door Claude gerapporteerd; de volledige 300-/120-queryreproductie is hier niet herhaald. De getroffen CPU-overlaywaarden zijn ongeldig voor CAS9-modelinterpretatie. |
| V28 CPU-CAS9 BLIND/timsTOF en 37-query-FRESHDEV-smoke via getroffen overlay | Ongeldig als CAS9-kwaliteitsbewijs. Geen correctie van officiële scores of conclusies over andere modellen. |
| Oude K1 en onafhankelijke v2 met mediaan 0,547619 | Mislukking bewaard; referentie bleek later door A3 overschreven (a4b9f066 versus kandidaat ep8/7687da0f). Geen geldige ep8-pariteitsvergelijking. |
| Exact ep8 v3 | Numeriek geslaagd op vaste 40 queries; vervangt de onjuist gebonden referentievergelijking, niet eerdere kwaliteitsmetingen. |
| R3 `parity_report.json: pass=false` met `parity_accept.json` | Blijft een beperkte historische uitzondering; geen exacte pariteit, geen algemene CAS9-vrijgave. R3-basispanelen uit issue #4 gebruiken `harness_t9_r3.py`, niet CAS9. |
| Pad57, FPNet en CAS9-molecuultoren | Volgens eerdere audit niet getroffen door dit specifieke CAS9-spectraal-maskerprobleem; dit issue herkwalificeert geen officiële score. |

De originele bestanden en uitslagen zijn niet herschreven of verwijderd. Hoofdstuk 123 en 124 van de paper verwijzen naar deze latere correctie. De controle betreft de Git-bronnen, niet een live deployment-audit van node2. Node2-code buiten deze bronrevisie is niet door deze afsluiting vrijgegeven.

## Reproduceerbaar controleren

- Broninventaris: `python tools/cas9_safety/audit.py --output /tmp/cas9-source-inventory.json`. Zonder `--output` toont het commando de CI-status. De eerder vastgelegde `source_inventory.json` is de historische inventaris.
- Contractregressies: `python -m unittest discover -s tests/cas9_safety -v`.
- Nieuwe regressies draaien op Kaggle CPU via `develuse/casmi26-issue10-contract-20261205/2`; **8 tests geslaagd**, bronbestanden bytegelijk teruggelezen; zie `validation.json`.
- De historische GPU-pariteitsrunner wordt conform eigenaarinstructie niet opnieuw gestart.
- De reparatie van 8 december is ook getoetst op node2-CPU met een synthetische Polars-fixture. Kopieer `tests/cas9_safety/e5_projection_fixture.py` en `experiments/joint_matrix_20261206/prepare_e5_full.py` naar dezelfde tijdelijke map en voer de fixture daar uit. `e5_projection_validation_20261208.json` bevat de bronhashes en uitkomst.
